# -*- coding: utf-8 -*-
#
# Jelly – screens: browser (list + poster + description), context menu, search, settings, and the bridge that lets
# the provider (worker thread) ask the user (keyboard, choice, yes/no, message) in the Enigma2 main thread.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from .lang import _

import hashlib
import os
import threading

from enigma import ePicLoad, eTimer, getDesktop, eListboxPythonMultiContent, gFont, RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER
from twisted.internet import reactor
from Screens.Screen import Screen
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText
from Components.Pixmap import Pixmap
from Components.config import config, configfile, ConfigText, ConfigYesNo, KEY_LEFT, KEY_RIGHT

from .core import gui_font, _s, _u, err_text, log, _Abort, SETTINGS, NAME, VERSION
from . import net, bouquet
from .provider import get_provider
from .player import JellyPlayer, fmt_time

IMG_DIR = '/tmp/jelly-img'


def _timer(fn):
	t = eTimer()
	try:
		t.callback.append(fn)
	except AttributeError:
		t._conn = t.timeout.connect(fn)
	return t


def _scale():
	return getDesktop(0).size().height() / 720.0


def _sk(xml):
	"""skin with coordinates written for 1280×720, scaled to the current resolution: {x} → number"""
	f = _scale()
	import re
	xml = xml.replace('font="Regular;', 'font="%s;' % gui_font())
	return re.sub(r'\{(\d+)\}', lambda m: str(int(int(m.group(1)) * f)), xml)


class JellyList(MenuList):
	"""text list with an own font and row height (the skin's default list font is tiny on some images)"""
	def __init__(self):
		MenuList.__init__(self, [], content=eListboxPythonMultiContent)
		f = _scale()
		self.w = int(760 * f)
		self.h = int(38 * f)
		self.l.setFont(0, gFont(gui_font(), int(24 * f)))
		self.l.setItemHeight(self.h)

	def set_texts(self, texts):
		pad = int(10 * _scale())
		self.setList([[t, MultiContentEntryText(pos=(pad, 0), size=(self.w - 2 * pad, self.h), font=0,
												 flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=t)] for t in texts])


# ── questions from the provider thread ─────────────────────────────────────────────────────────
class UiBridge(object):
	def __init__(self, session):
		self.session = session

	def ask(self, what, *args):
		ev = threading.Event()
		box = {}

		def done(v=None):
			box['v'] = v
			ev.set()
		reactor.callFromThread(self._open, what, args, done)
		ev.wait()
		return box.get('v')

	def _open(self, what, args, done):
		s = self.session
		try:
			if what == 'text':
				title, text = args
				s.openWithCallback(lambda v=None: done(_u(v) if v else ''), VirtualKeyBoard, title=_s(title), text=_s(text))
			elif what == 'list':
				lst, title, sel = args
				s.openWithCallback(lambda ch=None: done(ch[1] if ch else -1), ChoiceBox, title=_s(title),
								   list=[(_s(x), i) for i, x in enumerate(lst)], selection=sel or 0)
			elif what == 'yesno':
				s.openWithCallback(lambda v=False: done(bool(v)), MessageBox, _s(args[0]), MessageBox.TYPE_YESNO)
			elif what == 'info':
				s.openWithCallback(lambda *a: done(True), MessageBox, _s(args[0]), MessageBox.TYPE_INFO)
			else:
				s.openWithCallback(lambda *a: done(True), MessageBox, _s(args[0]), MessageBox.TYPE_ERROR)
		except Exception as e:
			log('ui ask: %s' % err_text(e))
			done(None)


# ── browser ────────────────────────────────────────────────────────────────────────────────────
class JellyBrowser(Screen):
	skin = _sk('''<screen name="JellyBrowser" position="0,0" size="{1280},{720}" flags="wfNoBorder" title="Jelly" backgroundColor="#101018">
		<widget name="title" position="{40},{25}" size="{1200},{40}" font="Regular;{28}" foregroundColor="#c0a0ff" transparent="1" />
		<widget name="list" position="{40},{75}" size="{760},{560}" scrollbarMode="showOnDemand" enableWrapAround="1" backgroundColor="#101018" foregroundColor="#e8e8f0" backgroundColorSelected="#4a3a78" foregroundColorSelected="#ffffff" transparent="0" />
		<widget name="poster" position="{830},{75}" size="{200},{300}" alphatest="blend" />
		<widget name="meta" position="{1045},{75}" size="{210},{300}" font="Regular;{20}" transparent="1" />
		<widget name="plot" position="{830},{385}" size="{415},{250}" font="Regular;{20}" transparent="1" />
		<widget name="status" position="{40},{650}" size="{1200},{40}" font="Regular;{20}" foregroundColor="#a0a0a0" transparent="1" />
	</screen>''')

	def __init__(self, session):
		Screen.__init__(self, session)
		self.cp = get_provider()
		self.cp.session = session
		self.cp.ui = UiBridge(session)
		self['title'] = Label(_s(NAME))
		self['list'] = JellyList()
		self['poster'] = Pixmap()
		self['meta'] = Label('')
		self['plot'] = Label('')
		self.help = _('OK = otevřít   MENU = možnosti   MODRÁ = Nastavení   EXIT = zpět')
		self['status'] = Label(_s(self.help))
		self['actions'] = ActionMap(['OkCancelActions', 'ColorActions', 'MenuActions', 'DirectionActions'], {
			'ok': self.key_ok,
			'cancel': self.key_back,
			'menu': self.key_menu,
			'blue': self.open_settings,
			'up': self['list'].up,
			'down': self['list'].down,
			'left': self['list'].pageUp,
			'right': self['list'].pageDown,
		}, -1)
		self.levels = []
		self.busy = False
		self.picload = ePicLoad()
		self.t_img = _timer(self._load_img)
		self.img_url = None
		self['list'].onSelectionChanged.append(self._sel_changed)
		self.onLayoutFinish.append(self._start)
		self.setTitle(_s('%s %s' % (NAME, VERSION)))

	def _start(self):
		self._run(self.cp.root, {}, lambda res: self._push(NAME, self.cp.root, {}, res))

	# running provider commands in a thread
	def _run(self, cmd, kwargs, on_result, quiet=False):
		if self.busy:
			return
		self.busy = True
		if not quiet:
			self['status'].setText(_s(_('Načítám…')))

		def work():
			res, err = None, None
			try:
				res = self.cp.run(cmd, kwargs)
			except _Abort:
				pass
			except Exception as e:
				self.cp.log_exception()
				err = err_text(e)
			reactor.callFromThread(self._done, res, err, on_result)
		t = threading.Thread(target=work, name='jelly-ui')
		t.setDaemon(True)
		t.start()

	def _done(self, res, err, on_result):
		self.busy = False
		self['status'].setText(_s(self.help))
		if err:
			self.session.open(MessageBox, _s(err), MessageBox.TYPE_ERROR)
			return
		if res is not None:
			on_result(res)

	# levels
	def _show(self, keep=0):
		lv = self.levels[-1]
		self['title'].setText(_s(u' › '.join(l['title'] for l in self.levels[-3:])))
		items = lv['items'] or []
		self['list'].set_texts([_s(self._label(it)) for it in items] or [_s(_('(nic tu není)'))])
		if items:
			self['list'].moveToIndex(min(keep, len(items) - 1))
		self._sel_changed()

	def _label(self, it):
		return it.title

	def _push(self, title, cmd, kwargs, res):
		if res.reset:
			self.levels = []
			title = NAME
		self.levels.append({'title': title, 'cmd': cmd, 'kwargs': kwargs, 'items': res.items})
		self._show()

	def _handle(self, title, cmd, kwargs, res, replace=False):
		if res.plays or res.playlist:
			self._play(res)
		elif res.reset or res.items:
			if replace and not res.reset:
				lv = self.levels[-1]
				lv.update({'cmd': cmd, 'kwargs': kwargs, 'items': res.items})
				self._show()
			else:
				self._push(title, cmd, kwargs, res)
		elif res.refresh:
			self.refresh()

	def refresh(self, quiet=False):
		if not self.levels:
			return
		lv = self.levels[-1]
		keep = self['list'].getSelectedIndex() or 0

		def ok(res):
			if res.items or not res.plays:
				lv['items'] = res.items
				self._show(keep)
		self._run(lv['cmd'], lv['kwargs'], ok, quiet)

	def current(self):
		if not self.levels:
			return None
		items = self.levels[-1]['items']
		i = self['list'].getSelectedIndex()
		return items[i] if items and i is not None and 0 <= i < len(items) else None

	# keys
	def key_ok(self):
		it = self.current()
		if it is None or self.busy:
			return
		if it.kind == 'search':
			self.session.openWithCallback(self._search, VirtualKeyBoard, title=_s(_('Hledat')), text='')
		elif it.kind == 'settings':
			self.open_settings()
		elif it.cmd:
			self._run(it.cmd, it.kwargs, lambda res: self._handle(it.title, it.cmd, it.kwargs, res, replace=it.kind == 'next'))

	def _search(self, text=None):
		text = _u(text or '').strip()
		if not text:
			return
		cmd, kw = self.cp.search, {'keyword': text}
		self._run(cmd, kw, lambda res: self._push(_('Hledat: %s') % text, cmd, kw, res) if not (res.plays or res.playlist) else self._play(res))

	def key_back(self):
		if self.busy:
			return
		if len(self.levels) > 1:
			self.levels.pop()
			self._show(0)
		else:
			self.close()

	def key_menu(self):
		it = self.current()
		if it is None or not it.menu or not it.menu.items or self.busy:
			return
		lst = [(_s(t), (t, cmd, kw)) for t, cmd, kw in it.menu.items]
		self.session.openWithCallback(self._menu_done, ChoiceBox, title=_s(it.title), list=lst)

	def _menu_done(self, ch=None):
		if not ch:
			return
		t, cmd, kw = ch[1]
		self._run(cmd, kw, lambda res: self._handle(t, cmd, kw, res))

	def open_settings(self):
		if not self.busy:
			self.session.openWithCallback(self._settings_done, JellySettings)

	def _settings_done(self, changed=False):
		if changed:
			self.help = _('OK = otevřít   MENU = možnosti   MODRÁ = Nastavení   EXIT = zpět')     # language may have changed
			self['status'].setText(_s(self.help))
			self.levels = []
			self._start()

	# playing
	def _play(self, res):
		if res.playlist:
			queue = list(res.playlist.entries)
			self._open_player(queue, res.player_id)
		elif len(res.plays) > 1:
			lst = [(_s(p['title']), i) for i, p in enumerate(res.plays)]
			self.session.openWithCallback(lambda ch=None: ch and self._open_player([res.plays[ch[1]]], res.player_id),
										  ChoiceBox, title=_s(_('Vyberte verzi')), list=lst)
		else:
			self._open_player(list(res.plays), res.player_id)

	def _open_player(self, queue, player_id=None):
		first = queue[0]
		r = (first.get('settings') or {}).get('resume_time_sec')
		if r and not first.get('live'):
			lst = [(_s(_('Pokračovat od %s') % fmt_time(r)), r), (_s(_('Přehrát od začátku')), 0)]
			self.session.openWithCallback(lambda ch=None: ch and self._player(queue, player_id, ch[1]),
										  ChoiceBox, title=_s(first.get('title') or ''), list=lst)
		else:
			self._player(queue, player_id, 0)

	def _player(self, queue, player_id, resume):
		self.session.openWithCallback(self._player_closed, JellyPlayer, self.cp, queue, 0, player_id, resume)

	def _player_closed(self, *a):
		self.refresh(quiet=True)      # watched marks / resume positions from the server

	# poster + description
	def _sel_changed(self):
		it = self.current()
		self['poster'].hide()
		if it is None:
			self['meta'].setText('')
			self['plot'].setText('')
			return
		il = it.info or {}
		meta = []
		if il.get('year'):
			meta.append('%s' % il['year'])
		if il.get('duration'):
			meta.append('%d min' % (int(il['duration']) // 60))
		if il.get('rating'):
			meta.append('%.1f/10' % float(il['rating']))
		if il.get('genre'):
			meta.append(il['genre'])
		self['meta'].setText(_s('\n'.join(meta)))
		self['plot'].setText(_s(il.get('plot') or ''))
		self.img_url = it.img
		if it.img:
			self.t_img.start(250, True)

	def _img_path(self, url):
		return os.path.join(IMG_DIR, hashlib.md5(url.encode('utf-8')).hexdigest() + '.jpg')

	def _load_img(self):
		url = self.img_url
		if not url:
			return
		path = self._img_path(url)
		if os.path.isfile(path):
			return self._show_img(url, path)

		def dl():
			try:
				if not os.path.isdir(IMG_DIR):
					os.makedirs(IMG_DIR)
				u = url + ('&' if '?' in url else '?') + 'format=Jpg' if 'format=' not in url else url
				r = net.Session().get(u, timeout=15)
				if r.status_code == 200 and r.content:
					with open(path + '.tmp', 'wb') as f:
						f.write(r.content)
					os.rename(path + '.tmp', path)
					reactor.callFromThread(self._show_img, url, path)
			except Exception as e:
				log('poster: %s' % err_text(e))
		t = threading.Thread(target=dl, name='jelly-img')
		t.setDaemon(True)
		t.start()

	def _show_img(self, url, path):
		if url != self.img_url:
			return
		try:
			w, h = self['poster'].instance.size().width(), self['poster'].instance.size().height()
			self.picload.setPara((w, h, 1, 1, False, 1, '#00000000'))
			if self.picload.startDecode(_s(path), 0, 0, False) == 0:
				ptr = self.picload.getData()
				if ptr is not None:
					self['poster'].instance.setPixmap(ptr)
					self['poster'].show()
		except Exception as e:
			log('poster decode: %s' % err_text(e))


# ── settings ───────────────────────────────────────────────────────────────────────────────────

def znovu_nacist_pluginy():
	"""seznam pluginů znovu (jako po instalaci pluginu) → Plugins() v plugin.py se zavolá s novým nastavením"""
	try:
		from Components.PluginComponent import plugins
		from Tools.Directories import resolveFilename, SCOPE_PLUGINS
		plugins.clearPluginList()
		plugins.readPluginList(resolveFilename(SCOPE_PLUGINS))
	except Exception as e:
		log('reload plugins: %s' % e)

class JellySettings(Screen):
	"""own list (not ConfigList): the same readable font on every image – some (VTi) draw config lists in a tiny
	skin font without Czech letters. LEFT/RIGHT change the value, OK too (text → keyboard)."""
	skin = _sk('''<screen name="JellySettings" position="center,center" size="{960},{640}" flags="wfNoBorder" backgroundColor="#101018">
		<widget name="title" position="{30},{20}" size="{900},{40}" font="Regular;{28}" foregroundColor="#c0a0ff" transparent="1" />
		<widget name="list" position="{30},{75}" size="{900},{476}" scrollbarMode="showOnDemand" backgroundColor="#101018" foregroundColor="#e8e8f0" backgroundColorSelected="#4a3a78" foregroundColorSelected="#ffffff" transparent="0" />
		<widget name="key_red" position="{30},{585}" size="{250},{40}" font="Regular;{22}" foregroundColor="#ff6060" transparent="1" />
		<widget name="key_green" position="{300},{585}" size="{250},{40}" font="Regular;{22}" foregroundColor="#60ff60" transparent="1" />
		<widget name="hint" position="{560},{585}" size="{370},{40}" font="Regular;{20}" foregroundColor="#a0a0a0" halign="right" transparent="1" />
	</screen>''')

	BQ = ('enable_userbouquet', 'xmlepg_days', 'enable_picons', 'bouquet_player')
	ALL = ('ui_lang', 'lang', 'page_size')
	MENU = ('main_menu', 'ext_menu', 'ui_lang')     # mění položky v nabídkách přijímače

	def __init__(self, session):
		Screen.__init__(self, session)
		c = config.plugins.jelly
		self.rows = []            # (label, config element or None for a header)
		for sid, label, typ, _d, _ch in SETTINGS:
			if label is None:
				continue
			self.rows.append((_(label), None if typ == 'header' else getattr(c, sid)))
		self['title'] = Label(_s(_('%s – Nastavení') % NAME))
		self['list'] = MenuList([], content=eListboxPythonMultiContent)
		f = _scale()
		self.w, self.h = int(900 * f), int(34 * f)
		self['list'].l.setFont(0, gFont(gui_font(), int(21 * f)))
		self['list'].l.setFont(1, gFont(gui_font(), int(19 * f)))
		self['list'].l.setItemHeight(self.h)
		self['key_red'] = Label(_s(_('Zrušit')))
		self['key_green'] = Label(_s(_('Uložit')))
		self['hint'] = Label(_s(_('◄ ► změnit')))
		self['actions'] = ActionMap(['OkCancelActions', 'ColorActions', 'DirectionActions'], {
			'ok': self.key_ok, 'cancel': self.cancel, 'red': self.cancel, 'green': self.save,
			'left': lambda: self.change(KEY_LEFT), 'right': lambda: self.change(KEY_RIGHT),
			'up': lambda: self.move(-1), 'down': lambda: self.move(1),
		}, -1)
		self.before = dict((k, getattr(c, k).value) for k in self.BQ + self.ALL + self.MENU)
		self.onLayoutFinish.append(self._first)

	def _first(self):
		self.redraw()
		first = [i for i, r in enumerate(self.rows) if r[1] is not None]
		if first:
			self['list'].moveToIndex(first[0])

	def _value(self, cfg):
		try:
			if isinstance(cfg, ConfigYesNo):
				return _u(_('ano') if cfg.value else _('ne'))
			if isinstance(cfg, ConfigText):
				return _u(cfg.value)
			return _u(_(cfg.getText()))      # popisky voleb jsou česky – přeložit podle jazyka nabídek
		except Exception:
			return _u(str(cfg.value))

	def _entry(self, label, cfg):
		pad = int(12 * _scale())
		if cfg is None:
			return [None, MultiContentEntryText(pos=(pad, 0), size=(self.w - 2 * pad, self.h), font=1,
												 flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=_s(u'— %s —' % label),
												 color=0xc0a0ff, color_sel=0xc0a0ff)]
		half = int(self.w * 0.58)
		return [cfg,
				MultiContentEntryText(pos=(pad, 0), size=(half - pad, self.h), font=0,
									  flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=_s(label)),
				MultiContentEntryText(pos=(half, 0), size=(self.w - half - 2 * pad, self.h), font=0,
									  flags=RT_HALIGN_RIGHT | RT_VALIGN_CENTER, text=_s(self._value(cfg)))]

	def redraw(self):
		idx = self['list'].getSelectedIndex() or 0
		self['list'].setList([self._entry(l, c) for l, c in self.rows])
		self['list'].moveToIndex(idx)

	def move(self, d):
		"""up/down, jumping over the section headers"""
		n = len(self.rows)
		i = self['list'].getSelectedIndex() or 0
		for _x in range(n):
			i = (i + d) % n
			if self.rows[i][1] is not None:
				break
		self['list'].moveToIndex(i)

	def _current(self):
		i = self['list'].getSelectedIndex()
		return self.rows[i][1] if 0 <= i < len(self.rows) else None

	def change(self, key):
		cfg = self._current()
		if cfg is None or isinstance(cfg, ConfigText):
			return
		cfg.handleKey(key)
		self.redraw()

	def key_ok(self):
		cfg = self._current()
		if isinstance(cfg, ConfigText):
			i = self['list'].getSelectedIndex()
			self.session.openWithCallback(lambda v=None: self._text_done(cfg, v), VirtualKeyBoard,
										  title=_s(self.rows[i][0]), text=_s(cfg.value))
		else:
			self.change(KEY_RIGHT)

	def _text_done(self, cfg, v):
		if v is not None:
			cfg.value = _s(v.strip())
			self.redraw()

	def save(self):
		for _l, cfg in self.rows:
			if cfg is not None:
				cfg.save()
		configfile.save()
		c = config.plugins.jelly
		if any(getattr(c, k).value != self.before[k] for k in self.BQ):
			bouquet.obnovit_na_pozadi(get_provider())
			if c.enable_userbouquet.value:
				bouquet.start_server(get_provider())
		from . import lang
		lang.reset()                 # menu language may have changed
		if any(getattr(c, k).value != self.before[k] for k in self.MENU):
			znovu_nacist_pluginy()   # hlavní menu / menu rozšíření hned podle nastavení, bez restartu GUI
		self.close(True)

	def cancel(self):
		for _l, cfg in self.rows:
			if cfg is not None:
				cfg.cancel()
		self.close(False)

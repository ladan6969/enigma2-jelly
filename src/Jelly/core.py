# -*- coding: utf-8 -*-
#
# Jelly – content provider base: settings, stored data, menu items and the bridge between the provider (runs in a
# worker thread) and the Enigma2 screens (main thread). The provider code calls add_dir / add_video / add_play and
# get_text_input / get_list_input like a Kodi-style addon; this module collects the items and asks the GUI.
# Works without Enigma2 too (settings kept in memory) – used by the tests.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from __future__ import unicode_literals

import hashlib
import json
import os
import sys
import threading
import traceback
import time

from . import net
from .lang import _ as tr

PY2 = sys.version_info[0] == 2
VERSION = '1.0.2'
NAME = 'Jelly'
DATA_DIR = '/etc/enigma2/jelly'

try:
	from Components.config import config, ConfigSubsection, ConfigText, ConfigPassword, ConfigYesNo, ConfigSelection
	HAVE_E2 = True
except ImportError:
	HAVE_E2 = False

PLAYERS = [('4097', u'gstreamer (4097)'), ('5002', u'exteplayer3 (5002)'), ('5001', u'gstplayer (5001)'), ('8193', u'DreamOS (8193)')]


def installed_players():
	"""player ids usable on this receiver: 4097 always, 5001/5002 with ServiceApp, 8193 on DreamOS"""
	out = ['4097']
	if os.path.isdir('/usr/lib/enigma2/python/Plugins/SystemPlugins/ServiceApp'):
		out += ['5002', '5001']
	if os.path.exists('/var/lib/dpkg/status'):      # DreamOS
		out.append('8193')
	return out


def player_name(pid):
	return dict(PLAYERS).get(pid, pid)


# (id, label, type, default, choices) – type: text, password, bool, select; label None = hidden
QUALITY = [('orig', u'Originál (bez překódování)'), ('20000000', u'20 Mbit/s (1080p)'), ('10000000', u'10 Mbit/s (1080p)'),
		   ('8000000', u'8 Mbit/s (720p)'), ('4000000', u'4 Mbit/s (720p)'), ('2000000', u'2 Mbit/s (480p)'), ('1000000', u'1 Mbit/s (360p)')]
SETTINGS = [
	('server', None, 'text', '', None),
	('username', None, 'text', '', None),
	('password', None, 'password', '', None),
	('ui_lang', u'Jazyk nabídek', 'select', 'auto', [('auto', u'Podle přijímače'), ('cs', u'Čeština'), ('sk', u'Slovenčina'), ('pl', u'Polski'), ('en', u'English'), ('de', u'Deutsch')]),
	('main_menu', u'Zobrazit v hlavním menu', 'bool', True, None),
	('ext_menu', u'Zobrazit v menu rozšíření (modré tlačítko)', 'bool', True, None),
	('device_name', u'Název zařízení na serveru', 'text', 'Enigma2', None),
	('page_size', u'Počet položek na stránku', 'select', '100', [('50', '50'), ('100', '100'), ('200', '200')]),
	('kvalita', u'Kvalita přehrávání', 'select', 'orig', QUALITY),
	('vyber_verze', u'Při více verzích nabídnout výběr', 'bool', True, None),
	('dalsi_dil', u'Po dílu seriálu pustit další díl', 'bool', True, None),
	('resume', u'Nabídnout pokračování od uložené pozice', 'bool', True, None),
	('lang', u'Jazyk zvuku a titulků', 'select', 'cs', [('cs', u'Čeština'), ('sk', u'Slovenčina'), ('pl', u'Polski'), ('de', u'Deutsch'), ('en', u'English')]),
	('subs_autostart', u'Zapnout titulky automaticky', 'select', 'undubbed', [('undubbed', u'Když chybí dabing'), ('always', u'Vždy'), ('never', u'Nikdy')]),
	('player', u'Přehrávač', 'select', '4097', 'players'),
	('-', u'Překódování podle formátu videa (při kvalitě Originál)', 'header', None, None),
	('prekodovat_hevc', u'H.265 / HEVC – vždy překódovat', 'bool', False, None),
	('prekodovat_hevc10', u'H.265 / HEVC jen 10bit (HDR) – překódovat', 'bool', False, None),
	('prekodovat_av1', u'AV1 – vždy překódovat', 'bool', False, None),
	('prekodovat_vp9', u'VP9 – vždy překódovat', 'bool', False, None),
	('prekodovat_mpeg2', u'MPEG-2 – vždy překódovat', 'bool', False, None),
	('prekodovat_mpeg4', u'MPEG-4 (Xvid, DivX) – vždy překódovat', 'bool', True, None),
	('prekodovat_msmpeg4', u'MS MPEG-4 (DivX 3) – vždy překódovat', 'bool', True, None),
	('prekodovat_vc1', u'VC-1 – vždy překódovat', 'bool', False, None),
	('-', u'Živá TV v seznamu kanálů přijímače', 'header', None, None),
	('enable_userbouquet', u'Kanály živé TV jako bouquet', 'bool', False, None),
	('xmlepg_days', u'EPG na kolik dní', 'select', '2', [(str(i), str(i)) for i in range(1, 8)]),
	('enable_picons', u'Loga kanálů (picony)', 'bool', False, None),
	('bouquet_player', u'Přehrávač kanálů v bouquetu', 'select', '4097', 'players'),
]


def _u(s):
	if PY2 and isinstance(s, str):
		return s.decode('utf-8')
	return s


def err_text(e):
	"""exception → unicode text (Python 2: str(e) fails on non-ASCII messages)"""
	try:
		if PY2:
			a = e.args[0] if getattr(e, 'args', None) else e
			if isinstance(a, unicode):  # noqa: F821
				return a
			return str(a).decode('utf-8', 'replace')
		return str(e)
	except Exception:
		return repr(e)


_FONT = []
FONT_CANDIDATES = (
	'/usr/share/fonts/DejaVuSans.ttf', '/usr/share/fonts/ttf/DejaVuSans.ttf',
	'/usr/share/fonts/LiberationSans-Regular.ttf', '/usr/share/fonts/ttf/LiberationSans-Regular.ttf',
	'/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
)


def gui_font():
	"""name of the font for Jelly screens: an own registered one with full Czech/Polish/German letters when the
	receiver has one (some skins – e.g. VTi default MyriadPro – miss ř, ů, ě…), otherwise the skin's Regular"""
	if not _FONT:
		name = 'Regular'
		try:
			from enigma import addFont
			for path in FONT_CANDIDATES:
				if os.path.exists(path):
					addFont(str(path), str('JellyFont'), 100, False)
					name = 'JellyFont'
					log('font: %s' % path)
					break
		except Exception as e:
			log('font: %s' % err_text(e))
		_FONT.append(str(name))
	return _FONT[0]


def _s(s):
	"""text for Enigma2 widgets / config (Python 2 wants UTF-8 bytes)"""
	if PY2 and isinstance(s, unicode):  # noqa: F821
		return s.encode('utf-8')
	return s


LOG_FILE = '/tmp/jelly.log'


def log(msg):
	try:
		line = '[Jelly] %s' % _u(msg)
		print(_s(line) if PY2 else line)
		sys.stdout.flush()
	except Exception:
		pass
	try:                          # own file too: some images (VTi) send the GUI output only to the console
		if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 512 * 1024:
			os.rename(LOG_FILE, LOG_FILE + '.1')
		with open(LOG_FILE, 'ab') as f:
			f.write(('%s %s\n' % (time.strftime('%d.%m. %H:%M:%S'), _u(msg))).encode('utf-8'))
	except Exception:
		pass


_mem_settings = {}


def init_config():
	if not HAVE_E2:
		return
	config.plugins.jelly = ConfigSubsection()
	for sid, label, typ, default, choices in SETTINGS:
		if typ == 'header':
			continue
		if typ == 'text':
			c = ConfigText(default=_s(default), fixed_size=False)
		elif typ == 'password':
			c = ConfigPassword(default=_s(default), fixed_size=False)
		elif typ == 'bool':
			c = ConfigYesNo(default=default)
		else:
			if choices == 'players':
				choices = [(p, player_name(p)) for p in installed_players()]
			c = ConfigSelection(default=_s(default), choices=[(_s(k), _s(tr(v))) for k, v in choices])
		setattr(config.plugins.jelly, sid, c)
	from . import lang
	lang.reset()          # the menu language setting exists only now


init_config()


def get_setting(key):
	if HAVE_E2:
		c = getattr(config.plugins.jelly, key, None)
		if c is None:
			return None
		v = c.value
		return _u(v) if isinstance(v, (bytes, str)) else v
	if key in _mem_settings:
		return _mem_settings[key]
	return next((d for s, _l, _t, d, _c in SETTINGS if s == key), None)


def set_setting(key, value):
	if HAVE_E2:
		c = getattr(config.plugins.jelly, key, None)
		if c is None:
			return
		c.value = value if isinstance(value, bool) else _s(value if value is not None else '')
		c.save()
		try:
			config.plugins.jelly.save()
			from Components.config import configfile
			configfile.save()
		except Exception:
			pass
	else:
		_mem_settings[key] = value


# ── errors ──
class AddonErrorException(Exception):
	pass


class LoginException(AddonErrorException):
	pass


class _Abort(Exception):
	"""user cancelled an input inside a running command"""


# ── items ───────────────────────────────────────────────────────────────────────────────────────
class Item(object):
	"""kind: dir, video, search, next, settings"""

	def __init__(self, kind, title, img=None, info=None, menu=None, cmd=None, kwargs=None, play=None):
		self.kind = kind
		self.title = _u(title or '')
		self.img = img
		self.info = info or {}
		self.menu = menu
		self.cmd = cmd
		self.kwargs = kwargs or {}
		self.play = play


class CtxMenu(object):
	def __init__(self):
		self.items = []

	def add_menu_item(self, title, cmd=None, **kwargs):
		self.items.append((_u(title), cmd, kwargs))

	add_media_menu_item = add_menu_item


class Playlist(object):
	def __init__(self, title):
		self.title = _u(title)
		self.entries = []       # play dicts (ready) or Items with cmd (resolved when the player gets there)

	def add_play(self, **kw):
		self.entries.append(dict(kw))

	def add_video(self, title, img=None, info_labels=None, menu=None, cmd=None, **kwargs):
		self.entries.append(Item('video', title, img, info_labels, menu, cmd, kwargs))


class Result(object):
	def __init__(self):
		self.items = []
		self.plays = []
		self.playlist = None
		self.refresh = False
		self.reset = False      # show as a new root (after switching account)
		self.player_id = None   # play with this player (instead of the one in the settings)


class Provider(object):
	"""base for the Jellyfin provider – directory/video items, menus and questions to the user"""

	def __init__(self):
		self.name = NAME
		self.session = None      # Enigma2 session (set by the GUI)
		self.silent_mode = False
		self._res = Result()
		self._lock = threading.RLock()
		self.ui = None           # object with ask_text/ask_list/ask_yes_no/message, called in the main thread

	# settings + stored data
	def get_setting(self, key):
		return get_setting(key)

	def set_setting(self, key, value):
		set_setting(key, value)

	def get_settings_checksum(self, names):
		return hashlib.md5(u'|'.join(u'%s' % (self.get_setting(n) or '') for n in names).encode('utf-8')).hexdigest()

	def get_addon_version(self):
		return VERSION

	def _data_path(self, name):
		return os.path.join(DATA_DIR, '%s.json' % name)

	def load_cached_data(self, name):
		try:
			with open(self._data_path(name), 'rb') as f:
				return json.loads(f.read().decode('utf-8')) or {}
		except Exception:
			return {}

	def save_cached_data(self, name, data):
		try:
			if not os.path.isdir(DATA_DIR):
				os.makedirs(DATA_DIR)
			tmp = self._data_path(name) + '.tmp'
			with open(tmp, 'wb') as f:
				f.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
			os.rename(tmp, self._data_path(name))
			if name in ('login', 'ucty', 'device'):
				os.chmod(self._data_path(name), 0o600)
		except Exception:
			self.log_exception()

	def get_requests_session(self, auto_retry=False):
		return net.Session()

	# log
	def log_info(self, msg):
		log(msg)

	log_debug = log_info

	def log_error(self, msg):
		log('ERROR %s' % _u(msg))

	def log_exception(self):
		log(_u(traceback.format_exc()) if PY2 else traceback.format_exc())

	# items
	def begin(self):
		self._res = Result()
		return self._res

	def add_dir(self, title, img=None, info_labels=None, menu=None, cmd=None, **kwargs):
		self._res.items.append(Item('dir', title, img, info_labels, menu, cmd, kwargs))

	def add_video(self, title, img=None, info_labels=None, menu=None, cmd=None, **kwargs):
		self._res.items.append(Item('video', title, img, info_labels, menu, cmd, kwargs))

	def add_settings_dir(self, title=u'Nastavení'):
		self._res.items.append(Item('settings', tr(title)))

	def add_search_dir(self, title=u'Hledat'):
		self._res.items.append(Item('search', tr(title)))

	def add_next(self, cmd=None, page_info=None, **kwargs):
		t = tr(u'Další strana')
		if page_info:
			t += u' (%d/%d)' % tuple(page_info)
		self._res.items.append(Item('next', u'» ' + t, cmd=cmd, kwargs=kwargs))

	def add_play(self, title, url, info_labels=None, data_item=None, subs=None, settings=None, live=False, **_kw):
		self._res.plays.append({'title': _u(title), 'url': url, 'info_labels': info_labels or {}, 'data_item': data_item or {},
								'subs': subs, 'settings': settings or {}, 'live': live})

	def add_playlist(self, title):
		self._res.playlist = Playlist(title)
		return self._res.playlist

	def create_ctx_menu(self):
		return CtxMenu()

	def refresh_screen(self):
		self._res.refresh = True

	def go_root(self):
		self._res.reset = True
		self.root()

	# inputs (block the worker thread until the user answers)
	def _ask(self, what, *args):
		if self.ui is None:
			raise _Abort()
		return self.ui.ask(what, *args)

	def get_text_input(self, title, text=''):
		return self._ask('text', _u(title), _u(text or ''))

	def get_list_input(self, lst, title='', selection=0):
		return self._ask('list', [_u(x) for x in lst], _u(title), selection)

	def get_yes_no_input(self, msg):
		return bool(self._ask('yesno', _u(msg)))

	def show_info(self, msg, noexit=False, timeout=0):
		self._ask('info', _u(msg))

	def show_error(self, msg, noexit=False, timeout=0):
		self._ask('error', _u(msg))
		if not noexit:
			raise _Abort()

	def run(self, cmd, kwargs):
		"""run one provider command → Result (exceptions are caught by the caller)"""
		with self._lock:
			res = self.begin()
			cmd(**(kwargs or {}))
			return res

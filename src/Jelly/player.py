# -*- coding: utf-8 -*-
#
# Jelly – player: the receiver's own movie player (MoviePlayer) extended with position reporting to the Jellyfin server,
# resume, audio language selection, external subtitles from the server (own simple renderer – no extra plugin needed),
# next episode, and switching the player (4097 / exteplayer3 / gstplayer) during playback.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from .lang import _

import os
import re
import threading

from enigma import eServiceReference, eTimer, getDesktop
from Screens.InfoBar import MoviePlayer
from Screens.Screen import Screen
from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import ActionMap
from Components.Label import Label

from .core import gui_font, _s, err_text, log, Item, installed_players, player_name

def fmt_time(sec):
	sec = int(sec or 0)
	return '%d:%02d:%02d' % (sec // 3600, sec % 3600 // 60, sec % 60)


def _thread(fn, *a):
	def run():
		try:
			fn(*a)
		except Exception as e:
			log('player: %s' % err_text(e))
	t = threading.Thread(target=run, name='jelly-player')
	t.setDaemon(True)
	t.start()


def _timer(fn):
	t = eTimer()
	try:
		t.callback.append(fn)
	except AttributeError:
		t._conn = t.timeout.connect(fn)
	return t


# ── subtitles (SRT) ─────────────────────────────────────────────────────────────────────────────
def load_srt(path):
	"""→ sorted [(start s, end s, text)]"""
	try:
		with open(path, 'rb') as f:
			txt = f.read().decode('utf-8', 'replace')
	except Exception:
		return []
	cues = []
	tm = re.compile(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)')
	for block in txt.replace('\r', '').split('\n\n'):
		lines = [l for l in block.split('\n') if l.strip()]
		for i, l in enumerate(lines):
			m = tm.search(l)
			if m:
				g = [int(x) for x in m.groups()]
				a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
				b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
				text = '\n'.join(re.sub(r'<[^>]+>|\{\\[^}]*\}', '', x) for x in lines[i + 1:]).strip()
				if text:
					cues.append((a, b, text))
				break
	cues.sort(key=lambda c: c[0])
	return cues


def _border():
	"""outlined subtitles where the image supports it (old images – VTi – fail on an unknown skin attribute)"""
	try:
		from enigma import eLabel
		if hasattr(eLabel, 'setBorderColor'):
			return 'borderColor="#000000" borderWidth="2" '
	except Exception:
		pass
	return 'shadowColor="#000000" shadowOffset="-2,-2" ' if _has_shadow() else ''


def _has_shadow():
	try:
		from enigma import eLabel
		return hasattr(eLabel, 'setShadowColor')
	except Exception:
		return False


class JellySubs(Screen):
	def __init__(self, session):
		w, h = getDesktop(0).size().width(), getDesktop(0).size().height()
		f = h / 720.0
		fs = int(34 * f)
		self.skin = ('<screen name="JellySubs" position="0,%d" size="%d,%d" flags="wfNoBorder" backgroundColor="#ff000000">'
					 '<widget name="text" position="%d,0" size="%d,%d" font="' + gui_font() + ';%d" halign="center" valign="bottom" '
					 'foregroundColor="#ffffff" backgroundColor="#ff000000" ' + _border() + 'transparent="1" />'
					 '<widget name="note" position="%d,%d" size="%d,%d" font="' + gui_font() + ';%d" halign="right" '
					 'foregroundColor="#ffffff" backgroundColor="#40202020" />'
					 '</screen>') % (int(h * 0.05), w, int(h * 0.9), int(w * 0.05), int(w * 0.9), int(h * 0.87), fs,
									 int(w * 0.55), int(h * 0.03), int(w * 0.4), int(40 * f), int(24 * f))
		Screen.__init__(self, session)
		self['text'] = Label('')
		self['note'] = Label('')
		self['note'].hide()

		self.text = ''
		self.note = ''
		self.allowed = True       # False while another screen (menu, audio…) is open over the player

	def set_text(self, t):
		if t != self.text:
			self.text = t
			self['text'].setText(_s(t))
			self._vis()

	def set_note(self, t):
		if t != self.note:
			self.note = t
			if t:
				self['note'].setText(_s(' ' + t + ' '))
				self['note'].show()
			else:
				self['note'].hide()
			self._vis()

	def allow(self, on):
		self.allowed = on
		self._vis()

	def _vis(self):
		"""the overlay is shown only when it has something to show and nothing else is open over the player"""
		want = self.allowed and bool(self.text or self.note)
		if want and not self.shown:
			self.show()
		elif not want and self.shown:
			self.hide()


# ── player ──────────────────────────────────────────────────────────────────────────────────────
class JellyPlayer(MoviePlayer):
	"""queue = list of play dicts (core.add_play) or Items with cmd (next episodes, resolved when needed)"""

	def __init__(self, session, cp, queue, index=0, player_id=None, resume=0):
		self.cp = cp
		self.queue = queue
		self.index = index
		self.play = queue[index]
		self.player_id = player_id or cp.get_setting('player') or '4097'
		if self.player_id not in installed_players():
			self.player_id = '4097'
		self.resume_at = resume
		self.last_pos = 0
		self.ended = False
		self.paused_sent = False
		self.cues = []
		self.subs_on = False
		self.cue_i = 0
		ref = self._ref(self.play)
		MoviePlayer.__init__(self, session, ref)
		self.skinName = ['JellyPlayer', 'MoviePlayer']
		self['jellyActions'] = ActionMap(['OkCancelActions', 'ColorActions', 'MenuActions'], {
			'ok': self.key_ok,
			'green': self.next_episode,
			'menu': self.menu,
		}, -2)
		self.subs = session.instantiateDialog(JellySubs)
		self.t_progress = _timer(self._progress)
		self.t_subs = _timer(self._subs_tick)
		self.t_start = _timer(self._after_start)
		self.start_tries = 0
		self.onClose.append(self._on_close)
		self._started()

	# helpers
	def _ref(self, play):
		ref = eServiceReference(int(self.player_id), 0, _s(play['url']))
		ref.setName(_s(play.get('title') or ''))
		return ref

	def _seek(self):
		s = self.session.nav.getCurrentService()
		return s and s.seek()

	def position(self):
		sk = self._seek()
		if not sk:
			return None
		r = sk.getPlayPosition()
		return None if r[0] else r[1] / 90000.0

	def length(self):
		sk = self._seek()
		if not sk:
			return None
		r = sk.getLength()
		return None if r[0] or r[1] <= 0 else r[1] / 90000.0

	def _settings(self):
		return self.play.get('settings') or {}

	def _di(self):
		return self.play.get('data_item') or {}

	# start of one item
	def _started(self):
		self.ended = False
		self.last_pos = self.resume_at or 0
		self.start_tries = 0
		self.cues = load_srt(self.play['subs']) if self.play.get('subs') else []
		self.cue_i = 0
		self.subs_on = bool(self.cues) and bool(self._settings().get('subs_autostart'))
		self.subs.set_text('')
		self.subs.set_note('')
		self.t_start.start(500, False)
		self.t_progress.start(10000, False)
		self.t_subs.start(200, False)
		_thread(self.cp.stats, self._di(), 'play', None, self.resume_at or 0)

	def _after_start(self):
		"""resume position + audio language, once the service is seekable (tries up to ~15 s)"""
		self.start_tries += 1
		if self.resume_at and not self.play.get('live'):
			# seek only once the video really plays: seeking before the first decoded frame leaves the picture black
			# (sound goes on) with gstreamer
			p = self.position()
			if self.start_tries % 10 == 1:
				log('start %d: pos %s len %s resume %s' % (self.start_tries, p, self.length(), self.resume_at))
			if self.length() and p is not None and p >= 1.5:
				sk = self._seek()
				if sk:
					sk.seekTo(int(self.resume_at * 90000))
				self.resume_at = 0
			elif self.start_tries < 60:
				return
			else:
				self.resume_at = 0       # never started playing – give up the resume
		if self.start_tries in (4, 8, 16):      # 2, 4 and 8 s
			self._select_audio()
		if self.start_tries >= 16 and not self.resume_at:
			self.t_start.stop()

	def _select_audio(self):
		"""audio track in the language from the settings; if the player does not know the languages, by the order
		reported by the server (only when the number of tracks matches)"""
		st, di = self._settings(), self._di()
		want = [x.lower() for x in (st.get('lang_priority') or [])]
		try:
			s = self.session.nav.getCurrentService()
			a = s and s.audioTracks()
			n = a.getNumberOfTracks() if a else 0
			if n < 2:
				return
			cur = a.getCurrentTrack()
			for i in range(n):
				lang = (a.getTrackInfo(i).getLanguage() or '').lower()
				if any(l == w or l.startswith(w) for w in want for l in re.split(r'[/ ,]+', lang) if l):
					if i != cur:
						a.selectTrack(i)
					return
			pos = di.get('zvuk_pos')
			if pos is not None and di.get('zvuk_pocet') == n and pos < n and pos != cur:
				a.selectTrack(pos)
		except Exception as e:
			log('audio: %s' % err_text(e))

	# periodic
	def _progress(self):
		p = self.position()
		if p is not None:
			self.last_pos = p
		paused = self.seekstate == self.SEEK_STATE_PAUSE
		if paused and self.paused_sent:
			return
		self.paused_sent = paused
		_thread(self.cp.stats, self._di(), 'pause' if paused else 'watching', None, self.last_pos)

	def _skip_window(self):
		"""in the last minute of an episode with a next one in the queue"""
		start = None
		for a, b in (self._settings().get('skip_times') or []):
			if b is None:
				start = a
		if start is None or self.index + 1 >= len(self.queue):
			return False
		return self.last_pos >= start

	def _subs_tick(self):
		p = self.position()
		if p is None:
			return
		self.last_pos = p
		self.subs.set_note(_('Další díl: OK nebo zelená') if self._skip_window() else '')
		if not self.subs_on or not self.cues:
			self.subs.set_text('')
			return
		c = self.cues
		i = self.cue_i
		if i >= len(c) or c[i][0] > p:
			i = 0
		while i + 1 < len(c) and c[i + 1][0] <= p:
			i += 1
		self.cue_i = i
		self.subs.set_text(c[i][2] if c[i][0] <= p <= c[i][1] else '')

	# keys
	def key_ok(self):
		if self._skip_window():
			self.next_episode()
			return 1
		return 0          # not handled → infobar shows as usual

	def next_episode(self):
		if self.index + 1 < len(self.queue):
			self._finish_item()
			self._play_index(self.index + 1)
			return 1
		return 0

	def menu(self):
		lst = []
		if self.cues:
			lst.append((_s(_('Titulky ze serveru: vypnout') if self.subs_on else _('Titulky ze serveru: zapnout')), 'subs'))
		lst.append((_s(_('Zvuková stopa…')), 'audio'))
		for pid in installed_players():
			if pid != self.player_id:
				lst.append((_s(_('Přehrávač: %s') % player_name(pid)), 'p' + pid))
		if self.index + 1 < len(self.queue):
			lst.append((_s(_('Další díl')), 'next'))
		lst.append((_s(_('Ukončit přehrávání')), 'stop'))
		self.session.openWithCallback(self._menu_done, ChoiceBox, title=_s(self.play.get('title') or ''), list=lst)
		return 1

	def _menu_done(self, ch):
		if not ch:
			return
		k = ch[1]
		if k == 'subs':
			self.subs_on = not self.subs_on
		elif k == 'audio':
			try:
				self.audioSelection()
			except Exception:
				pass
		elif k == 'next':
			self.next_episode()
		elif k == 'stop':
			self.leavePlayer()
		elif k.startswith('p'):
			self.switch_player(k[1:])

	def switch_player(self, pid):
		"""same item, other player, from the same position"""
		pos = self.position() or self.last_pos
		self.player_id = pid                # only for this playback; default stays in the settings
		self.session.nav.stopService()
		self.resume_at = 0 if self.play.get('live') else max(0, pos - 2)
		self.session.nav.playService(self._ref(self.play))
		self.start_tries = 0
		self.t_start.start(500, False)

	# queue
	def _finish_item(self):
		self.t_progress.stop()
		self.t_start.stop()
		p = self.position()
		if p is not None:
			self.last_pos = p
		_thread(self.cp.stats, self._di(), 'end', None, self.last_pos)

	def _play_index(self, i):
		entry = self.queue[i]
		if isinstance(entry, Item):
			self.subs.set_note(_('Načítám další díl…'))
			_thread(self._resolve, i, entry)
			return
		self._go(i, entry)

	def _resolve(self, i, item):
		"""(thread) next episode: run its command quietly (no questions) → play dict"""
		from twisted.internet import reactor
		cp = self.cp
		try:
			cp.silent_mode = True
			res = cp.run(item.cmd, item.kwargs)
			play = res.plays[0] if res.plays else (res.playlist.entries[0] if res.playlist and res.playlist.entries else None)
		except Exception as e:
			log('next episode: %s' % err_text(e))
			play = None
		finally:
			cp.silent_mode = False
		if isinstance(play, dict):
			self.queue[i] = play
			reactor.callFromThread(self._go, i, play)
		else:
			reactor.callFromThread(self.leavePlayer)

	def _go(self, i, play):
		self.index = i
		self.play = play
		self.resume_at = 0
		self.session.nav.stopService()
		self.session.nav.playService(self._ref(play))
		self._started()

	# MoviePlayer overrides
	def doEofInternal(self, playing):
		if self.ended:
			return
		if self.index + 1 < len(self.queue) and not self.play.get('live'):
			self.ended = True
			self._finish_item()
			self._play_index(self.index + 1)
		else:
			self.leavePlayer()

	def _final(self):
		"""report the end with the last position – before MoviePlayer switches back to the TV channel"""
		if self.ended:
			return
		self.ended = True
		for t in (self.t_progress, self.t_subs, self.t_start):
			t.stop()
		p = self.position()
		if p is not None:
			self.last_pos = p
		_thread(self.cp.stats, self._di(), 'end', None, self.last_pos)

	def leavePlayer(self):
		self._final()
		self.close()

	# subtitle overlay only while the player itself is on top (old images have no onExecEnd → override)
	def execBegin(self):
		MoviePlayer.execBegin(self)
		if getattr(self, 'subs', None):
			self.subs.allow(True)

	def execEnd(self):
		if getattr(self, 'subs', None):
			self.subs.allow(False)
		MoviePlayer.execEnd(self)

	def leavePlayerOnExit(self):
		"""EXIT as the receiver is set up (hide the infobar / ask / leave) – MoviePlayer of the image decides"""
		try:
			return MoviePlayer.leavePlayerOnExit(self)
		except AttributeError:
			if self.shown:
				self.hide()
			else:
				self.leavePlayer()

	def leavePlayerOnExitCallback(self, answer=True):
		if answer:
			self.leavePlayer()

	def leavePlayerConfirmed(self, answer=None):
		self.leavePlayer()

	def showMovies(self):
		pass

	def _on_close(self):
		for t in (self.t_progress, self.t_subs, self.t_start):
			t.stop()
		if not self.ended:
			self.ended = True
			_thread(self.cp.stats, self._di(), 'end', None, self.last_pos)
		try:
			self.subs.hide()
			self.session.deleteDialog(self.subs)
		except Exception:
			pass

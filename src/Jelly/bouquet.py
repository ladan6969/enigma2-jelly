# -*- coding: utf-8 -*-
#
# Jelly – live TV channels of the Jellyfin server as a bouquet in the receiver's channel list, EPG imported straight
# into the receiver (eEPGCache) and channel logos (picons). Channels and programmes come from the standard Jellyfin
# API (/LiveTv/Channels, /LiveTv/Programs). A channel in the bouquet points to a small local HTTP server that, when the
# channel is zapped, opens the live stream on the Jellyfin server and redirects to it. Recording and timeshift are
# then handled by the receiver itself.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from __future__ import unicode_literals

import os
import threading
import time

from .core import PY2, log, err_text, _s
from . import net

PORT = 18891
FILE = 'userbouquet.jelly.tv'
BQ_DIR = '/etc/enigma2'
PICON_DIR = '/usr/share/enigma2/picon'
TID, ONID, NS = 0x10, 0x1, 0x6A310000     # own namespace – does not collide with DVB services
REFRESH = 4 * 3600

_server = [None]
_timer = [None]
_epg_lock = threading.Lock()


def existuje():
	return os.path.isfile(os.path.join(BQ_DIR, FILE))


def _ids(i):
	return (i + 1, TID, ONID, NS)


def _ref(i, player='1'):
	return '%s:0:1:%X:%X:%X:%X:0:0:0:' % ((player,) + _ids(i))


def _picon_name(i):
	return '1_0_1_%X_%X_%X_%X_0_0_0.png' % _ids(i)


def _main(fn, *a):
	"""run in the Enigma2 main thread (eDVBDB / eEPGCache / twisted)"""
	try:
		from twisted.internet import reactor
		reactor.callFromThread(fn, *a)
	except ImportError:
		fn(*a)


def _reload():
	try:
		from enigma import eDVBDB
		eDVBDB.getInstance().reloadBouquets()
	except Exception as e:
		log('reload bouquets: %s' % err_text(e))


def _bouquets_tv(add):
	path = os.path.join(BQ_DIR, 'bouquets.tv')
	line = '#SERVICE 1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "%s" ORDER BY bouquet' % FILE
	try:
		with open(path, 'rb') as f:
			lines = f.read().decode('utf-8', 'replace').splitlines()
	except IOError:
		lines = ['#NAME User - bouquets (TV)']
	has = any(l.startswith(line) for l in lines)
	if add == has:
		return
	lines = [l for l in lines if not l.startswith(line)]
	if add:
		lines.append(line)
	tmp = path + '.jelly'
	with open(tmp, 'wb') as f:
		f.write(('\n'.join(lines) + '\n').encode('utf-8'))
	os.rename(tmp, path)


def odebrat():
	if existuje():
		os.remove(os.path.join(BQ_DIR, FILE))
	_bouquets_tv(False)
	try:
		for f in os.listdir(PICON_DIR):
			if f.endswith('_%X_%X_%X_0_0_0.png' % (TID, ONID, NS)):
				os.remove(os.path.join(PICON_DIR, f))
	except OSError:
		pass
	_main(_reload)


def obnovit(cp):
	"""(worker thread) create / update / remove the bouquet according to the settings and the server"""
	if not cp.get_setting('enable_userbouquet'):
		odebrat()
		return
	if not cp.api.logged_in() and not cp.api.login(silent=True):
		log('bouquet: not logged in, left as it is')
		return
	if not (cp.api.get('/LiveTv/Info') or {}).get('IsEnabled'):
		log('bouquet: server has no live TV → removed')
		odebrat()
		return
	cp._kanaly_cas = 0
	cp.nacti_kanaly()
	if not cp.kanaly:
		odebrat()
		return
	player = cp.get_setting('bouquet_player') or '4097'
	out = ['#NAME Jelly']
	for i, c in enumerate(cp.kanaly):
		name = (c['name'] or '?').replace(':', ' ').replace('\n', ' ')
		url = 'http%%3a//127.0.0.1%%3a%d/jelly/%s' % (PORT, c['id'])
		out.append('#SERVICE %s%s:%s' % (_ref(i, player), url, name))
		out.append('#DESCRIPTION %s' % name)
	tmp = os.path.join(BQ_DIR, FILE + '.tmp')
	with open(tmp, 'wb') as f:
		f.write(('\n'.join(out) + '\n').encode('utf-8'))
	os.rename(tmp, os.path.join(BQ_DIR, FILE))
	_bouquets_tv(True)
	if cp.get_setting('enable_picons'):
		_picons(cp)
	_main(_reload)
	_main(start_server, cp)
	log('bouquet: %d channels' % len(cp.kanaly))


def _picons(cp):
	if not os.path.isdir(PICON_DIR):
		try:
			os.makedirs(PICON_DIR)
		except OSError:
			return
	s = net.Session()
	for i, c in enumerate(cp.kanaly):
		path = os.path.join(PICON_DIR, _picon_name(i))
		if not c.get('picon') or os.path.isfile(path):
			continue
		try:
			r = s.get(c['picon'], timeout=10)
			if r.status_code == 200 and r.content[:8] == b'\x89PNG\r\n\x1a\n':
				with open(path, 'wb') as f:
					f.write(r.content)
		except Exception:
			continue


# ── EPG ─────────────────────────────────────────────────────────────────────────────────────────
def _import(batch):
	"""(main thread) batch = [(service ref, (events…))]"""
	try:
		from enigma import eEPGCache
	except ImportError:
		return
	epg = eEPGCache.getInstance()
	for ref, events in batch:
		try:
			if hasattr(epg, 'importEvents'):
				epg.importEvents([ref], events)
			else:
				epg.importEvent(ref, events)
		except Exception as e:
			log('EPG import %s: %s' % (ref, err_text(e)))


def epg(cp):
	"""(worker thread) programmes of all channels → receiver EPG"""
	if not existuje() or not cp.kanaly:
		return
	with _epg_lock:
		try:
			days = int(cp.get_setting('xmlepg_days') or 2)
		except ValueError:
			days = 2
		od = int(time.time())
		data = cp.nacti_epg(od, od + days * 86400)
		batch = []
		for i, c in enumerate(cp.kanaly):
			ev = []
			for e in data.get(c['id'], []):
				t, d = e['title'] or '', e['desc'] or ''
				if PY2:
					t, d = _s(t), _s(d)
				ev.append((int(e['start']), int(e['end'] - e['start']), t, b'' if PY2 else '', d, 0))
			if ev:
				batch.append((_ref(i), tuple(ev)))
			if len(batch) >= 20:
				_main(_import, batch)
				batch = []
		if batch:
			_main(_import, batch)


def _thread(fn, *a):
	def run():
		try:
			fn(*a)
		except Exception as e:
			log('bouquet: %s' % err_text(e))
	t = threading.Thread(target=run, name='jelly-bouquet')
	t.setDaemon(True)
	t.start()


def epg_na_pozadi(cp):
	_thread(epg, cp)


def obnovit_na_pozadi(cp):
	def both():
		obnovit(cp)
		epg(cp)
	_thread(both, )


# ── local HTTP server: /jelly/<channel id> → 302 to the live stream ─────────────────────────────
def start_server(cp):
	"""(main thread)"""
	if _server[0] is not None:
		return
	try:
		from twisted.internet import reactor, threads
		from twisted.web import resource, server
	except ImportError:
		return

	class Kanal(resource.Resource):
		isLeaf = True

		def render_GET(self, request):
			path = request.path.decode('utf-8') if isinstance(request.path, bytes) else request.path
			cid = path.rstrip('/').rsplit('/', 1)[-1]
			d = threads.deferToThread(cp.get_url_by_channel_key, cid)

			def ok(url):
				if url:
					request.redirect(url.encode('utf-8') if not isinstance(url, bytes) else url)
				else:
					request.setResponseCode(404)
				request.finish()

			def chyba(f):
				request.setResponseCode(500)
				request.finish()
			d.addCallbacks(ok, chyba)
			return server.NOT_DONE_YET

	try:
		_server[0] = reactor.listenTCP(PORT, server.Site(Kanal()), interface='127.0.0.1')
		log('HTTP 127.0.0.1:%d' % PORT)
	except Exception as e:
		log('HTTP server: %s' % err_text(e))


def autostart(cp):
	"""(main thread, at GUI start) server for the bouquet + bouquet and EPG refresh every 4 hours"""
	if not cp.get_setting('enable_userbouquet'):
		return
	start_server(cp)
	try:
		from enigma import eTimer
	except ImportError:
		return
	t = eTimer()
	try:
		t.callback.append(lambda: (obnovit_na_pozadi(cp), t.start(REFRESH * 1000, True)))
	except AttributeError:
		t_conn = t.timeout.connect(lambda: (obnovit_na_pozadi(cp), t.start(REFRESH * 1000, True)))
		_timer.append(t_conn)
	_timer[0] = t
	t.start(90 * 1000, True)     # first refresh 1.5 min after start (network up)

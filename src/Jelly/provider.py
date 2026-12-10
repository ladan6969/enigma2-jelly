# -*- coding: utf-8 -*-
#
# Jelly – menu a přehrávání.
#
# Struktura menu vychází z JellyCon (https://github.com/jellyfin/jellycon) 1.1.0, resources/lib/menu_functions.py
# (Pokračovat, Další díly, Nově přidané, knihovny a jejich podnabídky, řady a díly seriálů, hledání).
# © autoři JellyCon, © 2026 ladan6969 (převod na Enigma2). Licence GNU GPL verze 2 – viz LICENSE.
#
# Tento program je svobodný software; můžete jej šířit a/nebo upravovat podle GNU General Public License
# verze 2, jak ji zveřejnila Free Software Foundation. Program je šířen BEZ JAKÉKOLI ZÁRUKY.

from __future__ import unicode_literals

from .lang import _

import glob
from time import time
import os
import tempfile
import uuid

from .core import Provider, AddonErrorException, err_text, installed_players
from .jellyfin import JellyfinApi, ticks_to_seconds
from .abeceda import Abeceda
from . import bouquet

FIELDS = 'Overview,Genres,ProductionYear,PrimaryImageAspectRatio,MediaSourceCount,ChildCount,RecursiveItemCount'
VIDEO_TYPES = ('Movie', 'Episode', 'Video', 'MusicVideo', 'TvChannel', 'Trailer')
FOLDER_TYPES = ('BoxSet', 'Folder', 'CollectionFolder', 'Playlist', 'UserView', 'ManualPlaylistsFolder', 'PhotoAlbum')
LANG3 = {'cs': ('cs', 'cze', 'ces', 'cz'), 'sk': ('sk', 'slo', 'slk'), 'en': ('en', 'eng'), 'pl': ('pl', 'pol'), 'de': ('de', 'ger', 'deu')}


class JellyfinContentProvider(Provider, Abeceda):

	def __init__(self):
		Provider.__init__(self)
		# nevyplněný server / účet řeší průvodce v root() (jako aplikace Jellyfin na Androidu)
		self.api = JellyfinApi(self)
		# kanály živé TV do seznamu kanálů přijímače + EPG (zapíná se v Živé TV nebo v Nastavení)
		self.kanaly = []
		self.kanaly_checksum = None
		self._kanaly_cas = 0

	def _prihlasit(self):
		"""Přihlásit uloženým účtem, jinak průvodce. → True/False"""
		if self.api.logged_in():
			return True
		chyba = ''
		if self.get_setting('server') and self.get_setting('username'):
			try:
				self.api.login()
				return True
			except Exception as e:
				chyba = err_text(e)
		return self.pruvodce(chyba)

	def pruvodce(self, chyba='', znovu=False):
		""" server → jméno → heslo → přihlásit (při chybě znovu s vyplněnými hodnotami). Zrušení = False."""
		server = self.get_setting('server') or ''
		jmeno = self.get_setting('username') or ''
		while True:
			if chyba:
				self.show_error(chyba, noexit=True)
			s = self.get_text_input(_('Adresa serveru Jellyfin (např. 192.168.1.10:8096 nebo jelly.example.cz)'), server)
			s = (s or '').strip()
			if not s:                     # Exit na klávesnici vrací prázdný text = zrušit
				return False
			url, nazev = self.api.najdi_server(s)
			if not url:
				chyba, server = _('Na adrese „%s“ server Jellyfin neodpovídá. Zkontrolujte adresu (případně i port, obvykle 8096).') % s, s
				continue
			server = url
			u = self.get_text_input(_('Uživatel na serveru %s') % nazev, jmeno)
			jmeno = (u or '').strip()
			if not jmeno:
				return False
			h = self.get_text_input(_('Heslo uživatele %s') % jmeno, '')
			h = h or ''                   # prázdné heslo je platné (uživatel Jellyfinu bez hesla)
			self.set_setting('server', url)
			self.set_setting('username', jmeno)
			self.set_setting('password', h)
			self.save_cached_data('login', {})
			self.api.token = None
			try:
				self.api.login()
				self._ucty()               # nový účet do seznamu uložených
				return True
			except Exception as e:
				chyba = err_text(e)

	# ── víc uložených serverů / účtů Jellyfin a přepínání mezi nimi ──
	def _ucty(self):
		"""seznam uložených účtů; aktuální účet z Nastavení se do něj doplní sám (i s názvem serveru po přihlášení)"""
		ucty = (self.load_cached_data('ucty') or {}).get('ucty') or []
		s, u, h = self.get_setting('server') or '', self.get_setting('username') or '', self.get_setting('password') or ''
		zmena = False
		if s and u:
			x = next((x for x in ucty if x.get('server') == s and x.get('username') == u), None)
			if x is None:
				ucty.append({'server': s, 'username': u, 'password': h, 'nazev': self.api.server_name or ''})
				zmena = True
			else:
				if self.api.server_name and x.get('nazev') != self.api.server_name and self.api.server == s:
					x['nazev'] = self.api.server_name
					zmena = True
				if x.get('password') != h:
					x['password'] = h
					zmena = True
		if zmena:
			self.save_cached_data('ucty', {'ucty': ucty})
		return ucty

	def list_ucty(self):
		ucty = self._ucty()
		akt = (self.get_setting('server'), self.get_setting('username'))
		for i, x in enumerate(ucty):
			jm = u'%s @ %s' % (x.get('username'), x.get('nazev') or x.get('server'))
			menu = self.create_ctx_menu()
			menu.add_menu_item(_('Odebrat ze seznamu'), cmd=self.ucet_odebrat, i=i)
			if (x.get('server'), x.get('username')) == akt:
				self.add_dir(jm + _('  (přihlášen)'), info_labels={'plot': x.get('server')}, menu=menu, cmd=self.do_nothing)
			else:
				self.add_dir(jm, info_labels={'plot': x.get('server') + _('\n\nOK = přepnout na tento účet')}, menu=menu, cmd=self.ucet_prepnout, i=i)
		self.add_dir(_('Přidat server nebo účet'), cmd=self.zmenit_ucet)

	def ucet_prepnout(self, i):
		ucty = self._ucty()
		if not (0 <= i < len(ucty)):
			return
		x = ucty[i]
		puvodni = (self.get_setting('server'), self.get_setting('username'), self.get_setting('password'))
		self.set_setting('server', x.get('server'))
		self.set_setting('username', x.get('username'))
		self.set_setting('password', x.get('password') or '')
		self.save_cached_data('login', {})
		self.api.token = None
		self.api.user_id = None
		try:
			self.api.login()
		except Exception as e:
			# nepovedlo se – zpět na původní účet, ať doplněk zůstane použitelný
			self.set_setting('server', puvodni[0]); self.set_setting('username', puvodni[1]); self.set_setting('password', puvodni[2] or '')
			self.save_cached_data('login', {})
			self.api.token = None
			raise AddonErrorException(_('Přihlášení k %s se nepovedlo: %s') % (x.get('nazev') or x.get('server'), err_text(e)))
		self._kanaly_cas = 0
		self.kanaly = []
		if self.get_setting('enable_userbouquet'):
			bouquet.obnovit_na_pozadi(self)     # bouquet a EPG pro nový server (bez živé TV se odebere)
		self.go_root()

	def ucet_odebrat(self, i):
		ucty = self._ucty()
		if 0 <= i < len(ucty):
			x = ucty.pop(i)
			self.save_cached_data('ucty', {'ucty': ucty})
			self.show_info(_('Účet %s @ %s je odebraný ze seznamu.') % (x.get('username'), x.get('nazev') or x.get('server')), noexit=True)
		self.refresh_screen()

	def zmenit_ucet(self):
		self.save_cached_data('login', {})
		self.api.token = None
		if self.pruvodce():
			self.go_root()     # hlavní nabídka hned po přihlášení

	def uid(self):
		if not self.api.logged_in():
			self.api.login()
		return self.api.user_id

	def page_size(self):
		try:
			return int(self.get_setting('page_size') or 100)
		except Exception:
			return 100

	# ##############################################################################################
	def root(self):
		if not self._prihlasit():
			self.add_dir(_('Přihlásit se k serveru Jellyfin'), cmd=self.zmenit_ucet)
			return
		uid = self.uid()
		# Pokračovat, Další díly a Doporučujeme jen když v nich server něco má (3 malé dotazy)
		if self._ma_neco('/Users/%s/Items/Resume' % uid, MediaTypes='Video', Recursive='true'):
			self.add_dir(_('Pokračovat ve sledování'), cmd=self.list_query, path='/Users/%s/Items/Resume' % uid,
						  params={'MediaTypes': 'Video', 'Recursive': 'true'}, paged=False)
		if self._ma_neco('/Shows/NextUp', UserId=uid):
			self.add_dir(_('Další díly'), cmd=self.list_query, path='/Shows/NextUp', params={'UserId': uid}, paged=False)
		self.add_dir(_('Nově přidané'), cmd=self.list_latest, parent_id=None)
		if self._ma_neco('/Items/Suggestions', '/Users/%s/Suggestions' % uid, UserId=uid, Type='Movie,Series'):
			self.add_dir(_('Doporučujeme'), cmd=self.list_doporucene)      # 
		try:
			views = self.api.get('/Users/%s/Views' % uid).get('Items') or []
		except AddonErrorException:
			views = []
		for v in views:
			if v.get('CollectionType') in ('music', 'books', 'photos', 'livetv', 'playlists'):
				continue
			self.add_dir(v.get('Name') or '?', img=self.api.image(v.get('Id'), (v.get('ImageTags') or {}).get('Primary')),
						 cmd=self.list_view, view_id=v.get('Id'), ctype=v.get('CollectionType') or '')
		try:                                    # živá TV, když ji server má (Jellyfin s tunerem)
			if (self.api.get('/LiveTv/Info') or {}).get('IsEnabled'):
				self.add_dir(_('Živá TV'), cmd=self.list_zive)
		except Exception:
			pass
		self.add_dir(_('Oblíbené'), cmd=self.list_query, path='/Users/%s/Items' % uid,
					 params={'Filters': 'IsFavorite', 'Recursive': 'true', 'IncludeItemTypes': 'Movie,Series,Episode,Video,BoxSet',
							 'SortBy': 'SortName'})
		self.add_search_dir(_('Hledat'))
		jm = self.api.user_name or ''
		if self.api.server_name:
			jm += ' @ ' + self.api.server_name
		self._ucty()                                   # aktuální účet do seznamu (i s názvem serveru)
		self.add_dir(_('Přihlášen: ') + jm, info_labels={'plot': self.api.server + _('\n\nOK = přepnout na jiný uložený server nebo účet')}, cmd=self.list_ucty)
		self.add_dir(_('Servery a účty (přepnout, přidat)'), cmd=self.list_ucty)
		self.add_settings_dir(_('Nastavení'))

	def _ma_neco(self, path, nahradni=None, **params):
		""" vrátí server pro dotaz aspoň jednu položku? (chyba / nepodporováno = ne)"""
		params.update({'Limit': 1, 'EnableImages': 'false', 'EnableUserData': 'false', 'Fields': ''})
		for cesta in ([path, nahradni] if nahradni else [path]):
			try:
				d = self.api.get(cesta, **params)
			except AddonErrorException:
				continue
			return bool(d if isinstance(d, list) else (d or {}).get('Items'))
		return False

	def do_nothing(self):
		return

	# ##############################################################################################
	def list_view(self, view_id, ctype):
		uid = self.uid()
		base = '/Users/%s/Items' % uid
		typ = {'movies': 'Movie', 'tvshows': 'Series', 'boxsets': 'BoxSet', 'homevideos': None, 'musicvideos': 'MusicVideo'}.get(ctype)
		if ctype in ('movies', 'tvshows'):
			p = {'ParentId': view_id, 'IncludeItemTypes': typ, 'Recursive': 'true'}
			self.add_dir(_('Vše (A–Z)'), cmd=self.list_query, path=base, params=dict(p, SortBy='SortName', SortOrder='Ascending'))
			self.add_dir(_('Abecedně (A → AH → AHO…)'), cmd=self.list_abeceda, view_id=view_id, typ=typ)   # 
			self.add_dir(_('Nově přidané'), cmd=self.list_latest, parent_id=view_id)
			if ctype == 'movies':
				self.add_dir(_('Rozkoukané'), cmd=self.list_query, path='/Users/%s/Items/Resume' % uid,
							 params={'ParentId': view_id, 'Recursive': 'true', 'MediaTypes': 'Video'}, paged=False)
			else:
				self.add_dir(_('Další díly'), cmd=self.list_query, path='/Shows/NextUp', params={'UserId': uid, 'ParentId': view_id}, paged=False)
			self.add_dir(_('Nezhlédnuté'), cmd=self.list_query, path=base, params=dict(p, Filters='IsUnplayed', SortBy='SortName'))
			self.add_dir(_('Oblíbené'), cmd=self.list_query, path=base, params=dict(p, Filters='IsFavorite', SortBy='SortName'))
			self.add_dir(_('Podle hodnocení'), cmd=self.list_query, path=base, params=dict(p, SortBy='CommunityRating,SortName', SortOrder='Descending'))
			self.add_dir(_('Podle roku'), cmd=self.list_query, path=base, params=dict(p, SortBy='ProductionYear,SortName', SortOrder='Descending'))
			self.add_dir(_('Žánry'), cmd=self.list_genres, view_id=view_id, typ=typ)
		else:
			self.list_query(path=base, params={'ParentId': view_id, 'SortBy': 'IsFolder,SortName' if typ is None else 'SortName',
											   'IncludeItemTypes': typ, 'Recursive': 'true' if typ else None})

	# ── kanály s právě běžícím pořadem, program kanálu, přehrání živě ──
	def _cas(self, iso):
		"""ISO čas Jellyfinu (UTC) → místní HH:MM"""
		try:
			import calendar, time as _t
			z = (iso or '')[:19]
			return _t.strftime('%H:%M', _t.localtime(calendar.timegm(_t.strptime(z, '%Y-%m-%dT%H:%M:%S'))))
		except Exception:
			return ''

	# ── kanály a EPG pro bouquet (volá generátor na pozadí) ──
	def kanaly_prihlasit(self):
		try:
			if not self.api.logged_in():
				if not self.api.login(silent=True):
					return False
			return bool((self.api.get('/LiveTv/Info') or {}).get('IsEnabled'))
		except Exception as e:
			self.log_error('bouquet – přihlášení: %s' % e)
			return False

	def nacti_kanaly(self):
		import hashlib
		if self.kanaly and time() - self._kanaly_cas < 3600:
			return
		vse, start = [], 0
		while True:          # po stránkách – některé servery vrátí najednou nejvýš 500 položek
			d = self.api.get('/LiveTv/Channels', UserId=self.api.user_id, EnableImageTypes='Primary', ImageTypeLimit=1, StartIndex=start, Limit=500)
			dav = d.get('Items') or []
			vse += dav
			start += len(dav)
			if not dav or start >= int(d.get('TotalRecordCount') or 0) or start > 5000:
				break
		out = []
		for c in vse:
			if not c.get('Id'):
				continue
			out.append({'id': c['Id'], 'name': (c.get('Name') or '?').strip(),
						'picon': self.api.image(c['Id'], (c.get('ImageTags') or {}).get('Primary'), width=220, fmt='Png') if (c.get('ImageTags') or {}).get('Primary') else None})
		self.kanaly = out
		self.kanaly_checksum = hashlib.md5('|'.join(c['id'] + c['name'] for c in out).encode('utf-8')).hexdigest()
		self._kanaly_cas = time()

	def nacti_epg(self, fromts, tots):
		"""pořady všech kanálů v rozsahu → {id kanálu: [{start, end, title, desc}]} – po dnech, ať odpovědi nejsou obří"""
		import calendar, time as _t
		def ts(iso):
			try:
				return calendar.timegm(_t.strptime((iso or '')[:19], '%Y-%m-%dT%H:%M:%S'))
			except Exception:
				return 0
		iso = lambda t: _t.strftime('%Y-%m-%dT%H:%M:%SZ', _t.gmtime(t))
		out = {}
		videno = set()
		od = fromts
		while od < tots:
			do = min(tots, od + 86400)
			start = 0
			while True:
				p_od = {'MinEndDate': iso(od + 1)} if od == fromts else {'MinStartDate': iso(od)}     # první den i právě běžící pořady
				d = self.api.get('/LiveTv/Programs', UserId=self.api.user_id, MaxStartDate=iso(do - 1), Fields='Overview',
								 EnableImages='false', EnableUserData='false', SortBy='StartDate', StartIndex=start, Limit=3000, **p_od)
				items = d.get('Items') or []
				for pr in items:
					zac, kon = ts(pr.get('StartDate')), ts(pr.get('EndDate'))
					if not pr.get('ChannelId') or not zac or kon <= zac or (pr['ChannelId'], zac) in videno:
						continue
					videno.add((pr['ChannelId'], zac))
					nazev = (pr.get('Name') or '').strip()
					if pr.get('EpisodeTitle'):
						nazev += ' – ' + pr['EpisodeTitle'].strip()
					out.setdefault(pr['ChannelId'], []).append({'start': zac, 'end': kon, 'title': nazev, 'desc': (pr.get('Overview') or '').strip()})
				start += len(items)
				if len(items) < 3000 or start >= int(d.get('TotalRecordCount') or 0):
					break
			od = do
		self.log_info('bouquet – EPG: %d kanálů, %d pořadů' % (len(out), sum(len(v) for v in out.values())))
		return out

	def get_url_by_channel_key(self, channel_key):
		"""kanál z bouquetu → adresa živého streamu (volá http_handler při přepnutí kanálu v přijímači)"""
		try:
			if not self.api.logged_in():
				self.api.login(silent=True)
			# stejný stream jako Živá TV v doplňku (HLS / přímý ze serveru) – souvislý TS ze /stream.ts Enigma2 nepřehrála
			pi = self.api.playback_info(channel_key, None)
			zdroje = pi.get('MediaSources') or []
			if not zdroje:
				return None
			url, _m = self.api.play_url(channel_key, zdroje[0], pi.get('PlaySessionId'), None, zive=True)
			return url
		except Exception as e:
			self.log_error('bouquet – stream kanálu %s: %s' % (channel_key, e))
			return None

	def bouquet_zapnout(self, zapnout):
		"""bouquet vytvoří / odebere hned (ne až na pozadí) a potvrdí výsledek; EPG se doplní na pozadí"""
		self.set_setting('enable_userbouquet', bool(zapnout))
		self._kanaly_cas = 0
		try:
			bouquet.obnovit(self)
		except Exception as e:
			self.log_exception()
			raise AddonErrorException(_('Bouquet se nepodařilo %s: %s') % (_('vytvořit') if zapnout else _('odebrat'), err_text(e)))
		if zapnout:
			if not bouquet.existuje():
				raise AddonErrorException(_('Bouquet se nepodařilo vytvořit – server živou TV nevrátil (je účet přihlášený a má server zapnutou živou TV?).'))
			bouquet.epg_na_pozadi(self)
			self.show_info(_('Bouquet „%s“ je vytvořený: %d kanálů v seznamu kanálů přijímače.\nEPG se doplní na pozadí do pár minut.\n\nNahrávání (REC, časovač z EPG) obstará přijímač – místo uložení nastavíte v Menu → Nastavení → Nahrávání a přehrávání. Pauza živého vysílání funguje, dokud ji server Jellyfin udrží.') % (self.name, len(self.kanaly)), noexit=True)
		else:
			self.show_info(_('Bouquet „%s“ je odebraný ze seznamu kanálů přijímače.') % self.name if not bouquet.existuje()
						   else _('Bouquet „%s“ se nepodařilo odebrat.') % self.name, noexit=True)

	def bouquet_obnovit(self):
		self._kanaly_cas = 0
		bouquet.obnovit(self)
		bouquet.epg_na_pozadi(self)
		self.show_info(_('Bouquet „%s“ je aktualizovaný: %d kanálů. EPG se obnoví na pozadí.') % (self.name, len(self.kanaly)), noexit=True)

	def list_zive(self, page=0):
		uid = self.uid()
		n = self.page_size()
		if page == 0:
			if self.get_setting('enable_userbouquet'):
				self.add_dir(_('Aktualizovat kanály a EPG v seznamu kanálů přijímače'), cmd=self.bouquet_obnovit)
				self.add_dir(_('Odebrat kanály ze seznamu kanálů přijímače'), cmd=self.bouquet_zapnout, zapnout=False)
			else:
				self.add_dir(_('Přidat kanály do seznamu kanálů přijímače (bouquet + EPG, nahrávání)'),
							 info_labels={'plot': _('Kanály se objeví v běžném seznamu kanálů přijímače i s EPG. Nahrávání (REC, z EPG) pak řeší přijímač sám.')},
							 cmd=self.bouquet_zapnout, zapnout=True)
		d = self.api.get('/LiveTv/Channels', UserId=uid, AddCurrentProgram='true', StartIndex=page * n, Limit=n,
						 Fields='Overview', EnableImageTypes='Primary', ImageTypeLimit=1)   # pořadí kanálů ze serveru (čísla kanálů)
		for c in d.get('Items') or []:
			cp = c.get('CurrentProgram') or {}
			nazev = (c.get('Name') or '?').strip()
			if c.get('ChannelNumber'):
				nazev = '%s  %s' % (c['ChannelNumber'], nazev)
			il = {'plot': ''}
			if cp.get('Name'):
				nazev += '  –  %s (%s–%s)' % (cp['Name'], self._cas(cp.get('StartDate')), self._cas(cp.get('EndDate')))
				il['plot'] = (cp.get('Overview') or '').strip()
			menu = self.create_ctx_menu()
			menu.add_menu_item(_('Program kanálu'), cmd=self.list_program, channel_id=c.get('Id'), nazev=c.get('Name') or '')
			menu.add_media_menu_item(_('Přehrát v jiné kvalitě…'), cmd=self.play_jina_kvalita, channel_id=c.get('Id'), name=c.get('Name') or '')
			if len(installed_players()) > 1:
				menu.add_media_menu_item(_('Přehrát jiným přehrávačem…'), cmd=self.play_jiny_prehravac, channel_id=c.get('Id'), name=c.get('Name') or '')
			self.add_video(nazev, img=self._img(c), info_labels=il, menu=menu, cmd=self.play_kanal, channel_id=c.get('Id'), name=c.get('Name') or '')
		total = int(d.get('TotalRecordCount') or 0)
		if total > (page + 1) * n:
			self.add_next(cmd=self.list_zive, page_info=(page + 2, (total + n - 1) // n), page=page + 1)

	def list_program(self, channel_id, nazev=''):
		import time as _t
		od = _t.strftime('%Y-%m-%dT%H:%M:%SZ', _t.gmtime(_t.time() - 3 * 3600))
		d = self.api.get('/LiveTv/Programs', UserId=self.uid(), ChannelIds=channel_id, MaxStartDate=_t.strftime('%Y-%m-%dT%H:%M:%SZ', _t.gmtime(_t.time() + 24 * 3600)),
						 MinEndDate=od, SortBy='StartDate', Limit=80, Fields='Overview')
		for pr in d.get('Items') or []:
			t = '%s  %s' % (self._cas(pr.get('StartDate')), (pr.get('Name') or '?').strip())
			self.add_video(t, info_labels={'plot': (pr.get('Overview') or '').strip()}, cmd=self.play_kanal, channel_id=channel_id, name=nazev)

	KVALITY = [(None, 'Originál (bez překódování)'), (20000000, u'20 Mbit/s (1080p)'), (10000000, u'10 Mbit/s (1080p)'), (8000000, u'8 Mbit/s (720p)'),
			   (4000000, u'4 Mbit/s (720p)'), (2000000, u'2 Mbit/s (480p)'), (1000000, u'1 Mbit/s (360p)')]

	def _kvalita(self):
		""" výchozí kvalita z Nastavení → None (originál) nebo datový tok"""
		k = self.get_setting('kvalita') or 'orig'
		try:
			return None if k == 'orig' else int(k)
		except Exception:
			return None

	def _vyber_kvalitu(self):
		"""→ (True, bitrate) nebo (False, None) při zrušení"""
		vychozi = self._kvalita()
		sel = next((i for i, (b, _x) in enumerate(self.KVALITY) if b == vychozi), 0)
		i = self.get_list_input([_(t) for _x, t in self.KVALITY], _('Kvalita přehrávání'), selection=sel)
		if i is None or i < 0:
			return False, None
		return True, self.KVALITY[i][0]

	def play_jina_kvalita(self, item_id=None, channel_id=None, name=''):
		ok, b = self._vyber_kvalitu()
		if not ok:
			return
		if channel_id:
			return self.play_kanal(channel_id, name, bitrate=b, vybrano=True)
		return self.play_item(item_id, name, bitrate=b, vybrano=True)

	def play_jiny_prehravac(self, item_id=None, channel_id=None, name=''):
		"""přehrát jednou jiným přehrávačem (výchozí zůstává v Nastavení)"""
		from .core import installed_players, player_name
		ids = installed_players()
		if len(ids) < 2:
			self.show_info(_('V přijímači je jen přehrávač 4097. Další (exteplayer3, gstplayer) přidá doplněk ServiceApp.'), noexit=True)
			return
		i = self.get_list_input([player_name(p) for p in ids], _('Přehrát přehrávačem'), selection=ids.index(self.get_setting('player')) if self.get_setting('player') in ids else 0)
		if i is None or i < 0:
			return
		self._res.player_id = ids[i]
		if channel_id:
			return self.play_kanal(channel_id, name)
		return self.play_item(item_id, name)

	def play_kanal(self, channel_id, name='', bitrate=None, vybrano=False):
		uid = self.uid()
		if not vybrano:
			bitrate = self._kvalita()
		pi = self.api.playback_info(channel_id, bitrate)
		zdroje = pi.get('MediaSources') or []
		if not zdroje:
			raise AddonErrorException(_('Kanál teď nejde přehrát'))
		src = zdroje[0]
		url, metoda = self.api.play_url(channel_id, src, pi.get('PlaySessionId'), bitrate, zive=True)
		data_item = {'item_id': channel_id, 'source_id': src.get('Id'), 'play_session_id': pi.get('PlaySessionId'), 'play_method': metoda,
					 'live_stream_id': src.get('LiveStreamId')}
		self.add_play(name or _('Živě'), url, data_item=data_item, live=True,
					  settings={'lang_priority': list(LANG3.get(self.get_setting('lang') or 'cs', ('cs',))), 'subs_autostart': False})

	def list_genres(self, view_id, typ):
		uid = self.uid()
		d = self.api.get('/Genres', UserId=uid, ParentId=view_id, IncludeItemTypes=typ, SortBy='SortName')
		items = d.get('Items') or []
		if not items:
			self.add_dir(_('(žánry server nenabízí)'), cmd=self.do_nothing)
		for g in items:
			self.add_dir(g.get('Name') or '?', cmd=self.list_query, path='/Users/%s/Items' % uid,
						 params={'ParentId': view_id, 'IncludeItemTypes': typ, 'Recursive': 'true', 'GenreIds': g.get('Id'), 'SortBy': 'SortName'})

	def list_doporucene(self):
		""" Items/Suggestions – standardní doporučení Jellyfinu """
		uid = self.uid()
		p = dict(UserId=uid, Type='Movie,Series', Limit=40, EnableTotalRecordCount='false', Fields=FIELDS, EnableImageTypes='Primary,Thumb', ImageTypeLimit=1)
		try:
			d = self.api.get('/Items/Suggestions', **p)
		except AddonErrorException:
			d = self.api.get('/Users/%s/Suggestions' % uid, **p)      # starší servery (10.8)
		items = d if isinstance(d, list) else (d.get('Items') or [])
		if not items:
			self.add_dir(_('(server zatím nic nedoporučuje)'), cmd=self.do_nothing)
		self.add_items(items, mixed=True)

	# ── herci a režie titulu → jejich filmy a seriály na serveru ──
	def list_lide(self, item_id):
		uid = self.uid()
		it = self.api.get('/Users/%s/Items/%s' % (uid, item_id), Fields='People')
		lide = it.get('People') or []
		if not lide and it.get('SeriesId'):
			lide = self.api.get('/Users/%s/Items/%s' % (uid, it['SeriesId']), Fields='People').get('People') or []
		lide = [o for o in lide if o.get('Id') and o.get('Type') in ('Actor', 'Director', 'GuestStar', 'Writer', 'Producer')]
		lide.sort(key=lambda o: {'Director': 0, 'Actor': 1, 'GuestStar': 2}.get(o.get('Type'), 3))
		if not lide:
			self.add_dir(_('(server u titulu herce neuvádí)'), cmd=self.do_nothing)
		for o in lide[:30]:
			role = o.get('Role') or ''
			if o.get('Type') == 'Director':
				role = _('režie')
			elif o.get('Type') in ('Writer', 'Producer'):
				role = {'Writer': _('scénář'), 'Producer': _('produkce')}[o['Type']]
			nazev = o.get('Name') or '?'
			if role:
				nazev += '  –  ' + role
			self.add_dir(nazev, img=self.api.image(o['Id'], o.get('PrimaryImageTag')) if o.get('PrimaryImageTag') else None,
						 cmd=self.list_osoba, person_id=o['Id'])

	def list_osoba(self, person_id, page=0):
		self.list_query(path='/Users/%s/Items' % self.uid(), page=page,
						params={'PersonIds': person_id, 'Recursive': 'true', 'IncludeItemTypes': 'Movie,Series',
								'SortBy': 'ProductionYear,SortName', 'SortOrder': 'Descending'})

	def list_latest(self, parent_id=None):
		d = self.api.get('/Users/%s/Items/Latest' % self.uid(), ParentId=parent_id, Limit=60, Fields=FIELDS, GroupItems='true',
						 EnableImageTypes='Primary,Thumb', ImageTypeLimit=1)
		self.add_items(d if isinstance(d, list) else d.get('Items') or [], mixed=True)

	def list_query(self, path, params=None, page=0, paged=True):
		p = dict(params or {})
		p.update({'Fields': FIELDS, 'EnableImageTypes': 'Primary,Thumb', 'ImageTypeLimit': 1})
		n = self.page_size()
		if paged:
			p.update({'StartIndex': page * n, 'Limit': n})
		else:
			p.setdefault('Limit', 100)
		d = self.api.get(path, **p)
		items = d if isinstance(d, list) else (d.get('Items') or [])
		self.add_items(items, mixed=True)
		total = 0 if isinstance(d, list) else int(d.get('TotalRecordCount') or 0)
		if paged and total > (page + 1) * n:
			self.add_next(cmd=self.list_query, page_info=(page + 2, (total + n - 1) // n), path=path, params=params, page=page + 1, paged=True)

	# ##############################################################################################
	def search(self, keyword, search_id=''):
		d = self.api.get('/Users/%s/Items' % self.uid(), searchTerm=keyword, Recursive='true', Limit=100, Fields=FIELDS,
						 IncludeItemTypes='Movie,Series,Episode,Video,BoxSet', EnableImageTypes='Primary', ImageTypeLimit=1)
		self.add_items(d.get('Items') or [], mixed=True)

	# ##############################################################################################
	def list_seasons(self, series_id):
		d = self.api.get('/Shows/%s/Seasons' % series_id, UserId=self.uid(), Fields=FIELDS)
		items = d.get('Items') or []
		if len(items) == 1:          # jediná řada → rovnou díly
			return self.list_episodes(series_id, items[0].get('Id'))
		self.add_items(items)

	def list_episodes(self, series_id, season_id):
		d = self.api.get('/Shows/%s/Episodes' % series_id, UserId=self.uid(), SeasonId=season_id, Fields=FIELDS,
						 EnableImageTypes='Primary,Thumb', ImageTypeLimit=1)
		self.add_items(d.get('Items') or [])

	def list_children(self, parent_id):
		self.list_query(path='/Users/%s/Items' % self.uid(), params={'ParentId': parent_id, 'SortBy': 'IsFolder,SortName'})

	# ##############################################################################################
	def _img(self, it):
		tags = it.get('ImageTags') or {}
		if tags.get('Primary'):
			return self.api.image(it.get('Id'), tags['Primary'])
		if it.get('Type') == 'Episode' and it.get('SeriesId'):
			return self.api.image(it['SeriesId'], it.get('SeriesPrimaryImageTag'))
		if it.get('Type') == 'Season' and it.get('SeriesId'):
			return self.api.image(it['SeriesId'], it.get('SeriesPrimaryImageTag'))
		if tags.get('Thumb'):
			return self.api.image(it.get('Id'), tags['Thumb'], 'Thumb')
		return None

	def _title(self, it, mixed):
		t = it.get('Type')
		name = (it.get('Name') or '?').strip()
		if t == 'Episode':
			s, e = it.get('ParentIndexNumber'), it.get('IndexNumber')
			kod = ('S%02dE%02d' % (s, e)) if s is not None and e is not None else (('%d.' % e) if e is not None else '')
			if mixed and it.get('SeriesName'):
				name = '%s – %s %s' % (it['SeriesName'], kod, name)
			elif kod and not name[:1].isdigit():       # „1. epizoda“ už číslo má
				name = '%s %s' % (('%d.' % e) if e is not None else kod, name)
		elif it.get('ProductionYear') and t in ('Movie', 'Series', 'Video', 'BoxSet'):
			name = '%s (%s)' % (name, it['ProductionYear'])
		ud = it.get('UserData') or {}
		if ud.get('Played'):
			name += ' *'
		elif int(ud.get('PlayedPercentage') or 0) >= 1 and t in VIDEO_TYPES:
			name += ' [%d %%]' % int(ud['PlayedPercentage'])
		elif t in ('Series', 'Season') and ud.get('UnplayedItemCount'):
			name += ' (%d)' % int(ud['UnplayedItemCount'])
		return name

	def _labels(self, it):
		il = {'plot': it.get('Overview') or ''}
		if it.get('ProductionYear'):
			il['year'] = it['ProductionYear']
		if it.get('RunTimeTicks'):
			il['duration'] = ticks_to_seconds(it['RunTimeTicks'])
		if it.get('CommunityRating'):
			try:
				il['rating'] = float(it['CommunityRating'])
			except Exception:
				pass
		if it.get('Genres'):
			il['genre'] = ', '.join(it['Genres'])
		return il

	def _menu(self, it):
		menu = self.create_ctx_menu()
		ud = it.get('UserData') or {}
		if it.get('Type') in VIDEO_TYPES + ('Series', 'Season'):
			if ud.get('Played'):
				menu.add_menu_item(_('Označit jako nezhlédnuté'), cmd=self.set_played, item_id=it.get('Id'), played=False)
			else:
				menu.add_menu_item(_('Označit jako zhlédnuté'), cmd=self.set_played, item_id=it.get('Id'), played=True)
		if ud.get('IsFavorite'):
			menu.add_menu_item(_('Odebrat z oblíbených'), cmd=self.set_favorite, item_id=it.get('Id'), fav=False)
		else:
			menu.add_menu_item(_('Přidat do oblíbených'), cmd=self.set_favorite, item_id=it.get('Id'), fav=True)
		if it.get('Type') == 'Episode' and it.get('SeriesId'):
			menu.add_menu_item(_('Přejít na seriál'), cmd=self.list_seasons, series_id=it['SeriesId'])
		if it.get('Type') in ('Movie', 'Series', 'Episode', 'Season'):
			menu.add_menu_item(_('Herci a režie'), cmd=self.list_lide, item_id=it.get('Id'))      # 
		if it.get('Type') in VIDEO_TYPES:
			if len(installed_players()) > 1:
				menu.add_media_menu_item(_('Přehrát jiným přehrávačem…'), cmd=self.play_jiny_prehravac, item_id=it.get('Id'), name=self._title(dict(it, UserData={}), True))
			menu.add_media_menu_item(_('Přehrát v jiné kvalitě…'), cmd=self.play_jina_kvalita, item_id=it.get('Id'), name=self._title(dict(it, UserData={}), True))
		return menu

	def add_items(self, items, mixed=False):
		for it in items:
			t = it.get('Type')
			title, img, il, menu = self._title(it, mixed), self._img(it), self._labels(it), self._menu(it)
			if t == 'Series':
				self.add_dir(title, img=img, info_labels=il, menu=menu, cmd=self.list_seasons, series_id=it.get('Id'))
			elif t == 'Season':
				self.add_dir(title, img=img, info_labels=il, menu=menu, cmd=self.list_episodes, series_id=it.get('SeriesId'), season_id=it.get('Id'))
			elif t in VIDEO_TYPES:
				self.add_video(title, img=img, info_labels=il, menu=menu, cmd=self.play_item, item_id=it.get('Id'),
							   name=self._title(dict(it, UserData={}), mixed))
			elif t in FOLDER_TYPES or it.get('IsFolder'):
				self.add_dir(title, img=img, info_labels=il, menu=menu, cmd=self.list_children, parent_id=it.get('Id'))

	# ##############################################################################################
	def set_played(self, item_id, played):
		path = '/Users/%s/PlayedItems/%s' % (self.uid(), item_id)
		self.api.post(path) if played else self.api.delete(path)
		self.refresh_screen()

	def set_favorite(self, item_id, fav):
		path = '/Users/%s/FavoriteItems/%s' % (self.uid(), item_id)
		self.api.post(path) if fav else self.api.delete(path)
		self.refresh_screen()

	# ##############################################################################################
	def _pick_sub(self, subs, audio_langs):
		""" → (adresa titulků, zapnout hned) – titulky se předají vždy (dají se zapnout ručně), automaticky podle nastavení """
		lang = self.get_setting('lang') or 'cs'
		chci = LANG3.get(lang, (lang,))
		dab = any(a in chci for a in audio_langs)
		mode = self.get_setting('subs_autostart') or 'undubbed'
		kand = [s for s in subs if s['lang'] in chci] or [s for s in subs if s['lang'] in LANG3['cs'] + LANG3['sk']] or subs
		if not kand:
			return None, False
		forced = [s for s in kand if s['forced']]
		full = [s for s in kand if not s['forced']] or kand
		if dab:                      # dabing → automaticky jen „cizí pasáže“ (forced), celé titulky jen při volbě Vždy
			if forced and mode != 'always':
				return forced[0]['url'], mode != 'never'
			return full[0]['url'], mode == 'always'
		return full[0]['url'], mode != 'never'

	def _sub_file(self, url):
		""" Stáhne titulky a ověří, že mají skutečný obsah – SubsSupport v Enigmě2 při prázdném nebo vadném souboru
		shodí celé GUI . → cesta k místnímu souboru nebo None """
		if not url:
			return None
		try:
			r = self.api.req.get(url, timeout=(10, 20))
			if r.status_code != 200 or not r.content:
				return None
			raw = r.content
			for enc in ('utf-8-sig', 'cp1250', 'latin-1'):
				try:
					txt = raw.decode(enc)
					break
				except Exception:
					continue
			bloky = [b for b in txt.replace('\r', '').split('\n\n') if '-->' in b]
			s_textem = [b for b in bloky if len([l for l in b.split('\n') if l.strip() and '-->' not in l and not l.strip().isdigit()]) > 0]
			if len(s_textem) < 3:
				return None
			path = os.path.join(tempfile.gettempdir(), 'jellyfin_sub_%s.srt' % uuid.uuid4().hex[:8])
			with open(path, 'wb') as f:
				f.write(txt.encode('utf-8'))
			return path
		except Exception:
			self.log_exception()
			return None

	def _popis_verze(self, src):
		"""Řádek verze: název ze serveru (zdroj · kvalita · jazyk), kodek, velikost, soubor – jako v aplikaci Jellyfin"""
		streams = src.get('MediaStreams') or []
		v = next((x for x in streams if x.get('Type') == 'Video'), {})
		casti = [(src.get('Name') or '').strip()]
		kodek = (v.get('Codec') or '').upper()
		if kodek and kodek.lower() not in casti[0].lower():
			casti.append(kodek)
		if src.get('Size'):
			casti.append('%.1f GB' % (float(src['Size']) / 1e9))
		cesta = (src.get('Path') or '').replace('\\', '/')
		soubor = '' if ('://' in cesta or '?' in cesta) else os.path.basename(cesta)   # adresa streamu (i s klíčem) do popisu nepatří
		if soubor and soubor not in casti[0]:
			casti.append(soubor)
		return u' · '.join(x for x in casti if x)

	# ── další díly v playlistu ve verzi nejpodobnější té, kterou divák zvolil u prvního dílu ──
	def _verze_rysy(self, src):
		"""verze → {zdroj, vyska, jazyk, kodek} z názvu verze („Webshare 1080p · CZ dabing“) a jejích stop – umí každý Jellyfin"""
		import re
		jm = (src.get('Name') or '').strip()
		casti = [c.strip().lower() for c in jm.split(u'·') if c.strip()]
		streams = src.get('MediaStreams') or []
		v = next((x for x in streams if x.get('Type') == 'Video'), {})
		m = re.search(r'(\d{3,4})p', jm)
		vyska = int(v.get('Height') or 0) or (int(m.group(1)) if m else 0)
		zdroj = re.split(r'[\s·]+', casti[0])[0] if casti else ''
		jazyk = [c for c in casti[1:] if not re.match(r'^(\d{3,4}p|h26[45]|hevc|avc|x26[45]|[\d.,]+ ?[gm]b)$', c)]
		if not jazyk:
			jazyk = sorted(set((x.get('Language') or '').lower() for x in streams if x.get('Type') == 'Audio' and x.get('Language')))
		return {'zdroj': zdroj, 'vyska': vyska, 'jazyk': u','.join(jazyk), 'kodek': (v.get('Codec') or '').lower()}

	def _verze_skore(self, src, pref):
		r = self._verze_rysy(src)
		s = 0
		if pref.get('jazyk') and r['jazyk'] == pref['jazyk']:
			s += 100                                  # jazyk (CZ dabing / titulky) je nejdůležitější
		if pref.get('zdroj') and r['zdroj'] == pref['zdroj']:
			s += 60
		if pref.get('vyska') and r['vyska']:
			s += 40 - min(40, abs(r['vyska'] - pref['vyska']) // 30)
		if pref.get('kodek') and r['kodek'] == pref['kodek']:
			s += 10
		return s

	def play_item(self, item_id, name=None, bitrate=None, vybrano=False, auto=False, pref=None):
		uid = self.uid()
		it = self.api.get('/Users/%s/Items/%s' % (uid, item_id))
		title = name or it.get('Name') or ''
		if not vybrano:
			bitrate = self._kvalita()
		pi = self.api.playback_info(item_id, bitrate)
		if pi.get('ErrorCode'):
			raise AddonErrorException(_('Titul teď nejde přehrát (%s)') % pi['ErrorCode'])
		sources = pi.get('MediaSources') or []
		if not sources:
			raise AddonErrorException(_('Titul nemá žádnou verzi k přehrání'))
		psid = pi.get('PlaySessionId')
		# víc verzí → seznam k výběru .
		# V2: verze bereme i z údajů titulu (MediaSources) – některé servery v PlaybackInfo vrací jen jednu (Android je ukazuje z titulu).
		verze = sources
		vt = it.get('MediaSources') or []
		if len(vt) > len(verze):
			verze = vt
		zvolena = None
		if len(verze) > 1 and auto and pref:
			zvolena = max(verze, key=lambda x: self._verze_skore(x, pref))      # max() = při shodě první
		elif len(verze) > 1 and not auto and not self.silent_mode and self.get_setting('vyber_verze') is not False:
			i = self.get_list_input([self._popis_verze(x) for x in verze], _('%s – vyberte verzi') % title, selection=0)
			if i is None or i < 0:
				return
			zvolena = verze[i]
		if zvolena is not None:
			shoda = [x for x in sources if x.get('Id') == zvolena.get('Id')]
			if not shoda:
				pi2 = self.api.playback_info(item_id, bitrate, media_source_id=zvolena.get('Id'))
				shoda = [x for x in (pi2.get('MediaSources') or []) if x.get('Id') == zvolena.get('Id')] or (pi2.get('MediaSources') or [])[:1]
				if pi2.get('PlaySessionId'):
					psid = pi2['PlaySessionId']
			sources = shoda or [zvolena]
		resume = ticks_to_seconds((it.get('UserData') or {}).get('PlaybackPositionTicks'))
		lang = self.get_setting('lang') or 'cs'
		mode = self.get_setting('subs_autostart') or 'undubbed'
		bez_stitku = ('', 'und', 'unk', 'unknown', 'mis', 'mul', 'zxx')

		prehrat = []
		for src in sources:
			streams = src.get('MediaStreams') or []
			audio = [s for s in streams if s.get('Type') == 'Audio']
			audio_langs = [(s.get('Language') or '').lower() for s in audio]
			# stopa v preferovaném jazyce → serveru (překódování), přehrávači jazyk (přímé přehrávání)
			chci = next((s for s in audio if (s.get('Language') or '').lower() in LANG3.get(lang, (lang,))), None)
			url, method = self.api.play_url(item_id, src, psid, bitrate, audio_index=chci.get('Index') if chci else None)
			video = next((s for s in streams if s.get('Type') == 'Video'), {})
			sub, sub_auto = self._pick_sub(self.api.subtitle_urls(item_id, src), audio_langs)
			sub = self._sub_file(sub)
			if not sub:
				sub_auto = False

			info = {}
			if video.get('Height'):
				h = int(video['Height'])
				info['quality'] = '2160p' if h > 1500 else ('1080p' if h > 900 else ('720p' if h > 600 else '%dp' % h))
			if video.get('Codec'):
				info['vcodec'] = video['Codec']
			if src.get('Bitrate'):
				info['bandwidth'] = int(src['Bitrate'])
			if audio_langs:
				info['lang'] = ', '.join(sorted(set(a for a in audio_langs if a)))

			settings = {
				'lang_priority': list(LANG3.get(lang, (lang,))),
				# záložní angličtina jen když v souboru určitě není stopa v preferovaném jazyce – česká stopa bez štítku
				# by jinak prohrála s anglickou se štítkem (přehrávač by přepnul na angličtinu, i když verze je „CZ dabing“)
				'lang_fallback': [] if (chci or any(a in bez_stitku for a in audio_langs) or not audio_langs) else ['en', 'eng'],
				'subs_autostart': sub_auto,
				'subs_always': sub_auto and (mode == 'always' or not any(x in LANG3.get(lang, (lang,)) for x in audio_langs)),
				'subs_forced_autostart': True,
			}
			if resume > 30 and self.get_setting('resume'):
				settings['resume_time_sec'] = resume

			# pořadí chtěné stopy mezi zvukovými stopami souboru (podle serveru) – když přehrávač jazyk stop nezná.
			# Jen když server hlásí víc zvukových stop (jedna stopa nic neříká); přehrávač musí mít stejný počet.
			vnitrni = sorted([s for s in audio if not s.get('IsExternal')], key=lambda s: s.get('Index') or 0)
			zvuk_pos = vnitrni.index(chci) if (chci in vnitrni and len(vnitrni) > 1) else None
			data_item = {'item_id': item_id, 'source_id': src.get('Id'), 'play_session_id': psid, 'play_method': method, 'sub': sub,
						 'zvuk_pos': zvuk_pos, 'zvuk_pocet': len(vnitrni),
						 'duration': ticks_to_seconds(src.get('RunTimeTicks') or it.get('RunTimeTicks'))}
			if it.get('Type') == 'Episode' and self.get_setting('dalsi_dil') is not False and data_item['duration'] > 300:
				# minutu před koncem dílu okénko přehrávače „Přeskočit titulky >>>“ – OK = konec dílu → další díl z playlistu.
				# První úsek (0–1 s) je jen zarážka: přehrávač poslednímu úseku dává text „titulky“, prvnímu „úvod“.
				settings['skip_times'] = [(0, 1), (int(data_item['duration']) - 60, None)]
			name = title if len(sources) == 1 else '%s – %s' % (title, src.get('Name') or src.get('Container') or src.get('Id'))
			prehrat.append(dict(title=name, url=url, info_labels=info, data_item=data_item, subs=sub, settings=settings))

		dalsi = []
		if it.get('Type') == 'Episode' and not auto and len(prehrat) == 1 and self.get_setting('dalsi_dil') is not False:
			try:
				dalsi = self._dalsi_dily(it)
			except Exception as e:
				self.log_error('další díly: %s' % e)
		if dalsi:
			# playlist „tento díl + další díly“ – přehrávač po konci dílu sám pustí další
			# (další díly se dohledají až když na ně dojde, bez výběru verze, ve stejné kvalitě)
			pl = self.add_playlist(title)
			pl.add_play(**prehrat[0])
			pref = self._verze_rysy(sources[0])
			for ep in dalsi:
				t = self._title(dict(ep, UserData={}), True)
				pl.add_video(t, img=self._img(ep), info_labels=self._labels(ep), cmd=self.play_item, item_id=ep.get('Id'), name=t,
							 bitrate=bitrate, vybrano=True, auto=True, pref=pref)
		else:
			for kw in prehrat:
				self.add_play(**kw)

	DALSICH_DILU = 12

	def _dalsi_dily(self, it):
		"""díly seriálu po tomto (i přes konec řady), nejvýš DALSICH_DILU – bez speciálů (řada 0)"""
		if not it.get('SeriesId'):
			return []
		d = self.api.get('/Shows/%s/Episodes' % it['SeriesId'], UserId=self.uid(), Fields=FIELDS, EnableImageTypes='Primary,Thumb', ImageTypeLimit=1)
		eps = [e for e in (d.get('Items') or []) if (e.get('ParentIndexNumber') or 0) > 0 and e.get('Type') == 'Episode']
		ids = [e.get('Id') for e in eps]
		if it.get('Id') not in ids:
			return []
		i = ids.index(it['Id'])
		return eps[i + 1:i + 1 + self.DALSICH_DILU]

	# ##############################################################################################
	def stats(self, data_item, action, duration=None, position=None, **extra_params):
		if not data_item or not data_item.get('item_id'):
			return
		action = (action or '').lower()
		if action == 'play':
			self.api.report('start', data_item, position)
		elif action in ('watching', 'seek', 'unpause'):
			self.api.report('progress', data_item, position)
		elif action == 'pause':
			self.api.report('progress', data_item, position, paused=True)
		elif action == 'end':
			self.api.report('stopped', data_item, position)
			# titulky tohoto titulu + zapomenuté starší (ke všem verzím titulu se stáhnou, vybere se jedna)
			for f in glob.glob(os.path.join(tempfile.gettempdir(), 'jellyfin_sub_*.srt')):
				try:
					if f == data_item.get('sub') or time() - os.path.getmtime(f) > 6 * 3600:
						os.remove(f)
				except Exception:
					pass


_instance = []


def get_provider():
	"""one provider for the whole plugin (browser, player, bouquet in the background share the login)"""
	if not _instance:
		_instance.append(JellyfinContentProvider())
	return _instance[0]

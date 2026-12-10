# -*- coding: utf-8 -*-
#
# Jelly – procházení podle abecedy s vnořováním:
#   Filmy → A (712) → AH (37) → AHO (5) → tituly. Složka se dál dělí jen když má víc titulů, než se vejde na stránku.
# Počty písmen se ptá serveru (NameStartsWith / NameLessThan – umí je každý server Jellyfin), menší skupiny
# (do LOKALNE titulů) stáhne najednou a dál je dělí sám – další úrovně už jsou bez dotazů na server.
# © 2026 ladan6969. Licence GNU GPL verze 2 – viz LICENSE.

from __future__ import unicode_literals

from .lang import _

import re
import threading
import unicodedata
from time import time

LOKALNE = 1200          # do kolika titulů se skupina stáhne celá a dělí se v doplňku
STRANKA = 300           # titulů v jednom dotazu při stahování skupiny
VLAKEN = 6              # souběžných dotazů na počty
PLATNOST = 1800         # mezipaměť počtů a seznamů (s)
ZNAKY = ' abcdefghijklmnopqrstuvwxyz0123456789'
CESKA = u'áčďéěíňóřšťúůýž'   # počáteční písmena, která server bez skládání diakritiky vede zvlášť (Č, Ř, Š, Ž…)


def klic(t):
	"""název → bez diakritiky, malými písmeny, bez interpunkce (jako servery, které skládají diakritiku)"""
	if not t:
		return ''
	if isinstance(t, bytes):
		t = t.decode('utf-8', 'ignore')
	t = unicodedata.normalize('NFKD', t)
	t = u''.join(c for c in t if not unicodedata.combining(c)).lower()
	t = re.sub(r'[^a-z0-9 ]+', '', t)
	return re.sub(r' +', ' ', t).lstrip()


def klic_polozky(it):
	return klic(it.get('SortName') or it.get('Name') or '')


def rozdel(polozky, predpona):
	"""polozky (už začínají předponou) → (přesné shody, {další znak: [položky]})"""
	presne, skupiny = [], {}
	n = len(predpona)
	for it in polozky:
		k = klic_polozky(it)
		if not k.startswith(predpona):
			continue
		if len(k) <= n:
			presne.append(it)
		else:
			skupiny.setdefault(k[n], []).append(it)
	return presne, skupiny


def popis(predpona):
	"""„star w“ → „STAR W…“ (mezera na konci jako „STAR_“, ať je vidět)"""
	p = predpona.upper()
	if p.endswith(' '):
		p = p[:-1] + '_'
	return p


class Abeceda(object):
	"""část providera – potřebuje self.api, self.uid(), self.page_size(), self.add_dir(), self.add_items()"""

	def _az_init(self):
		if not hasattr(self, '_az_pamet'):
			self._az_pamet = {}
			self._az_zamek = threading.Lock()

	def _az_cache(self, k, fn):
		self._az_init()
		with self._az_zamek:
			v = self._az_pamet.get(k)
		if v and time() - v[0] < PLATNOST:
			return v[1]
		r = fn()
		with self._az_zamek:
			self._az_pamet[k] = (time(), r)
		return r

	def _az_param(self, view_id, typ):
		return {'ParentId': view_id, 'IncludeItemTypes': typ, 'Recursive': 'true'}

	def _az_pocet(self, view_id, typ, **filtr):
		def f():
			p = self._az_param(view_id, typ)
			p.update(filtr)
			p.update({'Limit': 1, 'EnableImages': 'false', 'EnableUserData': 'false'})
			return int((self.api.get('/Users/%s/Items' % self.uid(), **p) or {}).get('TotalRecordCount') or 0)
		return self._az_cache(('n', view_id, typ, tuple(sorted(filtr.items()))), f)

	def _az_pocty(self, view_id, typ, dotazy):
		"""dotazy = [(jméno, filtr)] → {jméno: počet}; souběžně ve VLAKEN vláknech"""
		vysl, chyby, fronta = {}, [], list(dotazy)
		zamek = threading.Lock()

		def prace():
			while True:
				with zamek:
					if not fronta:
						return
					jm, flt = fronta.pop(0)
				try:
					n = self._az_pocet(view_id, typ, **flt)
				except Exception as e:
					with zamek:
						chyby.append(e)
					continue
				with zamek:
					vysl[jm] = n

		vl = [threading.Thread(target=prace) for _x in range(min(VLAKEN, len(dotazy)))]
		for v in vl:
			v.start()
		for v in vl:
			v.join()
		if chyby and not vysl:
			raise chyby[0]
		return vysl

	def _az_seznam(self, view_id, typ, srv, celkem):
		"""všechny tituly začínající srv (z jednoho dotazu na server) – i s údaji pro zobrazení"""
		from .provider import FIELDS

		def f():
			out, i = [], 0
			while i < max(celkem, 1):
				p = self._az_param(view_id, typ)
				p.update({'SortBy': 'SortName', 'SortOrder': 'Ascending', 'StartIndex': i, 'Limit': STRANKA,
						  'Fields': FIELDS + ',SortName', 'EnableImageTypes': 'Primary,Thumb', 'ImageTypeLimit': 1})
				if srv == '#':
					p['NameLessThan'] = 'a'
				elif srv:
					p['NameStartsWith'] = srv
				d = self.api.get('/Users/%s/Items' % self.uid(), **p) or {}
				dav = d.get('Items') or []
				out.extend(dav)
				if len(dav) < STRANKA:
					break
				i += STRANKA
			return out
		return self._az_cache(('s', view_id, typ, srv), f)

	# ── menu ─────────────────────────────────────────────────────────────────────────────────────
	def list_abeceda(self, view_id, typ, srv='', lok=None, pocet=None):
		"""srv = předpona, podle které se ptá server ('' = celá knihovna, '#' = čísla a ostatní);
		lok = předpona uvnitř staženého seznamu skupiny srv (None = ještě nestaženo)"""
		prah = self.page_size()
		if lok is None:
			n = pocet if pocet is not None else (self._az_pocet(view_id, typ, NameStartsWith=srv) if srv not in ('', '#') else None)
			if srv and n is not None and n <= LOKALNE:
				lok = '' if srv == '#' else klic(srv)
				return self._az_lokalne(view_id, typ, srv, lok, n, prah)
			if srv == '#':
				return self._az_lokalne(view_id, typ, srv, '', n or LOKALNE, prah)
			return self._az_server(view_id, typ, srv)
		return self._az_lokalne(view_id, typ, srv, lok, pocet or 0, prah)

	def _az_server(self, view_id, typ, srv):
		"""velká skupina (nebo celá knihovna) – počty dalších písmen se zeptá serveru"""
		koren = srv == ''
		znaky = ZNAKY[1:27] if koren else ZNAKY       # v kořeni číslice jen ve „0–9 a ostatní“
		dotazy = [(c, {'NameStartsWith': srv + c}) for c in znaky]
		if koren:
			dotazy.append(('#', {'NameLessThan': 'a'}))
			dotazy += [(c, {'NameStartsWith': c}) for c in CESKA]
		if koren:
			dotazy.append(('*', {}))
		pocty = self._az_pocty(view_id, typ, dotazy)
		if koren:
			celkem = pocty.pop('*', 0)
			if celkem and sum(1 for c in ZNAKY[1:27] if pocty.get(c) == celkem) > 1:
				# server filtr podle začátku názvu nezná (všechna písmena = celá knihovna)
				self.add_dir(_('(server abecední výběr nepodporuje – použijte „Vše (A–Z)“)'), cmd=self.do_nothing)
				return
			# server, který diakritiku skládá („č“ = „c“), by Č ukázal dvakrát → Č jen když se liší od C
			for c in CESKA:
				if pocty.get(c) and pocty.get(c) == pocty.get(klic(c)):
					pocty[c] = 0
		poradi = ['#'] + list(u'aábcčdďeéěfghiíjklmnňoópqrřsštťuúůvwxyýzž') if koren else list(znaky)
		poradi += [c for c in pocty if c not in poradi]
		nic = True
		for c in poradi:
			n = pocty.get(c) or 0
			if not n:
				continue
			nic = False
			nove = c if c == '#' else srv + c
			self.add_dir(u'%s  (%d)' % (_('0–9 a ostatní') if c == '#' else popis(nove), n),
						 cmd=self.list_abeceda, view_id=view_id, typ=typ, srv=nove, pocet=n)
		if nic:
			self.add_dir(_('(server abecední výběr nepodporuje – použijte „Vše (A–Z)“)'), cmd=self.do_nothing)

	def _az_lokalne(self, view_id, typ, srv, lok, celkem, prah):
		vse = self._az_seznam(view_id, typ, srv, celkem)
		pol = [it for it in vse if klic_polozky(it).startswith(lok)]
		while True:
			if len(pol) <= prah:                     # vejde se na stránku → rovnou tituly
				return self.add_items(pol, mixed=True)
			presne, skupiny = rozdel(pol, lok)
			if not presne and len(skupiny) == 1:       # jediné pokračování (STAR → STAR_) → rovnou dál
				lok += list(skupiny)[0]
				continue
			break
		self.add_items(presne, mixed=True)
		for c in sorted(skupiny, key=lambda x: (x != ' ', x)):
			p = lok + c
			if len(skupiny[c]) == 1:                  # složka s jediným titulem → rovnou titul
				self.add_items(skupiny[c], mixed=True)
				continue
			self.add_dir(u'%s  (%d)' % (popis(p), len(skupiny[c])), cmd=self.list_abeceda, view_id=view_id, typ=typ,
						 srv=srv, lok=p, pocet=len(skupiny[c]))

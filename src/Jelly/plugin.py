# -*- coding: utf-8 -*-
#
# Jelly – Jellyfin client for Enigma2 (standalone, no other plugin needed). Based on JellyCon for Kodi.
# © authors of JellyCon, © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from Plugins.Plugin import PluginDescriptor


def main(session, **kwargs):
	from .ui import JellyBrowser
	session.open(JellyBrowser)


def sessionstart(reason, session=None, **kwargs):
	if reason != 0:
		return
	try:
		from .provider import get_provider
		from . import bouquet
		cp = get_provider()
		cp.session = session
		bouquet.autostart(cp)
	except Exception:
		import traceback
		traceback.print_exc()


def menu(menuid, **kwargs):
	# položka v hlavním menu (openATV, OpenPLi, VTi… – menuid 'mainmenu'), stejně jako Archiv CZSK
	if menuid == 'mainmenu':
		return [('Jelly', main, 'jelly', 45)]
	return []


def Plugins(**kwargs):
	hlavni, rozsireni, popis = True, True, 'Jellyfin – filmy, seriály a živá TV z vašeho serveru'
	try:
		from Components.config import config
		from . import core          # založí config.plugins.jelly
		from .lang import _
		hlavni = config.plugins.jelly.main_menu.value
		rozsireni = config.plugins.jelly.ext_menu.value
		popis = core._s(_(popis))
	except Exception:
		import traceback
		traceback.print_exc()
	kde = [PluginDescriptor.WHERE_PLUGINMENU]
	if rozsireni:
		kde.append(PluginDescriptor.WHERE_EXTENSIONSMENU)
	out = [PluginDescriptor(name='Jelly', description=popis, where=kde, icon='plugin.png', fnc=main),
		   PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=sessionstart)]
	if hlavni:
		out.append(PluginDescriptor(name='Jelly', description=popis, where=PluginDescriptor.WHERE_MENU, fnc=menu))
	return out

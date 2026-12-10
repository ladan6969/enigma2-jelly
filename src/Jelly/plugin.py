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


def Plugins(**kwargs):
	return [
		PluginDescriptor(name='Jelly', description='Jellyfin – filmy, seriály a živá TV z vašeho serveru',
						 where=[PluginDescriptor.WHERE_PLUGINMENU, PluginDescriptor.WHERE_EXTENSIONSMENU],
						 icon='plugin.png', fnc=main),
		PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=sessionstart),
	]

# Jelly – Jellyfin for Enigma2

<img src="jelly-logo.png" alt="Jelly" width="240">

Jelly is a standalone Enigma2 plugin for your **Jellyfin** server: films, series and live TV on a satellite receiver.
It needs no ArchivCZSK or other framework and runs on **Python 2.7 and Python 3**. It is tested on openATV 7.5
(Python 3.12) and VTi 15 (Python 2.7), and is written for other images too (OpenPLi, OpenViX, …).

*Česky níže.*

## Features

- Browse libraries: continue watching, recently added, recommended, films, series (seasons, episodes), collections,
  favourites, A–Z and step-by-step alphabet navigation, genres, years, ratings, search.
- Posters, metadata and plot next to the list.
- Playback reports progress to Jellyfin (resume position, watched state); you can resume from the saved position.
- The next episode starts automatically, or press OK / GREEN near the end.
- Version choice when an item has more media sources.
- Quality: original (direct stream) or server-side transcoding with a bitrate limit; can force transcoding for chosen
  video formats (HEVC, HEVC 10-bit, AV1, VP9, MPEG-2, MPEG-4, MS-MPEG4, VC-1).
- **Player choice**: gstreamer (4097) and, with ServiceApp installed, exteplayer3 (5002) or gstplayer (5001).
  Set a default in the settings, play an item once with a different player, or switch players during playback
  (MENU); playback continues from the same position.
- Audio track by preferred language; server subtitles (the server converts them to SRT), drawn by the plugin, enabled automatically when
  dubbing is missing.
- **Live TV**: channel list with what is on now, channel programme, and playback. It can optionally create a
  **"Jelly" bouquet** in the receiver's channel list, with EPG and channel logos (picons). Zapping, the EPG, timers
  and recording are then handled by the receiver itself.
- Several servers and accounts, which you can switch between.
- Menu languages: Czech, Slovak, Polish, English and German. The plugin follows the receiver's language, or you pick
  one in the settings.

## Installation

On the receiver (telnet/SSH):

```sh
wget -qO- https://e2studio.cz/jelly/installer.sh | sh
```

Or install the `.ipk` from the [releases](https://github.com/ladan6969/enigma2-jelly/releases) with
`opkg install enigma2-plugin-extensions-jelly_*.ipk`. Then restart the GUI and open **Plugins → Jelly**.
On first start the plugin asks for the server address (e.g. `192.168.1.10:8096` or `jelly.example.org`), user
name and password.

Settings: BLUE button in the plugin. Context menu of an item: MENU.

## Building

```sh
python3 build.py [output-dir] [download-url]
```

This creates the `.ipk`, `installer.sh` (downloads the ipk, checks its SHA-256, installs it with opkg) and
`version.json`. The version comes from `VERSION` in `src/Jelly/core.py`.

## Files on the receiver

- Plugin: `/usr/lib/enigma2/python/Plugins/Extensions/Jelly`
- Data (accounts, device id, cache): `/etc/enigma2/jelly` (login files are readable by root only)
- Log: `/tmp/jelly.log`
- Live TV bouquet: `/etc/enigma2/userbouquet.jelly.tv`; it is removed when the plugin is uninstalled.

## License

GPL-2.0, see [LICENSE](LICENSE). Parts of the Jellyfin client logic (device profile, transcoding rules) follow
[JellyCon](https://github.com/jellyfin/jellycon) (GPL-2.0).

---

## Česky

Jelly je samostatný plugin pro Enigma2: filmy, seriály a živá TV z vašeho serveru **Jellyfin**. Nepotřebuje
ArchivCZSK, běží na Pythonu 2.7 i 3 (vyzkoušeno na openATV 7.5 a VTi 15).

- Procházení knihoven, plakáty a popisy, hledání, abeceda, žánry, roky.
- Pokračování od uložené pozice, další díl seriálu, výběr verze, kvalita (originál nebo překódování).
- **Volba přehrávače** (gstreamer 4097, s ServiceApp také exteplayer3 a gstplayer): výchozí v Nastavení,
  jednorázově z nabídky položky, nebo za běhu přes MENU.
- Zvuk podle jazyka, titulky ze serveru.
- **Živá TV**: kanály, program kanálu, volitelně bouquet „Jelly“ v seznamu kanálů přijímače s EPG a picony.
- Více serverů a účtů; jazyky čeština, slovenština, polština, angličtina a němčina.

Instalace: `wget -qO- https://e2studio.cz/jelly/installer.sh | sh`, potom restart GUI a **Pluginy → Jelly**.

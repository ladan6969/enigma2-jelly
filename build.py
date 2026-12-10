#!/usr/bin/env python3
"""Jelly – build the .ipk package and installer.sh

    python3 build.py [output dir] [download URL base]

defaults: dist/  https://e2studio.cz/jelly
The package contains the Python sources (GPL-2.0) and works with Python 2.7 and 3."""
import gzip
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import time

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'src', 'Jelly')
PKG = 'enigma2-plugin-extensions-jelly'
TARGET = 'usr/lib/enigma2/python/Plugins/Extensions/Jelly'


def tar_gz(files):
    """files: [(path in archive, bytes or None = directory, mode)] → tar.gz bytes (root:root)"""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w', format=tarfile.GNU_FORMAT) as t:
        for name, data, mode in files:
            ti = tarfile.TarInfo(name)
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = 'root'
            ti.mtime = int(time.time())
            ti.mode = mode
            if data is None:
                ti.type = tarfile.DIRTYPE
                t.addfile(ti)
            else:
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode='wb', mtime=0) as g:
        g.write(raw.getvalue())
    return out.getvalue()


def ar(members):
    out = [b'!<arch>\n']
    for name, data in members:
        out.append(('%-16s%-12d%-6d%-6d%-8s%-10d`\n' % (name, int(time.time()), 0, 0, '100644', len(data))).encode('ascii'))
        out.append(data)
        if len(data) % 2:
            out.append(b'\n')
    return b''.join(out)


POSTINST = '''#!/bin/sh
find /%(t)s -name "*.pyc" -delete 2>/dev/null
rm -rf /%(t)s/__pycache__
echo "Jelly %(v)s installed - restart the GUI (init 4; sleep 2; init 3)"
exit 0
'''

POSTRM = '''#!/bin/sh
# remove the live TV bouquet of the plugin (only on uninstall, not on upgrade)
[ "$1" = "upgrade" ] && exit 0
rm -f /etc/enigma2/userbouquet.jelly.tv
[ -f /etc/enigma2/bouquets.tv ] && sed -i '/userbouquet.jelly.tv/d' /etc/enigma2/bouquets.tv
rm -f /usr/share/enigma2/picon/1_0_1_*_10_1_6A310000_0_0_0.png
exit 0
'''

INSTALLER = '''#!/bin/sh
# Jelly (Jellyfin for Enigma2) - install:  wget -qO- %(base)s/installer.sh | sh
URL="%(url)s"
SHA="%(sha)s"
T=/tmp/jelly.ipk
echo "Jelly %(ver)s: downloading..."
# old images have outdated CA certificates: verified download first, then without the certificate check -
# the package is then accepted only when its SHA-256 matches
OK=; INSECURE=
command -v curl >/dev/null 2>&1 && curl -fsSL -o $T "$URL" 2>/dev/null && OK=1
[ -z "$OK" ] && wget -q -O $T "$URL" 2>/dev/null && OK=1
if [ -z "$OK" ]; then
  INSECURE=1
  command -v curl >/dev/null 2>&1 && curl -fsSLk -o $T "$URL" 2>/dev/null && OK=1
  [ -z "$OK" ] && wget -q --no-check-certificate -O $T "$URL" 2>/dev/null && OK=1
  [ -z "$OK" ] && wget -q -O $T "$(echo "$URL" | sed 's#^https:#http:#')" 2>/dev/null && OK=1
fi
[ -n "$OK" ] || { echo "Download failed"; rm -f $T; exit 1; }
if command -v sha256sum >/dev/null 2>&1; then
  [ "$(sha256sum $T | cut -d' ' -f1)" = "$SHA" ] || { echo "Checksum mismatch - not installing"; rm -f $T; exit 1; }
elif [ -n "$INSECURE" ]; then
  echo "Cannot verify the download (no sha256sum) - not installing"; rm -f $T; exit 1
fi
if ! command -v opkg >/dev/null 2>&1; then echo "opkg not found (DreamOS is not supported yet)"; rm -f $T; exit 1; fi
opkg install --force-reinstall --force-downgrade $T || { rm -f $T; exit 1; }
rm -f $T
echo "Done - restart the GUI (init 4; sleep 2; init 3). Then: Plugins > Jelly"
'''


def version():
    return re.search(r"VERSION = '([^']+)'", open(os.path.join(SRC, 'core.py'), encoding='utf-8').read()).group(1)


def main(out_dir, url_base):
    ver = version()
    data = [('./', None, 0o755)]
    path = '.'
    for part in TARGET.split('/'):
        path += '/' + part
        data.append((path + '/', None, 0o755))
    for root, dirs, files in os.walk(SRC):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__')
        rel = os.path.relpath(root, SRC)
        if rel != '.':
            data.append(('./%s/%s/' % (TARGET, rel), None, 0o755))
        for f in sorted(files):
            if f.endswith(('.pyc', '.pyo')):
                continue
            data.append(('./%s/%s' % (TARGET, f if rel == '.' else rel + '/' + f), open(os.path.join(root, f), 'rb').read(), 0o644))
    data.append(('./%s/LICENSE' % TARGET, open(os.path.join(BASE, 'LICENSE'), 'rb').read(), 0o644))
    control = ('Package: %s\nVersion: %s\nDescription: Jelly - Jellyfin client for Enigma2 (movies, series, live TV with EPG)\n'
               'Section: extra\nPriority: optional\nMaintainer: ladan6969 <https://github.com/ladan6969/enigma2-jelly>\n'
               'Architecture: all\nLicense: GPL-2.0\nHomepage: https://github.com/ladan6969/enigma2-jelly\n'
               'Source: https://github.com/ladan6969/enigma2-jelly\n' % (PKG, ver)).encode()
    ctrl = tar_gz([('./', None, 0o755), ('./control', control, 0o644),
                   ('./postinst', (POSTINST % {'t': TARGET, 'v': ver}).encode(), 0o755),
                   ('./postrm', POSTRM.encode(), 0o755)])
    ipk = ar([('debian-binary', b'2.0\n'), ('control.tar.gz', ctrl), ('data.tar.gz', tar_gz(data))])
    os.makedirs(out_dir, exist_ok=True)
    name = '%s_%s_all.ipk' % (PKG, ver)
    with open(os.path.join(out_dir, name), 'wb') as f:
        f.write(ipk)
    sha = hashlib.sha256(ipk).hexdigest()
    url = url_base.rstrip('/') + '/' + name
    with open(os.path.join(out_dir, 'installer.sh'), 'w', encoding='utf-8') as f:
        f.write(INSTALLER % {'base': url_base.rstrip('/'), 'url': url, 'sha': sha, 'ver': ver})
    with open(os.path.join(out_dir, 'version.json'), 'w', encoding='utf-8') as f:
        json.dump({'version': ver, 'url': url, 'sha256': sha, 'package': PKG}, f, indent=1)
    print('%s  %d B  sha256 %s' % (os.path.join(out_dir, name), len(ipk), sha))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0] if a else os.path.join(BASE, 'dist'), a[1] if len(a) > 1 else 'https://e2studio.cz/jelly')

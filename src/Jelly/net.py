# -*- coding: utf-8 -*-
#
# Jelly – minimal HTTP client on the standard library (Python 2.7 and 3), so the plugin does not need
# python-requests. Interface is a small subset of requests: Session.request/get/post → Response.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

import gzip
import json as _json
import ssl
import zlib
from io import BytesIO

try:                                     # Python 3
	from urllib.request import Request, build_opener, HTTPSHandler, HTTPHandler, HTTPRedirectHandler
	from urllib.error import HTTPError, URLError
	from urllib.parse import urlencode, quote
except ImportError:                      # Python 2
	from urllib2 import Request, build_opener, HTTPSHandler, HTTPHandler, HTTPRedirectHandler, HTTPError, URLError
	from urllib import urlencode as _ue, quote as _q

	def _enc(v):
		return v.encode('utf-8') if isinstance(v, unicode) else v  # noqa: F821 (Python 2 only)

	def urlencode(d):
		if isinstance(d, dict):
			d = d.items()
		return _ue([(_enc(k), _enc(v)) for k, v in d])

	def quote(s, safe='/'):
		return _q(_enc(s), safe)

UA = 'Jelly-Enigma2'


class Response(object):
	def __init__(self, status, content, headers, url):
		self.status_code = status
		self.content = content or b''
		self.headers = headers or {}
		self.url = url

	@property
	def text(self):
		try:
			return self.content.decode('utf-8')
		except Exception:
			return self.content.decode('latin-1')

	def json(self):
		return _json.loads(self.text)


def _contexts():
	"""verified context first; old receivers often lack current CA certificates → unverified fallback"""
	out = []
	try:
		out.append(ssl.create_default_context())
	except Exception:
		pass
	try:
		out.append(ssl._create_unverified_context())
	except Exception:
		pass
	return out or [None]


_CTX = _contexts()
_ctx_index = [0]    # once verification fails on this box, stay with the unverified context


def _opener(ctx):
	if ctx is None:
		return build_opener(HTTPHandler, HTTPRedirectHandler)
	return build_opener(HTTPHandler, HTTPSHandler(context=ctx), HTTPRedirectHandler)


def _decode_body(raw, enc):
	enc = (enc or '').lower()
	if enc == 'gzip':
		return gzip.GzipFile(fileobj=BytesIO(raw)).read()
	if enc == 'deflate':
		try:
			return zlib.decompress(raw)
		except zlib.error:
			return zlib.decompress(raw, -zlib.MAX_WBITS)
	return raw


class Session(object):
	def request(self, method, url, headers=None, json=None, data=None, timeout=(10, 30)):
		h = {'User-Agent': UA, 'Accept-Encoding': 'gzip, deflate'}
		h.update(headers or {})
		body = None
		if json is not None:
			body = _json.dumps(json).encode('utf-8')
			h['Content-Type'] = 'application/json'
		elif data is not None:
			body = data if isinstance(data, bytes) else urlencode(data).encode('utf-8')
		elif method in ('POST', 'PUT'):
			body = b''
		t = max(timeout) if isinstance(timeout, (tuple, list)) else (timeout or 30)
		last = None
		for i in range(_ctx_index[0], len(_CTX)):
			req = Request(url, data=body, headers=h)
			req.get_method = lambda m=method: m
			try:
				r = _opener(_CTX[i]).open(req, timeout=t)
				raw = r.read()
				hdr = dict((k.lower(), v) for k, v in r.info().items())
				return Response(r.getcode(), _decode_body(raw, hdr.get('content-encoding')), hdr, r.geturl())
			except HTTPError as e:
				try:
					raw = e.read()
				except Exception:
					raw = b''
				hdr = dict((k.lower(), v) for k, v in (e.headers.items() if e.headers else []))
				return Response(e.code, _decode_body(raw, hdr.get('content-encoding')), hdr, url)
			except (URLError, ssl.SSLError, IOError) as e:
				last = e
				if 'CERTIFICATE_VERIFY_FAILED' in str(e) and i + 1 < len(_CTX):
					_ctx_index[0] = i + 1
					continue
				raise
		raise last

	def get(self, url, **kw):
		return self.request('GET', url, **kw)

	def post(self, url, **kw):
		return self.request('POST', url, **kw)

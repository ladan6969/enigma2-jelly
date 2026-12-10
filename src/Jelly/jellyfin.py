# -*- coding: utf-8 -*-
#
# Jelly – klient API serveru Jellyfin.
#
# Vychází z JellyCon (https://github.com/jellyfin/jellycon) 1.1.0:
#   resources/lib/jellyfin.py   – hlavička Authorization, AuthenticateByName, get/post
#   resources/lib/play_utils.py – get_play_url, get_item_playback_info, hlášení /Sessions/Playing
# © autoři JellyCon, © 2026 ladan6969 (převod na Enigma2). Licence GNU GPL verze 2 – viz LICENSE.
#
# Tento program je svobodný software; můžete jej šířit a/nebo upravovat podle GNU General Public License
# verze 2, jak ji zveřejnila Free Software Foundation. Program je šířen BEZ JAKÉKOLI ZÁRUKY.

from __future__ import unicode_literals

from .lang import _

import json
import uuid

from .core import LoginException, AddonErrorException, VERSION, err_text
from .net import urlencode

CLIENT = 'Jelly Enigma2'
TICKS = 10000000


def ticks_to_seconds(t):
	try:
		return int(int(t or 0) / TICKS)
	except Exception:
		return 0


def seconds_to_ticks(s):
	return int(float(s or 0) * TICKS)


class JellyfinApi(object):
	def __init__(self, cp):
		self.cp = cp                       # CommonContentProvider (nastavení, log, requests, mezipaměť)
		self.req = cp.get_requests_session(auto_retry=False)
		self.server = ''
		self.user_id = None
		self.token = None
		self.user_name = None
		self.server_name = None
		self._version = None

	@property
	def version(self):
		return VERSION

	# ---------------------------------------------------------------------------------------------
	def device_id(self):
		d = self.cp.load_cached_data('device')
		if not d.get('id'):
			d = {'id': uuid.uuid4().hex}
			self.cp.save_cached_data('device', d)
		return d['id']

	def headers(self, with_token=True):
		# podle JellyCon API.create_headers
		dev = (self.cp.get_setting('device_name') or 'Enigma2').replace('"', '_').replace(',', '_')
		auth = 'MediaBrowser Client="{}", Device="{}", DeviceId="{}", Version="{}"'.format(CLIENT, dev, self.device_id(), self.version)
		h = {'Accept': 'application/json', 'Accept-Encoding': 'gzip, deflate'}
		if with_token and self.token:
			auth += ', Token="{}"'.format(self.token)
			h['X-Emby-Token'] = self.token
		h['Authorization'] = auth
		return h

	def _url(self, path, params=None):
		u = self.server + path
		if params:
			u += ('&' if '?' in u else '?') + urlencode(dict((k, v) for k, v in params.items() if v is not None))
		return u

	def _request(self, method, path, params=None, data=None, relogin=True):
		if not self.server:
			raise AddonErrorException(_('Není nastavena adresa serveru Jellyfin'))
		try:
			r = self.req.request(method, self._url(path, params), headers=self.headers(), json=data, timeout=(10, 60))
		except Exception as e:
			raise AddonErrorException(_('Server Jellyfin neodpovídá: %s') % err_text(e))
		if r.status_code == 401 and relogin and path != '/Users/AuthenticateByName':
			# token propadl (odhlášení na serveru) → znovu přihlásit a zopakovat
			self.token = None
			self.cp.save_cached_data('login', {})
			self.login()
			return self._request(method, path, params, data, relogin=False)
		if r.status_code == 204 or not r.content:
			return {}
		if r.status_code >= 400:
			self.cp.log_error('Jellyfin %s %s → HTTP %d: %s' % (method, path, r.status_code, r.text[:300]))
			raise AddonErrorException(_('Server Jellyfin vrátil chybu %d') % r.status_code)
		try:
			return json.loads(r.text)
		except ValueError:
			return {}

	def get(self, path, **params):
		return self._request('GET', path, params)

	def post(self, path, data=None, **params):
		return self._request('POST', path, params, data if data is not None else {})

	def delete(self, path, **params):
		return self._request('DELETE', path, params)

	# ---------------------------------------------------------------------------------------------
	def setup(self):
		s = (self.cp.get_setting('server') or '').strip().rstrip('/')
		if s and not s.startswith('http'):
			s = 'http://' + s
		if s != self.server:
			self.server = s
			self.token = None

	def najdi_server(self, adresa):
		"""adresa jak ji člověk napíše (192.168.1.10, jelly.example.cz, http://x:8096/jellyfin) → (url, název serveru)
		nebo (None, None). Zkusí https i http a u adresy bez portu i výchozí porty Jellyfinu 8096 / 8920."""
		a = (adresa or '').strip().rstrip('/')
		if not a:
			return None, None
		if a.startswith('http://') or a.startswith('https://'):
			kandidati = [a]
		else:
			holy = a.split('/')[0]
			zbytek = a[len(holy):]
			kandidati = ['https://' + a, 'http://' + a]
			if ':' not in holy:
				kandidati += ['http://' + holy + ':8096' + zbytek, 'https://' + holy + ':8920' + zbytek]
		for u in kandidati:
			try:
				r = self.req.get(u + '/System/Info/Public', headers={'Accept': 'application/json'}, timeout=(5, 10))
				d = r.json() if r.status_code == 200 else {}
				if d.get('Id') and d.get('Version'):
					return u, d.get('ServerName') or u
			except Exception:
				continue
		return None, None

	def login_key(self):
		return self.cp.get_settings_checksum(('server', 'username', 'password'))

	def login(self, silent=False):
		self.setup()
		saved = self.cp.load_cached_data('login')
		if saved.get('key') == self.login_key() and saved.get('token'):
			self.token, self.user_id = saved['token'], saved['user_id']
			self.user_name, self.server_name = saved.get('user_name'), saved.get('server_name')
			return True
		user = self.cp.get_setting('username')
		if not user:
			if silent:
				return False
			raise LoginException(_('Přihlaste se k serveru Jellyfin (adresa, uživatel, heslo)'))
		self.token = None
		try:
			r = self.req.post(self.server + '/Users/AuthenticateByName', headers=self.headers(False),
							  json={'Username': user, 'Pw': self.cp.get_setting('password') or ''}, timeout=(10, 30))
		except Exception as e:
			raise LoginException(_('Server Jellyfin neodpovídá: %s') % err_text(e))
		if r.status_code == 401:
			raise LoginException(_('Špatné jméno nebo heslo.'))
		if r.status_code == 403:      # Jellyfin: správné heslo, ale účet zakázaný / zamčený nebo plný počet souběžných zařízení
			raise LoginException(_('Server přihlášení odmítl – účet je zakázaný, zamčený po chybných pokusech, nebo má plný počet souběžných zařízení (odhlaste jiné zařízení nebo to zkuste později).'))
		if r.status_code >= 400:
			raise LoginException(_('Přihlášení selhalo (HTTP %d)') % r.status_code)
		d = r.json()
		self.token = d.get('AccessToken')
		self.user_id = (d.get('User') or {}).get('Id')
		self.user_name = (d.get('User') or {}).get('Name') or user
		if not self.token or not self.user_id:
			raise LoginException(_('Server nevrátil přihlášení'))
		try:
			self.server_name = (self.get('/System/Info/Public') or {}).get('ServerName')
		except Exception:
			self.server_name = None
		self.cp.save_cached_data('login', {'key': self.login_key(), 'token': self.token, 'user_id': self.user_id,
										   'user_name': self.user_name, 'server_name': self.server_name})
		try:
			self.post('/Sessions/Capabilities/Full', {'PlayableMediaTypes': ['Video'], 'SupportsMediaControl': False,
													  'SupportedCommands': []})
		except Exception:
			pass
		return True

	def logged_in(self):
		return bool(self.token)

	# ---------------------------------------------------------------------------------------------
	def image(self, item_id, tag=None, kind='Primary', width=400, fmt=None):
		if not item_id:
			return None
		p = {'maxWidth': width, 'quality': 90}
		if fmt:
			p['format'] = fmt          # Png pro picony (Enigma2 bere jen PNG)
		if tag:
			p['tag'] = tag
		return self._url('/Items/%s/Images/%s' % (item_id, kind), p)

	# podle JellyCon (force_transcode_h265/mpeg2/msmpeg4v3/mpeg4/av1) – vybrané formáty videa
	# server vždy překóduje do H.264, ostatní jdou přímo. Neplnitelná podmínka v CodecProfiles = kodek nejde přímo ani remuxem.
	KODEKY = [('prekodovat_hevc', 'hevc,h265'), ('prekodovat_av1', 'av1'), ('prekodovat_vp9', 'vp9'), ('prekodovat_mpeg2', 'mpeg2video'),
			  ('prekodovat_mpeg4', 'mpeg4'), ('prekodovat_msmpeg4', 'msmpeg4v3,msmpeg4v2,msmpeg4'), ('prekodovat_vc1', 'vc1')]

	def _nast(self, k):
		try:
			v = self.cp.get_setting(k)
		except Exception:
			return False
		return v is True or str(v).lower() == 'true'

	def vynucene_kodeky(self):
		return [c for k, kod in self.KODEKY if self._nast(k) for c in kod.split(',')]

	def codec_profiles(self):
		ret = []
		for k, kod in self.KODEKY:
			if self._nast(k):
				ret.append({'Type': 'Video', 'Codec': kod,
							'Conditions': [{'Condition': 'Equals', 'Property': 'Width', 'Value': '-1', 'IsRequired': True}]})
		if self._nast('prekodovat_hevc10') and not self._nast('prekodovat_hevc'):
			ret.append({'Type': 'Video', 'Codec': 'hevc,h265',
						'Conditions': [{'Condition': 'LessThanEqual', 'Property': 'VideoBitDepth', 'Value': '8', 'IsRequired': False}]})
		return ret

	# podle JellyCon play_utils.get_item_playback_info (bez profilu zařízení pro Kodi – přehrávač Enigma2 zvládne MKV/MP4/TS)
	def playback_info(self, item_id, bitrate=None, media_source_id=None):
		# bitrate None = originál (přímo), číslo = server překóduje na nejvýš tento datový tok
		transcode = bitrate is not None
		profile = {
			'Name': CLIENT,
			'MaxStreamingBitrate': bitrate if transcode else 200000000,
			'DirectPlayProfiles': [] if transcode else [{'Type': 'Video'}],
			'TranscodingProfiles': [{'Type': 'Video', 'Container': 'ts', 'Protocol': 'hls', 'VideoCodec': 'h264',
									 'AudioCodec': 'aac,mp3,ac3', 'Context': 'Streaming', 'MaxAudioChannels': '6'}],
			'SubtitleProfiles': [{'Format': 'srt', 'Method': 'External'}, {'Format': 'subrip', 'Method': 'External'}],
		}
		if not transcode:
			profile['CodecProfiles'] = self.codec_profiles()
		p = {'UserId': self.user_id, 'MaxStreamingBitrate': bitrate if transcode else None}
		if transcode:
			p.update({'EnableDirectPlay': 'false', 'EnableDirectStream': 'false'})
		body = {'UserId': self.user_id, 'DeviceProfile': profile, 'AutoOpenLiveStream': True}
		if media_source_id:   # konkrétní verze vybraná divákem
			body['MediaSourceId'] = media_source_id
			p['MediaSourceId'] = media_source_id
		return self.post('/Items/%s/PlaybackInfo' % item_id, body, **p)

	def live_ts_url(self, item_id):
		"""kanál pro bouquet přijímače → souvislý MPEG-TS (služba typu 1: neumí HLS). Přímý stream, když ho server dovolí,
		jinak progresivní překódování serverem do TS (Protocol http). Adresa nese klíč (ApiKey) – přijímač neposílá hlavičky."""
		import re
		profile = {'Name': CLIENT, 'MaxStreamingBitrate': 200000000, 'DirectPlayProfiles': [{'Type': 'Video', 'Container': 'ts,mpegts'}],
				   'TranscodingProfiles': [{'Type': 'Video', 'Container': 'ts', 'Protocol': 'http', 'VideoCodec': 'h264',
											'AudioCodec': 'aac,mp3,ac3', 'Context': 'Streaming', 'MaxAudioChannels': '6'}]}
		pi = self.post('/Items/%s/PlaybackInfo' % item_id, {'UserId': self.user_id, 'DeviceProfile': profile, 'AutoOpenLiveStream': True},
					   UserId=self.user_id)
		src = (pi.get('MediaSources') or [None])[0]
		if not src:
			return None
		psid = pi.get('PlaySessionId')
		if src.get('SupportsDirectStream'):
			p = {'static': 'true', 'MediaSourceId': src.get('Id'), 'PlaySessionId': psid, 'api_key': self.token}
			if src.get('LiveStreamId'):
				p['LiveStreamId'] = src['LiveStreamId']
			return self._url('/Videos/%s/stream.ts' % item_id, p)
		u = src.get('TranscodingUrl')
		if not u:
			return None
		u = (self.server + u) if u.startswith('/') else u
		if not re.search(r'[?&]api_?key=', u, re.I):
			u += ('&' if '?' in u else '?') + 'api_key=' + self.token
		return u

	# podle JellyCon play_utils.get_play_url
	def play_url(self, item_id, source, play_session_id, bitrate=None, zive=False, audio_index=None):
		# při překódování vybírá zvuk server – bez AudioStreamIndex vezme výchozí stopu (často angličtinu)
		u, m = self._play_url(item_id, source, play_session_id, bitrate, zive)
		if m == 'Transcode' and audio_index is not None and 'audiostreamindex=' not in u.lower():
			u += ('&' if '?' in u else '?') + 'AudioStreamIndex=%d' % audio_index
		return u, m

	def _play_url(self, item_id, source, play_session_id, bitrate=None, zive=False):
		transcode = bitrate is not None
		if zive:
			# živý kanál (podle JellyCon get_play_url – živá TV jde přes server): přímý stream s LiveStreamId,
			# jinak HLS ze serveru (TranscodingUrl / master.m3u8)
			ls = source.get('LiveStreamId')
			if source.get('SupportsDirectStream') and not transcode:
				p = {'static': 'true', 'MediaSourceId': source.get('Id'), 'PlaySessionId': play_session_id, 'api_key': self.token}
				if ls:
					p['LiveStreamId'] = ls
				return self._url('/Videos/%s/stream.ts' % item_id, p), 'DirectStream'
			if source.get('TranscodingUrl'):
				u = source['TranscodingUrl']
				u = (self.server + u) if u.startswith('/') else u
				if 'api_key=' not in u.lower():
					u += ('&' if '?' in u else '?') + 'api_key=' + self.token
				return u, 'Transcode'
			p = {'MediaSourceId': source.get('Id'), 'DeviceId': self.device_id(), 'PlaySessionId': play_session_id, 'api_key': self.token,
				 'SegmentContainer': 'ts', 'VideoCodec': 'h264', 'AudioCodec': 'aac,ac3', 'VideoBitrate': bitrate or 8000000}
			if ls:
				p['LiveStreamId'] = ls
			return self._url('/Videos/%s/master.m3u8' % item_id, p), 'Transcode'
		if not transcode and (source.get('SupportsDirectStream') or source.get('SupportsDirectPlay')):
			return self._url('/Videos/%s/stream' % item_id, {'static': 'true', 'MediaSourceId': source.get('Id'),
															 'PlaySessionId': play_session_id, 'api_key': self.token}), 'DirectStream'
		if source.get('TranscodingUrl'):
			u = source['TranscodingUrl']
			u = (self.server + u) if u.startswith('/') else u
			if 'api_key=' not in u.lower():
				u += ('&' if '?' in u else '?') + 'api_key=' + self.token
			return u, 'Transcode'
		if source.get('SupportsTranscoding') or transcode:
			return self._url('/Videos/%s/master.m3u8' % item_id, {
				'MediaSourceId': source.get('Id'), 'DeviceId': self.device_id(), 'PlaySessionId': play_session_id,
				'api_key': self.token, 'SegmentContainer': 'ts', 'VideoCodec': 'h264', 'AudioCodec': 'aac,ac3',
				'VideoBitrate': bitrate or 8000000, 'TranscodingMaxAudioChannels': 6}), 'Transcode'
		return self._url('/Videos/%s/stream' % item_id, {'static': 'true', 'MediaSourceId': source.get('Id'),
														 'PlaySessionId': play_session_id, 'api_key': self.token}), 'DirectStream'

	def subtitle_urls(self, item_id, source):
		ret = []
		for s in source.get('MediaStreams') or []:
			if s.get('Type') != 'Subtitle' or not s.get('IsTextSubtitleStream', s.get('IsExternal')):
				continue
			u = s.get('DeliveryUrl')
			if u:
				u = (self.server + u) if u.startswith('/') else u
			else:
				u = self._url('/Videos/%s/%s/Subtitles/%d/0/Stream.srt' % (item_id, source.get('Id'), int(s.get('Index', 0))), {})
			if 'api_key=' not in u.lower():
				u += ('&' if '?' in u else '?') + 'api_key=' + self.token
			ret.append({'url': u, 'lang': (s.get('Language') or '').lower(), 'forced': bool(s.get('IsForced')),
						'default': bool(s.get('IsDefault')), 'title': s.get('DisplayTitle') or s.get('Title') or ''})
		return ret

	# hlášení přehrávání – podle JellyCon play_utils (onPlayBackStarted / report_stopped_playback)
	def report(self, what, d, position=None, paused=False):
		data = {'ItemId': d['item_id'], 'MediaSourceId': d.get('source_id'), 'PlaySessionId': d.get('play_session_id'),
				'PlayMethod': d.get('play_method', 'DirectStream'), 'CanSeek': True, 'IsPaused': paused,
				'QueueableMediaTypes': 'Video'}
		if position is not None:
			data['PositionTicks'] = seconds_to_ticks(position)
		if d.get('live_stream_id'):
			data['LiveStreamId'] = d['live_stream_id']
		path = {'start': '/Sessions/Playing', 'progress': '/Sessions/Playing/Progress', 'stopped': '/Sessions/Playing/Stopped'}[what]
		try:
			self.post(path, data)
		except Exception:
			self.cp.log_exception()

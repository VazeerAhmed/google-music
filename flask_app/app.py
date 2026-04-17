from flask import Flask, render_template, request, jsonify, send_from_directory, Response
from werkzeug.middleware.proxy_fix import ProxyFix
from urllib.parse import quote_plus, unquote
import requests, re, json, time, base64, os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

_INNERTUBE_KEY = 'AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8'
_INNERTUBE_CTX = {'client': {'clientName': 'WEB', 'clientVersion': '2.20231121.08.00', 'hl': 'en', 'gl': 'US'}}
_INNERTUBE_HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36', 'Content-Type': 'application/json', 'Origin': 'https://www.youtube.com', 'Referer': 'https://www.youtube.com/'}
BROWSER_HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36', 'Accept-Language': 'en-US,en;q=0.9', 'Accept': 'text/html,application/xhtml+xml'}
SAAVN_BASE = 'https://www.jiosaavn.com/api.php'
SAAVN_PARAMS = {'_format': 'json', '_marker': '0', 'ctx': 'web6dot0'}
VALID_LANGS = {'hindi', 'english', 'telugu', 'tamil', 'kannada', 'malayalam', 'punjabi', 'bengali', 'marathi', 'gujarati'}

def saavn_headers(language='english'):
    lang = language.lower() if language.lower() in VALID_LANGS else 'english'
    return {**BROWSER_HEADERS, 'cookie': f'L={quote_plus(lang)}; gdpr_acceptance=true; DL=english', 'Accept': 'application/json, text/plain, */*'}

def saavn_get(call, params, language='english', api_v4=False, timeout=8):
    q = {**SAAVN_PARAMS, '__call': call}
    if api_v4: q['api_version'] = 4
    q.update(params)
    r = requests.get(SAAVN_BASE, params=q, headers=saavn_headers(language), timeout=timeout)
    r.raise_for_status()
    try: return r.json()
    except: return json.loads(r.text)

_DES_KEY = b'38346591'
def _decrypt_saavn_url(encrypted_media_url, quality='320kbps'):
    quality_map = {'12kbps': '_12', '48kbps': '_48', '96kbps': '_96', '160kbps': '_160', '320kbps': '_320'}
    suffix = quality_map.get(quality, '_320')
    try:
        from Crypto.Cipher import DES
        import binascii
        try: encrypted = base64.b64decode(encrypted_media_url)
        except: return ''
        cipher = DES.new(_DES_KEY, DES.MODE_ECB)
        decrypted = cipher.decrypt(encrypted)
        pad_len = decrypted[-1]
        if pad_len < 1 or pad_len > 8: return ''
        try: url = decrypted[:-pad_len].decode('utf-8')
        except: return ''
        return re.sub(r'_\d+\.(mp4|m4a|mp3)', f'{suffix}.\\1', url)
    except: return ''

def _format_image_links(raw_image):
    if not raw_image: return []
    return [{'quality': '50x50', 'url': raw_image.replace('150x150', '50x50')}, {'quality': '150x150', 'url': raw_image}, {'quality': '500x500', 'url': raw_image.replace('150x150', '500x500')}]

def _format_download_links(encrypted_url):
    if not encrypted_url: return []
    links = []
    for q in ['12kbps', '48kbps', '96kbps', '160kbps', '320kbps']:
        url = _decrypt_saavn_url(encrypted_url, q)
        if url: links.append({'quality': q, 'url': url})
    return links

def _normalize_song_direct(raw):
    more = raw.get('more_info') or {}
    encrypted_url = raw.get('encrypted_media_url') or more.get('encrypted_media_url') or ''
    image_raw = raw.get('image') or more.get('image') or ''
    primary_names = raw.get('primary_artists') or more.get('primary_artists') or raw.get('singers') or more.get('singers') or more.get('music') or ''
    primary_ids = raw.get('primary_artists_id') or more.get('primary_artists_id') or ''
    artist_list = [{'id': aid.strip(), 'name': name.strip()} for name, aid in zip(primary_names.split(',') if primary_names else [], (primary_ids.split(',') if primary_ids else []) + [''] * 20) if name.strip()]
    return {
        'id': raw.get('id', ''),
        'name': raw.get('song') or raw.get('title') or raw.get('name') or '',
        'type': 'song',
        'album': {'id': raw.get('albumid') or more.get('album_id') or '', 'name': raw.get('album') or more.get('album') or '', 'url': raw.get('album_url') or more.get('album_url') or ''},
        'year': raw.get('year') or more.get('year') or '',
        'releaseDate': raw.get('release_date') or more.get('release_date') or '',
        'duration': raw.get('duration') or more.get('duration') or '0',
        'label': raw.get('label') or more.get('label') or '',
        'primaryArtists': primary_names,
        'language': raw.get('language') or more.get('language') or '',
        'hasLyrics': raw.get('has_lyrics') or more.get('has_lyrics') or 'false',
        'playCount': str(raw.get('play_count') or more.get('play_count') or ''),
        'url': raw.get('perma_url') or more.get('perma_url') or '',
        'image': _format_image_links(image_raw),
        'downloadUrl': _format_download_links(encrypted_url),
        'artists': {'primary': artist_list},
        'vfile_url': raw.get('vfile_url') or more.get('vfile_url') or ''
    }

_rate_log = defaultdict(list)
RATE_LIMIT_MAX = 20
RATE_LIMIT_WIN = 60

def is_rate_limited(ip):
    now = time.time()
    recent = [t for t in _rate_log[ip] if now - t < RATE_LIMIT_WIN]
    if len(recent) >= RATE_LIMIT_MAX:
        _rate_log[ip] = recent
        return True
    recent.append(now)
    _rate_log[ip] = recent
    return False

def _clean_rate_log():
    now = time.time()
    stale = [ip for ip, ts in list(_rate_log.items()) if not any(now - t < RATE_LIMIT_WIN for t in ts)]
    for ip in stale: del _rate_log[ip]

_clean_counter = 0
_YT_ID_RE = re.compile(r'^[A-Za-z0-9_-]{11}$')
def is_valid_video_id(vid_id): return bool(_YT_ID_RE.match(vid_id))

@app.route('/')
def home(): return send_from_directory(app.template_folder or 'templates', 'index.html', mimetype='text/html')

@app.route('/manifest.json')
def manifest(): return send_from_directory('static', 'manifest.json', mimetype='application/manifest+json')

@app.route('/sw.js')
def service_worker(): return send_from_directory('static', 'sw.js', mimetype='application/javascript')

@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/') or request.path.startswith('/podcast/') or request.path.startswith('/audiobook/'):
        return jsonify({'success': False, 'error': 'Not found'}), 404
    return "Not Found", 404

@app.errorhandler(500)
def internal_error(error):
    if request.path.startswith('/api/') or request.path.startswith('/podcast/') or request.path.startswith('/audiobook/'):
        return jsonify({'success': False, 'error': 'Internal server error'}), 500
    return "Internal Server Error", 500

@app.route('/api/saavn/search/songs')
def saavn_search_songs():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    query = request.args.get('query', '').strip()
    limit = min(int(request.args.get('limit', 20)), 50)
    page = int(request.args.get('page', 1))
    lang = request.args.get('language', 'english').strip()
    if not query: return jsonify({'success': False, 'data': {'results': [], 'total': 0}})
    try:
        if page > 1:
            raw = saavn_get('search.getResults', {'q': query, 'p': page, 'n': limit}, language=lang)
            song_data = raw.get('results') or []
        else:
            raw = saavn_get('search.getTopSearchResults', {'q': query, 'n': limit, 'n_song': limit, 'n_album': 0, 'n_playlist': 0, 'n_artist': 0}, language=lang, api_v4=True)
            song_data = (raw.get('song') or {}).get('data') or []
            if not song_data:
                raw2 = saavn_get('search.getResults', {'q': query, 'p': 0, 'n': limit}, language=lang)
                song_data = raw2.get('results') or []
        results = [_normalize_song_direct(s) for s in song_data if isinstance(s, dict)]
        return jsonify({'success': True, 'data': {'total': len(results), 'start': 0, 'results': results}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/search/albums')
def saavn_search_albums():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    query = request.args.get('query', '').strip()
    limit = min(int(request.args.get('limit', 12)), 50)
    page = int(request.args.get('page', 1))
    try:
        raw = saavn_get('search.getAlbumResults', {'q': query, 'p': page, 'n': limit}, language='english')
        results = raw.get('results') or []
        albums = [{'id': a.get('id') or a.get('albumid') or '', 'name': a.get('title') or a.get('name') or '', 'url': a.get('perma_url') or '', 'image': _format_image_links(a.get('image', '')), 'year': (a.get('more_info') or {}).get('year') or a.get('year') or '', 'songCount': (a.get('more_info') or {}).get('song_count') or '', 'primaryArtists': (a.get('more_info') or {}).get('music') or '', 'language': (a.get('more_info') or {}).get('language') or ''} for a in results]
        return jsonify({'success': True, 'data': {'total': raw.get('total', len(albums)), 'results': albums}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/search/artists')
def saavn_search_artists():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    query = request.args.get('query', '').strip()
    lang = request.args.get('lang', 'english')
    limit = min(int(request.args.get('limit', 10)), 50)
    page = int(request.args.get('page', 1))
    try:
        raw = saavn_get('search.getArtistResults', {'q': query, 'p': page, 'n': limit}, language=lang)
        results = raw.get('results') or []
        artists = [{'id': a.get('id') or a.get('artistid') or '', 'name': a.get('title') or a.get('name') or '', 'url': a.get('perma_url') or '', 'image': _format_image_links(a.get('image', '')), 'follower_count': (a.get('more_info') or {}).get('follower_count') or '0', 'isVerified': (a.get('more_info') or {}).get('is_verified') or False} for a in results]
        return jsonify({'success': True, 'data': {'total': raw.get('total', len(artists)), 'results': artists}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/search/playlists')
def saavn_search_playlists():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    query = request.args.get('query', '').strip()
    lang = request.args.get('lang', 'english')
    limit = min(int(request.args.get('limit', 8)), 50)
    page = int(request.args.get('page', 1))
    try:
        raw = saavn_get('search.getPlaylistResults', {'q': query, 'p': page, 'n': limit}, language=lang)
        results = raw.get('results') or []
        playlists = [{'id': p.get('id') or p.get('listid') or '', 'name': p.get('title') or p.get('name') or '', 'url': p.get('perma_url') or '', 'image': _format_image_links(p.get('image', '')), 'songCount': (p.get('more_info') or {}).get('song_count') or '', 'language': (p.get('more_info') or {}).get('language') or '', 'firstname': (p.get('more_info') or {}).get('firstname') or ''} for p in results]
        return jsonify({'success': True, 'data': {'total': raw.get('total', len(playlists)), 'results': playlists}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/songs')
def saavn_song_details():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    song_id = request.args.get('id', '').strip()
    if not song_id: return jsonify({'success': False, 'error': 'id required'}), 400
    try:
        raw = saavn_get('song.getDetails', {'pids': song_id})
        if isinstance(raw, list): songs_raw = raw
        elif isinstance(raw, dict):
            if 'songs' in raw: songs_raw = raw['songs']
            else: songs_raw = [v for v in raw.values() if isinstance(v, dict)]
        else: songs_raw = []
        songs = [_normalize_song_direct(s) for s in songs_raw if isinstance(s, dict)]
        return jsonify({'success': True, 'data': {'songs': songs}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/albums')
def saavn_album_details():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    album_id = request.args.get('id', '').strip()
    if not album_id: return jsonify({'success': False, 'error': 'id required'}), 400
    try:
        raw = saavn_get('content.getAlbumDetails', {'albumid': album_id})
        songs = [_normalize_song_direct(s) for s in (raw.get('songs') or raw.get('list') or [])]
        return jsonify({'success': True, 'data': {'id': raw.get('albumid') or album_id, 'name': raw.get('title') or raw.get('name') or '', 'image': _format_image_links(raw.get('image', '')), 'songs': songs, 'year': raw.get('year') or '', 'language': raw.get('language') or '', 'primaryArtists': raw.get('primary_artists') or ''}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/playlists')
def saavn_playlist_details():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    pid = request.args.get('id', '').strip()
    if not pid: return jsonify({'success': False, 'error': 'id required'}), 400
    def _extract_songs(r):
        if not r or not isinstance(r, dict): return []
        for key in ('list', 'songs', 'content_list'):
            val = r.get(key)
            if isinstance(val, list) and len(val) > 0: return val
            if isinstance(val, str) and val.strip().startswith('['):
                try:
                    parsed = json.loads(val)
                    if isinstance(parsed, list) and len(parsed) > 0: return parsed
                except: pass
        return []
    raw = {}
    try:
        m1_params = {'_format': 'json', '_marker': '0', '__call': 'playlist.getDetails', 'listid': pid, 'api_version': '4', 'ctx': 'web6dot0', 'n': 50, 'p': 1}
        r1 = requests.get(SAAVN_BASE, params=m1_params, headers=saavn_headers(), timeout=8)
        try: raw = r1.json()
        except: raw = json.loads(r1.text) if r1.text else {}
        sl = _extract_songs(raw)
        perma_guess = raw.get('perma_url', '')
        if not sl:
            perma = perma_guess
            token = perma.rstrip('/').split('/')[-1] if perma else pid
            raw2 = saavn_get('webapi.get', {'type': 'playlist', 'token': token, 'p': 1, 'n': 50})
            sl2 = _extract_songs(raw2)
            if sl2: raw = raw2; sl = sl2
        str_ids = [s for s in sl if isinstance(s, str) and s.strip()]
        sl_dicts = [s for s in sl if isinstance(s, dict)]
        if str_ids and not sl_dicts:
            BATCH = 20
            fetched = []
            for i in range(0, len(str_ids), BATCH):
                chunk = str_ids[i:i + BATCH]
                try:
                    resp = saavn_get('song.getDetails', {'pids': ','.join(chunk)}, timeout=10)
                    if isinstance(resp, list): fetched.extend(resp)
                    elif isinstance(resp, dict):
                        if 'songs' in resp: fetched.extend(resp['songs'])
                        else: fetched.extend([v for v in resp.values() if isinstance(v, dict)])
                except: pass
            sl_dicts = [s for s in fetched if isinstance(s, dict)]
        songs = [_normalize_song_direct(s) for s in sl_dicts]
        return jsonify({'success': True, 'data': {'id': raw.get('listid') or raw.get('id') or pid, 'name': raw.get('listname') or raw.get('title') or '', 'image': _format_image_links(raw.get('image', '')), 'songs': songs, 'language': raw.get('language') or '', 'songCount': raw.get('list_count') or len(songs)}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/playlists/top')
def saavn_top_playlists():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    lang = request.args.get('lang', 'hindi').strip().lower()
    limit = min(int(request.args.get('limit', 50)), 100)
    page = int(request.args.get('page', 1))
    
    try:
        # Some APIs return few featured playlists. Using search yields more comprehensive results for a language.
        if page > 1:
            raw = saavn_get('search.getPlaylistResults', {'q': lang, 'p': page, 'n': limit}, language=lang)
        else:
            raw = saavn_get('content.getFeaturedPlaylists', {'language': lang, 'n': limit, 'p': page}, language=lang)
            
        def _extract_list(r):
            if isinstance(r, list): return r
            if not isinstance(r, dict): return []
            for k in ('data', 'results', 'list'):
                v = r.get(k)
                if isinstance(v, list): return v
                if isinstance(v, dict):
                    for k2 in ('data', 'results', 'list'):
                        inner = v.get(k2)
                        if isinstance(inner, list): return inner
            return []
        playlists = []
        for item in _extract_list(raw):
            if not isinstance(item, dict) or not (item.get('id') or item.get('listid')): continue
            mi = item.get('more_info') or {}
            playlists.append({'id': item.get('id') or item.get('listid') or '', 'name': item.get('title') or item.get('listname') or item.get('name') or '', 'image': _format_image_links(item.get('image', '')), 'type': item.get('type') or 'playlist', 'url': item.get('perma_url') or '', 'language': mi.get('language') or item.get('language') or lang, 'songCount': mi.get('song_count') or item.get('list_count') or ''})
        return jsonify({'success': True, 'data': {'results': playlists}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/artists')
def saavn_artist_details():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    artist_id = request.args.get('id', '').strip()
    if not artist_id: return jsonify({'success': False, 'error': 'id required'}), 400
    try:
        raw = saavn_get('artist.getArtistPageDetails', {'artistId': artist_id}, api_v4=True)
        top_songs = [_normalize_song_direct(s) for s in (raw.get('topSongs') or raw.get('top_songs') or [])]
        return jsonify({'success': True, 'data': {'id': raw.get('artistId') or artist_id, 'name': raw.get('name') or '', 'image': _format_image_links(raw.get('image', '')), 'followerCount': raw.get('follower_count') or '0', 'isVerified': raw.get('is_verified') or False, 'bio': raw.get('bio') or '', 'topSongs': top_songs}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

CACHE_FILE = 'homepage_cache.json'
CACHE_TIME = 86400

def get_file_cache(lang):
    if not os.path.exists(CACHE_FILE): return None
    try:
        with open(CACHE_FILE, 'r', encoding='utf-8') as f: cache_data = json.load(f)
        if lang in cache_data:
            saved_time = cache_data[lang].get('timestamp', 0)
            if time.time() - saved_time < CACHE_TIME: return cache_data[lang]['data']
    except: pass
    return None

def save_file_cache(lang, data):
    cache_data = {}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f: cache_data = json.load(f)
        except: pass
    cache_data[lang] = {'timestamp': time.time(), 'data': data}
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f: json.dump(cache_data, f)
    except: pass

@app.route('/api/saavn/browse')
def saavn_browse():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    lang = request.args.get('lang', 'hindi').strip().lower()
    if lang not in VALID_LANGS: lang = 'hindi'
    force_refresh = request.args.get('refresh', 'false').lower() == 'true'
    if not force_refresh:
        cached_response = get_file_cache(lang)
        if cached_response: return jsonify(cached_response)
    def _parse_playlist_item(item, fallback_lang):
        mi = item.get('more_info') or {}
        return {'id': item.get('id') or item.get('listid') or '', 'name': item.get('title') or item.get('listname') or item.get('name') or '', 'image': _format_image_links(item.get('image', '')), 'type': item.get('type') or 'playlist', 'url': item.get('perma_url') or '', 'language': mi.get('language') or item.get('language') or fallback_lang, 'songCount': mi.get('song_count') or item.get('list_count') or ''}
    def _parse_album_item(item, fallback_lang):
        mi = item.get('more_info') or {}
        return {'id': item.get('id') or item.get('albumid') or '', 'name': item.get('title') or item.get('name') or '', 'image': _format_image_links(item.get('image', '')), 'type': 'album', 'url': item.get('perma_url') or '', 'language': mi.get('language') or item.get('language') or fallback_lang, 'year': mi.get('year') or item.get('year') or '', 'primaryArtists': mi.get('music') or mi.get('primary_artists') or ''}
    def _parse_artist_item(item):
        mi = item.get('more_info') or {}
        return {'id': item.get('id') or item.get('artistid') or '', 'name': item.get('title') or item.get('name') or '', 'image': _format_image_links(item.get('image', '')), 'type': 'artist', 'url': item.get('perma_url') or '', 'followerCount': mi.get('follower_count') or '0'}
    def safe_get(call, params):
        try: return saavn_get(call, params, language=lang, timeout=6)
        except: return {}
    try:
        calls = {'featured': ('content.getFeaturedPlaylists', {'language': lang, 'n': 20, 'p': 0}), 'charts': ('content.getCharts', {'language': lang, 'n': 20, 'p': 0}), 'albums': ('content.getAlbums', {'language': lang, 'n': 20, 'p': 0}), 'artists': ('content.getTopArtists', {'language': lang, 'n': 10, 'p': 0})}
        results = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(safe_get, call, params): key for key, (call, params) in calls.items()}
            for future in as_completed(futures):
                key = futures[future]
                results[key] = future.result()
        def _extract_list(raw):
            if isinstance(raw, list): return raw
            if not isinstance(raw, dict): return []
            for key in ('data', 'results', 'list'):
                val = raw.get(key)
                if isinstance(val, list): return val
                if isinstance(val, dict):
                    for k2 in ('data', 'results', 'list'):
                        inner = val.get(k2)
                        if isinstance(inner, list): return inner
            return []
        feat_list = _extract_list(results.get('featured') or {})
        trending = [_parse_playlist_item(i, lang) for i in feat_list[:20] if isinstance(i, dict) and (i.get('id') or i.get('listid'))]
        chart_list = _extract_list(results.get('charts') or {})
        charts = [_parse_playlist_item(i, lang) for i in chart_list[:20] if isinstance(i, dict) and (i.get('id') or i.get('listid'))]
        album_list = _extract_list(results.get('albums') or {})
        new_releases = [_parse_album_item(i, lang) for i in album_list[:20] if isinstance(i, dict) and (i.get('id') or i.get('albumid'))]
        artist_list = _extract_list(results.get('artists') or {})
        top_artists = [_parse_artist_item(i) for i in artist_list[:10] if isinstance(i, dict) and (i.get('id') or i.get('artistid'))]
        final_response = {'success': True, 'data': {'language': lang, 'trending': trending, 'charts': charts, 'new_releases': new_releases, 'top_artists': top_artists}}
        save_file_cache(lang, final_response)
        return jsonify(final_response)
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/saavn/stream')
def saavn_stream():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'success': False, 'error': 'rate_limited'}), 429
    song_id = request.args.get('id', '').strip()
    quality = request.args.get('quality', '320kbps').strip()
    if not song_id: return jsonify({'success': False, 'error': 'id required'}), 400
    if quality not in ('12kbps','48kbps','96kbps','160kbps','320kbps'): quality = '320kbps'
    try:
        raw = saavn_get('song.getDetails', {'pids': song_id})
        if isinstance(raw, list): songs_r = raw
        elif isinstance(raw, dict):
            if 'songs' in raw: songs_r = raw['songs']
            else: songs_r = [v for v in raw.values() if isinstance(v, dict)]
        else: songs_r = []
        if not songs_r: return jsonify({'success': False, 'error': 'song not found'}), 404
        song = songs_r[0]
        enc = song.get('encrypted_media_url', '')
        url = _decrypt_saavn_url(enc, quality)
        if not url: return jsonify({'success': False, 'error': 'decrypt failed — install pycryptodome'}), 500
        return jsonify({'success': True, 'data': {'url': url, 'quality': quality}})
    except Exception as e: return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/yt-search')
def api_yt_search():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'videos': [], 'error': 'rate_limited'}), 429
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2: return jsonify({'videos': []})
    if len(query) > 150: return jsonify({'error': 'Query too long'}), 400
    try:
        videos = []
        try:
            url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
            r = requests.get(url, headers=BROWSER_HEADERS, timeout=8)
            match = re.search(r'var ytInitialData = (\{.*?\});</script>', r.text, re.DOTALL)
            if match:
                data = json.loads(match.group(1))
                contents = (data.get('contents', {}).get('twoColumnSearchResultsRenderer', {}).get('primaryContents', {}).get('sectionListRenderer', {}).get('contents', []))
                for section in contents:
                    for item in section.get('itemSectionRenderer', {}).get('contents', []):
                        vr = item.get('videoRenderer', {})
                        if not vr: continue
                        vid_id = vr.get('videoId', '')
                        title = vr.get('title', {}).get('runs', [{}])[0].get('text', '')
                        author = vr.get('ownerText', {}).get('runs', [{}])[0].get('text', '')
                        duration = vr.get('lengthText', {}).get('simpleText', '')
                        if not vid_id or not title or not duration: continue
                        if not is_valid_video_id(vid_id): continue
                        videos.append({'id': vid_id, 'title': title, 'author': author, 'duration': duration, 'thumbnail': f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg"})
                        if len(videos) >= 12: break
                    if len(videos) >= 12: break
            if not videos:
                seen = set()
                for vid_id, title in re.findall(r'"videoId":"([^"]{11})".*?"text":"([^"]+)"', r.text):
                    if vid_id in seen or not is_valid_video_id(vid_id): continue
                    seen.add(vid_id)
                    videos.append({'id': vid_id, 'title': title, 'author': '', 'duration': '', 'thumbnail': f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg"})
                    if len(videos) >= 12: break
        except: pass
        if not videos:
            try:
                innertube_search_url = 'https://www.youtube.com/youtubei/v1/search'
                payload = {'query': query, 'context': _INNERTUBE_CTX, 'params': 'EgIQAQ%3D%3D'}
                sr = requests.post(f'{innertube_search_url}?key={_INNERTUBE_KEY}', json=payload, headers=_INNERTUBE_HEADERS, timeout=8)
                if sr.ok:
                    sd = sr.json()
                    items = []
                    try: items = (sd['contents']['twoColumnSearchResultsRenderer']['primaryContents']['sectionListRenderer']['contents'][0]['itemSectionRenderer']['contents'])
                    except: pass
                    for item in items:
                        vr = item.get('videoRenderer', {})
                        if not vr: continue
                        vid_id = vr.get('videoId', '')
                        if not vid_id or not is_valid_video_id(vid_id): continue
                        vtitle = vr.get('title', {}).get('runs', [{}])[0].get('text', '')
                        vauthor = vr.get('ownerText', {}).get('runs', [{}])[0].get('text', '')
                        vdur = vr.get('lengthText', {}).get('simpleText', '')
                        videos.append({'id': vid_id, 'title': vtitle, 'author': vauthor, 'duration': vdur, 'thumbnail': f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg"})
                        if len(videos) >= 12: break
            except: pass
        return jsonify({'videos': videos})
    except Exception as e: return jsonify({'videos': [], 'error': str(e)}), 500

@app.route('/api/yt-check')
def api_yt_check():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'videos': [], 'error': 'rate_limited'}), 429
    raw_ids = request.args.get('ids', '').split(',')
    embeddable = []
    for vid_id in raw_ids[:12]:
        vid_id = vid_id.strip()
        if not vid_id or not is_valid_video_id(vid_id): continue
        try:
            r = requests.get('https://www.youtube.com/oembed', params={'url': f'https://www.youtube.com/watch?v={vid_id}', 'format': 'json'}, headers=BROWSER_HEADERS, timeout=4)
            if r.status_code == 200:
                d = r.json()
                embeddable.append({'id': vid_id, 'title': d.get('title', ''), 'author': d.get('author_name', ''), 'thumbnail': f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg"})
        except: pass
    return jsonify({'videos': embeddable})

@app.after_request
def after_request_tasks(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    global _clean_counter
    _clean_counter += 1
    if _clean_counter >= 100:
        _clean_counter = 0
        _clean_rate_log()
    return response

def _norm_show(item, fallback_lang='hindi'):
    mi = item.get('more_info') or {}
    raw_img = item.get('image') or mi.get('image') or ''
    img = _format_image_links(raw_img) if raw_img else []
    img_url = img[-1]['url'] if img else (raw_img if isinstance(raw_img, str) else '')
    return {'id': item.get('id') or mi.get('show_id') or '', 'title': item.get('title') or item.get('name') or '', 'publisher': (mi.get('publisher_name') or mi.get('label') or item.get('subtitle') or item.get('artist_name') or ''), 'image': img_url, 'language': mi.get('language') or item.get('language') or fallback_lang, 'type': 'podcast', 'url': item.get('perma_url') or '', 'episodeCount': mi.get('episode_count') or mi.get('season_number') or ''}

@app.route('/podcast/browse')
def podcast_browse():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'results': [], 'error': 'rate_limited'}), 429
    lang = request.args.get('language', 'hindi').strip()
    category = request.args.get('category', 'trending').strip()
    cat_map = {'trending': 'podcast show episode', 'talk': 'podcast talk interview conversation', 'news': 'news podcast current affairs', 'business': 'business finance entrepreneur podcast', 'health': 'health wellness yoga meditation podcast', 'comedy': 'comedy fun podcast', 'crime': 'crime thriller mystery podcast'}
    q = cat_map.get(category, 'podcast show')
    results = []
    try:
        raw = saavn_get('search.getTopSearchResults', {'q': q, 'n': 12, 'n_song': 0, 'n_album': 0, 'n_playlist': 0, 'n_artist': 0}, language=lang, api_v4=True)
        shows = raw.get('show') or raw.get('shows') or {}
        items = shows.get('data') or (shows if isinstance(shows, list) else [])
        results = [_norm_show(i, lang) for i in items if i.get('id')]
    except: pass
    if not results:
        try:
            raw2 = saavn_get('search.getShowResults', {'q': q, 'p': 0, 'n': 12}, language=lang, api_v4=True)
            items2 = raw2 if isinstance(raw2, list) else raw2.get('results') or []
            results = [_norm_show(i, lang) for i in items2 if i.get('id')]
        except: pass
    if not results:
        try:
            raw3 = saavn_get('search.getSongResults', {'q': q, 'p': 0, 'n': 20}, language=lang)
            all3 = raw3 if isinstance(raw3, list) else raw3.get('results') or []
            items3 = [i for i in all3 if i.get('type') in ('show', 'podcast')]
            results = [_norm_show(i, lang) for i in items3 if i.get('id')]
        except: pass
    return jsonify({'results': results, 'total': len(results)})

@app.route('/podcast/search')
def podcast_search():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'results': [], 'error': 'rate_limited'}), 429
    q = request.args.get('q', '').strip()
    lang = request.args.get('language', 'hindi').strip()
    offset = int(request.args.get('offset', 0))
    if not q: return jsonify({'results': []})
    items = []
    try:
        raw = saavn_get('search.getTopSearchResults', {'q': q, 'p': offset // 10, 'n': 10, 'n_song': 0, 'n_album': 0, 'n_playlist': 0, 'n_artist': 0}, language=lang, api_v4=True)
        shows = raw.get('show') or raw.get('shows') or {}
        items = shows.get('data') or (shows if isinstance(shows, list) else [])
    except: pass
    if not items:
        try:
            raw2 = saavn_get('search.getShowResults', {'q': q, 'p': offset // 10, 'n': 10}, language=lang, api_v4=True)
            items = raw2 if isinstance(raw2, list) else raw2.get('results') or []
        except: pass
    if not items:
        try:
            raw3 = saavn_get('search.getSongResults', {'q': q + ' podcast show', 'p': offset // 10, 'n': 20}, language=lang)
            all3 = raw3 if isinstance(raw3, list) else raw3.get('results') or []
            items = [i for i in all3 if i.get('type') in ('show', 'podcast', 'episode')]
        except: pass
    results = [_norm_show(i, lang) for i in items if i.get('id')]
    return jsonify({'results': results, 'total': len(results)})

@app.route('/podcast/episodes')
def podcast_episodes():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'episodes': [], 'error': 'rate_limited'}), 429
    show_id = request.args.get('id', '').strip()
    page = int(request.args.get('page', 0))
    if not show_id: return jsonify({'episodes': [], 'error': 'id required'}), 400
    try:
        raw = saavn_get('show.getEpisodes', {'showid': show_id, 'p': page, 'n': 10}, api_v4=True)
        eps_raw = raw if isinstance(raw, list) else raw.get('episodes') or []
        episodes = []
        for ep in eps_raw:
            mi = ep.get('more_info') or {}
            enc_url = ep.get('encrypted_media_url') or mi.get('encrypted_media_url') or ''
            audio_url = _decrypt_saavn_url(enc_url, '96kbps') if enc_url else ''
            episodes.append({'id': ep.get('id') or '', 'title': ep.get('title') or ep.get('name') or '', 'description': mi.get('description') or ep.get('description') or '', 'duration': ep.get('duration') or mi.get('duration') or 0, 'date': ep.get('release_date') or mi.get('release_date') or '', 'image': ep.get('image') or '', 'audio_url': audio_url, 'url': ep.get('perma_url') or ''})
        return jsonify({'episodes': episodes})
    except Exception as e: return jsonify({'episodes': [], 'error': str(e)}), 500

@app.route('/audiobook/search')
def audiobook_search():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'results': [], 'error': 'rate_limited'}), 429
    q = request.args.get('q', '').strip()
    lang = request.args.get('language', 'english').strip()
    if not q: return jsonify({'results': []})
    try:
        raw = saavn_get('search.getAlbumResults', {'q': q + ' audiobook', 'p': 0, 'n': 10}, language=lang)
        items = raw.get('results') or []
        results = []
        for item in items:
            mi = item.get('more_info') or {}
            results.append({'id': item.get('id') or '', 'title': item.get('title') or item.get('name') or '', 'author': mi.get('music') or mi.get('primary_artists') or '', 'image': item.get('image') or '', 'language': mi.get('language') or lang, 'year': mi.get('year') or '', 'type': 'audiobook', 'url': item.get('perma_url') or ''})
        return jsonify({'results': results})
    except Exception as e: return jsonify({'results': [], 'error': str(e)}), 500

@app.route('/audiobook/chapters')
def audiobook_chapters():
    ip = request.remote_addr
    if is_rate_limited(ip): return jsonify({'chapters': [], 'error': 'rate_limited'}), 429
    album_id = request.args.get('id', '').strip()
    if not album_id: return jsonify({'chapters': [], 'error': 'id required'}), 400
    try:
        raw = saavn_get('content.getAlbumDetails', {'albumid': album_id})
        songs = raw.get('songs') or raw.get('list') or []
        chapters = [_normalize_song_direct(s) for s in songs]
        return jsonify({'success': True, 'title': raw.get('title') or raw.get('name') or '', 'image': _format_image_links(raw.get('image', '')), 'chapters': chapters})
    except Exception as e: return jsonify({'chapters': [], 'error': str(e)}), 500

@app.route('/health')
def health(): return 'OK', 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=port, debug=False)

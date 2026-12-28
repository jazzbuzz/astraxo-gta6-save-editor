# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The figure's other shapes (engine/moreshapes.py, 2026-12-24): guard, fixed host, only names of the list, limits, broken files,
the cache on disk (gzip, renamed into place, checked when read, oldest out first), offline, one download for two asks, slim.
No internet: the network is a stand-in (moreshapes.OPEN). Run: python -I engine/test_moreshapes.py"""
import gzip
import io
import json
import os
import shutil
import socket
import struct
import sys
import tempfile
import threading
import time
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import moreshapes as M  # noqa: E402

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def glb(n=40, uri=False, own='', relief=''):
    """A small skinned-less glTF like his: positions, normals, uv, two uv sets more, a tangent, the region colour."""
    pos = struct.pack('<%df' % (n * 3), *[(i % 7) * 0.01 for i in range(n * 3)])
    nor = struct.pack('<%df' % (n * 3), *([0.0, 0.0, 1.0] * n))
    uv = struct.pack('<%df' % (n * 2), *[(i % 10) / 10 for i in range(n * 2)])
    tan = struct.pack('<%df' % (n * 4), *([1.0, 0, 0, 1] * n))
    col = bytes([i % 256 for i in range(n * 4)])
    idx = struct.pack('<%dI' % n, *range(n))
    blobs = [pos, nor, uv, uv, tan, col, idx]
    b, views, off = b'', [], 0
    for x in blobs:
        views.append({'buffer': 0, 'byteOffset': len(b), 'byteLength': len(x)})
        b += x + b'\0' * (-len(x) % 4)
    acc = [{'bufferView': 0, 'componentType': 5126, 'count': n, 'type': 'VEC3', 'min': [0, 0, 0], 'max': [0.06] * 3},
           {'bufferView': 1, 'componentType': 5126, 'count': n, 'type': 'VEC3'},
           {'bufferView': 2, 'componentType': 5126, 'count': n, 'type': 'VEC2'},
           {'bufferView': 3, 'componentType': 5126, 'count': n, 'type': 'VEC2'},
           {'bufferView': 4, 'componentType': 5126, 'count': n, 'type': 'VEC4'},
           {'bufferView': 5, 'componentType': 5121, 'count': n, 'type': 'VEC4', 'normalized': True},
           {'bufferView': 6, 'componentType': 5125, 'count': n, 'type': 'SCALAR'}]
    j = {'asset': {'version': '2.0', 'generator': 'sixng-extractor'}, 'buffers': [{'byteLength': len(b)}], 'bufferViews': views, 'accessors': acc,
         'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'TEXCOORD_1': 3, 'TANGENT': 4, '_COLOR0': 5}, 'indices': 6, 'material': 0}]}],
         'materials': [{'name': 'shader00', 'extras': {'shader_name': 'ped_standard_muv', 'textures': ['x' * 400]}}],
         'nodes': [{'mesh': 0}], 'scenes': [{'nodes': [0]}], 'scene': 0}
    if uri:
        j['images'] = [{'uri': '../../../textures/ttpf/%s.png' % (relief or 0)}]
        j['textures'] = [{'source': 0}]
        j['materials'][0]['normalTexture'] = {'index': 0}
    if own:
        j.setdefault('images', []).append({'uri': '../../../textures/ttpf/%s.png' % own})
        j.setdefault('textures', []).append({'source': len(j['images']) - 1})
        j['materials'][0]['pbrMetallicRoughness'] = {'baseColorTexture': {'index': len(j['textures']) - 1}}
    js = json.dumps(j).encode()
    js += b' ' * (-len(js) % 4)
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(b), 0x004E4942) + b
    return b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body


PNG = b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + b'\0' * 17
OWN, FOLDS = 'abcdef0123456789', '0123456789abcdef'
WEBP = b'RIFF' + struct.pack('<I', 4 + 8 + 4) + b'WEBP' + b'VP8 ' + struct.pack('<I', 4) + b'\0\0\0\0'


class Answer:
    def __init__(self, url, body, ctype, status=200, gz=False, length=True):
        self.url, self.status, self._b = url, status, io.BytesIO(gzip.compress(body) if gz else body)
        self.headers = {'Content-Type': ctype}
        if gz:
            self.headers['Content-Encoding'] = 'gzip'
        if length:
            self.headers['Content-Length'] = str(len(self._b.getvalue()))

    def geturl(self):
        return self.url

    def read1(self, n):
        return self._b.read(n)

    def close(self):
        pass


SEEN, LOCK = [], threading.Lock()
NET = {'mode': 'ok', 'delay': 0.0}
DOC = M.the_list()
NAMES = sorted(n for n, x in DOC['shapes'].items() if not x[2])[:6]
GEN = next(n for n, x in DOC['shapes'].items() if x[2])
TEXA = next(a for a, k in DOC['tex'].items() if k & 1)
TEXB = next(a for a, k in DOC['tex'].items() if k & 2)


def fake(url, headers, timeout):
    with LOCK:
        SEEN.append((url, dict(headers)))
    if NET['delay']:
        time.sleep(NET['delay'])
    mode = NET['mode']
    if mode == 'offline':
        raise OSError('no network')
    if mode == '404':
        raise urllib.error.HTTPError(url, 404, 'gone', {}, None)
    if mode == 'redirect':
        return Answer(url.replace('build.', 'other.'), glb(), 'model/gltf-binary')
    if mode == 'big':
        return Answer(url, b'x' * (M.SHAPE_MAX + 10), 'model/gltf-binary', length=False)
    if mode == 'broken':
        return Answer(url, glb()[:-40], 'model/gltf-binary')
    if mode == 'html':
        return Answer(url, b'<html>', 'text/html')
    if '/tex/' in url:
        return Answer(url, WEBP, 'image/webp')
    if '/textures/ttpf/' in url:
        return Answer(url, NET.get('pic') or PNG, 'image/png')
    if NET.get('own'):
        return Answer(url, glb(uri=True, own=OWN, relief=FOLDS), 'model/gltf-binary')
    return Answer(url, glb(uri=True), 'model/gltf-binary', gz=True)


# a host of the kind 'https' (a page that makes the files when they are asked for) is tested with a made-up address: since 2026-12-28 the program has only its own place
# ('ours', PART ours at the end), but a source of either kind can be written into SOURCES
OURS, HOST = M.SOURCES[1], {'kind': 'https', 'host': 'https://build.example.test', 'shape': '/ex/{m}/model.glb', 'gen': '/gen/{g}.glb?v={v}', 'tex': '/tex/{a}?s=512{c}',
                            'own': '/ex/{top}/textures/ttpf/{p}.png', 'relief': '/ex/{top}/textures/ttpf/{p}.png'}
M.SOURCES[1] = HOST
LINE_N = M.THREADS, M.MOST                         # (the line of the downloads is tested with small numbers: its rule is the same for any)
M.THREADS, M.MOST = 3, 4
M.OPEN = fake
M.BAD_WAIT = 0.0
os.environ.pop('AXO_MORE_DIR', None)
tmp = Path(tempfile.mkdtemp(prefix='more-test-'))
OK_H = {'Host': '127.0.0.1:1', 'X-Stage3D': '1'}
try:
    # ---- the list itself
    raw = (HERE / 'others' / 'moreshapes.json').read_bytes()
    check(len(raw) < 1 << 20, 'the list is small (under 1 MB)', len(raw))
    check(DOC['format'] == 'astra-more/1' and len(DOC['shapes']) > 3000, 'the list names thousands of shapes', len(DOC['shapes']))
    # Save Garage's figure has one model and one colour per item (its basic version): every version of our list that looks different has a shape of its own
    d = json.loads((HERE / 'others' / 'allparts.json').read_text(encoding='utf-8'))['names']
    looks, where, base_at, none, other = {}, {}, d['STATES'].index('44e21c90'), [], 0
    for c in d['CARDS']:
        for o in range(0, len(c[8]), 6):
            looks.setdefault(c[8][o], {}).setdefault(c[8][o + 1], set()).add((c[3], c[8][o + 2], c[8][o + 3]))
    for item, by in looks.items():
        for st, mine in by.items():
            if st != base_at and not (mine <= by[base_at] if base_at in by else len(set().union(*by.values())) == 1):
                other += 1
                none += [(item, st, m) for m, _, _ in mine if m not in DOC['shapes']]
    check(other > 5000 and not none, 'every version that looks different from the basic one has its own shape', (other, len(none), none[:3]))
    check(not any(w in n for n in DOC['shapes'] for w in ('nude', 'genital', 'nipple')), 'no bare body part in the list')
    for n, x in list(DOC['shapes'].items())[:400]:
        m, g = M.model_of(n)
        if not (m.startswith(DOC['dirs'][x[0]] + '/') and M.NAME.fullmatch(n)):
            check(False, 'model path of ' + n, m)
            break
    else:
        check(True, 'model paths rebuilt from the list')

    # ---- the guard
    M.set_folder(tmp)
    code, body, _ = M.answer('/api/stage3d/more/index', '127.0.0.1', {'Host': '127.0.0.1:1'})
    check(code == 403, 'no X-Stage3D header: refused', code)
    code, body, _ = M.answer('/api/stage3d/more/index', '10.0.0.5', OK_H)
    check(code == 403, 'a caller from another computer: refused', code)
    code, body, _ = M.answer('/api/stage3d/more/index', '127.0.0.1', dict(OK_H, Origin='https://evil.example'))
    check(code == 403, 'a foreign Origin: refused', code)
    code, body, ctype = M.answer('/api/stage3d/more/index', '127.0.0.1', OK_H, tmp)
    check(code == 200 and json.loads(body) == {k: v for k, v in json.loads(raw).items() if k != 'about'} and 'about' in json.loads(raw) and 'json' in ctype,
          'the list is answered, without the credit lines of its file', code)

    # ---- how clothes hang (2026-12-24): the map of both bodies, whole, without its credit lines; only for this computer's page
    code, body, ctype = M.answer('/api/stage3d/more/rig', '127.0.0.1', OK_H, tmp)
    n = int.from_bytes(body[6:10], 'little')
    head, good = json.loads(body[10:10 + n]), code == 200 and body[:6] == b'XRIG1\n' and ctype == 'application/octet-stream' and (10 + n) % 4 == 0
    check(good and set(head) == {'scale', 'bodies'} and set(head['bodies']) == {'m', 'f'}, 'the map of the clothes is answered, without its credit lines', (code, list(head)))
    for g, b in head['bodies'].items():
        at, k, pad = 10 + n + b['at'], b['n'], lambda x: x + -x % 4
        idx = body[at + pad(k * 6) + pad(k * 3):][:k * 4]
        w = body[at + pad(k * 6) + pad(k * 3) + k * 4:][:k * 4]
        check(k > 8000 and len(w) == k * 4 and all(sum(w[i:i + 4]) == 255 for i in range(0, k * 4, 4)) and max(idx) < len(b['bones']) == len(b['up']) < 256 and all(u.startswith('SKEL_') for u in b['up']),
              'body %s: every cell of cloth is held whole, by bones the figure has or has the main one of' % g, (k, len(b['bones'])))
        check(not [x for x in b['bones'] if x.startswith(('GM_', 'FB_', 'PH_', 'OH_', 'IK_'))] and {'SKEL_L_Forearm', 'SKEL_R_Forearm'} <= set(b['up']), 'body %s: only bones of the body itself; the sleeves are in it' % g)
    code, body, _ = M.answer('/api/stage3d/more/rig', '10.0.0.5', OK_H)
    check(code == 403, 'the map: a caller from another computer refused', code)

    # ---- tattoos (2026-12-24): the places and the bodies' map, without the credit lines of their files; only for this computer's page
    code, body, ctype = M.answer('/api/stage3d/more/ink', '127.0.0.1', OK_H, tmp)
    P = json.loads(body)
    check(code == 200 and 'json' in ctype and set(P) == {'pictures', 'inks', 'items'} and len(P['items']) > 4000, 'the places of the tattoos are answered, without credit lines', (code, list(P)))
    wrong = [k for k, v in P['items'].items() if len(k) != 8 or any(not 9 <= len(r) <= 11 or r[0] not in (0, 1, 2) or not 0 <= r[1] < len(P['pictures']) or not 0 < r[8] <= 1
                                                                  or len(r) > 9 and r[9] and len(r[9]) != 4 or len(r) == 11 and not 0 <= r[10] < len(P['inks']) for r in v)]
    check(not wrong, 'every place names a zone, a picture, its strength and inks the lists have', wrong[:4])
    code, body, ctype = M.answer('/api/stage3d/more/inkmap', '127.0.0.1', OK_H, tmp)
    n = int.from_bytes(body[6:10], 'little')
    H = json.loads(body[10:10 + n])
    check(code == 200 and body[:6] == b'XINK1\n' and ctype == 'application/octet-stream' and (10 + n) % 4 == 0 and set(H) == {'meshes'}, 'the map of the bodies is answered, without its credit lines', (code, list(H)))
    check([(m['who'], m['layer']) for m in H['meshes']] == [(w, l) for w in ('lucia', 'jason', 'women', 'men') for l in ('b4d9d470', 'e0622b84')]
          and [m['at'] for m in H['meshes']] == [sum(x['count'] for x in H['meshes'][:k]) for k in range(8)] and len(body) == 10 + n + 4 * sum(m['count'] for m in H['meshes'])
          and all(len(m['probe']) >= 8 and all(0 <= p[0] < m['count'] for p in m['probe']) for m in H['meshes']), 'the bodies of the two and of other people, the skin of the arms and of the legs, each point once', [(m['who'], m['count']) for m in H['meshes']])
    for path in ('ink', 'inkmap'):
        check(M.answer('/api/stage3d/more/' + path, '10.0.0.5', OK_H)[0] == 403, 'tattoos: a caller from another computer refused (%s)' % path)
    import others_data
    kept, folder, M._INK = dict(M._INK), others_data.FOLDER, {}
    others_data.FOLDER = str(tmp)                          # (the public source before tools/get_pictures.py: no such files)
    check([M.answer('/api/stage3d/more/' + p, '127.0.0.1', OK_H, tmp)[0] for p in ('ink', 'inkmap')] == [404, 404], 'tattoos: without the files a short answer, the page draws them as before')
    others_data.FOLDER, M._INK = folder, kept

    # ---- only names of the list, a fixed host
    SEEN.clear()
    for bad in ('/api/stage3d/more/shape/../../etc', '/api/stage3d/more/shape/Not_Lower', '/api/stage3d/more/shape/no_such_piece_name_here',
                '/api/stage3d/more/tex/zzzz/p', '/api/stage3d/more/tex/0123456789abcdef/p', '/api/stage3d/more/tex/%s/x' % TEXA,
                '/api/stage3d/more/shape/' + NAMES[0] + '?x=1'):
        code, body, _ = M.answer(bad, '127.0.0.1', OK_H, tmp)
        check(code in (400, 404), 'refused: ' + bad, (code, body))
    check(not SEEN, 'nothing asked from the network for a refused path', SEEN)
    try:
        M._get(M.SOURCES[1], 'https://evil.example/ex/x/model.glb', 100, ('model/gltf-binary',))
        check(False, 'another host refused')
    except M.Refused as e:
        check(e.code == 'address', 'another host refused', e.code)

    # ---- a shape from the host: one request with gzip asked, nothing personal, slimmed, self-contained, kept on disk
    SEEN.clear()
    code, body, ctype = M.answer('/api/stage3d/more/shape/' + NAMES[0], '127.0.0.1', OK_H, tmp)
    check(code == 200 and ctype == 'model/gltf-binary' and body[:4] == b'glTF', 'a shape answered', (code, body[:60]))
    check(len(SEEN) == 1 and SEEN[0][0].startswith('https://build.example.test/ex/') and SEEN[0][0].endswith('/model.glb'), 'one request to the fixed host', SEEN)
    h = SEEN[0][1]
    check(h.get('Accept-Encoding') == 'gzip' and set(h) <= {'User-Agent', 'Accept', 'Accept-Encoding'} and 'Cookie' not in h, 'gzip asked, no cookie, no referrer', h)
    j = json.loads(body[20:20 + struct.unpack_from('<I', body, 12)[0]])
    attrs = j['meshes'][0]['primitives'][0]['attributes']
    check(set(attrs) == {'POSITION', 'NORMAL', 'TEXCOORD_0'} | ({'_COLOR0'} if NAMES[0] in M._marks() else set()), 'only the attributes drawn stay (2026-12-28: a shape the customs use keeps the marks of its parts, too)', attrs)
    check('images' not in j and 'normalTexture' not in j['materials'][0], 'pictures outside the file left out', j.get('images'))
    check(len(body) < len(glb(uri=True)), 'slim: smaller', (len(body), len(glb(uri=True))))
    kept = tmp / M.FOLDER / 'shape' / (NAMES[0] + '.gz')
    check(kept.is_file() and gzip.decompress(kept.read_bytes()) == body, 'kept on disk, packed with gzip')
    check(not list((tmp / M.FOLDER).rglob('*.tmp')), 'no temporary file left')

    # ---- from the disk: fast, also offline
    NET['mode'] = 'offline'
    SEEN.clear()
    t = time.perf_counter()
    code, body2, _ = M.answer('/api/stage3d/more/shape/' + NAMES[0], '127.0.0.1', OK_H, tmp)
    ms = (time.perf_counter() - t) * 1000
    check(code == 200 and body2 == body and not SEEN, 'a kept shape: answered without the network', (code, SEEN))
    check(ms < 100, 'a kept shape: in milliseconds', ms)

    # ---- offline, missing, broken, too large, redirect, a wrong type: a short answer, nothing kept
    for mode, want in (('offline', 'stage3d_offline'), ('404', 'stage3d_missing'), ('broken', 'stage3d_bad'), ('big', 'stage3d_too_large'),
                       ('redirect', 'stage3d_redirect'), ('html', 'stage3d_type')):
        NET['mode'] = mode
        code, b, _ = M.answer('/api/stage3d/more/shape/' + NAMES[1], '127.0.0.1', OK_H, tmp)
        check(code >= 400 and json.loads(b).get('error') == want, 'trouble %s: %s' % (mode, want), (code, b))
    check(not (tmp / M.FOLDER / 'shape' / (NAMES[1] + '.gz')).exists(), 'nothing kept after trouble')

    # ---- a broken or half file on disk is fetched again
    NET['mode'] = 'ok'
    kept.write_bytes(kept.read_bytes()[:50])
    SEEN.clear()
    code, body3, _ = M.answer('/api/stage3d/more/shape/' + NAMES[0], '127.0.0.1', OK_H, tmp)
    check(code == 200 and len(SEEN) == 1 and gzip.decompress(kept.read_bytes()) == body3, 'a half file on disk: fetched again', (code, len(SEEN)))

    # ---- two asks for one file at once: one download
    SEEN.clear()
    NET['delay'] = 0.4
    res = []
    th = [threading.Thread(target=lambda: res.append(M.answer('/api/stage3d/more/shape/' + NAMES[2], '127.0.0.1', OK_H, tmp)[0])) for _ in range(3)]
    for x in th:
        x.start()
    for x in th:
        x.join()
    check(res == [200, 200, 200] and len(SEEN) == 1, 'three asks at once, one download', (res, len(SEEN)))
    # ---- at most THREADS at a time
    SEEN.clear()
    live, most = [0], [0]
    real = M.OPEN

    def counting(url, headers, timeout):
        with LOCK:
            live[0] += 1
            most[0] = max(most[0], live[0])
        try:
            return real(url, headers, timeout)
        finally:
            with LOCK:
                live[0] -= 1
    M.OPEN = counting
    NET['delay'] = 0.2
    th = [threading.Thread(target=M.answer, args=('/api/stage3d/more/shape/' + n, '127.0.0.1', OK_H, tmp)) for n in NAMES[3:6] + sorted(DOC['shapes'])[-3:]]
    for x in th:
        x.start()
    for x in th:
        x.join()
    check(most[0] <= M.THREADS and len(SEEN) >= 4, 'at most %d downloads at a time' % M.THREADS, (most[0], len(SEEN)))
    M.OPEN = real
    NET['delay'] = 0.0

    # ---- generated hair: its own path with the version; pictures: plain and basis
    SEEN.clear()
    code, _, _ = M.answer('/api/stage3d/more/shape/' + GEN, '127.0.0.1', OK_H, tmp)
    check(code == 200 and '/gen/' in SEEN[0][0] and '?v=' in SEEN[0][0], 'generated hair from /gen/ with ?v=', SEEN[:1])
    SEEN.clear()
    code, b, ctype = M.answer('/api/stage3d/more/tex/%s/p' % TEXA, '127.0.0.1', OK_H, tmp)
    check(code == 200 and ctype == 'image/webp' and SEEN[0][0].endswith('/tex/%s?s=512' % TEXA), 'a plain picture', SEEN[:1])
    SEEN.clear()
    code, b, _ = M.answer('/api/stage3d/more/tex/%s/b' % TEXB, '127.0.0.1', OK_H, tmp)
    check(code == 200 and SEEN[0][0].endswith('&c=' + M.BASIS), 'a basis picture', SEEN[:1])

    # ---- 2026-12-27 a slow or busy host (the owner: "Can't load in 3D right now ... I'm getting on many"): asked again by itself, its real reason in the log
    fresh = iter([n for n, x in sorted(DOC['shapes'].items()) if not x[2]][500:])      # (names the checks after this one don't use)
    plan, asked, lines = [], [], []

    def host(url, headers, timeout):
        with LOCK:
            asked.append((url, timeout))
            x = plan.pop(0) if plan else None
        if isinstance(x, BaseException):
            raise x
        return x(url) if x else fake(url, headers, timeout)

    def ask(name, **k):
        asked.clear()
        code, b, _ = M.answer('/api/stage3d/more/shape/' + name, '127.0.0.1', OK_H, tmp, **k)
        return code, (json.loads(b).get('error') if code != 200 else ''), len(asked)

    def http(n, **h):
        return urllib.error.HTTPError('https://x', n, 'x', h, None)

    def halved(url):                                         # the line breaks in the middle
        a = Answer(url, glb(), 'model/gltf-binary')
        a._b = io.BytesIO(a._b.getvalue()[:900])
        return a
    NET.update(mode='ok', delay=0.0)
    M.OPEN, M.LOG, waits, M.WAITS = host, lines.append, M.WAITS, (0.01, 0.02)
    check(waits == (1.0, 4.0) and M.PATIENCE < 150 and M.FIRST_GEN < M.PATIENCE, 'all tries of one ask end before the page stops waiting (150 s)', (waits, M.PATIENCE))
    for what, first in (('HTTP 503, then 429', [http(503), http(429)]), ('no answer in time', [TimeoutError()]), ('no answer in time, as urllib says it', [urllib.error.URLError(TimeoutError())]),
                        ('the line broke', [ConnectionResetError()]), ('half a file', [halved])):
        plan[:] = first
        got = ask(next(fresh))
        check(got == (200, '', len(first) + 1), 'a moment of trouble (%s): asked again by itself, the piece is here' % what, got)
    for what, first, want in (('busy for good', [http(502)] * 3, (502, 'stage3d_busy', 3)), ('too slow for good', [TimeoutError()] * 3, (502, 'stage3d_slow', 3)), ('its site says no', [http(403)], (502, 'stage3d_denied', 1)),
                              ('no such file', [http(404)], (502, 'stage3d_missing', 1)), ('no internet', [OSError('no network')], (502, 'stage3d_offline', 1))):
        plan[:] = first
        got = ask(next(fresh))
        check(got == want, 'trouble that stays (%s): %s after %d ask(s)' % (what, want[1], want[2]), got)
    plan[:], t0 = [http(429, **{'Retry-After': '1'})], time.monotonic()
    check(ask(next(fresh))[0] == 200 and time.monotonic() - t0 >= 0.95, 'its site says when to come again: waited for', time.monotonic() - t0)
    # many users and a busy server: a file that just failed gets one try an ask, not three; "come again in ten minutes" is quiet for everything of that server, a minute at most
    n = next(fresh)
    plan[:] = [http(503)] * 3
    first = ask(n)
    M.answer('/api/stage3d/more/again', '127.0.0.1', OK_H, tmp)
    plan[:] = [http(503)] * 3
    second = ask(n)
    M._FAILED['shape/' + n] -= M.HARD
    plan[:] = [http(503)] * 3
    check((first, second, ask(n)) == ((502, 'stage3d_busy', 3), (502, 'stage3d_busy', 1), (502, 'stage3d_busy', 3)), 'a server that stays busy is asked less and less', (first, second))
    plan[:] = []
    check(ask(n) == (200, '', 1) and 'shape/' + n not in M._FAILED, 'well again: the piece is here, and nothing is held against it')
    plan[:] = [http(429, **{'Retry-After': '600'})]
    got = [ask(next(fresh)), ask(next(fresh))]
    quiet = M._LATER[M.SOURCES[1]['host']] - time.monotonic()
    check(got == [(502, 'stage3d_busy', 1), (502, 'stage3d_busy', 0)] and 50 < quiet <= M.HOLD == 60, 'its server wants quiet: nothing is asked for that long, a minute at most', (got, quiet))
    M._LATER.clear()
    check(ask(next(fresh))[0] == 200, 'and after that it is asked again')
    kept, M.PATIENCE, plan[:] = M.PATIENCE, 4, [http(503)]
    check(ask(next(fresh)) == (502, 'stage3d_busy', 1), 'no second try when the page would not wait for it any more')
    M.PATIENCE = kept
    ask(next(fresh))
    plain = asked[0][1]
    ask(next(n for n, x in sorted(DOC['shapes'].items()) if x[2] and n != GEN))
    check(plain <= M.FIRST + 1 < 100 < asked[0][1] and '/gen/' in asked[0][0], 'a hair is made when it is asked for: its first byte may take over a minute (measured: 83 s)', (plain, asked[0][1]))
    check(any('try 1: busy (HTTP 503)' in x for x in lines) and any('denied (HTTP 403)' in x for x in lines) and any('slow (TimeoutError' in x for x in lines)
          and all(x.startswith(('/ex/', '/gen/', '/tex/')) and 'Users' not in x for x in lines), 'the log says why, with the name of the file only', lines[:4])

    # ---- whose turn it is: the piece asked for last goes first; what the page no longer waits for stops
    gates, left, res = {}, set(), {}

    def gated(url, headers, timeout):                        # each file waits for its own gate before its first byte
        with LOCK:
            asked.append((url, timeout))
        gates[next(n for n in gates if '/' + n + '_' in url)].wait(10)
        return Answer(url, glb(uri=True), 'model/gltf-binary')

    def begin(name):
        gates.setdefault(name, threading.Event())
        th = threading.Thread(target=lambda: res.__setitem__(name, M.answer('/api/stage3d/more/shape/' + name, '127.0.0.1', OK_H, tmp, gone=lambda: name in left)))
        th.start()
        return th

    def until(f, s=5.0):
        end = time.monotonic() + s
        while not f() and time.monotonic() < end:
            time.sleep(0.01)
        return bool(f())

    def loading():
        return [n for u, _ in asked for n in gates if '/' + n + '_' in u]
    def why(n):
        return json.loads(res[n][1]).get('error') if res[n][0] != 200 else ''
    M.OPEN = gated
    asked.clear()
    A, B, C, D, E, F, G = [next(fresh) for _ in range(7)]
    th = [begin(A), begin(B), begin(C)]
    until(lambda: len(asked) == 3)
    th.append(begin(D))
    until(lambda: len(M._WAIT) == 1)
    time.sleep(0.05)
    th.append(begin(E))
    until(lambda: len(M._WAIT) == 2)
    gates[A].set()
    check(until(lambda: len(asked) == 4) and loading()[3] == E, 'the piece pressed last is loaded first, before one pressed earlier', loading())
    # the page went on: B, C and E are on their way for nobody, D waits for nobody
    left.update((B, C, E, D))
    th.append(begin(F))
    check(until(lambda: F in loading(), 2) and M.MOST == 4 and len(M._RUN) == 4, 'pieces nobody waits for any more hold nobody up: the new one starts at once', (loading(), len(M._RUN)))
    check(until(lambda: D in res, 2) and why(D) == 'stage3d_gone' and D not in loading(), 'one that was still in the line for nobody is never asked for', loading())
    th.append(begin(G))
    time.sleep(0.3)
    check(G not in loading(), 'never more than %d at a time, whatever happens' % M.MOST, loading())
    gates[B].set()
    check(until(lambda: G in loading(), 2) and until(lambda: B in res) and why(B) == 'stage3d_gone', 'the first of them that answers makes room and stops', loading())
    for g in gates.values():
        g.set()
    for x in th:
        x.join(10)
    check([res[n][0] for n in (A, F, G)] == [200] * 3 and not [k for k in M._BAD if k.split('/')[1] in (B, C, D, E)] and not M._RUN and not M._WAIT and not M._FLIGHT,
          'the wanted ones are here; a stopped one is not kept as a failure; no place stays taken', ({n[:20]: r[0] for n, r in res.items()}, len(M._RUN), len(M._WAIT)))
    left.clear()
    check(M.answer('/api/stage3d/more/shape/' + B, '127.0.0.1', OK_H, tmp)[0] == 200, 'pressed again, the stopped one is loaded')

    # one that is more than half here is finished all the same (it is kept for the next time); one just begun stops. Two askers: it goes on for the one who stayed
    def parts(url, headers, timeout):
        a, n = Answer(url, glb(uri=True), 'model/gltf-binary'), next(n for n in gates if '/' + n + '_' in url)
        size = len(a._b.getvalue())
        with LOCK:
            asked.append((url, timeout))

        def read1(_, at=[0]):
            piece = a._b.read(max(1, size * at_first.get(n, 100) // 100) if not at[0] else size)
            at[0] += 1
            if at[0] == 1:
                sent.add(n)
            elif at[0] == 2:
                gates[n].wait(10)
            return piece
        a.read1 = read1
        return a
    for share, want in ((80, ''), (10, 'stage3d_gone')):
        X, Y, Z, V = [next(fresh) for _ in range(4)]
        at_first, sent = {X: share, Y: share, Z: share, V: 100}, set()
        M.OPEN = parts
        th = [begin(n) for n in (X, Y, Z)]
        until(lambda: sent >= {X, Y, Z})
        time.sleep(0.05)
        left.update((X, Y, Z))
        th.append(begin(V))
        until(lambda: V in sent)
        for n in (V, X, Y, Z):
            gates[n].set()
        for x in th:
            x.join(10)
        check(res[V][0] == 200 and [why(n) for n in (X, Y, Z)] == [want] * 3, 'left with %d in 100 of it here: %s' % (share, 'finished and kept' if not want else 'stopped'), [res[n][0] for n in (V, X, Y, Z)])
        left.clear()
    X = next(fresh)
    M.OPEN, both = gated, []
    th = [begin(X)]
    until(lambda: X in loading())
    th.append(threading.Thread(target=lambda: both.append(M.answer('/api/stage3d/more/shape/' + X, '127.0.0.1', OK_H, tmp)[0])))
    th[1].start()
    until(lambda: len(M._FLIGHT['shape/' + X].asks) == 2)
    left.add(X)
    gates[X].set()
    for x in th:
        x.join(10)
    check(both == [200], 'the first asker went on, the second still waits: the file comes', both)
    left.clear()

    # ---- our own folder beside the cache: used before any host is asked
    N = next(fresh)
    (tmp / M.OWN / 'ex').mkdir(parents=True)
    (tmp / M.OWN / 'ex' / (N + '.glb.gz')).write_bytes(gzip.compress(glb()))
    M.OPEN = host
    check(ask(N) == (200, '', 0), 'a piece in our own folder: no host is asked', asked)

    # ---- the page closed its connection
    a, b = socket.socketpair()
    said = [M.hung_up(a)]
    b.sendall(b'x')
    said.append(M.hung_up(a))
    a.recv(1)
    b.close()
    said.append(until(lambda: M.hung_up(a), 2))
    a.close()
    check(said + [M.hung_up(a)] == [False, False, True, True], 'an open connection, one with something to read, one the page closed, our own closed one', said)

    # ---- the real thing: a server on this PC that behaves badly, and a page that goes away in the middle
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    seen, body = [], glb(uri=True)

    class Bad(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            seen.append(self.path)
            n = sum(p == self.path for p in seen)
            if self.path == '/busy' and n == 1:
                self.send_response(503)
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            if self.path == '/late' and n == 1:
                time.sleep(1.2)
            self.send_response(200)
            self.send_header('Content-Type', 'model/gltf-binary')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body[:700] if self.path == '/cut' and n == 1 else body)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Bad)
    srv.handle_error = lambda *_: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    src, M.OPEN = {'host': 'http://127.0.0.1:%d' % srv.server_address[1]}, M._open
    for path, words in (('/busy', 'busy (HTTP 503)'), ('/late', 'slow (TimeoutError'), ('/cut', 'cut (700 of ')):
        lines.clear()
        got = M._fetch(src, src['host'] + path, 1 << 20, ('model/gltf-binary',), M.Flight(M._here), first=0.6)
        check(got == body and seen.count(path) == 2 and words in lines[0], 'a real server, %s: here at the second ask' % path[1:], (len(got), seen, lines))
    free = socket.socket()
    free.bind(('127.0.0.1', 0))
    gone_port = free.getsockname()[1]
    free.close()
    try:
        M._fetch({'host': 'http://127.0.0.1:%d' % gone_port}, 'http://127.0.0.1:%d/x' % gone_port, 1000, ('x',), M.Flight(M._here), first=3)
        check(False, 'nobody there')
    except M.Refused as e:
        check(e.code in ('offline', 'slow'), 'a real port nobody listens at: no way there', (e.code, e.said))
    srv.shutdown()
    srv.server_close()

    class Ours(BaseHTTPRequestHandler):                       # as app.py asks: gone= the page's own connection
        def log_message(self, *_):
            pass

        def do_GET(self):
            code, raw, _ = M.answer(self.path, self.client_address[0], {'Host': '127.0.0.1:1', 'X-Stage3D': '1'}, tmp, gone=lambda: M.hung_up(self.connection))
            ends.append((self.path.split('/')[-1], code, raw[:60] if code != 200 else b''))
            self.send_response(code)
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    ends, M.OPEN = [], gated
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Ours)
    srv.handle_error = lambda *_: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def page(name):
        gates.setdefault(name, threading.Event())
        c = socket.create_connection(srv.server_address)
        c.sendall(b'GET /api/stage3d/more/shape/%s HTTP/1.1\r\nHost: 127.0.0.1:1\r\n\r\n' % name.encode())
        return c
    asked.clear()
    P1, P2, P3, P4, P5 = [next(fresh) for _ in range(5)]
    old = [page(n) for n in (P1, P2, P3)]
    until(lambda: len(asked) == 3)
    wait4 = page(P4)
    until(lambda: len(M._WAIT) == 1)
    for c in old + [wait4]:
        c.close()                                             # three more presses on other pieces: the page gives these up
    last = page(P5)
    check(until(lambda: P5 in loading(), 3), 'through real connections: the piece pressed last starts at once when the page has left the ones before', loading())
    gates[P5].set()
    last.settimeout(5)
    head = last.recv(200)
    check(b' 200 ' in head.split(b'\r\n')[0], 'and the page gets it', head[:60])
    last.close()
    for g in gates.values():
        g.set()
    until(lambda: not M._RUN and not M._WAIT)
    check(P4 not in loading() and until(lambda: len(ends) == 5) and dict((n, c) for n, c, _ in ends)[P4] == 502, 'the one still in the line was never asked for', ends)
    srv.shutdown()
    srv.server_close()
    M.OPEN, M.LOG, M.WAITS = fake, None, waits

    # ---- the test folder source (AXO_MORE_DIR) before the network
    src = tmp / 'src'
    (src / 'ex').mkdir(parents=True)
    (src / 'ex' / (NAMES[1] + '.glb.gz')).write_bytes(gzip.compress(glb(80, uri=True)))
    os.environ['AXO_MORE_DIR'] = str(src)
    NET['mode'] = 'offline'
    SEEN.clear()
    code, b, _ = M.answer('/api/stage3d/more/shape/' + NAMES[1], '127.0.0.1', OK_H, tmp)
    check(code == 200 and not SEEN and b[:4] == b'glTF', 'a shape from the folder, no network', (code, SEEN))
    os.environ.pop('AXO_MORE_DIR', None)

    # ---- a file's own colour picture beside it: only the one that very file names, from the host's fixed path
    NET['mode'], NET['own'] = 'ok', True
    on = sorted(n for n, x in DOC['shapes'].items() if not x[2])[40]      # a shape not asked for before
    code, b, _ = M.answer('/api/stage3d/more/shape/' + on, '127.0.0.1', OK_H, tmp)
    j = json.loads(b[20:20 + struct.unpack_from('<I', b, 12)[0]])
    check(code == 200 and j['materials'][0]['extras'].get('own') == OWN and 'images' not in j, 'slim keeps the name of the file\'s own picture, not the picture', j['materials'][0].get('extras'))
    SEEN.clear()
    code, b, ctype = M.answer('/api/stage3d/more/own/%s/%s' % (on, OWN), '127.0.0.1', OK_H, tmp)
    top = M.model_of(on)[0].split('/')[0]
    check(code == 200 and ctype == 'image/png' and b == PNG and SEEN and SEEN[-1][0] == 'https://build.example.test/ex/%s/textures/ttpf/%s.png' % (top, OWN), 'its own picture from the fixed path', SEEN[-1:])
    SEEN.clear()
    code, b, _ = M.answer('/api/stage3d/more/own/%s/%s' % (on, '0' * 16), '127.0.0.1', OK_H, tmp)
    check(code == 404 and not SEEN, 'a picture the file does not name: refused, nothing asked', (code, SEEN))
    NET['mode'] = 'offline'
    code, b, _ = M.answer('/api/stage3d/more/own/%s/%s' % (on, OWN), '127.0.0.1', OK_H, tmp)
    check(code == 200 and b == PNG, 'its own picture, kept: also offline')
    # the same from the folder (AXO_MORE_DIR/own/<id>.webp), before any host
    NET['mode'] = 'ok'
    two = sorted(n for n, x in DOC['shapes'].items() if not x[2])[57]     # (another shape not asked for before)
    M.answer('/api/stage3d/more/shape/' + two, '127.0.0.1', OK_H, tmp)
    (src / 'own').mkdir()
    (src / 'own' / (OWN + '.webp')).write_bytes(WEBP)
    os.environ['AXO_MORE_DIR'] = str(src)
    SEEN.clear()
    code, b, ctype = M.answer('/api/stage3d/more/own/%s/%s' % (two, OWN), '127.0.0.1', OK_H, tmp)
    check(code == 200 and b == WEBP and not SEEN, 'its own picture from the folder, no host asked', (code, len(b), SEEN[:1]))
    os.environ.pop('AXO_MORE_DIR', None)
    # ---- its relief (folds and seams): the small form from the folder is told apart from a host's plain picture by the answer's type
    ex = json.loads(M.shape(two)[20:20 + struct.unpack_from('<I', M.shape(two), 12)[0]])['materials'][0]['extras']
    check(ex.get('relief') == FOLDS and ex.get('own') == OWN, 'slim keeps the name of the relief too', ex)
    (src / 'relief').mkdir()
    (src / 'relief' / (FOLDS + '.webp')).write_bytes(WEBP)
    os.environ['AXO_MORE_DIR'] = str(src)
    SEEN.clear()
    code, b, ctype = M.answer('/api/stage3d/more/relief/%s/%s' % (two, FOLDS), '127.0.0.1', OK_H, tmp)
    check(code == 200 and b == WEBP and ctype == 'image/webp' and not SEEN, 'the relief from the folder: the small form, no host asked', (code, ctype, SEEN[:1]))
    os.environ.pop('AXO_MORE_DIR', None)
    NET['pic'] = WEBP
    code, b, ctype = M.answer('/api/stage3d/more/relief/%s/%s' % (two, FOLDS), '127.0.0.1', OK_H, tmp)
    check(code == 200 and ctype == 'image/png' and SEEN and SEEN[-1][0].endswith('/textures/ttpf/%s.png' % FOLDS), 'the relief from the host: marked as the plain picture, also when it is a WebP', (code, ctype, SEEN[-1:]))
    SEEN.clear()
    code, b, ctype = M.answer('/api/stage3d/more/relief/%s/%s' % (two, FOLDS), '127.0.0.1', OK_H, tmp)
    check(code == 200 and ctype == 'image/png' and not SEEN, 'kept: the same answer again', (code, ctype))
    check(M.answer('/api/stage3d/more/relief/%s/%s' % (two, OWN), '127.0.0.1', OK_H, tmp)[0] == 404, 'the colour picture is not its relief')
    NET['pic'] = None
    NET['own'] = False
    check(M.check_png(WEBP) == WEBP, 'a WebP under a .png name is taken too (the host sends them so)')

    # ---- AXO_MORE_NET=0: no host is asked
    os.environ['AXO_MORE_NET'] = '0'
    NET['mode'] = 'ok'
    SEEN.clear()
    code, b, _ = M.answer('/api/stage3d/more/shape/' + sorted(n for n, x in DOC['shapes'].items() if not x[2])[41], '127.0.0.1', OK_H, tmp)
    check(code == 502 and not SEEN, 'AXO_MORE_NET=0: no host asked, a short answer', (code, SEEN))
    os.environ.pop('AXO_MORE_NET', None)

    # ---- generated hair made small: ribbons of point pairs -> fewer strands, every 2nd pair, one strip, no direction, wider
    def hair_glb(strands=48, pairs=12):
        P, F, I = [], [], []
        for s_ in range(strands):
            import math
            ang = s_ / strands * 6.283
            for q in range(pairs):
                r = 8000 + q * 300
                for side in (0, 1):
                    P += [int(r * math.cos(ang)) + side * 40, 10000 - q * 600, int(r * math.sin(ang))]
                    F += [1, 2, 3, 4]
            base = s_ * pairs * 2
            for q in range(pairs - 1):
                v0 = base + 2 * q
                I += [v0, v0 + 1, v0 + 2, v0 + 1, v0 + 3, v0 + 2]
        n = len(P) // 3
        pos = b''.join(struct.pack('<3hxx', *P[i * 3:i * 3 + 3]) for i in range(n))
        flo = bytes(F)
        idx = struct.pack('<%dH' % len(I), *I)
        blobs = [pos, flo, idx]
        b_, views = b'', []
        for x in blobs:
            views.append({'buffer': 0, 'byteOffset': len(b_), 'byteLength': len(x)})
            b_ += x + b'\0' * (-len(x) % 4)
        views[0]['byteStride'] = 8
        acc = [{'bufferView': 0, 'componentType': 5122, 'normalized': True, 'count': n, 'type': 'VEC3', 'min': [-32768] * 3, 'max': [32767] * 3},
               {'bufferView': 1, 'componentType': 5121, 'normalized': True, 'count': n, 'type': 'VEC4'},
               {'bufferView': 2, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}]
        j = {'asset': {'version': '2.0'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
             'buffers': [{'byteLength': len(b_)}], 'bufferViews': views, 'accessors': acc,
             'meshes': [{'primitives': [{'attributes': {'POSITION': 0, '_FLOW': 1}, 'indices': 2, 'material': 0}]}],
             'materials': [{'name': 'strands', 'extras': {'shader_name': 'strand_hair', 'flow': 1}}], 'nodes': [{'mesh': 0, 'scale': [0.2] * 3}], 'scenes': [{'nodes': [0]}], 'scene': 0}
        js = json.dumps(j).encode()
        js += b' ' * (-len(js) % 4)
        body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(b_), 0x004E4942) + b_
        return b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body, n
    hg, n0 = hair_glb()
    small = M.slim(hg)
    M.check_glb(small)
    jj, bb = M._glb_parts(small)
    pr = jj['meshes'][0]['primitives'][0]
    n1 = jj['accessors'][pr['attributes']['POSITION']]['count']
    check(pr.get('mode') == 5 and 'indices' not in pr and '_FLOW' not in pr['attributes'] and n1 < n0 / 2 and len(small) < len(hg) / 2,
          'generated hair: fewer strands and points, one strip without an index list, no direction', (pr.get('mode'), n0, n1, len(hg), len(small)))
    P1, _ = M._read(jj, bb, pr['attributes']['POSITION'])
    w0 = 40
    w1 = abs(P1[3] - P1[0])
    check(w1 >= w0 * M.HAIR_WIDER - 1, 'generated hair: the strands kept are HAIR_WIDER times as wide', (w0, w1))
    os.environ['AXO_HAIR_THIN'] = '0'
    import importlib
    check(len(importlib.reload(M).slim(hg)) == len(hg), 'AXO_HAIR_THIN=0: the hair as it came')
    os.environ.pop('AXO_HAIR_THIN', None)
    importlib.reload(M)
    M.SOURCES[1], M.THREADS, M.MOST = HOST, 3, 4
    M.OPEN, M.BAD_WAIT = fake, 0.0
    M.set_folder(tmp)

    # ---- 2026-12-24 "Try again": what could not be had is not asked for at once again, but the user's own press asks right away
    M.BAD_WAIT, n0 = 20.0, NAMES[1]
    ask = lambda x: M.answer('/api/stage3d/more/' + x, '127.0.0.1', OK_H, tmp)      # noqa: E731
    (tmp / M.FOLDER / 'shape' / (n0 + '.gz')).unlink(missing_ok=True)
    NET['mode'] = 'offline'
    first = ask('shape/' + n0)[0]
    NET['mode'] = 'ok'
    check(first == 502 and ask('shape/' + n0)[0] == 502, 'a file that could not be had: not asked for again for a moment, also when the net is back', first)
    check(ask('again')[0] == 200 and ask('shape/' + n0)[0] == 200, 'Try again: asked for at once, and there')
    M.BAD_WAIT = 0.0

    # ---- 2026-12-25 the prints and the colours of the parts: their lists come without credit lines, and the files of their shapes keep what they need
    for kind, name, keys in (('prints', 'prints.json', {'pictures', 'inks', 'items'}), ('parts', 'partcolours.json', {'items', 'shapes', 'odd'})):
        code, body, ctype = ask(kind)
        whole = json.loads((HERE / 'others' / name).read_text(encoding='utf-8'))
        check(code == 200 and 'json' in ctype and json.loads(body) == {k: whole[k] for k in keys} and 'GTATor' in str(whole['about']) + str(whole.get('about')) or kind == 'prints' and code == 200 and set(json.loads(body)) == keys,
              'the list of the %s: answered, without the credit lines of its file' % kind, (code, sorted(json.loads(body))))
        check(M.answer('/api/stage3d/more/' + kind, '10.0.0.5', OK_H, tmp)[0] == 403, 'the list of the %s: only for this computer' % kind)
    n1 = NAMES[2]
    file = tmp / M.FOLDER / 'shape' / (n1 + '.gz')
    file.unlink(missing_ok=True)
    kept = lambda: set(M._glb_parts(ask('shape/' + n1)[1])[0]['meshes'][0]['primitives'][0]['attributes'])      # noqa: E731
    M._SECOND, M._MARKS = frozenset(), frozenset()
    plain, n_ask = kept(), len(SEEN)
    check(not plain & {'TEXCOORD_1', '_COLOR0', 'TANGENT'} and kept() == plain and len(SEEN) == n_ask, 'a shape without prints and parts: small, and kept', sorted(plain))
    M._MARKS = frozenset({n1})
    check(kept() == plain | {'_COLOR0'} and len(SEEN) == n_ask + 1, 'its parts have colours: the file kept from before is loaded once more, with the marks', (sorted(kept()), len(SEEN) - n_ask))
    M._SECOND = frozenset({n1})
    check(kept() == plain | {'_COLOR0', 'TEXCOORD_1'} and len(SEEN) == n_ask + 2 and kept() == plain | {'_COLOR0', 'TEXCOORD_1'} and len(SEEN) == n_ask + 2, 'and a print on its second map: that one too, then it is kept', (sorted(kept()), len(SEEN) - n_ask))
    file.unlink()
    M._SECOND, M._MARKS = frozenset(), frozenset()
    kept()
    M._MARKS, NET['mode'] = frozenset({n1}), 'offline'
    check(kept() == plain, 'no way to the page now: the piece shows as before, in one colour')
    NET['mode'], M._SECOND, M._MARKS = 'ok', None, None
    check(len(M._marks()) > 500 and len(M._second()) > 400 and M._marks() <= set(DOC['shapes']) and M._second() <= set(DOC['shapes']), 'the shapes of both lists are shapes of ours', (len(M._marks() - set(DOC['shapes'])), len(M._second() - set(DOC['shapes']))))

    # ---- PART ours (2026-12-28, the owner: "my own server"): the program's own place online, plain files under the folder's names
    check(LINE_N == (6, 8) and [s['kind'] for s in (M.SOURCES[0], OURS)] == ['dir', 'ours'] and OURS['host'].startswith('https://') and 'xenoking' not in str(OURS), 'ours: the folder first, then our own place, no other host', OURS)
    M.SOURCES[1], M._SECOND, M._MARKS = OURS, None, None
    shutil.rmtree(tmp / M.FOLDER, ignore_errors=True)
    todo = [n for n, x in sorted(DOC['shapes'].items()) if not x[2]]
    both = next(n for n in todo if n in M._second() and n in M._marks())
    small = M.slim(glb(uri=True, own=OWN, relief=FOLDS), True, True)      # (as tools/pack_shapes.py and the upload make them)
    ANS = {'body': gzip.compress(small), 'type': 'application/gzip', 'status': 200}

    def place(url, headers, timeout):
        SEEN.append((url, dict(headers)))
        if NET['mode'] == 'offline':
            raise OSError('no network')
        if ANS['status'] != 200:
            raise urllib.error.HTTPError(url, ANS['status'], 'no', {}, None)
        return Answer(url, WEBP, 'image/webp') if url.endswith('.webp') else Answer(url, ANS['body'], ANS['type'])
    M.OPEN, NET['mode'] = place, 'ok'
    SEEN.clear()
    code, b, ctype = ask('shape/' + both)
    check(code == 200 and ctype == 'model/gltf-binary' and b == small and [u for u, _ in SEEN] == [OURS['host'] + '/ex/%s.glb.gz' % both], 'ours: a shape comes as it was made, one request to its file', (code, SEEN))
    check(set(SEEN[0][1]) <= {'User-Agent', 'Accept', 'Accept-Encoding'} and SEEN[0][1]['User-Agent'] == M.AGENT, 'ours: nothing about the user goes with it', SEEN[0][1])
    check(ask('shape/' + both)[1] == small and len(SEEN) == 1, 'ours: with its marks inside it is kept, not asked for again', len(SEEN))
    check(ask('shape/' + GEN)[0] == 200 and SEEN[-1][0] == OURS['host'] + '/ex/%s.glb.gz' % GEN, 'ours: a hair is a file like the others', SEEN[-1])
    check(ask('tex/%s/p' % TEXA)[1] == WEBP and SEEN[-1][0] == OURS['host'] + '/tex/%s_p.webp' % TEXA and ask('tex/%s/b' % TEXB)[1] == WEBP and SEEN[-1][0] == OURS['host'] + '/tex/%s_b.webp' % TEXB, 'ours: the colour pictures, plain and basis', SEEN[-2:])
    twin = next(n for n in todo if n != both and n in M._second() and n in M._marks())
    ask('shape/' + twin)
    n_ask = len(SEEN)
    got = [ask('%s/%s/%s' % (w, n, p)) for n in (both, twin) for w, p in (('own', OWN), ('relief', FOLDS))]
    check([x[0] for x in got] == [200] * 4 and all(x[1] == WEBP and x[2] == 'image/webp' for x in got) and [u for u, _ in SEEN[n_ask:]] == [OURS['host'] + '/own/%s.webp' % OWN, OURS['host'] + '/relief/%s.webp' % FOLDS],
          'ours: the pictures of a file in the small form, each asked for once however many shapes name it', ([x[::2] for x in got], SEEN[n_ask:]))
    NET['mode'] = 'offline'
    check(ask('own/%s/%s' % (twin, OWN))[1] == WEBP and ask('relief/%s/%s' % (both, FOLDS))[2] == 'image/webp' and ask('shape/' + both)[1] == small, 'ours: all of it also offline, once it came')
    NET['mode'] = 'ok'
    big = gzip.compress(b'glTF' + bytes(M.SHAPE_MAX + 10))
    free = iter(n for n in todo if n not in (both, twin))
    for body, ctype, status, want in ((gzip.compress(small)[:-30], 'application/gzip', 200, 'stage3d_cut'), (big, 'application/gzip', 200, 'stage3d_too_large'), (b'\x1f\x8bno', 'application/gzip', 200, 'stage3d_bad'), (gzip.compress(b'<html>'), 'application/gzip', 200, 'stage3d_bad'),
                                      (gzip.compress(small), 'text/html', 200, 'stage3d_type'), (b'', '', 404, 'stage3d_missing')):
        ANS.update(body=body, type=ctype, status=status)
        n, M.WAITS = next(free), (0.01, 0.01)
        code, b, _ = ask('shape/' + n)
        check(code >= 400 and json.loads(b)['error'] == want and not (tmp / M.FOLDER / 'shape' / (n + '.gz')).exists(), 'ours: %s, nothing kept' % want, (code, b[:80]))
    ANS.update(body=small, type='application/octet-stream', status=200)
    check(ask('shape/' + next(free))[1] == small, 'ours: one that something on the way unpacked already is taken too')
    M.OPEN, M.SOURCES[1] = fake, HOST
    ask('shape/' + NAMES[0])

    # ---- the limit: the oldest used go first
    old = tmp / M.FOLDER / 'shape' / (NAMES[0] + '.gz')
    os.utime(old, (time.time() - 9999, time.time() - 9999))
    left = M.sweep(limit=sum(p.stat().st_size for p in (tmp / M.FOLDER).rglob('*') if p.is_file()) - 1)
    check(not old.exists() and left > 0, 'over the limit: the file used longest ago goes', left)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('moreshapes: %d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)

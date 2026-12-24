# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Custom Build's lists and pictures (engine/allparts.py, 2026-12-24, Trial): every part, every NPC, every outfit, each picture.
  A  the lists: places, cards, codes, people and outfits are whole, every code is 8 or 16 hex digits, every mark is one we know
  B  what a mark says is true: for every 'g', 's' and 'c' the paste box (any_piece) puts the same piece on
  C  the 18+ switch: off, no route names an 18+ card, person, outfit or picture; on, they are there
  D  the pictures: both lists hold exactly the files, each a WebP with its sha256; the credits stand beside them
  E  the routes through the app's own server: every answer, every refusal, no other file by a trick
No save is read or written, no PS5, no network.  Run: python -u -B -X utf8 test_allparts.py"""
import hashlib
import http.client
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault('GSE_OFFLINE', '1')
sys.stdout.reconfigure(errors='replace')
import allparts as A                     # noqa: E402
import allparts_data as D                # noqa: E402
import allpeople_data as P               # noqa: E402
import app                               # noqa: E402

HERE, T0, rnd = Path(__file__).resolve().parent, time.time(), random.Random(1224)
n_ok = n_bad = 0


def check(ok, what, more=None):
    global n_ok, n_bad
    n_ok, n_bad = n_ok + bool(ok), n_bad + (not ok)
    if not ok:
        print('  FAIL', what, '' if more is None else str(more)[:300])
    return ok


# ---- A. the lists
H8, H16 = re.compile('[0-9a-f]{8}'), re.compile('[0-9a-f]{8}(?:[0-9a-f]{8})?')
on, off = A.parts(True), A.parts(False)
labels = [p[2] for p in D.PLACES]
check(len(on['cards']) == 6134 and len(D.PLACES) == 126 and off['adult'] == 28 and len(off['cards']) == 6106, 'the cards and places', (len(on['cards']), len(D.PLACES), off['adult']))
check(all(isinstance(c[0], int) and 0 <= c[1] < len(D.PLACES) and c[3] and c[5] and set(c[5]) <= set('ljbsLJ') and c[7] for c in on['cards']), 'every card has a place, a name, a character and codes',
      [c for c in on['cards'] if not (c[3] and c[5] and set(c[5]) <= set('ljbsLJ') and c[7])][:2])
bad = [(c[3], v) for c in on['cards'] for v in c[7] if not (H8.fullmatch(v[0]) and (v[1] == '' or H8.fullmatch(v[1])) and v[3] in 'gfpscu')]
check(not bad, 'every code is 8 hex digits, its way too, its mark one of g f p s c u', bad[:3])
bad = [(c[3], v) for c in on['cards'] for v in c[7] if (v[3] in 'sc') != bool(H8.fullmatch(str(v[4]))) or v[3] == 'f' and not v[4]]
check(not bad, 's and c name the piece that goes on instead, f the look', bad[:3])
import characters as C                   # noqa: E402
looks = {(('lucia', 'jason')[x['inv']], x['id']) for x in [*C.looks(), *C.heads()]}      # heads(): people of whom only the face goes on
bad = [(c[3], v[4]) for c in on['cards'] for v in c[7] if v[3] == 'f' and not any((w, v[4].split('/')[-1]) in looks for w in A.WHO)]
check(not bad, 'every face that goes on is a look of ours', bad[:3])
folk = A.people(True)
check(len(folk['people']) == 3814 and len(folk['faces']) == 1035 and len(folk['ideas']) == 70 and len(P.OUTFITS) == 13473 and folk['looks'] == 2381, 'NPCs, faces, ideas, outfits and looks',
      (len(folk['people']), len(folk['faces']), len(folk['ideas']), len(P.OUTFITS)))
# (13,474 rows of his; "Back to a normal body" is a button there and has no piece.) The two numbers of a card are counted in the page itself
bad = [x[:2] for x in P.OUTFITS if not x[5] or not (x[6] >= 0 and x[7] >= 0 and x[6] + x[7] <= len(x[5]))]
check(not bad, 'every outfit has a piece, and never more go on than it has', bad[:3])
check(all(H16.fullmatch(s) for s in P.CODES) and all(0 <= i < len(P.CODES) for x in P.OUTFITS for i in x[5]), 'every piece of an outfit is a code of the list')
check(len({x[0] for x in P.OUTFITS}) == len(P.OUTFITS) and len({x[0] for x in P.PEOPLE}) == len(P.PEOPLE), 'each number once')
bad = [x[1] for x in P.PEOPLE if x[5] and (A.WHO[x[4]], x[5]) not in looks]
check(not bad, 'an NPC with a face of ours names one of our looks', bad[:3])
only = {(A.WHO[x['inv']], x['id']) for x in C.heads()}
bad = [x[1] for x in P.PEOPLE if x[5] and (A.WHO[x[4]], x[5]) in only and not x[6] & 4]
check(not bad, 'a look of whom only the face goes on says so (flag 4)', bad[:3])
tot = {w: A.outfits(w, count=1, adult=True) for w in A.WHO}
check(sum(t['total'] for t in tot.values()) == len(P.OUTFITS) and all(sum(g[1] for g in t['groups']) == t['total'] for t in tot.values()), 'the groups add up to all outfits')

# ---- B. the marks against the paste box: every code of the two that goes on (about 7,900)
import anypiece as X                     # noqa: E402
# what the paste box says otherwise, and why: the men's ring set stands for Lucia's rings in this colour; the shooting glasses are a story
# piece no shop sells (they go on only in a save that owns them, and there is no other pair like them)
KNOWN = {('05789d8c', '0372dcc7'), ('19c4497f', ''), ('c96aa502', ''), ('0952d0de', '')}
said, wrong = {'g': 0, 's': 0, 'c': 0}, set()
for c in on['cards']:
    who = 0 if c[5] in 'lL' else 1
    for v in c[7] if c[5] in 'ljLJ' else ():
        if v[3] not in said:
            continue
        text = '0x%s%s' % (v[0], '.0x' + v[1] if v[1] else '')
        it = next((i for i in X.read(text, who, None, 5)['items'] if i['who'] in (who, None)), None)      # None: a big or heavy person's piece, for nobody of the two
        use = (it or {}).get('use') or {}
        if use.get('id') and (use['id'] == v[4] if v[3] in 'sc' else use['id'] == v[0] or it['way'] in ('shop', 'npc', 'owned')):
            said[v[3]] += 1
        else:
            wrong.add((v[0], v[1]))
check(wrong == KNOWN and min(said.values()) > 300 and sum(said.values()) > 7900, 'every code that goes on: the paste box puts the same piece on', (sorted(wrong ^ KNOWN)[:5], said))

# ---- C. the 18+ switch
grown = [c for c in on['cards'] if c[6] & 1]
names18 = {(c[1], c[3]) for c in grown} - {(c[1], c[3]) for c in on['cards'] if not c[6] & 1}
check(len(grown) == 28 and not names18 & {(c[1], c[3]) for c in off['cards']} and all(not c[6] & 1 for c in off['cards']), '18+ off: none of these cards')
m18 = {c[4] for c in grown} - {c[4] for c in off['cards']}
p_on, p_off = A.pics(True), A.pics(False)
check(not m18 & set(p_off['x']) and m18 & set(p_on['x']) and set(p_off['x']) < set(p_on['x']) and p_on['gt'] == p_off['gt'], '18+ off: their pictures are not named either', len(m18))
# the square of a picture that shows the piece itself: inside the 256 x 256 picture, only of models that have one, the 18+ ones only with the switch
square = lambda v: len(v) == 3 and all(type(i) is int and i >= 0 for i in v) and 16 <= v[2] and max(v[:2]) + v[2] <= 256
check(len(p_on['z']) > 800 and all(square(v) for v in p_on['z'].values()) and set(p_on['z']) <= set(p_on['x']), 'the squares lie in their pictures', len(p_on['z']))
check(set(p_off['z']) == set(p_on['z']) & set(p_off['x']) and not m18 & set(p_off['z']), '18+ off: their squares are not named either')
check(all(not x[6] & 1 for x in A.people(False)['people']), '18+ off: no such NPC')
# whole outfits first, then those with some of their pieces, last those with none
kinds = [0 if r['go'] + r['near'] >= r['n'] else 1 if r['go'] + r['near'] else 2 for s in range(0, 13560, A.PAGE_MAX) for r in A.outfits(1, start=s, count=A.PAGE_MAX, adult=True)['rows']]
check(len(kinds) > 7000 and kinds == sorted(kinds) and set(kinds) >= {0, 1}, 'outfits: the whole ones first', [kinds.count(i) for i in range(3)])
o18 = next((x for x in P.OUTFITS if x[4] & 1), None)
if o18:
    try:
        A.pick('outfit', o18[0])
        check(False, '18+ off: an outfit of the switch is refused')
    except A.AllError as e:
        check(e.code == 'bad_request' and A.pick('outfit', o18[0], True)['pieces'], '18+ off: an outfit of the switch is refused, on it opens')

# ---- D. the pictures
def whole(kind, stem, want):
    data = (HERE / 'rims' / A.FOLDERS[kind] / (stem + '.webp')).read_bytes()
    return data[:4] == b'RIFF' and data[8:12] == b'WEBP' and hashlib.sha256(data).hexdigest() == want


for kind, how_many, who_ in (('gt', 4804, 'GTATor'), ('x', 2033, 'six.mics.dev')):
    doc = json.loads((HERE / 'rims' / (A.FOLDERS[kind] + '.json')).read_text('utf-8'))
    files = {f[:-5] for f in os.listdir(HERE / 'rims' / A.FOLDERS[kind]) if f.endswith('.webp')}
    with ThreadPoolExecutor(8) as pool_:
        good = list(pool_.map(lambda kv: whole(kind, *kv), doc['pics'].items()))
    check(len(doc['pics']) == how_many and all(good) and files == set(doc['pics']) and who_ in doc['source']['site'], '%s: exactly the %d pictures of its list, each with its sha256' % (A.FOLDERS[kind], how_many),
          (len(doc['pics']), good.count(False), len(files ^ set(doc['pics']))))
note = (HERE.parent / 'NOTICE.md').read_text('utf-8') + (HERE.parent / 'README.md').read_text('utf-8')
check('GTATor' in (HERE / 'rims' / 'gtator' / 'CREDITS.txt').read_text('utf-8') and note.count('https://gtator.com') >= 3 and 'allpeople.json' in note and 'engine/rims/models/' in note, 'the credits stand where they were promised')
builds = [(HERE.parent / 'update_app.ps1').read_text('utf-8-sig'), (HERE.parent / 'tools' / 'build_unix.sh').read_text('utf-8').replace('/', '\\')]
check(all(x in b for b in builds for x in ('engine\\rims\\gtator.json', 'engine\\rims\\gtator\\*.webp', 'engine\\rims\\models.json', 'engine\\rims\\models\\*.webp')), 'both build lists carry the pictures')

# ---- D2. who has a piece (2026-12-24: a code in the search of the windows NPCs, Outfits, NPC faces)
one = P.CODES[P.PEOPLE[0][7][0]][:8]
got = A.find([one])
check(P.PEOPLE[0][0] in got['npc'] and got['npc'] == [x[0] for x in P.PEOPLE if not x[6] & 1 and any(P.CODES[i][:8] == one for i in x[7])], 'a code: every NPC that has it, no other', (one, len(got['npc'])))
got4 = A.find([one[:4]])
check(set(got['npc']) <= set(got4['npc']) and all(any(P.CODES[i].startswith(one[:4]) for i in x[7]) for x in P.PEOPLE if x[0] in set(got4['npc'])), 'its first four signs are enough')
three = [P.CODES[i][:8] for i in P.PEOPLE[0][7][:3]]
got3 = A.find(three)
check(P.PEOPLE[0][0] in got3['npc'] and all(all(any(P.CODES[i][:8] == c for i in x[7]) for c in three) for x in P.PEOPLE if x[0] in set(got3['npc'])), 'several codes: who has them all')
check(A.find(['zzzz']) == {'trial': True, 'npc': [], 'face': [], 'idea': []} and not A.find(['deadbeef'])['npc'], 'no code, or one nobody has: nobody')
for bad_ in (None, 'x', [], [1], ['00001afc'] * 25):
    try:
        A.find(bad_); check(False, 'refused', bad_)
    except A.AllError:
        check(True, 'refused')
grown_ = {x[0] for x in P.PEOPLE if x[6] & 1}
one18 = next((P.CODES[i][:8] for x in P.PEOPLE if x[6] & 1 for i in x[7]), '')
check(not set(A.find([one18])['npc']) & grown_ and bool(set(A.find([one18], True)['npc']) & grown_) if one18 else True, '18+ off: no such NPC by code either')
f0 = P.FACES[0]
check(0 in A.find([P.CODES[f0[4][0]][:8]], True)['face'], 'a face by its code')
o0 = P.OUTFITS[0]; c0 = [P.CODES[i][:8] for i in o0[5]]
r1 = A.outfits(o0[3], q=c0[0], adult=True); r3 = A.outfits(o0[3], q=' '.join(c0), adult=True); r4 = A.outfits(o0[3], q=c0[0][:5], adult=True)
check(r1['total'] == sum(1 for x in P.OUTFITS if x[3] == o0[3] and any(P.CODES[i][:8] == c0[0] for i in x[5])) and r3['total'] >= 1 and o0[0] in [x['id'] for x in r3['rows']] and r3['total'] <= r1['total'] <= r4['total'], 'outfits by code: one, several, the first signs', (r1['total'], r3['total'], r4['total']))
check(A.outfits(o0[3], q=o0[1], adult=True)['total'] >= 1 and A.outfits(o0[3], q='#%d' % o0[0], adult=True)['total'] == 1, 'and still by name and number')

# ---- E. through the app's own server
srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
PORT = srv.server_address[1]


def ask(path, body=None, raw=False):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=60)
    head = {'Origin': 'http://127.0.0.1:%d' % PORT, 'Host': '127.0.0.1:%d' % PORT, 'Content-Type': 'application/json', 'X-GSE': '1'}
    c.request('POST' if body is not None else 'GET', path, json.dumps(body) if body is not None else None, head)
    r = c.getresponse()
    data = r.read()
    return r.status, r.getheader('Content-Type'), data if raw else json.loads(data or b'{}')


for path, body, ok in (('/api/all_parts', {}, lambda r: len(r['cards']) == 6106), ('/api/all_parts', {'adult': True}, lambda r: len(r['cards']) == 6134),
                       ('/api/all_parts', {'adult': 'yes'}, lambda r: len(r['cards']) == 6106), ('/api/all_people', {}, lambda r: len(r['people']) == 3605 and r['faces'] and r['ideas']),
                       ('/api/all_pics', {}, lambda r: len(r['gt']) == 4804), ('/api/all_outfits', {'who': 0, 'q': 'biker', 'count': 5}, lambda r: 0 < len(r['rows']) <= 5 and r['rows'][0]['show']),
                       ('/api/all_outfits', {'who': 'jason', 'start': 60}, lambda r: len(r['rows']) == 60 and r['start'] == 60),
                       ('/api/all_show', {'kind': 'npc', 'ids': [P.PEOPLE[0][0], P.PEOPLE[1][0]]}, lambda r: len(r['show']) == 2),
                       ('/api/all_pick', {'kind': 'npc', 'id': P.PEOPLE[0][0]}, lambda r: r['pieces'] and r['clothes'] and r['name'] == P.PEOPLE[0][1])):
    s, _, r = ask(path, body)
    check(s == 200 and ok(r), path + ' ' + json.dumps(body), (s, str(r)[:200]))
for path, body in (('/api/all_outfits', {}), ('/api/all_outfits', {'who': 2}), ('/api/all_outfits', {'who': True}), ('/api/all_outfits', {'who': 0, 'q': 'x' * 201}), ('/api/all_outfits', {'who': 0, 'start': 'a'}),
                   ('/api/all_outfits', {'who': 0, 'group': 5}), ('/api/all_show', {'kind': 'cat', 'ids': [1]}), ('/api/all_show', {'kind': 'npc', 'ids': [1] * 121}), ('/api/all_show', {'kind': 'npc', 'ids': ['1']}),
                   ('/api/all_pick', {'kind': 'npc', 'id': -5}), ('/api/all_pick', {'kind': 'npc', 'id': None}), ('/api/all_pick', {'kind': 'face', 'id': 10 ** 9}), ('/api/all_pick', {})):
    s, _, r = ask(path, body)
    check(s >= 400 and isinstance(r, dict) and r.get('error') == 'bad_request' and 'Traceback' not in str(r), 'refused: %s %s' % (path, json.dumps(body)[:60]), (s, str(r)[:200]))
gt, x = sorted(A._pics('gt')), sorted(A._pics('x'))
for path in ['/pic/gt/%s.webp' % s for s in rnd.sample(gt, 25)] + ['/pic/x/%s.webp' % s for s in rnd.sample(x, 25)]:
    s, kind, data = ask(path, raw=True)
    k, stem = path.split('/')[2], path.split('/')[3][:-5]
    check(s == 200 and kind == 'image/webp' and hashlib.sha256(data).hexdigest() == A._pics(k)[stem], 'the picture ' + path, s)
for path in ('/pic/gt/00000000.webp', '/pic/gt/../models/x.webp', '/pic/gt/..%2f..%2fapp.py', '/pic/x/%s' % x[0], '/pic/x/.webp', '/pic/gt/%s.png' % gt[0], '/pic/gt/CREDITS.txt', '/pic/x/%s.webp/..' % x[0], '/pic/gt/%s.webp' % gt[-1].upper().replace('0', 'O')):
    s, kind, data = ask(path, raw=True)
    check(s == 404 and b'RIFF' not in data[:4], 'no picture by a trick: ' + path, s)
srv.shutdown()

print('%d checks, %d failed, %.0f s' % (n_ok + n_bad, n_bad, time.time() - T0))
sys.exit(1 if n_bad else 0)

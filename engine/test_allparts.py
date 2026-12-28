# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Custom Build's lists and pictures (engine/allparts.py, 2026-12-24, Trial): every part, every NPC, every outfit, each picture.
  A  the lists: places, cards, versions, people and outfits are whole, every number names something, every code is in one card only
  B  only what can go into a save: every version has the game's own drawing record here, or its shops sell it; the stand-ins too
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
rows = lambda c: [c[-1 if not isinstance(c[-1], dict) else -2][k:k + 6] for k in range(0, len(c[-1 if not isinstance(c[-1], dict) else -2]), 6)]
shelf = [c for c in D.CARDS if not c[5] & 4]
check(len(D.CARDS) == 6392 and len(shelf) == 6206 and len(D.PLACES) == 130 and off['adult'] == 26 and len(on['cards']) == 6392 and len(off['cards']) == 6392 - sum(c[5] & 1 for c in D.CARDS), 'the cards and places',
      (len(D.CARDS), len(shelf), len(D.PLACES), off['adult'], len(off['cards'])))
sizes = (len(D.STATES), len(D.MAPS), len(D.TONES), len(D.NAMES))
bad = [c[2] for c in D.CARDS if not (0 <= c[0] < len(D.PLACES) and 0 <= c[1] < len(D.PLACES[c[0]][3]) and c[2] and c[3] and c[4] in set('ljbsLJ') and 0 <= c[7] < len(c[8]) // 6 and len(c[8]) % 6 == 0
                                     and all(0 <= v[0] < 1 << 32 and all(0 <= v[k] < sizes[k - 1] for k in range(1, 5)) and 0 <= v[5] < 4096 for v in rows(c)))]
check(not bad, 'every card has a place, a name, a body and versions, each number names something', bad[:3])
check(D.STATES[0] == A.BASE and D.MAPS[0] == D.TONES[0] == D.NAMES[0] == '' and all(H8.fullmatch(x) for x in D.STATES) and all(re.fullmatch('[0-9a-f]{16}', x) for x in D.MAPS[1:])
      and all(re.fullmatch('[0-9a-f]{6}(?:,[0-9a-f]{6}){0,2}', x) for x in D.TONES[1:]) and len(set(D.NAMES)) == len(D.NAMES), 'the word tables')
every = [('%08x' % v[0], D.STATES[v[1]]) for c in D.CARDS for v in rows(c)]
check(len(every) == 55287 and len(set(every)) == len(every), 'every version once', (len(every), len(set(every))))      # (2026-12-25: the maker's list of that day, and nine more ways to wear a piece of ours; later that day 1,292 more records out of 24 empty test saves)
# 2026-12-25 (the owner, about a site with clothes: "then add them"): 121 pieces that could be worn and had no card (tools/own_pieces.json, tools/add_own_pieces.py): each one goes on the
# character it is made for, a new card has a picture of our own, and the cards that were there kept their numbers
import anywear as AW
OWN = json.load(open(str(Path(__file__).resolve().parents[1] / 'tools' / 'own_pieces.json'), encoding='utf-8'))['rows'] if os.path.isfile(str(Path(__file__).resolve().parents[1] / 'tools' / 'own_pieces.json')) else []
cat_of = {(it, st): on['places'][c[0]][3][c[1]][0] for c in D.CARDS for it, st in (('%08x' % v[0], D.STATES[v[1]]) for v in rows(c))}
bad = [r[0] for r in OWN if (r[0], r[1]) not in cat_of or not AW.goes(AW.way(r[2], r[0], r[1], cat_of[(r[0], r[1])]))]
check(len(OWN) == 130 and not bad, 'the 130 pieces of our own have a card and go on', bad[:6])
check(all(A.start_code(c) in A._pics('o') or (c[6] or A.start_code(c)) in A._pics('p') for c in D.CARDS[5934:]) and len(D.CARDS[5934:]) == 458, 'the 458 new cards have pictures', len(D.CARDS[5934:]))
# 2026-12-25 the Chrome Hearts jeans are a card of Pants, by that name, and start with the pair players saw the crosses on; the mark of the crosses stands exactly on what the game's own
# record prints them on (engine/others/prints.json), the pair that showed on a PS5 (c3eec7e4, its own cut) with it; the colours are those of the photos
# (tools/photo_colours.py: the owner's black romper was drawn orange, white socks dark, a blue ski mask red)
PRINTS = json.load(open(str(HERE / 'others' / 'prints.json'), encoding='utf-8'))
jeans = [c for c in D.CARDS if c[3] == 'pantsjeans_mr1_011_loose_mw_long_full']
check([c[2] for c in jeans] == ['Chrome Hearts jeans (black crosses)', 'Cross-patch jeans in mixed colours'] and A.start_code(jeans[0]) == '052e6d72' + A.BASE and {'%08x' % v[0] for c in D.CARDS for v in rows(c) if v[5] & 512} == {'052e6d72', 'c3eec7e4', '21bd79fe'}
      and all(D.PLACES[c[0]][0] == 'x:pants' for c in D.CARDS for v in rows(c) if v[5] & 512) and all(k in PRINTS['items'] for k in ('052e6d72', 'c3eec7e4', '21bd79fe')), 'the Chrome Hearts jeans: one card, its first colour the pair seen in the game, the mixed colours beside it; the crosses where the record has them',
      [(c[2], A.start_code(c)) for c in jeans])
tone_of = {'%08x' % v[0]: D.TONES[v[3]] for c in D.CARDS for v in rows(c) if D.STATES[v[1]] == A.BASE}
light = lambda t: sum(int(t[i:i + 2], 16) for i in (0, 2, 4)) / 3
check(light(tone_of['3c1b1f99']) < 60 and light(tone_of['1cd3f55f']) > 210 and int(tone_of['aac3d157'][:2], 16) < int(tone_of['aac3d157'][4:], 16) and tone_of['052e6d72'] == '7489a8', 'the colours of the photos: the black romper is dark, the white socks are white, the blue ski mask is blue, the blue jeans with the crosses blue',
      [tone_of.get(k) for k in ('3c1b1f99', '1cd3f55f', 'aac3d157', '052e6d72')])
check(all(H8.fullmatch(c) for p in D.PLACES for c in p[3]) and [p[2] for p in D.PLACES][:4] == ['Faces & heads', 'Eyes', 'Hair', 'Wigs'] and all(set(x[1:]) <= set(A.drawings.PLACES[x[0]]) for p in on['places'] for x in p[3] if x[0] in A.drawings.PLACES),
      'the places in his order, each with the slots of the game')
import characters as C                   # noqa: E402
looks = {(('lucia', 'jason')[x['inv']], x['id']) for x in [*C.looks(), *C.heads()]}      # heads(): people of whom only the face goes on
heads = [c for c in D.CARDS if D.PLACES[c[0]][2] == 'Faces & heads']
bad = [(c[2], c[9]['look']) for c in heads if len(c) > 9 and c[9].get('look') and not any((w, c[9]['look'].split('/')[-1]) in looks for w in A.WHO)]
check(len(heads) == 1488 and not bad and sum(1 for c in heads if len(c) > 9 and c[9].get('look')) > 1100, 'a face of one of ours names our look', (len(heads), bad[:3]))
bad = [c[2] for c in heads if not (len(c) > 9 and (c[9].get('look') or c[9].get('hm') or c[9].get('eyes'))) and 'skeleton' not in c[2]]
check(len(bad) < 40, 'a face nobody of ours has says what it looks like (its shape, its eyes)', bad[:5])
folk = A.people(True)
check(len(folk['people']) == 3815 and all(x[7] for x in folk['people']) and len(folk['faces']) == 1035 and len(folk['ideas']) == 70 and len(P.OUTFITS) == 13476 and folk['looks'] == 2381, 'NPCs, faces, ideas, outfits and looks',
      (len(folk['people']), len(folk['faces']), len(folk['ideas']), len(P.OUTFITS)))
# (13,477 rows of his; "Back to a normal body" is a button there and has no piece.)
bad = [x[:2] for x in P.OUTFITS if not x[5] or x[6] + x[7] != len(x[5]) or min(x[6], x[7]) < 0]
check(not bad, 'every outfit has a piece, and all of them go on (some in another colour or cut)', bad[:3])
have = {i + ('' if s == A.BASE else s) for i, s in every}
worn_ = {P.CODES[i] for rows, k in ((P.PEOPLE, 7), (P.OUTFITS, 5), (P.FACES, 4), (P.IDEAS, 4)) for x in rows for i in x[k]}; body_ = {P.CODES[i] for x in P.PEOPLE for i in x[8]}
check(all(H16.fullmatch(s) for s in P.CODES) and all(0 <= i < len(P.CODES) for x in P.OUTFITS for i in x[5]) and not [s for s in worn_ if s not in have][:3], 'every piece of a person or an outfit is a version of a card',
      [s for s in worn_ if s not in have][:3])
# 2026-12-24: a person's own arms and legs (the skin) come only with the person: no card, but the game's record, at the two places of the body, each once
bad = [s for s in body_ if not A.drawings.has(s[:8]) or A.drawings.place(s[:8]) not in ('3817131d', '44925bfd')]
rest_ = [s for s in P.CODES if s not in have and s not in body_]
check(len(body_) > 200 and not bad and not rest_, 'the own arms and legs of the NPCs have the game\'s record and their place; every other code of the list is a version of a card', (len(body_), bad[:3], rest_[:3]))
bad = [x[:2] for x in P.PEOPLE if len(x) != 10 or [A.drawings.place(P.CODES[i][:8]) for i in x[8]] not in (['3817131d', '44925bfd'], ['3817131d'], ['44925bfd'], []) or set(x[9]) - set(x[7])]
check(not bad and sum(len(x[8]) == 2 for x in P.PEOPLE) > 3700, 'a person\'s arms stand before the legs; what stands in for a piece is one of their pieces', (len(bad), bad[:3]))
check(len({x[0] for x in P.OUTFITS}) == len(P.OUTFITS) and len({x[0] for x in P.PEOPLE}) == len(P.PEOPLE), 'each number once')
bad = [x[1] for x in P.PEOPLE if x[5] and (A.WHO[x[4]], x[5]) not in looks]
check(not bad, 'an NPC with a face of ours names one of our looks', bad[:3])
only = {(A.WHO[x['inv']], x['id']) for x in C.heads()}
bad = [x[1] for x in P.PEOPLE if x[5] and (A.WHO[x[4]], x[5]) in only and not x[6] & 4]
check(not bad, 'a look of whom only the face goes on says so (flag 4)', bad[:3])
tot = {w: A.outfits(w, count=1, adult=True) for w in A.WHO}
check(sum(t['total'] for t in tot.values()) == len(P.OUTFITS) and all(sum(g[1] for g in t['groups']) == t['total'] for t in tot.values()), 'the groups add up to all outfits')

# ---- B. only what can go into a save (the owner: "Everything has to work"): the game's record is here, or the game sells it
from sgx import items                    # noqa: E402
states_of = {}
import npcwear                            # noqa: E402
theirs = {p['kit']: {p['base'], *(p.get('states') or ())} for w in npcwear.offers()['characters'].values() for p in w}      # (2026-12-25: 13 of our own pieces have their record in npcwear's data)
real = lambda it, st: int(it, 16) in items.ITEMS or st in states_of.setdefault(it, set(A.drawings.states(it)) if A.drawings.has(it) else theirs.get(it, set()))
bad = [x for x in every if not real(*x)]
check(not bad, 'every version of every card can go into a save', (len(bad), bad[:3]))
n = D.NEAR
check(len(n) == 11641 * 6 and all(0 <= n[k + 4] < len(D.PLACES) and 0 <= n[k + 5] < len(D.NAMES) for k in range(0, len(n), 6)) and not [k for k in range(0, len(n), 6) if real('%08x' % n[k], D.STATES[n[k + 1]])][:3]
      and all(('%08x' % n[k + 2], D.STATES[n[k + 3]]) in set(every) for k in rnd.sample(range(0, len(n), 6), 60)), 'the codes nobody has the record of name the piece that stands in for them', len(n) // 6)
for it, st in rnd.sample(every, 400):
    x = A.piece(it, st)
    k = A.at(it, st)
    if not (x and x['state'] == st and x['id'] == it and D.PLACES[D.CARDS[k[0]][0]][0] == x['place'] and x['name'] and A.known(it, st)['how'] == 'g'):
        check(False, 'a code is found with its state', (it, st, x))
y = A.known('%08x' % n[0])
check(y and y['how'] == 'c' and A.piece(y['ref']) and A.known('00000001') is None and all(A.known(x)['how'] == 'b' for x in P.BODIES[:9]), 'a code without a record names its stand-in, a stranger is none', y)

# ---- C. the 18+ switch
grown = [c for c in on['cards'] if c[6] & 1]
names18 = {(c[1], c[3]) for c in grown} - {(c[1], c[3]) for c in on['cards'] if not c[6] & 1}
plain, said = set(off['names']), {D.NAMES[v[4]] for c in D.CARDS if c[5] & 1 for v in rows(c)} - {D.NAMES[v[4]] for c in D.CARDS if not c[5] & 1 for v in rows(c)}
check(len(grown) == len(on['cards']) - len(off['cards']) and said and not said & plain and len(off['names']) == len(D.NAMES), '18+ off: no name only they have', len(said))
check( not names18 & {(c[1], c[3]) for c in off['cards']} and all(not c[6] & 1 for c in off['cards']), '18+ off: none of these cards')
m18 = {c[4] for c in grown} - {c[4] for c in off['cards']}
p_on, p_off = A.pics(True), A.pics(False)
check(not m18 & set(p_off['x']) and set(p_off['x']) <= set(p_on['x']) and p_on['gt'] == p_off['gt'], '18+ off: their pictures are not named either', len(m18))
# the square of a picture that shows the piece itself: inside the 256 x 256 picture, only of models that have one, the 18+ ones only with the switch
square = lambda v: len(v) == 3 and all(type(i) is int and i >= 0 for i in v) and 16 <= v[2] and max(v[:2]) + v[2] <= 256
check(len(p_on['z']) > 800 and all(square(v) for v in p_on['z'].values()) and set(p_on['z']) <= set(p_on['x']), 'the squares lie in their pictures', len(p_on['z']))
check(set(p_off['z']) == set(p_on['z']) & set(p_off['x']) and not m18 & set(p_off['z']), '18+ off: their squares are not named either')
check(all(not x[6] & 1 for x in A.people(False)['people']), '18+ off: no such NPC')
kinds = [0 if r['go'] + r['near'] >= r['n'] else 1 if r['go'] + r['near'] else 2 for s in range(0, 13560, A.PAGE_MAX) for r in A.outfits(1, start=s, count=A.PAGE_MAX, adult=True)['rows']]
check(len(kinds) > 7000 and set(kinds) == {0}, 'outfits: every one goes on whole', [kinds.count(i) for i in range(3)])
o18 = next((x for x in P.OUTFITS if x[4] & 1), None)
if o18:
    try:
        A.pick('outfit', o18[0])
        check(False, '18+ off: an outfit of the switch is refused')
    except A.AllError as e:
        check(e.code == 'bad_request' and A.pick('outfit', o18[0], True)['pieces'], '18+ off: an outfit of the switch is refused, on it opens')

# 2026-12-25 a card of 2.5.0 kept the version it starts with, and so its picture (the owner: "Leave everything the same"), when the maker's list of that day put a new one first: the list of 85 such cards
FIRST = {'medici 2': '106e0f8e', 'pendant 1': '00d6330b', 'woven 3': '10e09734', 'tube 4': '24cc56b0', 'mini 14': 'c68c5e66', 'jeans 13': '7407354e'}
check(all(any(c[2] == n and A.start_code(c) == k + A.BASE for c in D.CARDS) for n, k in FIRST.items()), 'the cards of 2.5.0 start with the version they started with', [n for n, k in FIRST.items() if not any(c[2] == n and A.start_code(c) == k + A.BASE for c in D.CARDS)])

# ---- D. the pictures
def whole(kind, stem, want):
    data = (HERE / 'rims' / A.FOLDERS[kind] / (stem + '.webp')).read_bytes()
    return data[:4] == b'RIFF' and data[8:12] == b'WEBP' and hashlib.sha256(data).hexdigest() == want


for kind, how_many, who_ in (('gt', 4804, 'GTATor'), ('gf', 2069, 'GTA 6 Fits'), ('x', 2033, 'six.mics.dev'), ('p', 5991 + 1207, 'XENO Custom Build')):
    doc = json.loads((HERE / 'rims' / (A.FOLDERS[kind] + '.json')).read_text('utf-8'))
    files = {f[:-5] for f in os.listdir(HERE / 'rims' / A.FOLDERS[kind]) if f.endswith('.webp')}
    with ThreadPoolExecutor(8) as pool_:
        good = list(pool_.map(lambda kv: whole(kind, *kv), doc['pics'].items()))
    check(len(doc['pics']) == how_many and all(good) and files == set(doc['pics']) and who_ in doc['source']['site'], '%s: exactly the %d pictures of its list, each with its sha256' % (A.FOLDERS[kind], how_many),
          (len(doc['pics']), good.count(False), len(files ^ set(doc['pics']))))
pic_of = lambda c: c[6] or '%08x%s' % (c[8][c[7] * 6], D.STATES[c[8][c[7] * 6 + 1]])
import chains  # noqa: E402
chained = {r[0] + chains.STATE for r in chains.doc()['rows']}      # 2.9.0: the photos of the Astra chains (engine/chains.py) lie with those of the cards
check(len(chained) == 1207 and chained <= set(A._pics('p')), 'every Astra chain has its photo', len(chained - set(A._pics('p'))))
photos, mine = set(A._pics('p')) - chained, set(A._pics('o'))
none = [i for i, c in enumerate(D.CARDS) if pic_of(c) not in photos and A.start_code(c) not in mine]
drew = [i for i, c in enumerate(D.CARDS) if pic_of(c) not in photos]
chrome = A.chrome()
check(not none and len(drew) == 289 and photos <= {pic_of(c) for c in D.CARDS} | {r[1] + r[2] for r in chrome}, 'every card has its picture (289 only the one our figure drew), and no picture is there for nothing', (none[:9], len(drew)))
# 2026-12-25 the Chrome section (the owner: "add them all with exactly the same color and same fitting", "Please don't put anything without images"): each of its 50 cards is a version
# of the list, with a picture (ours where the photo's colour is not the game's), a print or a colour of its own on the figure, and a name in the list too
at_ = {('%08x' % v[0], D.STATES[v[1]]): v for c in D.CARDS for v in rows(c)}
CR = json.load(open(str(HERE / 'others' / 'chrome.json'), encoding='utf-8'))['rows']
check(len(CR) == len(chrome) == 50 and [r[:4] for r in CR] == [r[:4] for r in chrome] and [sum(r[0] == g for r in chrome) for g in (0, 1, 2)] == [19, 4, 27], 'the Chrome section: 19 pants, 4 tops, 27 of the same style, none left out', [sum(r[0] == g for r in chrome) for g in (0, 1, 2)])
check(all(r[1] + r[2] in A._pics(r[4]) for r in chrome) and all(D.NAMES[at_[(r[1], r[2])][4]] for r in chrome) and len({(r[0], r[3]) for r in chrome}) == 50, 'each with its picture and its name', [r[:4] for r in chrome if r[1] + r[2] not in A._pics(r[4]) or not D.NAMES[at_[(r[1], r[2])][4]]])
check(all(r[1] in PRINTS['items'] for r in chrome if r[0] < 2), 'every one of the pants and tops has its print on the figure', [r[1] for r in chrome if r[0] < 2 and r[1] not in PRINTS['items']])
note = (HERE.parent / 'NOTICE.md').read_text('utf-8') + (HERE.parent / 'README.md').read_text('utf-8')
check('GTA 6 Fits' in (HERE / 'rims' / 'gtafits' / 'CREDITS.txt').read_text('utf-8') and note.count('https://gtafits.com') == 3 and 'engine/rims/gtafits/' in note, 'GTA 6 Fits is credited in NOTICE.md, the README (both languages) and beside its photos')
both = set(A._pics('gf')) & set(A._pics('gt'))
check(not both, 'its photos are only of codes GTATor has none of', sorted(both)[:5])
check('GTATor' in (HERE / 'rims' / 'gtator' / 'CREDITS.txt').read_text('utf-8') and note.count('https://gtator.com') >= 3 and 'allpeople.json' in note and 'engine/rims/models/' in note, 'the credits stand where they were promised')
builds = [(HERE.parent / 'update_app.ps1').read_text('utf-8-sig'), (HERE.parent / 'tools' / 'build_unix.sh').read_text('utf-8').replace('/', '\\')]
check(all(x in b for b in builds for x in ('engine\\rims\\gtafits.json', 'engine\\rims\\gtafits\\*.webp', 'engine\\rims\\gtafits\\CREDITS.txt', 'engine\\rims\\gtator.json', 'engine\\rims\\gtator\\*.webp', 'engine\\rims\\models.json', 'engine\\rims\\models\\*.webp', 'engine\\rims\\parts.json',
                                           'engine\\rims\\parts\\*.webp', 'engine\\rims\\parts\\CREDITS.txt', 'engine\\rims\\drawn.json', 'engine\\rims\\drawn\\*.webp', 'engine\\rims\\drawn\\CREDITS.txt',
                                           'engine\\others\\*.json', 'engine\\others\\*.bin')), 'both build lists carry the pictures and the lists')
# (2026-12-25: the pictures of the prints were made and no build list had them: every folder of pictures this module serves stands in both, with its list and its credits)
need = ['engine\\rims\\' + f + x for f in A.FOLDERS.values() for x in ('.json', '\\*.webp')]
check(all(x in b for b in builds for x in need), 'every folder of pictures the page asks for is in both build lists', [(i, x) for i, b in enumerate(builds) for x in need if x not in b])
out_ = (HERE.parent / 'tools' / 'export_source.py').read_text('utf-8')
held_ = re.compile(re.search(r"OTHERS = re\.compile\(r'([^']+)'\)", out_).group(1))
check(all(held_.match('engine/others/' + f) for f in os.listdir(HERE / 'others')), 'the lists of others stay out of the public source, every file of the folder')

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
# 2026-12-24 (the owner: "Everything have to be favored"): only the outfits of these numbers (the page's favourites); character, 18+, group and search count as before
w_ = o0[3]; mine = [x[0] for x in P.OUTFITS if x[3] == w_ and not x[4] & 1][:400:40]; other_ = next(x[0] for x in P.OUTFITS if x[3] != w_); g18 = next((x[0] for x in P.OUTFITS if x[3] == w_ and x[4] & 1), None)
r5 = A.outfits(w_, ids=[*mine[::-1], other_, 10 ** 9, *mine]); one_ = next(x for x in P.OUTFITS if x[0] == mine[0])
check(len(mine) == 10 and r5['total'] == 10 and sorted(x['id'] for x in r5['rows']) == sorted(mine) and sum(g[1] for g in r5['groups']) == 10, 'outfits by their numbers: exactly these, once each, only of the character asked for', (r5['total'], len(r5['rows'])))
check([x['id'] for x in r5['rows']] == [x['id'] for s_ in range(0, 13560, A.PAGE_MAX) for x in A.outfits(w_, start=s_, count=A.PAGE_MAX)['rows'] if x['id'] in set(mine)], 'and in the same order as in the whole list')
check(A.outfits(w_, ids=[])['total'] == 0 and A.outfits(w_, ids=None)['total'] == A.outfits(w_)['total'] and A.outfits(w_, ids=mine, q=one_[1])['total'] >= 1 and A.outfits(w_, ids=mine, q='zzqqxx')['total'] == 0, 'no number: none; not asked by number: all; the search looks among them')
check(g18 is None or (A.outfits(w_, ids=[g18])['total'], A.outfits(w_, ids=[g18], adult=True)['total']) == (0, 1), '18+ off: not by its number either', g18)
for bad_ in ('x', {}, 5, [1.5], ['1'], [True], [None], [1] * (A.IDS_MAX + 1)):
    try:
        A.outfits(w_, ids=bad_); check(False, 'refused', str(bad_)[:40])
    except A.AllError as e_:
        check(e_.args[0] == 'bad_request' or getattr(e_, 'code', '') == 'bad_request', 'refused', str(bad_)[:40])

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


for path, body, ok in (('/api/all_parts', {}, lambda r: len(r['cards']) == len(off['cards'])), ('/api/all_parts', {'adult': True}, lambda r: len(r['cards']) == 6392),
                       ('/api/all_parts', {'adult': 'yes'}, lambda r: len(r['cards']) == len(off['cards'])), ('/api/all_people', {}, lambda r: 3500 < len(r['people']) < 3815 and r['faces'] and r['ideas']),
                       ('/api/all_pics', {}, lambda r: len(r['gt']) == 4804), ('/api/all_outfits', {'who': 0, 'q': 'biker', 'count': 5}, lambda r: 0 < len(r['rows']) <= 5 and r['rows'][0]['show']),
                       ('/api/all_outfits', {'who': 'jason', 'start': 60}, lambda r: len(r['rows']) == 60 and r['start'] == 60),
                       ('/api/all_outfits', {'who': w_, 'ids': mine[:3]}, lambda r: r['total'] == 3 and {x['id'] for x in r['rows']} == set(mine[:3])), ('/api/all_outfits', {'who': 0, 'ids': []}, lambda r: r['total'] == 0),
                       ('/api/all_show', {'kind': 'npc', 'ids': [P.PEOPLE[0][0], P.PEOPLE[1][0]]}, lambda r: len(r['show']) == 2),
                       ('/api/all_pick', {'kind': 'npc', 'id': P.PEOPLE[0][0]}, lambda r: r['pieces'] and r['clothes'] and r['name'] == P.PEOPLE[0][1])):
    s, _, r = ask(path, body)
    check(s == 200 and ok(r), path + ' ' + json.dumps(body), (s, str(r)[:200]))
for path, body in (('/api/all_outfits', {}), ('/api/all_outfits', {'who': 2}), ('/api/all_outfits', {'who': True}), ('/api/all_outfits', {'who': 0, 'q': 'x' * 201}), ('/api/all_outfits', {'who': 0, 'start': 'a'}),
                   ('/api/all_outfits', {'who': 0, 'group': 5}), ('/api/all_outfits', {'who': 0, 'ids': 'x'}), ('/api/all_outfits', {'who': 0, 'ids': ['1']}), ('/api/all_show', {'kind': 'cat', 'ids': [1]}), ('/api/all_show', {'kind': 'npc', 'ids': [1] * 121}), ('/api/all_show', {'kind': 'npc', 'ids': ['1']}),
                   ('/api/all_pick', {'kind': 'npc', 'id': -5}), ('/api/all_pick', {'kind': 'npc', 'id': None}), ('/api/all_pick', {'kind': 'face', 'id': 10 ** 9}), ('/api/all_pick', {})):
    s, _, r = ask(path, body)
    check(s >= 400 and isinstance(r, dict) and r.get('error') == 'bad_request' and 'Traceback' not in str(r), 'refused: %s %s' % (path, json.dumps(body)[:60]), (s, str(r)[:200]))
gt, x, own, gf = sorted(A._pics('gt')), sorted(A._pics('x')), sorted(A._pics('p')), sorted(A._pics('gf'))
for path in ['/pic/gt/%s.webp' % s for s in rnd.sample(gt, 25)] + ['/pic/gf/%s.webp' % s for s in rnd.sample(gf, 25)] + ['/pic/x/%s.webp' % s for s in rnd.sample(x, 25)] + ['/pic/p/%s.webp' % s for s in rnd.sample(own, 40)]:
    s, kind, data = ask(path, raw=True)
    k, stem = path.split('/')[2], path.split('/')[3][:-5]
    check(s == 200 and kind == 'image/webp' and hashlib.sha256(data).hexdigest() == A._pics(k)[stem], 'the picture ' + path, s)
for path in ('/pic/gf/00000000.webp', '/pic/gf/CREDITS.txt', '/pic/gf/%s.png' % gf[0], '/pic/gf/../gtator/%s.webp' % gt[0], '/pic/gt/00000000.webp', '/pic/gt/../models/x.webp', '/pic/gt/..%2f..%2fapp.py', '/pic/p/%s.webp' % ('0' * 16), '/pic/p/CREDITS.txt', '/pic/p/%s.webp' % own[0][:8], '/pic/x/%s' % x[0], '/pic/x/.webp', '/pic/gt/%s.png' % gt[0], '/pic/gt/CREDITS.txt', '/pic/x/%s.webp/..' % x[0], '/pic/gt/%s.webp' % gt[-1].upper().replace('0', 'O')):
    s, kind, data = ask(path, raw=True)
    check(s == 404 and b'RIFF' not in data[:4], 'no picture by a trick: ' + path, s)
srv.shutdown()

print('%d checks, %d failed, %.0f s' % (n_ok + n_bad, n_bad, time.time() - T0))
sys.exit(1 if n_bad else 0)

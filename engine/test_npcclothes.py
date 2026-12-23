# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.9 NPC clothes (Trial, engine/npcwear.py with engine/npcclothes_data.py): pieces only other characters of the game wear,
for Lucia and Jason, each with its drawing record. Saves are only read; nothing is written back or sent.

PART A, no save needed: the data unpacks to one record per piece, each the text its sha256 says, in the game's form (the 12
  keys of the game's empty entry in its order, of its own kit, one ASCII line, the base state drawn); no piece is one of the 17,
  a player item, on the drop list or a part of a look; one body, one wardrobe slot of the 23, its group; the states drawn; a
  name of its own per body; where each record is from and that it is that text (Save Garage's records, the Niko recipe; VIce's
  file and the generator's output byte for byte where VIce's files are on this PC); offers() for both characters; the words of
  a refusal name the character. 2.1.10 (npcwear's THE HIDE LISTS; engine/test_npcwear.py checks the rule): what is written,
  written(), is each record's text but for the hide lists of 8 long pants of VIce's (all 21 states each, the Niko recipe's
  cargo pants give them), each then in the game's form and with a row of the legs skin; every other record as it came.
PART B, real saves (testdata and the editor's own downloads in this home folder): about 20 saves, pieces of every group of
  both characters: only PlayerAppearance and the inventory change; exactly the asked kits are worn (one per slot), each with
  exactly one drawing record, the data byte for byte, only empty entries 12..21 taken; the rows marked worn; the other
  character as it was; the same again changes nothing; the way back gives the save back byte for byte; read() finds each piece
  on; the Outfit editor, the Characters page and Save Doctor read it as before (Save Doctor: nothing new). Then every piece
  alone on one save of its character (written, read back, again, the way back).
PART C: a record the game itself wrote in its own part of the cache (0..11) stays there ('kept'); Lucia's longer caches (2.1.17
  PAST ENTRY 22: without an empty entry 12..21 the records go after the last one, up to 45 entries; at 45 no_cache_room); the
  item cap.

Run: python -I -B -X utf8 engine/test_npcclothes.py   (VIce's files for the generator check: env NPCCLOTHES_VICE, a folder)"""
import glob
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

T0 = time.time()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money as M  # noqa: E402
import neon_outfits as NO  # noqa: E402
import npcclothes_data as D2  # noqa: E402
import npcwear as N  # noqa: E402
import npcwear_data as D  # noqa: E402
import save_doctor  # noqa: E402
from sgx import itemcatalog as IC  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402
from sgx164 import bodysliders as BS  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

ok = bad = 0


def check(c, what, detail=''):
    global ok, bad
    if c:
        ok += 1
        print('PASS', what)
    else:
        bad += 1
        print('FAIL', what, detail)


def refused(fn):
    try:
        fn()
    except N.NpcWearError as e:
        return e.code
    return None


BASE = '44e21c90'
WHO = ('lucia', 'jason')
TOP_KEYS = re.findall(r'"(\$0x[0-9a-f]{8})":', CL.EMPTY_ENTRY.decode())      # the game's empty entry, its keys in order

# ------------------------------------------------------------------------------------------------- A
recs = N.records()
new = {p['kit']: p for p in D2.PIECES}
check(len(recs) == len(D.ORDER) + len(D2.ORDER) == 17 + len(new) and list(D2.ORDER) == [p['kit'] for p in D2.PIECES]
      and not set(D2.ORDER) & set(D.ORDER) and len(new) >= 100, 'A: %d records: the 17 and %d NPC clothes, one per piece' % (len(recs), len(new)))
check(all(hashlib.sha256(recs[k]).hexdigest() == D2.RECORD_SHA[k] for k in D2.ORDER), 'A: each record is the text its sha256 says')


def form(kit, rec):
    """'' when rec is a drawing record of kit in the game's form, else why not (written here on its own, not the generator's)."""
    if b'\n' in rec or any(c > 126 or c < 32 for c in rec):
        return 'not one ASCII line'
    try:
        v = json.loads(rec)
    except ValueError:
        return 'not JSON'
    if list(v) != TOP_KEYS or v['$0x65121749'] != {'$data': '0x' + kit} or not rec.startswith(b'{"$0x65121749":{"$data":"0x%s"}' % kit.encode()):
        return 'not the game entry of this kit'
    drawn = [s['$0x3eaddcd7']['$data'][2:] for s in v['$0xebacf18c'] if int(s['$0xe7cb9e1b']['$0x41acf8eb']['$data'], 16)]
    return '' if BASE in drawn else 'base not drawn'


bad_form = {k: form(k, recs[k]) for k in D2.ORDER if form(k, recs[k])}
check(not bad_form and len(TOP_KEYS) == 12, "A: every record in the game's form (12 keys in its order, its kit, one ASCII line, the base drawn)", bad_form)
shop = {g['item'] for n in (0, 1) for g in NO.garment_catalog(n)} | set(NO.catalog()['by_item'])
drop = set(NO.catalog().get('dropped', ()))
items = {x['id'] for x in IC.ITEMS}
check(not [k for k in new if int(k, 16) in shop or int(k, 16) in drop or k in items or CL.ROLES.get(k)],
      'A: no piece is sold in a shop, a player item, on the drop list or a part of a look')
slots = {s['slot'] for s in NO.custom_slots()}
check(all(p['body'] in WHO and p['slot'] in slots and p['slot'] in N.SLOT_NAME and N.GROUP_OF[p['slot']] == p['group'] for p in D2.PIECES)
      and {p['slot'] for p in D.PIECES} <= set(N.GROUP_OF), 'A: every piece: one body, a wardrobe slot of the 23, its group')
check(all(not p['model'] or re.search(r'_%s_' % ('fr1' if p['body'] == 'lucia' else 'mr1'), p['model']) for p in D2.PIECES),
      'A: a model, where one is named, is made for that body')


def drawn(rec):
    v = json.loads(rec)
    return {s['$0x3eaddcd7']['$data'][2:] for s in v['$0xebacf18c'] if int(s['$0xe7cb9e1b']['$0x41acf8eb']['$data'], 16)}


check(all(p['states'][0] == BASE and set(p['states']) == drawn(recs[p['kit']]) and len(set(p['states'])) == len(p['states']) for p in D2.PIECES),
      'A: the states are the drawn states of the record, the base first')
names = [(p['body'], p['name']) for p in (*D.PIECES, *D2.PIECES)]
check(len(names) == len(set(names)) and all(p['name'] and len(p['name']) <= 48 and '(likely)' not in p['name'] for p in D2.PIECES),
      'A: a short name of its own for every piece of a character', [x for x in names if names.count(x) > 1][:6])
check(all(len(p['wearers']) <= 6 and p['more'] >= 0 and p['src'] in ('niko', 'vice', 'sg', 'game') for p in D2.PIECES),
      'A: at most 6 wearers named, a source for every record')
# 2.1.10 what is written: the records with VIce's misread hide lists mended where the game's text is known (npcwear)
W = N.written()
HIDE_LIST = re.compile(rb'"\$0x35ff19d7":(\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\])')        # a hide list: rows of a layer and 8 words


def lists(rec):
    """[the rows (layer, 8 words) of each state's hide list] of a record, read here on its own."""
    return [[[int(r['$key'], 16)] + [int(x, 16) for x in r['$data']] for r in s['$0x35ff19d7']] for s in json.loads(rec)['$0xebacf18c']]


MEND8 = {'50d2ad58', '6de3646c', '3c16e0e6', '5eb02163', '32d06f51', '8dd0177f', 'fffc9516', '8f35d980'}
diff = {k for k in D2.ORDER if W[k] != recs[k]}
check(diff == MEND8 and all(new[k]['src'] == 'vice' and new[k]['group'] == 'bottoms' and new[k]['body'] == 'jason' for k in diff)
      and all(HIDE_LIST.sub(b'', W[k]) == HIDE_LIST.sub(b'', recs[k]) for k in diff)
      and all(len(lists(W[k])) == len(lists(recs[k])) == 21 and all(a != b for a, b in zip(lists(W[k]), lists(recs[k]))) for k in diff),
      "A: written(): the NPC clothes as they came but for the hide lists of 8 long pants of VIce's (all 21 states each)", sorted(diff))
check(all(all(len(r) == 9 for r in rows) and all(a[0] < b[0] for a, b in zip(rows, rows[1:])) and sum(r[0] == 0xe0622b84 for r in rows) == 1
          for k in diff for rows in lists(W[k])) and not any(r[0] == 0xe0622b84 for k in diff for rows in lists(recs[k]) for r in rows),
      "A: ... each mended list in the game's form (layers rising, 8 words) with a row of the legs skin (e0622b84), which VIce's had in none")
niko = {CL._kitid(e): e for e in CL.NK_SPLIT}
# 2.1.16: Save Garage's records are 1.64.0's (charlooks.ALL_CACHE), or, for a piece 1.64.0 has none of, the entry his 1.66.0 built
# (engine/sgx166/charlookscache.py: the NPC chains players reported not showing); never another text
from sgx166 import charlookscache as C166
SG = {**{k: r.encode('ascii') for k, r in C166.entries().items()}, **CL.ALL_CACHE}
NEW166 = {p['kit'] for p in D2.PIECES if p['src'] == 'sg' and p['kit'] not in CL.ALL_CACHE}
check(NEW166 == {'10591fb9', '9a02f875', '9f6df893', 'a1f5ca2e', 'd59862c3', 'f3b237ff', 'feaf853e'}
      and all(C166.entries()[k] == CL.CC.entries()[k] for k in CL.CC.entries()),
      "A: 2.1.16: the 7 NPC chains of Save Garage 1.66.0 are the pieces whose record 1.64.0 lacks; his other built entries are 1.64.0's", sorted(NEW166))
check(all(recs[p['kit']] == SG[p['kit']] for p in D2.PIECES if p['src'] == 'sg')
      and all(recs[p['kit']] == niko[p['kit']] for p in D2.PIECES if p['src'] == 'niko')
      and recs['958612ae'] == CL.ALL_CACHE['958612ae'],
      "A: Save Garage's records and the Niko recipe's are theirs byte for byte; Kodak's chain is the same text in VIce's and Save Garage's")
check(set(D2.GAME) == {p['kit'] for p in D2.PIECES if p['src'] == 'game'} and all(re.fullmatch(r'[0-9a-f]{16}', v) for v in D2.GAME.values()),
      'A: each piece from a real save names that save (its sha256, no folder)')
counts = {'pieces': len(new), 'jason': sum(p['body'] == 'jason' for p in D2.PIECES), 'lucia': sum(p['body'] == 'lucia' for p in D2.PIECES)}
check(all(D2.COUNTS[k] == v for k, v in counts.items()) and sum(D2.COUNTS[s] for s in ('niko', 'vice', 'sg', 'game')) == len(new),
      'A: the counts of the module text', (D2.COUNTS, counts))
# VIce's file and the generator, where VIce's files are on this PC (env NPCCLOTHES_VICE, else the research folder beside the 2026-12-16 one)
SP = Path.home() / 'Desktop' / 'Astra XO' / 'playable-npc-research' / 'vice-studio-b562ae7a'
vice = next((Path(p) for p in (os.environ.get('NPCCLOTHES_VICE'), SP) if p and (Path(p) / 'npc-wear-archive-render.json').exists()
             or p and (Path(p) / 'assets' / 'npc-wear-archive-render.json').exists()), None)
if vice:
    sys.path.insert(0, str(HERE.parent / 'tools'))
    import gen_npcclothes_data as G  # noqa: E402
    f = vice / 'npc-wear-archive-render.json' if (vice / 'npc-wear-archive-render.json').exists() else vice / 'assets' / 'npc-wear-archive-render.json'
    lines = {G._kit(r): r for r in G._rows(f.read_bytes(), 'archive')}
    check(all(recs[p['kit']] == lines[p['kit']] for p in D2.PIECES if p['src'] == 'vice'),
          "A: VIce's records are the lines of its npc-wear-archive-render.json byte for byte")
    t1 = time.time()
    try:
        text = G.build(vice, G.GAME_PINS)
        same = text.encode('utf-8') == (HERE / 'npcclothes_data.py').read_bytes()
    except SystemExit as e:
        same, text = False, str(e)
    check(same, 'A: the generator, run again, writes engine/npcclothes_data.py byte for byte (%.0f s)' % (time.time() - t1), text[:200] if not same else '')
    check(D2.SOURCES == {'vice/' + k: v for k, v in sorted(G.VICE_SHA.items())}, "A: the module names VIce's files by the sha256 the generator checks")
else:
    print("A: VIce Studio's files are not on this PC (set NPCCLOTHES_VICE): its file and the generator not compared")
off = N.offers()
lu, ja = off['characters']['lucia'], off['characters']['jason']
check(len(ja) == 17 + counts['jason'] and len(lu) == counts['lucia'] and lu and all(p['inv'] == 0 for p in lu) and all(p['inv'] == 1 for p in ja)
      and off['places'] == 10 and set(p['group'] for p in lu + ja) <= set(off['groups']) and off['groups'][0] == 'tops'
      and all(p['pic'] is None and p['base'] == BASE for p in lu + ja),
      'A: offers(): %d pieces for Jason, %d for Lucia, their groups, 10 places, no picture of our own yet' % (len(ja), len(lu)))
import app  # noqa: E402
check(all('{who}' in app.NPCWEAR_SAY[c] for c in ('not_worn', 'saved_differs')) and 'Jason' not in ''.join(app.NPCWEAR_SAY.values()),
      'A: the refusals name the character they are about (Lucia too)')
try:
    app._npcwear_apply(b'x', [{'inv': 1, 'kit': next(iter(k for k in new if new[k]['body'] == 'lucia'))}])
    e = None
except app.Fail as x:
    e = x
check(e is not None and e.code == 'npcwear_refused' and 'made for the other character' in e.detail and 'NPC clothes' in e.detail,
      "A: Jason and one of Lucia's pieces: npcwear_refused, with words", e and e.detail)

# ------------------------------------------------------------------------------------------------- B
H = os.path.expanduser('~')
files = sorted(glob.glob(str(HERE / 'testdata' / '*' / 'save*.dat')))
files += sorted(glob.glob(H + '/GTA6SaveEditor/consoles/*/sessions/*/dec/**/SARC*', recursive=True), key=os.path.getmtime, reverse=True)
seen, saves = set(), []
for f in files:
    try:
        b = open(f, 'rb').read()
    except OSError:
        continue
    h = hashlib.sha256(b).hexdigest()
    if b[:4] != b'JSAV' or h in seen:
        continue
    seen.add(h)
    saves.append((h[:10], b))
    if len(saves) >= 160:
        break
print('B: %d distinct saves read' % len(saves))


def parts(b):
    ents, secs, *_ = M._load(b)
    return ents, secs, M._sec(ents, N.SEC_LOOKS), M._sec(ents, N.SEC_INV)


def norm(b):
    ents, secs, gaps, head, tail = M._load(b)
    return M._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def entry(doc, nth):
    return next(e for e in doc[N.PA.CODE]['$0x%08x' % N.SEC_LOOKS][N.PA.K_ENTS] if N.PA._hash(e['$key']) == N.PA.PEDS[nth])


_READ = {}


def readers(b):
    """What the Outfit editor (each character's saved outfits without their 'worn' marks, labels, problem), the Characters
    page (each look) and Save Doctor (its verdict and problems) say of a save: none of it may change."""
    h = hashlib.sha256(b).digest()
    if h not in _READ:
        oe = OE.read(b)
        cs = {c['key']: c for c in oe['characters']}
        o = [oe['feature']] + [(cs[w]['problem'], [dict(x, kits=[{k: v for k, v in kit.items() if k != 'worn'} for kit in x.get('kits') or []])
                                                   for x in cs[w]['slots']], cs[w]['labels']) for w in WHO]
        ch = [(x['inv'], x['now'], x['problem']) for x in C.read(b)]
        sd = save_doctor.scan(b)
        _READ[h] = (o, ch, (sd.get('ok'), sd.get('count'), sorted((p.get('kind'), str(p.get('id'))) for p in sd.get('problems', []))))
    return _READ[h]


def as_owned(rb, ro, kits):
    """rb (the readers before) with each kit of `kits` in the saved outfits taken as ro reads it, only where ro reads it as
    owned, in the piece's own wardrobe slot, and nothing else of it changed: a piece put on gets its row, so the Outfit
    editor knows it from then on (2026-12-19: save ab999e8672, Jason's bottoms fffc9516 in his saved outfit b8a05664)."""
    o, ch, sd = rb
    out = [o[0]]
    for (pb, sb, lb), (_, sz, _) in zip(o[1:], ro[0][1:]):
        slots = []
        for s1, s2 in zip(sb, sz):
            k1, k2 = s1.get('kits') or [], s2.get('kits') or []
            same = lambda x: {k: v for k, v in x.items() if k not in ('owned', 'slot', 'slotName')}   # noqa: E731
            slots.append(dict(s1, kits=[y if len(k1) == len(k2) and x.get('id') in kits and y.get('owned') is True
                                        and y.get('slot') == N.PIECES[x['id']]['slot'] and same(x) == same(y) else x
                                        for x, y in zip(k1, k2)]) if 'kits' in s1 else s1)
        out.append((pb, slots + sb[len(slots):], lb))
    return out, ch, sd


# 2.1.11 THE LEGS (engine/npcwear.py): TEST 14C's body sliders as the owner's PS5 test README names them, the Body editor's table
SLIM14C = {'5cd3731a': 'e3a52d1f', 'b9cb66e9': '2d29021d', '767601ee': '0959eaa2', '6dd0c267': '8a20f7ef', '90dcc65a': '37bd1cac',
           '3d021a99': 'c411ae2b', '127bfc6a': '3c70ef3c', '19e080d1': 'b4914774', '1bf7abf8': 'fe029ee3'}
VAL = {k: (s['id'], round(v, 1)) for s in BS.DATA['sliders'] for v, k in s['opts']}


def legs_check(tag, b, out, log, wants):
    """THE LEGS on one apply (Jason only), read by this test on its own and checked; -> {record key: kits as written} of
    Jason's records the sliders changed, once only the kits of TEST 14C's layers differ in them."""
    mine = [w['kit'] for w in wants if w.get('inv') == 1]
    r0, r1 = ({x['inv']: x for x in C.read(x)}[1] for x in (b, out))
    me = next((x for x in log if x['inv'] == 1), {})
    lx = None
    if any(N.long_pants(k) for k in mine):
        if r0.get('problem') or r0.get('now') != 'own' or not r0.get('shapeSame'):
            lx = ('kept', 'body' if r0.get('now') == 'own' else 'look')
        else:
            sh = r0.get('shape') or {}
            w = {x: k for x, k in SLIM14C.items() if x not in sh or VAL.get(sh[x], (x, -9))[1] > VAL[k][1]}
            lx = ('slim', w) if w else None
    if lx is None or lx[0] == 'kept':
        check(me.get('legs') == (lx[0] if lx and me else None) and 'legs' not in me.get('back', {}) and r1.get('shape') == r0.get('shape'),
              "%s: THE LEGS: Jason's body sliders stay (%s)" % (tag, lx[1] if lx else 'no long pants'), (me.get('legs'), lx))
        return {}
    after = {**(r0.get('shape') or {}), **lx[1]}
    rows = [x for x in M.npc_look_items(out) if x['inv'] == 1]
    check(me.get('legs') == 'slim' and me.get('legsLayers') == sorted(lx[1]) and r1.get('shape') == after and r1.get('shapeSame')
          and len(rows) == 1 and rows[0]['shape'] == after,
          "%s: THE LEGS: long pants on Jason: TEST 14C's sliders where his are thicker or none, the Characters page and the Body "
          "editor read them" % tag, (me.get('legs'), me.get('legsLayers'), r1.get('shape')))
    kl = lambda r: [(k[N.PA.K_KIT]['$data'][2:], k[N.PA.K_STATE]['$data'][2:]) for k in r[N.PA.K_KITS]]   # noqa: E731
    old = {'%08x' % N.PA._hash(r['$key']): r for r in entry(json.loads(parts(b)[1][parts(b)[2]]), 1)[N.PA.K_RECS]}
    new = {'%08x' % N.PA._hash(r['$key']): r for r in entry(json.loads(parts(out)[1][parts(out)[2]]), 1)[N.PA.K_RECS]}
    keys = [x[0] for x in me['back']['legs']]
    plain = lambda ks: [x for x in ks if x[0] not in VAL]                                                  # noqa: E731
    other = lambda ks: sorted(x for x in ks if x[0] in VAL and VAL[x[0]][0] not in SLIM14C)               # noqa: E731
    ours = lambda ks: {VAL[x[0]][0]: x[0] for x in ks if x[0] in VAL and VAL[x[0]][0] in SLIM14C}         # noqa: E731
    check(keys and all(k in old and k in new and plain(kl(old[k])) == plain(kl(new[k])) and other(kl(old[k])) == other(kl(new[k]))
                       and ours(kl(new[k])) == {x: y for x, y in after.items() if x in SLIM14C} for k in keys),
          "%s: THE LEGS: in Jason's records only the kits of TEST 14C's layers changed" % tag)
    return {k: new[k][N.PA.K_KITS] for k in keys if k in new}


def full_check(tag, b, wants, deep=False, items_max=N.ITEMS_MAX):
    """apply + every promise of PART B; True when written, else the refusal's code. items_max: None for the owner build (no cap)."""
    rd = {x['inv']: x for x in N.read(b)}
    try:
        out, log = N.apply(b, wants, items_max=items_max)   # the users' item cap (5832): past it Save Doctor would say more (C: the cap)
    except N.NpcWearError as e:
        return e.code
    e1, s1, ia, ii = parts(b)
    e2, s2, _, _ = parts(out)
    check([e[0] for e in e1] == [e[0] for e in e2] and all(s1[k] == s2[k] for k in range(len(s1)) if k not in (ia, ii)),
          '%s: only PlayerAppearance and the inventory change' % tag)
    asked = sorted({w['inv'] for w in wants})
    exp, got = json.loads(s1[ia]), json.loads(s2[ia])
    lk = legs_check(tag, b, out, log, wants)                    # 2.1.11 THE LEGS: Jason's records the sliders changed
    for rec in entry(exp, 1)[N.PA.K_RECS]:
        if '%08x' % N.PA._hash(rec['$key']) in lk:
            rec[N.PA.K_KITS] = lk['%08x' % N.PA._hash(rec['$key'])]
    for n in asked:
        en, gn = entry(exp, n), entry(got, n)
        wr = lambda e: next(r for r in e[N.PA.K_RECS] if N.PA._hash(r['$key']) == int(N.WORN, 16))  # noqa: E731
        wr(en)[N.PA.K_KITS] = wr(gn)[N.PA.K_KITS]
        en[N.PA.K_HEAD] = gn[N.PA.K_HEAD]
        if rd[n]['saved']:
            en[N.PA.K_ACTIVE] = en[N.PA.K_PREF] = {'$data': '0x' + N.WORN}
    check(exp == got, "%s: PlayerAppearance parsed: only the asked characters' worn kits, drawing data (and pointers of a saved outfit) changed" % tag)
    for n in asked:
        who = WHO[n]
        mine = [(w['kit'], w.get('state', BASE)) for w in wants if w['inv'] == n]
        a1, a2 = CL.worn_state(s1[ia], who), CL.worn_state(s2[ia], who)
        old, now = a1['kits'][1], a2['kits'][1]
        sl = N._state(s1[ia], s1[ii], n)['slots']
        wslots = {int(N.PIECES[k]['slot'], 16) for k, _ in mine}
        gone = [x for x in old if sl.get(int(x[0], 16)) in wslots and x not in mine]
        kept = [x for x in old if x not in gone]
        check(now == kept + [x for x in mine if x not in kept] and len(gone) <= len(wslots), '%s: %s wears exactly the asked kits, the rest in order' % (tag, who), (old, now))
        c1, c2 = a1['cache'][1], a2['cache'][1]
        changed = [i for i in range(len(c1)) if c1[i] != c2[i]]
        by_at = {p['at']: p for x in log if x['inv'] == n for p in x['pieces']}
        past = list(range(len(c1), len(c2)))                  # 2.1.17 PAST ENTRY 22: new entries after the last one
        check(len(c1) <= len(c2) <= max(len(c1), N.CACHE_MAX) and c1[22] == c2[22] and all(
                  12 <= i < 22 and i in by_at and CL._kitid(c2[i]) == by_at[i]['kit']
                  and ((c1[i] == N.BLANK and by_at[i]['record'] == 'new')
                       or (all(c1[j] != N.BLANK or j in changed for j in range(12, 22)) and by_at[i]['record'] == 'reused'
                           and by_at[i].get('over') == CL._kitid(c1[i]) and CL._kitid(c1[i]) in N.PIECES
                           and CL._kitid(c1[i]) not in {k for k, _ in mine}))
                  for i in changed)
              and all(i in by_at and by_at[i]['record'] == 'new' and c2[i] == W[by_at[i]['kit']] for i in past)
              and [by_at[i]['kit'] for i in past] == [k for k, _ in mine if any(by_at[i]['kit'] == k for i in past)]
              and (not past or N.BLANK not in c2[12:22]),
              "%s: %s's cache: only empty entries 12..21 taken (2.1.11: with none left, a record of another piece of ours "
              "that nothing uses, 'reused'; 2.1.17: with neither left, new entries after the last one in the asked order: at the "
              "entry the log names)" % (tag, who), (changed, past))
        check(all([e for e in c2 if CL._kitid(e) == k] == [W[k]] for k, _ in mine), '%s: %s: each piece has exactly one drawing record, ours (written()) byte for byte' % (tag, who))
        r1 = NO._closet(M._invs(s1[ii])[n], n)['rows']
        r2 = NO._closet(M._invs(s2[ii])[n], n)['rows']
        by2 = {x['guid']: x for x in r2}
        want_items = {int(k, 16): int(s, 16) for k, s in mine}
        # 2.1.11 ROOM: the rows of a piece whose place a new one took go (all of them, in the wardrobe, not worn after)
        took = {int(p['over'], 16) for x in log if x['inv'] == n for p in x['pieces'] if p.get('over')}
        good = all(x['guid'] in by2 or (x['item'] in took and x['where'] == 'wardrobe' and (not x['worn'] or x['slot'] in wslots))
                   for x in r1) and not any(y['item'] in took for y in r2)
        for x in r1:
            y = by2.get(x['guid'])
            if not y:
                continue
            if x['item'] in want_items:
                good &= y['worn'] and y['state'] == want_items[x['item']]
            elif x['slot'] in wslots and x['worn']:
                good &= not y['worn'] and y['state'] == x['state'] and y['item'] == x['item']
            else:
                good &= x == dict(y, row=x['row'])
        added = [y for y in r2 if y['guid'] not in {x['guid'] for x in r1}]
        good &= all(y['item'] in want_items and y['worn'] and y['state'] == want_items[y['item']] and y['where'] == 'wardrobe'
                    and '%08x' % y['slot'] == N.PIECES['%08x' % y['item']]['slot'] for y in added)
        good &= all(sum(1 for y in r2 if y['item'] == it) == 1 for it in want_items) and all(sum(1 for y in r2 if y['slot'] == s and y['worn']) == 1 for s in wslots)
        check(good, "%s: %s's rows: the pieces marked worn with their state, the old ones of those slots not, the rows of a piece "
              "whose place was taken (ROOM) gone, nothing else" % (tag, who))
    for n in set((0, 1)) - set(asked):
        check(M._invs(s1[ii])[n] == M._invs(s2[ii])[n], "%s: %s's inventory stays" % (tag, WHO[n]))
    again, log2 = N.apply(out, wants)
    check(again == out and log2 == [], '%s: the same again changes nothing' % tag)
    check(N.undo(out, [x['back'] for x in log]) == norm(b), '%s: the way back gives the save back byte for byte' % tag)
    rr = {x['inv']: x for x in N.read(out)}
    check(all(any(o['kit'] == w['kit'] and o['record'] == 'same' and o['row'] == 'worn' for o in rr[w['inv']]['on']) for w in wants),
          '%s: read() finds every piece on, with its record and its row' % tag)
    if deep:
        rb, ro = readers(b), readers(out)
        new = {w['kit'] for w in wants if not any(x['item'] == int(w['kit'], 16) for x in NO._closet(M._invs(s1[ii])[w['inv']], w['inv'])['rows'])}
        check(as_owned(rb, ro, new) == ro, '%s: the Outfit editor, the Characters page and Save Doctor read it as before (Save Doctor: '
              'nothing new; a piece put on with a new row reads as owned, in its slot, in a saved outfit that has it)' % tag, (rb[2], ro[2]))
    return True


by = {w: {} for w in WHO}
for p in D2.PIECES:
    by[p['body']].setdefault(p['group'], []).append(p['kit'])
turn = {w: 0 for w in WHO}


def pick(n, k, free):
    """k pieces of character n, of k groups (the next ones in turn), no slot twice, at most free."""
    who, out, used = WHO[n], [], set()
    groups = sorted(by[who])
    while len(out) < min(k, free) and len(used) < len(groups):
        g = groups[turn[who] % len(groups)]
        turn[who] += 1
        if g in used:
            continue
        used.add(g)
        kits = by[who][g]
        out.append({'inv': n, 'kit': kits[(turn[who] // len(groups)) % len(kits)], 'state': BASE})
    return out


done = {0: 0, 1: 0}
tried_groups = {w: set() for w in WHO}
deep_n = ok_saves = 0
for h, b in saves:
    if min(done.values()) >= 12 and ok_saves >= 20:
        break
    rd = {x['inv']: x for x in N.read(b)}
    wants = []
    for n in (0, 1):
        r = rd.get(n, {})
        if r.get('problem') or r.get('why') or not (r.get('worn') or r.get('saved')) or r.get('free', 0) < 2 or done[n] >= 24:
            continue
        wants += pick(n, 3 if n else 2, r['free'])
    if not wants:
        continue
    got = full_check('save %s %s' % (h, '+'.join(w['kit'] for w in wants)), b, wants, deep=True)   # Save Doctor and the readers on every save
    deep_n += 1
    if got is True:
        ok_saves += 1
        for w in wants:
            tried_groups[WHO[w['inv']]].add(N.PIECES[w['kit']]['group'])
        for n in {w['inv'] for w in wants}:
            done[n] += 1
    else:
        check(got in ('cache_conflict', 'no_cache_room', 'items_limit'), 'save %s: refused only for a reason of that save (%s)' % (h, got))
print('B: pieces went on in %d saves (Lucia %d, Jason %d); groups tried %s' % (ok_saves, done[0], done[1], {w: sorted(v) for w, v in tried_groups.items()}))
check(ok_saves >= 20 and done[0] >= 10 and done[1] >= 10, 'B: 20 or more real saves, at least 10 for each character', (ok_saves, done))
check(all(tried_groups[w] == set(by[w]) for w in WHO), 'B: every group of both characters went on in a real save', tried_groups)

# every piece alone, on one save of its character that takes it
alone = {0: None, 1: None}
for h, b in saves:
    rd = {x['inv']: x for x in N.read(b)}
    for n in (0, 1):
        r = rd.get(n, {})
        if alone[n] is None and not r.get('problem') and not r.get('why') and r.get('worn') and r.get('free', 0) >= 9:
            alone[n] = (h, b)
    if all(alone.values()):
        break
fails = []
for p in D2.PIECES:
    n = WHO.index(p['body'])
    h, b = alone[n]
    w = [{'inv': n, 'kit': p['kit'], 'state': BASE}]
    try:
        out, log = N.apply(b, w, items_max=None)
        again, l2 = N.apply(out, w, items_max=None)
        r = {x['inv']: x for x in N.read(out)}[n]
        if not (again == out and not l2 and N.undo(out, [x['back'] for x in log]) == norm(b)
                and any(o['kit'] == p['kit'] and o['record'] == 'same' and o['row'] == 'worn' for o in r['on'])):
            fails.append(p['kit'])
    except N.NpcWearError as e:
        fails.append('%s:%s' % (p['kit'], e.code))
check(not fails, 'B: every one of the %d pieces alone, on a save of its character (%s, %s): written, read back, again no change, the way back exact'
      % (len(D2.PIECES), alone[0][0], alone[1][0]), fails[:12])

# ------------------------------------------------------------------------------------------------- C
# a record the game wrote in its own part of the cache: the piece goes on, the record stays where the game put it
kept = None
for h, b in saves:
    _, s, ia, ii = parts(b)
    rd = {x['inv']: x for x in N.read(b)}
    for n in (0, 1):
        r = rd.get(n, {})
        if r.get('problem') or r.get('why') or not (r.get('worn') or r.get('saved')) or NO._closet(M._invs(s[ii])[n], n)['items'] >= N.ITEMS_MAX:
            continue
        c = CL.worn_state(s[ia], WHO[n])['cache'][1]
        at = [(i, CL._kitid(e)) for i, e in enumerate(c[:12]) if CL._kitid(e) in new and new[CL._kitid(e)]['body'] == WHO[n] and e == W[CL._kitid(e)]]
        worn = {k for k, _ in CL.worn_state(s[ia], WHO[n])['kits'][1]}
        at = [x for x in at if x[1] not in worn]
        if at:
            kept = (h, b, n, at[0])
            break
    if kept:
        break
if kept:
    h, b, n, (i, k) = kept
    _, s, ia, _ = parts(b)
    got = full_check('C: save %s, %s (the game wrote its record in entry %d)' % (h, k, i), b, [{'inv': n, 'kit': k}], deep=True)
    out, log = N.apply(b, [{'inv': n, 'kit': k}])
    check(got is True and [(p['record'], p['at']) for p in log[0]['pieces']] == [('kept', i)]
          and CL.worn_state(parts(out)[1][ia], WHO[n])['cache'][1] == CL.worn_state(s[ia], WHO[n])['cache'][1],
          "C: the game's own record of %s in entry %d stays there; nothing of the cache is written" % (k, i))
else:
    print('C: no save here holds a record of an NPC piece in the game\'s own part, not worn: not tried')
# Lucia's longer caches (27, 35, 45 entries in some saves, all written by look tools with no empty entry 12..21 left): with room
# in 12..21 only those empty entries are taken; 2.1.17 PAST ENTRY 22 (until 2.1.16: no_cache_room): without it the records go after
# the last entry, up to 45 entries in all; at 45 no_cache_room and nothing written
lng = [(h, b) for h, b in saves if len(CL.worn_state(parts(b)[1][parts(b)[2]], 'lucia')['cache'][1]) > 23
       and {x['inv']: x for x in N.read(b)}[0].get('worn')]
for h, b in lng[:2]:
    r = {x['inv']: x for x in N.read(b)}[0]
    n_c = len(CL.worn_state(parts(b)[1][parts(b)[2]], 'lucia')['cache'][1])
    inside = {CL._kitid(e) for e in CL.worn_state(parts(b)[1][parts(b)[2]], 'lucia')['cache'][1]}
    two = {}                                                 # two pieces for two places (one place twice in one go is refused: slot_twice)
    for p in D2.PIECES:
        if p['body'] == 'lucia' and p['kit'] not in inside and len(two) < 2:
            two.setdefault(p['slot'], p['kit'])
    w = [{'inv': 0, 'kit': k, 'state': BASE} for k in two.values()]
    check(r['past'] == max(0, N.CACHE_MAX - n_c), "C: save %s: read() says how many records can still go after Lucia's last entry (%d)" % (h, r['past']))
    if r['free'] + r['past'] >= len(w):
        got = full_check("C: save %s, Lucia's cache of %d entries" % (h, n_c), b, w, items_max=None)    # (as the refusal below: the owner build)
        check(got is True, "C: Lucia's longer cache: empty entries 12..21 first, then new entries after the last one", got)
    else:
        check(refused(lambda: N.apply(b, w, items_max=None)) == 'no_cache_room', "C: save %s: Lucia's cache of %d entries, no empty entry 12..21: "
              "no_cache_room" % (h, n_c))
if not lng:
    print("C: no save here with Lucia's longer cache: not tried")
# the item cap (the users' builds): a new row past it is refused, nothing written; the owner build (no cap) goes past it
cap = next(((h, b, n) for h, b in saves for n in (0, 1) if {x['inv']: x for x in N.read(b)}[n].get('worn')
            and {x['inv']: x for x in N.read(b)}[n].get('free', 0) >= 1), None)
h, b, n = cap
cl = NO._closet(M._invs(parts(b)[1][parts(b)[3]])[n], n)
k = next(p['kit'] for p in D2.PIECES if p['body'] == WHO[n] and not any(x['item'] == int(p['kit'], 16) for x in cl['rows']))
check(refused(lambda: N.apply(b, [{'inv': n, 'kit': k}], items_max=cl['items'])) == 'items_limit'
      and refused(lambda: N.apply(b, [{'inv': n, 'kit': k}], items_max=cl['items'] + 1)) is None, 'C: the item cap: one row past it is refused, at it goes on')
big = next(((h, b, n) for h, b in saves for n in (0, 1) if NO._closet(M._invs(parts(b)[1][parts(b)[3]])[n], n)['items'] > N.ITEMS_MAX
            and {x['inv']: x for x in N.read(b)}[n].get('worn') and {x['inv']: x for x in N.read(b)}[n].get('free', 0) >= 1), None)
if big:
    h, b, n = big
    k = next(p['kit'] for p in D2.PIECES if p['body'] == WHO[n] and not CL._kitid(recs[p['kit']]) in
             [CL._kitid(e) for e in CL.worn_state(parts(b)[1][parts(b)[2]], WHO[n])['cache'][1]])
    check(refused(lambda: N.apply(b, [{'inv': n, 'kit': k}])) == 'items_limit' and refused(lambda: N.apply(b, [{'inv': n, 'kit': k}], items_max=None)) is None,
          'C: save %s, %s past 5832 items: refused with the cap, goes on without one (the owner build)' % (h, WHO[n]))

print('%.0f s' % (time.time() - T0))
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)

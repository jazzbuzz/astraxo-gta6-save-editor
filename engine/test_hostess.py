# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""JOH Hostess (blonde, fit), the Character Swap card of editor 2.1.8 (Trial; engine/hostess.py, engine/characters.py JOH HOSTESS).
Real saves of this PC, read only; every edit is in memory, nothing is written back or sent.

PART A, the data: the card (Lucia, 'ps5', the first card, no clothes, her 15 body sliders); the face is exactly Save Garage 1.65.0's
  'bella_npc15' face and none of its hair; the hairstyle and colour are barber items with a row; the sliders are the 15 named amounts;
  her head is no other card's (Save Garage's Tourist Vacation Shopping (F) left the cards for it); her body is a body preset.
PART B, TEST 5 (the owner's PS5 test, with --evidence <folder>: scratchpad bella2 of 2026-12-19): from the save it started from (G)
  the card gives every section of TEST 5 byte for byte (only the zero bytes at the end differ: Save Garage's writer, TEST 5's last
  step, keeps a file at least as long as before, ours ends as the game ends a file); TEST 5 and the game's own save after it (H)
  read as the card and need nothing again, and what the game dropped is what hostess.py says. With --sg165 <its engine folder>:
  the face alone is byte for byte what Save Garage 1.65.0's own apply() writes, on G, E and C (run in a process of its own).
PART C, 20 real saves (the 8 of testdata/learn and the 12 of test_looks_exact.py), each with Lucia's own look: the card reads as
  itself, the same again changes nothing, only PlayerAppearance and Lucia's inventory change (Jason, the other inventories and every
  other section keep their bytes), the face in every look record with a face, the drawn pieces worn with their drawing data, the
  barber's two rows, the 15 sliders, no tattoo worn; Save Doctor finds nothing new; "Back" with the copy the app keeps (with her
  tattoo rows) gives the whole save back byte for byte; without a copy she reads as her own look, with no piece of the card and
  none of its rows, and the tattoos stay off (the page says so). One look to another: the card then Vicki, Vicki then the card,
  each back with the copy to the whole save. Sliders moved on the card, and "Reset body". Jason never gets it.
PART D, the inventory changed while the card was on (the review of 2026-12-19), on the saves with tattoos: a row more (something bought),
  a row more before the wardrobe and one less after it (the same length), a tattoo bought: "Back" then puts the rows back the way the
  game keeps them (never "exactly" when the inventory is another one): her own hairstyle row in the wardrobe's rows, every tattoo
  worn and owned (row and kit together), the wardrobe's rows still one block; a tattoo bought while the card was on stays on when the
  card is picked again, and its row stays after "Back" (its kit goes with the card's records, as for every look of the page).

Run: python -B engine/test_hostess.py [--evidence <bella2 folder>] [--sg165 <Save Garage 1.65.0 engine folder>]"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import colour_rows as CR  # noqa: E402
import hostess as HO  # noqa: E402
import money  # noqa: E402
import play_as as PA  # noqa: E402
import save_doctor as SD  # noqa: E402
from sgx import tattoos as TT  # noqa: E402
from sgx164 import barber as BB, bodysliders, charlooks as CL  # noqa: E402

PASS, FAIL = [], []
T0 = time.time()
SESSIONS = next(iter(sorted((Path.home() / 'GTA6SaveEditor' / 'consoles').glob('*/sessions'))), Path('-'))
PICKED = ('20261216-170045/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261216-170045/dec/sdimg_SAVEDATASARC0005/SARC0005',
          '20261216-192626/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261205-234720/dec/sdimg_SAVEDATASARC0001/SARC0001',
          '20261204-224442/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261204-181646/dec/sdimg_SAVEDATASARC0005/SARC0005',
          '20261203-220920/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261202-201213/dec/sdimg_SAVEDATASARC0000/SARC0000',
          '20261201-181135/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261130-171625/dec/sdimg_SAVEDATASARC0000/SARC0000',
          '20261129-202430/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261127-102129/dec/sdimg_SAVEDATASARC0002/SARC0002')
EVIDENCE = {'G': 'evidence/G_game_saved_0017_after_SG_bella_KEPT.SARC0001', 'H': 'evidence/H_game_saved_0102_after_TEST5.SARC0001',
            'C': 'evidence/C_game_saved_2342_lucia_own.SARC0001', 'E': 'evidence/E_game_saved_2353_after_D.SARC0001',
            'T5': 'test5/SARC0001', 'B5': 'test5/body.bin'}
# Save Garage 1.65.0's 'bella_npc15' (charlooks.py EXPERIMENTAL, tag v1.65.0), as he ships it
SG_FACE = ['3cd8ba84', '9a20772d', 'adb206b7', '0729c39e', '2c95832e', '32e6191c']
SG_HAIR = ['9b192bf8', 'd7a20425', '076fa456', '103632d5']


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:600], flush=True)


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def all_saves():
    out = []
    for d in (HERE / 'testdata' / 'learn', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata' / 'learn'):
        got = sorted(d.glob('save0[1-8].dat')) if d.is_dir() else []
        if len(got) == 8:
            out = got
            break
    return out + [SESSIONS / x for x in PICKED if SESSIONS.is_dir() and (SESSIONS / x).is_file()]


def whole(b):
    """The save as money writes it (the zero bytes at the end as the game writes them)."""
    ents, secs, gaps, head, tail = money._load(b)
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def sections(b):
    ents, secs, *_ = money._load(b)
    return {'%08x' % e[0]: bytes(x) for e, x in zip(ents, secs)}


def entry(b, inv):
    for e in json.loads(sections(b)['%08x' % PA.SEC])[PA.CODE]['$0x%08x' % PA.SEC][PA.K_ENTS]:
        if int(e['$key'], 16) == PA.PEDS[inv]:
            return e


def recs(e):
    return {r['$key'][2:]: [(k[PA.K_KIT]['$data'][2:], k[PA.K_STATE]['$data'][2:]) for k in r.get(PA.K_KITS, [])] for r in e[PA.K_RECS]}


def doctor(b):
    return sorted((x.get('id'), x.get('kind')) for x in SD.scan(b).get('problems', []))


def worn_tattoos(b):
    r = TT.read(b)['characters']['lucia']
    return sorted(h for part in ('have', 'otherHave') for h, v in (r.get(part) or {}).items() if v['worn'])


def owned_rows(b):
    r = TT.read(b)['characters']['lucia']
    return sorted(h for part in ('have', 'otherHave') for h, v in (r.get(part) or {}).items() if v['owned'])


def inventories(b):
    from sgx import guns
    return guns._inventories(C._text_of(b, money.SEC_INV))[1]


def put_on(b, own=None, **more):
    return C.apply(b, [dict({'inv': 0, 'look': HO.ID, 'own': own}, **more)])


# ---- PART A ----

def part_a():
    looks = C.looks()
    me = [x for x in looks if x['id'] == HO.ID]
    check(len(me) == 1 and me[0] == dict(me[0], inv=0, name='JOH Hostess (blonde, fit)', seen='ps5', hostess=True, kind='story', clothes=False, body=True)
          and me[0]['shape'] == HO.SHAPE and looks[0]['id'] == HO.ID, 'A1 the card: Lucia’s, tested on the PS5, the first card, no clothes, her body sliders', me)
    p = C._preset(0, HO.ID)
    check([k for k, _ in p['face']] == SG_FACE and all(s == CL.BASE for _, s in p['face']) and p['hair'] == [] and p['outfit'] == []
          and not set(SG_HAIR) & {k for g in CL.GROUPS for k, _ in p[g]}, 'A2 the face is Save Garage 1.65.0’s bella_npc15 face, none of its hair', p['face'])
    st, co = BB.BY_ID['lucia']['style'].get(HO.STYLE) or {}, BB.BY_ID['lucia']['colour'].get(HO.COLOUR) or {}
    check(st.get('source') == 'barber' and st.get('row') and co.get('source') == 'barber' and co.get('row')
          and BB.name(HO.STYLE) == 'Long High-Volume Center Part' and BB.name(HO.COLOUR) == 'Light Blonde',
          'A3 hairstyle and colour: the barber’s Long High-Volume Center Part and Light Blonde, each with its row', (st.get('name'), co.get('name')))
    by = {s['id']: s for s in bodysliders.DATA['sliders']}
    amounts = {by[layer]['name']: next(a for a, k in by[layer]['opts'] if k == kit) for layer, kit in HO.SHAPE.items()}
    check(len(HO.SHAPE) == 15 and amounts == dict(HO.BODY), 'A4 the body: the 15 named amounts', amounts)
    heads = [(x['inv'], k) for x in looks for k, _ in C._preset(x['inv'], x['id'])['face'] if C._role(C.WHO[x['inv']], k) == 'head']
    check(len(heads) == len(set(heads)) and C._HEADS[0]['0729c39e'] == HO.ID and not [x for x in looks if x['id'] == 'ped_faca9bc2']
          and ('lucia', 'ped_faca9bc2') in CL.PRESETS, 'A5 her head is no other card’s: Save Garage’s Tourist Vacation Shopping (F) is in his table, not a card')
    pre = [x for x in C.body_presets() if x['id'] == HO.ID]
    check(len(pre) == 1 and pre[0]['shape'] == HO.SHAPE and pre[0]['tried'], 'A6 her body is a body preset, known to show')
    check(not HO.tattoo_copy_ok({'rows': [], 'n': 1, 'items': 1, 'flags': {}}) and not HO.tattoo_copy_ok(None),
          'A7 an empty or missing tattoo copy is not whole')


# ---- PART B ----

def part_b(folder, sg165):
    f = {k: Path(folder) / v for k, v in EVIDENCE.items()}
    if not all(p.is_file() for p in f.values()):
        print('PART B: no evidence folder (%s), skipped' % folder, flush=True)
        return
    d = {k: p.read_bytes() for k, p in f.items()}
    G, T5, H = d['G'], d['T5'], d['H']
    r = {k: C.read(d[k])[0] for k in ('G', 'T5', 'H', 'E', 'C')}
    check([(r[k]['now'], r[k]['again']) for k in ('G', 'T5', 'H', 'E', 'C')] == [(HO.ID, True), (HO.ID, False), (HO.ID, False), ('own', False), ('own', False)],
          'B1 G (Save Garage’s whole bella_npc15, saved by the game) reads as the card, to put on again; TEST 5 and H read as the card, nothing again; E and C own looks',
          {k: (v['now'], v['again']) for k, v in r.items()})
    out, log = put_on(G)
    a, z = sections(out), sections(T5)
    zeros = (len(T5) - len(T5.rstrip(b'\0')), len(out) - len(out.rstrip(b'\0')))
    check(a == z and out.rstrip(b'\0') == T5.rstrip(b'\0') and len(log) == 1 and log[0]['tattoos'] == 17,
          'B2 TEST 5 again from G: every section byte for byte; only the zero bytes at the end differ (%d in TEST 5, %d here)' % zeros,
          ([k for k in a if a[k] != z.get(k)], log))
    check(put_on(T5) == (T5, []) and r['T5']['shape'] == HO.SHAPE == C.read(d['B5'])[0]['shape'], 'B3 TEST 5: the card again changes nothing; its sliders are the card’s')
    e5, eh = recs(entry(T5, 0)), recs(entry(H, 0))
    gone = {k: sorted(set(x for x, _ in e5[k]) - set(x for x, _ in eh[k])) for k in e5 if e5[k] != eh[k]}
    came = {k: sorted(set(x for x, _ in eh[k]) - set(x for x, _ in e5[k])) for k in e5 if e5[k] != eh[k]}
    check(gone == {'13cbed55': ['32e6191c'], '2750d0b2': ['32e6191c'], 'a714bf1a': ['32e6191c'], '3db5f65a': ['32e6191c', '6b5d21de', 'fe12bff8'],
                   '9d26590d': ['0729c39e', '2c95832e', '3cd8ba84', '7c0f552b']}
          and came == {'13cbed55': [], '2750d0b2': [], 'a714bf1a': [], '3db5f65a': ['18661102', '2e50b2e8', 'c803c0b1'], '9d26590d': []}
          and entry(T5, 0)[PA.K_HEAD] == entry(H, 0)[PA.K_HEAD] and worn_tattoos(H) == [] and C.read(H)[0]['shape'] == HO.SHAPE,
          'B4 what the game did with TEST 5 (H): her brows 32e6191c out of every record (her own 2e50b2e8 back in the base look), head, eyes and lashes '
          'out of the outfit worn (and a piece 7c0f552b), the barber kits in the base look; the render cache, the body and no tattoos stayed', (gone, came))
    if sg165:
        for k in ('G', 'E', 'C'):
            with tempfile.TemporaryDirectory() as tmp:
                dst = Path(tmp) / 'out.bin'
                code = ('import sys; sys.path.insert(0, sys.argv[1]); import charlooks; b = open(sys.argv[2], "rb").read(); '
                        'open(sys.argv[3], "wb").write(charlooks.apply(b, {"experimental": True, "lucia": {"preset": "bella_npc15", "parts": ["face"]}})[0])')
                subprocess.run([sys.executable, '-I', '-B', '-c', code, sg165, str(f[k]), str(dst)], check=True, capture_output=True)
                his = dst.read_bytes()
            ours = C._charlooks(d[k], C._section(d[k]), 0, HO.ID, ['face'])     # his writer of 1.64.0 here, the part 'face'
            check(ours == C._section(his) and sections(C._file(d[k], ours)) == sections(his),
                  'B5 %s: the face alone is byte for byte Save Garage 1.65.0’s own apply() (every section; the card first keeps the outfit '
                  'she has on in 9d26590d, characters._wear, as for every look)' % k)


# ---- PART C ----

def one(path):
    """PART C on one save: [(ok, name, detail)]; a refusal or any other error is a failure of that save."""
    try:
        return _one(path)
    except Exception as e:                                   # noqa: BLE001
        import traceback
        return [(False, '%s: raised %s' % (Path(path).name, type(e).__name__), traceback.format_exc()[-400:])]


def _one(path):
    b, out_ = Path(path).read_bytes(), []
    n = Path(path).name if Path(path).parent.name == 'learn' else '/'.join(Path(path).parts[-4:-3] + Path(path).parts[-1:])

    def ck(ok, name, detail=''):
        out_.append((bool(ok), '%s: %s' % (n, name), str(detail)[:400]))

    rows = C.read(b)
    if rows[0]['now'] != 'own' or rows[0]['problem']:
        return [(True, '%s: no own look of Lucia, skipped' % n, '')]
    own = C.own(b, 0, tattoos=True)
    plain = C.own(b, 0)
    ck(C.copy_ok(own, 0) and C.copy_ok(json.loads(json.dumps(own)), 0) and C.mark(own) == C.mark(plain)
       and {k: v for k, v in own['more'].items() if k != 'tattoos'} == plain['more'] and bool(own['more'].get('tattoos')) == bool(owned_rows(b)),
       'the copy with her tattoo rows: whole, the same look, the rest as before', sorted(own['more']))
    worn0, doc0 = worn_tattoos(b), doctor(b)
    on, log = put_on(b, own)
    r = C.read(on)
    ck(r[0]['now'] == HO.ID and not r[0]['again'] and r[1] == rows[1] and r[0]['shape'] == HO.SHAPE and r[0]['shapeSame'],
       'it reads as the card, nothing to do again, Jason as he was', (r[0]['now'], r[0]['again']))
    ck(len(log) == 1 and log[0]['look'] == HO.ID and log[0]['was'] == 'own' and log[0]['tattoos'] == len(worn0) and log[0]['clothes'] is False, 'the log line', log)
    ck(put_on(on, own) == (on, []), 'the same again changes nothing')
    a, z = sections(b), sections(on)
    ck({k for k in a if a[k] != z[k]} <= {'%08x' % PA.SEC, '%08x' % money.SEC_INV} and list(a) == list(z), 'only PlayerAppearance and the inventory change',
       sorted(k for k in a if a[k] != z[k]))
    ck(entry(on, 1) == entry(b, 1), 'Jason’s look entry keeps its bytes (parsed)')
    i0, i1 = inventories(b), inventories(on)
    ck(len(i0) == len(i1) and all(x == y for k, (x, y) in enumerate(zip(i0, i1)) if k != 0), 'every other inventory as it was')
    s = C._state(C._section(on), 0)
    ck(s['faces'] and all(set(HO.FACE) <= {x for x, _ in s['kits'][k]} and set(HO.SHAPE.values()) <= {x for x, _ in s['kits'][k]} for k in s['faces']),
       'her face and her 15 sliders in every look record with a face')
    worn = {x for x, _ in s['kits'][PA.MAIN]}
    cache = {e['$0x65121749']['$data'][2:] for e in s['ent'][PA.K_HEAD]}
    ck(set(HO.DRAWN) <= worn and {PA._hash(s['ent'][PA.K_ACTIVE]), PA._hash(s['ent'][PA.K_PREF])} == {PA.MAIN} and set(HO.DRAWN) <= cache,
       'head, eyes and lashes in the outfit worn, both pointers on it, their drawing data in the render cache')
    t = C._text_of(on, money.SEC_INV)
    ck((C._style(t, 'lucia') or {}).get('item') == HO.STYLE and CR.rows(t, 'lucia').get('colour', {}).get('item') == HO.COLOUR,
       'the barber’s hairstyle and colour rows')
    ck(worn_tattoos(on) == [] and set(owned_rows(on)) == set(owned_rows(b)) - set(worn0), 'no tattoo worn, the rows of the worn ones out too')
    ck(doctor(on) == doc0, 'Save Doctor finds nothing new', sorted(set(doctor(on)) - set(doc0)))
    back, blog = C.apply(on, [{'inv': 0, 'look': 'own', 'own': own}])
    ck(back == whole(b) and blog[0]['back'] == 'copy' and blog[0].get('tattoos') == len(worn0), '"Back" with the copy: the whole save, byte for byte',
       (blog, back.rstrip(b'\0') == b.rstrip(b'\0')))
    start, slog = C.apply(on, [{'inv': 0, 'look': 'own'}])
    rs = C.read(start)[0]
    ss = C._state(C._section(start), 0)
    t = C._text_of(start, money.SEC_INV)
    ck(rs['now'] == 'own' and slog[0]['back'] == 'start' and not {x for k in ss['faces'] for x, _ in ss['kits'][k]} & (set(HO.FACE) - {'9a20772d', 'adb206b7'} | set(HO.SHAPE.values()))
       and (C._style(t, 'lucia') or {}).get('item') != HO.STYLE and CR.rows(t, 'lucia').get('colour', {}).get('item') != HO.COLOUR
       and worn_tattoos(start) == [] and doctor(start) == doc0,
       'back without a copy: her own look, no piece of the card, not its rows, and the tattoos stay off (the page says so)', (slog, rs['now']))
    # one look to another, with the copy the app keeps
    vicki, _ = C.apply(on, [{'inv': 0, 'look': 'vicki', 'own': own}])
    tv = C._text_of(vicki, money.SEC_INV)
    ck(C.read(vicki)[0]['now'] == 'vicki' and set(worn_tattoos(vicki)) == set(worn0) and (C._style(tv, 'lucia') or {}).get('item') != HO.STYLE,
       'the card, then Vicki: Vicki, with the tattoos and without the card’s hairstyle row')
    ck(C.apply(vicki, [{'inv': 0, 'look': 'own', 'own': own}])[0] == whole(b), '... and back with the copy: the whole save')
    v0, _ = C.apply(b, [{'inv': 0, 'look': 'vicki', 'own': plain}])
    kept = C.with_tattoos(plain, v0, 0) or plain            # what own_looks.py keeps when the card follows another look
    on2, _ = put_on(v0, kept)
    ck(C.read(on2)[0]['now'] == HO.ID and not C.read(on2)[0]['again'] and sections(on2) == sections(on),
       'Vicki, then the card: the same bytes as the card on the own look')
    ck(C.apply(on2, [{'inv': 0, 'look': 'own', 'own': kept}])[0] == whole(b), '... and back with the copy: the whole save')
    # the sliders with the card
    layer = next(iter(HO.SHAPE))
    other = next(k for _, k in next(x for x in bodysliders.DATA['sliders'] if x['id'] == layer)['opts'] if k != HO.SHAPE[layer])
    moved, _ = put_on(b, own, shape={layer: other})
    sm = C.read(moved)[0]['shape']
    ck(sm == dict(HO.SHAPE, **{layer: other}) and C.read(moved)[0]['now'] == HO.ID and not C.read(moved)[0]['again'], 'a slider moved with the card', sm)
    reset, _ = C.apply(moved, [{'inv': 0, 'look': None, 'shape': 'reset'}])
    rr, sr = C.read(reset)[0], C._state(C._section(reset), 0)
    ck(rr['now'] == HO.ID and not rr['again'] and rr['shape'] == HO.SHAPE and rr['shapeSame'] and {k: sorted(v) for k, v in sr['kits'].items()}
       == {k: sorted(v) for k, v in s['kits'].items()} and {k: v for k, v in sections(reset).items() if k != '%08x' % PA.SEC} == {k: v for k, v in z.items() if k != '%08x' % PA.SEC},
       '"Reset body" on the card: her body again, every record with the kits of the card alone (the slider kit put back may sit elsewhere in its record)')
    return out_


# ---- PART D ----

def _inv(t):
    from sgx import guns
    return guns._inventories(t)[1][guns.NTH['lucia']]


def _next_guid(invs):
    from sgx import items
    high, used, low = items._console(invs)

    def nxt():
        nonlocal low
        while True:
            low += 1
            u = (high << 32) | low
            if u not in used:
                used.add(u)
                return items._signed(u)
    return nxt


def grow(t):
    """The inventory text with one main-list row more at its end (a thing bought in the game)."""
    from sgx import guns, items
    _, invs = guns._inventories(t)
    inv = invs[guns.NTH['lucia']]
    st = items._State(inv, 'lucia')
    once = {*BB.SLOT.values(), BB.CHEST_SLOT, TT.SLOT}         # (not a barber's or a tattoo's slot: the game keeps one row there)
    last = [r for r in st.view['rows'] if r['list'] == 1 and r['slot'] & 0xffffffff not in once][-1]
    p = items._Plan('lucia', st)
    p.add(1, last['item'], last['slot'], ('old', last['parent_guid']))
    values, new_parents, new_items, _ = items._layout(p, inv, _next_guid(invs))
    t2 = items._edit(t, guns.NTH['lucia'], inv, values, new_parents, new_items, [])
    items._verify(inv, _inv(t2), 'lucia', values, new_parents, new_items, [], p)
    return t2


def shuffle(t):
    """The same length: one row more in a container before the wardrobe, one less in one after it."""
    from sgx import guns, items
    inv = _inv(t)
    st = items._State(inv, 'lucia')
    rows = [r for r in st.view['rows'] if r['list'] == 1]
    kids = {g: len(v) for g, v in st.kids.items()}
    wpos = next(r['pos'] for r in rows if r['guid'] == st.wardrobe)
    ref = [r for r in rows if not kids.get(r['guid']) and kids.get(r['parent_guid'], 0) >= 3 and r['parent_guid'] != st.wardrobe and r['pos'] < wpos - 1][-1]
    _, invs = guns._inventories(t)
    cols = inv[guns.LISTS[0]]
    row_at = ref['pos'] + 1
    vals = {guns.G: [_next_guid(invs)()], guns.P: [items._column(cols[guns.P])[ref['pos']]], guns.I: [ref['item']], guns.S: [ref['slot']], guns.Q: [1], guns.F: [False]}
    arr = items._column(inv[money.K_ITEMS])
    moved = [((e >> 4) + 1) << 4 | 1 if e & 15 == 1 and e >> 4 >= row_at else e for e in arr]
    at = moved.index((ref['pos'] << 4) | 1) + 1
    t2 = TT._insert_edit(t, guns.NTH['lucia'], inv, row_at, vals, moved[:at] + [(row_at << 4) | 1] + moved[at:])
    inv2 = _inv(t2)
    st2 = items._State(inv2, 'lucia')
    rows2 = [r for r in st2.view['rows'] if r['list'] == 1]
    kids = {g: len(v) for g, v in st2.kids.items()}
    w2 = next(r['pos'] for r in rows2 if r['guid'] == st2.wardrobe)
    rm = [r for r in rows2 if not kids.get(r['guid']) and kids.get(r['parent_guid'], 0) >= 3 and r['parent_guid'] != st2.wardrobe and r['pos'] > w2 + 40][0]
    t3 = items._remove_edit(t2, guns.NTH['lucia'], inv2, [rm['pos']])
    items._remove_verify(inv2, _inv(t3), 'lucia', [rm['pos']])
    return t3


def tidy(b):
    """(the wardrobe's main-list rows are one block, every tattoo row with its kit and every kit with its row, the hairstyle row's item,
    and whether it is a wardrobe row)"""
    from sgx import items
    t = C._text_of(b, money.SEC_INV)
    st = items._State(_inv(t), 'lucia')
    pos = sorted(r['pos'] for r in st.view['rows'] if r['list'] == 1 and r['parent_guid'] == st.wardrobe)
    r = TT.read(b)['characters']['lucia']
    row = C._style(t, 'lucia')
    style = next((x for x in st.view['rows'] if x['list'] == 1 and row and str(x['guid']) == row['guid']), None)
    return (pos == list(range(pos[0], pos[0] + len(pos))), all(v['owned'] == v['worn'] for part in ('have', 'otherHave') for v in (r.get(part) or {}).values()),
            row and row['item'], bool(style) and style['parent_guid'] == st.wardrobe)


def changed(path):
    """PART D on one save with tattoos: [(ok, name, detail)]."""
    try:
        return _changed(path)
    except Exception as e:                                   # noqa: BLE001
        import traceback
        return [(False, '%s: PART D raised %s' % (Path(path).name, type(e).__name__), traceback.format_exc()[-400:])]


def _changed(path):
    b, out_ = Path(path).read_bytes(), []
    n = Path(path).name if Path(path).parent.name == 'learn' else '/'.join(Path(path).parts[-4:-3] + Path(path).parts[-1:])

    def ck(ok, name, detail=''):
        out_.append((bool(ok), '%s: D %s' % (n, name), str(detail)[:400]))

    if C.read(b)[0]['now'] != 'own' or not worn_tattoos(b):
        return []
    own, worn0, tidy0 = C.own(b, 0, tattoos=True), set(worn_tattoos(b)), tidy(b)
    on, _ = put_on(b, own)
    for what, fn in (('a row more', grow), ('the same length, other rows', shuffle)):
        moved = C._file(on, {money.SEC_INV: fn(C._text_of(on, money.SEC_INV))})
        back, log = C.apply(moved, [{'inv': 0, 'look': 'own', 'own': own}])
        got = tidy(back)
        ck(C.read(back)[0]['now'] == 'own' and set(worn_tattoos(back)) == worn0 and log[0].get('tattoosWay') == 'game' and got == tidy0,
           '%s, then "Back": the game’s way (not "exact"), her hairstyle row in the wardrobe’s rows, every tattoo worn and owned, '
           'the wardrobe one block' % what, (log, got, tidy0))
    have = set(owned_rows(b))
    new = next(o['id'] for o in TT.offer() if o['who'] == 'lucia' and o['id'] not in have)
    bought, _ = TT.apply(on, {'add': [{'owner': 'lucia', 'item': new}]})
    again, alog = put_on(bought, own)
    ck(new in worn_tattoos(again) and C.read(again)[0]['now'] == HO.ID and (not alog or alog[0].get('tattoos') == 0),
       'a tattoo bought while the card is on stays when the card is picked again', alog)
    back, log = C.apply(again, [{'inv': 0, 'look': 'own', 'own': own}])
    ck(set(worn_tattoos(back)) == worn0 and new in owned_rows(back) and C.read(back)[0]['now'] == 'own' and C.apply(back, [{'inv': 0, 'look': 'own', 'own': own}]) == (back, []),
       '... and after "Back": her own tattoos worn again, the bought one still hers (its row; its kit went with the card’s records, as for every look)',
       (log, sorted(set(worn_tattoos(back)) ^ worn0)))
    return out_


def part_d(saves):
    seen = 0
    with ProcessPoolExecutor(max_workers=max(2, min(10, (os.cpu_count() or 4) // 2))) as ex:
        for res in ex.map(changed, [str(p) for p in saves]):
            for ok, name, detail in res:
                check(ok, name, detail)
            seen += bool(res)
    check(seen >= 8, 'PART D ran on %d saves with tattoos' % seen)


def part_c(saves):
    jobs = [str(p) for p in saves]
    seen = 0
    with ProcessPoolExecutor(max_workers=max(2, min(10, (os.cpu_count() or 4) // 2))) as ex:
        for res in ex.map(one, jobs):
            for ok, name, detail in res:
                check(ok, name, detail)
            seen += any('skipped' not in name for _, name, _ in res)
    check(seen >= 15, 'PART C ran on %d saves with Lucia’s own look' % seen)
    b = saves[0].read_bytes()
    try:
        C.apply(b, [{'inv': 1, 'look': HO.ID}])
        got = 'none'
    except PA.PlayAsError as e:
        got = str(e)
    check(got == 'unknown', 'Jason never gets the card', got)


def main():
    part_a()
    print('PART A done (%d s)' % (time.time() - T0), flush=True)
    part_b(arg('--evidence', str(HERE.parent.parent / 'bella2')), arg('--sg165'))
    print('PART B done (%d s)' % (time.time() - T0), flush=True)
    saves = all_saves()
    print('%d saves' % len(saves), flush=True)
    if saves:
        part_c(saves)
    print('PART C done (%d s)' % (time.time() - T0), flush=True)
    if saves:
        part_d(saves)
    print('PART D done (%d s)' % (time.time() - T0), flush=True)
    print('test_hostess: %d/%d passed   (%.0f s)' % (len(PASS), len(PASS) + len(FAIL), time.time() - T0))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())

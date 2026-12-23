# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of engine/neon_outfits.py (0.4.0 outfits) on copies of real saves. No PS5, no GarlicSaves, no network, no
ports; nothing is written anywhere (every changed save stays in memory). The copies are testdata/outfits/save01..10.dat
(decrypted saves from this PC, given neutral names; where each came from is in SAVES below, by session id only, never by
PSN name).

  python engine/test_neon_outfits.py           the checks below on the 10 copies
  python engine/test_neon_outfits.py --wide    also add + undo on every distinct decrypted save on this PC (read only,
                                               in memory; only counts are printed)

Checks: the catalog and the module's constants (every joaat name hashed again); per save the round trip, every section
still JSON, the end of the save as the game writes it (']\\r\\n}' and 2..17 zero bytes to a multiple of 16), the read
functions against money's own (wardrobe_list, _wardrobe_owned); one garment + one preset worn per character with the
expected bytes rebuilt here independently (insertions at the clothing table's 7 column ends and Items, one IncludedKits
array and the Active / Preferred values), no other section and nothing of the other character changed, counts, money.scan
and money._verify_unlocks on the result, adding again changes nothing, undo gives the original bytes; the owner's
vectors from the plan; refusals at the limits (no_outfit_slot, items_limit, not_in_catalog, layout_changed, stale_item);
undo of rows that are no longer last; our garment rows byte for byte equal to money._add_wardrobe's.
The red-team's 6 findings (2026-12-01), one section each: H undo never leaves Active / Preferred on an empty outfit; I the
safe-slot kinds (whole-set slots first, activity slots only when allowed); J engine/neon missing keeps today's Clothing
list; K the 27 extras as kind 'garments' and the merge recipe rehearsed around the real money.patch; L the shape guards
and read-back checks on synthetic copies (each a deliberate break the old test let through); M the 'outfitwear' row and
wear_main on saves nobody edited and on the risky states.
Exit 0 only when every check passed.
"""
import glob, hashlib, json, os, random, re, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M
import neon_outfits as O

sys.stdout.reconfigure(errors='replace')
DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
# copy -> (session, file, sha256 prefix): where each copy came from (consoles\<id>\sessions\<session>\dec\...)
SAVES = {'save01.dat': ('20261128-162559', 'memory.dat', 'c0d15ceed5787d5a'),     # the donor super save (5,832 Items)
         'save02.dat': ('20261130-142036', 'SARC0005', '0c0e46bc27f6f1c4'),       # owner, loads as Jason: the P8 save
         'save03.dat': ('20261130-142036', 'memory.dat', 'be9f2961d153ed1f'),     # owner autosave
         'save04.dat': ('20261130-142036', 'SARC0004', '2435641ddd29043b'),       # holds all 56 presets
         'save05.dat': ('20261127-110315', 'memory.dat', 'e24bc3730aabeba8'),     # owner, normal save (research vector)
         'save06.dat': ('20261127-170322', 'memory.dat', 'e715d70f2137e052'),     # save05 after NinjaSaves' wardrobe unlock
         'save07.dat': ('20261130-210842', 'memory.dat', '43d7f53061233596'),     # Jason: no free safe slot
         'save08.dat': ('20261130-120824', 'SARC0000', 'af02561a939a6a39'),       # 13 zero bytes where the game writes 15
         'save09.dat': ('20261130-190236', 'memory.dat', '06ef4a4fcd32bbae'),     # Preferred = a label slot, both
         'save10.dat': ('20261129-140037', 'memory.dat', '73d4c673d67c1b5b')}     # early game, 11 clothing rows each
MISPADDED = {'save08.dat'}
TAIL = b']\r\n}'
MAIN = '9d26590d'
PASSED, FAILED = [], []
T0 = time.monotonic()


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def refused(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except M.SaveError as e:
        return str(e) == code
    return False


def seed(n):
    M._RNG = random.Random(n)              # money._fresh draws guids from money._RNG: seeded, the runs repeat


# ---------------- the save's layout, written out again here on its own ----------------
def sections(b):
    n = sum(struct.unpack_from('<II', b, 8))
    ents = [struct.unpack_from('<IIIII', b, 16 + 20 * i) for i in range(n)]
    return [(e[0], b[e[3]:e[3] + e[4]]) for e in ents], ents


def json_end(b):
    _, ents = sections(b)
    return ents[-1][3] + ents[-1][4] + len(TAIL)


def game_end(b):
    """The JSON ends with ']\\r\\n}', then only zero bytes up to 16 * ceil((E + 2) / 16): 2..17 of them."""
    e = json_end(b)
    return b[e - 4:e] == TAIL and set(b[e:]) <= {0} and len(b) == 16 * -(-(e + 2) // 16) and 2 <= len(b) - e <= 17


def sec(b, h):
    return dict(sections(b)[0])[h]


def with_sec(b, h, txt):
    """b with the text of section h replaced, rebuilt as money writes a save (a synthetic copy, in memory only)."""
    ents, secs, gaps, head, tail = M._load(b)
    secs[M._sec(ents, h)] = txt
    return M._rebuild(head, ents, secs, gaps, tail)


def only_changed(old, new, allowed):
    """Every section other than `allowed` byte for byte the same, in the same order, and the bytes between them too."""
    so, eo = sections(old)
    sn, en = sections(new)
    if [h for h, _ in so] != [h for h, _ in sn]:
        return False
    for (h, a), (_, c) in zip(so, sn):
        if h not in allowed and a != c:
            return False
    gaps = lambda b, ents: [b[ents[i][3] + ents[i][4]:ents[i + 1][3]] for i in range(len(ents) - 1)]
    return gaps(old, eo) == gaps(new, en) and old[:16] == new[:16]


def unlock_raised(old, new, mid=None):
    """0.5.0 (neon_goldcamo.clothes_shown, trial): the unlock lists may change only where a garment that `new` owns and
    `old` does not (either character, read with O.garments) had a state lacking a bit of 15: it becomes state | 15. Every
    other id, position and state, and the rest of those sections, stays. With `mid` (the save after money.patch's own
    part, for the rehearsal whose hook-2 writes come later), exactly the garments `mid` added are the ones raised.
    (hashes of the changed sections, ids raised), or None."""
    import neon_variants as NV
    eo, so, *_ = M._load(old)
    en, sn, *_ = M._load(new)
    lo, ln = NV._lists(eo, so), NV._lists(en, sn)
    if set(lo) != set(ln) or any(lo[k][:2] != ln[k][:2] for k in lo):
        return None
    hx = lambda v: int(v, 16) if isinstance(v, str) else int(v)
    own = lambda b, n: {hx(x['item']) for x in O.garments(b, n)['rows'] if x['where'] == 'wardrobe'}
    top = new if mid is None else mid
    added = (own(top, 0) - own(old, 0)) | (own(top, 1) - own(old, 1))
    want = {k for k in added if k in lo and lo[k][2] | 15 != lo[k][2]}
    got = {k for k in lo if ln[k][2] != lo[k][2]}
    if got != want or any(ln[k][2] != lo[k][2] | 15 for k in got):
        return None
    per = {}
    for k in got:
        per.setdefault(lo[k][0], []).append((lo[k][1], ln[k][2]))
    for n, edits in per.items():
        exp = json.loads(so[n])
        data = exp[NV.CODE]['$0x%08x' % eo[n][0]][NV.K_STATES]['$data']
        for pos, v in edits:
            data[pos] = v
        if json.loads(sn[n]) != exp:
            return None
    return {eo[n][0] for n in per}, got


def all_json(b):
    try:
        for _, t in sections(b)[0]:
            json.loads(t)
        return True
    except ValueError:
        return False


def kit_text(kits):
    return ('[' + ','.join('{"$0x65121749":{"$data":"0x%08x"},"$0x3eaddcd7":{"$data":"0x%08x"}}' % (i, s) for i, s in kits) + ']').encode()


def want_inventory(old, nth, rows, first):
    """The inventory section text with these clothing rows appended, rebuilt here: each of the 7 columns of inventory
    nth's table $0x9098d12e gets its value before its ']', Items $0xabb1e011 gets (row << 4) | 4 before its ']'."""
    p = old.index(b'"$0x789bdd41":')
    for _ in range(nth + 1):
        p = old.index(b'"$0xfc8f2620":', p + 1)
    t = old.index(b'"$0x9098d12e":', p)
    ins = []
    for col, vals in (('$0xb4bfeab1', [g for g, _, _ in rows]), ('$0xc5730137', None), ('$0xbe8e255c', [i for _, i, _ in rows]),
                      ('$0x12ae4287', [s for _, _, s in rows]), ('$0xe3fead7a', [1] * len(rows)),
                      ('$0x63b44f39', ['false'] * len(rows)), ('$0x9dac6294', [0] * len(rows))):
        k = old.index(b'"%s":' % col.encode(), t)
        q = old.index(b']', k)
        if vals is None:                                   # the wardrobe root's ParentGuids index: the same for every row
            inv = M._invs(old)[nth]
            root = next(r[M.K_GUID] for r in M._rows(inv, M.K_MAIN) if r[M.K_ITEM] == M.WARDROBE_ROOT and r[M.K_SLOT] == M.WARDROBE_SLOT)
            vals = [M._data(inv[M.K_PARENTS]).index(root)] * len(rows)
        ins.append((q, b','.join(str(v).encode() for v in vals)))
    k = old.index(b'"$0xabb1e011":', p)
    ins.append((old.index(b']', k), b','.join(b'%d' % (((first + j) << 4) | 4) for j in range(len(rows)))))
    for q, text in sorted(ins, reverse=True):
        old = old[:q] + (b',' if old[q - 1:q] != b'[' else b'') + text + old[q:]
    return old


def entry_span(looks, nth):
    """(start, end) of character nth's entry in the appearance section, found by its $key ($key = joaat of the ped)."""
    s = looks.index(b'{"$key":"0x%08x","$0x05d6ce7c":' % O.PEDS[nth])
    depth, i = 0, s
    while True:
        c = looks[i:i + 1]
        if c == b'"':
            i = looks.index(b'"', i + 1)
        elif c == b'{':
            depth += 1
        elif c == b'}':
            depth -= 1
            if not depth:
                return s, i + 1
        i += 1


def want_looks(old, nth, slot, kits, wear):
    """The appearance section text with slot `slot` of character nth holding `kits` and Active / Preferred = wear."""
    a, e = entry_span(old, nth)
    ent = old[a:e]
    key = b'{"$key":"0x%08x","$0xfb5bb20d":[]' % slot
    if slot is not None:
        if ent.count(key) != 1:
            return None
        ent = ent.replace(key, key[:-2] + kit_text(kits))
    if wear is not None:
        ent = re.sub(rb'"\$0x6a7e136d":\{"\$data":"0x[0-9a-f]{8}"\}', b'"$0x6a7e136d":{"$data":"0x%08x"}' % wear, ent, count=1)
        ent = re.sub(rb'"\$0x8272bc03":\{"\$data":"0x[0-9a-f]{8}"\}', b'"$0x8272bc03":{"$data":"0x%08x"}' % wear, ent, count=1)
    return old[:a] + ent + old[e:]


def set_worn(b, nth, active=None, preferred=None):
    """b with character nth's Active and / or Preferred written as these slot keys (synthetic: the state after the game
    saved, or one no save has)."""
    lt = sec(b, O.SEC_LOOKS)
    a, e = entry_span(lt, nth)
    ent = lt[a:e]
    for key, v in ((b'$0x6a7e136d', active), (b'$0x8272bc03', preferred)):
        if v is not None:
            ent = re.sub(rb'"\%s":\{"\$data":"0x[0-9a-f]{8}"\}' % key, b'"%s":{"$data":"0x%08x"}' % (key, v), ent, count=1)
    return with_sec(b, O.SEC_LOOKS, lt[:a] + ent + lt[e:])


def set_kits(b, nth, slot, kits):
    """b with slot `slot` of character nth holding `kits` (synthetic)."""
    lt = sec(b, O.SEC_LOOKS)
    a, e = entry_span(lt, nth)
    ent = lt[a:e]
    m = re.search(rb'\{"\$key":"0x%08x","\$0xfb5bb20d":(\[[^\]]*\])' % slot, ent)
    ent = ent[:m.start(1)] + kit_text(kits) + ent[m.end(1):]
    return with_sec(b, O.SEC_LOOKS, lt[:a] + ent + lt[e:])


def fresh_garment(b, n):
    """The first garments.json garment of character n (not a trial) it does not own under its wardrobe root."""
    have = {x['item'] for x in O.garments(b, n)['rows'] if x['where'] == 'wardrobe'}
    return next((x for x in O.garment_catalog(n) if x['code'] and not x['trial'] and x['item'] not in have), None)


def fresh_preset(b, n, k=0):
    """The k-th offered preset of character n that no safe slot holds yet."""
    held = {tuple(map(tuple, s['kits'])) for s in O.outfits(b, n)['slots'] if s['kind'] == 'preset'}
    return [p for p in O.preset_offer(n) if tuple(p['kits']) not in held][k]


def row_of(b, kind, n):
    return next((r for r in O.unlock_rows(*M._load(b)[:2]) if r['kind'] == kind and r['inv'] == n), None)


def load_saves():
    out = {}
    for name, (sess, f, sha) in SAVES.items():
        p = os.path.join(DATA, name)
        if not os.path.isfile(p):
            check(False, '%s: the copy is there' % name)
            continue
        b = open(p, 'rb').read()
        check(hashlib.sha256(b).hexdigest().startswith(sha), '%s: the copy of %s %s (sha256 %s)' % (name, sess, f, sha))
        out[name] = b
    return out


# =========================================================================== A. the catalog and the constants
print('A. catalog and constants', flush=True)
for name, v in (('player_lucia', O.PEDS[0]), ('player_jason', O.PEDS[1]), ('base', O.STATE_BASE), ('wardrobe', O.WARDROBE_ROOT),
                ('slotid_wardrobe', O.WARDROBE_SLOT), ('container_locker', O.LOCKER), ('slotid_locker', O.LOCKER_SLOT),
                ('slotid_tattoo', M.OUTFIT_SLOT)):
    check(M.joaat(name) == v, 'joaat(%r) = 0x%08x' % (name, v))
check(O.PEDS == M.PEDS and O.SEC_LOOKS == M.SEC_LOOKS and O.SEC_INV == M.SEC_INV and O.K_PER_CHAR == M.K_OUTFITS
      and O.K_WARD_LIST == M.K_WARD_LIST and O.K_WEAR == M.K_WARD_EXTRA and O.INVENTORY_ID == M.INVENTORY_ID,
      'the constants shared with money.py are the same values')
cat = O.catalog()
check(cat['ok'] and sum(not g.get('extra') for g in cat['garments']) == 2699, 'garments.json: 2,699 garments')
# 2026-12-04 Trial: garments_extra.json, 39 clothes game-written saves hold that garments.json lacks (27 Lucia, 12 Jason)
XG = [g for g in cat['garments'] if g.get('extra') and not g.get('ps5') and g.get('src') != 'six.mics.dev']
check(len(XG) == 39 and sum(g['character'] == 'Lucia' for g in XG) == 27 and len({g['item'] for g in cat['garments']}) == len(cat['garments']),
      'garments_extra.json: 39 more clothes (27 Lucia, 12 Jason), none twice')
XN = (27, 12)
# 0.6.5 Trial: wardrobe_ps5.json (tools/sg_wardrobe_extract.py, Save Garage 1.51.0 facts): 150 clothes the game kept on a
# PS5 that we lacked (69 Lucia, 81 Jason); never a story piece, a hideout watch or a piece that PS5 dropped. They come
# after every older piece, so no older index moves.
PSG = [g for g in cat['garments'] if g.get('ps5')]
_held = cat['story'] | cat['watch'] | cat['dropped'] | {x & 0xffffffff for x in M.STORY_GARMENTS | M.LUXURY_WATCHES}
check(len(PSG) == 150 and sum(g['character'] == 'Lucia' for g in PSG) == 69 and all(g['src'] == 'savegarage' and g['extra'] for g in PSG)
      and not {g['item'] for g in PSG} & _held and len(cat['dropped']) == 934 and len(cat['watch']) == 26
      and {x & 0xffffffff for x in M.LUXURY_WATCHES} <= cat['watch'],
      'wardrobe_ps5.json: 150 more clothes (69 Lucia, 81 Jason), none a story piece, a watch or one of the 934 a PS5 dropped')
PN = (69, 81)
# 2026-12-10 Trial: 2 more rows of garments_extra.json (src six.mics.dev; Jason's): ids that site marks as in the character's
# wardrobe, owned in real saves here; loaded last (after the PS5-kept); as the 0.6.5 rule: never a dropped or outfit-hiding
# piece, a story piece or a hideout watch
import sgx.equip as _eq  # noqa: E402
MG = [g for g in cat['garments'] if g.get('src') == 'six.mics.dev']
check([('%08x' % g['item'], g['character'], '%08x' % g['slot']) for g in MG] == [('4a19048d', 'Jason', '2d09b655'), ('4de8a2c7', 'Jason', '671df70d')] and cat['garments'][-2:] == MG
      and all(g['extra'] and not g.get('ps5') and g['saves'] >= 1 and g['item'] not in cat['dropped'] for g in MG)
      and not {g['item'] for g in MG} & (set(_eq.HIDES['lucia']) | set(_eq.HIDES['jason']) | _held),
      'garments_extra.json: 2 six.mics.dev clothes (Jason), last, none dropped, outfit-hiding, a story piece or a watch')
SN = (0, 2)
# ... and 14 Neon Tide trials (9 Lucia, 5 Jason; never seen in a save here) are among the 934 that PS5 dropped: they keep
# their index (a pick keeps its meaning) but are flagged, never offered and refused (garment_dropped)
DN = (9, 5)
check(all(M.joaat('garment_s01_' + g['code']) == g['item'] for g in cat['garments']), 'every garment item = joaat(garment_s01_<code>)')
P = [p for p in cat['presets'] if not p.get('own')]       # outfit_presets.json's (Neon Tide); the owner's own come after
check(len(P) == 56 and sum(p['nth'] == 0 for p in P) == 27 and sum(p['nth'] == 1 for p in P) == 29 and [p['i'] for p in P] == list(range(56)),
      'outfit_presets.json: 56 presets, 27 Lucia, 29 Jason')
# 2026-12-05: the owner's own outfits (engine/rims/outfits.json): Jason Police, from his save SARC0002 (Jason's label slot
# 9dc7a0b3, 8 kits), with his screenshot rims/outfits/jason_police.webp
OWN = [p for p in cat['presets'] if p.get('own')]
_jp = os.path.join(HERE, 'rims', 'outfits', 'jason_police.webp')
check(len(OWN) >= 5 and OWN[0]['i'] == 56 and OWN[0]['nth'] == 1 and OWN[0]['name'] == 'Jason Police' and len(OWN[0]['kits']) == 8
      and not OWN[0]['bodySet'] and OWN[0]['pic'] == 'jason_police' and os.path.isfile(_jp)
      and hashlib.sha256(open(_jp, 'rb').read()).hexdigest() == OWN[0]['picSha'] == O.own_pic('jason_police') and O.own_pic('nope') is None,
      'own outfits: Jason Police is outfit 56 (Jason, 8 kits), its picture there with the sha256 outfits.json names')
# 2026-12-10, the owner: "add them with these images! 3 outfits" (his PPSA01547 saves): the look of each photo, exactly
_L3 = [(57, 'Checkered Racer', 'lucia_checkered_racer', 11, '4c68467ef980fd23'), (58, "What's in the Bag?", 'lucia_whats_in_the_bag', 10, 'a44a20596f9eaf49'),
       (59, 'Black Cat', 'lucia_black_cat', 5, 'e96f01846b866428')]
check([(p['i'], p['name'], p['pic'], len(p['kits']), O.kits_fp(p['nth'], p['kits'])) for p in OWN[1:4]] == _L3 and all(p['nth'] == 0 and not p['bodySet'] for p in OWN[1:4]),
      "own outfits: Lucia's three (57-59) hold exactly the kits her saved outfits held")
# 0.8.9 Trial, the owner 2026-12-10: "add it" (a shared SG1 code): Jason's Blue Fur Mascot, the code's kits as they are, marked trial
check([(p['i'], p['name'], p['pic'], len(p['kits']), O.kits_fp(p['nth'], p['kits'])) for p in OWN[4:5]] == [(60, 'Blue Fur Mascot', 'jason_blue_fur_mascot', 8, '32bd7294e906726b')]
      and OWN[4]['nth'] == 1 and not OWN[4]['bodySet'] and OWN[4]['ownTrial'] is True and OWN[4]['note'] and not any(p['ownTrial'] for p in OWN[:4]),
      "own outfits: Jason's Blue Fur Mascot (60, from a share code) holds the code's 8 kits, a trial with its note")
check(all(hashlib.sha256(open(os.path.join(HERE, 'rims', 'outfits', p['pic'] + '.webp'), 'rb').read()).hexdigest() == p['picSha'] == O.own_pic(p['pic']) for p in OWN[1:5]),
      "own outfits: Lucia's three pictures (and the Mascot's) are there with the sha256 outfits.json names")
# 2026-12-11 (the owner: "ill be adding more things on this single outfits with codes"): tools/add_community.py puts more of
# them behind these five, so every entry of the file is checked, however many there are
import sharecodes as _sc  # noqa: E402
_RAW = json.load(open(os.path.join(HERE, 'rims', 'outfits.json'), encoding='utf-8'))
_mine = [{g['item'] for g in O.garment_catalog(n)} for n in (0, 1)]
check(len(OWN) == len(_RAW['presets']) and [p['i'] for p in OWN] == list(range(56, 56 + len(OWN))),
      'own outfits: every entry of outfits.json is offered, numbered from 56 on in the file\'s order')
for _x, _p in zip(_RAW['presets'], OWN):
    _ks, _n = [(k['item'], k['state']) for k in _x['kits']], _x['character_index']
    check(re.fullmatch('(lucia|jason)_[a-z0-9_]{1,42}', _x['id']) and _x['id'].startswith(('lucia_', 'jason_')[_n]) and 0 < len(_x['name']) <= 60
          and (_p['nth'], _p['name'], _p['kits'], _p['bodySet'], _p['ownTrial'], _p['adult'], _p['note']) == (
              _n, _x['name'], _ks, False, _x.get('trial') is True, _x.get('adult') is True, _x.get('note')) and (_x.get('note') or not _x.get('trial')),
          'own outfit %s: its id is its character\'s, and the page gets its name, kits, trial mark (with a note) and 18+ mark' % _x['id'])
    check(0 < len(_ks) <= O.KITS_MAX and len({i for i, _ in _ks}) == len(_ks) and all(i and s for i, s in _ks)
          and not [i for i, _ in _ks if i in _mine[1 - _n] and i not in _mine[_n]],
          'own outfit %s: 1 to 60 pieces, none twice, none that is the other character\'s' % _x['id'])
    if 'code' in _x:
        _r = _sc.read(_x['code'])
        check(_r['kind'] == 'outfit' and _r['nth'] == _n and _r['code'] == _x['code'] and [(int(k['item'], 16), int(k['state'], 16)) for k in _r['kits']] == _ks,
              'own outfit %s: its share code reads, and holds exactly these pieces and states' % _x['id'])
    if _p['pic'] or 'pic' in _x or 'pic_sha256' in _x:
        _b = open(os.path.join(HERE, 'rims', 'outfits', _x['id'] + '.webp'), 'rb').read()
        check(_p['pic'] == _x['pic'] == _x['id'] and hashlib.sha256(_b).hexdigest() == _x['pic_sha256'] == _p['picSha'] == O.own_pic(_x['id']) and _b[:4] == b'RIFF' and _b[8:12] == b'WEBP',
              'own outfit %s: its picture is there, with the sha256 the file names' % _x['id'])
check(len({x['id'] for x in _RAW['presets']} | {x['id'] for x in _RAW['photos']}) == len(_RAW['presets']) + len(_RAW['photos'])
      and len({(p['nth'], frozenset(i for i, _ in p['kits'])) for p in OWN}) == len(OWN), 'own outfits: no id twice (the photos\' ids too), no outfit twice')
check({f for f in os.listdir(os.path.join(HERE, 'rims', 'outfits'))} == {x['pic'] + '.webp' for x in _RAW['presets'] + _RAW['photos'] if x.get('pic')},
      'own outfits: rims/outfits holds exactly the pictures outfits.json names')
_xg = next(g for g in cat['garments'] if g.get('extra') and g.get('name'))
check(O._summary(_xg['character'] == 'Jason', [(_xg['item'], O.STATE_BASE)]) == _xg['name'],
      'an outfit holding one of the extra clothes (no group) is named, not a crash (2026-12-05 fix)')
_jps = os.path.join(DATA, 'owner_jason_police_SARC0002.dat')
if os.path.isfile(_jps):
    _jb = open(_jps, 'rb').read()
    check([x['kits'] for x in O.outfits(_jb, 1)['slots'] if x['key'] == '9dc7a0b3'] == [OWN[0]['kits']],
          "own outfits: Jason Police is kit for kit the owner's save's slot 9dc7a0b3 (states too)")
# 2026-12-06 (the owner: "this have all outfits, we can do them with photos and put the on Jason"): his PS5 photos,
# rims/outfits.json 'photos': 8 of Jason's Saved Outfits and Jason in a game outfit (the Outfits page's start picture).
# Each photo goes only on a look with exactly the kits his save held when he took it (kits_fp).
PH = cat['photos']
_pf = lambda x: os.path.join(HERE, 'rims', 'outfits', x['pic'] + '.webp')
check(len(PH) == 57 and [x['base'] for x in PH].count(True) == 1 and len([x for x in PH if x['game']]) == 49 and all(x['nth'] == 1 for x in PH)
      and all(os.path.isfile(_pf(x)) and hashlib.sha256(open(_pf(x), 'rb').read()).hexdigest() == x['picSha'] == O.own_pic(x['pic']) for x in PH)
      and O.own_pic('jason_police') == OWN[0]['picSha'] and O.own_pic('') is None and O.own_pic('jason_list_') is None,
      'photos: 57 (8 outfits + Jason in the 49 game outfits, one the start picture), each picture there with the sha256 outfits.json names (own_pic serves them)')
# The owner on the naked photo: "make only the parts for jason, only his dick, put some love on it": a pink heart over
# just that spot, no photo blurred (no 18+ list).
check(not any(x['adult'] for x in PH) and [x['name'] for x in PH if x['base']] == ['Hawaiian Shirt, Tank & Pants']
      and O.photo_info(1)['names'] == {x['pic']: x['name'] for x in PH if x['fp']} and len(O.photo_info(1)['names']) == 8 and O.photo_info(1)['names']['jason_list_dirt_bike'] == 'Dirt Bike'
      and {k: v for k, v in O.photo_info(1).items() if k not in ('game', 'names')} == {'base': {'pic': 'jason_base', 'name': 'Hawaiian Shirt, Tank & Pants'}, 'adult': sorted(p['pic'] for p in OWN if p['adult'] and p['pic'])}
      and not any(p['adult'] for p in OWN[:5])
      and O.photo_info(0)['base'] is None,
      'photos: none blurred (18+ list empty); Jason starts in Hawaiian Shirt, Tank & Pants; Lucia has none yet')
# 2026-12-07 Look book: the game's own outfits (his PS5 screenshots of Wardrobe -> Outfits, 2 to 50 of 50; 1 is the
# Saved Outfits folder), one photo each, in the game's order, each in one filter group; no fp (picked in the game)
_G = O.photo_info(1)['game']
check([g['n'] for g in _G] == list(range(2, 51)) and len({g['pic'] for g in _G}) == 49 and all(g['group'] in O.GAME_GROUPS for g in _G)
      and _G[0] == {'n': 2, 'name': 'Hawaiian Shirt, Tank & Pants', 'pic': 'jason_base', 'group': 'everyday', 'note': None, 'base': True}
      and _G[15]['name'] == 'Big Shots Workwear' and _G[15]['group'] == 'work' and _G[29] == {'n': 31, 'name': 'Stock 305 Fit', 'pic': 'jason_game_31_stock_305_fit', 'group': 'brands', 'note': 'Part of Ultimate Edition', 'base': False}
      and _G[-1]['name'] == 'Nightwear' and _G[-1]['group'] == 'home' and not any(x['fp'] for x in PH if x['game'])
      and O.photo_info(0)['game'] == [],
      'photos: 49 game outfits for Jason, numbered 2-50 as the game lists them, each in a filter group, none with a fingerprint; Lucia none')
_oj = json.load(open(os.path.join(HERE, 'rims', 'outfits.json'), encoding='utf-8'))['photos']
_hearts = {x['id']: x.get('heart') for x in _oj if x.get('heart')}
try:
    from PIL import Image as _Im
    _nu = _Im.open(os.path.join(HERE, 'rims', 'outfits', 'jason_list_nudist.webp')).convert('RGB')
    _pink = lambda p: p[0] >= 220 and 40 <= p[1] <= 130 and 110 <= p[2] <= 200
    _hx, _hy, _hw = (_hearts.get('jason_list_nudist') or [0, 0, 0])
    _px = [_nu.getpixel((_hx + dx, _hy + dy)) for dx in (-8, 0, 8) for dy in (-4, 0, 8)] if _hw else []
    _po = _Im.open(os.path.join(HERE, 'rims', 'outfits', 'jason_list_police.webp')).convert('RGB').getpixel((_hx, _hy)) if _hw else None
except ImportError:
    _px, _po = None, None
check(list(_hearts) == ['jason_list_nudist'] and 40 <= _hearts['jason_list_nudist'][2] <= 80
      and 120 <= _hearts['jason_list_nudist'][0] <= 170 and 350 <= _hearts['jason_list_nudist'][1] <= 400
      and (_px is None or (len(_px) == 9 and all(_pink(p) for p in _px) and not _pink(_po))),
      'photos: the Nudist photo has a pink heart over his crotch (only that photo, only that spot)')
_byfp = {x['fp']: x['pic'] for x in PH if x['fp']}
_named_pics = {o['name']: o['pic'] for o in cat['named'] if o['pic'] and o['src'] != 'preset'}
check(_named_pics == {'Nudist': 'jason_list_nudist', 'Police': 'jason_list_police', 'Costume Party': 'jason_list_costume_party',
                      'Officer XXX': 'jason_list_officer_xxx', 'Mascot': 'jason_list_mascot', 'SWAT': 'jason_list_swat',
                      'Dirt Bike': 'jason_list_dirt_bike', 'Football': 'jason_list_football'}
      and all(o['nth'] == 1 for o in cat['named'] if o['pic'] and o['src'] != 'preset'),
      "photos: Jason's 8 named outfits in the game list carry their photo (Lucia's same-named ones do not: other garments)")
_looks = [x for x in cat['presets'] + cat['named'] if x['pic'] in _byfp.values()]
check(all(_byfp.get(O.kits_fp(x['nth'], x['kits'])) == x['pic'] for x in _looks)
      and sorted(p['i'] for p in cat['presets'] if p['pic'] in _byfp.values()) == list(range(48, 56))
      and sorted({x['pic'] for x in cat['presets'] + cat['named'] if x['nth'] == 0 and x['pic']}) == sorted(p['pic'] for p in OWN if p['nth'] == 0 and p['pic']),
      'photos: every look showing one has exactly the photographed kits (Jason presets 48-55 too); Lucia: only her own outfits have one')
_k = OWN[0]['kits']
check(O.kits_fp(1, _k) == O.kits_fp(1, list(reversed(_k))) and O.kits_fp(0, _k) != O.kits_fp(1, _k)
      and O.kits_fp(1, _k[:-1]) != O.kits_fp(1, _k) and O.kits_fp(1, [(_k[0][0], _k[0][1] ^ 1)] + _k[1:]) != O.kits_fp(1, _k),
      'kits_fp: the same look in any order is one fingerprint; another character, a garment less or another state is not')
_jls = os.path.join(DATA, 'owner_jason_list_SARC0004.dat')
if os.path.isfile(_jls):
    _lb = open(_jls, 'rb').read()
    _ents, _secs, *_ = M._load(_lb)
    _e = O._outfit_entries(_secs[M._sec(_ents, O.SEC_LOOKS)])[1]
    _at = {'%08x' % x['key']: x['kits'] for x in _e['slots']}
    _raw = json.load(open(os.path.join(HERE, 'rims', 'outfits.json'), encoding='utf-8'))['photos']
    check(all(O.kits_fp(1, _at[r['slot']]) == r['fp'] for r in _raw if not r.get('base') and not r.get('game'))
          and {s['name'] for s in O.named_state(_e, 1)['slots'] if s['state'] == 'outfit' and not s['hidden'] and s['name'] != 'Outfit'}
          == {r['name'] for r in _raw if not r.get('base') and not r.get('game')},
          "photos: each is kit for kit the slot of the owner's save (20261206-114153 SARC0004) his screenshots show, the same 8 shown outfits")
    _L = O.outfit_list(_lb, 1)
    check(_L['photos'] == O.photo_info(1) and {x['name']: x['pic'] for x in _L['named']['items'] if x['pic'] and x['src'] != 'preset'} == _named_pics
          and all(x['have'] for x in _L['named']['items'] if x['pic'] and x['src'] != 'preset'),
          'outfit_list: the page gets the photo info and each listed outfit its photo (all 8 are in this save\'s list)')
# a damaged photos row is left out; the good ones stay
import tempfile
_td = tempfile.mkdtemp()
os.makedirs(os.path.join(_td, 'rims'))
_good = {'character_index': 1, 'name': 'X', 'fp': '0123456789abcdef', 'pic': 'x_ok', 'pic_sha256': '0' * 64}
_rows = [_good, dict(_good, pic='../x'), dict(_good, pic_sha256='zz'), dict(_good, fp=None), dict(_good, base=True),
         dict(_good, character_index=2), dict(_good, name=' '), {'pic': 'x'}, 'x',
         dict(_good, fp=None, base=True, pic='x_base', name='B')]
json.dump({'presets': [], 'photos': _rows}, open(os.path.join(_td, 'rims', 'outfits.json'), 'w'))
_ed = O._engine_dir
O._engine_dir = lambda: _td
try:
    _op = O.own_photos()
finally:
    O._engine_dir = _ed
check([(x['pic'], x['base']) for x in _op] == [('x_ok', False), ('x_base', True)],
      'own_photos: a row with a bad name, sha, fingerprint, character or shape is left out; the good ones stay')
check(all(0 < len(p['kits']) <= O.KITS_MAX for p in P) and max(len(p['kits']) for p in P) == 56, 'every preset 1..60 kits (most 56)')
check({p['i'] for p in P if len(p['kits']) > 12} == set(O.BODY_SETS), 'the body sets are exactly the presets over 12 kits: 0 2 4 27 29 31')
BASE = {n: len(M.unlocks()['wardrobe'][str(n)]) for n in (0, 1)}
for n in (0, 1):
    gc, base = O.garment_catalog(n), M.unlocks()['wardrobe'][str(n)]
    check([(g['item'], g['slot']) for g in gc[:len(base)]] == [(i & 0xffffffff, s & 0xffffffff) for i, s in base]
          and [g['i'] for g in gc] == list(range(len(gc))), '%s: the catalog starts with unlocks.json in its order' % O.WHO[n])
    extra = gc[len(base):]
    check(len(extra) == (17, 10)[n] + XN[n] + PN[n] + SN[n] and all(g['src'] == 'neon' and g['slot'] == cat['by_item'][g['item']]['slot'] for g in extra)
          and all(cat['by_item'][g['item']].get('ps5') for g in extra[len(extra) - SN[n] - PN[n]:len(extra) - SN[n]])
          and all(cat['by_item'][g['item']].get('src') == 'six.mics.dev' for g in extra[len(extra) - SN[n]:]),
          '%s: then the %d garments.json garments unlocks.json lacks, the %d extras, the %d PS5-kept clothes and the %d six.mics.dev ones (last)' % (O.WHO[n], (17, 10)[n], XN[n], PN[n], SN[n]))
    _dr = [g for g in gc if g['dropped']]
    check(len(_dr) == DN[n] and all(g['src'] == 'neon' and g['trial'] and g['item'] not in O.SEEN_EXTRAS and not cat['by_item'][g['item']].get('extra') for g in _dr)
          and all(refused('garment_dropped', O.items_for, n, [g['i']]) for g in _dr) and O.items_for(n, [0]) == [gc[0]['item']],
          '%s: the %d Neon Tide trials a PS5 dropped are flagged and refused (garment_dropped)' % (O.WHO[n], DN[n]))
    # 2026-12-10: 71 and 92 before the Mud Club merch stall garments (Thrillbillies; 23 of Lucia's and 20 of Jason's are
    # in the catalog) became story pieces (money.STORY_GARMENTS, Save Garage 1.52.0; a softlock Whiteshark reported)
    check(sum(g['story'] for g in gc) == (94, 112)[n] and sum(g['watch'] for g in gc) == (10, 8)[n]
          and all(g['story'] == ((g['item'] in M.STORY_GARMENTS) or g['item'] in cat['story']) for g in gc),
          '%s: %d story pieces and %d watches flagged (select-all leaves them out)' % (O.WHO[n], (94, 112)[n], (10, 8)[n]))
    check(all(g['trial'] for g in extra if cat['by_item'][g['item']].get('extra')), '%s: every extra is a trial' % O.WHO[n])
    check(len({g['item'] for g in gc}) == len(gc), '%s: no garment twice' % O.WHO[n])
    check(sum(g['trial'] for g in gc) == (15, 7)[n] + XN[n] + PN[n] + SN[n], '%s: %d trial garments (never seen in a save here) + %d extras + %d PS5-kept + %d six.mics.dev' % (O.WHO[n], (15, 7)[n], XN[n], PN[n], SN[n]))
    off = O.preset_offer(n)
    # 2026-12-12: the own ones grow with tools/add_community.py (Lucia 3 and Jason 2 until the owner's skull mask look,
    # Lucia's fourth): the game's own presets stay 24 and 26, every own one of outfits.json comes on top
    _own_n = sum(1 for p in OWN if p['nth'] == n)
    check(len(off) == (24, 26)[n] + _own_n and all(p['nth'] == n and not p['bodySet'] for p in off)
          and len(O.preset_offer(n, body_sets=True)) == (27, 29)[n] + _own_n and _own_n >= (3, 2)[n],
          '%s: %d presets offered (%d of the game + %d own ones), 3 more with body sets' % (O.WHO[n], (24, 26)[n] + _own_n, (24, 26)[n], _own_n))
check(len(O.SLOT_KEYS) == 31 and list(O.SLOT_KEYS) == sorted(O.SLOT_KEYS) and set(O.PRESET_SLOTS) <= set(O.SLOT_KEYS)
      and not set(O.PRESET_SLOTS) & O.LABEL_SLOTS and O.MAIN_SLOT not in O.PRESET_SLOTS and len(set(O.PRESET_SLOTS)) == 6
      and O.PRESET_SLOTS == (0x13cbed55, 0x2750d0b2, 0xa714bf1a, 0x548503aa, 0x85cfe63f, 0xd7dcbfc1),
      'slots: 31 in save order; the 6 safe slots are no label slot and not the main slot; they fill whole-set slots first '
      '(13cbed55 2750d0b2 a714bf1a), then activity slots (548503aa 85cfe63f d7dcbfc1)')
check(O.SET_SLOTS + O.ACTIVITY_SLOTS == O.PRESET_SLOTS and O.SLOT_KINDS == ('set', 'activity')
      and [O.SLOT_KIND[k] for k in O.PRESET_SLOTS] == ['set'] * 3 + ['activity'] * 3
      and O.NEVER_FILLED == {0: frozenset((0x85cfe63f, 0xd7dcbfc1)), 1: frozenset()} and O.KINDS == ('presets', 'outfitwear', 'garments', 'named') and M.OUTFIT_KINDS == O.KINDS,
      'slot kinds: set / activity; NEVER_FILLED Lucia 85cfe63f d7dcbfc1; the module\'s row kinds presets, outfitwear, garments, named (0.6.5)')

saves = load_saves()

# =========================================================================== B. every copy
print('B. every copy: read, add, add again, undo', flush=True)
for name, b in saves.items():
    ents, secs, gaps, head, tail = M._load(b)
    again = M._rebuild(head, ents, list(secs), gaps, tail)
    if name in MISPADDED:
        check(not game_end(b) and game_end(again) and again[:json_end(again)] == b[:json_end(b)],
              '%s: round trip: the same JSON, then the game\'s zero bytes (it had %d)' % (name, len(b) - json_end(b)))
        base = again
    else:
        check(again == b and game_end(b), '%s: round trip gives the same bytes; the end is as the game writes it' % name)
        base = b
    check(all_json(b), '%s: every section is JSON' % name)
    r = O.read(b)
    inv_txt, look_txt = sec(b, O.SEC_INV), sec(b, O.SEC_LOOKS)
    for n in (0, 1):
        who = '%s %s' % (name, O.WHO[n])
        g, o = r[n]['garments'], r[n]['outfits']
        inv = M._invs(inv_txt)[n]
        root = M._wardrobe_root(inv)
        check(g['ok'] and len(g['rows']) == len(M._data(inv[M.K_WARD_LIST][M.K_GUID])) and g['owned'] == len(M._wardrobe_owned(inv, root))
              and g['items'] == len(M._data(inv[M.K_ITEMS])), '%s: garments read (%d rows, %d owned = money._wardrobe_owned)' % (who, len(g['rows']), g['owned']))
        wl, base_wl = O.wardrobe_list(b, n), M.wardrobe_list(b, n)
        # 2026-12-10: a row may also carry 'locked' (a Mud Club stall piece not owned, before Thrillbillies): then the
        # same in both lists, and no other key
        check(len(wl) == len(O.garment_catalog(n)) and all({k: x[k] for k in ('i', 'cat', 'label', 'owned', 'game') + (('locked',) if 'locked' in x else ())} == y for x, y in zip(wl, base_wl))
              and sum(x['owned'] for x in wl) == g['catalogOwned'], '%s: wardrobe_list = money.wardrobe_list + names + the extras' % who)
        jent = next(x for x in json.loads(look_txt)[O.CODE]['$0x9653b39d'][O.K_PER_CHAR] if int(x['$key'], 16) == O.PEDS[n])
        check(o['ok'] and [s['key'] for s in o['slots']] == [x['$key'][2:] for x in jent[O.K_SAVED]]
              and [s['pieces'] for s in o['slots']] == [len(x[O.K_KITS]) for x in jent[O.K_SAVED]]
              and o['active'] == jent[O.K_ACTIVE]['$data'][2:] and o['preferred'] == jent[O.K_PREF]['$data'][2:],
              '%s: outfits read by $key (31 slots, Active %s, Preferred %s, %d free)' % (who, o['active'], o['preferred'], o['room']))
        free = {s['key'] for s in o['slots'] if s['free']}
        check(o['next'] == ['%08x' % k for k in O.PRESET_SLOTS if '%08x' % k in free] and o['room'] == len(free)
              and o['roomByKind'] == {kd: sum(O.SLOT_KIND[int(k, 16)] == kd for k in free) for kd in O.SLOT_KINDS},
              '%s: the free safe slots in fill order %s' % (who, ' '.join(o['next']) or '-'))
        lst = O.outfit_list(b, n)
        check(lst['room'] == o['room'] and len(lst['items']) == len(O.preset_offer(n)) and [f['slot'] for f in lst['free']] == o['next'],
              '%s: outfit_list room %d' % (who, lst['room']))
        if not o['room']:
            continue
        # one garment (the first garments.json garment of this character it lacks, not a trial) and one preset, worn
        gar, pre = fresh_garment(b, n), fresh_preset(b, n)
        slot = o['next'][0]
        seed(1000 + n)
        try:
            nb, rec = O.apply(b, n, garments=[gar['item']], presets=[pre['i']], wear=pre['i'])
        except M.SaveError as e:
            check(False, '%s: apply (%s)' % (who, e))
            continue
        rows = rec['garments']['rows']
        check(len(rows) == 1 and rows[0][1:] == [gar['item'], gar['slot']] and rec['outfits']['put'][0]['slot'] == slot
              and rec['outfits']['wear']['slot'] == slot, '%s: 1 garment %s, preset #%d into %s, worn' % (who, gar['code'], pre['i'], slot))
        check(only_changed(base, nb, {O.SEC_INV, O.SEC_LOOKS}), '%s: no other section changed' % who)
        check(all_json(nb) and game_end(nb), '%s: every section is JSON; the end is as the game writes it' % who)
        first = len(g['rows'])
        check(sec(nb, O.SEC_INV) == want_inventory(inv_txt, n, rows, first), '%s: inventory = old + exactly the 7 values and 1 Items entry' % who)
        check(sec(nb, O.SEC_LOOKS) == want_looks(look_txt, n, int(slot, 16), pre['kits'], int(slot, 16)),
              '%s: appearance = old + exactly 1 IncludedKits array, Active and Preferred' % who)
        lo, ln = sec(b, O.SEC_LOOKS), sec(nb, O.SEC_LOOKS)
        ao, an = entry_span(lo, 1 - n), entry_span(ln, 1 - n)
        check(lo[slice(*ao)] == ln[slice(*an)] and M._invs(inv_txt)[1 - n] == M._invs(sec(nb, O.SEC_INV))[1 - n],
              '%s: the other character is untouched' % who)
        r2 = O.read(nb)
        g2, o2 = r2[n]['garments'], r2[n]['outfits']
        s2 = next(s for s in o2['slots'] if s['key'] == slot)
        check(len(g2['rows']) == first + 1 and g2['items'] == g['items'] + 1 and g2['owned'] == g['owned'] + 1
              and o2['filled'] == o['filled'] + 1 and o2['room'] == o['room'] - 1 and s2['preset'] == pre['i']
              and o2['active'] == o2['preferred'] == slot, '%s: counts: rows +1, Items +1, owned +1, filled +1, room -1' % who)
        try:
            M.scan(nb)
            M._verify_unlocks(inv_txt, sec(nb, O.SEC_INV))
            ok = True
        except Exception as e:
            ok = False
        check(ok, '%s: money.scan reads it; money._verify_unlocks passes' % who)
        nb2, rec2 = O.apply(nb, n, garments=[gar['item']], presets=[pre['i']], wear=pre['i'])
        check(nb2 == nb and not rec2['log'] and not rec2['garments']['rows'] and not rec2['outfits']['put'],
              '%s: adding the same again changes nothing' % who)
        back = O.undo(nb, rec)
        check(back == base, '%s: undo gives the original bytes back%s' % (who, ' (with the game\'s padding)' if base is not b else ''))

# =========================================================================== C. the vectors of the plan and the research
print('C. vectors', flush=True)
b2, b3, b4, b5 = saves['save02.dat'], saves['save03.dat'], saves['save04.dat'], saves['save05.dat']
seed(32)
nb, rec = O.apply(b2, 1, presets=[32], wear=32)
lo, ln = sec(b2, O.SEC_LOOKS), sec(nb, O.SEC_LOOKS)
check(rec['outfits']['put'] == [{'slot': '13cbed55', 'preset': 32, 'kits': [[2028333606, 506398772], [3990427894, 1155669136], [4162647822, 1155669136]]}]
      and rec['outfits']['wear'] == {'slot': '13cbed55', 'active': '9d26590d', 'preferred': '9d26590d'},
      'P8 (save02 = owner SARC0005): Jason + #32 T-shirt and track shorts -> 13cbed55, worn')
check(only_changed(b2, nb, {O.SEC_LOOKS}) and len(ln) - len(lo) == len(kit_text(P[32]['kits'])) - 2 and game_end(nb),
      'P8: only PlayerAppearance changes (1 kits array + 2 values, %+d bytes); the end as the game writes it' % (len(ln) - len(lo)))
check(len(nb) == 2309936 and hashlib.sha256(nb).hexdigest().startswith('664481caccb59ace') and len(ln) == 51780,
      'P8: the result is 2,309,936 bytes, sha256 664481caccb59ace... (no random part: the same on every run)')
check(O.undo(nb, rec) == b2, 'P8: undo gives the original back')
P8, P8_REC = nb, rec
nb, rec = O.wear_main(nb, 1)
o = O.outfits(nb, 1)
check(o['active'] == o['preferred'] == '9d26590d' and next(s for s in o['slots'] if s['key'] == '13cbed55')['preset'] == 32,
      'P8: "Wear the main outfit again" sets Active = Preferred = 9d26590d, the preset stays in its slot')
seed(2)                                  # P8b (optional): one Neon Tide garment on a save with locker rows
cap = next(g for g in O.garment_catalog(0) if g['code'] == 'hatcapcasual_fr1_004_002')
nb, rec = O.apply(b3, 0, garments=[cap['item']])
g3 = O.garments(nb, 0)
check(cap['src'] == 'neon' and not cap['trial'] and only_changed(b3, nb, {O.SEC_INV}) and len(nb) == 2113696
      and [x['where'] for x in g3['rows'][-4:]] == ['locker'] * 3 + ['wardrobe'] and g3['items'] == 4440 and O.undo(nb, rec) == b3,
      'P8b (save03 = owner memory.dat): Lucia + Cap hatcapcasual_fr1_004_002 = row 1000 after her 3 locker rows, Items 4,440; undo exact')
for n, slot, room in ((0, 'a714bf1a', 3), (1, 'a714bf1a', 1)):
    o = O.outfits(b3, n)
    pre = fresh_preset(b3, n)
    nb, rec = O.apply(b3, n, presets=[pre['i']])
    check(o['room'] == room and rec['outfits']['put'][0]['slot'] == slot and rec['outfits']['wear'] is None and O.undo(nb, rec) == b3,
          'save03 (owner memory.dat): %s has %d free, the preset goes to %s (a whole-set slot first; Lucia\'s 85cfe63f is a '
          'slot the game never fills for her), not worn; undo exact' % (O.WHO[n], room, slot))
hat = next(g for g in cat['garments'] if g['code'] == 'hatsun_fr1_000_002')
check((hat['item'], hat['slot']) == (0xbd5cd82e, 0xa037e99f) and M.joaat('slotid_wardrobe_headwear_02') == hat['slot'], 'Sun hat item 0xbd5cd82e, slot joaat(slotid_wardrobe_headwear_02)')
seed(5)
nb, rec = O.apply(b5, 0, garments=[hat['item']], presets=[5], wear=5)
gl = len(str(rec['garments']['rows'][0][0]))           # a 19-digit guid here, as in the research run
check(gl == 19 and len(sec(b5, O.SEC_INV)) == 394552 and len(sec(nb, O.SEC_INV)) == 394611 and len(sec(b5, O.SEC_LOOKS)) == 52889
      and len(sec(nb, O.SEC_LOOKS)) == 53116 and len(b5) == 1712256 and len(nb) == 1712544,
      'research vector (save05): Lucia + Sun hat + #5 Workout: inventory 394,552 -> 394,611, appearance 52,889 -> 53,116, file 1,712,256 -> 1,712,544')
check(rec['outfits']['put'][0]['slot'] == '13cbed55' and rec['garments']['rows'][0][1:] == [0xbd5cd82e, 0xa037e99f]
      and json.loads(sec(nb, O.SEC_INV))[O.CODE]['$0xd3f59a5e']['$0x789bdd41'][0][M.K_ITEMS]['$data'][-1] == (74 << 4) | 4,
      'research vector: the hat is clothing row 74, Items gets 1188 = (74 << 4) | 4, Workout goes to 13cbed55')
check(O.undo(nb, rec) == b5, 'research vector: undo returns sha256 e24bc373...')
# all 56 presets are outfits a game-written save holds (they were cloned from save04's slots)
o4 = {n: O.outfits(b4, n) for n in (0, 1)}
check(all(any(s['kits'] == p['kits'] for s in o4[p['nth']]['slots']) for p in P), 'save04 (owner SARC0004): every one of the 56 presets is a slot of it, kit for kit')
# NinjaSaves' paid "unlock" (save05 -> save06, same account): only clothing rows under the wardrobe root, unworn
g5, g6 = O.garments(b5, 0), O.garments(saves['save06.dat'], 0)
k5 = {x['guid']: x for x in g5['rows']}
new = [x for x in g6['rows'] if x['guid'] not in k5]
kept = {x['guid']: x for x in g6['rows'] if x['guid'] in k5}
check(len(kept) == len(k5) and all((kept[g]['item'], kept[g]['where']) == (k5[g]['item'], k5[g]['where']) for g in k5)
      and len(new) == 356 and all(x['where'] == 'wardrobe' and x['qty'] == 1 and not x['worn'] and x['state'] == O.STATE_BASE for x in new),
      'save05 -> save06 (NinjaSaves unlock): Lucia keeps her 74 rows and gets 356 more, all under the wardrobe root, '
      'quantity 1, unworn, state base: unlocked = owned')
check([x['where'] for x in g6['rows']] == ['wardrobe'] * 428 + ['locker'] * 2 and [x['where'] for x in g5['rows']] == ['wardrobe'] * 72 + ['locker'] * 2,
      'save06: the 2 locker rows come after every wardrobe row again (rows 72-73 before the unlock, 428-429 after)')
# Preferred on a label slot (save09): wear and undo; wear_main changes nothing on the save as the game wrote it (finding
# 6), and after a wear it puts the label slot back from the record, or the main outfit without one; each undo is exact
b9 = saves['save09.dat']
for n, lab in ((0, 'fd375f91'), (1, 'e251a9c6')):
    o = O.outfits(b9, n)
    pre = fresh_preset(b9, n)
    nb, rec = O.apply(b9, n, presets=[pre['i']], wear=pre['i'])
    check(o['preferred'] == o['active'] == lab and rec['outfits']['wear']['preferred'] == lab and O.undo(nb, rec) == b9,
          'save09 %s: Preferred %s (a label slot); after wear and undo it is %s again' % (O.WHO[n], lab, lab))
    nb0, rec0 = O.wear_main(b9, n)
    check(nb0 == b9 and not rec0['log'] and rec0['outfits']['wear'] is None,
          'save09 %s: wear_main on the save as the game wrote it changes nothing (%s stays worn)' % (O.WHO[n], lab))
    nb1, rec1 = O.wear_main(nb, n, rec)
    o1 = O.outfits(nb1, n)
    check(o1['active'] == o1['preferred'] == lab and next(s for s in o1['slots'] if s['key'] == rec['outfits']['put'][0]['slot'])['preset'] == pre['i']
          and only_changed(nb, nb1, {O.SEC_LOOKS}) and O.undo(nb1, rec1) == nb,
          'save09 %s: after a wear, wear_main with its record puts %s back (the preset stays in its slot); undo exact' % (O.WHO[n], lab))
    nb2, rec2 = O.wear_main(nb, n)
    o2 = O.outfits(nb2, n)
    check(o2['active'] == o2['preferred'] == MAIN and O.undo(nb2, rec2) == nb,
          'save09 %s: without the record wear_main wears the main outfit; undo exact' % O.WHO[n])

# =========================================================================== D. counts, limits and refusals
print('D. limits and refusals', flush=True)
b1, b7, b10 = saves['save01.dat'], saves['save07.dat'], saves['save10.dat']
check(refused('no_outfit_slot', O.apply, b7, 1, presets=[O.preset_offer(1)[0]['i']]), 'save07 Jason: no free safe slot -> no_outfit_slot')
check(O.outfit_list(b7, 1)['room'] == 0 and next(r for r in O.unlock_rows(*M._load(b7)[:2]) if r['kind'] == 'presets' and r['inv'] == 1)['free'] == 0,
      'save07 Jason: room 0; its presets row has max = value')
for n in (0, 1):                         # fill every free safe slot, then one more
    o = O.outfits(b10, n)
    off = [p['i'] for p in O.preset_offer(n)]
    nb, rec = O.apply(b10, n, presets=off[:o['room']])
    o2 = O.outfits(nb, n)
    check(o['room'] == 6 and o2['room'] == 0 and o2['filled'] == o['filled'] + 6
          and [x['slot'] for x in rec['outfits']['put']] == ['13cbed55', '2750d0b2', 'a714bf1a', '548503aa', '85cfe63f', 'd7dcbfc1'],
          'save10 %s: 6 presets fill the 6 safe slots in fill order (the 3 whole-set slots, then the 3 activity slots)' % O.WHO[n])
    check(refused('no_outfit_slot', O.apply, nb, n, presets=[off[6]]) and refused('no_outfit_slot', O.apply, b10, n, presets=off[:7]),
          'save10 %s: a 7th preset -> no_outfit_slot (also in one go, and then nothing is written)' % O.WHO[n])
    check(O.undo(nb, rec) == b10, 'save10 %s: undo of the 6 gives the original back' % O.WHO[n])
other = next(p['i'] for p in P if p['nth'] == 1)
check(refused('not_in_catalog', O.apply, b10, 0, presets=[other]), 'a preset of the other character -> not_in_catalog')
check(refused('not_in_catalog', O.apply, b10, 0, presets=[999]) and refused('not_in_catalog', O.apply, b10, 0, presets=[0]),
      'an unknown preset, a body set (#0 Naked) without body_sets -> not_in_catalog')
nb, rec = O.apply(b10, 0, presets=[0], body_sets=True)
check(rec['outfits']['put'][0]['slot'] == '13cbed55' and len(rec['outfits']['put'][0]['kits']) == 48, 'with body_sets the 48-kit body set #0 goes in')
check(refused('not_in_catalog', O.apply, b10, 0, presets=[5], wear=6) and refused('not_in_catalog', O.apply, b10, 0, wear=5),
      'wear of something not picked -> not_in_catalog')
check(all(refused('not_in_catalog', O.apply, b10, 0, presets=p, wear=w) for p, w in (([1], True), ([5], 5.0), ([5.0], None), ([5, True], None), (5, None))),
      'a bool or float wear or pick, or picks that are no list -> not_in_catalog (wear=True used to wear preset #1)')
gc0 = O.garment_catalog(0)
check(O.items_for(0, [0, len(gc0) - 1]) == [gc0[0]['item'], gc0[-1]['item']] and refused('not_in_catalog', O.items_for, 0, [len(gc0)])
      and refused('not_in_catalog', O.items_for, 0, [True]), 'items_for: page indexes -> items; an unknown index -> not_in_catalog')
jason_only = next(g['item'] for g in O.garment_catalog(1) if g['item'] not in {x['item'] for x in O.garment_catalog(0)})
check(refused('not_in_catalog', O.apply, b10, 0, garments=[jason_only]) and refused('not_in_catalog', O.apply, b10, 0, garments=[0x12345678]),
      'a garment of the other character, an unknown item -> not_in_catalog')
items = O.garments(b10, 0)['items']
gar = [x['item'] for x in O.garment_catalog(0) if x['code'] and not x['trial']][:3]
check(refused('items_limit', O.apply, b10, 0, garments=gar, items_max=items + 2), 'items_max: 3 garments where 2 fit -> items_limit')
nb, rec = O.apply(b10, 0, garments=gar, items_max=items + 3)
check(len(rec['garments']['rows']) == 3 and O.garments(nb, 0)['items'] == items + 3, 'items_max: 3 garments where 3 fit are added')
owned = next(x['item'] for x in O.garments(b1, 0)['rows'])
nb, rec = O.apply(b1, 0, garments=[owned])
check(nb == b1 and not rec['garments']['rows'], 'save01 (every garment owned): an owned garment adds nothing')
# a preset over 60 kits never gets in (Neon Tide OUTFIT_MAX)
saved = list(cat['presets'])
_big = max(p['i'] for p in saved) + 1          # the next free number (61 while there were five own ones; 2026-12-12 more)
cat['presets'].append({'i': _big, 'nth': 0, 'name': 'Too big', 'detail': None, 'summary': None, 'kits': [(1, 2)] * 61, 'bodySet': False})
check(refused('not_in_catalog', O.apply, b10, 0, presets=[_big]), 'a 61-kit preset -> not_in_catalog')
cat['presets'][:] = saved
O._CAT.clear()
check(O.catalog()['ok'] and len(O.catalog()['presets']) == 56 + len(OWN) and sum(1 for p in O.catalog()['presets'] if p.get('own')) == len(OWN) >= 5,
      'the catalog loads again (56 + the %d own ones)' % len(OWN))
cat = O.catalog()
# layout guards
lt = sec(b10, O.SEC_LOOKS)
a, e = entry_span(lt, 0)
bad = lt[:a] + lt[a:e].replace(b'"0x13cbed55"', b'"0x13CBED55"', 1) + lt[e:]
bb = with_sec(b10, O.SEC_LOOKS, bad)
check(not O.outfits(bb, 0)['ok'] and O.outfits(bb, 1)['ok'] and refused('layout_changed', O.apply, bb, 0, presets=[5]),
      'a slot key in upper case: Lucia refused (layout_changed), Jason still read')
it = sec(b10, O.SEC_INV)
p = it.index(b'"$0x9098d12e":')
q = it.index(b'"$0x63b44f39":', p)
bad = it[:q] + b'"$0x63b44f3a":' + it[q + 14:]          # Lucia's worn-flag column renamed
bb = with_sec(b10, O.SEC_INV, bad)
check(not O.garments(bb, 0)['ok'] and refused('layout_changed', O.apply, bb, 0, garments=gar[:1]), 'a clothing column renamed -> layout_changed')
# stale undo
seed(9)
nb, rec = O.apply(b10, 0, garments=gar[:1], presets=[5], wear=5)
lt = sec(nb, O.SEC_LOOKS)
k = '%08x' % P[5]['kits'][0][0]
bb = with_sec(nb, O.SEC_LOOKS, lt.replace(b'"0x%s"' % k.encode(), b'"0x%08x"' % (P[5]['kits'][0][0] ^ 1), 1))
check(refused('stale_item', O.undo, bb, rec), 'undo after the slot changed -> stale_item, nothing written')
it = sec(nb, O.SEC_INV)
p = it.index(b'"$0x9098d12e":', M._main(it, 0))
q = it.index(b']', it.index(b'"$0x63b44f39":', p))
bb = with_sec(nb, O.SEC_INV, it[:q - 5] + b'true' + it[q:])
check(refused('stale_item', O.undo, bb, rec), 'undo after the garment was worn -> stale_item')
lt = sec(nb, O.SEC_LOOKS)
a, e = entry_span(lt, 0)
bb = with_sec(nb, O.SEC_LOOKS, lt[:a] + lt[a:e].replace(b'"$0x6a7e136d":{"$data":"0x13cbed55"}', b'"$0x6a7e136d":{"$data":"0x9d26590d"}') + lt[e:])
check(refused('stale_item', O.undo, bb, rec), 'undo after Active changed -> stale_item')

# =========================================================================== E. undo of rows that are no longer last
print('E. undo in another order; money._add_wardrobe equivalence', flush=True)
seed(11)
b_a, rec_a = O.apply(b10, 0, garments=gar[:2])
b_ab, rec_b = O.apply(b_a, 0, garments=gar[2:3] + [x['item'] for x in O.garment_catalog(0) if x['trial']][:1])
inv_ab = json.loads(sec(b_ab, O.SEC_INV))[O.CODE]['$0xd3f59a5e']['$0x789bdd41'][0]
b_b = O.undo(b_ab, rec_a)                  # the first two rows go although two others came after them
g_b = O.garments(b_b, 0)
inv_b = json.loads(sec(b_b, O.SEC_INV))[O.CODE]['$0xd3f59a5e']['$0x789bdd41'][0]
reg4 = [v >> 4 for v in M._data(inv_b[M.K_ITEMS]) if v & 15 == 4]
check(len(rec_a['garments']['rows']) == 2 and len(rec_b['garments']['rows']) == 2
      and [x['guid'] for x in g_b['rows'][11:]] == [r[0] for r in rec_b['garments']['rows']] and reg4 == list(range(13))
      and len(M._data(inv_b[M.K_ITEMS])) == len(M._data(inv_ab[M.K_ITEMS])) - 2,
      'undo of the first add: its 2 rows go, the 2 later rows move up and Items stays rows 0..n-1')
check(only_changed(b10, b_b, {O.SEC_INV}) and all_json(b_b) and game_end(b_b), 'that undo: only the inventory changed, JSON, the game\'s end')
check(O.undo(b_b, rec_b) == b10, 'then undo of the second add gives the original bytes')
check(refused('stale_item', O.undo, b_b, rec_a), 'undo of the same record twice -> stale_item (nothing dropped)')
# our garment rows = money._add_wardrobe's, byte for byte (same seeded guids)
have10 = {x['item'] for x in O.garments(b10, 1)['rows']}
pick = [k for k, x in enumerate(O.garment_catalog(1)) if x['src'] == 'save' and x['item'] not in have10][100:104]
items_ = [O.garment_catalog(1)[k]['item'] for k in pick]
txt = sec(b10, O.SEC_INV)
seed(77)
ours, _ = O._add_garments(txt, 1, list(reversed(items_)), M._used_guids(M._invs(txt)))
seed(77)
theirs, n_ = M._add_wardrobe(txt, 1, frozenset(pick), M._used_guids(M._invs(txt)))
check(n_ == 4 and ours == theirs, '_add_garments writes the rows money._add_wardrobe writes, byte for byte (4 pieces)')

# the vest garment: its armour flag follows, as money.patch keeps it (money._apply_character), and goes back on undo.
# save10's Lucia owns no vest and is bare (0/0); her vest part is made x/150 here so that the rule has something to do.
ents, secs, gaps, head, tail = M._load(b10)
i_l = M._sec(ents, O.SEC_LOOKS)
st = M._armour(secs[i_l])[0]
secs[i_l] = M._splice(secs[i_l], [st['max_span'] + (b'150.000000',)])
bv = M._rebuild(head, ents, secs, gaps, tail)
st = M._armour(sec(bv, O.SEC_LOOKS))[0]
check(st['max'] == 150 and not st['cached'] and not M._vest_owned(sec(bv, O.SEC_INV))[0] and M.VEST[0] in {g['item'] for g in O.garment_catalog(0)},
      'vest case set up: Lucia armoured (0/150), no vest garment, flag off')
seed(150)
nb, rec = O.apply(bv, 0, garments=[M.VEST[0]])
lo, ln = sec(bv, O.SEC_LOOKS), sec(nb, O.SEC_LOOKS)
st2 = M._armour(ln)
check(rec['vest'] and st2[0]['cached'] and st2[1] == M._armour(lo)[1] and len(ln) == len(lo) - 1 and only_changed(bv, nb, {O.SEC_INV, O.SEC_LOOKS}),
      'adding the vest raises only Lucia\'s bCachedArmourValues (false -> true)')
check(O.undo(nb, rec) == bv, 'undo takes the vest row away and puts the flag back: the original bytes')

# =========================================================================== F. the plan's scan rows and change shapes
print('F. scan rows and patch changes', flush=True)
ents, secs, gaps, head, tail = M._load(b2)
rows = O.unlock_rows(ents, secs)
pr = next(r for r in rows if r['kind'] == 'presets' and r['inv'] == 1)
wr = next(r for r in rows if r['kind'] == 'outfitwear' and r['inv'] == 1)
check(pr['free'] == 1 and pr['max'] == pr['value'] + 1 and wr['value'] == 0, 'save02 Jason rows: presets %d of %d (1 free), outfitwear 0' % (pr['value'], pr['max']))
log = []
check(refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 2, 'pick': [32]}], log),
      'a presets change whose newValue is not value + picks -> stale_item')
secs2 = list(secs)
done = O.apply_changes(ents, secs2, [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [32], 'wear': 32}], log)
nb = M._rebuild(head, ents, secs2, gaps, tail)
r2 = O.unlock_rows(*M._load(nb)[:2])
check(next(r for r in r2 if r['kind'] == 'presets' and r['inv'] == 1)['value'] == pr['value'] + 1
      and next(r for r in r2 if r['kind'] == 'outfitwear' and r['inv'] == 1)['value'] == 1 and log[-1]['what'] == 'presets',
      'the presets change: value +1, the outfit-worn row becomes 1')
check(nb == P8 and list(done) == [1] and len(done[1]) == 1 and O.undo(nb, done[1][0]) == b2,
      'the presets change writes the bytes of P8 (apply); its record undoes it exactly')
ents3, secs3, gaps3, head3, tail3 = M._load(nb)
done2 = O.apply_changes(ents3, secs3, [{'src': 'outfitwear', 'inv': 1, 'idx': 0, 'value': 1, 'newValue': 0}], log)
nb3 = M._rebuild(head3, ents3, secs3, gaps3, tail3)
o3 = O.outfits(nb3, 1)
check(o3['active'] == o3['preferred'] == '9d26590d' and log[-1] == {'what': 'outfitwear', 'inv': 1} and O.undo(nb3, done2[1][0]) == nb,
      'the outfitwear change 1 -> 0 wears the main outfit again; its record undoes it')
check(refused('out_of_range', O.apply_changes, ents, list(secs), [{'src': 'outfitwear', 'inv': 1, 'idx': 0, 'value': 0, 'newValue': 1}], []),
      'an outfitwear change 0 -> 1 (wear what?) -> out_of_range')
check(refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'outfitwear', 'inv': 1, 'idx': 0, 'value': 1, 'newValue': 0}], []),
      'an outfitwear change on a stale value -> stale_item')
check(refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 1, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [32]}], []),
      'a change with another idx than the row\'s 0 -> stale_item')

# =========================================================================== H. undo never empties a worn outfit (finding 1)
print('H. undo never leaves Active / Preferred on an empty outfit', flush=True)
for name in ('save10.dat', 'save02.dat', 'save05.dat', 'save03.dat'):
    b = saves[name]
    for n in (0, 1):
        if not O.outfits(b, n)['room']:
            continue
        p = fresh_preset(b, n)['i']
        b1_, r1 = O.apply(b, n, presets=[p])                       # put, not worn
        b2_, r2_ = O.apply(b1_, n, presets=[p], wear=p)            # the same preset again: no put, worn
        slot = r1['outfits']['put'][0]['slot']
        check(not r2_['outfits']['put'] and r2_['outfits']['wear']['slot'] == slot and refused('stale_item', O.undo, b2_, r1)
              and O.undo(O.undo(b2_, r2_), r1) == b,
              '%s %s: put #%d into %s, then wear it: undo of the put alone -> stale_item (the worn slot would be empty); '
              'undo latest first is exact' % (name, O.WHO[n], p, slot))
seed(5)
bA, A = O.apply(b10, 0, presets=[5])
bB, B = O.apply(bA, 0, presets=[5], wear=5)
bW, W = O.wear_main(bB, 0)
b1_ = O.undo(bW, A)                       # allowed: Active and Preferred are on the main outfit, the emptied slot is not worn
o1 = O.outfits(b1_, 0)
check(W['outfits']['wear'] == {'slot': MAIN, 'active': '13cbed55', 'preferred': '13cbed55'} and o1['active'] == o1['preferred'] == MAIN
      and next(s for s in o1['slots'] if s['key'] == '13cbed55')['pieces'] == 0,
      'put, wear, wear_main, then undo of the put: allowed (nothing worn is emptied)')
check(refused('stale_item', O.undo, b1_, W), '... then undo of wear_main -> stale_item (it would wear the emptied 13cbed55 again)')
check(O.undo(O.undo(O.undo(bW, W), B), A) == b10, 'undo latest first (wear_main, wear, put) is exact')
o = O.outfits(b10, 0)
mainkits = next(s for s in o['slots'] if s['key'] == MAIN)['kits']
ctx = next(s for s in o['slots'] if s['kind'] == 'context' and s['pieces'])
fake = lambda put, wear=None, **kw: dict({'v': 1, 'inv': 0, 'garments': {'rows': [], 'parent': None}, 'vest': False, 'log': [],
                                          'outfits': {'put': put, 'wear': wear}}, **kw)
check(refused('stale_item', O.undo, b10, fake([{'slot': MAIN, 'preset': 0, 'kits': [list(k) for k in mainkits]}])),
      'a record whose put names the main slot 9d26590d (with its own kits) -> stale_item: the main outfit is never emptied')
check(refused('stale_item', O.undo, b10, fake([{'slot': ctx['key'], 'preset': 0, 'kits': [list(k) for k in ctx['kits']]}])),
      'a record whose put names a context slot (%s, with its kits) -> stale_item' % ctx['key'])
nb, rec = O.apply(b10, 0, presets=[5, 6])
twice = json.loads(json.dumps(rec))
twice['outfits']['put'] = [twice['outfits']['put'][0]] * 2
check(refused('stale_item', O.undo, nb, twice), 'a record that names the same slot twice -> stale_item')
bad_records = [{}, {'inv': 2}, fake([], **{'inv': True}), fake([{'slot': 'zz', 'kits': []}]), fake([], {'slot': '13cbed55'}),
               fake([], {'slot': '13cbed55', 'active': '12345678', 'preferred': MAIN}), fake([{'slot': '13cbed55'}]), fake([], 'worn'),
               dict(fake([]), garments={'rows': [[1, 2]], 'parent': None}), dict(fake([]), garments={'rows': [[1.5, 2, 3]], 'parent': None})]
bad_records_p8 = [dict(fake([], {'slot': '13cbed55', 'active': '12345678', 'preferred': MAIN}), inv=1),
                  dict(fake([], {'slot': '13cbed55', 'active': MAIN}), inv=1), dict(fake([], {'slot': '13cbed55', 'active': 'nothex', 'preferred': MAIN}), inv=1)]
check(all(refused('stale_item', O.undo, b10, r) for r in bad_records) and all(refused('stale_item', O.undo, P8, r) for r in bad_records_p8),
      'malformed records (no inv, inv 2 or True, a slot that is not one of the 31, '
      'a wear without its old values or with one outside the 31 (on P8, where its slot is worn), a put without kits, a row that is no '
      '[guid, item, slot] of whole numbers) -> stale_item, no crash')
seed(21)
nb, rec = O.apply(b10, 0, garments=gar[:2], presets=[5], wear=5)
js = json.loads(json.dumps(rec))
js['garments']['rows'] = [[str(g), it, sl] for g, it, sl in js['garments']['rows']]
check(O.undo(nb, js) == b10, 'a record kept as JSON with the 63-bit guids as text (as a page must keep them) undoes exactly')
js = json.loads(json.dumps(rec))
js['garments']['rows'] = [[int(float(g)), it, sl] for g, it, sl in js['garments']['rows']]
check(refused('stale_item', O.undo, nb, js), 'guids rounded by a JavaScript number -> stale_item (no row is removed)')

# =========================================================================== I. safe-slot kinds (finding 2)
print('I. safe-slot kinds: whole-set slots first, activity slots only when allowed', flush=True)
check(all(all(not s['pieces'] for s in O.outfits(b, 0)['slots'] if int(s['key'], 16) in O.NEVER_FILLED[0]) for b in saves.values()),
      '10 copies: Lucia\'s 85cfe63f and d7dcbfc1 are empty in every one (NEVER_FILLED; 0/149 in the survey)')
check(all(int(O.outfits(b, n)[w], 16) not in O.PRESET_SLOTS for b in saves.values() for n in (0, 1) for w in ('active', 'preferred')),
      '10 copies: no Active or Preferred on a safe slot (a state only this editor writes)')
o = O.outfits(b3, 0)
check(o['next'] == ['a714bf1a', '85cfe63f', 'd7dcbfc1'] and o['roomByKind'] == {'set': 1, 'activity': 2}
      and [s['slotKind'] for s in o['slots'] if s['kind'] == 'preset'] == ['set', 'set', 'activity', 'activity', 'set', 'activity'],
      'save03 Lucia: free a714bf1a (set), 85cfe63f and d7dcbfc1 (activity), in that fill order')
nb, rec = O.apply(b3, 0, presets=[1, 5])
check([x['slot'] for x in rec['outfits']['put']] == ['a714bf1a', '85cfe63f'] and O.undo(nb, rec) == b3,
      'save03 Lucia: 2 presets go to a714bf1a, then 85cfe63f (both kinds allowed: the owner build); undo exact')
check(refused('no_outfit_slot', O.apply, b3, 0, presets=[1, 5], kinds=('set',)),
      'save03 Lucia, set slots only (the user build until P8c passes): a 2nd preset -> no_outfit_slot')
nb, rec = O.apply(b3, 0, presets=[1], kinds=('set',))
check([x['slot'] for x in rec['outfits']['put']] == ['a714bf1a'] and O.undo(nb, rec) == b3, 'save03 Lucia, set slots only: 1 preset -> a714bf1a')
seed(16)                                 # P8c (proposed): Lucia + #16 Boiler suit (2 of its 3 garments not hers) into 85cfe63f, worn
own3 = {x['item'] for x in O.garments(b3, 0)['rows']}
nb, rec = O.apply(b3, 0, presets=[16], wear=16, kinds=('activity',))
o2 = O.outfits(nb, 0)
check(P[16]['name'] == 'Boiler suit' and sum(1 for i, _ in P[16]['kits'] if i in cat['by_item'] and i not in own3) == 2
      and rec['outfits']['put'][0]['slot'] == '85cfe63f' and o2['active'] == o2['preferred'] == '85cfe63f'
      and only_changed(b3, nb, {O.SEC_LOOKS}) and O.undo(nb, rec) == b3,
      'P8c (save03 = owner memory.dat): Lucia + #16 Boiler suit (2 garments she does not own) -> 85cfe63f, worn; undo exact')
check(refused('no_outfit_slot', O.apply, b3, 1, presets=[32], kinds=('activity',)), 'save03 Jason: no free activity slot -> no_outfit_slot')
check(refused('no_outfit_slot', O.apply, b3, 0, presets=[1], kinds=()) and refused('no_outfit_slot', O.apply, b3, 0, presets=[1], kinds='set'),
      'no kind allowed, or kinds given as a bare string -> no_outfit_slot (fail closed)')
la, ls = O.outfit_list(b3, 0), O.outfit_list(b3, 0, kinds=('set',))
check(la['room'] == 3 and ls['room'] == 1 and la['free'] == [{'slot': 'a714bf1a', 'kind': 'set'}, {'slot': '85cfe63f', 'kind': 'activity'},
      {'slot': 'd7dcbfc1', 'kind': 'activity'}] and ls['free'] == [{'slot': 'a714bf1a', 'kind': 'set'}],
      'outfit_list: room and free slots per allowed kind (3 with both, 1 with set only)')
pr = row_of(b3, 'presets', 0)
check(pr['free'] == 3 and pr['max'] == pr['value'] + 3 and pr['freeByKind'] == {'set': 1, 'activity': 2},
      'save03 Lucia presets row: free 3, freeByKind set 1 / activity 2')
ents, secs, *_ = M._load(b3)
check(refused('no_outfit_slot', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 0, 'idx': 0, 'value': pr['value'],
      'newValue': pr['value'] + 2, 'pick': [1, 5]}], [], kinds=('set',)), 'apply_changes with set slots only: 2 picks, 1 set slot -> no_outfit_slot')
nb, rec = O.apply(b10, 0, presets=[5], kinds=('activity',))
la, ls = O.outfit_list(nb, 0), O.outfit_list(nb, 0, kinds=('set',))
i5 = lambda l: next(x for x in l['items'] if x['i'] == 5)
check(rec['outfits']['put'][0]['slot'] == '548503aa' and i5(la)['have'] and i5(la)['slot'] == '548503aa' and not i5(ls)['have'],
      'a preset in an activity slot is "have" when activity slots are allowed, not when only set slots are')
nb2, rec2 = O.apply(nb, 0, presets=[5], wear=5, kinds=('set',))
nb3, rec3 = O.apply(nb, 0, presets=[5], wear=5)
check([x['slot'] for x in rec2['outfits']['put']] == ['13cbed55'] and rec2['outfits']['wear']['slot'] == '13cbed55'
      and not rec3['outfits']['put'] and rec3['outfits']['wear']['slot'] == '548503aa',
      'wearing it with set slots only puts a copy into 13cbed55; with both kinds it wears the 548503aa copy')

# =========================================================================== J. engine/neon missing (finding 3)
print('J. engine\\neon missing: today\'s Clothing list and picks stay', flush=True)
real_dir = O._neon_dir
O._neon_dir = lambda: DATA                # a folder without garments.json / outfit_presets.json (nothing is written)
O._CAT.clear()
try:
    check(not O.catalog()['ok'], 'catalog: ok False when the data files are missing')
    for n in (0, 1):
        wl, base_wl = O.wardrobe_list(b10, n), M.wardrobe_list(b10, n)
        check(len(wl) == len(base_wl) == BASE[n] and [{k: x[k] for k in ('i', 'cat', 'label', 'owned', 'game') + (('locked',) if 'locked' in x else ())} for x in wl] == base_wl
              and all(x['name'] is None and x['trial'] is False for x in wl),
              '%s: wardrobe_list = money.wardrobe_list (%d pieces: i, cat, label, owned, game), no names, no trials' % (O.WHO[n], BASE[n]))
    check(O.items_for(0, [0]) == [M.unlocks()['wardrobe']['0'][0][0] & 0xffffffff] and refused('not_in_catalog', O.items_for, 0, [BASE[0]]),
          'items_for(0, [0]) still works (today\'s pick); the extras are gone')
    check(O.unlock_rows(*M._load(b10)[:2]) == [] and O.preset_offer(0) == [] and refused('not_in_catalog', O.apply, b10, 0, presets=[5]),
          'no new rows, no preset offered or written (fail closed)')
    seed(31)
    g10 = O.garments(b10, 0)
    piece = next(g for g in O.garment_catalog(0) if g['item'] not in {x['item'] for x in g10['rows']})
    nb, rec = O.apply(b10, 0, garments=[piece['item']])
    check(g10['ok'] and len(rec['garments']['rows']) == 1 and O.undo(nb, rec) == b10,
          'garments() still reads; a 0.3.x piece is still added (and undone) without the data')
finally:
    O._neon_dir = real_dir
    O._CAT.clear()
cat = O.catalog()
P = cat['presets']
check(cat['ok'] and len(O.garment_catalog(0)) == BASE[0] + 17 + XN[0] + PN[0] + SN[0], 'with the data back: the catalog loads again, with the extras')

# =========================================================================== K. the extras as kind 'garments'; the merge recipe (finding 4)
print('K. the 27 extras as kind garments; the merge recipe rehearsed', flush=True)


def hooked_patch(b, changes, **kw):
    """money.patch as it runs once hooks 1-3 of notes/outfits.md are in, rehearsed without changing money.py: the changes
    of the module's kinds (O.KINDS) are taken out right after the stale_item check, so money.patch's newValue cap never
    sees them, and written by O.apply_changes; all the others go through the real money.patch as today."""
    ents, secs, *_ = M._load(b)
    rows = O.unlock_rows(ents, secs)
    ours = [ch for ch in changes if any(M.same_item(r, ch) for r in rows)]
    rest = [ch for ch in changes if not any(M.same_item(r, ch) for r in rows)]
    out, log = M.patch(b, rest) if rest else (b, [])
    ents, secs, gaps, head, tail = M._load(out)
    done = O.apply_changes(ents, secs, ours, log, **kw)
    return M._rebuild(head, ents, secs, gaps, tail), log, done


for name, b in saves.items():
    for n in (0, 1):
        r = row_of(b, 'garments', n)
        g = O.garments(b, n)
        own = {x['item'] for x in g['rows'] if x['where'] == 'wardrobe'}
        ex = O.garment_catalog(n)[BASE[n]:]
        _mx = (17, 10)[n] + XN[n] + PN[n] + SN[n] - DN[n]                # the dropped ones are not counted
        check(r is not None and r['first'] == BASE[n] and r['max'] == _mx and r['value'] == sum(x['item'] in own for x in ex if not x['dropped'])
              and r['trials'] == (15, 7)[n] + XN[n] + PN[n] + SN[n] - DN[n], '%s %s: garments row: %d of %d extras owned, picks from %d' % (name, O.WHO[n], r['value'] if r else -1, _mx, BASE[n]))
ents, secs, gaps, head, tail = M._load(b3)
gr = row_of(b3, 'garments', 0)
ch = {'src': 'garment', 'inv': 0, 'idx': 0, 'value': gr['value'], 'newValue': gr['value'] + 1, 'pick': [cap['i']]}
seed(2)
log, secs_ = [], list(secs)
done = O.apply_changes(ents, secs_, [ch], log)
nb = M._rebuild(head, ents, secs_, gaps, tail)
seed(2)
nb_apply, _ = O.apply(b3, 0, garments=[cap['item']])
check(nb == nb_apply and log == [{'what': 'garments', 'inv': 0, 'added': 1}] and row_of(nb, 'garments', 0)['value'] == gr['value'] + 1
      and O.undo(nb, done[0][0]) == b3, 'a garments change (the Cap, extra #%d) writes what apply writes (P8b); value +1; its record undoes it' % cap['i'])
for bad, code, why in (([5], 'not_in_catalog', 'a 0.3.x piece (index below the extras)'), ([BASE[0] + 17 + XN[0] + PN[0] + SN[0]], 'not_in_catalog', 'an index past the extras'),
                       ([True], 'not_in_catalog', 'a bool pick'), ([cap['i'], cap['i']], 'stale_item', 'the same pick twice')):
    c = dict(ch, pick=bad, newValue=gr['value'] + len(bad))
    check(refused(code, O.apply_changes, ents, list(secs), [c], []), 'garments change with %s -> %s' % (why, code))
check(refused('stale_item', O.apply_changes, ents, list(secs), [dict(ch, newValue=gr['value'] + 2)], []), 'garments change whose newValue is not value + picks -> stale_item')
ents6, secs6, *_ = M._load(nb)
check(refused('stale_item', O.apply_changes, ents6, list(secs6), [dict(ch, value=gr['value'] + 1, newValue=gr['value'] + 2)], []),
      'garments change picking an extra the character owns now -> stale_item')
items3 = O.garments(b3, 0)['items']
check(refused('items_limit', O.apply_changes, ents, list(secs), [ch], [], items_max=items3) and len(O.apply_changes(ents, list(secs), [ch], [], items_max=items3 + 1)[0]) == 1,
      'garments change: items_max = Items now -> items_limit; one more -> added')
pr = row_of(b3, 'presets', 0)
keep, lg = list(secs), []
check(refused('stale_item', O.apply_changes, ents, keep, [{'src': 'preset', 'inv': 0, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [1]},
                                                          dict(ch, newValue=gr['value'] + 2)], lg) and keep == secs and lg == [],
      'apply_changes is all or nothing: a refused 2nd change leaves secs and the log as they were')
trials = O.trial_picks([{'src': 'garment', 'inv': 0, 'pick': [cap['i'], BASE[0], 5]}, {'src': 'preset', 'inv': 1, 'pick': [32]},
                        {'src': 'wardrobe', 'inv': 0, 'pick': [BASE[0]]}, {'src': 'garment', 'inv': 2, 'pick': [BASE[0]]}])
check(trials == [('garment', 0, BASE[0], 'garment'), ('preset', 1, 32, 'outfit')],
      'trial_picks: the trial extra (not the seen Cap), every preset; nothing for other kinds or a bad inv')
# hook 1 sits in money.scan, whose try catches KeyError / IndexError / TypeError / ValueError only: unlock_rows never raises
ents, secs, *_ = M._load(b10)
e_nolooks, e_noinv = [list(x) for x in ents], [list(x) for x in ents]
e_nolooks[M._sec(ents, O.SEC_LOOKS)][0] = 0x12345678
e_noinv[M._sec(ents, O.SEC_INV)][0] = 0x12345678
bad_inv = list(secs)
bad_inv[M._sec(ents, O.SEC_INV)] = b'{"$0x7a47cb05":{}}'
kinds_of = lambda rows: sorted({r['kind'] for r in rows})
check(kinds_of(O.unlock_rows(e_nolooks, secs)) == ['garments'] and kinds_of(O.unlock_rows(e_noinv, secs)) == ['named', 'outfitwear', 'presets']
      and kinds_of(O.unlock_rows(ents, bad_inv)) == ['named', 'outfitwear', 'presets'],
      'unlock_rows never raises: no appearance section -> only the garments rows; no inventory section, or one it cannot read '
      '-> only the outfit rows')
# (a) a presets pick where there is no room is refused, never dropped by a cap
ents7, secs7, *_ = M._load(b7)
pr7 = row_of(b7, 'presets', 1)
check(pr7['max'] == pr7['value'] and refused('no_outfit_slot', O.apply_changes, ents7, list(secs7),
      [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr7['value'], 'newValue': pr7['value'] + 1, 'pick': [32]}], []),
      'save07 Jason (max = value): a presets pick -> no_outfit_slot, not capped to nothing')
check(refused('no_outfit_slot', hooked_patch, b7, [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr7['value'], 'newValue': pr7['value'] + 1, 'pick': [32]}]),
      'rehearsed money.patch with hook 2 before the cap: save07 Jason\'s presets pick -> save_no_outfit_slot')
# (b) + (c): today's Clothing row keeps its max (unlocks.json), so Max reaches it; the extras are their own row
info = M.scan(b10)
wr = next(x for x in info['items'] if x.get('src') == 'wardrobe' and x['inv'] == 0)
gr = row_of(b10, 'garments', 0)
pr = row_of(b10, 'presets', 0)
# 2026-12-05 audit: the row leaves out the story clothes and luxury watches Lucia does not own yet, counted here on its own
_e10, _s10, *_ = M._load(b10)
_inv10 = M._invs(_s10[M._sec(_e10, M.SEC_INV)])[0]
_own10 = M._wardrobe_owned(_inv10, M._wardrobe_root(_inv10))
WANT10 = BASE[0] - sum(1 for i, _ in M.unlocks()['wardrobe']['0']
                     if (i & 0xffffffff) in (M.STORY_GARMENTS | M.LUXURY_WATCHES) and i not in _own10)
# 1.2.5 (Save Garage 1.58.0 by NotHGM, WORN NOW): and the garments of the outfit Lucia has on that she does not own yet
# (save10: 4 of them), read here on their own (Save Garage's player._active_outfit_kits and its catalogue's kind 'clothing')
from sgx import player as _sgp10, itemcatalog as _sgcat10  # noqa: E402
_r10 = _sgp10._active_outfit_kits(_s10[M._sec(_e10, 0x9653b39d)], 'lucia')
_worn10 = {h & 0xffffffff for h in (_r10[2] if _r10 else ()) if h is not None}
_clo10 = {int(e['id'], 16) for e in _sgcat10.ITEMS if e['k'] == 'clothing'}
WORN10 = sum(1 for i, _ in M.unlocks()['wardrobe']['0'] if i not in _own10 and (i & 0xffffffff) in _worn10 & _clo10
             and (i & 0xffffffff) not in (M.STORY_GARMENTS | M.LUXURY_WATCHES))
check(WORN10 == 4, 'save10 Lucia: 4 pieces of the outfit she has on that she does not own (Save Garage 1.58.0 leaves them out)')
WANT10 -= WORN10
# 2026-12-18 (Save Garage 1.64.0 by NotHGM, ONE VEST ROW): and the body armour vests she does not own (save10: all 5)
VESTS10 = sum(1 for i, s in M.unlocks()['wardrobe']['0'] if i not in _own10 and M._is_vest(i, s))
check(VESTS10 == 5, 'save10 Lucia: the 5 body armour vests she does not own (Save Garage 1.64.0 leaves them out)')
WANT10 -= VESTS10
# 2026-12-10: save10 is from before Thrillbillies, and the Cap is a Mud Club stall piece: by hand it stays locked there
# (stall_locked). The two extras of this rehearsal are now the Court shoes and the Earbuds (EXTRAS10).
import save_doctor  # noqa: E402
EXTRAS10 = [cap['i'] + 4, cap['i'] + 1]
check(save_doctor.MISSION['thrillbillies'][0] not in save_doctor._done_ids(_e10, _s10) and cap['item'] in M.STALL_GARMENTS[0]
      and cap['item'] not in {i & 0xffffffff for i in _own10}
      and refused('stall_locked', O.apply_changes, _e10, list(_s10),
                  [{'src': 'garment', 'inv': 0, 'idx': 0, 'value': gr['value'], 'newValue': gr['value'] + 1, 'pick': [cap['i']]}], [])
      and [O.garment_catalog(0)[i]['code'] for i in EXTRAS10][0] == 'shoescourts_fr1_010_001'
      and not any(O.garment_catalog(0)[i]['dropped'] or O.garment_catalog(0)[i]['item'] in M.STORY_GARMENTS for i in EXTRAS10),
      'save10 Lucia (before Thrillbillies): the Cap, a Mud Club stall piece, is refused by hand (stall_locked); the rehearsal picks two other extras')
seed(40)
nb, log, done = hooked_patch(b10, [{'src': 'wardrobe', 'inv': 0, 'idx': 0, 'value': wr['value'], 'newValue': wr['max']},
                                   {'src': 'garment', 'inv': 0, 'idx': 0, 'value': gr['value'], 'newValue': gr['value'] + 2, 'pick': list(EXTRAS10)},
                                   {'src': 'preset', 'inv': 0, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [5], 'wear': 5}])
wr2 = next(x for x in M.scan(nb)['items'] if x.get('src') == 'wardrobe' and x['inv'] == 0)
# 1.2.5: preset 5 is worn after this edit, so the 4 pieces of her old outfit are no longer worn: the row offers them again
# (Save Garage 1.58.0: "once the character wears something else, the same add gives it"), and owns all the rest
check(WANT10 < BASE[0] and wr['max'] == WANT10 and wr2['value'] == WANT10 and wr2['max'] == WANT10 + WORN10 and row_of(nb, 'garments', 0)['value'] == gr['value'] + 2
      and row_of(nb, 'presets', 0)['value'] == pr['value'] + 1 and row_of(nb, 'outfitwear', 0)['value'] == 1
      and [x['what'] for x in log if x['what'] in ('wardrobe', 'garments', 'presets')] == ['wardrobe', 'garments', 'presets'],
      'rehearsed patch, save10 Lucia: Clothing Max (today\'s path) reaches its max %d (catalog %d less the story clothes not owned); 2 extras and 1 preset written beside it' % (WANT10, BASE[0]))
seed(40)
mid = M.patch(b10, [{'src': 'wardrobe', 'inv': 0, 'idx': 0, 'value': wr['value'], 'newValue': wr['max']}])[0]
up = unlock_raised(b10, nb, mid)
cs = [x for x in log if x['what'] == 'clothesshown']
check(up is not None and only_changed(b10, nb, {O.SEC_INV, O.SEC_LOOKS, M.SEC_STAT} | up[0]) and all_json(nb) and game_end(nb)
      and len(cs) == (1 if up[1] else 0) and all(x['trial'] is True and {int(c['id'], 16) for c in x['changes']} == up[1] for x in cs),
      'rehearsed patch: only the inventory, appearance (and money.patch\'s stats) sections change, + the unlock lists only where '
      'a garment money.patch added sat below 15 (now | 15, 0.5.0 trial, logged as clothesshown: %d); JSON; the game\'s end'
      % len(up[1] if up else ()))
# 0.5.0: money.patch with hooks 1-3 in (the owner build's policy): the same 3 changes; every garment the patch added (Max,
# the 2 extras, the preset's) that sat below 15 is raised to | 15, nothing else in the unlock lists
import app  # noqa: E402
seed(40)
rb, rlog = M.patch(b10, [{'src': 'wardrobe', 'inv': 0, 'idx': 0, 'value': wr['value'], 'newValue': wr['max']},
                         {'src': 'garment', 'inv': 0, 'idx': 0, 'value': gr['value'], 'newValue': gr['value'] + 2, 'pick': list(EXTRAS10)},
                         {'src': 'preset', 'inv': 0, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [5], 'wear': 5}],
                   app.money_policy(app.policy_now(test=True)))
rup = unlock_raised(b10, rb)
rcs = [x for x in rlog if x['what'] == 'clothesshown']
check(rup is not None and len(rup[1]) > len(up[1] if up else ()) and only_changed(b10, rb, {O.SEC_INV, O.SEC_LOOKS, M.SEC_STAT} | rup[0])
      and all_json(rb) and game_end(rb) and [x['what'] for x in rlog][-1] == 'clothesshown' and len(rcs) == 1
      and rcs[0]['trial'] is True and {int(c['id'], 16) for c in rcs[0]['changes']} == rup[1]
      and all(c['to'] == c['from'] | 15 for c in rcs[0]['changes']),
      'money.patch (hooks in, 0.5.0): Max + 2 extras + 1 preset; all %d added garments below 15 raised to | 15 (more than the '
      'rehearsal\'s), logged last as clothesshown; nothing else in the unlock lists; JSON; the game\'s end' % len(rup[1] if rup else ()))

# =========================================================================== L. guards and read-back checks (finding 5)
print('L. shape guards and read-back checks on synthetic copies', flush=True)
it10, lt10 = sec(b10, O.SEC_INV), sec(b10, O.SEC_LOOKS)
s = it10.decode('latin-1')
a, _ = M._at(s, O.CODE, M._sk(O.SEC_INV), '$0x789bdd41')
(i0, j0), (i1, j1) = M._elements(s, a)[:2]
bb = with_sec(b10, O.SEC_INV, it10[:i0] + it10[i1:j1] + it10[j0:i1] + it10[i0:j0] + it10[j1:])     # inventories 0 and 1 swapped
check(all(not O.garments(bb, n)['ok'] for n in (0, 1)) and refused('layout_changed', O.apply, bb, 0, garments=gar[:1])
      and refused('layout_changed', O.apply, bb, 1, garments=[jason_only]) and not any(r['kind'] == 'garments' for r in O.unlock_rows(*M._load(bb)[:2])),
      'the two inventories swapped (InventoryId checked): neither clothing table is read or written')
m0 = M._main(it10, 0)
ia, iq = O._array_span(it10, m0, len(it10), M.K_ITEMS)
vals = it10[ia:iq].split(b',')
n0 = O.garments(b10, 0)['rows'][-1]['row']
k = vals.index(b'%d' % ((n0 << 4) | 4))
vals[k] = b'%d' % (((n0 + 7) << 4) | 4)
bb = with_sec(b10, O.SEC_INV, it10[:ia] + b','.join(vals) + it10[iq:])
check(not O.garments(bb, 0)['ok'] and O.garments(bb, 1)['ok'] and refused('layout_changed', O.apply, bb, 0, garments=gar[:1]),
      'a gap in Lucia\'s type-4 Items entries (row %d registered as %d): her table is refused, Jason\'s still read' % (n0, n0 + 7))
sb, eb = M._list_bounds(it10, 0, M.K_MAIN)
inv0 = M._invs(it10)[0]
mrows = M._rows(inv0, M.K_MAIN)
j = next(x for x, r in enumerate(mrows) if r[M.K_ITEM] & 0xffffffff not in (O.WARDROBE_ROOT, O.LOCKER))
txt = it10
for col, v in ((M.K_ITEM, O.WARDROBE_ROOT), (M.K_SLOT, O.WARDROBE_SLOT)):
    ca, cq = O._array_span(txt, sb, eb, col)
    vs = txt[ca:cq].split(b',')
    vs[j] = b'%d' % v
    txt = txt[:ca] + b','.join(vs) + txt[cq:]
bb = with_sec(b10, O.SEC_INV, txt)
check(not O.garments(bb, 0)['ok'] and refused('layout_changed', O.apply, bb, 0, garments=gar[:1]), 'a second wardrobe root in Lucia\'s main list -> refused')
ta, tb = M._at(s, O.CODE, M._sk(O.SEC_INV), '$0x789bdd41', 0, O.K_WARD_LIST)
mem = M._members(s, ta)
parts = ['"%s":%s' % (key, s[p:q]) for key, p, q in mem]
same = '{' + ','.join(parts) + '}'
swapped = '{' + ','.join(parts[:5] + [parts[6], parts[5]]) + '}'
bb = with_sec(b10, O.SEC_INV, (s[:ta] + swapped + s[tb:]).encode('latin-1'))
check(same == s[ta:tb] and not O.garments(bb, 0)['ok'] and refused('layout_changed', O.apply, bb, 0, garments=gar[:1]),
      'Lucia\'s clothing columns in another order (state before the worn flag) -> refused')
ls_ = lt10.decode('latin-1')
pa, pb = M._at(ls_, O.CODE, M._sk(O.SEC_LOOKS), O.K_PER_CHAR)
ents_ = [ls_[x:y] for x, y in M._elements(ls_, pa)]
jas, luc = ents_
for what, lst in (('only Lucia\'s entry', [luc]), ('a 3rd entry (Lucia\'s twice)', [jas, luc, luc]),
                  ('Jason\'s $key written as Lucia\'s', [jas.replace('"$key":"0x072b3ff4"', '"$key":"0xd058819f"', 1), luc])):
    bb = with_sec(b10, O.SEC_LOOKS, (ls_[:pa] + '[' + ','.join(lst) + ']' + ls_[pb:]).encode('latin-1'))
    check(all(not O.outfits(bb, n)['ok'] for n in (0, 1)) and refused('layout_changed', O.apply, bb, 0, presets=[5])
          and not any(r['kind'] in ('presets', 'outfitwear') for r in O.unlock_rows(*M._load(bb)[:2])),
          'the per-character list with %s: neither character read or written' % what)
bb = set_worn(b10, 0, active=0x12345678)
check(not O.outfits(bb, 0)['ok'] and O.outfits(bb, 1)['ok'] and refused('layout_changed', O.apply, bb, 0, presets=[5]),
      'Lucia\'s Active outside the 31 slots -> her outfits refused, Jason\'s still read')
bb = set_worn(b10, 1, preferred=0x12345678)
check(O.outfits(bb, 0)['ok'] and not O.outfits(bb, 1)['ok'], 'Jason\'s Preferred outside the 31 slots -> his outfits refused')
# the read-back checks: one wrong value written -> verify_failed, nothing returned
real_splice, real_rows, real_main = M._splice, M._append_rows, M._main


def bad_splice(txt, edits):
    """money._splice writing one wrong hex digit in the first edit that holds a hash."""
    edits = list(edits)
    for x, (a, b, new) in enumerate(edits):
        p = new.find(b'"0x')
        if p >= 0:
            d = new[p + 3:p + 4]
            edits[x] = (a, b, new[:p + 3] + (b'1' if d != b'1' else b'2') + new[p + 4:])
            break
    return real_splice(txt, edits)


def bad_rows(txt, nth, key, cols):
    """money._append_rows writing each new clothing row's slot one off."""
    cols = dict(cols)
    cols[M.K_SLOT] = [b'%d' % (int(v) ^ 1) for v in cols[M.K_SLOT]]
    return real_rows(txt, nth, key, cols)


def bad_main(txt, nth):
    """money._main answering with the other inventory when _remove_garments asks for the Items list."""
    return real_main(txt, 1 - nth if sys._getframe(1).f_code.co_name == '_remove_garments' else nth)


real_kits = O._kits_text


def bad_kits(kits):
    """_kits_text writing one wrong hex digit, only when _put_presets writes a slot (the reads stay right)."""
    t = real_kits(kits)
    if sys._getframe(1).f_code.co_name == '_put_presets':
        p = t.find(b'"0x')
        t = t[:p + 3] + (b'1' if t[p + 3:p + 4] != b'1' else b'2') + t[p + 4:]
    return t


seed(55)
nb, rec = O.apply(b10, 0, garments=gar[:1], presets=[5], wear=5)
nbw, recw = O.wear_main(nb, 0)
try:
    M._splice = bad_splice
    v1 = refused('verify_failed', O.apply, b10, 0, presets=[5], wear=5)
    v2 = refused('verify_failed', O.wear_main, nb, 0)
    v3 = refused('verify_failed', O.undo, nbw, recw)
finally:
    M._splice = real_splice
try:
    O._kits_text = bad_kits
    v1 = v1 and refused('verify_failed', O.apply, b10, 0, presets=[5])
finally:
    O._kits_text = real_kits
try:
    M._append_rows = bad_rows
    v4 = refused('verify_failed', O.apply, b10, 0, garments=gar[:1])
finally:
    M._append_rows = real_rows
try:
    M._main = bad_main
    v5 = refused('verify_failed', O.undo, nb, rec)
finally:
    M._main = real_main
check(v1 and v2 and v3, 'a wrong hash written into the appearance section (by money._splice or _kits_text: a preset, wear_main, an undo) -> verify_failed (_check_outfits)')
check(v4 and v5, 'a wrong clothing slot written, an undo that edits the other inventory\'s Items -> verify_failed (_check_garments)')
check(O.undo(nb, rec) == b10 and O.apply(b10, 0, garments=gar[:1], presets=[5], wear=5)[0] != b10, 'with money\'s functions back: all writes work again')
# a pick that is already there is refused (the page was out of date)
seed(32)
ents, secs, *_ = M._load(P8)
pr = row_of(P8, 'presets', 1)
check(refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [32]}], []),
      'after P8: a presets change picking #32 again (13cbed55 holds it) -> stale_item')
# 'have' means a safe slot holds it: #32 also sits in save02's context slot 41e5e6b6, which does not count
o2 = O.outfits(b2, 1)
it32 = lambda b: next(x for x in O.outfit_list(b, 1)['items'] if x['i'] == 32)
check(next(s for s in o2['slots'] if s['key'] == '41e5e6b6')['kits'] == P[32]['kits'] and not it32(b2)['have'] and it32(b2)['slot'] is None
      and it32(P8)['have'] and it32(P8)['slot'] == '13cbed55',
      'save02 Jason: #32 in the context slot 41e5e6b6 is not "have"; after P8 it is, in 13cbed55')
# the ParentGuids path no real save takes: the wardrobe root not yet a parent (Neon Tide parent_index appends it)
txt = it10
inv0 = M._invs(txt)[0]
root = M._wardrobe_root(inv0)
pa_, pq_ = O._array_span(txt, M._main(txt, 0), len(txt), M.K_PARENTS)
pv = txt[pa_:pq_].split(b',')
pv[M._data(inv0[M.K_PARENTS]).index(root)] = b'123456789012345'
bs = with_sec(b10, O.SEC_INV, txt[:pa_] + b','.join(pv) + txt[pq_:])
gs = O.garments(bs, 0)
seed(61)
nb1, r1 = O.apply(bs, 0, garments=gar[:1])
seed(62)
nb2, r2_ = O.apply(nb1, 0, garments=gar[1:2])
back1 = O.undo(nb2, r1)
inv_b = M._invs(sec(back1, O.SEC_INV))[0]
check(gs['ok'] and gs['owned'] == 0 and r1['garments']['parent'] == root and len(M._data(M._invs(sec(nb1, O.SEC_INV))[0][M.K_PARENTS])) == len(pv) + 1
      and O.undo(nb1, r1) == bs and O.undo(nb1, json.loads(json.dumps(r1))) == bs,
      'root not in ParentGuids (synthetic): an add appends it and records it; undo takes it out again: exact')
check(r2_['garments']['parent'] is None and root in M._data(inv_b[M.K_PARENTS]) and O.garments(back1, 0)['owned'] == 1
      and O.undo(O.undo(nb2, r2_), r1) == bs,
      'a 2nd add, then undo of the 1st: the root stays (the 2nd row points at it); undo latest first is exact')
# a row that has become a parent is not removed
seed(63)
nb, rec = O.apply(b10, 0, garments=gar[:1])
txt = sec(nb, O.SEC_INV)
pa_, pq_ = O._array_span(txt, M._main(txt, 0), len(txt), M.K_PARENTS)
bb = with_sec(nb, O.SEC_INV, txt[:pq_] + b',%d' % rec['garments']['rows'][0][0] + txt[pq_:])
check(refused('stale_item', O.undo, bb, rec), 'undo after the new row became a parent (its guid in ParentGuids) -> stale_item')
# more than 31 picks (the plan's pick limit) are refused before anything else
saved = list(cat['presets'])
cat['presets'].extend({'i': 56 + k, 'nth': 0, 'name': 'Test %d' % k, 'detail': None, 'summary': None, 'kits': [(0x1000 + k, O.STATE_BASE)],
                       'bodySet': False} for k in range(32))
try:
    c32 = refused('not_in_catalog', O.apply, b10, 0, presets=list(range(56, 88)))
    c31 = refused('no_outfit_slot', O.apply, b10, 0, presets=list(range(56, 87)))
finally:
    cat['presets'][:] = saved
check(c32 and c31, '32 picks -> not_in_catalog (at most 31); 31 picks reach the slot rule (no_outfit_slot)')

# =========================================================================== M. the outfitwear row and wear_main (finding 6)
print('M. outfitwear row and wear_main', flush=True)
check(all(row_of(b, 'outfitwear', n)['value'] == 0 and O.wear_main(b, n)[0] == b for name, b in saves.items() if name not in MISPADDED for n in (0, 1))
      and all(row_of(b, 'outfitwear', n)['value'] == 0 for n in (0, 1) for b in (saves['save08.dat'],)),
      '10 copies, both characters: outfitwear 0 and wear_main changes nothing (save03 Jason wears 89db5aec, save09 label slots)')
o3j = O.outfits(b3, 1)
check(o3j['active'] == '89db5aec' and o3j['preferred'] == MAIN and row_of(b3, 'outfitwear', 1)['value'] == 0 and O.wear_main(b3, 1)[0] == b3,
      'save03 Jason (owner memory.dat): Active a context slot the game set (89db5aec), Preferred main: outfitwear 0 (it used '
      'to read 1 and offer "Wear the main outfit again"); wear_main changes nothing')
check(row_of(P8, 'outfitwear', 1)['value'] == 1 and O.outfit_list(P8, 1)['outfitwear'] == 1 and O.outfit_list(b2, 1)['outfitwear'] == 0
      and O.outfit_list(b3, 1)['outfitwear'] == 0, 'after P8: outfitwear 1 (the row and outfit_list); before it 0, and 0 for save03 Jason\'s context slot')
risky = set_worn(P8, 1, active=O.MAIN_SLOT)                 # the game saved with Active back on main, Preferred still ours
ents, secs, gaps, head, tail = M._load(risky)
log = []
done = O.apply_changes(ents, secs, [{'src': 'outfitwear', 'inv': 1, 'idx': 0, 'value': 1, 'newValue': 0}], log)
nb = M._rebuild(head, ents, secs, gaps, tail)
o = O.outfits(nb, 1)
check(row_of(risky, 'outfitwear', 1)['value'] == 1 and o['active'] == o['preferred'] == MAIN and done[1][0]['outfits']['wear'] == {'slot': MAIN, 'active': MAIN, 'preferred': '13cbed55'}
      and only_changed(risky, nb, {O.SEC_LOOKS}) and O.undo(nb, done[1][0]) == risky,
      'Active main, Preferred 13cbed55 (the game saved after P8): outfitwear reads 1, the change puts Preferred on main; undo exact')
bb = set_worn(P8, 1, preferred=O.MAIN_SLOT)
check(row_of(bb, 'outfitwear', 1)['value'] == 1 and O.outfits(O.wear_main(bb, 1)[0], 1)['active'] == MAIN, 'Active 13cbed55, Preferred main: outfitwear 1; wear_main puts Active on main')
ctx_ = set_worn(P8, 1, active=0x41e5e6b6)                   # Active a context slot the game set, Preferred still ours
nb, rec = O.wear_main(ctx_, 1)
o = O.outfits(nb, 1)
check(o['active'] == '41e5e6b6' and o['preferred'] == MAIN and rec['outfits']['wear'] == {'slot': '41e5e6b6', 'active': '41e5e6b6', 'preferred': '13cbed55', 'newPreferred': MAIN}
      and O.undo(nb, rec) == ctx_, 'Active 41e5e6b6 (the game\'s), Preferred 13cbed55: wear_main changes only Preferred (-> main); undo exact')
nb, rec = O.wear_main(P8, 1, P8_REC)
check(O.outfits(nb, 1)['active'] == MAIN and rec['outfits']['wear']['active'] == '13cbed55', 'P8 + its record: wear_main puts back the record\'s main outfit')
seed(70)
c1, rc1 = O.apply(b10, 0, presets=[5], wear=5)            # 13cbed55 worn (its record: the main outfit before)
c2, rc2 = O.apply(c1, 0, presets=[6], wear=6)             # 2750d0b2 worn (its record: 13cbed55 before, a safe slot)
nb, rec = O.wear_main(c2, 0, rc2)
o = O.outfits(nb, 0)
check(rc2['outfits']['wear']['active'] == '13cbed55' and o['active'] == o['preferred'] == MAIN and row_of(nb, 'outfitwear', 0)['value'] == 0
      and O.undo(nb, rec) == c2, 'two wears in a row: wear_main with the 2nd record (whose old value is a safe slot) goes to the main '
      'outfit, never to a safe slot; outfitwear 0; undo exact')
seed(9)
nb9, rec9 = O.apply(b9, 0, presets=[fresh_preset(b9, 0)['i']], wear=fresh_preset(b9, 0)['i'])
ents, secs, gaps, head, tail = M._load(nb9)
done = O.apply_changes(ents, secs, [{'src': 'outfitwear', 'inv': 0, 'idx': 0, 'value': 1, 'newValue': 0, 'restore': rec9['outfits']['wear']}], [])
o = O.outfits(M._rebuild(head, ents, secs, gaps, tail), 0)
check(o['active'] == o['preferred'] == 'fd375f91', 'save09 Lucia: an outfitwear change carrying the record\'s wear part puts the label slot fd375f91 back')
gone = set_kits(nb9, 0, 0xfd375f91, [])                      # the label slot the record would go back to is empty now
check(refused('stale_item', O.wear_main, gone, 0, rec9) and O.outfits(O.wear_main(gone, 0)[0], 0)['active'] == MAIN,
      'the slot the record goes back to is empty -> stale_item; without the record: the main outfit')
nomain = set_kits(P8, 1, O.MAIN_SLOT, [])
check(refused('stale_item', O.wear_main, nomain, 1), 'the main outfit empty (no save has that) -> stale_item, never worn empty')
check(refused('stale_item', O.wear_main, P8, 1, {'inv': 0, 'outfits': {'wear': None}}) and refused('stale_item', O.wear_main, P8, 1, 'record')
      and refused('stale_item', O.wear_main, P8, 1, dict(P8_REC, outfits={'put': [], 'wear': {'active': 'nothex', 'preferred': MAIN}})),
      'wear_main with another character\'s record, no record, or a malformed one -> stale_item')

# =========================================================================== G. (--wide) every distinct save on this PC
# =========================================================================== N. "Wear it now" (2026-12-05, owner)
print('N. "Wear it now": wear a preset a safe slot already holds', flush=True)
nb3 = O.wear_main(P8, 1)[0]                     # Jason holds #32 in a safe slot but wears the main outfit again
o3 = O.outfits(nb3, 1)
check(o3['active'] == o3['preferred'] == MAIN and any(s['preset'] == 32 and s['kind'] == 'preset' for s in o3['slots'])
      and next(x for x in O.outfit_list(nb3, 1)['items'] if x['i'] == 32)['have'], 'N0: P8 with the main outfit worn again: #32 still held')
wb, wrec = O.apply(nb3, 1, wear=32)
check(wb == P8 and wrec['outfits']['put'] == [] and wrec['outfits']['wear']['slot'] == '13cbed55'
      and wrec['log'][-1]['wear'] is True, 'N1: wear alone of a held preset writes exactly P8 (only Active / Preferred move to its slot)')
check(only_changed(nb3, wb, {O.SEC_LOOKS}) and wb == set_worn(nb3, 1, 0x13cbed55, 0x13cbed55)
      and all_json(wb) and game_end(wb), 'N2: only the appearance section, only the 2 values, the end as the game writes it')
check(O.undo(wb, wrec) == nb3, 'N3: its record undoes it exactly')
check(O.apply(wb, 1, wear=32)[0] == wb, 'N4: wearing what is already worn changes nothing')
check(next(x for x in O.outfit_list(wb, 1)['items'] if x['i'] == 32)['wearing'], 'N5: the list then says Jason wears #32')
check(sec(wb, O.SEC_INV) == sec(nb3, O.SEC_INV) and O.outfits(wb, 0) == O.outfits(nb3, 0), 'N6: nothing of Lucia changes')
notheld = fresh_preset(nb3, 1)
check(refused('not_in_catalog', O.apply, nb3, 1, wear=notheld['i']), 'N7: wear alone of a preset no safe slot holds -> not_in_catalog')
check(refused('not_in_catalog', O.apply, nb3, 1, wear=999), 'N8: wear alone of an unknown preset -> not_in_catalog')
check(refused('not_in_catalog', O.apply, nb3, 1, wear=True), 'N9: wear = a bool -> not_in_catalog')
lucia32 = next((p for p in O.preset_offer(0) if p['i'] == 32), None)
check(lucia32 is None and refused('not_in_catalog', O.apply, nb3, 0, wear=32), 'N10: the other character\'s preset -> not_in_catalog')
# the change shape the page sends: pick [] + wear, newValue = value
ents, secs, gaps, head, tail = M._load(nb3)
pr = row_of(nb3, 'presets', 1)
log = []
secs2 = list(secs)
done = O.apply_changes(ents, secs2, [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'], 'pick': [], 'wear': 32}], log)
cb = M._rebuild(head, ents, secs2, gaps, tail)
check(cb == P8 and log[-1]['what'] == 'presets' and log[-1]['wear'] is True and O.undo(cb, done[1][0]) == nb3,
      'N11: the change {pick: [], wear: 32, newValue = value} writes P8; its record undoes it')
check(refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [], 'wear': 32}], []),
      'N12: wear alone with newValue = value + 1 -> stale_item')
check(refused('not_in_catalog', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'], 'pick': [], 'wear': notheld['i']}], []),
      'N13: the change wearing a preset not held -> not_in_catalog')
check(O.trial_picks([{'src': 'preset', 'inv': 1, 'pick': [], 'wear': 32}]) == [('preset', 1, 32, 'outfit')]
      and O.trial_picks([{'src': 'preset', 'inv': 1, 'pick': [32], 'wear': 32}]) == [('preset', 1, 32, 'outfit')],
      'N14: the trial gate sees a worn preset once (picked or worn alone)')
pol = {'presets': True, 'outfitwear': True, 'garments': True, 'body_sets': False}
mb, mlog = M.patch(nb3, [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'], 'pick': [], 'wear': 32}], policy=pol)
check(mb == P8 and any(x.get('what') == 'presets' and x.get('wear') for x in mlog), 'N15: through money.patch (what the page sends): the same bytes as P8')
check(refused('not_released', M.patch, nb3, [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'], 'pick': [], 'wear': 32}], policy={}),
      'N16: a build that has not released saved outfits refuses it (not_released)')
# every copy, both characters: put a preset (not worn), wear main, then wear it alone; undo both back to the start
nn = 0
for name, b in saves.items():
    for n in (0, 1):
        o = O.outfits(b, n)
        if not o['ok'] or not o['room']:
            continue
        if name in MISPADDED:                   # as in B: compare with its round trip (the game's zero bytes)
            ents_, secs_, gaps_, head_, tail_ = M._load(b)
            b = M._rebuild(head_, ents_, list(secs_), gaps_, tail_)
        pre = fresh_preset(b, n)
        b1, r1 = O.apply(b, n, presets=[pre['i']])
        b2, r2 = O.apply(b1, n, wear=pre['i'])
        o2 = O.outfits(b2, n)
        slot = r1['outfits']['put'][0]['slot']
        ok = o2['active'] == o2['preferred'] == slot and only_changed(b1, b2, {O.SEC_LOOKS}) and all_json(b2) and game_end(b2)
        ok = ok and O.outfits(b2, 1 - n) == O.outfits(b1, 1 - n) and O.undo(O.undo(b2, r2), r1) == b
        ok = ok and next(x for x in O.outfit_list(b2, n)['items'] if x['i'] == pre['i'])['wearing']
        ok = ok and O.wear_main(b2, n, r2)[0] == b1
        check(ok, 'N17 %s %s: put, wear alone, wear main again, undo: exact' % (name, O.WHO[n]))
        nn += 1
check(nn >= 6, 'N18: at least 6 character entries tried (%d)' % nn)

# =========================================================================== O. single clothes worn now (2026-12-05, owner)
print('O. "Wear it now" for single clothes', flush=True)
no = 0
for name, b in saves.items():
    if name in MISPADDED:
        ents_, secs_, gaps_, head_, tail_ = M._load(b)
        b = M._rebuild(head_, ents_, list(secs_), gaps_, tail_)
    for n in (0, 1):
        o = O.outfits(b, n)
        if not o['ok'] or not o['room']:
            continue
        slots_of = O._piece_slots(n, sec(b, O.SEC_INV))
        act = next(x for x in o['slots'] if x['active'])
        base = [tuple(k) for k in act['kits']]
        used = {slots_of.get(k) for k, _ in base}
        cat = [g for g in O.garment_catalog(n) if g['item'] in slots_of]
        rep = next((g for g in cat if slots_of[g['item']] in used and (g['item'], O.STATE_BASE) not in base), None)
        add = next((g for g in cat if slots_of[g['item']] not in used and (not rep or slots_of[g['item']] != slots_of[rep['item']])), None)
        if not rep or not add:
            continue
        b1, r1 = O.apply(b, n, pieces=[rep['item'], add['item']])
        o1 = O.outfits(b1, n)
        a1 = next(x for x in o1['slots'] if x['active'])
        kits1 = [tuple(k) for k in a1['kits']]
        want = [(rep['item'], O.STATE_BASE) if slots_of.get(k) == slots_of[rep['item']] else (k, st) for k, st in base]
        seen, want2 = False, []
        for k in want:                                   # only the first kit of that body slot stays (the piece)
            if k[0] == rep['item']:
                if seen:
                    continue
                seen = True
            want2.append(k)
        want2.append((add['item'], O.STATE_BASE))
        ok = a1['kind'] == 'preset' and a1['preferred'] and kits1 == want2 and r1['outfits']['put'] and not r1['outfits']['edit']
        ok = ok and only_changed(b, b1, {O.SEC_LOOKS}) and all_json(b1) and game_end(b1)
        ok = ok and [x for x in o1['slots'] if x['key'] != a1['key']] == [x for x in o['slots'] if x['key'] != a1['key']] \
            or (ok and all(x['kits'] == y['kits'] for x, y in zip(o1['slots'], o['slots']) if x['key'] != a1['key']))
        ok = ok and O.outfits(b1, 1 - n) == O.outfits(b, 1 - n) and O.undo(b1, r1) == b
        ok = ok and O.apply(b1, n, pieces=[rep['item'], add['item']])[0] == b1          # again: nothing changes
        # a second piece while wearing the safe slot: changed in place, the count stays
        third = next((g for g in cat if g['item'] not in (rep['item'], add['item']) and slots_of[g['item']] == slots_of[add['item']]), None)
        if third:
            b2, r2 = O.apply(b1, n, pieces=[third['item']])
            o2 = O.outfits(b2, n)
            ok = ok and r2['outfits']['edit'] and not r2['outfits']['put'] and not r2['outfits']['wear'] and o2['filled'] == o1['filled']
            ok = ok and O.undo(b2, r2) == b1 and O.undo(O.undo(b2, r2), r1) == b and refused('stale_item', O.undo, b2, r1)
            ok = ok and O.wear_main(b2, n)[0] != b2 and O.outfits(O.wear_main(b2, n)[0], n)['active'] == MAIN
        # the change shape the page sends (presets row: newValue = value + 1 for a new slot)
        ents, secs, gaps, head, tail = M._load(b)
        pr = row_of(b, 'presets', n)
        log, secs2 = [], list(secs)
        done = O.apply_changes(ents, secs2, [{'src': 'preset', 'inv': n, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [],
                                               'pieces': ['%08x' % rep['item'], '%08x' % add['item']]}], log)
        cb = M._rebuild(head, ents, secs2, gaps, tail)
        ok = ok and cb == b1 and log[-1]['what'] == 'pieces' and O.undo(cb, done[n][0]) == b
        ok = ok and refused('stale_item', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': n, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'], 'pieces': ['%08x' % rep['item']]}], [])
        check(ok, 'O1 %s %s: a piece replaces the same body slot, a new one is added, into a safe slot worn; again no change; in place next; undo exact' % (name, O.WHO[n]))
        no += 1
check(no >= 6, 'O2: at least 6 character entries tried (%d)' % no)
b = saves['save02.dat']
g1 = [g for g in O.garment_catalog(1)]
check(refused('not_in_catalog', O.apply, b, 1, pieces=[g1[0]['item'], g1[0]['item']]), 'O3: the same body slot twice -> not_in_catalog')
other = next(g for g in O.garment_catalog(0) if g['item'] not in {x['item'] for x in g1})
check(refused('not_in_catalog', O.apply, b, 1, pieces=[other['item']]), 'O4: a garment of the other character -> not_in_catalog')
check(refused('not_in_catalog', O.apply, b, 1, pieces=[True]) and refused('not_in_catalog', O.apply, b, 1, pieces=[0x12345678]),
      'O5: a bool, an unknown item -> not_in_catalog')
ents, secs, *_ = M._load(b)
pr = row_of(b, 'presets', 1)
check(refused('not_in_catalog', O.apply_changes, ents, list(secs), [{'src': 'preset', 'inv': 1, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + 1, 'pick': [], 'wear': 32, 'pieces': ['%08x' % g1[0]['item']]}], []),
      'O6: pieces together with wear -> not_in_catalog')
check(O.trial_picks([{'src': 'preset', 'inv': 1, 'pick': [], 'pieces': ['0000abcd']}]) == [('preset', 1, 'piece:0000abcd', 'outfit')], 'O7: pieces are trials')
# what the page reads: the presets row says which kind of safe slot is worn (activeKind), wardrobe_list each piece's slot and worn
for name, b in list(saves.items())[:6]:
    if name in MISPADDED:
        continue
    ents, secs, *_ = M._load(b)
    rows = {r['inv']: r for r in O.unlock_rows(ents, secs) if r['kind'] == 'presets'}
    for n, r in rows.items():
        o = O.outfits(b, n)
        want = next(x['slotKind'] for x in o['slots'] if x['active'])
        wl = O.wardrobe_list(b, n)
        act = {k for k, _ in next(x['kits'] for x in o['slots'] if x['active'])}
        ok = r['activeKind'] == want and all(x['worn'] == (int(x['item'], 16) in act) for x in wl)
        ok = ok and all(x['slot'] == '%08x' % g['slot'] for x, g in zip(wl, O.garment_catalog(n)))
        check(ok, 'O8 %s %s: activeKind %s; wardrobe_list slot + worn (%d worn)' % (name, O.WHO[n], want, sum(x['worn'] for x in wl)))
# through money.patch, as the page sends it: pieces into a free slot (newValue + 1), with the policy on; off -> not_released
b = saves['save02.dat']
pr = row_of(b, 'presets', 0)
o = O.outfits(b, 0)
if o['room']:
    slots_of = O._piece_slots(0, sec(b, O.SEC_INV))
    act = next(x for x in o['slots'] if x['active'])
    used = {slots_of.get(k) for k, _ in act['kits']}
    g = next(g for g in O.garment_catalog(0) if g['item'] in slots_of and slots_of[g['item']] in used and [g['item'], O.STATE_BASE] not in [list(k) for k in act['kits']])
    extra = 0 if act['slotKind'] else 1
    ch = [{'src': 'preset', 'inv': 0, 'idx': 0, 'value': pr['value'], 'newValue': pr['value'] + extra, 'pick': [], 'pieces': ['%08x' % g['item']]}]
    pol = {'presets': True, 'outfitwear': True, 'garments': True}
    mb, mlog = M.patch(b, ch, policy=pol)
    check(mb == O.apply(b, 0, pieces=[g['item']])[0] and any(x.get('what') == 'pieces' for x in mlog), 'O9: through money.patch: the same bytes as apply(pieces)')
    check(refused('not_released', M.patch, b, ch, policy={}), 'O10: the presets kind not released -> not_released')

if '--wide' in sys.argv:
    print('G. every distinct decrypted save on this PC (read only)', flush=True)
    seen, files = set(), []
    for pat in (os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', '*', '*'),
                os.path.join(os.path.expanduser('~'), 'Documents', 'GTA VI Saves', '**', '*')):
        for p in sorted(glob.glob(pat, recursive=True)):
            base_ = os.path.basename(p)
            if os.path.isfile(p) and (base_ == 'memory.dat' or base_.startswith('SARC')) and '.secrets' not in p.replace(os.sep, '/').split('/'):
                b = open(p, 'rb').read()
                h = hashlib.sha256(b).digest()
                if b[:4] == b'JSAV' and h not in seen:
                    seen.add(h)
                    files.append(b)
    C, W2 = {}, {}
    for b in files:
        try:
            ents, secs, gaps, head, tail = M._load(b)
        except M.SaveError:
            C['not readable'] = C.get('not readable', 0) + 1
            continue
        base = M._rebuild(head, ents, secs, gaps, tail)
        rows = {(r['kind'], r['inv']): r for r in O.unlock_rows(ents, secs)}
        for n in (0, 1):
            g, o = O.garments(b, n), O.outfits(b, n)
            if not (g['ok'] and o['ok']):
                C['not the known shape'] = C.get('not the known shape', 0) + 1
                continue
            for what, ok in (('outfitwear 0 and wear_main no change', rows[('outfitwear', n)]['value'] == 0 and O.wear_main(b, n)[0] == base),
                             ('no Active / Preferred on a safe slot', int(o['active'], 16) not in O.PRESET_SLOTS and int(o['preferred'], 16) not in O.PRESET_SLOTS),
                             ('NEVER_FILLED empty', all(not s['pieces'] for s in o['slots'] if int(s['key'], 16) in O.NEVER_FILLED[n])),
                             ('garments row', rows[('garments', n)]['first'] == BASE[n])):
                W2[what] = W2.get(what, 0) + (1 if ok else 0)
            if not o['room']:
                C['no free safe slot'] = C.get('no free safe slot', 0) + 1
                continue
            gar_, pre = fresh_garment(b, n), fresh_preset(b, n)
            try:
                nb, rec = O.apply(b, n, garments=[gar_['item']] if gar_ else [], presets=[pre['i']], wear=pre['i'])
                ok = only_changed(base, nb, {O.SEC_INV, O.SEC_LOOKS}) and all_json(nb) and game_end(nb)
                ok = ok and O.SLOT_KIND[int(rec['outfits']['put'][0]['slot'], 16)] == ('set' if o['roomByKind']['set'] else 'activity')
                M.scan(nb)
                ok = ok and O.apply(nb, n, garments=[gar_['item']] if gar_ else [], presets=[pre['i']], wear=pre['i'])[0] == nb
                ok = ok and O.undo(nb, rec) == base
                b1_, r1 = O.apply(b, n, presets=[pre['i']])                   # finding 1: put, then wear it, then undo the put
                b2_, r2_ = O.apply(b1_, n, presets=[pre['i']], wear=pre['i'])
                ok = ok and refused('stale_item', O.undo, b2_, r1) and O.undo(O.undo(b2_, r2_), r1) == base
                C['ok' if ok else 'FAILED'] = C.get('ok' if ok else 'FAILED', 0) + 1
            except Exception as e:
                C['error %s' % e] = C.get('error %s' % e, 0) + 1
    entries = sum(v for k, v in C.items() if k != 'not readable')
    print('  %d distinct saves, %d character entries:' % (len(files), 2 * len(files)), C)
    print('  every entry read:', W2)
    check(not any(k.startswith('error') or k == 'FAILED' for k in C), 'wide: every character entry adds, re-adds and undoes cleanly; '
          'the put-then-wear undo is refused and LIFO is exact; presets go to a set slot first')
    check(all(v == entries - C.get('not the known shape', 0) for v in W2.values()),
          'wide: outfitwear 0 and wear_main no change, no Active / Preferred on a safe slot, Lucia\'s 85cfe63f / d7dcbfc1 empty, '
          'the garments row in place: in every entry')

print('PASS %d, FAIL %d (%.0f s)' % (len(PASSED), len(FAILED), time.monotonic() - T0))
sys.exit(1 if FAILED else 0)

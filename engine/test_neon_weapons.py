# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of engine/neon_weapons.py (0.4.0 guns: read, add, undo) on COPIES of real saves in testdata/weapons
(save01.dat ... save12.dat, neutral names; notes/weapons.md says where each came from, testdata/weapons/editor_rows.json
says who wrote each: the game, the super-save family, or our editor). No PS5, no GarlicSaves, no network, no ports;
nothing is written anywhere.

  python engine/test_neon_weapons.py            the copies in testdata/weapons
  python engine/test_neon_weapons.py --sweep    also every distinct decrypted save on this PC, read-only
                                                (editor data folder consoles/*/sessions/*/dec and Documents\\GTA VI Saves;
                                                config.json and .secrets are never opened)

The game evidence the edits use is testdata/weapons/gun_kits_pc.json (engine/build_gun_kits.py over the clean saves on
this PC: the candidate for engine/gun_kits.json). Checks, per save copy and character: the round trip (money._load +
money._rebuild gives the same bytes); the guns read (every weapons-list row, its kits, parts and ammo); a random legal
edit in the owner build (new guns with picked parts and finishes, a finish on an owned gun, ammo; trials allowed) -> the
end of the save is what the game writes (']\\r\\n}' + 2..17 zero bytes), every section parses, no other section changes,
nothing outside that character's inventory changes, every old value is kept (only the intended flags and amounts change),
the counts add up, the new Items entries come in the order gun, kit, parts, finishes, ammo, the game's invariants hold on
the touched guns, money.scan reads the result, adding again changes nothing, and undo gives back the original bytes. Then
the red-team fixes (part slots and owners, finish owners, editor rows in the game kits, fail closed, the trial gate, the
merge helpers), the research vectors V1-V3 with their exact counts, the refusals at the limits (also above the Items
limit), the history insert at every place, ammo limits, parts on an owned gun (trial), undo in every order (also two
finishes on one gun), the audit's rules one by one, and derive_game_kits. Exit 0 only when every check passed.
"""
import copy, hashlib, json, random, re, struct, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money                       # noqa: E402
import neon_weapons as nw          # noqa: E402

sys.stdout.reconfigure(errors='replace')
TD = HERE.parent / 'testdata' / 'weapons'
PASSED, FAILED = [], []
T0 = time.monotonic()
TAIL = b']\r\n}'
D = money._data
u = lambda x: x & 0xffffffff
OWNER = {'items_max_new': None, 'allow_trial': True}         # the draft plan's POLICY, owner build
USER = {'items_max_new': 5832, 'allow_trial': False}         # user build (tested.json trials_for_users false)


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def refused(code, fn, name, detail=None):
    try:
        fn()
    except nw.WeaponError as e:
        return check(e.code == code and str(e) == code and (detail is None or detail in e.detail),
                     '%s -> %s%s (got %s: %s)' % (name, code, ' [%s]' % detail if detail else '', e.code, e.detail))
    except money.SaveError as e:
        return check(False, '%s -> %s (got plain SaveError %s)' % (name, code, e))
    return check(False, '%s -> %s (nothing refused)' % (name, code))


def attempt(fn):
    """fn() -> (result, None), or (None, WeaponError code)."""
    try:
        return fn(), None
    except nw.WeaponError as e:
        return None, e.code


# ---------------- the game's end-of-save rule, on its own (as engine/test_padding.py writes it) ----------------
def json_end(b):
    n = sum(struct.unpack_from('<II', b, 8))
    e = struct.unpack_from('<IIIII', b, 16 + 20 * (n - 1))
    return e[3] + e[4] + len(TAIL)


def game_end(b):
    """']\\r\\n}' then only zero bytes, 2..17 of them: 16 * ceil((E + 2) / 16) bytes in all."""
    e = json_end(b)
    return b[e - 4:e] == TAIL and len(b) == (e + 2 + 15) // 16 * 16 and not b[e:].strip(b'\0')


def sections(b):
    n = sum(struct.unpack_from('<II', b, 8))
    ents = [struct.unpack_from('<IIIII', b, 16 + 20 * i) for i in range(n)]
    return [(e[0], b[e[3]:e[3] + e[4]]) for e in ents]


def all_parse(b):
    try:
        return all(json.loads(s) is not None for _, s in sections(b))
    except ValueError:
        return False


def inv_of(b, nth):
    ents, secs, *_ = money._load(b)
    return money._invs(secs[money._sec(ents, money.SEC_INV)])[nth]


def inv_span(txt, nth):
    return money._at(txt.decode('latin-1'), money.CODE, '$0xd3f59a5e', '$0x789bdd41', nth)


# ---------------- save variants (in memory only) ----------------
def with_inv(b, nth, fn):
    """b with inventory nth changed by fn(st), st a neon_weapons._Inv (its set_flag / set_qty ...), then rebuilt."""
    ents, secs, gaps, head, tail = money._load(b)
    i = money._sec(ents, money.SEC_INV)
    st = nw._Inv(secs[i], nth)
    fn(st)
    s2 = list(secs)
    s2[i] = st.render()
    return money._rebuild(head, [list(e) for e in ents], s2, gaps, tail)


def set_cell(b, nth, lk, col, row, value):
    """b with one cell of inventory nth written as `value` (text edit of that one token)."""
    ents, secs, gaps, head, tail = money._load(b)
    i = money._sec(ents, money.SEC_INV)
    st = nw._Inv(secs[i], nth)
    toks = list(st.toks((lk, col)))
    toks[row] = nw._tok(value)
    s2 = list(secs)
    s2[i] = nw._splice_arrays(secs[i], st.arr, {(lk, col): toks})
    return money._rebuild(head, [list(e) for e in ents], s2, gaps, tail)


def drop_rows(b, nth, guids):
    """b without the main-list rows `guids` (undo_section with a receipt that lists them: Items renumbered)."""
    ents, secs, gaps, head, tail = money._load(b)
    i = money._sec(ents, money.SEC_INV)
    rec = {'what': 'neon_weapons', 'v': nw.UNDO_VERSION, 'inv': nth, 'weapons': [], 'main': [str(g) for g in guids],
           'parents': [], 'history': [], 'flags': [], 'qty': [], 'touched': []}
    s2 = list(secs)
    s2[i] = nw.undo_section(secs[i], rec)
    return money._rebuild(head, [list(e) for e in ents], s2, gaps, tail)


# ---------------- an independent read of what an edit did ----------------
def compare(b0, b1, nth, receipt):
    """Everything the test can say about b1 = edit of b0 for inventory nth, written without neon_weapons' helpers."""
    out = []
    s0, s1 = sections(b0), sections(b1)
    if [h for h, _ in s0] != [h for h, _ in s1]:
        return ['section list changed']
    for (h, a), (_, c) in zip(s0, s1):
        if h != money.SEC_INV and a != c:
            out.append('section %08x changed' % h)
    t0 = dict(s0)[money.SEC_INV]
    t1 = dict(s1)[money.SEC_INV]
    a0, e0 = inv_span(t0, nth)
    a1, e1 = inv_span(t1, nth)
    if t0[:a0] != t1[:a1] or t0[e0:] != t1[e1:]:
        out.append('bytes outside the inventory changed')
    o, n = json.loads(t0[a0:e0]), json.loads(t1[a1:e1])
    if set(o) != set(n):
        return out + ['inventory keys changed']
    for k in o:
        if k not in (money.K_MAIN, money.K_WEAP_LIST, money.K_ITEMS, money.K_PARENTS, '$0x62edb0ef') and o[k] != n[k]:
            out.append('%s changed' % k)
    flips = {int(g): (a, c) for g, a, c in receipt['flags']}
    qtys = {int(g): (a, c) for g, a, c in receipt['qty']}
    for lk in (money.K_MAIN, money.K_WEAP_LIST):
        if list(o[lk]) != list(n[lk]):
            out.append('%s columns changed' % lk)
            continue
        guids = D(o[lk][money.K_GUID])
        for c in o[lk]:
            a, b = D(o[lk][c]), D(n[lk][c])
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    g = guids[i]
                    book = flips if c == money.K_FLAG else qtys if c == money.K_QTY else {}
                    if lk != money.K_MAIN or g not in book or book[g] != (x, y):
                        out.append('%s %s row %d changed %r -> %r' % (lk, c, i, x, y))
            if len(b) < len(a):
                out.append('%s %s lost rows' % (lk, c))
    for k in (money.K_ITEMS, money.K_PARENTS):
        a, b = D(o[k]), D(n[k])
        if b[:len(a)] != a:
            out.append('%s: an old entry changed' % k)
    ho = [x['$data'] for x in o.get('$0x62edb0ef') or []]
    hn = [x['$data'] for x in n.get('$0x62edb0ef') or []]
    if not set(ho) <= set(hn) or hn != sorted(hn) or sorted(set(hn) - set(ho)) != sorted('0x' + h for h in receipt['history']):
        out.append('history: not the old entries plus the receipt\'s, in order')
    # counts
    nw0, nw1 = len(D(o[money.K_WEAP_LIST][money.K_GUID])), len(D(n[money.K_WEAP_LIST][money.K_GUID]))
    nm0, nm1 = len(D(o[money.K_MAIN][money.K_GUID])), len(D(n[money.K_MAIN][money.K_GUID]))
    if nw1 - nw0 != len(receipt['weapons']) or nm1 - nm0 != len(receipt['main']):
        out.append('row counts differ from the receipt')
    if len(D(n[money.K_ITEMS])) - len(D(o[money.K_ITEMS])) != nw1 - nw0 + nm1 - nm0:
        out.append('Items did not grow by the new rows')
    if len(D(n[money.K_PARENTS])) - len(D(o[money.K_PARENTS])) != len(receipt['parents']):
        out.append('ParentGuids did not grow by the receipt\'s')
    new_reg = D(n[money.K_ITEMS])[len(D(o[money.K_ITEMS])):]
    # The order of the new Items entries (red-team finding 7, m54): per pick, the gun, then its kit, its parts and its
    # finishes (the main rows hanging under that gun, in row order); finishes and parts on owned guns; ammo rows last.
    par, mn = D(n[money.K_PARENTS]), n[money.K_MAIN]
    up = lambda p: par[p] if 0 <= p < len(par) else None
    mg, mp, ms = D(mn[money.K_GUID]), D(mn[money.K_PARENT]), D(mn[money.K_SLOT])
    wg = D(n[money.K_WEAP_LIST][money.K_GUID])
    new_guns = {wg[r]: r for r in range(nw0, nw1)}
    owner = {}                                   # new main row -> the new gun it hangs under (directly or via its kit)
    for r in range(nm0, nm1):
        p = up(mp[r])
        if p in new_guns:
            owner[r] = p
        else:
            k = next((x for x in range(nm0, r) if mg[x] == p), None)
            owner[r] = owner.get(k) if k is not None else None
    want, done = [], set()
    for r in range(nm0, nm1):
        g = owner[r]
        if g is not None and g not in done:
            want.append((new_guns[g] << 4) | 3)
            done.add(g)
        want.append((r << 4) | 1)
    want += [(new_guns[g] << 4) | 3 for g in new_guns if g not in done]
    ammo_new = [r for r in range(nm0, nm1) if u(ms[r]) == money.AMMO_SLOT]
    if new_reg != want or (ammo_new and ammo_new != list(range(nm1 - len(ammo_new), nm1))):
        out.append('new Items entries are not gun, kit, parts, finishes ..., ammo in order: %s' % new_reg[:6])
    # the new weapon rows: Neon Tide's template
    wl = n[money.K_WEAP_LIST]
    cont = [D(mn[money.K_GUID])[r] for r in range(len(D(mn[money.K_GUID])))
            if u(D(mn[money.K_ITEM])[r]) == money.WEAPON_CONTAINER and u(D(mn[money.K_SLOT])[r]) == money.WEAPON_CONTAINER_SLOT]
    for r in range(nw0, nw1):
        row = [D(wl[c])[r] for c in wl]
        if row[3:] != [money.OWNED_WEAPON_SLOT, 1, False, 0, 4294967295, 0, 0, u(n['$0x3e226822']), True, True, False] \
                or par[row[1]] != cont[0]:
            out.append('new weapon row %d is not the template under the container: %r' % (r, row))
    return out


def game_rules(b, nth, specs):
    """The research invariants on the touched guns, written again here: one kit in use, kits in one slot, at most one
    fitted part per slot, a finish kit has no parts, every row Qty 1, history sorted lowercase."""
    inv = inv_of(b, nth)
    fin_all = nw.catalog()['fin_all']
    m = {c: D(v) for c, v in inv[money.K_MAIN].items()}
    w = {c: D(v) for c, v in inv[money.K_WEAP_LIST].items()}
    par = D(inv[money.K_PARENTS])
    kids = {}
    for r, p in enumerate(m[money.K_PARENT]):
        kids.setdefault(par[p], []).append(r)
    bad = []
    for r, item in enumerate(w[money.K_ITEM]):
        if u(item) not in specs:
            continue
        ks = kids.get(w[money.K_GUID][r], [])
        if ks and (sum(m[money.K_FLAG][k] is True for k in ks) != 1 or len({m[money.K_SLOT][k] for k in ks}) != 1):
            bad.append('%08x kits' % u(item))
        for k in ks:
            ps = kids.get(m[money.K_GUID][k], [])
            fitted = [m[money.K_SLOT][c] for c in ps if m[money.K_FLAG][c] is True]
            if len(fitted) != len(set(fitted)):
                bad.append('%08x two fitted in a slot' % u(item))
            if u(m[money.K_ITEM][k]) in fin_all and ps:
                bad.append('%08x finish with parts' % u(item))
            if any(m[money.K_QTY][x] != 1 for x in [k] + ps):
                bad.append('%08x qty' % u(item))
    h = [x['$data'] for x in inv.get('$0x62edb0ef') or []]
    if h != sorted(h) or len(set(h)) != len(h) or any(not re.fullmatch(r'0x[0-9a-f]{8}', x) for x in h):
        bad.append('history')
    return bad


def same_but_guids(a, b):
    """Two inventories that hold the same edit written with other random guids: equal except the guid column values
    of new rows and the new ParentGuids entries (same count)."""
    for k in a:
        if k in (money.K_MAIN, money.K_WEAP_LIST):
            if set(a[k]) != set(b[k]):
                return False
            for c in a[k]:
                if c != money.K_GUID and D(a[k][c]) != D(b[k][c]):
                    return False
            if len(D(a[k][money.K_GUID])) != len(D(b[k][money.K_GUID])):
                return False
        elif k == money.K_PARENTS:
            if len(D(a[k])) != len(D(b[k])):
                return False
        elif a[k] != b.get(k):
            return False
    return True


# ---------------- a random legal edit ----------------
def random_edit(b, nth, rng, kits):
    st = nw._Inv(money._load(b)[1][money._sec(money._load(b)[0], money.SEC_INV)], nth)
    have = {}
    for g in st.guns():
        have.setdefault(g['item'], []).append(g)
    cat = nw.catalog()
    new = [w for w in cat['weapons'].values() if w['hash'] not in have and nw.kit_for(w, nth, kits)]
    picks = []
    for w in rng.sample(new, min(len(new), rng.randint(1, 3))):
        p = {'w': rng.choice([w['short'], w['id'], '%08x' % w['hash']])}
        opts = nw.part_options(w, nth, kits)
        slots = rng.sample(sorted(opts), min(len(opts), rng.randint(0, 2)))
        if slots:
            p['parts'] = [rng.choice([{'slot': '%08x' % s, 'part': '%08x' % pt}, '%08x' % pt]) if sum(pt in v for v in opts.values()) == 1
                          else {'slot': '%08x' % s, 'part': '%08x' % pt} for s in slots for pt in [rng.choice(sorted(opts[s]))]]
        fins = sorted(nw.finishes_of(w, kits))
        if fins and rng.random() < 0.6:
            p['finishes'] = [('%08x' % rng.choice(fins))]
            p['wear'] = rng.random() < 0.5
        picks.append(p)
    owned = [g for g in st.guns() if g['slot'] == nw.SLOT_OWNED and g['kitOk'] and cat['weapons'].get(g['item'])
             and set(nw.finishes_of(g['item'], kits)) - {k['item'] for k in g['kits']}]
    if owned:
        g = rng.choice(owned)
        f = rng.choice(sorted(set(nw.finishes_of(g['item'], kits)) - {k['item'] for k in g['kits']}))
        picks.append({'w': cat['weapons'][g['item']]['short'], 'finishes': ['%08x' % f], 'wear': rng.random() < 0.5})
    ammo = {}
    for a in rng.sample(sorted(h for h, x in cat['ammo'].items() if x.get('cap')), 2):
        ammo['%08x' % a] = rng.choice(['full', rng.randint(0, 400)])
    return picks, ammo


def one_save(name, b, rng, kits, quick=False):
    t = time.monotonic()
    ents, secs, gaps, head, tail = money._load(b)
    game = game_end(b)
    if game:
        check(money._rebuild(head, ents, secs, gaps, tail) == b, '%s: round trip (_load + _rebuild) gives the same bytes' % name)
    for nth in (0, 1):
        who = '%s %s' % (name, ('Lucia', 'Jason')[nth])
        g = nw.guns(b, nth)
        inv = inv_of(b, nth)
        rows = len(D(inv[money.K_WEAP_LIST][money.K_GUID]))
        n_kits = sum(len(x['kits']) for x in g['guns'])
        par = D(inv[money.K_PARENTS])
        wg = set(D(inv[money.K_WEAP_LIST][money.K_GUID]))
        raw_kits = sum(1 for p in D(inv[money.K_MAIN][money.K_PARENT]) if par[p] in wg)
        raw_ammo = sum(1 for s in D(inv[money.K_MAIN][money.K_SLOT]) if u(s) == money.AMMO_SLOT)
        check(g['ok'] and len(g['guns']) == rows and n_kits == raw_kits and len(g['ammo']) == raw_ammo
              and g['items'] == len(D(inv[money.K_ITEMS])) and json.loads(json.dumps(g)) == g,
              '%s: guns read: %d rows, %d kits, %d ammo rows, %d Items, JSON-ready' % (who, rows, n_kits, raw_ammo, g['items']))
        named = sum(1 for x in g['guns'] if x['name'])
        check(all((x['name'] is None) == (nw.weapon(x['hash']) is None) for x in g['guns']),
              '%s: %d of %d guns named from weapons.json, the rest are hashes it does not know' % (who, named, rows))
        picks, ammo = random_edit(b, nth, rng, kits)
        try:
            out, r = nw.add(b, nth, picks, ammo=ammo, kits=kits, items_max=None, allow_trial=True)
        except nw.WeaponError as e:
            check(False, '%s: random legal edit refused: %s %s (picks %s)' % (who, e.code, e.detail, picks))
            continue
        check(game_end(out), '%s: end of the save as the game writes it (%d zero bytes)' % (who, len(out) - json_end(out)))
        check(all_parse(out), '%s: every section parses' % who)
        diff = compare(b, out, nth, r)
        check(not diff, '%s: only the intended cells changed, every old value kept, Items in order %s' % (who, diff[:3]))
        touched = {int(h, 16) for h in r['touched']}
        bad = game_rules(out, nth, touched) + nw.audit(inv_of(out, nth), nth, specs=touched)
        check(not bad, '%s: game invariants on %d touched guns %s' % (who, len(touched), bad[:3]))
        try:
            sc = money.scan(out)
            ok = isinstance(sc, dict) and sc['items']
        except Exception as e:                       # noqa: BLE001 - any failure of the editor's reader is a FAIL
            ok = False
        check(ok, '%s: money.scan reads the result' % who)
        g2 = nw.guns(out, nth)
        news = [x for x in r['guns'] if x.get('new')]
        found = {x['id'] for x in g2['guns'] if x['slot'] == 'owned'}
        check(all(x['w'] in found for x in news), '%s: guns read back the %d new guns' % (who, len(news)))
        trial_ok = all(x['trial'] == bool(x['trials']) for x in r['guns']) and r['trials'] == sum(x['trial'] for x in r['guns'])
        check(trial_ok, '%s: the receipt names every trial it wrote (%d picks with trials)' % (who, r['trials']))
        for p in picks:                              # each picked part is fitted, each worn finish worn
            w = nw.weapon(p['w'])
            gun = next(x for x in g2['guns'] if x['hash'] == '%08x' % w['hash'] and x['slot'] == 'owned')
            stock = [k for k in gun['kits'] if not k['finish']]
            fitted = {(q['slot'], q['part']) for k in stock for q in k['parts'] if q['fitted']}
            for q in p.get('parts') or []:
                part = q['part'] if isinstance(q, dict) else q
                if not any(pt == part for _, pt in fitted):
                    check(False, '%s: picked part %s of %s fitted' % (who, part, w['short']))
            worn = [k['item'] for k in gun['kits'] if k['worn']]
            if p.get('wear') is True and p.get('finishes'):
                check(worn == p['finishes'], '%s: %s wears the picked finish' % (who, w['short']))
        again, r2 = nw.add(out, nth, picks, ammo=ammo, kits=kits, items_max=None, allow_trial=True)
        check(again == out and not r2['main'] and not r2['weapons'] and not r2['flags'] and not r2['qty'],
              '%s: adding the same again changes nothing' % who)
        back = nw.undo(out, r)
        check(back == b if game else nw._json_sha(back) == nw._json_sha(b), '%s: undo gives back the original %s' % (who, 'bytes' if game else 'JSON'))
        txt = secs[money._sec(ents, money.SEC_INV)]
        t2, _ = nw.edit_section(txt, nth, picks, ammo, kits, None, allow_trial=True)  # money.patch's path: other guids
        check((t2 != txt) == (out != b) and same_but_guids(money._invs(t2)[nth], inv_of(out, nth)),
              '%s: edit_section on the section text writes the same edit (only the new guids differ)' % who)
        print('  %s: +%d weapons +%d main rows, Items %d -> %d, %d flips, %d ammo, %d trial picks; undo ok' % (
            who, len(r['weapons']), len(r['main']), r['items'][0], r['items'][1], len(r['flags']), len(r['ammo']),
            r['trials']), flush=True)
    print('  %s done (%.1f s)' % (name, time.monotonic() - t), flush=True)


def load(n):
    return (TD / ('save%02d.dat' % n)).read_bytes()


def main():
    files = sorted(TD.glob('save*.dat'))
    if not check(len(files) >= 12, 'testdata/weapons holds the 12 save copies (%d found)' % len(files)):
        return
    if not check((TD / 'gun_kits_pc.json').is_file() and (TD / 'editor_rows.json').is_file(),
                 'testdata/weapons holds gun_kits_pc.json and editor_rows.json (engine/build_gun_kits.py --copies)'):
        return
    pck = json.loads((TD / 'gun_kits_pc.json').read_text(encoding='utf-8'))
    prov = json.loads((TD / 'editor_rows.json').read_text(encoding='utf-8'))
    print('== catalog', flush=True)
    cat = nw.catalog()
    W = cat['weapons'].values()
    check(cat['ok'] and len(cat['weapons']) == 114, 'weapons.json: 114 weapons')
    check(all(money.joaat(w['id']) == w['hash'] for w in W), 'every weapon hash is joaat(its id)')
    check(sum(1 for w in W if w['stock']) == 66 and sum(1 for w in W if w['stock'] and w['stock']['seen']) == 36,
          '66 stock kits, 36 seen in a game save (Neon Tide)')
    check(sum(len(p) for w in W for p in w['options'].values()) == 562,
          '562 parts (mods): Neon Tide\'s 572 less the 10 the game puts only under another weapon, in a slot this one lacks')
    check(sum(len(w['finishes']) for w in W) == 128 and sum(len(w['paid']) for w in W) == 2 and len(cat['fin_all']) == 130,
          '130 finishes: 128 offered, 2 paid-edition kept out')
    pics = [w for w in W if w['pic']]
    MICS_IDS = ('launched_rpg_homing', 'melee_bat_metal', 'melee_cleaver_01a', 'melee_crowbar_01a', 'melee_hammer_01a', 'melee_hammer_03a', 'melee_hammerlady_01', 'melee_knife_chef_01a', 'melee_knife_fillet', 'melee_knife_vegetable_01a', 'melee_machete_default', 'melee_mallethammer_01a', 'melee_pipe_01a', 'melee_shovel_01a', 'melee_shovel_02a', 'melee_sledgehammer_01a', 'melee_spade_01a', 'melee_spade_02a', 'melee_spanner_04a', 'melee_toolhammer_02a', 'melee_torquewrench_01a', 'melee_wrench_01a', 'melee_wrench_01b', 'sports_american_football_default', 'sports_american_football_mini', 'sports_basketball_default', 'sports_flying_disc_default', 'sports_golf_putter_default', 'sports_tennis_racket_default', 'sports_volleyball_default', 'tool_binoculars_hightech', 'tool_flashlight_default', 'tool_fuelcan_default')
    WIKI_IDS = ('special_flaregun_default', 'special_stungun_default', 'tool_detector_default')
    # the catalog names a gun 'weaponspec_<id>', guns() '<id>': each picture's credit, by the same lists either way
    want_credit = lambda i: ('via GTA Wiki' if i in WIKI_IDS else 'via six.mics.dev' if i in MICS_IDS else '(c) GTABase.com')
    bare = lambda i: i[len('weaponspec_'):] if i.startswith('weaponspec_') else i
    check(len(pics) == 109 and all(w['credit'] == want_credit(bare(w['id'])) for w in pics)
          and sum(1 for w in pics if w['credit'] == 'via six.mics.dev') == 33, '109 pictures, each labelled (c) GTABase.com, 3 via GTA Wiki, 33 via six.mics.dev')
    check(all(nw.ammo_type(h)['cap'] == c for h, c in money.AMMO_CAP.items()), 'ammo caps are money.AMMO_CAP (game-written full loads)')
    check(nw.ammo_for('autorifle_carbine_default')['id'] == 'ammo_rifle' and nw.ammo_for('melee_knife_default') is None,
          'ammo_for: Duke 556 -> ammo_rifle, a knife -> none')
    g1 = nw.guns(load(1), 0)['guns']
    check(all((x['credit'] == want_credit(bare(x['id']))) if x['pic'] else x['credit'] is None for x in g1)
          and any(x['pic'] for x in g1) and any(x['credit'] == '(c) GTABase.com' for x in g1),
          'guns read: every gun with a picture carries the label of its picture (GTABase.com, GTA Wiki or six.mics.dev), the others none')
    row = nw.gunkit_row(inv_of(load(1), 0), 0, pck)
    check(row and row['kind'] == 'gunkits' and row['value'] == len({x['hash'] for x in g1}) and row['max'] == row['value'] + nw.PICKS_MAX,
          'gunkit_row: the draft plan\'s edit row (value = weapon items held, max = value + %d)' % nw.PICKS_MAX)

    print('== game kits: the clean copies, and the PC\'s evidence (red-team finding 3)', flush=True)
    kinds = {k: v['kind'] for k, v in prov['copies'].items()}
    check(kinds.get('save10.dat') == 'editor' and kinds.get('save12.dat') == 'editor'
          and {k for k, v in kinds.items() if v == 'super'} == {'save02.dat', 'save03.dat', 'save04.dat'}
          and prov['copies']['save10.dat']['written_by_editor_in'] == '20261128-071353/memory.dat'
          and prov['copies']['save12.dat']['written_by_editor_in'] == '20261127-102446/SARC0002',
          'editor_rows.json: save10 and save12 are our editor\'s outputs (20261128-071353 memory.dat, 20261127-102446 '
          'SARC0002), save02-04 the super-save family: none of them is game evidence')
    clean = [(TD / k).read_bytes() for k in sorted(kinds) if kinds[k] == 'game']
    ex = {int(g) for g in prov['exclude_guids']}
    kits_c = nw.derive_game_kits(clean, 'testdata/weapons game copies', exclude_guids=ex)
    mk = kits_c['weapons'].get('weaponspec_revolver_long_default', {}).get('kits', {})
    lucia_morgan = [['0b9eb95c', '50a2b0dd'], ['37d996e1', 'a9c24858'], ['3db9c836', '547c6158'], ['3f69a34e', 'f7fbd35c'],
                    ['481d1e00', '5192b405'], ['f40c4569', 'ce4eccf2']]
    check(len(clean) == 7 and kits_c['_meta']['saves'] == 7, 'derive_game_kits reads the 7 game copies (not save02-04, 10, 12)')
    check(mk.get('0', {}).get('parts') == lucia_morgan and mk['0']['source'] == 'game',
          'derived from the game copies: Lucia\'s Morgan stock kit = the game\'s 6 parts')
    check(len(mk.get('1', {}).get('parts', [])) == 7 and ['0574a516', 'f7fbd35c'] in mk['1']['parts'] and mk['1']['source'] == 'game',
          'derived from the game copies: Jason\'s Morgan stock kit = the game\'s 7 parts, heavy barrel fitted')
    # exclude_guids: rows our editor added count as 'editor', never as 'game'
    b1 = load(1)
    sec1 = money._load(b1)[1][money._sec(money._load(b1)[0], money.SEC_INV)]
    morgan_g = [g for n in (0, 1) for g in nw._Inv(sec1, n).guns() if g['item'] == nw.weapon('revolver_long_default')['hash']]
    one = nw.derive_game_kits([b1], 'save01', exclude_guids={morgan_g[0]['guid']})
    k1, k1j = one['weapons']['weaponspec_revolver_long_default']['kits'].get('0') or {}, \
        one['weapons']['weaponspec_revolver_long_default']['kits'].get('1') or {}
    check(len(morgan_g) == 2 and k1.get('source') == 'editor' and k1.get('game_kits') == 0 and k1.get('editor_kits') == 1
          and k1.get('parts') == lucia_morgan and k1j.get('source') == 'game'
          and nw.kit_for('revolver_long_default', 0, one)['source'] == 'game_other',
          'derive_game_kits(exclude_guids): Lucia\'s Morgan of save01 marked as an editor row gives an \'editor\' kit '
          '(game_kits 0), never \'game\'; kit_for then takes Jason\'s game kit (game_other)')
    both = nw.derive_game_kits([b1], 'save01', exclude_guids={g['guid'] for g in morgan_g})
    kf = nw.kit_for('revolver_long_default', 0, both)
    check(kf['source'] == 'editor' and kf['trial'] is True and not both['weapons']['weaponspec_revolver_long_default']['parts']
          and both['_meta']['editor_rows'] == 2,
          'derive_game_kits(exclude_guids): both Morgans marked: kit_for gives the editor kit (a trial) and no part of '
          'them counts as game evidence')
    # a game set always beats an editor set, even a more common one: save01 three times with Lucia's Morgan marked as
    # editor (3 editor kits) and the other game copies (2 game kits of the same set)
    others = [(TD / k).read_bytes() for k in sorted(kinds) if kinds[k] == 'game' and k != 'save01.dat']
    mix = nw.derive_game_kits([b1, b1, b1] + others, 'mix', exclude_guids={morgan_g[0]['guid']})
    km = mix['weapons']['weaponspec_revolver_long_default']['kits']['0']
    check(km['source'] == 'game' and km['kits'] == 2 and km['game_kits'] == 2 and km['editor_kits'] == 3,
          'derive_game_kits: a set the game wrote twice beats the same set seen 3 times on editor rows (source game, '
          'game_kits 2, editor_kits 3)')
    # only FITTED parts make the kit: no derived kit holds two parts of one slot (spares stay out)
    two = [(wid, n) for doc in (kits_c, nw.derive_game_kits([b1, load(7), load(11)], 'spares')) for wid, e in doc['weapons'].items()
           for n, k in e['kits'].items() if len({s for _, s in k['parts']}) != len(k['parts'])]
    spare = sum(1 for g in nw.guns(b1, 0)['guns'] + nw.guns(load(7), 0)['guns'] for k in g['kits'] for p in k['parts']
                if not p['fitted'])
    check(not two and spare > 0, 'derive_game_kits: the kits hold fitted parts only, one per slot (%d spare parts in the '
                                 'game copies stay out)' % spare)
    # Neon Tide's stock set, once the game wrote it, beats a more common set (often the player's own upgraded gun)
    money._RNG = random.Random(5)
    nt_duke = nw.add(b1, 0, [{'w': 'autorifle_carbine_default'}], kits=pck)[0]
    up_duke = nw.add(b1, 0, [{'w': 'autorifle_carbine_default', 'parts': ['dcc9b6e9']}], kits=pck)[0]
    dd = nw.derive_game_kits([nt_duke, up_duke, up_duke], 'duke')['weapons']['weaponspec_autorifle_carbine_default']['kits']['0']
    check(dd['neon_stock'] is True and dd['kits'] == 1 and dd['sets'] == 2,
          'derive_game_kits: Neon Tide\'s stock set seen once beats another set seen twice (neon_stock true)')
    # the PC's evidence (gun_kits_pc.json): 126 clean saves, editor rows apart
    m = pck['_meta']
    check(m['saves'] == 126 and m['distinct_saves'] == 149 and m['super_family_saves'] == 12 and m['editor_output_saves'] == 11,
          'gun_kits_pc.json: 126 clean of 149 distinct saves (12 super family and 11 editor outputs left out by sha256)')
    editor_only = sorted('%s:%s' % (wid[len('weaponspec_'):], n) for wid, e in pck['weapons'].items()
                         for n, k in e['kits'].items() if k['source'] == 'editor')
    check(editor_only == ['launched_grenade_default:0', 'launched_grenade_default:1', 'launched_rpg_default:0',
                          'launched_rpg_default:1', 'melee_knife_combat:0', 'melee_knife_combat:1', 'melee_knife_survival:0',
                          'melee_knife_switchblade:0', 'melee_knife_switchblade:1', 'pistol_polymer_auto:0',
                          'pistol_polymer_auto:1', 'tacrifle_sporting_default:0', 'tacrifle_sporting_default:1'],
          'gun_kits_pc.json: the 13 kits seen only on rows that are not the game\'s (our Tier 1 copies of the donor: the 3 '
          'knives, RPG, grenade launcher, K17 auto; the donor\'s own sporting rifle) are labelled editor (%d)' % len(editor_only))
    pm = pck['weapons']['weaponspec_revolver_long_default']['kits']
    check(pm['0']['parts'] == lucia_morgan and pm['0']['game_kits'] == 68 and len(pm['1']['parts']) == 7 and pm['1']['game_kits'] == 71,
          'gun_kits_pc.json: the Morgan 68x the 6-part set for Lucia, 71x the 7-part set for Jason (game rows only)')
    duke = pck['weapons']['weaponspec_autorifle_carbine_default']['kits']['0']
    nt = sorted(['%08x' % p, '%08x' % s] for p, s in nw.weapon('autorifle_carbine_default')['stock']['parts'])
    check(duke['parts'] == nt and duke['neon_stock'] is True and duke['source'] == 'game' and pm['0']['neon_stock'] is False,
          'gun_kits_pc.json: Lucia\'s Duke 556 stock kit = Neon Tide\'s 10 parts (the game wrote that set); the Morgan\'s is '
          'the game\'s own')
    src = {}
    for w in W:
        for n in (0, 1):
            k = nw.kit_for(w, n, pck)
            src.setdefault(k['source'] if k else None, set()).add((w['short'], n))
    check({s: len(v) for s, v in src.items()} == {'game': 105, 'game_other': 1, 'seen': 14, 'editor': 10, 'trial': 8, None: 90}
          and ('melee_knife_survival', 0) in src['game_other'] and ('melee_knife_switchblade', 0) in src['editor'],
          'kit_for over gun_kits_pc.json: 105 game, 1 game_other (Lucia\'s survival knife), 14 seen, 10 editor, 8 trial, '
          '90 none (%s)' % {s: len(v) for s, v in src.items()})
    check(nw.kit_for('revolver_long_default', 0, pck)['source'] == 'game' and nw.kit_for('revolver_long_default', 0, {})['source'] == 'trial'
          and nw.kit_for('melee_knife_switchblade', 0, pck)['trial'] is True and nw.kit_for('revolver_long_default', 0, pck)['trial'] is False,
          'kit_for: game kit first, Neon Tide\'s trial kit only without it; editor kits carry trial')

    print('== part slots and finish owners from the game\'s rows (red-team findings 1, 2)', flush=True)
    evidence(pck)
    print('== fail closed and the trial gate (red-team finding 5)', flush=True)
    gate(pck)
    print('== merge helpers: policy, Tier 1 history, template (red-team findings 4, 6)', flush=True)
    merge(pck)

    print('== every save copy, both characters (owner build)', flush=True)
    money._RNG = random.Random(20261201)
    rng = random.Random(4)
    for f in files:
        one_save(f.name, f.read_bytes(), rng, pck)

    print('== research vectors', flush=True)
    vectors(pck)
    print('== refusals and limits', flush=True)
    refusals(pck)
    print('== Items limit: every branch, also above the limit (red-team finding 7)', flush=True)
    limits(pck)
    print('== history, ammo, owned parts, undo order', flush=True)
    more(pck)
    print('== audit: each rule on a hand-broken inventory (red-team finding 7)', flush=True)
    audit_rules()
    if '--sweep' in sys.argv:
        sweep(pck)


def counts(b, nth):
    inv = inv_of(b, nth)
    return (len(D(inv[money.K_WEAP_LIST][money.K_GUID])), len(D(inv[money.K_MAIN][money.K_GUID])), len(D(inv[money.K_PARENTS])),
            len(inv.get('$0x62edb0ef') or []), len(D(inv[money.K_ITEMS])))


def evidence(pck):
    """Findings 1 and 2: Neon Tide's part slots, part owners and finish owners against the game's rows."""
    gk = nw.game_kits(pck)
    raw = json.loads((HERE / 'neon' / 'weapons.json').read_text(encoding='utf-8'))
    # The rule, written again here, on the RAW Neon Tide table finds exactly the static corrections of the catalog.
    moves, drops, unseen = {}, {}, set()
    for x in raw['weapons']:
        w = nw.weapon(x['id'])
        seen = (gk.get(w['hash']) or {}).get('parts') or set()
        slots_w = {u(mo['slot']) for mo in x.get('mods') or []} | {s for s, _ in seen} | {
            u(p['slot']) for p in ((x.get('stock') or {}).get('parts') or [])}
        for mo in x.get('mods') or []:
            slot, part = u(mo['slot']), u(mo['part'])
            if (slot, part) in seen or part not in gk.part_index:
                continue
            here = sorted(s for h, s in gk.part_index[part] if h == w['hash'])
            sib = sorted({s for h, s in gk.part_index[part]} & slots_w)
            if here or (sib and sib != [slot]):
                moves[(w['short'], part)] = (slot, here or sib)
            elif sib:
                unseen.add((w['short'], part))
            else:
                drops[(w['short'], part)] = sorted(nw.weapon(h)['short'] for h, s in gk.part_index[part])
    cdot = ('smg_compact_default', 0x5ed6296c)
    check(moves == {k: (v[0], [v[1]]) for k, v in nw.PART_MOVES.items() if k != cdot},
          'evidence: the parts the game writes in another slot of the same gun are exactly PART_MOVES (%d: Duke 556 Dot, '
          'VF-G1 Holo, PDW Holo, all in Optic)' % len(moves))
    check(cdot[1] not in gk.part_index and nw.PART_MOVES[cdot] == (0x0bd4da2f, 0xff43f038),
          'evidence: no clean game row holds the VF5 compact \'Dot\' 0x5ed6296c; PART_MOVES puts it in Optic on the 7 '
          'super-family rows (every row anywhere), as a Trial')
    check(drops == {k: [v] for k, v in nw.PART_DROPS.items()},
          'evidence: the parts the game writes only under another gun, in a slot this gun lacks, are exactly PART_DROPS '
          '(%d, each under its _short variant)' % len(drops))
    check(unseen == nw.PART_UNSEEN, 'evidence: the parts the game writes only under the _short variant, in a slot both '
                                    'have, are exactly PART_UNSEEN (%d: kept, but a Trial)' % len(unseen))
    check(sorted(nw.weapon(h)['short'] for h in gk.fin_index.get(0x65761b58, ())) == ['melee_bat_metal']
          and all(not (gk.fin_index.get(k) or set()) or nw.weapon(nw.catalog()['fin_info'][k]['owner'])['hash'] in gk.fin_index[k]
                  for k in nw.catalog()['fin_all']),
          'evidence: every finish the game wrote sits under its catalog weapon now; Bae-Luxe\'s Bat only under the Aluminum Bat')
    fixes = nw.catalog()['fixes']
    check(len(fixes) == 19 and sum(f[0] == 'part_moved' for f in fixes) == 4 and sum(f[0] == 'part_dropped' for f in fixes) == 10
          and sum(f[0] == 'part_unseen' for f in fixes) == 4
          and ['finish_moved', 'melee_bat_default', '65761b58', 'melee_bat_metal'] in fixes,
          'catalog(): 19 corrections applied to weapons.json at load (4 slot moves, 10 drops, 4 seen flags, 1 finish owner)')
    for short, part in sorted(nw.PART_UNSEEN):
        o = nw.part_options(short, 0, pck)
        o0 = nw.part_options(short, 0, {})
        check(any(part in ps and ps[part]['trial'] for ps in o.values()) and any(part in ps and ps[part]['trial'] for ps in o0.values()),
              '%s part %08x (game rows: only on the _short): offered, but a Trial with and without game evidence' % (short, part))
    def kinds_of_options():
        c = {'game': 0, 'neon': 0, 'trial': 0}
        for w in nw.catalog()['weapons'].values():
            o = nw.part_options(w, 0, pck)
            for s, ps in w['options'].items():
                for p in ps:
                    v = next((o[x][p] for x in o if p in o[x]), None)
                    if v:
                        c['game' if v['game'] else 'trial' if v['trial'] else 'neon'] += 1
        return c
    before = kinds_of_options()
    nw.NT_SEEN_CLEARS_TRIAL = False
    try:
        after = kinds_of_options()
    finally:
        nw.NT_SEEN_CLEARS_TRIAL = True
    check(before == {'game': 335, 'neon': 222, 'trial': 5} and after == {'game': 335, 'neon': 0, 'trial': 227},
          'the 562 mods: 335 held by game rows, 222 only seen by Neon Tide (no trial: the plan\'s rule), 5 trials; '
          'NT_SEEN_CLEARS_TRIAL=False makes the 222 trials too (%s %s)' % (before, after))
    cd = nw.part_options('smg_compact_default', 0, pck)
    check(cd.get(0xff43f038, {}).get(0x5ed6296c, {}).get('trial') is True and 0x5ed6296c not in cd.get(0x0bd4da2f, {}),
          'VF5 compact \'Dot\' 0x5ed6296c: in Optic 0xff43f038, not in Sight 0x0bd4da2f, and a Trial (only the _short\'s rows)')
    b1, b2, b5 = load(1), load(2), load(5)
    duke = 'autorifle_carbine_default'
    add = lambda b, nth, picks, **kw: nw.add(b, nth, picks, kits=pck, **kw)
    # Duke 556 'Dot' 0x8d379dbb: the game puts it in the Optic slot 0xa801cf6d, never in Sight 0x0b2c9ad2
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': duke, 'parts': [{'slot': '0b2c9ad2', 'part': '8d379dbb'}]}]),
            'Duke 556 \'Dot\' 0x8d379dbb in the Sight slot (Neon Tide\'s listing; no game row puts it there)')
    out, r = add(b1, 0, [{'w': duke, 'parts': [{'slot': 'a801cf6d', 'part': '8d379dbb'}]}])
    gun = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == duke)
    fitted = {(p['slot'], p['part']) for p in gun['kits'][0]['parts'] if p['fitted']}
    check(r['guns'][0]['parts'] == [['a801cf6d', None, '8d379dbb']] and ('a801cf6d', '8d379dbb') in fitted
          and ('0b2c9ad2', '87b76fad') in fitted and r['guns'][0]['trial'] is False and nw.undo(out, r) == b1,
          'Duke 556 \'Dot\' in the Optic slot: added beside the stock iron sight (kept), no trial (8 game rows); undo exact')
    out2, r2 = add(b1, 0, [{'w': duke, 'parts': ['8d379dbb']}])
    check(r2['guns'][0]['parts'] == r['guns'][0]['parts'], 'Duke 556 \'Dot\' by part alone resolves to the Optic slot')
    off = next(x for x in nw.offer(b1, 0, pck)['weapons'] if x['id'] == duke)
    where = {s['slot'] for s in off['parts'] for o in s['options'] if o['id'] == '8d379dbb'}
    check(where == {'a801cf6d'} and all(not o['trial'] for s in off['parts'] if s['slot'] == 'a801cf6d' for o in s['options']
                                        if o['id'] == '8d379dbb'),
          'offer(): the Duke\'s \'Dot\' 0x8d379dbb is listed in Optic only, without Trial')
    o0 = nw.part_options(duke, 0, {})
    check(o0[0xa801cf6d][0x8d379dbb]['trial'] is True and 0x8d379dbb not in o0.get(0x0b2c9ad2, {}),
          'without game evidence the moved part is in Optic but a Trial: Neon Tide\'s seen flag was about the wrong slot')
    for short, part in (('autorifle_special_default', 0xa774730f), ('smg_combatpdw_default', 0x0a128596)):
        old, new = nw.PART_MOVES[(short, part)]
        o = nw.part_options(short, 0, pck)
        check(part in o.get(new, {}) and part not in o.get(old, {}) and not o[new][part]['trial'],
              '%s \'Holo\' %08x: in Optic %08x (game rows), not in Sight %08x' % (short, part, new, old))
    # parts Neon Tide gave the _default gun but the game writes only under its _short variant
    left = [(short, part) for (short, part) in sorted(nw.PART_DROPS) for o in [nw.part_options(short, 0, pck)]
            if any(part in ps for ps in o.values())]
    check(not left, 'none of the 10 dropped parts is offered for its _default gun %s' % left)
    refused('not_in_catalog', lambda: add(b5, 0, [{'w': 'shotgun_sbs_default', 'parts': ['e45a9c68']}], allow_trial=True),
            'shotgun_sbs_default with \'Sawed\' 0xe45a9c68 (84 game rows, all under shotgun_sbs_short)')
    o_short = nw.part_options('shotgun_sbs_short', 0, pck)
    check(any(0xe45a9c68 in ps and not ps[0xe45a9c68]['trial'] for ps in o_short.values()),
          '\'Sawed\' 0xe45a9c68 is a part of shotgun_sbs_short (its game kit), no trial')
    # finish owners: Bae-Luxe's Bat 0x65761b58 belongs to the Aluminum Bat
    check(0x65761b58 in nw.finishes_of('melee_bat_metal', pck) and 0x65761b58 not in nw.finishes_of('melee_bat_default', pck)
          and 0x65761b58 in nw.finishes_of('melee_bat_metal', {}) and 0x65761b58 not in nw.finishes_of('melee_bat_default', {}),
          'finishes_of: Bae-Luxe\'s Bat is the Aluminum Bat\'s (with and without game evidence), not the Baseball Bat\'s')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'melee_bat_default', 'finishes': ['65761b58'], 'wear': True}], allow_trial=True),
            'Bae-Luxe\'s Bat on a new Baseball Bat (no game row holds that pairing)', detail='melee_bat_metal')
    for name, b in (('save02', b2), ('save07', load(7))):
        bat = next(x for x in nw.guns(b, 0)['guns'] if x['id'] == 'melee_bat_metal')
        bl = next(k for k in bat['kits'] if k['item'] == '65761b58')
        check(bl['finish'] is True and bl['name'] == "Bae-Luxe's Bat" and bat['worn'] == "Bae-Luxe's Bat",
              '%s Lucia: guns() reads the Aluminum Bat\'s worn Bae-Luxe kit as a finish, by name' % name)
    refused('wear_unclear', lambda: add(b2, 0, [{'w': 'melee_bat_metal', 'wear': 'stock'}]),
            'wear \'stock\' on an Aluminum Bat whose kits are all finishes (it has no stock kit to go back to)')
    out, r = add(b2, 0, [{'w': 'melee_bat_metal', 'wear': 'db02c2bc'}])
    bat = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'melee_bat_metal')
    check(bat['worn'] == 'Buntosaurus Bat' and len(r['flags']) == 2 and not r['main'] and r['guns'][0]['trial'] is False
          and nw.undo(out, r) == b2, 'save02 Lucia: wearing the Aluminum Bat\'s other owned finish is two flips, no trial; undo exact')
    # an Aluminum Bat without Bae-Luxe (save07 Lucia's, its one kit made the Buntosaurus kit): Bae-Luxe may be added
    b7 = load(7)
    st7 = nw._Inv(money._load(b7)[1][money._sec(money._load(b7)[0], money.SEC_INV)], 0)
    bat7 = next(g for g in st7.guns() if g['item'] == nw.weapon('melee_bat_metal')['hash'])
    v7 = set_cell(b7, 0, money.K_MAIN, money.K_ITEM, bat7['kits'][0]['row'], 0xdb02c2bc)
    out, r = add(v7, 0, [{'w': 'melee_bat_metal', 'finishes': ['65761b58'], 'wear': True}], allow_trial=True)
    bat = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'melee_bat_metal')
    check(bat['worn'] == "Bae-Luxe's Bat" and r['guns'][0]['finishes'] == ['65761b58'] and r['guns'][0]['trials'] == ['finish:65761b58']
          and nw.undo(out, r) == v7, 'Bae-Luxe\'s Bat added to and worn on an Aluminum Bat: allowed (a finish is a trial until '
                                     'tested.json lists it); undo exact')
    candy = nw.finishes_of('melee_bat_default', pck).get(0x6267136c)
    check(candy and candy['game'] is False, 'Candy Suxxx Bat: no game row holds it (only our editor\'s), so its owner stays '
                                            'Neon Tide\'s guess, game False (a Trial)')
    # The same rules on evidence the static tables do not cover (a made-up gun_kits.json): the rule itself decides.
    syn = copy.deepcopy(pck)
    dk = syn['weapons']['weaponspec_autorifle_carbine_default']
    dk['parts'] = [x for x in dk['parts'] if x[1] != '799a1cb0']                  # Duke 'Holo' 799a1cb0: not under the Duke
    syn['weapons']['weaponspec_pistol_military_default']['parts'].append(['12345678', '799a1cb0'])   # only in an ES9 slot
    dk['parts'] = [x for x in dk['parts'] if x[1] != 'bac978de']                  # Duke 'Dot' bac978de: only under the
    syn['weapons']['weaponspec_autorifle_special_default']['parts'].append(['a801cf6d', 'bac978de'])  # VF-G1, in a Duke slot
    syn['weapons']['weaponspec_autorifle_carbine_default']['finishes'] = [
        x for x in dk['finishes'] if x != '00e292b5']                            # GRX 556: only under the W-10
    syn['weapons']['weaponspec_smg_micro_default']['finishes'].append('00e292b5')
    dk['parts'] = [x for x in dk['parts'] if x[1] != 'e33d26b3'] + [['a801cf6d', 'e33d26b3']]   # Sight 'Regular 2': Optic
    syn['weapons']['weaponspec_autorifle_special_default']['parts'].append(['9d37d1a6', 'e33d26b3'])  # and on the VF-G1
    so = nw.part_options('autorifle_carbine_default', 0, syn)
    check(so.get(0xa801cf6d, {}).get(0xe33d26b3) == {'name': 'Regular 2', 'trial': False, 'game': True}
          and 0xe33d26b3 not in so.get(0x0b2c9ad2, {}) and 0xe33d26b3 not in so.get(0x9d37d1a6, {}),
          'made-up evidence: a part the game holds in another slot of this gun moves there, no trial (and only there, '
          'though a sibling gun holds it in a third slot)')
    check(not any(0x799a1cb0 in ps for ps in so.values()), 'made-up evidence: a part the game holds only under another gun, '
                                                           'in a slot this gun lacks, is left out')
    check(so.get(0xa801cf6d, {}).get(0xbac978de, {}).get('trial') is True, 'made-up evidence: a part the game holds only under '
                                                                          'another gun, in a slot this gun has too, stays as a Trial')
    check(0x00e292b5 not in nw.finishes_of('autorifle_carbine_default', syn)
          and nw.finishes_of('smg_micro_default', syn).get(0x00e292b5, {}).get('game') is True,
          'made-up evidence: a finish the game puts only under another gun moves to that gun')


def gate(pck):
    """Finding 5: no game evidence -> nothing new is built; trials need allow_trial (the owner build)."""
    b1, b2 = load(1), load(2)
    saved = nw._engine_dir
    nw._engine_dir = lambda: str(TD / 'no-such-folder')     # engine/gun_kits.json and tested.json absent
    nw._GAME_KITS.clear()
    nw._TESTED.clear()
    try:
        gk = nw.game_kits()
        check(gk.ok is False and gk.source == 'missing' and gk == {}, 'game_kits(): no engine/gun_kits.json -> ok False (fail closed)')
        check(nw.gunkit_row(inv_of(b1, 0), 0) is None and nw.gunkit_row(inv_of(b1, 0), 0, {}) is not None,
              'gunkit_row: None without gun_kits.json (the page offers nothing); an explicit kits argument overrides')
        refused('catalog_missing', lambda: nw.add(b2, 0, [{'w': 'revolver_long_default'}]),
                'a new gun without gun_kits.json (it would be Neon Tide\'s 4-part TRIAL Morgan)')
        refused('catalog_missing', lambda: nw.add(b1, 0, [{'w': 'pistol_military_default', 'finishes': ['f823d5f4']}], allow_trial=True),
                'a new finish row without gun_kits.json')
        out, r = nw.add(b1, 0, [{'w': 'shotgun_pumpaction_default', 'wear': 'stock'}], ammo={'ammo_rifle': 300})
        check(len(r['flags']) == 2 and r['ammo'] and nw.undo(out, r) == b1,
              'without gun_kits.json a wear switch of owned kits and ammo still work (no new kit rows)')
        off = nw.offer(b2, 0)
        check(off['ok'] is False and off['why'] == 'catalog' and not any(x['addable'] for x in off['weapons']),
              'offer(): without gun_kits.json ok False, why \'catalog\', nothing addable')
        out, r = nw.add(b2, 0, [{'w': 'revolver_long_default'}], kits={}, allow_trial=True)
        check(r['guns'][0]['source'] == 'trial' and r['guns'][0]['rows'] == 6 and r['guns'][0]['trials'] == ['kit:trial'],
              'kits={} (the owner\'s explicit override): Neon Tide\'s 4-part TRIAL Morgan, named as a trial in the receipt')
        refused('trial_not_allowed', lambda: nw.add(b2, 0, [{'w': 'revolver_long_default'}], kits={}),
                'the same without allow_trial (user build)')
    finally:
        nw._engine_dir = saved
        nw._GAME_KITS.clear()
        nw._TESTED.clear()
    add = lambda b, nth, picks, **kw: nw.add(b, nth, picks, kits=pck, **kw)
    # user build (allow_trial False): game kits and game-seen parts pass, trials are refused
    out, r = add(b2, 0, [{'w': 'revolver_long_default', 'parts': ['0574a516']}])
    check(r['guns'][0]['source'] == 'game' and r['guns'][0]['trial'] is False and r['trials'] == 0,
          'user build: the Morgan from Lucia\'s game kit with the game-seen heavy barrel is no trial')
    refused('trial_not_allowed', lambda: add(b1, 0, [{'w': 'melee_knife_switchblade'}]), 'user build: an editor kit (switchblade)',
            detail='kit:editor')
    refused('trial_not_allowed', lambda: add(b1, 0, [{'w': 'melee_knife_survival'}]), 'user build: Lucia\'s survival knife '
            'from Jason\'s game kit (game_other)', detail='kit:game_other')
    refused('trial_not_allowed', lambda: add(b1, 0, [{'w': 'heavy_gpmg_default'}]), 'user build: Neon Tide\'s trial kit',
            detail='kit:trial')
    out, r = add(b1, 0, [{'w': 'melee_knife_switchblade'}], allow_trial=True)
    check(r['guns'][0]['source'] == 'editor' and r['guns'][0]['trials'] == ['kit:editor'] and nw.summary(r)['trials'] == 1,
          'owner build: the editor kit is written and the receipt and summary name it a trial')
    bull = nw.weapon('autorifle_bullpup_default')
    opts = nw.part_options(bull, 0, pck)
    tp = next((s, p) for s, ps in sorted(opts.items()) for p, v in sorted(ps.items()) if v['trial'])
    refused('trial_not_allowed', lambda: add(b1, 0, [{'w': bull['short'], 'parts': [{'slot': '%08x' % tp[0], 'part': '%08x' % tp[1]}]}]),
            'user build: a trial part (%08x on the %s, no game row)' % (tp[1], bull['name']), detail='part:%08x' % tp[1])
    out, r = add(b1, 0, [{'w': bull['short'], 'parts': [{'slot': '%08x' % tp[0], 'part': '%08x' % tp[1]}]}],
                 tested={'parts': {'%08x' % tp[1]: '2026-12-01, test'}})
    check(r['guns'][0]['trial'] is False, 'user build: the same part once tested.json lists it')
    grx = [{'w': 'autorifle_carbine_default', 'finishes': ['00e292b5'], 'wear': True}]
    refused('trial_not_allowed', lambda: add(load(3), 0, grx), 'user build: GRX 556 on Lucia\'s Duke 556 (a finish is a '
            'trial until tested)', detail='finish:00e292b5')
    out, r = add(load(3), 0, grx, tested={'finishes': {'00e292b5': '2026-12-02, W1 passed, memory.dat'}})
    check(r['guns'][0]['trial'] is False and len(r['main']) == 1, 'user build: GRX 556 once tested.json lists it')
    v1 = [{'w': 'autorifle_carbine_default', 'parts': ['dcc9b6e9'], 'finishes': ['00e292b5'], 'wear': True}]
    refused('trial_not_allowed', lambda: add(b1, 0, v1), 'user build: a new Duke 556 wearing GRX 556 (untested finish)',
            detail='finish:00e292b5')
    out, r = add(b1, 0, v1, tested={'finishes': {'00e292b5': 'x'}})
    check(r['guns'][0]['new'] and r['guns'][0]['trial'] is False, 'user build: the same new Duke 556 once tested.json '
                                                                  'lists GRX 556')
    out, r = add(b1, 0, [{'w': 'shotgun_pumpaction_default', 'wear': 'stock'}])
    check(len(r['flags']) == 2 and r['trials'] == 0, 'user build: wearing an owned kit again is no trial')
    slot, part, _ = owned_part_pick(b1, pck)
    refused('trial_not_allowed', lambda: add(b1, 0, [{'w': 'pistol_military_default', 'parts': [{'slot': '%08x' % slot,
            'part': '%08x' % part}]}], owned_parts=True), 'user build: parts on an owned gun (owned_parts, our own M4 trial)',
            detail='owned_parts')
    off = nw.offer(b1, 0, pck)
    sw = next(x for x in off['weapons'] if x['id'] == 'melee_knife_switchblade')
    morgan = next(x for x in nw.offer(b2, 0, pck)['weapons'] if x['id'] == 'revolver_long_default')
    check(off['ok'] and sw['kit'] == 'editor' and sw['kitTrial'] is True and morgan['kitTrial'] is False
          and nw.offer(b1, 0, pck, tested={'kits': {'melee_knife_switchblade': 'x'}})['weapons'][
              [x['id'] for x in off['weapons']].index('melee_knife_switchblade')]['kitTrial'] is False,
          'offer(): kitTrial for editor kits, none for game kits, none once tested.json lists the gun')


def merge(pck):
    """Findings 4 and 6: the policy reaches the Items ceiling, Tier 1 history only for owned-slot guns, template cells."""
    check(nw.policy_items_max(None) == 5832 and nw.policy_items_max({}) == 5832 and nw.policy_items_max(USER) == 5832
          and nw.policy_items_max(OWNER) is None and nw.policy_items_max({'items_max_new': 'x'}) == 5832
          and nw.policy_items_max({'items_max_new': True}) == 5832,
          'policy_items_max: user build 5,832, owner build none, no policy or a bad value 5,832 (fail closed)')
    check(nw.policy_allow_trial(None) is False and nw.policy_allow_trial(USER) is False and nw.policy_allow_trial(OWNER) is True
          and nw.policy_allow_trial({'allow_trial': 1}) is False, 'policy_allow_trial: only an explicit True')
    b2 = load(2)
    ents, secs, gaps, head, tail = money._load(b2)
    i = money._sec(ents, money.SEC_INV)
    txt = secs[i]
    inv = money._invs(txt)[0]
    tier1 = money._weapon_catalog(0)
    have = money._weapons_owned(inv)
    morgan = nw.weapon('revolver_long_default')['hash']
    lack = [k for k, w in enumerate(tier1) if w['item'] not in have and w['item'] != morgan]
    used = money._used_guids(money._invs(txt))
    t1, n1 = money._add_weapons(txt, 0, lack, used)
    items1 = len(D(money._invs(t1)[0][money.K_ITEMS]))
    # the Morgan from Lucia's game kit plus a 'Dot' in the slot her kit lacks (Neon Tide saw it, no game row says
    # otherwise: no trial): +9
    pick = {0: [{'w': 'revolver_long_default', 'parts': [{'slot': 'e6dba98b', 'part': '2af45265'}]}]}
    check(n1 >= 1 and items1 == 5824, 'save02 Lucia: Tier 1 copies the %d guns she lacks: Items 5,786 -> %d' % (n1, items1))
    refused('items_limit', lambda: nw.patch_gunkits(t1, pick, USER, kits=pck),
            'user build: a gunkits pick (+9, no trial) after the Tier 1 guns of the same patch: %d -> %d, above 5,832'
            % (items1, items1 + 9))
    refused('items_limit', lambda: nw.patch_gunkits(t1, pick, None, kits=pck), 'no policy: the user build\'s ceiling')
    t2, log = nw.patch_gunkits(t1, pick, OWNER, kits=pck)
    check(log and log[0]['what'] == 'gunkits' and log[0]['items'] == [items1, items1 + 9] and log[0]['receipt']['guns'][0]['new']
          and log[0]['trials'] == 0, 'owner build: the same is written (Items %d -> %d) and logged with its receipt' % (items1, items1 + 9))
    t3, log = nw.patch_gunkits(txt, pick, USER, kits=pck)
    check(log[0]['items'] == [5786, 5795], 'user build: the gunkits pick alone (5,786 -> 5,795) is under the ceiling')
    t4, log = nw.patch_gunkits(t1, {0: [{'w': 'revolver_long_default'}]}, USER, kits=pck)
    check(log[0]['items'] == [items1, 5832], 'user build: Tier 1 then the plain Morgan (+8) ends at exactly 5,832: allowed')
    # Tier 1 history: only weapons with an owned-slot row get an entry
    b1 = load(1)
    ents, secs, gaps, head, tail = money._load(b1)
    i = money._sec(ents, money.SEC_INV)
    txt = secs[i]
    inv = money._invs(txt)[0]
    have = money._weapons_owned(inv)
    tier1 = money._weapon_catalog(0)
    lack = [k for k, w in enumerate(tier1) if w['item'] not in have]
    t1, n1 = money._add_weapons(txt, 0, lack, money._used_guids(money._invs(txt)))
    slots = {w['item']: u(w['row'][money.K_SLOT]) for w in (tier1[k] for k in lack)}
    owned = sorted(h for h, s in slots.items() if s == nw.SLOT_OWNED)
    other = sorted(h for h, s in slots.items() if s != nw.SLOT_OWNED)
    hist0 = {int(x['$data'], 16) for x in inv['$0x62edb0ef']}
    t2, added = nw.history_insert(t1, 0, [w['item'] for w in (tier1[k] for k in lack)])
    check(other and owned and {int(x, 16) for x in added} == set(owned) - hist0 and not set(other) & {int(x, 16) for x in added},
          'history_insert after Tier 1: entries for the %d owned-slot guns only, none for the %d thrown/storage/tool ones'
          % (len(set(owned) - hist0), len(other)))
    inv1, inv2 = money._invs(t1)[0], money._invs(t2)[0]
    check(nw.history_problems(inv, inv2) == [] and nw.history_problems(inv, inv1) == [],
          'history_problems (for _verify_unlocks): entries only added, in order, each for an owned-slot gun: fine')
    st = nw._Inv(t1, 0)
    st._hist_add = [other[0]]
    bad = money._invs(st.render())[0]
    check(any('no owned-slot row' in x for x in nw.history_problems(inv, bad)),
          'history_problems: an entry for a weapon with no owned-slot row is refused')
    gone = copy.deepcopy(inv)
    gone['$0x62edb0ef'] = gone['$0x62edb0ef'][1:]
    shuffled = copy.deepcopy(inv)
    shuffled['$0x62edb0ef'] = shuffled['$0x62edb0ef'][::-1]
    upper = copy.deepcopy(inv)
    upper['$0x62edb0ef'][0] = {'$data': upper['$0x62edb0ef'][0]['$data'].upper().replace('0X', '0x')}
    check(nw.history_problems(inv, gone) and nw.history_problems(inv, shuffled) and nw.history_problems(inv, upper),
          'history_problems: an entry taken out, a list out of order, an upper-case entry are refused')
    # template cells for the Tier 1 copy path: every owned-slot donor row ends as the template
    for n in (0, 1):
        rows = [w['row'] for w in money._weapon_catalog(n) if u(w['row'][money.K_SLOT]) == nw.SLOT_OWNED]
        tc = nw.template_cells(n)
        off = sum(1 for r in rows if any(r.get(c) != v for c, v in tc.items()))
        fixed = [dict(r, **tc) for r in rows]
        check(rows and off and all(all(r[c] == v for c, v in tc.items()) for r in fixed)
              and tc['$0x0882cd47'] is True and tc['$0x37cd3fc1'] == money.INVENTORY_ID[n],
              'template_cells(%d): %d of %d owned-slot donor rows differ from Neon Tide\'s template today; row.update(template_'
              'cells) makes all of them the template ($0x0882cd47 true included)' % (n, off, len(rows)))


def vectors(kits):
    money._RNG = random.Random(1)
    b1 = load(1)
    c0 = counts(b1, 0)
    out, r = nw.add(b1, 0, [{'w': 'autorifle_carbine_default', 'parts': ['dcc9b6e9'], 'finishes': ['00e292b5'], 'wear': True}],
                    ammo={'ammo_rifle': 300}, kits=kits, allow_trial=True)
    c1 = counts(out, 0)
    hist = [x['$data'] for x in inv_of(out, 0)['$0x62edb0ef']]
    i = hist.index('0x298d4e30')
    rifle = [x for x in nw.guns(out, 0)['ammo'] if x['id'] == 'ammo_rifle']
    check(c0 == (18, 4413, 2110, 13, 4511) and c1 == (19, 4425, 2112, 14, 4524) and hist[i - 1] < '0x298d4e30' < hist[i + 1]
          and rifle and rifle[0]['qty'] == 300 and r['ammo'] == [{'ammo': 'ammo_rifle', 'from': 224, 'to': 300}]
          and len(b1) == 1712256 and len(out) == 1713136,
          'V1 save01 Lucia: Duke 556 + Suppressor 2 + GRX 556 worn + rifle 224->300: weapons 18->19, main 4413->4425, '
          'ParentGuids +2, history 13->14 in order, Items 4511->4524, 1,712,256 -> 1,713,136 B (%s %s)' % (c0, c1))
    reg = D(inv_of(out, 0)[money.K_ITEMS])[4511:]
    check(reg == [(18 << 4) | 3] + [((4413 + k) << 4) | 1 for k in range(12)],
          'V1: the new Items entries in order: the gun (list 3), then its kit, its 10 parts and the finish (list 1)')
    check(r['guns'][0]['trials'] == ['finish:00e292b5'] and r['guns'][0]['source'] == 'game',
          'V1: the receipt names the one trial it wrote (the GRX 556 finish); the kit is the game\'s')
    gun = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'autorifle_carbine_default')
    check(gun['worn'] == 'GRX 556' and [k['worn'] for k in gun['kits']] == [False, True]
          and any(p['part'] == 'dcc9b6e9' and p['fitted'] for p in gun['kits'][0]['parts'])
          and not any(p['part'] == '9ba8a4f5' for p in gun['kits'][0]['parts']),
          'V1: the stock kit carries Suppressor 2 in place of the stock muzzle, GRX 556 is the kit in use')
    print('  V1 out sha256 %s' % hashlib.sha256(out).hexdigest()[:16])
    b2 = load(2)
    money._RNG = random.Random(2)
    out, r = nw.add(b2, 0, [{'w': 'revolver_long_default', 'parts': ['0574a516']}], kits=kits)
    c0, c1 = counts(b2, 0), counts(out, 0)
    gun = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'revolver_long_default')
    fitted = sorted([p['part'], p['slot']] for p in gun['kits'][0]['parts'] if p['fitted'])
    want = sorted([['0574a516', 'f7fbd35c'], ['0b9eb95c', '50a2b0dd'], ['37d996e1', 'a9c24858'], ['3db9c836', '547c6158'],
                   ['481d1e00', '5192b405'], ['f40c4569', 'ce4eccf2']])
    check(c0 == (82, 3560, 255, 30, 5786) and c1 == (83, 3567, 257, 30, 5794) and fitted == want and r['guns'][0]['source'] == 'game'
          and r['trials'] == 0 and len(b2) == 2309712 and len(out) == 2310256,
          'V2 save02 (SARC0005) Lucia, user build: Morgan from her game kit + Barrel Heavy: weapons 82->83, main 3560->3567, '
          'ParentGuids +2, history kept (30), Items 5786->5794, no trial, 2,309,712 -> 2,310,256 B (%s %s)' % (c0, c1))
    print('  V2 Lucia out sha256 %s' % hashlib.sha256(out).hexdigest()[:16])
    money._RNG = random.Random(3)
    out, r = nw.add(b2, 1, [{'w': 'revolver_long_default', 'parts': ['0574a516']}], kits=kits)
    c0, c1 = counts(b2, 1), counts(out, 1)
    check(c0[0] == 82 and c1[0] == 83 and c1[1] - c0[1] == 8 and c0[4] == 4184 and c1[4] == 4193 and r['guns'][0]['parts'] == []
          and r['guns'][0]['source'] == 'game' and r['trials'] == 0,
          'V2 save02 Jason, user build: Morgan from HIS game kit (7 parts, heavy barrel already fitted): +1 weapon, +8 main, '
          'Items 4184->4193 (%s %s)' % (c0, c1))
    print('  V2 Jason out sha256 %s' % hashlib.sha256(out).hexdigest()[:16])
    b3 = load(3)
    money._RNG = random.Random(4)
    out, r = nw.add(b3, 0, [{'w': 'autorifle_carbine_default', 'finishes': ['00e292b5'], 'wear': True}], kits=kits, allow_trial=True)
    c0, c1 = counts(b3, 0), counts(out, 0)
    gun = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'autorifle_carbine_default')
    raul = [k for k in gun['kits'] if k['name'] == "Raul's CQB 556"]
    check(c1[1] - c0[1] == 1 and c0[4] == 4439 and c1[4] == 4440 and len(r['flags']) == 1 and r['flags'][0][1:] == [True, False]
          and raul and not raul[0]['worn'] and gun['worn'] == 'GRX 556' and len(b3) == 2113632 and len(out) == 2113696,
          'V3 save03 (memory.dat) Lucia: GRX 556 worn on her Duke 556: +1 main row, Raul\'s CQB 556 true->false (kept), '
          'Items 4439->4440, 2,113,632 -> 2,113,696 B (%s %s)' % (c0, c1))
    check(nw.undo(out, r) == b3, 'V3: undo gives back the original bytes')
    print('  V3 out sha256 %s' % hashlib.sha256(out).hexdigest()[:16])


def owned_part_pick(b1, kits):
    """(slot, part, rows of that slot before) for a part Lucia's ES9 in save01 does not have fitted, in a slot where its
    stock kit has a fitted part."""
    opts = nw.part_options('pistol_military_default', 0, kits)
    g = next(x for x in nw.guns(b1, 0)['guns'] if x['id'] == 'pistol_military_default')
    stock = next(k for k in g['kits'] if not k['finish'])
    for slot, o in sorted(opts.items()):
        here = [q for q in stock['parts'] if q['slot'] == '%08x' % slot]
        if any(q['fitted'] for q in here):
            part = next((p for p in sorted(o) if not any(q['part'] == '%08x' % p for q in here)), None)
            if part is not None:
                return slot, part, here
    raise AssertionError('no ES9 part to fit')


def refusals(kits):
    b1, b2, b3 = load(1), load(2), load(3)
    add = lambda b, nth, picks, **kw: nw.add(b, nth, picks, kits=kits, **dict({'allow_trial': True}, **kw))
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'weaponspec_nope'}]), 'an unknown weapon')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'thrown_grenade_default'}]), 'a weapon with no kit to build it (Frag Grenade)')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default', 'parts': ['0671660d']}]),
            'a part of another gun (a KZ-59 barrel on the Duke 556)')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default', 'parts': [{'slot': 'fa402287', 'part': 'eda1a655'}]}]),
            'a Duke part in a slot that is not the Duke\'s')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'smg_micro_default', 'finishes': ['00e292b5']}]),
            'a finish of another gun (GRX 556 on the W-10)')
    refused('not_in_catalog', lambda: add(b1, 0, [{'w': 'pistol_military_default', 'finishes': ['599a84fe']}]),
            'a paid-edition finish (Duval Signature ES9)', detail='paid edition')
    refused('slot_twice', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default', 'parts': ['dcc9b6e9', 'f70aeb6b']}]),
            'two muzzles for one Duke 556')
    refused('duplicate_pick', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default'}, {'w': '298d4e30'}]), 'the same gun twice')
    refused('duplicate_pick', lambda: add(b1, 0, [], ammo={'ammo_rifle': 5, '%08x' % money.joaat('ammo_rifle'): 7}),
            'the same ammo type twice (by id and by hash)')
    refused('too_many', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default'}] * (nw.PICKS_MAX + 1)), '%d picks' % (nw.PICKS_MAX + 1))
    refused('duplicate_pick', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default'}] * nw.PICKS_MAX),
            'exactly %d picks pass the pick limit (then the repeat is refused: there are only %d weapons)'
            % (nw.PICKS_MAX, len(nw.catalog()['weapons'])))
    refused('wear_unclear', lambda: add(b1, 0, [{'w': 'autorifle_carbine_default', 'finishes': ['00e292b5', '2d4b3165'], 'wear': True}]),
            'wear=True with two finishes')
    refused('wear_unclear', lambda: add(b1, 0, [{'w': 'pistol_military_default', 'wear': 'f823d5f4'}]),
            'wear a finish the gun does not have and was not picked')
    slot, part, _ = owned_part_pick(b1, kits)
    refused('owned_parts', lambda: add(b1, 0, [{'w': 'pistol_military_default', 'parts': [{'slot': '%08x' % slot, 'part': '%08x' % part}]}]),
            'a part for a gun the character has, with owned_parts off (M4)')
    # a gun the character holds only outside the owned-weapons slot (save03, super-save family: in storage)
    g3 = nw.guns(b3, 0)['guns']
    elsewhere = [x for x in g3 if x['id'] and nw.finishes_of(x['id'], kits) and x['slot'] != 'owned'
                 and not any(y['hash'] == x['hash'] and y['slot'] == 'owned' for y in g3)]
    if check(bool(elsewhere), 'save03 Lucia holds a gun with finishes only outside the owned slot'):
        w = nw.weapon(elsewhere[0]['id'])
        refused('kit_layout', lambda: add(b3, 0, [{'w': w['short'], 'finishes': ['%08x' % sorted(nw.finishes_of(w, kits))[0]]}]),
                'a finish on %s, held only in the %s slot' % (w['name'], elsewhere[0]['slot']))
    # a gun with two kits in use (the super-save family has such guns): Lucia's ES9 with its Duval kit switched on too
    ents, secs, gaps, head, tail = money._load(b1)
    i = money._sec(ents, money.SEC_INV)
    st = nw._Inv(secs[i], 0)
    duval = next(k for g in st.guns() if g['item'] == nw.weapon('pistol_military_default')['hash'] for k in g['kits'] if k['finish'])
    two = set_cell(b1, 0, money.K_MAIN, money.K_FLAG, duval['row'], True)
    refused('kit_layout', lambda: add(two, 0, [{'w': 'pistol_military_default', 'finishes': ['f823d5f4']}]),
            'a finish on an ES9 with two kits in use')
    try:
        ok = add(two, 0, [{'w': 'smg_micro_default'}])[1]['items'][1] > 4511
    except nw.WeaponError:
        ok = False
    check(ok, 'on that save another gun (W-10) can still be added: only touched guns must keep the kit rules')
    # items limit: the Morgan for Lucia in save02 is +8 Items (5786 -> 5794)
    refused('items_limit', lambda: add(b2, 0, [{'w': 'revolver_long_default'}], items_max=5793), 'Items 5786 + 8 above a limit of 5793')
    try:
        ok = add(b2, 0, [{'w': 'revolver_long_default'}], items_max=5794)[1]['items'] == [5786, 5794]
    except nw.WeaponError:
        ok = False
    check(ok, 'Items 5786 + 8 at a limit of exactly 5794 is allowed')
    refused('not_in_catalog', lambda: add(b1, 0, [], ammo={'ammo_nope': 5}), 'an unknown ammo type')
    refused('not_in_catalog', lambda: add(b1, 0, [], ammo={'ammo_rifle': 'lots'}), 'an ammo amount that is not a number')
    # the catalog itself missing (weapons.json): fail closed
    saved = dict(nw._CAT)
    nw._CAT.clear()
    nw._CAT.update(ok=False, version=None, weapons={}, ids={}, ammo={}, slots={}, pics={}, fin_info={}, fin_all=frozenset(), fixes=[])
    try:
        refused('catalog_missing', lambda: nw.add(b1, 0, [{'w': 'smg_micro_default'}], kits=kits, allow_trial=True),
                'any pick while engine/neon/weapons.json is missing or broken')
        check(nw.gunkit_row(inv_of(b1, 0), 0, kits) is None, 'gunkit_row: None while the catalog is missing')
    finally:
        nw._CAT.clear()
        nw._CAT.update(saved)
    # layouts the game never writes
    ents, secs, gaps, head, tail = money._load(b1)
    i = money._sec(ents, money.SEC_INV)
    txt = secs[i]

    def mutated(new_txt):
        s2 = list(secs)
        s2[i] = new_txt
        return money._rebuild(head, [list(e) for e in ents], s2, gaps, tail)
    a, e = inv_span(txt, 0)
    inv = txt[a:e]
    k1, k2 = inv.index(b'"$0x4b22373a":'), inv.index(b'"$0xc0251e62":')
    v1 = inv[k1:k2]
    k3 = inv.index(b'"$0x73d707b5":')
    swapped = inv[:k1] + inv[k2:k3] + v1 + inv[k3:]       # DamageModes and AttachPoints swap places
    refused('layout_changed', lambda: add(mutated(txt[:a] + swapped + txt[e:]), 0, [{'w': 'smg_micro_default'}]),
            'a weapons list whose columns are in another order')
    h0, h1 = inv.index(b'{"$data":"0x13a8dc79"}'), inv.index(b'{"$data":"0x2e40179c"}')
    unsorted = inv[:h0] + b'{"$data":"0x2e40179c"},{"$data":"0x13a8dc79"}' + inv[h1 + len(b'{"$data":"0x2e40179c"}'):]
    refused('layout_changed', lambda: add(mutated(txt[:a] + unsorted + txt[e:]), 0, [{'w': 'smg_micro_default'}]),
            'an OwnedWeaponsHistory that is not ascending (the layout guard says so)',
            detail='OwnedWeaponsHistory is not strictly ascending')
    upper = inv.replace(b'{"$data":"0xccca787d"}', b'{"$data":"0xCCCA787D"}')
    refused('layout_changed', lambda: add(mutated(txt[:a] + upper + txt[e:]), 0, [{'w': 'smg_micro_default'}]),
            'an OwnedWeaponsHistory entry in upper case')
    # an inventory-wide rule broken before the edit (an ammo row of 0 rounds): the pre-edit audit refuses, nothing written
    am = next(r for r in nw._Inv(txt, 0).ammo_rows())
    zero = with_inv(b1, 0, lambda s: s.set_qty(am['row'], 0))
    refused('layout_changed', lambda: add(zero, 0, [{'w': 'smg_micro_default'}]),
            'a save with an ammo row of 0 rounds (the game drops such rows): refused before writing', detail='qty < 1')
    # undo refusals
    out, r = add(b1, 0, [{'w': 'smg_micro_default'}])
    refused('undo_stale', lambda: nw.undo(b2, r), 'undo with the receipt of another save')
    refused('undo_stale', lambda: nw.undo(nw.undo(out, r), r), 'undo twice')
    refused('undo_stale', lambda: nw.undo(out, dict(r, what='x')), 'undo with something that is not a receipt')
    check(add(b1, 0, [])[0] is b1, 'nothing picked: the save comes back untouched')


def limits(kits):
    """Finding 7 (m10, m11): the Items ceiling refuses only edits that add Items, at exactly the limit and above it; every
    branch runs (save04 Lucia holds all 21 ammo types full, so its variants lower one and take one out)."""
    b4 = load(4)
    inv4 = nw.guns(b4, 0)
    check(inv4['items'] == nw.ITEMS_MAX == 5832, 'save04 (the super save) Lucia holds 5,832 Items, the most known to load')
    full = [x for x in inv4['ammo'] if x['cap'] and x['qty'] >= x['cap']]
    check(len(inv4['ammo']) == 21 and len(full) == 21, 'save04 Lucia holds all 21 ammo types at their full load')
    add = lambda b, picks, **kw: nw.add(b, 0, picks, kits=kits, **dict({'allow_trial': True}, **kw))
    addable = [x['id'] for x in nw.offer(b4, 0, kits)['weapons'] if x['addable']]
    if check(bool(addable), 'save04 Lucia can take a new gun (%d addable)' % len(addable)):
        refused('items_limit', lambda: add(b4, [{'w': addable[0]}]), 'one more gun at 5,832 Items (user build limit)')
        check(add(b4, [{'w': addable[0]}], items_max=None)[1]['items'][0] == 5832, 'the same gun with no limit (owner build) is added')
    rows = {r['item']: r for r in nw._Inv(money._load(b4)[1][money._sec(money._load(b4)[0], money.SEC_INV)], 0).ammo_rows()}
    low_h, del_h = money.joaat('ammo_rifle'), money.joaat('ammo_pistol')
    low = with_inv(b4, 0, lambda s: s.set_qty(rows[low_h]['row'], 1))                      # rifle lowered to 1: 5,832
    out, r = add(low, [], ammo={'ammo_rifle': 'full'})
    check(r['items'] == [5832, 5832] and r['ammo'] == [{'ammo': 'ammo_rifle', 'from': 1, 'to': 300}],
          'at 5,832 Items: raising an existing ammo row (1 -> 300) adds no Item, so it is allowed (default limit)')
    gone = drop_rows(low, 0, [rows[del_h]['guid']])                                          # pistol ammo taken out: 5,831
    check(nw.guns(gone, 0)['items'] == 5831, 'variant: save04 Lucia without her pistol ammo row: 5,831 Items')
    out, r = add(gone, [], ammo={'ammo_pistol': 'full'})
    check(r['items'] == [5831, 5832], 'a new ammo row from 5,831 to exactly 5,832 is allowed (the limit itself)')
    refused('items_limit', lambda: add(gone, [], ammo={'ammo_pistol': 'full'}, items_max=5831), 'the same at a limit of 5,831')
    big, rb = add(gone, [{'w': addable[0]}], items_max=None)                                 # above the limit: owner build
    n_big = nw.guns(big, 0)['items']
    check(n_big > 5832, 'variant above the limit: + %s with no limit -> %d Items' % (addable[0], n_big))
    gun = next(g for g in nw.guns(big, 0)['guns'] if g['slot'] == 'owned' and g['kitOk']
               and any(k['finish'] and not k['worn'] for k in g['kits']))
    f = next(k for k in gun['kits'] if k['finish'] and not k['worn'])
    out, r = add(big, [{'w': gun['id'], 'wear': f['item']}])
    check(r['items'] == [n_big, n_big] and len(r['flags']) == 2, 'above the limit (%d): a wear-only edit (%s) adds no Item, '
          'so it is allowed with the default limit' % (n_big, gun['id']))
    out, r = add(big, [], ammo={'ammo_rifle': 'full'})
    check(r['items'] == [n_big, n_big] and r['ammo'][0]['to'] == 300, 'above the limit: raising an ammo row is allowed')
    refused('items_limit', lambda: add(big, [], ammo={'ammo_pistol': 'full'}), 'above the limit: a new ammo row is refused')
    refused('items_limit', lambda: add(big, [{'w': gun['id'], 'wear': f['item']}], ammo={'ammo_pistol': 1}),
            'above the limit: a wear switch together with a new row is refused as a whole')


def more(kits):
    b1 = load(1)
    add = lambda b, nth, picks, **kw: nw.add(b, nth, picks, kits=kits, **dict({'allow_trial': True}, **kw))
    # the history insert at the start, in the middle, at the end, and into an empty list
    inv = inv_of(b1, 0)
    hist = [int(x['$data'], 16) for x in inv['$0x62edb0ef']]
    st = nw.offer(b1, 0, kits=kits)
    addable = [nw.weapon(x['id']) for x in st['weapons'] if x['addable']]
    low = [w for w in addable if w['hash'] < hist[0]]
    high = [w for w in addable if w['hash'] > hist[-1]]
    mid = [w for w in addable if hist[0] < w['hash'] < hist[-1]]
    for where, ws in (('start', low), ('middle', mid), ('end', high)):
        if not check(bool(ws), 'an addable gun goes at the %s of Lucia\'s history' % where):
            continue
        out, r = add(b1, 0, [{'w': ws[0]['short']}])
        h2 = [int(x['$data'], 16) for x in inv_of(out, 0)['$0x62edb0ef']]
        check(h2 == sorted(hist + [ws[0]['hash']]) and nw.undo(out, r) == b1,
              'history insert at the %s (%s %08x): sorted, undo exact' % (where, ws[0]['short'], ws[0]['hash']))
    ents, secs, gaps, head, tail = money._load(b1)
    i = money._sec(ents, money.SEC_INV)
    txt = secs[i]
    a, e = inv_span(txt, 0)
    hs = txt.index(b'"$0x62edb0ef":[', a) + len(b'"$0x62edb0ef":')
    he = txt.index(b']', hs) + 1
    empty = txt[:hs] + b'[]' + txt[he:]
    s2 = list(secs)
    s2[i] = empty
    be = money._rebuild(head, [list(x) for x in ents], s2, gaps, tail)
    some = (mid or low or high)[0]
    out, r = add(be, 0, [{'w': some['short']}])
    raw = money._load(out)[1][i]
    check(b'"$0x62edb0ef":[{"$data":"0x%08x"}]' % some['hash'] in raw and nw.undo(out, r) == be,
          'history insert into an empty list: no comma, undo exact')
    # history_insert (for the Tier 1 copy path): only missing entries of owned-slot guns, in order. On save01 every
    # owned-slot gun is in the history already (as in every clean game save), so this runs on the emptied history.
    guns_e = nw._Inv(empty, 0).guns()
    owned = sorted({g['item'] for g in guns_e if g['slot'] == nw.SLOT_OWNED})
    notowned = sorted({g['item'] for g in guns_e if g['slot'] != nw.SLOT_OWNED} - set(owned))
    check(set(owned) <= set(hist) and notowned, 'save01 Lucia: every owned-slot gun is in her history; %d guns are held '
                                                'only outside the owned slot' % len(notowned))
    specs = owned[::-1] + notowned + [0xffffffff]
    t2, added = nw.history_insert(empty, 0, specs)
    h2 = [int(x['$data'], 16) for x in money._invs(t2)[0]['$0x62edb0ef']]
    check(h2 == owned and added == ['%08x' % h for h in owned] and nw.history_insert(t2, 0, specs) == (t2, [])
          and nw.history_insert(txt, 0, specs) == (txt, []),
          'history_insert: the %d owned-slot guns in order, none for the %d others or an unknown item; a second call, or '
          'one on the full history, changes nothing' % (len(owned), len(notowned) + 1))
    # ammo limits: raise only, at least 1, at most the full load
    am = {x['id']: x for x in nw.guns(b1, 0)['ammo'] if x['id']}
    out, r = add(b1, 0, [], ammo={'ammo_rifle': 99999})
    check(r['ammo'] == [{'ammo': 'ammo_rifle', 'from': am['ammo_rifle']['qty'], 'to': 300}], 'ammo above the full load is written as the full load (300)')
    out, r = add(b1, 0, [], ammo={'ammo_rifle': 5, 'ammo_shotgun': 0})
    check(out == b1 and r['ammo'] == [], 'ammo below what the character has changes nothing (never lowered, never 0)')
    lacking = sorted(h for h, x in nw.catalog()['ammo'].items() if x.get('cap') and '%08x' % h not in {y['hash'] for y in nw.guns(b1, 0)['ammo']})
    out, r = add(b1, 0, [], ammo={'%08x' % lacking[0]: 0})
    row = [x for x in nw.guns(out, 0)['ammo'] if x['hash'] == '%08x' % lacking[0]]
    check(len(row) == 1 and row[0]['qty'] == 1 and row[0]['underRoot'] and nw.undo(out, r) == b1,
          'a new ammo type asked as 0 is written as 1, under the character root; undo exact')
    # parts on a gun the character has (owned_parts, our M4 trial)
    slot, part, here = owned_part_pick(b1, kits)
    old = next(q for q in here if q['fitted'])
    out, r = add(b1, 0, [{'w': 'pistol_military_default', 'parts': [{'slot': '%08x' % slot, 'part': '%08x' % part}]}], owned_parts=True)
    g2 = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'pistol_military_default')
    k2 = next(k for k in g2['kits'] if not k['finish'])
    now = {(q['part'], q['fitted']) for q in k2['parts'] if q['slot'] == '%08x' % slot}
    want = {(q['part'], False if q is old else q['fitted']) for q in here} | {('%08x' % part, True)}
    check(now == want and len(r['main']) == 1 and len(r['flags']) == 1 and not compare(b1, out, 0, r) and nw.undo(out, r) == b1
          and r['guns'][0]['trials'] == ['owned_parts'],
          'owned_parts: a new part fitted on Lucia\'s ES9, the old part kept as a spare, named a trial; undo exact')
    out2, r2 = add(out, 0, [{'w': 'pistol_military_default', 'parts': [{'slot': '%08x' % slot, 'part': old['part']}]}], owned_parts=True)
    check(not r2['main'] and len(r2['flags']) == 2 and nw.undo(out2, r2) == out,
          'owned_parts: back to the old part is two flag flips and no new row; undo exact')
    # a gun held only in storage counts as had (Neon Tide: any row): a plain pick adds nothing
    g1 = nw.guns(b1, 0)['guns']
    stored = [x for x in g1 if x['slot'] == 'storage' and x['id'] and not any(y['hash'] == x['hash'] and y['slot'] == 'owned' for y in g1)]
    if check(bool(stored), 'save01 Lucia holds a gun only in the storage slot (%s)' % (stored[0]['name'] if stored else '-')):
        out, r = add(b1, 0, [{'w': stored[0]['id']}])
        check(out is b1 and r['guns'][0]['held'] == ['storage'], 'a plain pick for it adds nothing (no second copy)')
    # wear 'stock': back to the stock kit (Lucia's Moreland 850 wears Gutterball in save01)
    out, r = add(b1, 0, [{'w': 'shotgun_pumpaction_default', 'wear': 'stock'}])
    gun = next(x for x in nw.guns(out, 0)['guns'] if x['id'] == 'shotgun_pumpaction_default')
    check(gun['worn'] is None and [k['worn'] for k in gun['kits']] == [True, False] and len(r['flags']) == 2 and not r['main']
          and nw.undo(out, r) == b1, 'wear "stock" on the Moreland 850: two flag flips, Gutterball kept; undo exact')
    # undo in any order, and refused when something hangs under the added gun
    A = [{'w': 'autorifle_carbine_default', 'parts': ['dcc9b6e9'], 'finishes': ['00e292b5'], 'wear': True}]
    xa, ra = add(b1, 0, A, ammo={'ammo_rifle': 300})
    xb, rb = add(xa, 0, [{'w': 'smg_micro_default'}], ammo={'ammo_sporting': 50})
    ya = nw.undo(xb, ra)
    check(nw.undo(ya, rb) == b1 and nw.undo(nw.undo(xb, rb), ra) == b1,
          'undo the first edit after a second one (rows renumbered), then the second: the original bytes, both orders')
    check(nw.audit(inv_of(ya, 0), 0, specs=None) == [] and game_rules(ya, 0, {nw.weapon('smg_micro_default')['hash']}) == [],
          'after the out-of-order undo the inventory keeps every game rule')
    xc, rc = add(xa, 0, [{'w': 'autorifle_carbine_default', 'finishes': ['2d4b3165'], 'wear': True}])
    refused('undo_stale', lambda: nw.undo(xc, ra), 'undo of the Duke while a later finish hangs under it',
            detail='something else now hangs under a row of that edit')
    check(nw.undo(nw.undo(xc, rc), ra) == b1, 'undo the later finish first, then the Duke: the original bytes')
    # two new finishes worn on ONE owned gun in two edits (finding 7, m59): undo of the first would leave two kits worn
    es9 = nw.weapon('pistol_military_default')
    have = {int(k['item'], 16) for g in nw.guns(b1, 0)['guns'] if g['id'] == es9['short'] for k in g['kits']}
    f1, f2 = [f for f in sorted(nw.finishes_of(es9, kits)) if f not in have][:2]
    x1, r1 = add(b1, 0, [{'w': es9['short'], 'finishes': ['%08x' % f1], 'wear': True}])
    x2, r2 = add(x1, 0, [{'w': es9['short'], 'finishes': ['%08x' % f2], 'wear': True}])
    refused('undo_stale', lambda: nw.undo(x2, r1), 'undo of finish A on the ES9 after finish B was worn on it (two kits '
            'would be worn)', detail='not exactly one kit in use')
    check(nw.undo(nw.undo(x2, r2), r1) == b1, 'undo finish B, then finish A: the original bytes')
    # an edit followed by a money edit in another section: undo still exact on the inventory
    later = next((x for x in money.scan(xa)['items'] if x['kind'] in ('fog', 'skill') and x['value'] < x['max']), None)
    if not check(later is not None, 'save01 has a map or skill edit to make later, in another section'):
        return
    xm, _ = money.patch(xa, [{'src': later['src'], 'inv': later['inv'], 'idx': later['idx'], 'value': later['value'],
                              'newValue': later['max']}])
    ym = nw.undo(xm, ra)
    s_orig, s_xm, s_ym = dict(sections(b1)), dict(sections(xm)), dict(sections(ym))
    others = [h for h in s_orig if h != money.SEC_INV and s_ym[h] != s_xm[h]]
    check(s_ym[money.SEC_INV] == s_orig[money.SEC_INV] and not others and game_end(ym) and s_xm != dict(sections(xa)),
          'after a later %s edit (another section), undo gives back the original inventory section and keeps that edit' % later['kind'])


def audit_rules():
    """Finding 7 (m58, m27): every rule of audit() reported on a copy of save01 Lucia's inventory broken by hand."""
    base = inv_of(load(1), 0)
    check(nw.audit(base, 0, specs=None) == [], 'audit: save01 Lucia as the game wrote it breaks no rule')
    M, WL = money.K_MAIN, money.K_WEAP_LIST
    m, w = base[M], base[WL]
    par = D(base[money.K_PARENTS])
    mi, ms, mp, mf, mq, mg = (D(m[c]) for c in (money.K_ITEM, money.K_SLOT, money.K_PARENT, money.K_FLAG, money.K_QTY, money.K_GUID))
    kids = {}
    for r, p in enumerate(mp):
        kids.setdefault(par[p], []).append(r)
    wi, wgu = D(w[money.K_ITEM]), D(w[money.K_GUID])
    gun = lambda short: wi.index(nw.weapon(short)['hash'])
    more = gun('shotgun_pumpaction_default')        # the Moreland 850: stock kit (9 fitted parts) + Gutterball
    ks = kids[wgu[more]]
    stock_k = next(k for k in ks if u(mi[k]) not in nw.catalog()['fin_all'])
    fin_k = next(k for k in ks if u(mi[k]) in nw.catalog()['fin_all'])
    parts = [c for c in kids[mg[stock_k]] if mf[c] is True]          # its fitted parts
    ammo = [r for r in range(len(mi)) if u(ms[r]) == money.AMMO_SLOT]
    cont = next(r for r in range(len(mi)) if u(mi[r]) == money.WEAPON_CONTAINER)

    def broken(fn):
        inv = copy.deepcopy(base)
        fn(inv)
        return nw.audit(inv, 0, specs=None)

    def col(inv, lk, c):
        return D(inv[lk][c]) if lk else D(inv[c])
    cases = [
        ('list 1 rows not registered exactly once', lambda i: col(i, None, money.K_ITEMS).remove(next(e for e in col(i, None, money.K_ITEMS) if e & 15 == 1))),
        ('registry has other list ids or repeats', lambda i: col(i, None, money.K_ITEMS).append(6)),
        ('guids not unique', lambda i: col(i, M, money.K_GUID).__setitem__(parts[0], mg[parts[1]])),
        ('a parent index out of range', lambda i: col(i, M, money.K_PARENT).__setitem__(ammo[0], len(par) + 5)),
        ('is not a row with children', lambda i: col(i, None, money.K_PARENTS).append(123456789)),
        ('ParentGuids repeats a guid', lambda i: col(i, None, money.K_PARENTS).append(par[0])),
        ('history not strictly ascending', lambda i: i['$0x62edb0ef'].reverse()),
        ('not one weapon_container', lambda i: col(i, M, money.K_ITEM).__setitem__(cont, 1)),
        ('owned gun not under the weapon_container', lambda i: col(i, WL, money.K_PARENT).__setitem__(more, mp[ammo[0]])),
        ('gun row not qty 1 / flag false', lambda i: col(i, WL, money.K_QTY).__setitem__(more, 2)),
        ('not exactly one kit in use', lambda i: [col(i, M, money.K_FLAG).__setitem__(k, False) for k in ks]),
        ('kits in more than one slot', lambda i: col(i, M, money.K_SLOT).__setitem__(fin_k, ms[fin_k] ^ 1)),
        ('kit qty not 1', lambda i: col(i, M, money.K_QTY).__setitem__(stock_k, 2)),
        ('a finish kit has parts', lambda i: col(i, M, money.K_ITEM).__setitem__(stock_k, mi[fin_k])),
        ('two fitted parts in one slot', lambda i: col(i, M, money.K_SLOT).__setitem__(parts[1], ms[parts[0]])),
        ('a part row repeated', lambda i: (col(i, M, money.K_SLOT).__setitem__(parts[1], ms[parts[0]]),
                                           col(i, M, money.K_ITEM).__setitem__(parts[1], mi[parts[0]]))),
        ('part row not qty 1 or has children', lambda i: col(i, M, money.K_QTY).__setitem__(parts[0], 2)),
        ('not under the character root', lambda i: col(i, M, money.K_PARENT).__setitem__(ammo[0], par.index(wgu[more]))),
        ('flag not false or qty < 1', lambda i: col(i, M, money.K_QTY).__setitem__(ammo[0], 0)),
        ('two rows of ammo', lambda i: col(i, M, money.K_ITEM).__setitem__(ammo[1], mi[ammo[0]])),
    ]
    for want, fn in cases:
        got = broken(fn)
        check(any(want in x for x in got), 'audit reports: %s (%s)' % (want, got[:2]))


def sweep(kits):
    """Every distinct decrypted save on this PC, read-only: a random legal edit per character, all checks, undo."""
    import re as _re
    data = Path.home() / 'GTA6SaveEditor' / 'consoles'
    docs = Path.home() / 'Documents' / 'GTA VI Saves'
    files = sorted(data.glob('*/sessions/*/dec/*/*')) + (sorted(docs.rglob('*')) if docs.is_dir() else [])
    seen, n = set(), 0
    rng = random.Random(99)
    money._RNG = random.Random(99)
    print('== sweep: every distinct decrypted save on this PC (read-only)', flush=True)
    for f in files:
        if not f.is_file() or not _re.fullmatch(r'SARC\d{4}|memory\.dat', f.name) or '.secrets' in f.parts:
            continue
        b = f.read_bytes()
        h = hashlib.sha256(b).hexdigest()
        if b[:4] != b'JSAV' or h in seen:
            continue
        seen.add(h)
        n += 1
        sess = next((p for p in f.parts if _re.fullmatch(r'\d{8}-\d{6}', p)), '?')
        try:
            one_save('%s/%s' % (sess, f.name), b, rng, kits)
        except money.SaveError as e:
            check(False, '%s/%s: %s' % (sess, f.name, e))
    print('  sweep: %d distinct saves' % n)


if __name__ == '__main__':
    main()
    print('%d passed, %d failed (%.0f s)' % (len(PASSED), len(FAILED), time.monotonic() - T0))
    sys.exit(1 if FAILED else 0)

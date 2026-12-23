# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Max everything and the Clothing page's "all" buttons (2026-12-10 fix). The page ticks every piece its bulkOpen rule
allows (ui/app.js: not owned, not dropped, not locked, no story piece, no hideout watch; trials are open) and sends the
ticked 'more clothing' pieces as one 'garment' pick. The engine refused that list whole (not_in_catalog, the page's "A pick
is not in the editor's list") since the PS5-kept clothes joined the list: its check ended at first + max, and max leaves
out the dropped pieces, which sit before them. On real saves (Documents/GTA VI Saves, then testdata/outfits): the list is
written through money.patch, every picked piece is owned afterwards, no other piece and nothing of the other character
changes, the record undoes it byte for byte; one index past the end and one below the extras are still refused, a dropped
piece too; the list never holds a dropped, story, watch or locked piece.
Run: python -I engine/test_max_clothes.py"""
import hashlib, os, sys
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money as M
import neon_outfits as O

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)


def refused(code, f, *a, **k):
    try:
        f(*a, **k)
    except M.SaveError as e:
        return str(e) == code or getattr(e, 'code', None) == code or code in str(e)
    return False


def saves():
    """Real saves: Documents/GTA VI Saves (game-written saves users sent) and the copies in testdata/outfits."""
    seen = set()
    for root in (Path.home() / 'Documents' / 'GTA VI Saves', Path(HERE).parent / 'testdata' / 'outfits'):
        for dp, _, fn in os.walk(root):
            if '.secrets' in dp:
                continue
            for f in sorted(fn):
                p = Path(dp) / f
                try:
                    if p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                        continue
                    b = p.read_bytes()
                except OSError:
                    continue
                h = hashlib.sha1(b).hexdigest()
                if h not in seen:
                    seen.add(h)
                    yield p.name, b


# The page's rule, word for word: when one of these lines changes, the list this test builds (select_all) must follow it.
PAGE = (Path(HERE).parent / 'ui' / 'app.js').read_text('utf-8')
for line, what in (
        # 2026-12-11 the Clothes page: the same rule stands in wardRules (the save's rows are looked up once for a whole list)
        ("const first = wardFirst(n), ga = !!rowOf('garments', n), trials = trialsOpen(), open = x => !x.owned && !x.dropped && !x.locked && (x.i < first || (ga && (!x.trial || trials)));", 'wardRules, open'),
        # 2026-12-18 (Save Garage 1.64.0 ONE VEST ROW, 1.58.0 WORN NOW): no vest and no piece of the outfit worn now in bulk
        ("return {open, bulk:x=>open(x) && !x.story && !x.watch && !x.worn && x.slot !== '9fd13851'};", 'wardRules, bulk'),
        ("const pieceOpen = (n, x) => wardRules(n).open(x);", 'pieceOpen'),
        ("const bulkOpen = (n, x) => wardRules(n).bulk(x);", 'bulkOpen'),
        ("for (const x of wardUi.data[wardKey(n)] || []) if (bulkOpen(n, x)) wardUi.sel[n].add(x.i);", 'Max everything (fillClothes)'),
        ("V.shown.flatMap(({r, f})=>f.pieces.filter(x=>V.R.bulk(x) && !wardUi.sel[V.n].has(x.i) && (!V.q || wardFits(r, x, V.q))));", 'the Clothes page\'s Add all (wardBulk)'),
        ("const wardExtras = n => { const lk = wardLocked(n); return [...wardUi.sel[n]].filter(i=>i >= wardFirst(n) && !lk?.has(i)).sort((a,b)=>a - b); };", 'wardExtras (the garment pick)')):
    check(PAGE.count(line) == 1, 'the page still has its %s rule as this test knows it' % what)


def select_all(wl, first):
    """The 'garment' pick the page sends after Max everything or Select all, trials open: bulkOpen from `first` on."""
    return [x['i'] for x in wl if x['i'] >= first and not x['owned'] and not x['dropped'] and not x.get('locked') and not x['story'] and not x['watch']
            and not x.get('worn') and x.get('slot') != '9fd13851']      # 2026-12-18: as the page's wardRules bulk


POL = {'garments': True}
WANT = 6                                   # saves with something to pick, both characters each
tried = tail_seen = dropped_tried = 0
for name, b in saves():
    if tried >= WANT:
        break
    try:
        ents, secs, gaps, head, tail = M._load(b)
        rows = {r['inv']: r for r in O.unlock_rows(ents, secs) if r.get('kind') == 'garments'}
    except Exception:
        continue
    if set(rows) != {0, 1}:
        continue
    lists = {n: O.wardrobe_list(b, n) for n in (0, 1)}
    picks = {n: select_all(lists[n], rows[n]['first']) for n in (0, 1)}
    if not all(picks.values()):
        continue
    tried += 1
    for n in (0, 1):
        r, wl, pk = rows[n], lists[n], picks[n]
        who = '%s %s' % (name, O.WHO[n])
        end = len(wl)
        past = [i for i in pk if i >= r['first'] + r['max']]
        tail_seen += len(past)
        check(not any(wl[i]['dropped'] or wl[i]['story'] or wl[i]['watch'] or wl[i].get('locked') or wl[i]['owned'] for i in pk)
              and all(r['first'] <= i < end for i in pk), '%s: the list holds only open pieces of the extras' % who)
        ch = {'src': 'garment', 'inv': n, 'idx': 0, 'value': r['value'], 'newValue': r['value'] + len(pk), 'pick': pk}
        try:
            out, _log = M.patch(b, [ch], policy=POL)
        except M.SaveError as e:
            check(False, '%s: the Max list (%d pieces, %d past first + max) is written' % (who, len(pk), len(past)), str(e))
            continue
        check(out != b, '%s: the Max list (%d pieces, %d past first + max) is written' % (who, len(pk), len(past)))
        wl1 = O.wardrobe_list(out, n)
        r1 = next(x for x in O.unlock_rows(*M._load(out)[:2]) if x.get('kind') == 'garments' and x['inv'] == n)
        check(all(wl1[i]['owned'] for i in pk) and r1['value'] == r['value'] + len(pk) and r1['max'] == r['max'] and r1['first'] == r['first'],
              '%s: every picked piece is owned afterwards, the row counts them' % who, (r1['value'], r['value'], len(pk)))
        inpk = set(pk)
        check([(x['i'], x['owned']) for x in wl1 if x['i'] not in inpk] == [(x['i'], x['owned']) for x in wl if x['i'] not in inpk],
              '%s: no other piece changes' % who)
        check(O.garments(out, 1 - n)['rows'] == O.garments(b, 1 - n)['rows'], '%s: the other character\'s clothes stay as they are' % who)
        s2, lg = list(secs), []
        dn = O.apply_changes(ents, s2, [ch], lg)
        nb = M._rebuild(head, ents, s2, gaps, tail)
        check(lg == [{'what': 'garments', 'inv': n, 'added': len(pk)}] and O.undo(nb, dn[n][0]) == b,
              '%s: the record undoes it byte for byte' % who, lg)
        one = lambda i: [dict(ch, pick=[i], newValue=r['value'] + 1)]
        check(refused('not_in_catalog', M.patch, b, one(end), policy=POL), '%s: one index past the end of the list -> not_in_catalog' % who)
        check(refused('not_in_catalog', M.patch, b, one(r['first'] - 1), policy=POL), '%s: a piece below the extras -> not_in_catalog' % who)
        check(refused('not_in_catalog', M.patch, b, [dict(ch, pick=pk + [end], newValue=r['value'] + len(pk) + 1)], policy=POL),
              '%s: the Max list with one index past the end -> not_in_catalog, whole' % who)
        dr = next((x['i'] for x in wl if x['i'] >= r['first'] and x['dropped'] and not x['owned']), None)
        if dr is not None:
            dropped_tried += 1
            check(refused('garment_dropped', M.patch, b, [dict(ch, pick=sorted(pk + [dr]), newValue=r['value'] + len(pk) + 1)], policy=POL),
                  '%s: the Max list with a dropped piece -> garment_dropped' % who)
        last = max(pk)
        check(not refused('not_in_catalog', M.patch, b, one(last), policy=POL), '%s: the last open piece of the list alone is not refused as outside the list' % who)

check(tried == WANT, '%d real saves with open pieces for both characters were tried' % WANT, tried)
check(tail_seen > 0, 'the lists held pieces past first + max (the ones the old check refused)', tail_seen)
check(dropped_tried > 0, 'a dropped piece was tried', dropped_tried)
print('saves tried: %d, picks past first + max: %d, dropped tried: %d' % (tried, tail_seen, dropped_tried))
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)

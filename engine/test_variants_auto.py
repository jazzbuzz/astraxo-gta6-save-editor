"""0.6.9 (a Discord user: "unlock all the gun variants" did not work): variant finishes added through the Armory's
gunkits picks (the "all variants" button) are shown in game without the separate "Weapon variants shown in game" row:
money.patch raises them to unlock state 15 on the finished save. On distinct decrypted saves on this PC (read only, edits
in memory): every picked variant that the save lists is at 15 afterwards, owned by the picked character, and only the
inventory and unlock-list sections changed. Run: python engine/test_variants_auto.py"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money
import neon_variants as nv
import neon_weapons as nw

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

# the editor's policy with the Armory's kinds released and trials open (as the build users get: trials always open)
POL = {'gunkits': True, 'gunrows': True, 'allow_trial': True, 'items_max_new': None, 'items_max': None}
cat = nw.catalog()
gk = nw.game_kits()
seen, n_saves, n_raised, n_auto_logs = set(), 0, 0, 0
for dp, _, fn in os.walk(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor')):
    for f in fn:
        if n_saves >= 25:
            break
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) < 100000:
                continue
            b = open(p, 'rb').read()
            if b[:4] != b'JSAV':
                continue
            ents, secs, *_ = money._load(b)
            lists = nv._lists(ents, secs)
        except (OSError, money.SaveError):
            continue
        h = hashlib.sha1(b).hexdigest()
        if h in seen:
            continue
        rows = [i for i in money.scan(b, POL)['items'] if i['kind'] == 'gunkits' and i['inv'] == 0]
        if not rows:
            continue
        owned = nv._owned(b)
        # the weapon with the most listed, not-owned variants that the game offers it (as the Armory button picks)
        best = None
        for w in cat['weapons'].values():
            fins = [k for k in nw.finishes_of(w, gk) if k in cat['fin_all'] and k in lists and k not in owned
                    and not cat['fin_info'][k]['paid']]
            if fins and (best is None or len(fins) > len(best[1])):
                best = (w, fins)
        if not best:
            continue
        seen.add(h); n_saves += 1
        w, fins = best
        pick = {'w': w['short'], 'finishes': ['%08x' % k for k in fins], 'wear': False}
        try:
            out, log = money.patch(b, [dict(rows[0], newValue=rows[0]['value'] + 1, pick=[pick])], POL)
        except money.SaveError as e:
            check(False, 'patch works', (p, w['short'], e))
            continue
        e2, s2, *_ = money._load(out)
        after = nv._lists(e2, s2)
        have = nv._owned(out)
        for k in fins:
            check(0 in have.get(k, []), 'picked variant owned by Lucia', (p, hex(k)))
            check(after[k][2] | 15 == after[k][2], 'picked variant shown (state 15)', (p, hex(k), after[k][2]))
            n_raised += 1
        auto = [x for x in log if x.get('what') == 'variants' and x.get('auto')]
        check(len(auto) == 1 and not auto[0].get('skipped'), 'variants raised automatically, logged once', (p, auto))
        n_auto_logs += len(auto)
        check(nv.read(out)['hidden'] == 0, 'no owned variant left hidden', p)
        ch = {hex(ents[i][0]) for i in range(len(secs)) if secs[i] != s2[i]}
        listsecs = {hex(ents[n][0]) for n, _, _ in after.values()}
        check(len(ch - listsecs) == 1, 'only the inventory and the unlock lists changed', (p, ch))
print('saves %d, variants picked and shown %d, auto logs %d' % (n_saves, n_raised, n_auto_logs))
check(n_saves >= 10 and n_raised > 0, 'enough saves seen')
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)

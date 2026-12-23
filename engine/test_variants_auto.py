# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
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
seen, n_saves, n_raised, n_auto_logs, n_refused = set(), 0, 0, 0, 0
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
        # the weapon with the most listed, not-owned variants that the game offers it (as the Armory button picks).
        # 2026-12-11: among the guns that button can pick (ui/app.js variantsOpen): the weapon list (neon_weapons.offer)
        # offers finishes for it, and it is a gun in the owned-weapons slot whose kit is laid out as the game writes it,
        # or one that can be added. The test took any catalog gun before: on one save that was a pistol Lucia holds only
        # in storage. The page never offers finishes for such a gun, and the engine refuses them (kit_layout: finishes go
        # under a gun's one row in the owned-weapons slot). That refusal is checked by name below.
        offered = {g['id']: g for g in nw.offer(b, 0)['weapons']}

        def on_page(g):
            return bool(g) and any(not f['owned'] for f in g['finishes']) and (
                g['kitOk'] is not False if g['owned'] else g['addable'] is True and bool(g['kit']))
        best = held = None
        for w in cat['weapons'].values():
            fins = [k for k in nw.finishes_of(w, gk) if k in cat['fin_all'] and k in lists and k not in owned
                    and not cat['fin_info'][k]['paid']]
            g = offered.get(w['short'])
            if fins and on_page(g) and (best is None or len(fins) > len(best[1])):
                best = (w, fins)
            if fins and g and g['owned'] and g['kitOk'] is False and (held is None or len(fins) > len(held[1])):
                held = (w, fins)                # she holds it, but not as the page needs it: no finishes offered
        if held:
            w, fins = held
            name = 'a held gun the page offers no finishes for is refused (kit_layout), nothing is written'
            try:
                money.patch(b, [dict(rows[0], newValue=rows[0]['value'] + 1,
                                     pick=[{'w': w['short'], 'finishes': ['%08x' % k for k in fins], 'wear': False}])], POL)
                check(False, name, (p, w['short'], 'no error'))
            except money.SaveError as e:
                check(str(e) == 'kit_layout' and not offered[w['short']]['finishes'], name, (p, w['short'], e, getattr(e, 'detail', '')))
            n_refused += 1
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
print('saves %d, variants picked and shown %d, auto logs %d, held guns refused %d' % (n_saves, n_raised, n_auto_logs, n_refused))
check(n_saves >= 10 and n_raised > 0, 'enough saves seen')
print('%d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
sys.exit(1 if FAIL else 0)

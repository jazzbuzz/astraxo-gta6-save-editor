# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Uncensored outfits tab (2026-12-05, the owner's ask): the naked and underwear-only ready-made outfits carry
uncensored=True in the outfits list (neon_outfits.UNCENSORED, and since 2026-12-11 an own outfit marked "adult" in
rims/outfits.json) and the page shows them in a group of their own (ui/outfits.js). Display only.
Uses saves on this PC read only. Run: python engine/test_uncensored.py"""
import hashlib
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import neon_outfits as no  # noqa: E402

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:300])


names = {p['i']: (p['nth'], p['name']) for p in no.catalog()['presets']}
want = {0: (0, 'Naked'), 9: (0, 'Underwear'), 10: (0, 'Shower towel'), 12: (0, 'G-string'), 20: (0, 'Hoodie and underwear'),
        21: (0, 'Thong'), 27: (1, 'Naked'), 35: (1, 'Boxers'), 36: (1, 'Shower towel')}
check({i: names.get(i) for i in no.UNCENSORED} == want, 'UNCENSORED: Lucia Naked, Underwear, Shower towel, G-string, '
      'Hoodie and underwear, Thong; Jason Naked, Boxers, Shower towel', {i: names.get(i) for i in no.UNCENSORED})
check(not any(n in ('Bikini', 'Beach', 'Swim shorts', 'Bathrobe') for i, (_, n) in names.items() if i in no.UNCENSORED),
      'swimwear and the bathrobe stay with the normal outfits')

marked = {p['i'] for p in no.catalog()['presets'] if p.get('adult')}
check(not marked & set(range(61)) and all(p.get('own') for p in no.catalog()['presets'] if p['i'] in marked),
      'only an own outfit can carry the mark "adult", and none of the first five does', marked)
done = 0
seen = set()
for root in (Path.home() / 'GTA6SaveEditor', HERE / 'testdata'):
    for dp, _, fn in os.walk(root):
        if '.secrets' in dp or done >= 3:
            continue
        for f in fn:
            p = Path(dp) / f
            try:
                if p.stat().st_size < 100000 or p.open('rb').read(4) != b'JSAV':
                    continue
                b = p.read_bytes()
            except OSError:
                continue
            h = hashlib.sha1(b).hexdigest()
            if h in seen or done >= 3:
                continue
            seen.add(h)
            for nth in (0, 1):
                for bs in (False, True):
                    L = no.outfit_list(b, nth, body_sets=bs)
                    if not L['ok']:
                        continue
                    check(all(x['uncensored'] is (x['i'] in no.UNCENSORED or x['i'] in marked) for x in L['items'])
                          and any(x['uncensored'] for x in L['items']),
                          'save %s character %d body_sets %s: each outfit says whether it is uncensored' % (h[:8], nth, bs))
                    check(bs or not any(x['i'] in (0, 27) for x in L['items']),
                          'save %s character %d: Naked (a body set) still only offered when body sets are allowed' % (h[:8], nth))
            done += 1
check(done >= 2, 'at least 2 saves read', done)

# 2026-12-11: the Outfits page has groups in place of the tabs (ui/outfits.js). An outfit with the mark goes into the group
# "adult" (an own one stays with the ready-made ones), and a photo named in photos.adult is blurred until the user asks
js = (HERE.parent / 'ui' / 'outfits.js').read_text(encoding='utf-8')
groups = re.search(r"const GROUPS = \[([^\]]*)\]", js)
check(groups and "'adult'" in groups.group(1) and re.search(r"const hot = !!p\?\.uncensored\b", js) and re.search(r"\bown \? 'ready' : hot \? 'adult'", js),
      'the page shows them in a group of their own, "adult"', groups and groups.group(1))
check(re.search(r"blur = new Set\(ph\.adult \|\| \[\]\)", js) and re.search(r"const hidden = v => v\.blur && !S\.adult\b", js) and re.search(r"case 'ozAdult': S\.adult = !S\.adult", js),
      'a photo the engine marks as 18+ is blurred until the user asks for it')
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)

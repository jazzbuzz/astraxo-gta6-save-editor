# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/itemcatalog.py and engine/garmentdrops.py.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\wardrobe_ps5.json from Save Garage's published data (0.6.5, owner's ask 2026-12-06: "these save garage
have all correct source and build, its reliable"). Facts only: garment hashes, their wardrobe slot, which character, and
what a PS5 did with them. Save Garage's code is never run: its files are read with ast.literal_eval only.

  python -I tools\sg_wardrobe_extract.py <save-garage clone folder>

Source (Save Garage 1.51.0, GPL-3.0, NotHGM, https://github.com/NotHGM/save-garage):
  engine/itemcatalog.py ITEMS   every wardrobe-list (l 4) clothing item with its slot 's', character 'c' (L / J), the
                                internal name 'n' where known and tags 'tg': 'game' (seen in a game-written save, or one of
                                the 1,466 garments the game kept in the inventory after a load and save on Save Garage's
                                owner's PS5, 2 Dec 2026), 'edited' (only in edited saves), 'story' (the story gives it:
                                owning it early can clash with a mission), 'watch' (a gang hideout's luxury watch)
  engine/garmentdrops.py DROPPED the 934 garments that PS5 took out of the inventory after a load
Our own lists are added in: save_doctor.STORY_SETS (story sets, Save Garage 1.50.0) and money.LUXURY_WATCHES.

Written:
  garments  the 'game' clothing (not story, not a watch, not dropped) that garments.json and garments_extra.json lack,
            in our garments.json shape (item, slot, character, code, type, body, style, colour, name, group)
  story     every story garment (both lists), dropped     the PS5's dropped list,     watch     the luxury watches
"""
import ast, collections, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'engine'
sys.path.insert(0, str(ENGINE))
import money, save_doctor  # noqa: E402

M32 = 0xffffffff


def literals(path, names):
    t = ast.parse(path.read_text(encoding='utf-8'))
    out = {}
    for n in t.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in names:
            out[n.targets[0].id] = ast.literal_eval(n.value)
    return out


def dropped(path):
    s = path.read_text(encoding='utf-8')
    m = re.search(r'DROPPED = frozenset\(int\(h, 16\) for h in """(.*?)"""', s, re.S)
    ids = {int(h, 16) for h in m.group(1).split()}
    if not all(re.fullmatch(r'[0-9a-f]{8}', h) for h in m.group(1).split()):
        raise SystemExit('garmentdrops.py: not 8-hex ids')
    return ids


def main(sg):
    sg = Path(sg)
    items = literals(sg / 'engine' / 'itemcatalog.py', {'ITEMS'})['ITEMS']
    drop = dropped(sg / 'engine' / 'garmentdrops.py')
    head = (sg / '.git' / 'HEAD').read_text().strip() if (sg / '.git' / 'HEAD').exists() else ''
    commit = head
    if head.startswith('ref: '):
        ref = sg / '.git' / head[5:]
        commit = ref.read_text().strip() if ref.exists() else head
    g = json.load(open(ENGINE / 'neon' / 'garments.json', encoding='utf-8'))
    have = {x['item'] & M32 for x in g['garments']}
    try:
        have |= {x['item'] & M32 for x in json.load(open(ENGINE / 'neon' / 'garments_extra.json', encoding='utf-8'))['garments']}
    except (OSError, ValueError, KeyError):
        pass
    have |= {i & M32 for n in ('0', '1') for i, _ in money.unlocks().get('wardrobe', {}).get(n) or []}
    slot_group = {s['hash'] & M32: s['group'] for s in g['slots']}
    type_name = {t['code']: t['name'] for t in g['types']}
    clothing = [x for x in items if x['l'] == 4]
    # Save Garage's page category -> our group, from the garments both lists hold (for a slot we have no group for)
    ours = {x['item'] & M32: x for x in g['garments']}
    by_cat = collections.defaultdict(collections.Counter)
    for x in clothing:
        o = ours.get(int(x['id'], 16))
        if o:
            by_cat[x['cat']][o['group']] += 1
            if int(x['s'], 16) != o['slot'] & M32:
                raise SystemExit('slot disagrees for %s' % x['id'])
    cat_group = {c: n.most_common(1)[0][0] for c, n in by_cat.items()}
    story = {int(x['id'], 16) for x in clothing if 'story' in x['tg']}
    for s in save_doctor.STORY_SETS:
        for n in (0, 1):
            story |= {i & M32 for i in s[n]}
    watch = {int(x['id'], 16) for x in clothing if 'watch' in x['tg']} | {w & M32 for w in money.LUXURY_WATCHES}
    out = []
    for x in clothing:
        h = int(x['id'], 16)
        if h in have or 'game' not in x['tg'] or h in story or h in watch or h in drop or x['c'] not in ('L', 'J'):
            continue
        name = x.get('n') or ''
        code = name[len('garment_s01_'):] if name.startswith('garment_s01_') else None
        m = re.fullmatch(r'([a-z0-9]+)_(mr1|fr1)_(\d{3})_(\d{3})', code or '')
        if code and not m:
            code = None
        who = 'Lucia' if x['c'] == 'L' else 'Jason'
        if m and m.group(2) != ('fr1' if who == 'Lucia' else 'mr1'):
            raise SystemExit('body disagrees for %s' % x['id'])
        if code and money.joaat('garment_s01_' + code) & M32 != h:
            raise SystemExit('name hash disagrees for %s' % x['id'])
        slot = int(x['s'], 16)
        typ = m.group(1) if m else None
        out.append({'item': h, 'slot': slot, 'character': who, 'code': code, 'type': typ,
                    'body': m.group(2) if m else None, 'style': int(m.group(3)) if m else None,
                    'colour': int(m.group(4)) if m else None,
                    'name': type_name.get(typ) or (typ.capitalize() if typ else None) or x['cat'].replace('_', ' ').capitalize(),
                    'group': slot_group.get(slot) or cat_group.get(x['cat']) or 'Tops',
                    'src': 'savegarage', 'tags': sorted(t for t in x['tg'] if t != 'game') or None})
    out.sort(key=lambda x: (x['character'], x['group'], x['code'] or '', x['item']))
    data = {'_meta': {
        'generator': 'tools/sg_wardrobe_extract.py',
        'source': {'name': 'Save Garage', 'version': '1.51.0', 'commit': commit, 'by': 'NotHGM', 'licence': 'GPL-3.0',
                   'url': 'https://github.com/NotHGM/save-garage',
                   'files': ['engine/itemcatalog.py (ITEMS)', 'engine/garmentdrops.py (DROPPED)']},
        'what': 'Facts only (hashes, slots, characters, what a PS5 kept or dropped); no Save Garage code or text.',
        'evidence': 'garments: tagged game by Save Garage (seen in a game-written save, or kept by the game after a load '
                    'and save on Save Garage\'s owner\'s PS5, 2 Dec 2026). dropped: taken out by that PS5. story: the '
                    'story gives them (owning one early can clash with a mission). watch: gang hideout luxury watches.'},
        'garments': out,
        'story': sorted('%08x' % h for h in story),
        'watch': sorted('%08x' % h for h in watch),
        'dropped': sorted('%08x' % h for h in drop)}
    dst = ENGINE / 'neon' / 'wardrobe_ps5.json'
    dst.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    c = collections.Counter(x['character'] for x in out)
    print('wrote %s: %d garments (%s), %d story, %d watch, %d dropped' % (dst, len(out), dict(c), len(story), len(watch), len(drop)))


if __name__ == '__main__':
    main(sys.argv[1])

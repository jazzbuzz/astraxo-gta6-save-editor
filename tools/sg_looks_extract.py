# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/outfitdata.py, moddedlooks.py, garmentnames.py, gamewardrobeitems.py, itemcatalog.py,
# garmentdata.py, garmentfamilies.py and tryonpieces.py.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\story_looks.json from Save Garage's published outfits: the looks of the story, the modded looks and the
costumes that the Outfits page did not have yet (2026-12-11, the owner's ask: all of Save Garage's outfits). Facts only: each
look's garments and states, the name label and flag, the character, the mission and chapter it is from, the names of
pieces no other table here names, and which pieces are masks. Its code is never imported or run: the files are read with
ast, and the modded looks' few helpers (_whole, dict) are worked out here. Its notes and page texts are not copied.

  python -I tools\sg_looks_extract.py <save-garage clone folder>

What goes in (neon_outfits.story_looks reads it, next to named_outfits.json):
  story     outfitdata.OUTFITS rows built from the game's own outfits (src 'game'): the 391 story looks and the two
            "Coming Home" ones of chapter 1 that named_outfits.json lacks
  modded    moddedlooks.LOOKS (pieces the game's wardrobe does not put together), with names of our own (OUR_NAMES)
  costume   moddedlooks.COSTUME_LOOKS (mascots, animals, uniforms; most hold pieces made for other characters)
  also      outfits this editor has already (their n): the story group each belongs to. A look whose character and pieces
            we offer already is not in 'looks' a second time; it only gives its group here. So does an outfit that has a
            mission's name.
n is what the page sends and what an older edit may hold, so a look keeps its n for good: the numbers come from the file as
it is now, and only a new look gets the next free one of its set (neon_outfits.LOOK_SETS).
Checked before writing: every hash 8 hex digits, 1..60 kits, no garment twice, the label and flag, the character; and every
piece only an owner can wear (Save Garage's OWNED_ONLY rule) is in neon_outfits.ARMOUR, the rule this editor writes by.
"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import neon_outfits as N  # noqa: E402

NTH = {'lucia': 0, 'jason': 1}
HEX8 = re.compile(r'[0-9a-f]{8}')
OUT = ROOT / 'engine' / 'neon' / 'story_looks.json'
# a mission by our own Save Doctor's list (engine/save_doctor.py MISSION) that no story look of Save Garage is from: its
# outfit here (Lucia's hospital gown) goes with the story ones, the chapter is not known
MISSIONS = ('Hidden Charges',)
# the masks by Save Garage's PS5 test (outfits.py, the car trunk tip): the wardrobe's mask place, these kinds of garment,
# and three costume pieces; an air tank is taken off too but is no mask
MASK_SLOT = '31ef8d0c'
MASK_KIND = re.compile(r'masks[a-z]*|wrapbalaclava|wrapneckgaiter|wrapbandana')
MASK_COSTUME = ('6fa0a94b', '796bab68', 'cbab7572')
# listed in the wardrobe of Save Garage's owner's PS5 (6 Dec 2026, moddedlooks.py TESTED ON A PS5), each without its mask
SEEN_PS5 = ('l-md-all-black', 'l-md-anime', 'j-md-stealth')
# our own names of the modded looks and the costumes (what is in them, in plain words)
OUR_NAMES = {
    'l-md-anime': 'Black wetsuit, boots and doll mask', 'l-md-anime-gloves': 'Black unitard, gloves and boots',
    'l-md-rider-mask': 'Race biker with a ski mask', 'l-md-cartel-blackout': 'Cartel Heist with a respirator',
    'l-md-bird-ski': 'Bird in the Hand with a ski mask', 'l-md-wetsuit-ops': 'Black wetsuit, boots and respirator',
    'l-md-police-hockey': 'Police with a hockey mask', 'l-md-prologue-beanie': 'Hood up over a beanie',
    'l-md-pyjama-cop': 'Bunny pyjamas with a belt and gloves', 'l-md-moto-respirator': 'Leather biker with a respirator',
    'l-md-all-black': 'All black with a ski mask', 'l-md-wires': 'Leather jacket and wire mask',
    'j-md-stealth': 'Tactical black with a face mask', 'j-md-bodysuit': 'Black bodysuit and ski mask',
    'j-md-moto-respirator': 'Biker with a respirator', 'j-md-soldier-ski': 'Soldier with a ski mask',
    'j-md-hood-cap-ski': 'Hood, cap and ski mask', 'j-md-police-spikes': 'Police with a hockey mask',
    'j-md-bird-surgical': 'Bird in the Hand with a face mask', 'j-md-savage-hockey': 'Savage Glory with a hockey mask',
    'j-md-riot-hero': 'SWAT gear with a cape', 'j-md-tucked-tee': 'Tucked T-shirt, cap and face mask',
    'j-md-all-black': 'Black hoodie and hockey mask',
    'j-co-mascot-orange': 'Mascot with an orange head', 'j-co-mascot-cat': 'Pink cat mascot', 'j-co-mascot-eagle': 'Eagle mascot',
    'j-co-bunny': 'Rabbit', 'j-co-werewolf': 'Werewolf', 'j-co-reindeer': 'Reindeer', 'j-co-merman': 'Merman',
    'j-co-firefighter': 'Firefighter', 'j-co-pilot': 'Pilot', 'j-co-doctor': 'Doctor', 'j-co-demon': 'Wooden demon mask and horns',
    'j-co-security': 'Security guard', 'l-co-bunny': 'Onesie with a bunny mask', 'l-co-party-animal': 'Onesie with star glasses',
    'l-co-onesie-shades': 'Onesie with cat eye glasses', 'l-co-bunny-girl': 'Teddy, tights and bunny mask', 'l-co-devil': 'Devil with horns and claws',
    'l-co-maid': 'Maid', 'l-co-firefighter': 'Firefighter', 'l-co-doctor': 'Doctor', 'l-co-security': 'Security guard',
    # 2.1.4 (Save Garage 1.64.0's THE TACTICAL LOOK): built from pieces his catalogue has
    'j-md-swat-tactical': 'SWAT gear with a helmet and ski mask', 'l-md-swat-tactical': 'SWAT gear with a ski mask',
}
# 2.1.4: modded looks of Save Garage 1.64.0 that are not taken. Vicki's three outfits are made only of pieces other characters
# wear (his npcpiecedata, no wardrobe item): such an outfit came out empty on a PS5 (GitHub #312), and this editor's Outfit editor
# check refuses one (app._oe_guard npc_only_outfit), so the page would offer what it then refuses.
LEFT_OUT = {'l-md-vicki': 'npc_only', 'l-md-vicki-street': 'npc_only', 'l-md-vicki-beach': 'npc_only'}
# and of the few costume pieces no table names
OUR_PIECES = {
    'bc12dbd9': 'Cartoon gloves', '6d5688a9': 'Cartoon gloves', '18c35e07': 'Security polo shirt (navy)', '65601d69': 'Security polo shirt (navy)',
    '230f4b5f': 'Security cargo trousers (brown)', '6e46059e': 'Security cargo trousers (brown)', '7660646d': 'Security cap (black)',
    '8820ed70': 'Security cap (navy)', '1cd3b40f': 'Duty belt (black)',
}


def tree(path):
    return ast.parse(path.read_text(encoding='utf-8')).body


def literal(path, name):
    for n in tree(path):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == name:
            return ast.literal_eval(n.value)
    raise SystemExit('no %s in %s' % (name, path))


def commit_of(sg):
    head = (sg / '.git' / 'HEAD').read_text().strip()
    if head.startswith('ref: '):
        ref, packed = sg / '.git' / head[5:], sg / '.git' / 'packed-refs'
        head = ref.read_text().strip() if ref.exists() else next(
            (ln.split()[0] for ln in packed.read_text().splitlines() if ln.endswith(' ' + head[5:]) and ln[:1] not in '#^'), '')
    if not re.fullmatch(r'[0-9a-f]{40}', head):
        raise SystemExit('the Save Garage commit could not be read')
    return head


def armour_of(eng):
    """The pieces only an owner can wear, as Save Garage's outfits.owned_only has them: the vests its Wardrobe offers one at
    a time (items.VEST_GARMENTS: 8 names, and 2 without one) and the garments of the game's item list it does not offer."""
    j = lambda s: '%08x' % (N.M.joaat(s) & N.MASK)
    vests = {j('garment_s01_armortorsomilitary_%s_000_%03d' % (g, v)) for g in ('fr1', 'mr1') for v in (1, 2, 3, 4)} | {'c07229a3', '6ef3077f'}
    return vests | {h for h, v in literal(eng / 'gamewardrobeitems.py', 'NOT_OFFERED').items() if v[1] == 'garment'}


def modded(path, kits_of, armour):
    """moddedlooks.LOOKS and COSTUME_LOOKS as plain rows: names of constants, _whole(outfit id, extra pieces) and dict(a set
    of defaults, more) are worked out, anything else stops."""
    known = {}

    def value(n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, (ast.List, ast.Tuple)):
            return [value(x) for x in n.elts]
        if isinstance(n, ast.Dict):
            return {value(k): value(v) for k, v in zip(n.keys, n.values)}
        if isinstance(n, ast.Name) and n.id in known:
            return known[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_whole' and not n.keywords:
            a = [value(x) for x in n.args]
            return [list(k) for k in kits_of[a[0]] if k[0] not in armour] + [list(k) for k in a[1:]]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'dict' and len(n.args) <= 1:
            return dict(value(n.args[0]) if n.args else {}, **{k.arg: value(k.value) for k in n.keywords})
        raise SystemExit('moddedlooks.py line %d: a form this tool does not know' % n.lineno)
    for n in tree(path):
        if isinstance(n, ast.Assign):
            names, vals = n.targets[0], n.value
            if isinstance(names, ast.Tuple) and isinstance(vals, ast.Tuple):
                known.update({a.id: value(v) for a, v in zip(names.elts, vals.elts)})
            elif isinstance(names, ast.Name) and names.id != 'FEATURE':
                known[names.id] = value(vals)
    return known['LOOKS'], known['COSTUME_LOOKS'], known['COMBOS']


def tried_of(eng):
    """The pieces made for other characters (tryonpieces.PIECES): {hex: (a short name, its model, whether it is a mask, whether
    it stays a mask in the car trunk's list)}."""
    out = {}
    for n in tree(eng / 'tryonpieces.py'):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'PIECES':
            for c in n.value.elts:
                if getattr(c.func, 'id', None) == '_p':
                    a, kw = [ast.literal_eval(x) if isinstance(x, ast.Constant) else None for x in c.args], {k.arg: k.value for k in c.keywords}
                    name = re.sub(r' \([^()]*(?:costume|model \d)[^()]*\)$', '', a[3] or '').strip()      # "Lab coat (costume)" -> "Lab coat"
                    out[a[0]] = (name, a[4], a[2] == 'hats' and a[4].startswith('masks') and 'sub' not in kw, 'trunk' in kw and ast.literal_eval(kw['trunk']))
    return out


def masks_of(eng, pieces):
    """Which of `pieces` (hex) the game takes off as a mask when an outfit is worn from Saved Outfits (Save Garage's
    mask_piece, worked out from its tables)."""
    tried = tried_of(eng)
    items = {x['id']: x for x in literal(eng / 'itemcatalog.py', 'ITEMS')}
    found, named = literal(eng / 'garmentdata.py', 'FOUND'), literal(eng / 'outfitdata.py', 'NAMES')
    variants = literal(eng / 'garmentfamilies.py', 'VARIANTS')
    off = {m for _, m, _, trunk in tried.values() if not trunk}

    def mask(h):
        if h in MASK_COSTUME:
            return True
        if h in tried:
            return bool(tried[h][2] and tried[h][3])
        e = items.get(h) or {}
        name = e.get('n') or (found.get(h) or [None])[0] or named.get(h) or ''
        m = re.match(r'garment_s01_([a-z]+)_', name)
        kind, model = (m.group(1), None) if m else (None, None)
        if not m and h in variants:
            v = re.match(r'[LJ]:(([a-z]+)_(?:fr1|mr1)_\d{3})', variants[h][0])
            kind, model = (v.group(2), v.group(1)) if v else (None, None)
        return (e.get('s') == MASK_SLOT and kind != 'backpacktank') or bool(kind and MASK_KIND.fullmatch(kind) and model not in off)
    return sorted(h for h in pieces if mask(h))


def items_of(eng, worn):
    """The pieces (hex) among `worn` ({(character, hex)}) that the game keeps as items (its item list, clothes only: not hair or
    the like) and no list of this editor offers that character: the page says they are needed. Not the armour. And the
    other way round: the pieces our garment list offers that the game's item list does not hold (an outfit never gives one)."""
    n = next(n for n in tree(eng / 'gamewardrobeitems.py') if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'GAME_ITEMS')
    game = set(n.value.args[0].func.value.value.split())               # frozenset("""...""".split())
    other = {h for h, v in literal(eng / 'gamewardrobeitems.py', 'NOT_OFFERED').items() if v[1] != 'garment'} \
        | {x['id'] for x in literal(eng / 'itemcatalog.py', 'ITEMS') if x.get('k') != 'clothing'}
    offer = {(k, '%08x' % g['item']) for k in (0, 1) for g in N.garment_catalog(k)}
    return (sorted({h for k, h in worn if h in game and h not in other and (k, h) not in offer and int(h, 16) not in N.ARMOUR}),
            sorted({h for k, h in worn if h not in game and (k, h) in offer}))


def build(sg):
    sg = Path(sg)
    eng = sg / 'engine'
    version = re.search(r"^VERSION = '([0-9.]+)'", (eng / 'app.py').read_text(encoding='utf-8'), re.M).group(1)
    rows, shown = literal(eng / 'outfitdata.py', 'OUTFITS'), literal(eng / 'outfitdata.py', 'SHOWN_LABELS')
    labels_of = literal(eng / 'garmentnames.py', 'LABELS')
    armour = armour_of(eng)
    md, co, combos = modded(eng / 'moddedlooks.py', {o['id']: o['kits'] for o in rows}, armour)
    try:
        was = {(x['set'], x['id']): x['n'] for x in json.loads(OUT.read_text(encoding='utf-8'))['looks']}
    except (OSError, ValueError, KeyError, TypeError):
        was = {}
    if not N.catalog()['ok']:
        raise SystemExit('this editor\'s own outfit and garment files did not load')
    today = N.named_outfits() + N.preset_named(N.catalog()['presets'], N.named_outfits())
    have = {(o['nth'], frozenset('%08x' % g for g, _ in o['kits'])): o['n'] for o in reversed(today)}

    def kits_of(o):
        kits = [(g, s) for g, s in o['kits']]
        if not 0 < len(kits) <= N.KITS_MAX or len({g for g, _ in kits}) != len(kits) or not all(HEX8.fullmatch(x) for k in kits for x in k):
            raise SystemExit('%s: kits' % o['id'])
        bad = [g for g, _ in kits if g in armour and int(g, 16) not in N.ARMOUR]
        if bad:
            raise SystemExit('%s: %s is a piece only an owner can wear that neon_outfits.ARMOUR lacks' % (o['id'], bad))
        return kits

    def group_of(o):
        return {'group': o['group'], 'chapter': o['chapter'], 'mission': o.get('mission')}
    looks, also, missions = [], {}, {}
    for o in rows:
        if o['src'] != 'game':
            continue
        nth, kits = NTH[o['who']], kits_of(o)
        if not isinstance(o['group'], str) or o['chapter'] not in (None, 'side', 1, 2, 3, 4, 5) or not HEX8.fullmatch(o['label']) \
                or type(o['flag']) is not int or not 0 <= o['flag'] < 100:
            raise SystemExit('%s: group, chapter, label or flag' % o['id'])
        if o.get('mission'):
            missions.setdefault(o['mission'], o['chapter'])
        n = have.get((nth, frozenset(g for g, _ in kits)))
        if n is not None:
            also.setdefault(n, dict(group_of(o), no=o.get('number')))
            continue
        # our own name: the mission and a number when it has more than one look, "Story look" and a number without one; the
        # two chapter 1 looks without a number are named after the mission and their group
        num, title = o.get('number'), o.get('title') or o['name']
        single = not num or title == o['group']
        base = 'Story look' if o['group'] == 'Story looks' else 'Chapter %s look' % o['chapter'] if o['group'] == 'Chapter %s' % o['chapter'] else o['group']
        name = base if single else '%s %02d' % (base, num)
        if not num:
            name = '%s, %s' % (o['name'], {'blue_crop_jeans': 'crop top and jeans', 'blue_crop_shorts': 'crop top and shorts'}[o['variant']])
        main = [i for d in o.get('descIds') or [] for i, (g, _) in enumerate(kits) if g == d][:2]
        looks.append(dict({'id': o['id'], 'nth': nth, 'set': 'story', 'name': name}, **group_of(o), no=num, label=o['label'],
                          flag=o['flag'], main=main, kits=[list(k) for k in kits]))
    for group, part in (('modded', [x for x in md if x.get('group') != 'costume']), ('costume', co)):
        for o in part:
            if o['id'] in LEFT_OUT:
                continue
            kits = kits_of(o)
            if (NTH[o['who']], frozenset(g for g, _ in kits)) in have:
                continue
            if o['id'] not in OUR_NAMES:
                raise SystemExit('%s (%s): give it a name of ours in OUR_NAMES' % (o['id'], o['title']))
            looks.append({'id': o['id'], 'nth': NTH[o['who']], 'set': group, 'name': OUR_NAMES[o['id']], 'label': '%08x' % N.OUTFIT_LABEL, 'flag': 0,
                          # untested: no PS5 and no save of the game's own shows this mix; the game may hide it or drop a piece
                          'untested': any(combos[c]['evidence'] == 'untested' for c in o['combos']), 'ps5': o['id'] in SEEN_PS5,
                          'kits': [list(k) for k in kits]})
    for o in today:                                   # an outfit we have with a mission's name goes with that mission
        if o['n'] not in also and (o['name'] in missions or o['name'] in MISSIONS):
            also[o['n']] = {'group': o['name'], 'chapter': missions.get(o['name']), 'mission': o['name'], 'no': None}
    used = set(was.values())
    for x in looks:
        n = was.get((x['set'], x['id']))
        if n is None:
            lo, hi = N.LOOK_SETS[x['set']]
            n = next(k for k in range(max([lo] + [u + 1 for u in used if lo <= u < hi]), hi))
            used.add(n)
        x['n'] = n
    looks = [dict({'n': x.pop('n')}, **x) for x in looks]
    if len({x['n'] for x in looks}) != len(looks) or any(not N.LOOK_SETS[x['set']][0] <= x['n'] < N.LOOK_SETS[x['set']][1] for x in looks):
        raise SystemExit('the numbers are not one per look')
    worn = {(x['nth'], g) for x in looks for g, _ in x['kits']} | {(o['nth'], '%08x' % g) for o in today for g, _ in o['kits']}
    pieces = {g for _, g in worn}
    ours, names, tried = N.M.garment_names(), {}, tried_of(eng)
    for g in pieces:                                  # the pieces no table of ours names
        it = N.catalog()['by_item'].get(int(g, 16))
        t = (labels_of.get(g) or [None])[0] or (tried.get(g) or [None])[0] or OUR_PIECES.get(g)
        if g not in ours and not (it and it.get('name')) and g not in N.families()['names'] and isinstance(t, str) and 0 < len(t) <= 80:
            names[g] = t
    bare = {g for x in looks for g, _ in x['kits'] if g not in names and N.piece_name(int(g, 16)) is None}
    if bare - set(names):
        raise SystemExit('pieces without a name (OUR_PIECES): %s' % sorted(bare))
    texts = {k: v[0] for k, v in shown.items() if HEX8.fullmatch(k)}
    texts.update({o['label']: o['name'] for o in rows if o['src'] == 'game' and o.get('name')})
    used_labels = {x['label'] for x in looks} - {'%08x' % N.OUTFIT_LABEL}
    if used_labels - set(texts):
        raise SystemExit('labels without a text: %s' % sorted(used_labels - set(texts))[:5])
    return {'_meta': {
        'generator': 'tools/sg_looks_extract.py',
        'copyright': 'Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the additional terms in NOTICE-SaveGarage)',
        'source': {'name': 'Save Garage', 'version': version, 'commit': commit_of(sg), 'by': 'NotHGM', 'licence': 'GPL-3.0',
                   'url': 'https://github.com/NotHGM/save-garage',
                   'files': ['engine/outfitdata.py (OUTFITS built from the game\'s own outfits, SHOWN_LABELS)', 'engine/moddedlooks.py (LOOKS, COSTUME_LOOKS)',
                             'engine/garmentnames.py (LABELS: names of outfit pieces)', 'engine/gamewardrobeitems.py (which pieces the game keeps as items)',
                             'engine/outfits.py, tryonpieces.py, itemcatalog.py, garmentdata.py, garmentfamilies.py (which pieces are masks, names of costume pieces)']},
        'what': 'Facts only (garments, states, label, flag, mission, chapter, piece names, masks); no Save Garage code or page text. Modified by Astra XO: other form, our own names for looks without a mission.',
        'tested': 'Three modded looks (ps5) were listed on Save Garage\'s owner\'s PS5 on 6 Dec 2026, without their masks. No story look and no costume was tried on a PS5.'},
        'labels': {k: texts[k] for k in sorted(used_labels)}, 'names': dict(sorted(names.items())), 'masks': masks_of(eng, pieces), **dict(zip(('items', 'noItem'), items_of(eng, worn))),
        'also': [[n, also[n]] for n in sorted(also)], 'looks': looks}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    d = build(sys.argv[1])
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    lines = ['{"_meta":' + dump(d['_meta'])] + [',"%s":%s' % (k, dump(d[k])) for k in ('labels', 'names', 'masks', 'items', 'noItem')] \
        + [',"also":[', ',\n'.join(dump(x) for x in d['also']), '],"looks":[', ',\n'.join(dump(x) for x in d['looks']), ']}']
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    c = {s: [sum(1 for x in d['looks'] if x['set'] == s and x['nth'] == n) for n in (0, 1)] for s in N.LOOK_SETS}
    print('wrote %s: %d looks (Lucia, Jason): %s; %d outfits we had with a story group, %d piece names, %d masks'
          % (OUT.name, len(d['looks']), c, len(d['also']), len(d['names']), len(d['masks'])))

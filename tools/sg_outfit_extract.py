# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/outfitdata.py.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\named_outfits.json from Save Garage's published saved outfits (0.6.5, the owner's ask 2026-12-06: "these
save garage have all correct source and build, its reliable"; only what we lack). Facts only: each outfit's garments and
states, the game's own name label (WardrobeName) and flag, which character, and whether a PS5 listed it. Save Garage's
code is never run: the file is read with ast.literal_eval only. Its notes and other text are not copied.

  python -I tools\sg_outfit_extract.py <save-garage clone folder>

Source (Save Garage 1.51.0, GPL-3.0, NotHGM, https://github.com/NotHGM/save-garage): engine/outfitdata.py OUTFITS, the
outfits of two finished third-party saves (the mega save, thanks to slaysohard; the "100%" save), three from a community
save (src 'modded'), the ones captured with the Leonida mod menu or built with the Outfit Studio and listed and worn on
Save Garage's owner's PS5 on 2-4 Dec 2026 (src 'leonida', and one 'game'), and SHOWN_LABELS (the game's text of each
label). Every one is kept (0.6.5, 2026-12-06): 20 of the 50 have the garments and states of one of our presets
(engine\neon\outfit_presets.json, the owner's own rims\outfits.json) for the same character, and 'preset' says which.
Our presets go into a slot the game's wardrobe does not list, so those 20 were not in the game's Saved Outfits list
before ("all the outfits are broken", the owner); here they are, with their game name.
Checked here before writing: every garment and state a 32-bit hash, 1..60 kits, no garment twice, label and flag
numbers, the character lucia or jason; the name is the game's text for the label (SHOWN_LABELS) when Save Garage
names it.
"""
import ast, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import neon_outfits  # noqa: E402

NTH = {'lucia': 0, 'jason': 1}
M32 = 0xffffffff


def literal(path, name):
    t = ast.parse(path.read_text(encoding='utf-8'))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == name:
            return ast.literal_eval(n.value)
    raise SystemExit('no %s in %s' % (name, path))


def _HEX8(s):
    return isinstance(s, str) and len(s) == 8 and all(c in '0123456789abcdef' for c in s)


def h(v):
    x = int(v, 16) if isinstance(v, str) else v
    if type(x) is not int or not 0 <= x <= M32:
        raise ValueError(v)
    return x


def main(sg):
    sg = Path(sg)
    src = sg / 'engine' / 'outfitdata.py'
    outfits, shown = literal(src, 'OUTFITS'), literal(src, 'SHOWN_LABELS')
    head = (sg / '.git' / 'HEAD').read_text().strip() if (sg / '.git' / 'HEAD').exists() else ''
    commit = head
    if head.startswith('ref: '):
        ref = sg / '.git' / head[5:]
        packed = sg / '.git' / 'packed-refs'
        if ref.exists():
            commit = ref.read_text().strip()
        elif packed.exists():                   # a fresh clone keeps its branch in packed-refs
            commit = next((ln.split()[0] for ln in packed.read_text().splitlines()
                           if ln.endswith(' ' + head[5:]) and not ln.startswith(('#', '^'))), head)
    if len(commit) != 40:
        raise SystemExit('the Save Garage commit could not be read: %r' % commit)
    have = {(p['nth'], tuple(p['kits'])): p['i'] for p in neon_outfits.catalog()['presets']}
    out, had = [], []
    for o in outfits:
        nth = NTH[o['who']]
        kits = [(h(g), h(s)) for g, s in o['kits']]
        if not 0 < len(kits) <= neon_outfits.KITS_MAX or len({g for g, _ in kits}) != len(kits):
            raise SystemExit('%s: kits' % o['id'])
        label, flag = h(o['label']), o['flag']
        if type(flag) is not int or not 0 <= flag < 100:
            raise SystemExit('%s: flag' % o['id'])
        if (nth, tuple(kits)) in have:
            had.append(o['id'])
        game = shown.get('%08x' % label)
        name = o.get('name')
        if name is not None and game is not None and game[0] != name:
            raise SystemExit('%s: name %r is not the game text %r' % (o['id'], name, game[0]))
        out.append({'id': o['id'], 'nth': nth, 'name': name, 'variant': (o.get('variant') or '').replace('_', ' ') or None,
                    'label': label, 'flag': flag, 'src': o['src'],
                    # listed and worn on a PS5 (Save Garage's owner's, 2-4 Dec 2026): the captured / built ones and the
                    # ones Save Garage marks tested
                    'ps5': o['src'] in ('leonida', 'game') or o.get('tested') is True,
                    'slot': o['slot'] if len(o['slot']) == 8 else None, 'preset': have.get((nth, tuple(kits))),
                    'kits': [[g, s] for g, s in kits]})
    # the game's text of each WardrobeName Save Garage knows (SHOWN_LABELS, and its outfits' names): display only, so a
    # slot of the list shows its name whatever outfit holds it
    labels = {k: v[0] for k, v in shown.items() if _HEX8(k) and isinstance(v[0], str)}
    for o in outfits:
        if o.get('name') and _HEX8(o['label']):
            labels.setdefault(o['label'], o['name'])
    data = {'_meta': {
        'generator': 'tools/sg_outfit_extract.py',
        'source': {'name': 'Save Garage', 'version': '1.51.0', 'commit': commit, 'by': 'NotHGM', 'licence': 'GPL-3.0',
                   'url': 'https://github.com/NotHGM/save-garage', 'files': ['engine/outfitdata.py (OUTFITS, SHOWN_LABELS)'],
                   'thanks': 'slaysohard (the mega save); the Leonida captures and Outfit Studio builds tested on Save '
                             'Garage\'s owner\'s PS5'},
        'what': 'Facts only (garments, states, the game\'s name label and flag, PS5 results); no Save Garage code or text.',
        'presets': 'the %d outfits that are also one of our presets (see preset): %s' % (len(had), ', '.join(had))},
        'labels': dict(sorted(labels.items())), 'outfits': out}
    dst = ROOT / 'engine' / 'neon' / 'named_outfits.json'
    dst.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
    print('wrote %s: %d outfits (%d Lucia, %d Jason; %d listed on a PS5 upstream); %d also one of our presets'
          % (dst, len(out), sum(1 for x in out if x['nth'] == 0), sum(1 for x in out if x['nth'] == 1),
             sum(1 for x in out if x['ps5']), len(had)))


if __name__ == '__main__':
    main(sys.argv[1])

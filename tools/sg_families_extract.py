# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/garmentfamilies.py, engine/garmentnames.py and engine/outfitdata.py.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\garment_families.json from Save Garage's garment families (the owner, 2026-12-10: the Clothing page
like Save Garage's, with credit). Display only: the page groups the colours of one garment on one card and draws each
colour as a round dot. Nothing that checks or writes a save reads it.

  python -I tools\sg_families_extract.py <save-garage clone folder>

Save Garage's files are read as text (ast.literal_eval of one named table each); its code is never imported or run.
Kept: only the clothes this editor lists (neon_outfits.garment_catalog, both characters). Out:
  families  [[key, the game's English name of the style or null], ...]
  items     {item (8 hex): [index in families, colour name or null, '#rrggbb' or null, flags]}
            flags: 1 = the colour name is Save Garage's own (worked out, not the game's), 2 = the rgb is too
  names     {item: name} of the pieces of the outfits this editor offers that engine/garment_names.json has no name for
  missions  the names of our named outfits that are the name of a mission in Save Garage's story outfits
"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import neon_outfits  # noqa: E402

HEX8 = re.compile(r'[0-9a-f]{8}')
RGB = re.compile(r'#[0-9a-f]{6}')


def literal(path, name):
    for n in ast.parse(path.read_text(encoding='utf-8')).body:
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


def build(sg):
    eng = Path(sg) / 'engine'
    fams, variants = literal(eng / 'garmentfamilies.py', 'FAMILIES'), literal(eng / 'garmentfamilies.py', 'VARIANTS')
    version = re.search(r"^VERSION = '([0-9.]+)'", (eng / 'app.py').read_text(encoding='utf-8'), re.M).group(1)
    keys, items, families = {}, {}, []
    for nth in (0, 1):
        for g in neon_outfits.garment_catalog(nth):
            h = '%08x' % g['item']
            v = variants.get(h)
            if v is None or h in items:
                continue
            key, colour, cfrom, rgb, rfrom = v[:5]
            if not HEX8.fullmatch(h) or key not in fams or not (colour is None or isinstance(colour, str) and 0 < len(colour) <= 80) \
                    or not (rgb is None or RGB.fullmatch(rgb)):
                raise SystemExit('%s: not the known shape: %r' % (h, v))
            if key not in keys:
                keys[key] = len(families)
                families.append([key, fams[key][4]])
            items[h] = [keys[key], colour, rgb, (1 if cfrom == 'derived' else 0) | (2 if rgb and rfrom == 'derived' else 0)]
    have, known, names = neon_outfits.M.garment_names(), {}, literal(eng / 'garmentnames.py', 'LABELS')
    for nth in (0, 1):
        for o in list(neon_outfits.named_offer(nth)) + list(neon_outfits.preset_offer(nth, True)):
            for k in o['kits']:
                h = '%08x' % (k[0] & 0xffffffff)
                n = (names.get(h) or [None])[0]
                if h not in have and isinstance(n, str) and 0 < len(n) <= 80:
                    known[h] = n
    story = {o.get('mission') for o in literal(eng / 'outfitdata.py', 'OUTFITS') if o.get('story') and o.get('mission')}
    ours = {o['name'] for o in neon_outfits.named_outfits() if o['name'] and o['src'] != 'preset'}
    return {'_meta': {'generator': 'tools/sg_families_extract.py', 'copyright': 'Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the additional terms in NOTICE-SaveGarage)',
                      'source': {'name': 'Save Garage', 'version': version, 'commit': commit_of(Path(sg)), 'by': 'NotHGM', 'licence': 'GPL-3.0',
                                 'url': 'https://github.com/NotHGM/save-garage',
                                 'files': ['engine/garmentfamilies.py (FAMILIES, VARIANTS)', 'engine/garmentnames.py (LABELS: names of outfit pieces)', 'engine/outfitdata.py (OUTFITS: the mission names)']},
                      'what': 'Display only: garment families, colour names and swatches of the clothes this editor lists. Modified by Astra XO: only those clothes, other form.',
                      'form': 'items: hash -> [family, colour name, rgb, flags]; flags 1 = colour name worked out by Save Garage, 2 = rgb worked out'},
            'missions': sorted(story & ours), 'names': dict(sorted(known.items())), 'families': families, 'items': dict(sorted(items.items()))}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    d = build(sys.argv[1])
    text = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('"families":', '\n"families":').replace('"items":', '\n"items":').replace('"missions":', '\n"missions":').replace('"names":', '\n"names":')
    (ROOT / 'engine' / 'neon' / 'garment_families.json').write_text(text + '\n', encoding='utf-8', newline='\n')
    print('%d clothes in %d families; %d colour names, %d with rgb; %d outfit piece names; missions %s' % (len(d['items']), len(d['families']),
          sum(v[1] is not None for v in d['items'].values()), sum(v[2] is not None for v in d['items'].values()), len(d['names']), len(d['missions'])))

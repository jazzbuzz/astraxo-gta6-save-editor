# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/standoutdata.py and ui/art/standouts/.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\standouts.json and engine\standouts\*.webp from Save Garage's standout vehicles (0.8.4, the
owner's ask 2026-12-08: "Sure with their pictures as well"). Facts only: model, spec, item and preset hashes, the parts
(the game's own words, in its order), the name, and DKSus17's photo of each car on his PS5. Save Garage's code is never
run: standoutdata.py is read with ast.literal_eval only.

  python -I tools\sg_standout_extract.py <save-garage clone folder>

Source (Save Garage 1.55.0, GPL-3.0, NotHGM, https://github.com/NotHGM/save-garage; the standouts and their photos by
DKSus17, pull request #92, tested on his PS5 on 4 Dec 2026):
  engine/standoutdata.py RECIPES   (model, preset) -> name, spec, item, saved_preset, parts, children, checksum
  ui/art/standouts/<model>-<preset>.webp   DKSus17's own captures, 720 x 405 WebP (ui/art/CREDITS.md)
Every fact is checked here before it is written: the checksum as Save Garage's standout.checksum makes it, the model
is one of engine\neon\vehicles.json's with a build, spec = joaat(<model>_base_spec), item =
joaat(vehiclespec_<model>_base_spec_item), saved preset = the key's preset, every part a 32-bit number, no tracker or
omitted part. The child rows (wear, trunk and mod items under a garage car) are not used: the phone list writes none
for any car, as for every other car it adds. A photo must be a RIFF/WEBP file under 512 KiB.
"""
import ast, hashlib, json, shutil, sys, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
from money import joaat  # noqa: E402

M32 = 0xffffffff
TRACKERS = {0x3a402c7e, 0x499debec, 0x6cfddd3e, 0xbcd8a25f, 0x24532939, 0x2650b00f, 0x41c9fac3}
PIC_MAX = 512 * 1024
CREDIT = 'DKSus17 via Save Garage'


def literal(path, name):
    t = ast.parse(path.read_text(encoding='utf-8'))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == name:
            return ast.literal_eval(n.value)
    raise SystemExit('no %s in %s' % (name, path))


def checksum(model, preset, r):
    """Save Garage standout.checksum: zlib CRC-32 of the recipe's identity as compact JSON."""
    values = (model, preset, r['spec'], r['item'], r['saved_preset'], list(r['parts']), [list(c) for c in r['children']])
    return zlib.crc32(json.dumps(values, separators=(',', ':')).encode('ascii'))


def main(sg):
    sg = Path(sg)
    recipes = literal(sg / 'engine' / 'standoutdata.py', 'RECIPES')
    art = sg / 'ui' / 'art' / 'standouts'
    models = json.loads((ROOT / 'engine' / 'neon' / 'vehicles.json').read_text('utf-8'))['models']
    by_hash = {m['hash'] & M32: m for m in models if m.get('build')}
    head = (sg / '.git' / 'HEAD').read_text().strip() if (sg / '.git' / 'HEAD').exists() else ''
    commit = head
    if head.startswith('ref: '):
        ref = sg / '.git' / head[5:]
        commit = ref.read_text().strip() if ref.exists() else head
    version = ''
    for line in (sg / 'engine' / 'app.py').read_text('utf-8').splitlines():
        if line.startswith('VERSION'):
            version = ast.literal_eval(line.split('=', 1)[1].strip())
    pic_dir = ROOT / 'engine' / 'standouts'
    pic_dir.mkdir(exist_ok=True)
    out, skipped = [], []
    for (model, preset), r in recipes.items():
        m = by_hash.get(model & M32)
        parts = list(r['parts'])
        why = None
        # json.dumps of a tuple gives a list: the checksum is over lists, as Save Garage's own (tuples there too)
        if checksum(model, preset, r) != r['checksum']:
            why = 'checksum'
        elif m is None:
            why = 'model not buildable here'
        elif r['spec'] != joaat(m['id'] + '_base_spec') or r['item'] != joaat('vehiclespec_%s_base_spec_item' % m['id']):
            why = 'spec or item not the model\'s own'
        elif r['saved_preset'] != preset or not 0 < preset <= M32:
            why = 'preset'
        elif not parts or not all(type(p) is int and 0 < p <= M32 for p in parts) or set(parts) & TRACKERS:
            why = 'parts'
        if why:
            skipped.append((r['name'], why))
            continue
        stem = 'so_%08x_%08x' % (model, preset)
        src = art / ('%08x-%08x.webp' % (model, preset))
        pic = None
        if src.is_file():
            data = src.read_bytes()
            if not (len(data) <= PIC_MAX and data[:4] == b'RIFF' and data[8:12] == b'WEBP'):
                raise SystemExit('%s: not a small WebP file' % src.name)
            shutil.copyfile(src, pic_dir / (stem + '.webp'))
            pic = {'stem': stem, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'from': 'ui/art/standouts/' + src.name}
        out.append({'key': '%08x-%08x' % (model, preset), 'model': model, 'model_id': m['id'], 'preset': preset,
                    'spec': r['spec'], 'item': r['item'], 'name': r['name'], 'source': r['source'], 'parts': parts,
                    'children_left_out': len(r['children']), 'picture': pic})
    keep = {x['picture']['stem'] + '.webp' for x in out if x['picture']}
    for f in pic_dir.glob('*.webp'):
        if f.name not in keep:
            f.unlink()                                       # a photo this run did not write (a recipe gone upstream)
    data = {'_meta': {
        'generator': 'tools/sg_standout_extract.py',
        'source': {'name': 'Save Garage', 'version': version, 'commit': commit, 'by': 'NotHGM', 'licence': 'GPL-3.0',
                   'url': 'https://github.com/NotHGM/save-garage', 'files': ['engine/standoutdata.py (RECIPES)', 'ui/art/standouts/ (photos)'],
                   'research': 'DKSus17 (pull request #92): the standout recipes and his own PS5 captures'},
        'what': 'Facts only (hashes, part lists, names) and DKSus17\'s photos; no Save Garage code.',
        'credit': CREDIT,
        'pictures': 'engine/standouts/<stem>.webp: DKSus17\'s own captures on his PS5 (firmware 14.40, 4 Dec 2026), as '
                    'Save Garage ships them (720 x 405 WebP), unchanged. They show Grand Theft Auto VI, (c) Rockstar '
                    'Games. Shown only with the label "%s". Not GPL (Save Garage NOTICE: artwork and images).' % CREDIT,
        'how': 'Offered on the phone list as a unique car: the model\'s normal spec and item with these parts, '
               'OriginalPresets = the preset, a serial and record number of its own, no tracker, no child rows. A trial '
               'until the owner tests it on his PS5.',
        'skipped': [{'name': n, 'why': w} for n, w in skipped]},
        'standouts': out}
    dst = ROOT / 'engine' / 'neon' / 'standouts.json'
    dst.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (pic_dir / 'CREDITS.txt').write_text(
        'The pictures in this folder are DKSus17\'s own captures of standout vehicles on his PlayStation 5 (firmware '
        '14.40, 4 December 2026), made for Save Garage (https://github.com/NotHGM/save-garage, pull request #92) and '
        'shipped there in ui/art/standouts as 720 x 405 WebP. They are copied here unchanged by '
        'tools/sg_standout_extract.py and renamed so_<model>_<preset>.webp.\n'
        'They show Grand Theft Auto VI, (c) Rockstar Games / Take-Two Interactive. They are not under the GPL.\n'
        'The editor shows each one only with the visible label "%s".\n\n'
        'picture\tvehicle\tSave Garage file\n' % CREDIT
        + ''.join('%s.webp\t%s\t%s\n' % (x['picture']['stem'], x['name'], x['picture']['from']) for x in out if x['picture']),
        encoding='utf-8')
    print('wrote %s: %d standouts (%d with a photo), %d skipped%s' % (
        dst, len(out), sum(1 for x in out if x['picture']), len(skipped),
        ''.join('\n  skipped %s: %s' % s for s in skipped)))


if __name__ == '__main__':
    main(sys.argv[1])

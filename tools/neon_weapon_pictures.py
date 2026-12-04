"""Gun pictures for the Armory, from Neon Tide's assets/weapons (GTABase.com pictures).

  python tools\\neon_weapon_pictures.py [--neon <neon-tide folder>] [--width 360] [--quality 72] [--check]

GTABase.com owns these pictures ("All Rights Reserved"). The owner of this editor asked GTABase.com and was allowed
to use them on 2026-12-01 on the condition that each picture is credited, so the page must show "(c) GTABase.com" on
every one. They are not covered by this project's GPL licence and must not be reused elsewhere.
Writes engine/neon/pictures/weapons/<weapon id>.webp, index.json (weapon id -> name, page) and CREDITS.txt.
Separate from tools/neon_extract.py, which only manages pictures/vehicles/.
"""
import argparse, glob, io, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'engine', 'neon', 'pictures', 'weapons')
GRANT = ('Used in the AstraXO GTA VI Save Editor with the permission of GTABase.com, given to the owner on 2026-12-01 '
         'on the condition that the pictures are credited. Every picture is shown with a "(c) GTABase.com" label.')


def neon_folder(arg):
    if arg:
        return arg
    found = sorted(glob.glob(os.path.join(os.path.dirname(ROOT), 'neon-tide-*')))
    if not found:
        sys.exit('Neon Tide not found next to the project: pass --neon <folder>')
    return max(found, key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--neon'); ap.add_argument('--width', type=int, default=360)
    ap.add_argument('--quality', type=int, default=72); ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    src = os.path.join(neon_folder(a.neon), 'assets', 'weapons')
    rows = {}
    with open(os.path.join(src, '_credits.txt'), encoding='utf-8') as f:
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) == 4 and parts[0] != 'weapon id' and parts[2] == 'GTABase.com':
                rows[parts[0]] = {'name': parts[1], 'page': parts[3]}
    from PIL import Image, features
    if not features.check('webp'):
        sys.exit('this Pillow has no WebP support')
    lanczos = getattr(getattr(Image, 'Resampling', Image), 'LANCZOS')
    files, missing = {}, []
    for wid in sorted(rows):
        path = os.path.join(src, wid + '.jpg')
        if not os.path.isfile(path):
            missing.append(wid)
            continue
        with Image.open(path) as im:
            im = im.convert('RGB')
            if im.width > a.width:
                im = im.resize((a.width, max(1, round(im.height * a.width / im.width))), lanczos)
            im.info = {}
            buf = io.BytesIO()
            im.save(buf, 'WEBP', quality=a.quality, method=6)
        files[wid + '.webp'] = buf.getvalue()
    index = {wid: rows[wid] for wid in sorted(rows) if wid not in missing}
    files['index.json'] = (json.dumps(index, indent=1, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8')
    credits = ['Weapon pictures in this folder: (c) GTABase.com (https://www.gtabase.com/gta-6/weapons/), All Rights Reserved.',
               GRANT,
               'They are NOT covered by this project\'s GPL licence and may not be reused elsewhere without GTABase.com\'s',
               f'permission. Taken from Neon Tide\'s assets/weapons and resized to {a.width} px wide WebP (quality {a.quality}).',
               'The pictures show Grand Theft Auto VI, (c) Rockstar Games.', '', 'picture\tweapon\tpage']
    credits += [f"{wid}.webp\t{index[wid]['name']}\t{index[wid]['page']}" for wid in index]
    files['CREDITS.txt'] = ('\n'.join(credits) + '\n').encode('utf-8')
    changed = []
    for name, data in sorted(files.items()):
        path = os.path.join(OUT, name)
        old = open(path, 'rb').read() if os.path.isfile(path) else None
        if old != data:
            changed.append(name)
            if not a.check:
                os.makedirs(OUT, exist_ok=True)
                with open(path, 'wb') as f:
                    f.write(data)
    size = sum(len(v) for k, v in files.items() if k.endswith('.webp'))
    print(f'{len(index)} pictures ({size / 1024:.0f} KB), {len(changed)} files {"would change" if a.check else "written"}'
          + (f'; missing: {", ".join(missing)}' if missing else ''))
    return 1 if a.check and changed else 0


if __name__ == '__main__':
    sys.exit(main())

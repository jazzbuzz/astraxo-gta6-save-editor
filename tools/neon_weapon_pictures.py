# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Gun pictures for the Armory, from Neon Tide's assets/weapons (GTABase.com pictures).

  python tools\\neon_weapon_pictures.py [--neon <neon-tide folder>] [--width 360] [--quality 72] [--check]

GTABase.com owns these pictures ("All Rights Reserved"). The owner of this editor asked GTABase.com and was allowed
to use them on 2026-12-01 on the condition that each picture is credited, so the page must show "(c) GTABase.com" on
every one. They are not covered by this project's GPL licence and must not be reused elsewhere.
Writes engine/neon/pictures/weapons/<weapon id>.webp, index.json (weapon id -> name, page) and CREDITS.txt.
Separate from tools/neon_extract.py, which only manages pictures/vehicles/.

Extra pictures (2026-12-05, the owner: "we need to add all the pictures of the weapons"): tools/neon_extra/weapons/ is
this editor's own folder, not Neon Tide's. It holds GTABase.com pictures of weapons Neon Tide has no picture of, taken
from each weapon's own GTABase.com page, with their rows in its _credits.txt (weapon id, weapon, GTABase.com, page,
picture address). Same owner, same permission, same credit. An extra picture wins over Neon Tide's copy (GTABase's
newer photo of the same weapon). Every picture gets one neat look (neon_catalog._weapon_look: dark photos cut out and
centred on one dark backdrop, light-wall photos cropped around the item; 360x202, WebP quality 82).
"""
import argparse, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA = os.path.join(ROOT, 'tools', 'neon_extra', 'weapons')
sys.path.insert(0, os.path.join(ROOT, 'engine'))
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
    ap.add_argument('--quality', type=int, default=82); ap.add_argument('--check', action='store_true')
    ap.add_argument('--extra', default=EXTRA, help='the extra pictures folder (default tools/neon_extra/weapons; none when missing)')
    a = ap.parse_args()
    src = os.path.join(neon_folder(a.neon), 'assets', 'weapons')
    rows = {}
    with open(os.path.join(src, '_credits.txt'), encoding='utf-8') as f:
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) == 4 and parts[0] != 'weapon id' and parts[2] == 'GTABase.com':
                rows[parts[0]] = {'name': parts[1], 'page': parts[3]}
    paths = {wid: os.path.join(src, wid + '.jpg') for wid in rows}
    extra = []                                  # this editor's own extra pictures, for weapons Neon Tide has none of
    wiki = []                                   # of those, the GTA Wiki ones (2026-12-05, the owner's permission)
    mics = []                                   # and the six.mics.dev ones (GTA VI Explorer by Mic Scripts, their permission)
    xcred = os.path.join(a.extra, '_credits.txt') if a.extra else ''
    if xcred and os.path.isfile(xcred):
        with open(xcred, encoding='utf-8') as f:
            for line in f:
                parts = line.rstrip('\n').split('\t')
                if len(parts) == 5 and parts[0] != 'weapon id' and parts[2] in ('GTABase.com', 'GTA Wiki', 'six.mics.dev'):
                    pic = next((os.path.join(a.extra, parts[0] + x) for x in ('.jpg', '.png', '.webp')
                                if os.path.isfile(os.path.join(a.extra, parts[0] + x))), None)
                    if pic:
                        rows[parts[0]] = {'name': parts[1], 'page': parts[3]}
                        paths[parts[0]] = pic
                        if parts[2] == 'GTA Wiki':
                            wiki.append(parts[0])
                        if parts[2] == 'six.mics.dev':
                            mics.append(parts[0])
                        extra.append(parts[0])
    from PIL import features
    if not features.check('webp'):
        sys.exit('this Pillow has no WebP support')
    import neon_catalog
    files, missing = {}, []
    for wid in sorted(rows):
        path = paths[wid]
        if not os.path.isfile(path):
            missing.append(wid)
            continue
        files[wid + '.webp'] = neon_catalog._encode(path, a.width, a.quality, weapon=True)
    index = {wid: rows[wid] for wid in sorted(rows) if wid not in missing}
    files['index.json'] = (json.dumps(index, indent=1, ensure_ascii=False, sort_keys=True) + '\n').encode('utf-8')
    credits = ['Weapon pictures in this folder: (c) GTABase.com (https://www.gtabase.com/gta-6/weapons/), All Rights Reserved.',
               GRANT,
               'They are NOT covered by this project\'s GPL licence and may not be reused elsewhere without GTABase.com\'s',
               f'permission. Taken from Neon Tide\'s assets/weapons; each made neat (cut out on one dark backdrop, or cropped), {a.width} px wide WebP (quality {a.quality}).',
               *([f'{len(extra)} of them are not from Neon Tide: the owner\'s editor took them itself from each weapon\'s own',
                  'GTABase.com page on 2026-12-05 (tools/neon_extra/weapons/_credits.txt names each picture file), for weapons',
                  f'Neon Tide has no picture of, or has an older photo of; made neat the same way: {", ".join(sorted(extra))}.']
                 if extra else []),
               *([f'{len(wiki)} of these extra pictures are from the GTA Wiki (https://gta.wiki), not GTABase.com: {", ".join(sorted(wiki))}.',
                  'The GTA Wiki gave the owner of this editor permission to use its GTA VI weapon pictures in this editor (the owner,',
                  '2026-12-05), on the condition that the GTA Wiki is credited: every one of them is shown with a "via GTA Wiki" label',
                  'instead, and its row below gives its file page on the wiki (the link back). Not under this project\'s GPL licence,',
                  'nor under CC BY-NC-SA (the licence of the wiki\'s text). Taken only from the wiki\'s article and image addresses',
                  'that its robots.txt allows.'] if wiki else []),
               *([f'{len(mics)} more are from GTA VI Explorer by Mic Scripts (https://six.mics.dev): renders of the game\'s own 3D',
                  'models (weapons and props), used with Mic Scripts\' permission (given to the owner of this editor on 2026-12-02 for',
                  'their data, credit "via six.mics.dev (Mic Scripts)"): every one of them is shown with a "via six.mics.dev" label',
                  'instead, and its row below gives the model\'s page there. Not under this project\'s GPL licence. Their robots.txt',
                  f'allows it. {", ".join(sorted(mics))}.'] if mics else []),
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
    if extra:
        print(f'{len(extra)} extra pictures from {a.extra}')
    print(f'{len(index)} pictures ({size / 1024:.0f} KB), {len(changed)} files {"would change" if a.check else "written"}'
          + (f'; missing: {", ".join(missing)}' if missing else ''))
    return 1 if a.check and changed else 0


if __name__ == '__main__':
    sys.exit(main())

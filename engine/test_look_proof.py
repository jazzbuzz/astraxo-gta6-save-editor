# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""Is the NPC of a Character Swap card proven (C4, helper PROOF, 2026-12-22): engine/look_proof.py and its data, the pictures of
ui/characters, Arnica's face in engine/stage3d.py, the 'sure' of characters_looks(). Offline; reads no save.
Run: python -B -X utf8 engine/test_look_proof.py"""
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
UI = HERE.parent / 'ui'
sys.path.insert(0, str(HERE))
import look_proof as L          # noqa: E402
import look_proof_data as D     # noqa: E402
import characters as C          # noqa: E402
import stage3d                  # noqa: E402

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:600])


CL = C.CL
LOOKS = {(C.WHO[r['inv']], r['id']): r for r in C.looks()}
ALL_IDS = {i for _, i in LOOKS}
role = lambda who, k: C.CD.OWN[who].get(k) or CL.ROLES.get(k)
RX = re.compile(rb'"\$0x41acf8eb":\{"\$data":"0x([0-9a-f]{16})"\},"\$0xead733fc":\{"\$data":"0x([0-9a-f]{16})"\},"\$0xd689b17f":\{"\$data":"0x([0-9a-f]{16})"\}')


def face(kit):
    """A head's face: its drawing and its two face textures (the drawing alone is the same for nearly every head)."""
    m = RX.search(CL.ALL_CACHE.get(kit) or b'')
    return m.groups() if m else None


# ---- A: every look has a verdict and a proof; nothing else is in the table
check(set(D.PROOF) == set(LOOKS) == set(D.HOW), 'A: every look of Character Swap has a verdict and a how, and no other one', (len(D.PROOF), len(LOOKS), set(D.PROOF) ^ set(LOOKS)))
check(all(v in L.VERDICTS for v in D.PROOF.values()), 'A: verdicts are game, code or empty')
check(all(h.partition('+')[0].partition(':')[0] in L.WHY for h in D.HOW.values()), 'A: every how starts with a known proof')
check(all(L.how(*k) for k in D.PROOF), 'A: every look says how it was proven (or why not)')
GAME, CODE = {'ps5', 'detector', 'eye', 'twin'}, {'model', 'twin'}
bad = [k for k, v in D.PROOF.items() if v == 'game' and D.HOW[k].partition('+')[0].partition(':')[0] not in GAME
       or v == 'code' and D.HOW[k].partition('+')[0].partition(':')[0] not in CODE
       or v == '' and D.HOW[k].partition('+')[0].partition(':')[0] in GAME | CODE]
check(not bad, 'A: a verdict goes with its kind of proof only', bad[:8])
n = defaultdict(int)
for v in D.PROOF.values():
    n[v] += 1
check(n['game'] >= 90 and n['code'] >= 600, 'A: about 96 checked by a game picture, 636 by the face', dict(n))
check(D.PROOF[('lucia', 'joh_hostess')] == D.PROOF[('jason', 'kyle_monster')] == D.PROOF[('lucia', 'mandy')] == 'game', 'A: the owner’s PS5 photos count as game pictures')
check(D.PROOF[('jason', 'cal_2')] == 'game' and D.HOW[('jason', 'cal_2')] == 'twin:cal', 'A: Cal 2 has exactly Cal’s head and eyes: checked through Cal')
check(D.PROOF[('jason', 'maleek_rivers')] == '' and D.PROOF[('lucia', 'arnica')] == '', 'A: Maleek (3D head is another) and Arnica (no face in her picture) are not proven')
check(all(D.PROOF[('jason', i)] == '' for i in ('donnie', 'raul', 'tyrone_havenall', 'donnie_2', 'raul_2', 'kyle_2')), 'A: a model with two faces: not proven which (Donnie, Raul, Tyrone Havenall and the second cards)')

# ---- B: the face of every 'code' look (and every picture-proven one) is the only face of its game model in our own tables
heads = defaultdict(set)
for (who, sg), p in CL.PRESETS.items():
    if p.get('model'):
        for h in C._heads_of(who, p):
            heads[(who, p['model'].lower().replace('npc_', '0x').replace('ped_', '0x'))].add(face(h))
odd = []
for (who, i), v in D.PROOF.items():
    if D.HOW[(who, i)].partition('+')[0] not in ('model', 'detector', 'eye'):
        continue
    p = C._preset(C.WHO.index(who), i)
    mine = {face(h) for h in C._heads_of(who, p)}
    if None in mine or len(mine) != 1 or heads[(who, p['model'].lower().replace('npc_', '0x').replace('ped_', '0x'))] != mine:
        odd.append(i)
check(not odd, 'B: the 3D face = the code’s face: each such look’s game model has exactly this one face in our tables', odd[:10])
tw = C._preset(1, 'cal_2'), C._preset(1, 'cal')
check({face(h) for h in C._heads_of('jason', tw[0])} == {face(h) for h in C._heads_of('jason', tw[1])}
      and sorted(k for k, _ in tw[0]['face'] if role('jason', k) == 'eyes') == sorted(k for k, _ in tw[1]['face'] if role('jason', k) == 'eyes'), 'B: Cal 2 and Cal: same face textures and eyes')
dn = C._preset(1, 'donnie'), C._preset(1, 'donnie_2')
check({face(h) for h in C._heads_of('jason', dn[0])} != {face(h) for h in C._heads_of('jason', dn[1])}, 'B: Donnie and Donnie 2 have two different faces')

# ---- C: no bad picture is still used
gone = sorted(D.BAD_PICS | D.UNSURE_PICS)
check({'andrew_node', 'hector_bookie', 'maleek_rivers'} <= D.BAD_PICS and set(gone) <= ALL_IDS, 'C: the three wrong pictures are named, all ids exist')
check(not [i for i in gone if (UI / 'characters' / ('%s.webp' % i)).exists()], 'C: no file of a bad or unclear picture in ui/characters')
js = (UI / 'characters.js').read_text(encoding='utf-8')
# (2026-12-24 the owner: no maker's name in the tool: the page has no credit lines any more, they stand in NOTICE.md)
credit = js[js.index('const CREDIT = '):js.index('].flatMap(', js.index('const CREDIT = '))] if 'const CREDIT = ' in js else ''
named = set(re.findall(r'[a-z0-9_]+', ' '.join(re.findall(r"'([a-z0-9_ ]{20,})'", credit))))
check(not named & set(gone), 'C: the credit lines name none of them', sorted(named & set(gone)))
files = {p.stem for p in (UI / 'characters').glob('*.webp')}
check(named <= files and len(files) == 93, 'C: every credited picture is there; 93 pictures in all', (sorted(named - files), len(files)))
check(all(L.pic_ok(i) for i in files if i != 'hulk') and not any(L.pic_ok(i) for i in gone), 'C: pic_ok() agrees with the files')
jay = (UI / 'characters' / 'jaylah.webp').read_bytes()
check(jay[:4] == b'RIFF' and jay[8:12] == b'WEBP', 'C: Jaylah’s picture (cut again so her face shows) is a webp')

# ---- D: Arnica's face picture shows no face: no hash for her look, and the faces list never names it
w = {'file': 'npc/lucia/arnica.n1.glb', 'bytes': 10}
j = {'format': 'save-garage-npc3d/1', 'looks': {'lucia': {'arnica': {'hash': '62a2299a', 'kind': 'cast', 'base': w},
                                                         'andrea': {'hash': '13ee48c8', 'kind': 'cast', 'base': dict(w, file='npc/lucia/andrea.n1.glb')}}}}
got, _ = stage3d.build_npc(j)
check(got['lucia']['arnica']['hash'] == '' and got['lucia']['andrea']['hash'] == '13ee48c8', 'D: build_npc gives Arnica no face hash, others keep theirs')
check(stage3d.face_list({'format': 'save-garage-npc-thumbs/1', 'items': ['62a2299a', '0x13EE48C8']}) == {'13ee48c8'}, 'D: the faces list leaves her picture out')
check(stage3d.NO_FACE == {('lucia', k): v for k, v in D.NO_FACE_PIC.items()} and L.HIDDEN_FACES == {'62a2299a'}, 'D: stage3d and the proof data name the same face')

# ---- E: what characters_looks() sends
import app  # noqa: E402
rows = app.characters_looks()['looks']
# 2.2.0 FACES AND HEADS: the heads that only a left-out look has are cards of their own, a face and nothing else. Nobody proved who they are, so
# they have no proof row and say '' (the page: "Not checked yet"); every other row still has exactly its verdict
only = [r for r in rows if r.get('only')]
check(len(rows) == len(LOOKS) + len(only) and all(r['sure'] == D.PROOF[(C.WHO[r['inv']], r['id'])] for r in rows if not r.get('only')), 'E: every row has its sure')
check(sorted((r['inv'], r['id']) for r in only) == sorted(C._ONLY) and len(C._ONLY) == 72 and {r['only'] for r in only} == {'face'}
      and all(r['sure'] == '' and (C.WHO[r['inv']], r['id']) not in D.PROOF for r in only), 'E: the 72 faces of 2.2.0 have no proof row and say so', len(only))
f3 = {r['id']: r.get('face3d') for r in rows if r.get('face3d')}
check(f3.get('andres') == 'andres_deleon' and f3.get('celine') == 'hotel_widow' and len(f3) == 9 and 'maleek_rivers' not in f3, 'E: face3d where the 3D figures know a look by another id', f3)
check(not [r['id'] for r in rows if r['id'] in gone and r['pic']], 'E: no row of a bad or unclear picture has a picture')

print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)

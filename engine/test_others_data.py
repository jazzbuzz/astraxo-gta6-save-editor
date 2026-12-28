# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The lists of others are data files beside the program, not code (2026-12-23, 2.2.0; engine/others_data.py, engine/others/*.json).
  A  every list is there, loads, keeps its credit lines, and the module gives exactly its names (nothing is read at the import)
  B  without the files (the public source before tools/get_pictures.py): every module still imports, gives empty lists, says so in
     one plain line per list, and the parts that use them answer without an error
  C  the build lists and the export know the folder
No save is written, no PS5, no network.  Run: python -I -X utf8 engine/test_others_data.py"""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import others_data as O  # noqa: E402

n = bad = 0


def check(ok, what, more=''):
    global n, bad
    n += 1
    if not ok:
        bad += 1
    print('%s %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '  ' + str(more)[:400]), flush=True)


# ---------------------------------------------------------------- A. with the files
ALL = sorted([x[0] + '.json' for x in O.LISTS.values()] + list(O.OWN))
files = sorted(os.listdir(os.path.join(HERE, 'others')))
check(files == ALL, 'A1 engine/others holds exactly the lists of others_data.LISTS and OWN', files)
CREDIT = {'npc_card': 'GTABase', 'npc_codes': 'XenoKing', 'animals': 'XENO', 'sitepieces': 'six.mics.dev', 'crowd': 'players posted',
          'npcindex': 'Copyright (c) 2026 ACDevkit and the Kerosene contributors', 'barber_more': 'six.mics.dev',
          'allparts': 'XENO Custom Build', 'allpeople': 'XENO Custom Build', 'headcodes': 'XENO Custom Build', 'worn_fix': 'XENO'}
for mod, (name, names) in O.LISTS.items():
    with open(os.path.join(HERE, 'others', name + '.json'), encoding='utf-8') as f:
        doc = json.load(f)
    about = '\n'.join(doc.get('about', []))
    check(set(doc) == {'about', 'names'} and list(doc['names']) == list(names), 'A2 %s.json: its credit lines and exactly the names %s' % (name, ', '.join(names)), list(doc))
    check(CREDIT[name] in about, 'A3 %s.json keeps the credit lines of its module (%s)' % (name, CREDIT[name]), about[:300])
    src = open(os.path.join(HERE, mod + '.py'), encoding='utf-8').read()
    check(len(src) < 8000 and 'others_data' in src, 'A4 engine/%s.py only loads the list (%d characters)' % (mod, len(src)))
import drawings, moreshapes  # noqa: E402
with open(os.path.join(HERE, 'others', 'moreshapes.json'), encoding='utf-8') as f:
    about = '\n'.join(json.load(f).get('about', []))
check('XENO Custom Build' in about and 'about' not in moreshapes.the_list() and b'XENO' not in moreshapes._LIST['raw'], 'A3 moreshapes.json keeps its credit lines; the page gets the list alone', about[:300])
with open(os.path.join(HERE, 'others', 'rig.bin'), 'rb') as f:
    about = f.read(2000).decode('latin-1')
check('XENO Custom Build' in about and 'Save Garage' in about and b'XENO' not in moreshapes.rig(), 'A3 rig.bin keeps its credit lines; the page gets the map alone', about[:300])
check('Save Garage' in str(drawings._open()['about']) and 'Boyley1996' in str(drawings._open()['about']) and len(drawings.kits()) > 44000, 'A3 drawings.bin keeps its credit lines (Save Garage, Boyley1996)', str(drawings._open()['about'])[:300])
import inks
with open(os.path.join(HERE, 'others', 'inks.json'), encoding='utf-8') as f:
    about = str(json.load(f)['about'])
check('XENO Custom Build' in about and 'about' not in inks.rows() and len(inks.rows()['rows']) == 4493, 'A3 inks.json keeps its credit lines; the page gets the list alone', about[:300])
check(set(O.OWN) == {'moreshapes.json', 'drawings.bin', 'rig.bin', 'inks.json', 'inkplaces.json', 'inkmap.bin', 'prints.json', 'chrome.json', 'partcolours.json', 'customs.json', 'customs.bin', 'chains.json', 'chains.bin'} and all(os.path.isfile(os.path.join(HERE, m + '.py')) for m in O.OWN.values()), 'A3 a list with a reader of its own names that reader', O.OWN)
import chains  # noqa: E402
import customs  # noqa: E402
about = str(chains.doc()['about'])
check('XENO Custom Build' in about and 'written permission' in about and 'about' not in chains.lists() and len(chains.lists()['rows']) == 1207, 'A3 chains.json keeps its credit lines; the page gets the list alone', about[:300])
about = str(customs.doc()['about'])
check('XENO Custom Build' in about and 'written permission' in about and 'about' not in customs.lists() and len(customs.lists()['cuts']) == 2003, 'A3 customs.json keeps its credit lines; the page gets the lists alone', about[:300])
r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', '''import sys; sys.path.insert(0, %r)
import npc_card_data, npc_codes_data, animals_data, sitepieces_data, crowd_data, npcindexdata
print(sum(k in vars(m) for m in (npc_card_data, npc_codes_data, animals_data, sitepieces_data, crowd_data, npcindexdata) for k in ('LOOKS', 'MODELS', 'ANY', 'SHA', 'PEOPLE', 'PIECES')))
print(len(npcindexdata.PIECES), len(npcindexdata.PEOPLE), len(npc_card_data.LOOKS), len(crowd_data.PEOPLE), len(animals_data.XENO_PARTS), len(npc_codes_data.MODELS), len(sitepieces_data.DATA_Z))
print('PIECES' in vars(npcindexdata), type(npcindexdata.PEOPLE).__name__, type(next(iter(npcindexdata.PIECES.values()))).__name__)
from npc_card_data import STORY; print(len(STORY))
import others_data; print(others_data.MISSING)''' % HERE], capture_output=True, text=True, timeout=120)
out = r.stdout.split('\n')
check(r.returncode == 0 and out[0] == '0', 'A5 nothing is read at the import (the editor starts as fast as before)', r.stdout + r.stderr)
nums = [int(x) for x in out[1].split()] if r.returncode == 0 else []
check(len(nums) == 7 and all(x > 0 for x in nums) and nums[0] > 10000 and nums[1] > 1000, 'A6 at the first use every list is there', out[1:2])
check(r.returncode == 0 and out[2] == 'True tuple tuple' and int(out[3]) > 50 and out[4] == '[]' and not r.stderr.strip(),
      'A7 then they are plain names of the module (tuples stay tuples), "from ... import" works too, no line on stderr', r.stdout + r.stderr)
check(O.load('barber_more', BEARDS={})['BEARDS'] and len(O.load('barber_more', BEARDS={})['BEARDS']) == 56, 'A8 the 56 more beards of Jason load')
# a round trip of every kind of value the files can hold
odd = {'t': (1, 'a', (2.5, None)), 'f': frozenset({'x', ('y', 1)}), 's': {3, 4}, 'd': {('a', 1): [True, b'\x00\xff'], 7: {'$t': 1}}, 'l': [[], {}, '']}
with tempfile.TemporaryDirectory() as tmp:
    O.dump('odd', {'ODD': odd}, ['# about'], os.path.join(tmp, 'odd.json'))
    keep = O.FOLDER
    O.FOLDER = tmp
    back = O.load('odd', ODD=None)['ODD']
    O.FOLDER = keep
check(back == odd and type(back['t'][2]) is tuple and type(back['f']) is frozenset and type(back['s']) is set and back['d'][7] == {'$t': 1},
      'A9 tuples, sets, frozensets, bytes and keys that are no text come back as they were', back)

# ---------------------------------------------------------------- B. without the files
CALLS = r'''import sys, io, json, traceback; sys.path.insert(0, %r)
import others_data; others_data.FOLDER = %r
res = {}
def t(name, f):
    try:
        v = f(); res[name] = ['ok', len(v) if hasattr(v, '__len__') else repr(v)[:60]]
    except Exception as e:
        res[name] = ['error', '%%s: %%s' %% (type(e).__name__, str(e)[:200])]
import npc_card_data as A, npc_codes_data as B, animals_data as C, sitepieces_data as D, crowd_data as E, npcindexdata as F, barber_more as G, allparts_data as I, allpeople_data as J, headcodes_data as K, wornfix_data as W
t('names', lambda: [K.PLACE, K.EYES, W.SWAP, A.LOOKS, A.STORY, A.WHERE, B.MODELS, B.ALONE, C.XENO_PARTS, C.XENO_NPC, C.SAVES, C.ANY, C.WORN, C.WHEEL, C.OUTFIT, C.LOOK, D.SHA, D.DATA_Z, E.PEOPLE, F.PEOPLE, F.PIECES, F.OUTFIT_SEEN, F.COUNTS, G.BEARDS, I.PLACES, I.CARDS, J.CODES, J.GROUPS, J.PEOPLE, J.FACES, J.OUTFITS, J.IDEAS, J.LOOKS])
import zlib, base64
res['empty'] = all(not x for x in [A.LOOKS, A.STORY, B.MODELS, C.XENO_PARTS, C.ANY, E.PEOPLE, F.PEOPLE, F.PIECES, G.BEARDS, I.CARDS, J.PEOPLE, J.OUTFITS, K.PLACE, K.EYES, W.SWAP]) and \
    json.loads(zlib.decompress(base64.b64decode(D.DATA_Z))) == {'layers': [], 'm': [], 'sn': {}, 'subs': [], 'tags': []}
import app
t('app', lambda: app.VERSION)
import barber_more, npc_card, crowd, animals, npc_code, npcindex, npc_find, anypiece, allparts
t('barber_more.entries', barber_more.entries)
t('npc_card.ids', npc_card.ids)
t('npc_card.card', lambda: npc_card.card('jason', 'kai'))
t('crowd.looks', crowd.looks)
t('animals.rows', animals.rows)
t('npc_code.read', lambda: npc_code.read('0x5CAB126B'))
t('npcindex.find', lambda: npcindex.find('shirt'))
t('npcindex.info', lambda: npcindex.info('c3eec7e4'))
t('npc_find.find', lambda: npc_find.find('kai'))
t('anypiece.read', lambda: anypiece.read('0xC3EEC7E4'))
t('app.barber', lambda: app._barber_mod())
t('allparts', lambda: [allparts.parts(), allparts.people(), allparts.outfits(0), allparts.pics()])
import moreshapes, drawings, headcodes, anywear, look_parts
t('moreshapes', lambda: [moreshapes.the_list(), moreshapes.model_of('00000000000000ff')])
t('moreshapes.rig', lambda: moreshapes.answer('/api/stage3d/more/rig', '127.0.0.1', {'Host': '127.0.0.1:1', 'X-Stage3D': '1'})[0])
t('moreshapes.ink', lambda: [moreshapes.answer('/api/stage3d/more/' + x, '127.0.0.1', {'Host': '127.0.0.1:1', 'X-Stage3D': '1'})[0] for x in ('ink', 'inkmap', 'prints', 'parts')])
import inks
t('inks.rows', lambda: [inks.rows(), sorted(inks.places())])
t('drawings', lambda: [drawings.kits(), drawings.has('c3eec7e4'), drawings.place('c3eec7e4')])
t('anywear.seats', anywear.seats)
t('headcodes.owns', lambda: [headcodes.owns('jason'), headcodes.register()])
t('look_parts.offer', look_parts.offer)
print('RESULT ' + json.dumps(res))'''
with tempfile.TemporaryDirectory() as empty:
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', CALLS % (HERE, empty)], capture_output=True, text=True, timeout=300, cwd=empty)
    res = json.loads(r.stdout.split('RESULT ', 1)[1]) if 'RESULT ' in r.stdout else {}
    lines = [x for x in r.stderr.split('\n') if 'Astra XO: the list' in x]
check(r.returncode == 0 and res.get('names', [''])[0] == 'ok' and res.get('empty') is True, 'B1 without the files every module imports and gives its names, all empty', r.stdout[-500:] + r.stderr[-1500:])
said = sorted(re.findall(r'engine/others/(\w+\.\w+)', '\n'.join(lines)))
check(said == ALL, 'B2 one plain line per missing list, each once', ('not said', sorted(set(ALL) - set(said)), 'too often', sorted({x for x in said if said.count(x) > 1}), lines))
check(all(re.fullmatch(r'Astra XO: the list engine/others/\w+\.(?:json|bin) is not here \(\w+\); that part shows less\. python tools/get_pictures\.py brings it\.', x) for x in lines), 'B3 the line is plain words and says how to get it', lines[:2])
for k in ('app', 'barber_more.entries', 'npc_card.ids', 'npc_card.card', 'crowd.looks', 'animals.rows', 'npc_code.read', 'npcindex.find', 'npcindex.info', 'npc_find.find', 'app.barber', 'allparts', 'moreshapes', 'drawings', 'anywear.seats',
          'headcodes.owns', 'look_parts.offer'):
    check(res.get(k, ['missing'])[0] == 'ok', 'B4 without the files %s answers without an error' % k, res.get(k))
a = res.get('anypiece.read', ['missing', ''])
check(a[0] == 'ok' or 'AnyError' in a[1], 'B5 without the files the paste box answers or refuses in its own words (no crash)', a)

# ---------------------------------------------------------------- C. the build lists know the folder
def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()
check(re.search(r'engine\\others\\\*\.json;engine\\others', read('update_app.ps1')) is not None, 'C1 update_app.ps1 puts engine/others/*.json into the Windows build')
check(re.search(r'engine/others/\*\.json:engine/others', read('tools/build_unix.sh')) is not None, 'C2 tools/build_unix.sh puts it into the Mac and Linux builds')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import compare_build  # noqa: E402
check('others' in compare_build._data_names(HERE), 'C3 tools/compare_build.py compares the folder in a build, file by file (every data folder of engine)')
check('engine/others/' in read('tools/export_source.py'), 'C4 tools/export_source.py leaves the folder out of the public source')
import get_pictures  # noqa: E402
held = re.compile(re.search(r"OTHERS = re\.compile\(r'([^']+)'\)", read('tools/export_source.py')).group(1))
check(all(held.match('engine/others/' + f) for f in ALL) and all(get_pictures.NAME.fullmatch('engine/others/' + f) for f in ALL),
      'C5 every file of the folder stays out of the public source, and tools/get_pictures.py can bring it', ALL)
check(re.search(r'engine\\others\\\*\.bin;engine\\others', read('update_app.ps1')) is not None and 'engine/others/*.bin:engine/others' in read('tools/build_unix.sh'), 'C6 both build lists carry the drawing records (.bin)')
# a built program: its data is under _MEIPASS/engine/others, not beside the module (2026-12-24: the shapes list was looked for beside it)
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, 'engine', 'others'))
    with open(os.path.join(tmp, 'engine', 'others', 'moreshapes.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(moreshapes.NONE, shapes={'00000000000000ff': ['x']}), f)
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', '''import sys; sys._MEIPASS = %r; sys.path.insert(0, %r)
import others_data, drawings, moreshapes, allparts
print(list(moreshapes.the_list()['shapes']), others_data.folder() == %r, drawings.path().startswith(%r))''' % (tmp, HERE, os.path.join(tmp, 'engine', 'others'), tmp)],
                       capture_output=True, text=True, timeout=120)
check(r.stdout.strip() == "['00000000000000ff'] True True", 'C7 a built program finds the lists in its own folder (_MEIPASS/engine/others)', r.stdout + r.stderr[-600:])
print('%d checks, %d failed' % (n, bad))
sys.exit(1 if bad else 0)

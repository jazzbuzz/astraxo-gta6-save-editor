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
files = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'others')) if f.endswith('.json'))
check(files == sorted(x[0] for x in O.LISTS.values()), 'A1 engine/others holds exactly the lists of others_data.LISTS', files)
CREDIT = {'npc_card': 'GTABase', 'npc_codes': 'XenoKing', 'animals': 'XENO', 'sitepieces': 'six.mics.dev', 'crowd': 'players posted',
          'npcindex': 'Copyright (c) 2026 ACDevkit and the Kerosene contributors', 'barber_more': 'six.mics.dev',
          'allparts': 'XENO Custom Build', 'allpeople': 'XENO Custom Build'}
for mod, (name, names) in O.LISTS.items():
    with open(os.path.join(HERE, 'others', name + '.json'), encoding='utf-8') as f:
        doc = json.load(f)
    about = '\n'.join(doc.get('about', []))
    check(set(doc) == {'about', 'names'} and list(doc['names']) == list(names), 'A2 %s.json: its credit lines and exactly the names %s' % (name, ', '.join(names)), list(doc))
    check(CREDIT[name] in about, 'A3 %s.json keeps the credit lines of its module (%s)' % (name, CREDIT[name]), about[:300])
    src = open(os.path.join(HERE, mod + '.py'), encoding='utf-8').read()
    check(len(src) < 8000 and 'others_data' in src, 'A4 engine/%s.py only loads the list (%d characters)' % (mod, len(src)))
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
import npc_card_data as A, npc_codes_data as B, animals_data as C, sitepieces_data as D, crowd_data as E, npcindexdata as F, barber_more as G, allparts_data as I, allpeople_data as J
t('names', lambda: [A.LOOKS, A.STORY, A.WHERE, B.MODELS, B.ALONE, C.XENO_PARTS, C.XENO_NPC, C.SAVES, C.ANY, C.WORN, C.WHEEL, C.OUTFIT, C.LOOK, D.SHA, D.DATA_Z, E.PEOPLE, F.PEOPLE, F.PIECES, F.OUTFIT_SEEN, F.COUNTS, G.BEARDS, I.PLACES, I.CARDS, J.CODES, J.GROUPS, J.PEOPLE, J.FACES, J.OUTFITS, J.IDEAS, J.LOOKS])
import zlib, base64
res['empty'] = all(not x for x in [A.LOOKS, A.STORY, B.MODELS, C.XENO_PARTS, C.ANY, E.PEOPLE, F.PEOPLE, F.PIECES, G.BEARDS, I.CARDS, J.PEOPLE, J.OUTFITS]) and \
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
print('RESULT ' + json.dumps(res))'''
with tempfile.TemporaryDirectory() as empty:
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', CALLS % (HERE, empty)], capture_output=True, text=True, timeout=300, cwd=empty)
    res = json.loads(r.stdout.split('RESULT ', 1)[1]) if 'RESULT ' in r.stdout else {}
    lines = [x for x in r.stderr.split('\n') if 'Astra XO: the list' in x]
check(r.returncode == 0 and res.get('names', [''])[0] == 'ok' and res.get('empty') is True, 'B1 without the files every module imports and gives its names, all empty', r.stdout[-500:] + r.stderr[-1500:])
check(sorted(re.findall(r'engine/others/(\w+)\.json', '\n'.join(lines))) == sorted(x[0] for x in O.LISTS.values()), 'B2 one plain line per missing list, each once', lines)
check(all(re.fullmatch(r'Astra XO: the list engine/others/\w+\.json is not here \(\w+\); that part shows less\. python tools/get_pictures\.py brings it\.', x) for x in lines), 'B3 the line is plain words and says how to get it', lines[:2])
for k in ('app', 'barber_more.entries', 'npc_card.ids', 'npc_card.card', 'crowd.looks', 'animals.rows', 'npc_code.read', 'npcindex.find', 'npcindex.info', 'npc_find.find', 'app.barber', 'allparts'):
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
print('%d checks, %d failed' % (n, bad))
sys.exit(1 if bad else 0)

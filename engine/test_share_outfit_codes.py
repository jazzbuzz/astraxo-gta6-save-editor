# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.19 Trial, Copy all my outfits (engine/sharecodes.py outfit_codes, /api/share_outfit_codes; the page: ui/sharehub.js).

Runs on about 20 decrypted saves of this PC, read into memory only; the app's slot lookup gets a scratch copy in a temporary
folder, deleted at the end. Nothing is written to any save file, nothing is sent, no PS5 is contacted, no server is started.
  A. Every saved outfit (an outfit place with pieces) of both characters has its code, in the save's order, and each is the very
     code the single Share makes (outfit_code: long and short), and reads back (sharecodes.read) to that outfit: its pieces,
     name and flag as the Outfit editor exports them.
  B. Only some (Pick outfits): just those places, in the save's order; refusals for a bad list, a bad character.
  C. Pasted back: the text the page copies (ui/sharehub.js outfitsText, run by node, in all 10 languages) gives, in Paste a code
     (share_route.detect) and in Share codes' own box (sharescan.scan), one outfit card per outfit, in order, for that
     character, with its name from the text, and each card's code is the outfit's own code.
  D. The route of engine/app.py, nothing written, and the time.
python -I engine/test_share_outfit_codes.py
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')

passed = failed = 0
T0 = time.time()


def check(ok, name, info=''):
    global passed, failed
    if ok:
        passed += 1
        print('PASS', name, flush=True)
    else:
        failed += 1
        print('FAIL', name, str(info)[:600], flush=True)
    return bool(ok)


import app  # noqa: E402
import money  # noqa: E402
import share_route as R  # noqa: E402
import sharecodes as S  # noqa: E402
import sharescan  # noqa: E402
from sgx import featurelib as fl  # noqa: E402
from sgx import outfiteditor as OE  # noqa: E402

WHO = S.WHO
LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru']
UI = os.path.join(HERE, '..', 'ui')


def raised(fn, *a, **k):
    try:
        fn(*a, **k)
        return 'none'
    except fl.FeatureError as e:
        return str(e)
    except app.Fail as e:
        return e.code
    except Exception as e:  # noqa: BLE001 - that is what is tested
        return 'EXC %s %s' % (type(e).__name__, e)


def saved(b, nth):
    """The saved outfits of a character as Share codes' My outfits lists them (ui/share.js outfitsPart): an outfit place with
    pieces, with its number in the game's list (posOf: 0 for the place the game does not list)."""
    ch = OE.read(b)['characters'][nth]
    listed = [s for s in ch['slots'] if s.get('listed') is not False]
    return [dict(s, pos=0 if s.get('listed') is False else listed.index(s) + 1) for s in ch['slots']
            if s['kits'] and re.fullmatch(r'[0-9a-f]{8}', str(s['slot']))]


def page_texts(jobs):
    """The texts the page copies, made by ui/sharehub.js itself (node): jobs [{lang, whoName, outfits: [{pos, name, label, code}]}]."""
    node = shutil.which('node')
    if not node:
        return None
    js = os.path.join(tempfile.gettempdir(), 'axoc-%d.cjs' % os.getpid())
    open(js, 'w', encoding='utf-8').write(
        "const fs=require('fs'),vm=require('vm'),path=require('path');const ui=process.argv[2],I=JSON.parse(fs.readFileSync(0,'utf8'));"
        "const sb={console,localStorage:{getItem:()=>null,setItem:()=>{}}};sb.window=sb;"
        "for(const f of ['sharehub.locales.js','sharehub.js'])vm.runInNewContext(fs.readFileSync(path.join(ui,f),'utf8'),sb,{filename:f});"
        "process.stdout.write(JSON.stringify(I.map(j=>sb.ShareHub.outfitsText(j,j.lang))));")
    try:
        r = subprocess.run([node, js, UI], input=json.dumps(jobs), capture_output=True, text=True, encoding='utf-8', timeout=120)
        return json.loads(r.stdout)
    finally:
        os.remove(js)


LINE = re.compile(r'^(\d+)\. (.*): `(SG\d-[LJ]-[^`]+)`$')

# ---------------------------------------------------------------- the saves
files, seen = [], set()
for f in sorted(glob.glob(os.path.expanduser('~/GTA6SaveEditor/consoles/*/sessions/*/dec/*/SARC*')), key=os.path.getmtime, reverse=True):
    st_ = os.stat(f)
    if st_.st_size < 100000 or (st_.st_size, int(st_.st_mtime)) in seen:
        continue
    seen.add((st_.st_size, int(st_.st_mtime)))
    files.append(f)
SAVES = []
for f in files:
    b = open(f, 'rb').read()
    try:
        money._load(b)
        if any(c['problem'] for c in OE.read(b)['characters']):
            continue
    except Exception:                                    # noqa: BLE001 - a save the readers can't read is not one to test with
        continue
    SAVES.append((f, b, hashlib.sha256(b).hexdigest()))
    if len(SAVES) >= 20:
        break
print('saves on this PC: %d' % len(SAVES), flush=True)
check(len(SAVES) >= 15, 'about 20 saves of this PC to test with', len(SAVES))

tmp = tempfile.mkdtemp(prefix='share-outfit-codes-test-')
real_find, real_log = app._find_slot, app.log
app.log = lambda m: None
try:
    # ============================================================================================================ A
    print('A. every saved outfit, the code of the single Share', flush=True)
    bad_a, worst, outfits_n, made = [], 0.0, 0, {}
    for si, (f, b, sha) in enumerate(SAVES):
        for nth in (0, 1):
            want = saved(b, nth)
            t = time.time()
            r = S.outfit_codes(b, nth)
            worst = max(worst, time.time() - t)
            got = r['outfits']
            made[(si, nth)] = (want, got)
            if r['who'] != WHO[nth] or r['nth'] != nth or not r['trial'] or [x['slot'] for x in got] != [s['slot'] for s in want]:
                bad_a.append((si, nth, 'places', [x['slot'] for x in got], [s['slot'] for s in want]))
                continue
            for x, s in zip(got, want):
                outfits_n += 1
                one = S.outfit_code(b, nth, s['slot'])
                ex = OE.export(b, WHO[nth], s['slot'])
                rd, rs = S.read(x['code']), S.read(x['short']) if x['short'] else None
                ok = (not x['problem'] and x['code'] == one['code'] and x['short'] == one['short'] and x['mayRefuse'] == one['mayRefuse']
                      and x['label'] == ex['label'] and x['labelName'] == ex.get('labelName') and x['n'] == len(ex['kits'])
                      and x['listed'] == (s.get('listed') is not False)
                      and rd['kind'] == 'outfit' and rd['who'] == WHO[nth] and rd['label'] == ex['label'] and rd['flag'] == ex['flag']
                      and [[k['item'], k['state']] for k in rd['kits']] == [list(k) for k in ex['kits']]
                      and (rs is None or rs['code'] == x['code']))
                if not ok:
                    bad_a.append((si, nth, s['slot'], x.get('problem'), x['code'][:24], one['code'][:24]))
    check(outfits_n >= 100 and not bad_a, 'A. every saved outfit of both characters (%d outfits) has its code in the save\'s order: the very code '
          'of the single Share (long and short, the same pieces that some saves refuse), and it reads back to that outfit (pieces, name, '
          'flag); the short code reads as the long one' % outfits_n, bad_a[:4])
    check(worst < 5, 'A. all codes of one character in under 5 seconds (slowest %.2f s)' % worst)

    # ============================================================================================================ B
    print('B. only the places picked', flush=True)
    bad_b = []
    for (si, nth), (want, got) in list(made.items())[:12]:
        b = SAVES[si][1]
        if len(want) < 3:
            continue
        pick = [want[2]['slot'].upper(), '0x' + want[0]['slot']]          # out of order, in capitals, with 0x: as a page may send
        r = S.outfit_codes(b, WHO[nth], pick)
        if [x['slot'] for x in r['outfits']] != [want[0]['slot'], want[2]['slot']] or [x['code'] for x in r['outfits']] != [got[0]['code'], got[2]['code']]:
            bad_b.append((si, nth, [x['slot'] for x in r['outfits']]))
        if S.outfit_codes(b, nth, [])['outfits'] != []:
            bad_b.append((si, nth, 'empty pick'))
        if S.outfit_codes(b, nth, ['00000000'])['outfits'] != []:
            bad_b.append((si, nth, 'a place with no outfit'))
    check(not bad_b and any(len(w) >= 3 for w, _ in made.values()), 'B. Pick outfits: just the places picked, in the save\'s order, with the same codes; none picked or a place '
          'with no outfit gives none', bad_b[:4])
    b0 = SAVES[0][1]
    check(all(raised(S.outfit_codes, b0, 0, x) == 'bad_request' for x in ('12345678', ['xyz'], [None], [1], ['1234567g'], ['00000001'] * 33, {'a': 1}))
          and all(raised(S.outfit_codes, b0, w) == 'bad_request' for w in ('mandy', 2, True, None)),
          'B. a list that is no list of places (or more than 32), or a character that is not Lucia or Jason: bad_request')

    # ============================================================================================================ C
    print('C. pasted back, outfit by outfit', flush=True)
    jobs, keys = [], []
    for (si, nth), (want, got) in made.items():
        if not got:
            continue
        rows = [{'pos': s['pos'], 'name': s.get('labelName') or '', 'label': s['label'], 'code': x['short'] or x['code']} for x, s in zip(got, want) if x['code']]
        for lang in (LANGS if si < 3 else ['en']):
            jobs.append({'lang': lang, 'whoName': ('Lucia', 'Jason')[nth], 'outfits': rows})
            keys.append((si, nth, lang))
    texts = page_texts(jobs)
    if texts is None:
        check(False, 'C. node is here to run the page\'s own code')
    else:
        check(len(texts) == len(jobs) and all(isinstance(t, str) for t in texts), 'C. the page made %d texts (%d languages)' % (len(jobs), len(LANGS)))
        bad_c, bad_f, bad_s, longest, n_lines = [], [], [], 0, 0
        for (si, nth, lang), job, text in zip(keys, jobs, texts):
            b = SAVES[si][1]
            want, got = made[(si, nth)]
            lines = text.split('\n')
            ok_lines = [LINE.match(l) for l in lines[1:-1]]
            # the format: a bold title, one line per outfit (its number, its name, its code), how to use it
            if not (lines[0].startswith('**') and lines[0].endswith('**') and len(lines) == len(job['outfits']) + 2 and all(ok_lines)
                    and [int(m.group(1)) for m in ok_lines] == list(range(1, len(ok_lines) + 1))
                    and [m.group(3) for m in ok_lines] == [o['code'] for o in job['outfits']] and all(m.group(2).strip() for m in ok_lines)):
                bad_f.append((si, nth, lang, lines[:3]))
                continue
            n_lines += len(ok_lines)
            longest = max(longest, len(text))
            # the same outfit twice (two places alike) is one card, the first, as a paste of today reads it
            expect, seen_codes = [], set()
            for m, x in zip(ok_lines, got):
                if x['code'] not in seen_codes:
                    seen_codes.add(x['code'])
                    expect.append((x['code'], m.group(2)))
            for who_now in (nth, 1 - nth, None):
                d = R.detect(b, text, who_now)
                items = d['items']
                if not (d['more'] == 0 and len(items) == len(expect) and all(it['kind'] == 'outfit' and it['who'] == nth and not it['problem']
                        and it['go'] == 'outfits' and it['also'] == 'wear' for it in items)
                        and [it['code'] for it in items] == [c for c, _ in expect]
                        and [it['name'] for it in items] == [nm for _, nm in expect]):
                    bad_c.append((si, nth, lang, who_now, len(items), len(expect), [(it['kind'], it['name']) for it in items][:3], [nm for _, nm in expect][:3]))
            sc = sharescan.scan(text)
            if not (sc['more'] == 0 and [x['kind'] for x in sc['items']] == ['outfit'] * len(expect)
                    and [x['read']['code'] for x in sc['items']] == [c for c, _ in expect] and [x['title'] for x in sc['items']] == [nm for _, nm in expect]):
                bad_s.append((si, nth, lang, [(x['kind'], x['title']) for x in sc['items']][:3]))
        check(not bad_f, 'C. the copied text: a bold title, one line per outfit with its number, name and code, and how to use it, in 10 languages', bad_f[:3])
        check(n_lines >= 100 and not bad_c, 'C. Paste a code: the copied text (%d outfit lines, 10 languages) gives one outfit card per outfit, in order, '
              'for that character whoever is on the page, named as the text names it, each with the outfit\'s own code (two alike: one card)'
              % n_lines, bad_c[:3])
        check(not bad_s, 'C. Share codes\' own box (Paste a code there) reads the same text the same way: every outfit, in order, with its name', bad_s[:3])
        print('   the longest copied text: %d characters' % longest, flush=True)

    # ============================================================================================================ D
    print('D. the route, nothing written', flush=True)
    f, b, sha = SAVES[0]
    p = os.path.join(tmp, 'route.dat')
    open(p, 'wb').write(b)
    app._find_slot = lambda n: {'base': p} if n == 'ANY-test' else None
    via = app.share_outfit_codes('ANY-test', 'lucia')
    # 2026-12-24 only XO codes are given out: the same answer with our code of each outfit in it, and that code reads back to the very same pieces
    raw = S.outfit_codes(b, 0)
    check(dict(via, outfits=[dict(x, code=y['code'], short=y['short']) for x, y in zip(via['outfits'], raw['outfits'])]) == raw and len(via['outfits']) == len(raw['outfits']), 'D. /api/share_outfit_codes answers as outfit_codes()')
    ours = [(x, y, S.read(app._xo(x['code'])) if x['code'] else None) for x, y in zip(via['outfits'], raw['outfits'])]
    check(sum(1 for x, y, r in ours if y['code']) >= 1 and all((not x['code'] and not y['code']) or (re.match(r'XO1-L-|XOFIT1-', x['code']) and x['short'] is None and r['who'] == 'lucia'
          and [(k['item'], k['state']) for k in r['kits']] == [(k['item'], k['state']) for k in S.read(y['code'])['kits']]) for x, y, r in ours),
          'D. every code given out is ours (XO1, or XOFIT1 for a big outfit), no short one any more, and reads back to the same pieces', [(x['code'], y['code']) for x, y, r in ours][:3])
    w0 = made[(0, 1)][0]
    if w0:
        via = app.share_outfit_codes('ANY-test', 1, [w0[0]['slot']])
        check([x['slot'] for x in via['outfits']] == [w0[0]['slot']], 'D. /api/share_outfit_codes takes the places picked')
    check(raised(app.share_outfit_codes, 'NO-SUCH', 'lucia') == 'bad_slot' and raised(app.share_outfit_codes, 'ANY-test', 'lucia', 'x') == 'bad_request'
          and raised(app.share_outfit_codes, 'ANY-test', 'nobody') == 'bad_request', 'D. a save that is not there: bad_slot; a bad list or character: bad_request')
    src = open(os.path.join(HERE, 'app.py'), encoding='utf-8').read()
    check(re.search(r"if path == '/api/share_outfit_codes':[^\n]*\n\s+return self\._send\(200, share_outfit_codes\(body\.get\('slot'\), body\.get\('who'\), body\.get\('outfits'\)\)\)", src),
          'D. engine/app.py answers POST /api/share_outfit_codes {slot, who, outfits}')
    check(open(p, 'rb').read() == b and all(hashlib.sha256(open(x, 'rb').read()).hexdigest() == h for x, _, h in SAVES),
          'D. nothing written: the scratch copy and every save of this PC are byte for byte as they were')
finally:
    app._find_slot, app.log = real_find, real_log
    shutil.rmtree(tmp, ignore_errors=True)

print('\n%d passed, %d failed (%.0f s)' % (passed, failed, time.time() - T0))
sys.exit(1 if failed else 0)

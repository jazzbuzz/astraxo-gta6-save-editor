# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-07 Trial (owner copy): Upload sends only the changed saves (app.upload_only_filter on dt_metadata's manifest).
python engine/test_upload_only.py"""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app

passed = failed = 0
def check(ok, name, info=''):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print('PASS' if ok else 'FAIL', name, '' if ok else info)

tmp = Path(tempfile.mkdtemp(prefix='upload-only-'))
names = ['sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0004', 'sdimg_SAVEDATASARC0005', 'sdimg_sce_sdmemory']
def manifest():
    m = tmp / 'm.json'
    m.write_text(json.dumps({'7': {'files': [{'file': n, 'path': '/x/' + n, 'size': 10 + i} for i, n in enumerate(names)], 'final_header': 'aa'}}))
    return m
def files(m):
    return [f['file'] for f in json.loads(m.read_text())['7']['files']]

real_ok, real_slots, real_on = app.UPLOAD_ONLY_OK, app.STATE.get('slots'), app.STATE.get('uploadOnly')
try:
    app.STATE['slots'] = [{'file': n, 'modified': n == 'sdimg_SAVEDATASARC0005'} for n in names]
    app.UPLOAD_ONLY_OK = False
    m = manifest()
    check(app.upload_only_filter(m) == 0 and files(m) == names, 'not the owner copy: the whole library goes, as before')
    try:
        app.set_upload_only(True); check(False, 'not the owner copy: the switch is refused')
    except app.Fail:
        check(True, 'not the owner copy: the switch is refused')
    app.UPLOAD_ONLY_OK = True
    app.set_upload_only(False)
    m = manifest()
    check(app.upload_only_filter(m) == 0 and files(m) == names, 'switch off: the whole library goes')
    check(app.set_upload_only(True) == {'uploadOnly': True} and app.STATE['uploadOnly'] is True, 'switch on is kept')
    m = manifest()
    n = app.upload_only_filter(m)
    d = json.loads(m.read_text())['7']
    check(n == 1 and files(m) == ['sdimg_SAVEDATASARC0005'] and d['final_header'] == 'aa', 'switch on: only the changed save is in the upload', files(m))
    app.STATE['slots'] = [{'file': n, 'modified': n in ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0005')} for n in names]
    m = manifest()
    check(app.upload_only_filter(m) == 2 and files(m) == ['sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0005'], 'two changed: both go, in order')
    app.STATE['slots'] = [{'file': n, 'modified': False} for n in names]
    m = manifest()
    check(app.upload_only_filter(m) == 0 and files(m) == names, 'nothing changed (Restore original): the whole library goes')
    app.STATE['slots'] = [{'file': 'sdimg_SAVEDATASARC0009', 'modified': True}]
    m = manifest()
    try:
        app.upload_only_filter(m); check(False, 'a changed save missing from the library: refused')
    except app.Fail as e:
        check(e.code == 'upload_failed' and files(m) == names, 'a changed save missing from the library: refused, nothing sent')
    src = open(app.__file__, encoding='utf-8').read()
    i = src.index('def _send_upload')
    body = src[i:src.index('\ndef ', i + 10)]
    check(body.index('upload_only_filter') < body.index("UPLOAD_CHECK['expect'] = UPLOAD_CHECK['expect'], None") and "UPLOAD_CHECK.get('expect') is None" in body,
          '_send_upload filters before the free-upload check, and never a free (originals) upload')
finally:
    app.UPLOAD_ONLY_OK, app.STATE['slots'] = real_ok, real_slots
    app.STATE['uploadOnly'] = real_on
print('%d passed, %d failed' % (passed, failed))
sys.exit(1 if failed else 0)

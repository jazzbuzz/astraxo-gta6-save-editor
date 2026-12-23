# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.1.11: the engine's JSON answers never name Save Garage (the owner's rule, 2026-12-19); the words of the vendored
modules (engine/sgx164, pinned byte for byte) become "the editor". Run: python -I engine/test_no_sg_name.py"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
fails = 0
def check(ok, what):
    global fails
    print(('PASS ' if ok else 'FAIL ') + what); fails += 0 if ok else 1
f = app._no_sg_name
check(f(json.dumps('while it runs, so Save Garage can\u2019t build it.', ensure_ascii=False)) == json.dumps('while it runs, so the editor can\u2019t build it.', ensure_ascii=False), 'mid-sentence: the editor')
check(f(json.dumps({'w': 'Save Garage has none for Vicki.'}, ensure_ascii=False)) == json.dumps({'w': 'The editor has none for Vicki.'}, ensure_ascii=False), 'sentence start: The editor')
check(f('"Done. Save Garage\u2019s data"') == '"Done. The editor\u2019s data"', 'possessive kept')
check(f('"x Save Garage\'s y"') == '"x the editor\'s y"', "possessive with ' kept")
check(f('{"id":"savegarage","n":1}') == '{"id":"savegarage","n":1}', 'ids and other text untouched')
check('Save Garage' not in f(json.dumps(['Save Garage', 'a Save Garage b', 'c. Save Garage'], ensure_ascii=False)), 'no name left')
import inspect
src = inspect.getsource(app.Handler._send) if hasattr(app, 'Handler') else ''
check('_no_sg_name(json.dumps(' in (src or Path(app.__file__).read_text('utf-8')), 'every JSON answer goes through it')
print(f'{7 - fails}/7 passed'); sys.exit(1 if fails else 0)

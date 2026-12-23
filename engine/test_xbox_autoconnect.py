# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.12: at start, the PS5 reconnect (auto_connect) never runs over Xbox saves open in the editor.
Run: python -I engine/test_xbox_autoconnect.py (no network: probe_host and use_console are faked)."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
fails = 0
def check(ok, what):
    global fails
    print(('PASS ' if ok else 'FAIL ') + what); fails += 0 if ok else 1
tmp = Path(tempfile.mkdtemp(prefix='axo-xbac-'))
app.DATA = tmp
(tmp / 'last_console.json').write_text(json.dumps({'host': '127.0.0.9'}), 'utf-8')
called = []
app.probe_host = lambda h: {'host': h, 'hostId': 'ABCDEF123456', 'name': 'PS5-test'}
app.use_console = lambda c: called.append(c['host'])
app.STATE['console'] = None; app.JOB['status'] = 'idle'
app.STATE['xboxCloudSession'] = {'id': 'x'}
app.auto_connect(tries=1, wait=0)
check(called == [], 'Xbox saves open: no PS5 reconnect')
app.STATE['xboxCloudSession'] = None
app.auto_connect(tries=1, wait=0)
check(called == ['127.0.0.9'], 'no Xbox saves open: the PS5 reconnect runs as before')
print(f'{2 - fails}/2 passed'); sys.exit(1 if fails else 0)

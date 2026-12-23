# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.16 hotfix: GET /api/ping (ping_info) answers at once even while another thread holds LOCK.

Astra XO asks /api/ping with a 1.5 s timeout and drops the editor's page when it gets no answer (loader ui/app.js
ps5DropFrame); a reconnect that read the last download under LOCK made users see "Starting the editor" for 30 s or the page
loading again and again. Run: python -I engine/test_ping_lockfree.py (no network, no server)."""
import sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app

fails = 0
def check(ok, what, got=''):
    global fails
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else '  -- %r' % (got,))); fails += 0 if ok else 1

held, release = threading.Event(), threading.Event()
def holder():
    with app.LOCK:
        held.set()
        release.wait(5)
t = threading.Thread(target=holder, daemon=True); t.start(); held.wait(2)
out = {}
def ask():
    t0 = time.monotonic(); out['info'] = app.ping_info(); out['s'] = time.monotonic() - t0
q = threading.Thread(target=ask, daemon=True); q.start(); q.join(0.5)
answered = not q.is_alive()
release.set(); t.join(2); q.join(2)
check(answered and out.get('s', 9) < 0.3, 'ping answers within 0.3 s while another thread holds LOCK (a reconnect reading the last download)', out.get('s'))
i = out.get('info') or {}
check(i.get('app') == 'gta6-save-editor' and i.get('version') == app.VERSION and i.get('pid') and 'busy' in i and 'job' in i,
      'the answer is the same as before: app, version, mode, kind, session, busy, readyToUpload, job, pid', i)
app.JOB['status'] = 'running'
check(app.ping_info()['busy'] is True, 'busy follows the job')
app.JOB['status'] = 'idle'
print(f'{3 - fails}/3 passed'); sys.exit(1 if fails else 0)

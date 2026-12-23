# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.15: engine/tlsretry.py - a failed certificate check with the system's list is tried once more with certifi's list
(the 3D models and pictures on Linux other than Ubuntu, and Macs); other errors are never retried; both ways check
certificates. Run: python -I engine/test_tlsretry.py (no network)."""
import ssl
import sys
import urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlsretry

fails = 0
def check(ok, what):
    global fails
    print(('PASS ' if ok else 'FAIL ') + what); fails += 0 if ok else 1

def cert_err():
    return urllib.error.URLError(ssl.SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate'))

calls = []
def sys_list(*a, **k):
    calls.append('system'); raise cert_err()
def certifi_list(*a, **k):
    calls.append('certifi'); return 'ok'
tlsretry._KEPT.clear()
check(tlsretry.open_with('t1', [sys_list, certifi_list], 'req') == 'ok' and calls == ['system', 'certifi'], 'a failed certificate check with the system list: once more with certifi, and it works')
calls.clear()
check(tlsretry.open_with('t1', [sys_list, certifi_list], 'req') == 'ok' and calls == ['certifi'], 'the next request goes the way that worked first')
calls.clear()
def offline(*a, **k):
    calls.append('system'); raise urllib.error.URLError(OSError('Network is unreachable'))
try:
    tlsretry.open_with('t2', [offline, certifi_list], 'req'); got = 'no error'
except urllib.error.URLError:
    got = 'URLError'
check(got == 'URLError' and calls == ['system'], 'no network: not tried again with the other list')
calls.clear()
def http404(*a, **k):
    calls.append('system'); raise urllib.error.HTTPError('https://x/', 404, 'Not Found', {}, None)
try:
    tlsretry.open_with('t3', [http404, certifi_list], 'req'); got = 'no error'
except urllib.error.HTTPError:
    got = 'HTTPError'
check(got == 'HTTPError' and calls == ['system'], 'an HTTP error (404) is not tried again')
calls.clear()
def certifi_bad(*a, **k):
    calls.append('certifi'); raise cert_err()
try:
    tlsretry.open_with('t4', [sys_list, certifi_bad], 'req'); got = 'no error'
except urllib.error.URLError:
    got = 'URLError'
check(got == 'URLError' and calls == ['system', 'certifi'], 'both lists fail the check: the error stands (no check is ever turned off)')
calls.clear()
check(tlsretry.open_with('t5', [lambda *a, **k: (calls.append('system'), 'sys')[1]], 'req') == 'sys' and calls == ['system'], 'only one way (no certifi): the system list as before')
ctx = tlsretry.certifi_context()
check(ctx is None or (ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname), 'certifi context checks certificates and host names')
import stage3d, sgpics
# 2.1.17: the ways in are made at the first request, not at import (each SSL context loads a certificate list; every start
# paid for them): none right after the import, and after a first request both modules have the second way with certifi
check(not stage3d._OPENERS.made() and not sgpics._OPENERS.made(), 'importing the 3D models and the pictures makes no way in yet (no SSL context)')
seen, real_open_with = {}, tlsretry.open_with
tlsretry.open_with = lambda name, openers, *a, **k: seen.setdefault(name, openers)     # a stand-in: nothing goes out
try:
    stage3d._open(stage3d.ASSETS + 'manifest.json', {}, 5)
    sgpics._open(sgpics.THUMBS + 'lucia/00000000.webp', {}, 5)
finally:
    tlsretry.open_with = real_open_with
w3, wp = seen.get('stage3d', ()), seen.get('sgpics', ())
check(stage3d._OPENERS.made() and sgpics._OPENERS.made() and len(w3) in (1, 2) and len(wp) in (1, 2) and (ctx is None or len(w3) == 2 == len(wp))
      and w3 is stage3d._OPENERS() and wp is sgpics._OPENERS(),
      'after a first request the 3D models and the pictures have the second way when certifi is there (made once, then kept)')
import threading, time
made, got = [], []
def slow_make():
    made.append(1); time.sleep(0.3); return ('system', 'certifi')
lazy = tlsretry.Lazy(slow_make)
ts = [threading.Thread(target=lambda: got.append(lazy())) for _ in range(8)]
[t.start() for t in ts]; [t.join(10) for t in ts]
check(len(made) == 1 and len(got) == 8 and all(g is got[0] for g in got) and lazy.made(), 'requests that come at the same time: the ways are made once, the same for all')
tries = []
def flaky():
    tries.append(1)
    if len(tries) == 1:
        raise OSError('no certificate list')
    return ('system',)
lazy = tlsretry.Lazy(flaky)
try:
    lazy(); got = 'no error'
except OSError:
    got = 'OSError'
check(got == 'OSError' and not lazy.made() and lazy() == ('system',) and lazy.made() and len(tries) == 2, 'a make that fails keeps nothing: the next request tries again')
req = Path(__file__).resolve().parent.parent / 'requirements.txt'
check('certifi' in req.read_text('utf-8'), 'requirements.txt has certifi (the Linux and Mac programs and runs from source)')
print(f'{12 - fails}/12 passed'); sys.exit(1 if fails else 0)

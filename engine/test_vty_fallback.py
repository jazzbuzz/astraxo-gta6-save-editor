# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.4: Velocity -> GarlicSaves by itself, and GarlicSaves' "this key may not make jobs" said as such.

A. app._KeySource.derive with Velocity on: Velocity's key when it makes one; when Velocity fails, GarlicSaves makes the key
   (with this PC's GarlicSaves key, in the time left) and the log says so; no GarlicSaves key, a hung-up transfer side or no
   time left: Velocity's error as before; Velocity off: GarlicSaves only, Velocity never asked.
B. app.key_refused and app._job_error: "API job creation is disabled for this worker key" (a user's log, 2026-12-18) and
   "invalid api key" end as key_rejected (Log in to GarlicSaves again), not as "No story save found".
C. app.unlock_slots: every save refused that way ends the download as key_rejected at once, with one job sent.
E. 2.1.8 GarlicSaves only (velocity.json only_garlic): the order is GarlicSaves alone; a failure or a slow-down never asks
   Velocity, the error is GarlicSaves' own; Velocity on turns it off and the reverse; /api/velocity bodies checked; old files.
Stand-ins only: no network, no PS5, no real key. Run: python -I -B -X utf8 engine/test_vty_fallback.py"""
import os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, garlic, velocity

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    print('PASS' if ok else 'FAIL', name, '' if ok else detail)

KEY_V, KEY_G = b'v' * 40, b'g' * 40
CH, SH = '00' * 16, '11' * 16
real = dict(velocity_on=app.velocity_on, garlic_only=app.garlic_only, vfile=app.VELOCITY_FILE, vderive=app.V.derive, gderive=app.G.derive, gkey=app.G.key, unlock_files=app.unlock_files)
calls = []
def v_ok(c, s, timeout=None, abort=None): calls.append('V'); return KEY_V
def v_fail(c, s, timeout=None, abort=None): calls.append('V'); raise velocity.VelocityError('Velocity could not be reached (stand-in)')
def g_ok(c, s, timeout=None, abort=None): calls.append(('G', timeout)); return KEY_G
def logs(): return [x['m'] for x in app.JOB['log']]
try:
    ks = app._KeySource()
    tmp = tempfile.TemporaryDirectory(); app.KEYSRC_FILE = Path(tmp.name) / 'keysource.json'
    app.VELOCITY_FILE = Path(tmp.name) / 'velocity.json'      # never this PC's own switch file (none here: GarlicSaves only off)
    def fresh():
        app.KEYSRC['bad'] = {}; app.KEYSRC['last'] = None
        try: app.KEYSRC_FILE.unlink()
        except OSError: pass
    app.velocity_on = lambda: True
    app.G.key = 'stand-in key'
    app.G.derive = g_ok

    fresh(); calls.clear(); app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'], 'A: Velocity on and working: its key, GarlicSaves not asked', calls)

    fresh(); calls.clear(); app.V.derive = v_fail; n0 = len(app.JOB['log'])
    got = ks.derive(CH, SH, timeout=30)
    said = logs()[n0:]
    check(got == KEY_G and calls[0] == 'V' and calls[1][0] == 'G' and 0 < calls[1][1] <= 30, 'A: Velocity fails: GarlicSaves makes the key, in the time left', calls)
    check(any('GarlicSaves makes it instead' in m and 'could not be reached' in m for m in said), 'A: the log says why and who makes it instead', said)
    check('velocity' in app._ks_bad() and app.KEYSRC_FILE.exists(), 'A: the failure is remembered (also on disk)')

    calls.clear(); app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and calls == [('G', calls[0][1])], 'A: remembered: GarlicSaves is asked first now, Velocity not again', calls)
    app.KEYSRC['bad'] = None
    check('velocity' in app._ks_bad(), 'A: a restart reads the memory back from disk')
    app.KEYSRC['bad'] = {'velocity': [time.time() - 1, 'old']}
    calls.clear()
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'], 'A: after the pause Velocity is first again', calls)

    fresh(); calls.clear(); app.V.derive = v_fail
    check(ks.derive(CH, SH, timeout=None) == KEY_G and calls[1][0] == 'G', 'A: no time limit given: GarlicSaves after Velocity', calls)

    def v_cap(c, s, timeout=None, abort=None): calls.append(('V', timeout)); raise velocity.VelocityError('Velocity did not finish the job in time (stand-in)')
    fresh(); calls.clear(); app.V.derive = v_cap
    ks.derive(CH, SH, timeout=100)
    check(calls[0][1] <= 60 and calls[1][1] >= 39, 'A: the first try never takes all the time (60% at most), the second gets the rest', calls)
    fresh(); calls.clear(); ks.derive(CH, SH, timeout=None)
    check(calls[0][1] == app.KEYSRC_FIRST, 'A: no limit: the first try still stops at KEYSRC_FIRST', calls)

    # GarlicSaves first (Velocity off) and failing: Velocity (no account) makes it
    def g_busy(c, s, timeout=None, abort=None): calls.append(('G', timeout)); raise garlic.GarlicRateLimited('rate limited (stand-in)')
    fresh(); calls.clear(); app.velocity_on = lambda: False; app.G.derive = g_busy; app.V.derive = v_ok; n0 = len(app.JOB['log'])
    got = ks.derive(CH, SH, timeout=30)
    check(got == KEY_V and calls[0][0] == 'G' and calls[1] == 'V', 'A: Velocity off, GarlicSaves busy: Velocity makes the key by itself', calls)
    check(any('GarlicSaves is busy' in m and 'Velocity (free, no account) makes it instead' in m for m in logs()[n0:]), 'A: the log says GarlicSaves was busy and Velocity took over')

    fresh(); calls.clear(); app.G.derive = g_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and calls == [('G', 18.0)] or (calls and calls[0][0] == 'G' and len(calls) == 1), 'A: Velocity off and GarlicSaves working: Velocity never asked', calls)

    # no GarlicSaves key: Velocity only
    fresh(); calls.clear(); app.G.key = ''; app.velocity_on = lambda: True; app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'] and ks.order() == [app.V], 'A: no GarlicSaves key: Velocity only', calls)
    check(ks.need_key() is None, 'A: no GarlicSaves key but Velocity on: the relay goes on (Velocity needs no key)')
    app.velocity_on = lambda: False
    try:
        ks.need_key(); refused = False
    except garlic.GarlicNoKey:
        refused = True
    check(ks.order() == [] and refused, 'A: no GarlicSaves key and Velocity off: nothing is asked, the relay closes at once (as before)')
    app.velocity_on = lambda: True

    # both fail: one plain line, in the log and as the task's error (not "EOFError 0/40 bytes")
    def g_refused(c, s, timeout=None, abort=None): calls.append(('G', timeout)); raise garlic.GarlicError('API job creation is disabled for this worker key')
    fresh(); calls.clear(); app.G.key = 'stand-in key'; app.V.derive = v_fail; app.G.derive = g_refused
    app.JOB['id'] = (app.JOB.get('id') or 0) + 1
    try:
        ks.derive(CH, SH, timeout=30); msg = None
    except garlic.GarlicError as e:
        msg = str(e)
    check(msg and 'Velocity could not be reached' in msg and 'GarlicSaves refused your key' in msg and 'Log in to GarlicSaves again' in msg,
          'A: both fail: one plain line naming both and what to do', msg)
    app.KEY_BAD['job'] = None
    e = app._job_error('pair_failed', 'Pairing stopped (EOFError): connection closed after 0/40 bytes', app.Fail('pair_failed', 'x'))
    check(e['detail'] == msg, 'A: the pairing error shows those plain words, not "EOFError 0/40 bytes"', e)

    fresh(); calls.clear(); app.G.derive = g_ok; app.V.derive = v_fail
    try:
        ks.derive(CH, SH, timeout=30, abort=lambda: True); ok = False
    except Exception:
        ok = len(calls) <= 1
    check(ok, 'A: the transfer side hung up: no second try', calls)

    def v_slow(c, s, timeout=None, abort=None):
        calls.append('V'); time.sleep(0.2); raise velocity.VelocityError('Velocity did not finish the job in time (stand-in)')
    fresh(); calls.clear(); app.V.derive = v_slow
    try:
        ks.derive(CH, SH, timeout=2.5); ok = False
    except garlic.GarlicError:
        ok = calls == ['V']
    check(ok, 'A: under 3 s left: no second try (the PS5 would not wait)', calls)
    fresh()

    # 2.1.7: GarlicSaves says "slow down" while Velocity comes next: GarlicSaves' try ends at once, Velocity makes the key
    def g_slow(c, s, timeout=None, abort=None):
        calls.append(('G', timeout)); app.G.on_wait(60)
        t1 = time.monotonic()
        while time.monotonic() - t1 < 10:
            if abort is not None and abort():
                raise garlic.GarlicError('derive stopped: the transfer side no longer waits for the key')
            time.sleep(0.05)
        return KEY_G
    waits = []
    real_wait = app.G.on_wait; app.G.on_wait = lambda s: waits.append(s)
    fresh(); calls.clear(); app.velocity_on = lambda: False; app.G.key = 'stand-in key'; app.G.derive = g_slow; app.V.derive = v_ok; n0 = len(app.JOB['log'])
    t1 = time.monotonic(); got = ks.derive(CH, SH, timeout=60); took = time.monotonic() - t1
    said = logs()[n0:]
    check(got == KEY_V and calls[0][0] == 'G' and calls[1] == 'V' and took < 3, 'A: a GarlicSaves slow-down: Velocity makes the key at once (%.1f s)' % took, (calls, took))
    check(any('GarlicSaves is busy' in m and 'Velocity (free, no account) makes it instead' in m for m in said) and 'garlic' in app._ks_bad(), 'A: the log says so, and GarlicSaves goes last for a while', said)
    check(app.G.on_wait is not None and app.G.on_wait.__name__ == '<lambda>' and waits == [0], 'A: the page\'s slow-down countdown is ended and the old wait handler is back', waits)
    def g_short(c, s, timeout=None, abort=None):
        calls.append(('G', timeout)); app.G.on_wait(2); return KEY_G
    fresh(); calls.clear(); waits.clear(); app.G.derive = g_short
    check(ks.derive(CH, SH, timeout=60) == KEY_G and calls == [('G', calls[0][1])] and 2 in waits, 'A: a short wait (2 s) stays with GarlicSaves, the page shows it as before', (calls, waits))
    app.G.on_wait = real_wait; fresh()

    # E (2.1.8): "GarlicSaves only" (velocity.json {"on": false, "only_garlic": true}): Velocity is never asked, also not as
    # the second chance or on a slow-down; a GarlicSaves failure is GarlicSaves' own error, as before 2.1.4
    import json
    app.velocity_on, app.garlic_only = real['velocity_on'], real['garlic_only']      # from the file now, not stand-ins
    vfile = app.VELOCITY_FILE
    def vset(d): vfile.write_text(json.dumps(d), 'utf-8')
    def vread(): return json.loads(vfile.read_text('utf-8'))
    vset({'on': False, 'only_garlic': True})
    app.G.key = 'stand-in key'
    check(app.garlic_only() and not app.velocity_on() and ks.order() == [app.G] and app.svc() is app.G, 'E: GarlicSaves only: the order is [GarlicSaves], Velocity off')
    fresh(); calls.clear(); app.G.derive = g_ok; app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and len(calls) == 1 and calls[0][0] == 'G' and calls[0][1] > 25, 'E: GarlicSaves makes the key with all the time (no time kept for Velocity)', calls)
    fresh(); calls.clear(); app.G.derive = g_busy; n0 = len(app.JOB['log']); app.JOB['id'] += 1
    try:
        ks.derive(CH, SH, timeout=30); err = None
    except Exception as x:                 # noqa: BLE001
        err = x
    said = logs()[n0:]
    check(isinstance(err, garlic.GarlicRateLimited) and 'Velocity' not in str(err) and 'V' not in calls and len(calls) == 1,
          'E: GarlicSaves busy: its own error (GarlicRateLimited), Velocity never asked', (repr(err), calls))
    check(not any('Velocity' in m for m in said) and app.KEYSRC['last'] and 'GarlicSaves is busy' in app.KEYSRC['last'][1] and 'Velocity' not in app.KEYSRC['last'][1],
          'E: ... the plain words name GarlicSaves only, no word of Velocity in the log', said)
    def g_refused2(c, s, timeout=None, abort=None): calls.append(('G', timeout)); raise garlic.GarlicError('API job creation is disabled for this worker key')
    fresh(); calls.clear(); app.G.derive = g_refused2; app.JOB['id'] += 1; app.KEY_BAD['job'] = None
    try:
        ks.derive(CH, SH, timeout=30); err = None
    except Exception as x:                 # noqa: BLE001
        err = x
    e = app._job_error('pair_failed', 'Pairing stopped', err)
    check(type(err) is garlic.GarlicError and str(err) == 'API job creation is disabled for this worker key' and calls == [('G', calls[0][1])] and e['code'] == 'key_rejected',
          'E: GarlicSaves refuses the key: that very error, the task ends as key_rejected (log in again), Velocity not asked', (repr(err), calls, e))
    def g_slow2(c, s, timeout=None, abort=None):
        calls.append(('G', timeout)); app.G.on_wait(60); time.sleep(0.3); app.G.on_wait(0); return KEY_G
    waits = []; real_wait = app.G.on_wait; app.G.on_wait = lambda s: waits.append(s)
    fresh(); calls.clear(); app.G.derive = g_slow2
    got = ks.derive(CH, SH, timeout=60)
    check(got == KEY_G and calls == [('G', calls[0][1])] and 60 in waits and app.G.on_wait.__name__ == '<lambda>',
          'E: a GarlicSaves slow-down: no hand-over, GarlicSaves goes on, the page shows the countdown as before', (calls, waits))
    app.G.on_wait = real_wait
    app.G.key = ''
    try:
        ks.need_key(); refused = False
    except garlic.GarlicNoKey:
        refused = True
    check(ks.order() == [] and refused, 'E: GarlicSaves only and no key: nothing is asked, the relay closes at once (no_key), never Velocity')
    app.G.key = 'stand-in key'
    vset({'on': True, 'only_garlic': True})
    check(app.garlic_only() and not app.velocity_on() and ks.order() == [app.G], 'E: a file with both true (edited by hand): GarlicSaves only wins')
    # the switch and the choice: one turns the other off; the request is checked by the engine
    real_net = app._velocity_net; app._velocity_net = lambda: None        # no network check of Velocity or GarlicSaves
    try:
        vset({'on': False, 'only_garlic': True})
        app.velocity_request({'on': True})
        check(vread() == {'on': True, 'only_garlic': False} and app.velocity_on() and not app.garlic_only() and app.V in ks.order(), 'E: Velocity on turns GarlicSaves only off')
        app.velocity_request({'onlyGarlic': True})
        check(vread() == {'on': False, 'only_garlic': True} and not app.velocity_on() and ks.order() == [app.G], 'E: GarlicSaves only on turns Velocity off')
        n0 = len(app.JOB['log'])
        app.velocity_request({'on': False})
        check(vread() == {'on': False, 'only_garlic': True}, 'E: the Velocity switch off keeps GarlicSaves only as it is', vread())
        app.velocity_request({'onlyGarlic': False})
        check(vread() == {'on': False, 'only_garlic': False} and ks.order() == [app.G, app.V], 'E: GarlicSaves only off: the smart order again (Velocity the second chance)', vread())
        app.velocity_request({'onlyGarlic': True})
        check(any(m.startswith('GarlicSaves only: on') for m in logs()[n0:]), 'E: the log says so')
        bad = []
        for body in (None, [], 'onlyGarlic', {}, {'onlyGarlic': 'yes'}, {'onlyGarlic': 1}, {'on': 'true'}, {'on': True, 'onlyGarlic': True},
                     {'onlyGarlic': False, 'on': False}, {'only_garlic': True}, {'on': None}):
            try:
                app.velocity_request(body); bad.append(repr(body))
            except app.Fail as x:
                if x.code != 'bad_request':
                    bad.append(repr(body) + ':' + x.code)
        check(not bad and vread() == {'on': False, 'only_garlic': True}, 'E: the engine refuses every other request (bad_request), nothing changes', bad)
        app.JOB['status'] = 'running'
        try:
            app.velocity_request({'on': True}); code = None
        except app.Fail as x:
            code = x.code
        app.JOB['status'] = 'done'
        check(code == 'busy' and vread() == {'on': False, 'only_garlic': True}, 'E: not while a task runs (busy)', code)
        # old files (2.1.1 - 2.1.7) have no only_garlic: off, the smart order as before
        vset({'on': True})
        check(app.velocity_on() and not app.garlic_only() and ks.order()[0] is app.V and app.G in ks.order(), 'E: an old file {"on": true}: Velocity on, GarlicSaves only off')
        vset({'on': False})
        check(not app.velocity_on() and not app.garlic_only() and ks.order() == [app.G, app.V], 'E: an old file {"on": false}: the smart order (GarlicSaves, then Velocity)')
        vfile.write_text('not json', 'utf-8')
        check(app.velocity_on() and not app.garlic_only(), 'E: a broken file: as no file (2.1.21: on, the owner\'s choice), GarlicSaves only off')
        vfile.unlink()
        check(app.velocity_on() and not app.garlic_only() and app.service_mode() == 'auto', 'E: no file: Automatic (2.1.23), GarlicSaves only off')
    finally:
        app._velocity_net = real_net
    fresh()
    # B
    msg = 'API job creation is disabled for this worker key'
    check(app.key_refused(msg) and app.key_refused('Invalid API key') and not app.key_refused('GarlicSaves is busy') and not app.key_refused(None),
          'B: key_refused knows both refusals and nothing else')
    e = app._job_error('download_failed', msg, garlic.GarlicError(msg))
    check(e['code'] == 'key_rejected' and e['detail'] == app.KEY_MSG, 'B: the refusal ends as key_rejected with the log-in-again words', e)

    # C: a download whose every save GarlicSaves refuses that way
    sent = []
    app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')          # GarlicSaves alone (with both services: engine/test_smart.py)
    def refuse(files, out, on_line, on_log):
        sent.append(len(files)); raise garlic.GarlicError(msg)
    app.unlock_files = refuse
    with tempfile.TemporaryDirectory() as d:
        sess = Path(d); orig = sess / 'orig'; orig.mkdir()
        todo = []
        for name in ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001', 'sdimg_sce_sdmemory'):
            (orig / name).write_bytes(os.urandom(4096)); todo.append(orig / name)
        real_cache = app.from_cache
        app.from_cache = lambda *a, **k: False
        try:
            app.JOB['id'] = (app.JOB.get('id') or 0) + 1
            try:
                app.unlock_slots(sess, todo); code = None
            except app.Fail as f:
                code = app._job_error(f.code, getattr(f, 'detail', '') or '', f)['code']
        finally:
            app.from_cache = real_cache
    check(code == 'key_rejected' and len(sent) == 1, 'C: every save refused: key_rejected at once, one job sent (not "No story save found")', (code, sent))
    # D: Velocity's certificate check: a refused first certificate list (a user's "certificate has expired") goes on with
    # the other list, which is kept; a refusal by both is Velocity's error, as before (no network: stand-in openers)
    import ssl, urllib.error
    vv = velocity.Velocity(base='http://127.0.0.1:9')
    good = lambda req, timeout=None: type('R', (), {'status': 200, 'read': lambda s: b'{}', '__enter__': lambda s: s, '__exit__': lambda s, *a: None})()
    def expired(req, timeout=None): raise urllib.error.URLError(ssl.SSLCertVerificationError(1, 'certificate verify failed: certificate has expired'))
    vv._opens = [expired, good]; vv._open = expired
    st, _ = vv._call('GET', '/x', timeout=5)
    check(st == 200 and vv._open is good, 'D: the first certificate list refused: the other one is used and kept', st)
    vv._opens = [expired, expired]; vv._open = expired
    try:
        vv._call('GET', '/x', timeout=5); ok = False
    except velocity.VelocityError as e:
        ok = 'certificate' in str(e)
    check(ok, 'D: both lists refused: Velocity\'s error, as before')
    check(len(velocity.Velocity()._opens) == 2, 'D: two certificate lists (the program\'s own, certifi, and Windows\' own)')
finally:
    app.velocity_on = real['velocity_on']; app.garlic_only = real['garlic_only']; app.VELOCITY_FILE = real['vfile']; app.V.derive = real['vderive']; app.G.derive = real['gderive']; app.G.key = real['gkey']
    app.unlock_files = real['unlock_files']
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)

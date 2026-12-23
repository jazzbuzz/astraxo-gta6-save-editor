# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.23 Velocity unlocks faster (the owner, 2026-12-20: a user's 13 saves sat at 0% for minutes: "Fix it now").
Stand-ins only: nothing goes to Velocity or GarlicSaves, nothing is written in the project's data folder.
python -I engine/test_velfast.py
  J1  velocity.decrypt_many: up to AT_ONCE (8) saves at the same time, one "Unlocked k of n" line per save back
  J2  app.unlock_slots with Velocity: all 13 saves in ONE call (not GarlicSaves' ~64 MB groups), the % bar moves per save
  J3  Velocity off: GarlicSaves' groups, one job at a time, exactly as before
  J4  Velocity on but it takes no save files: GarlicSaves gets them in its ~64 MB groups, the results joined
  J5  GarlicSaves slowed down on a later group: what came back is kept; slowed down on the first: raised as before
  K1  Cancel (a user stayed on "Decrypting your save": Cancel did nothing, the app came back to it): a waiting Velocity job is
      cancelled at Velocity, no new one starts, VelocityCancelled
  K2  app.py: a cancelled unlock ends the job as 'cancelled' (no error screen), GarlicSaves is not asked instead
  K3  the network check (a user saw "Cannot reach the decryption service"): with Velocity on it asks Velocity, GarlicSaves only
      as the backup; with Velocity off GarlicSaves only, as before"""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import velocity as VV  # noqa: E402

PASSED, FAILED = [], []


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or not detail else '  --  %r' % (detail,)), flush=True)


def j1(tmp):
    v = VV.Velocity()
    now, most, lock = [0], [0], threading.Lock()

    def one(p, out_dir, status, abort=None):
        with lock:
            now[0] += 1; most[0] = max(most[0], now[0])
        time.sleep(0.25)
        with lock:
            now[0] -= 1
        d = Path(out_dir) / os.path.basename(p); d.mkdir(parents=True, exist_ok=True)
        return str(d)
    v._decrypt_one = one
    lines = []
    paths = [str(tmp / ('sdimg_SAVEDATASARC%04d' % i)) for i in range(13)]
    t0 = time.monotonic()
    out = v.decrypt_many(paths, str(tmp / 'out1'), on_log=lines.append)
    took = time.monotonic() - t0
    check(VV.AT_ONCE == 8 and most[0] == 8, 'J1: 8 saves at the same time (was 3)', (VV.AT_ONCE, most[0]))
    check(len(out) == 13 and took < 0.25 * 3, 'J1: 13 saves in 2 rounds, not 5', (len(out), round(took, 2)))
    import app
    nums = [int(app.VELOCITY_DONE.search(m).group(1)) for m in lines if app.VELOCITY_DONE.search(m)]
    check(nums == list(range(1, 14)), 'J1: one "Unlocked k of 13" line per save back, 1..13', lines)

    def bad(p, out_dir, status, abort=None):
        if p.endswith('0003'):
            raise VV.VelocityError('no worker')
        return one(p, out_dir, status)
    v._decrypt_one = bad
    lines.clear()
    out = v.decrypt_many(paths[:5], str(tmp / 'out1b'), on_log=lines.append)
    nums = [int(app.VELOCITY_DONE.search(m).group(1)) for m in lines if app.VELOCITY_DONE.search(m)]
    check(len(out) == 4 and nums == [1, 2, 3, 4, 5], 'J1: one that fails is left out and still counted on the bar', (len(out), nums))


def make_saves(tmp, n=13, mb=6):
    d = tmp / 'img'; d.mkdir()
    files = []
    for i in range(n):
        f = d / ('sdimg_SAVEDATASARC%04d' % i)
        with open(f, 'wb') as fh:
            fh.write(os.urandom(64)); fh.truncate(mb << 20)
        files.append(f)
    return files


def j2_5(tmp):
    import app
    import garlic
    real = dict(file=app.VELOCITY_FILE, unl=app.UNLOCKED, read=app.read_slot, vdm=app.V.decrypt_many, vopen=app.V.saves_open,
                gdm=app.G.decrypt_many, gkey=app.G.key, logs=(app.V.key_log, app.V.unlock_log))
    app.VELOCITY_FILE = tmp / 'velocity.json'
    app.UNLOCKED = tmp / 'cache'
    app.V.key_log = app.V.unlock_log = lambda m: None
    app.read_slot = lambda name, top, standalone=False: {'name': name, 'locked': False}
    files = make_saves(tmp)
    calls, bar = [], []

    def fake(kind, results=True):
        def dm(paths, out_dir, on_status=None, on_log=None, abort=None):
            calls.append((kind, len(paths)))
            out = {}
            for i, p in enumerate(paths, 1):
                n = os.path.basename(p)
                d = Path(out_dir) / n; d.mkdir(parents=True, exist_ok=True); out[n] = str(d)
                if kind == 'V' and on_log:
                    on_log('Unlocked %d of %d (%d/%d)' % (i, len(paths), i, len(paths)))
                    bar.append((app.JOB.get('progress') or {}).get('done'))
            return out
        return dm
    try:
        # J2 (2.1.23: the smart connection asks Velocity save by save, smart.V_AT_ONCE at a time; engine/test_smart.py has the rest)
        app.VELOCITY_FILE.unlink(missing_ok=True)
        app.V.saves_open = lambda: True
        app.G.decrypt_many, app.G.key = fake('G'), ''
        now, most, one_lock = [0], [0], threading.Lock()

        def one(path, out_dir, on_status, abort=None, end=None, on_step=None):
            with one_lock:
                now[0] += 1; most[0] = max(most[0], now[0]); calls.append(('V', os.path.basename(path)))
            time.sleep(0.05)
            d = Path(out_dir) / os.path.basename(path); d.mkdir(parents=True, exist_ok=True)
            with one_lock:
                now[0] -= 1
                bar.append((app.JOB.get('progress') or {}).get('done'))
            return str(d)
        real_one, app.V._decrypt_one = app.V._decrypt_one, one
        sess = tmp / 's2'; sess.mkdir()
        try:
            got = app.unlock_slots(sess, files, every=True)      # all of them (2.1.23: without that, Velocity opens the 3 newest first; test_smart F)
        finally:
            app.V._decrypt_one, app.G.key = real_one, real['gkey']
        check(len(calls) == 13 and all(c[0] == 'V' for c in calls) and 1 < most[0] <= app.smart.V_AT_ONCE, 'J2: Velocity gets all 13 saves, several at the same time, GarlicSaves\' groups play no part', (len(calls), most[0]))
        check(len(got) == 13, 'J2: all 13 saves read', len(got))
        check(bar == sorted(bar) and len(set(bar)) >= 3, 'J2: the % bar moves with the saves that come back (it sat at 0% before)', bar)
        check((app.JOB.get('progress') or {}).get('done') == 13, 'J2: the bar ends at 13 of 13', app.JOB.get('progress'))

        # J3
        calls.clear()
        app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
        shutil_rm(tmp / 'cache')
        sess = tmp / 's3'; sess.mkdir()
        got = app.unlock_slots(sess, files, every=True)      # all of them (2.1.23: without that, Velocity opens the 3 newest first; test_smart F)
        want = [('G', len(g)) for g in app.unlock_groups(files)]
        check(len(want) > 1 and calls == want and len(got) == 13, 'J3: Velocity off: GarlicSaves groups one at a time, as before', (calls, want))

        # J4
        calls.clear()
        app.VELOCITY_FILE.unlink(missing_ok=True)
        app.V.saves_open = lambda: False
        out = app.unlock_files([str(f) for f in files], str(tmp / 'o4'), lambda m: None, lambda m: None)
        check(calls == want and len(out) == 13, 'J4: Velocity takes no saves: GarlicSaves in its ~64 MB groups, joined', calls)

        # J5
        calls.clear()
        n = [0]

        def slowed(paths, out_dir, on_status=None, on_log=None, abort=None):
            n[0] += 1
            if n[0] == 2:
                raise garlic.GarlicRateLimited('slow down')
            return fake('G')(paths, out_dir)
        app.G.decrypt_many = slowed
        out = app.unlock_files([str(f) for f in files], str(tmp / 'o5'), lambda m: None, lambda m: None)
        check(len(out) == len(app.unlock_groups(files)[0]), 'J5: a later group slowed down: the first group\'s saves are kept', len(out))
        n[0] = 1
        try:
            app.unlock_files([str(f) for f in files[:1]] + [str(f) for f in files[1:]], str(tmp / 'o6'), lambda m: None, lambda m: None)
            r = 'no error'
        except garlic.GarlicRateLimited:
            r = 'raised'
        check(r == 'raised', 'J5: slowed down on the first group: raised, as before', r)
    finally:
        app.VELOCITY_FILE, app.UNLOCKED, app.read_slot = real['file'], real['unl'], real['read']
        app.V.decrypt_many, app.V.saves_open, app.G.decrypt_many, app.G.key = real['vdm'], real['vopen'], real['gdm'], real['gkey']
        app.V.key_log, app.V.unlock_log = real['logs']


def shutil_rm(p):
    import shutil
    shutil.rmtree(p, ignore_errors=True)


def k1(tmp):
    import json as _j
    v = VV.Velocity()
    cancelled, polls = [], [0]
    v._cancel = lambda jid, token: cancelled.append(jid)

    def call(method, path, body=None, token=None, timeout=None, **kw):
        polls[0] += 1
        return 200, _j.dumps({'state': 'queued'}).encode()
    v._call = call
    stop = threading.Event()
    threading.Timer(0.5, stop.set).start()
    t0 = time.monotonic()
    try:
        v._result('job1', 'tok', time.monotonic() + 30, step=0.05, abort=stop.is_set)
        r = 'no error'
    except VV.VelocityCancelled:
        r = 'cancelled'
    check(r == 'cancelled' and cancelled == ['job1'] and time.monotonic() - t0 < 3, 'K1: Cancel: the waiting job is cancelled at Velocity at once', (r, cancelled))

    v = VV.Velocity()
    started = []

    def one(p, out_dir, status, abort=None):
        started.append(p)
        for _ in range(40):
            if abort and abort():
                raise VV.VelocityCancelled('nobody waits')
            time.sleep(0.02)
        d = Path(out_dir) / os.path.basename(p); d.mkdir(parents=True, exist_ok=True)
        return str(d)
    v._decrypt_one = one
    stop = threading.Event()
    threading.Timer(0.2, stop.set).start()
    paths = [str(tmp / ('k%02d' % i)) for i in range(13)]
    try:
        v.decrypt_many(paths, str(tmp / 'ko'), abort=stop.is_set)
        r = 'no error'
    except VV.VelocityCancelled:
        r = 'cancelled'
    check(r == 'cancelled' and 0 < len(started) <= VV.AT_ONCE, 'K1: Cancel during 13 saves: the running ones (at most 8) stop, the rest never start', (r, len(started)))


def k2(tmp):
    import app
    real = dict(file=app.VELOCITY_FILE, vdm=app.V.decrypt_many, vopen=app.V.saves_open, gdm=app.G.decrypt_many, logs=(app.V.key_log, app.V.unlock_log))
    app.VELOCITY_FILE = tmp / 'velocity-k.json'
    app.V.key_log = app.V.unlock_log = lambda m: None
    asked = []
    try:
        app.V.saves_open = lambda: True

        def vdm(paths, out_dir, on_status=None, on_log=None, abort=None):
            asked.append(('abort', abort == app.CANCEL.is_set))
            raise VV.VelocityCancelled('cancelled')
        app.V.decrypt_many = vdm
        app.G.decrypt_many = lambda *a, **k: asked.append('G') or {}
        try:
            app.unlock_files(['a', 'b'], str(tmp / 'k2'), lambda m: None, lambda m: None)
            r = 'no error'
        except app.Fail as e:
            r = e.code
        check(r == 'cancelled' and asked == [('abort', True)], 'K2: a cancelled Velocity unlock: Fail cancelled, GarlicSaves not asked instead', (r, asked))
        app.CANCEL.set()
        app.V.saves_open = lambda: False
        asked.clear()
        try:
            app.unlock_files(['a', 'b'], str(tmp / 'k3'), lambda m: None, lambda m: None)
            r = 'no error'
        except app.Fail as e:
            r = e.code
        check(r == 'cancelled' and asked == [], 'K2: Cancel pressed before GarlicSaves would start: nothing sent', (r, asked))

        def job():
            raise app.Fail('cancelled', 'you cancelled the unlock')
        while app.JOB['status'] == 'running':
            time.sleep(0.05)
        jid = app.start_job('download', job)
        check(not app.CANCEL.is_set(), 'K2: a new job starts with Cancel cleared')
        for _ in range(100):
            if app.JOB['status'] != 'running':
                break
            time.sleep(0.05)
        check(app.JOB['id'] == jid and app.JOB['status'] == 'cancelled' and app.JOB['error'] is None,
              'K2: the job ends as cancelled, no error screen (the page leaves Decrypting)', (app.JOB['status'], app.JOB['error']))
    finally:
        app.CANCEL.clear()
        app.VELOCITY_FILE = real['file']
        app.V.decrypt_many, app.V.saves_open, app.G.decrypt_many = real['vdm'], real['vopen'], real['gdm']
        app.V.key_log, app.V.unlock_log = real['logs']


def k3(tmp):
    import app
    real = dict(file=app.VELOCITY_FILE, vr=app.V.reachable, gr=app.G.reachable)
    app.VELOCITY_FILE = tmp / 'velocity-k3.json'
    asked = []

    def r(name, ok):
        return lambda: asked.append(name) or ok
    try:
        app.VELOCITY_FILE.unlink(missing_ok=True)
        app.V.reachable, app.G.reachable = r('V', True), r('G', False)
        check(app.service_reachable() is True and asked == ['V'], 'K3: Velocity on and answering: ok, GarlicSaves not needed (it was asked alone before)', asked)
        asked.clear(); app.V.reachable, app.G.reachable = r('V', False), r('G', True)
        check(app.service_reachable() is True and asked == ['V', 'G'], 'K3: Velocity silent, GarlicSaves answers: ok (the backup)', asked)
        asked.clear(); app.V.reachable, app.G.reachable = r('V', False), r('G', False)
        check(app.service_reachable() is False, 'K3: neither answers: the bar says so', asked)
        app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
        asked.clear(); app.V.reachable, app.G.reachable = r('V', True), r('G', False)
        check(app.service_reachable() is False and asked == ['G'], 'K3: Velocity off: GarlicSaves only, as before', asked)
        src = open(os.path.join(HERE, 'app.py'), encoding='utf-8').read()
        check("if path == '/api/network':\n                ok = service_reachable()" in src, 'K3: the bar\'s Check again uses it (not GarlicSaves alone)')
    finally:
        app.VELOCITY_FILE, app.V.reachable, app.G.reachable = real['file'], real['vr'], real['gr']


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t:
        j1(Path(t))
        j2_5(Path(t))
        k1(Path(t))
        k2(Path(t))
        k3(Path(t))
    print('test_velfast.py: %d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
    sys.exit(1 if FAILED else 0)

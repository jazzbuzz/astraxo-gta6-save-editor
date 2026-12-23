# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.23 the smart connection (engine/smart.py and its use in app.py): GarlicSaves and Velocity do a save task together.
Stand-ins only (GSE_OFFLINE: nothing but this PC is ever asked); no PS5, no real key, nothing written in the project's data
folder. python -I -B -X utf8 engine/test_smart.py
  U  unlock: who starts, when the other one joins, who wins, what happens to the slower one, a key that arrives in the middle
  F  both services full: the newest saves first, waiting for room, little load on them
  L  lock: the same; what each service gets of a real save (the edited save sealed as the game does, the Autosave's 2 MiB)
  R  a download that is not unlocked: never a loop at the start, Unlock again without the PS5, the rest of a download later
  K  the GarlicSaves login: a hiccup does not end it, a code that ran out is replaced, a No ends it
  E  errors in plain words, never Python's; the network check that heals itself; the PS5 transfer key from both at once
  W  the whole way (unlock 3 saves, lock one) with both real clients against two small servers on this PC, each trouble once"""
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

os.environ['GSE_OFFLINE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import app  # noqa: E402
import garlic  # noqa: E402
import smart  # noqa: E402
import velocity  # noqa: E402

PASSED, FAILED = [], []
AUTO = smart.AUTOSAVE


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else '  --  %r' % (detail,)), flush=True)


def logs():
    return [x['m'] for x in app.JOB['log']]


class World:
    """Both services as stand-ins. g / v: what a job does ('ok', 'slow', an exception, or a function); every call is noted."""
    def __init__(self, tmp):
        self.tmp, self.calls, self.stopped = tmp, [], []
        self.g = self.v = 'ok'
        self.g_time, self.v_time = 0.05, 0.05
        self.bad = set()                       # save files neither brings back

    def folder(self, out, name, kind='JSAV'):
        d = Path(out) / name
        (d / 'sce_sys').mkdir(parents=True, exist_ok=True)
        (d / 'sce_sys' / 'param.sfo').write_bytes(b'\0PSF')
        inner = 'memory.dat' if name == AUTO else name.replace('sdimg_SAVEDATA', '')
        (d / inner).write_bytes(kind.encode())
        return str(d)

    def _do(self, how, secs, abort, who):
        end = time.monotonic() + (60 if how == 'slow' else secs)
        while time.monotonic() < end:
            if abort is not None and abort():
                self.stopped.append(who)
                raise garlic.GarlicStopped('stopped') if who == 'g' else velocity.VelocityCancelled('stopped')
            time.sleep(0.01)
        if isinstance(how, Exception):
            raise how
        if callable(how):
            how()

    def decrypt_many(self, paths, out, on_status=None, on_log=None, abort=None, wait_out=True):
        names = [os.path.basename(p) for p in paths]
        self.calls.append(('g', len(names)))
        app.JOB['garlicJob'] = {'op': 'decrypt', 'step': 'queued'}
        if on_status:
            on_status('queued')
        try:
            self._do(self.g, self.g_time, abort, 'g')
        finally:
            app.JOB['garlicJob'] = None
        return {n: self.folder(out, n) for n in names if n not in self.bad}

    def decrypt_one(self, path, out, on_status, abort=None, end=None, on_step=None):
        n = os.path.basename(path)
        self.calls.append(('v', n))
        for s in ('send', 'queue', 'work', 'get'):
            on_step(s)
        self._do(self.v, self.v_time, abort, 'v')
        if n in self.bad:
            raise velocity.VelocityFailed('Velocity could not do it: failed to mount the save image')
        return self.folder(out, n)


def setup(tmp):
    smart.V_PAUSE = (0.3, 0.3)                      # the pauses between Velocity's rounds: short here
    # the rules of the afternoon of 2026-12-21 (both services were full) are off for the checks made before them, each has its own below
    smart.V_FIRST, smart.SHORT_REST, smart.WAIT_MAX, smart.LINE_EVERY = 99, 0, 0, 0.1
    app.DATA = tmp / 'data'
    app.UNLOCKED = tmp / 'cache'
    app.VELOCITY_FILE = tmp / 'velocity.json'
    app.KEYSRC_FILE = tmp / 'keysource.json'
    app.V.key_log = app.V.unlock_log = app.G.key_log = app.G.unlock_log = lambda m: None
    app.log_line = lambda *a: None
    app.read_slot = lambda name, top, standalone=False: {
        'file': name, 'dir': str(top), 'locked': False, 'items': [], 'changes': [], 'modified': False, 'account': '01' * 8, 'ledger': None,
        **({'locked': True, 'damaged': 'empty'} if (Path(top) / ('memory.dat' if name == AUTO else name.replace('sdimg_SAVEDATA', ''))).read_bytes() == b'EMPTY' else {})}
    app.V.health = lambda max_age=15: {'queued': 36, 'claimed': 2}
    app.G.stats = lambda max_age=15: {'workers': 30, 'waiting': 50, 'closed': False, 'reopen': 0}
    app.G.priority = lambda: False


def images(tmp, n=5, auto=True):
    lib = tmp / 'lib' / 'Saves' / '1e3b5489' / 'PPSA01547'
    lib.mkdir(parents=True, exist_ok=True)
    names = ['sdimg_SAVEDATASARC%04d' % i for i in range(n)] + ([AUTO] if auto else [])
    files, entry = [], {'files': []}
    for i, name in enumerate(names):
        (lib / name).write_bytes(os.urandom(4096))
        files.append(lib / name)
        h = bytearray(0x200)
        h[0xD0:0xD8] = (1797800000 + (i * 37 % 11) * 1000).to_bytes(8, 'little')       # the PS5's own save time, not in name order
        entry['files'].append({'file': name, 'header': h.hex()})
    m = tmp / 'lib' / 'Transfer-Metadata'
    m.mkdir(exist_ok=True)
    (m / 'manifest.json').write_text(json.dumps({'109': entry}), 'utf-8')
    return files


def run_unlock(w, files, tmp, watch=None):
    """app.unlock_slots with the world w -> (slots or the Fail's code, seconds, the ring's values)."""
    app.G.decrypt_many, app.V._decrypt_one = w.decrypt_many, w.decrypt_one
    shutil.rmtree(app.UNLOCKED, ignore_errors=True)
    app.CANCEL.clear()
    app.JOB.update(progress=None, svc=None, log=[], status='idle', id=(app.JOB.get('id') or 0) + 1)
    rings, over = [], threading.Event()

    def look():
        while not over.is_set():
            p = app.JOB.get('progress')
            if p and (not rings or rings[-1] != p['percent']):
                rings.append(p['percent'])
            if watch:
                watch(dict(app.JOB))
            time.sleep(0.005)
    th = threading.Thread(target=look, daemon=True)
    th.start()
    t0 = time.monotonic()
    try:
        got = app.unlock_slots(tmp / ('sess%d' % app.JOB['id']), files)
    except app.Fail as e:
        got = e.code
    secs = time.monotonic() - t0
    over.set()
    th.join(1)
    p = app.JOB.get('progress')             # where the ring stands at the end (a busy PC: look() may have slept over it)
    if p and (not rings or rings[-1] != p['percent']):
        rings.append(p['percent'])
    return got, secs, rings


def names(got):
    return sorted(s['file'] for s in got) if isinstance(got, list) else got


def part_unlock(tmp):
    files = images(tmp)
    want, normal = sorted(f.name for f in files), sorted(f.name for f in files if f.name != AUTO)
    app.G.key = 'stand-in key'
    w = World(tmp)
    got, secs, rings = run_unlock(w, files, tmp)
    check(names(got) == want and w.calls == [('g', 6)], 'U: a key is here: GarlicSaves unlocks all in one job, Velocity is not asked', (names(got), w.calls))
    check(rings and rings[-1] == 100.0 and rings == sorted(rings), 'U: the ring moves to 100 and never goes back', rings)

    w = World(tmp); w.g = garlic.GarlicRateLimited('rate limit exceeded', 60)
    got, secs, rings = run_unlock(w, files, tmp)
    check(names(got) == normal and w.calls[0] == ('g', 6) and secs < 5, 'U: "rate limit exceeded": Velocity takes over at once, no waiting', (names(got), round(secs, 1)))
    first = [c[1] for c in w.calls if c[0] == 'v']
    when = app.save_times(files)
    check(AUTO not in first and first[0] == max(normal, key=lambda n: when[n]), 'U: ... the newest save first; the hidden Autosave (21 MB) is left out there', first)
    check(any('asking again in 60 s' in m for m in logs()) and any(m.startswith('Velocity joins') for m in logs()), 'U: ... the log says so in plain words')
    order = smart.services(app)
    check(order == ['velocity', 'garlic'], 'U: ... and the next task starts with Velocity while GarlicSaves wants to be left alone', order)
    w = World(tmp)
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == normal and not [c for c in w.calls if c[0] == 'g'], 'U: ... no job is sent to GarlicSaves meanwhile', w.calls)
    smart.REST['until'] = 0

    w = World(tmp); w.g = garlic.GarlicRateLimited('You have used your free jobs for today: limit 50 per day')
    seen = []
    got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state')))
    check(names(got) == normal and 'daily' in seen and [c for c in w.calls if c[0] == 'g'] == [('g', 6)], 'U: the 50 free jobs of today are used: Velocity does it, the page can say why, GarlicSaves is asked once', set(seen))
    st = app.public_state()['garlic']
    check(st.get('trouble') == 'daily', 'U: ... the key card knows it too', st.get('trouble'))
    smart.REST['until'] = 0
    check(garlic.refusal_kind('GarlicSaves has closed its free queue until further notice') == 'closed' and garlic.refusal_kind('Free queue is full') == 'closed'
          and garlic.refusal_kind('rate limit exceeded') == 'rate' and garlic.refusal_kind('50 jobs per day limit reached') == 'daily', 'U: GarlicSaves\' refusals are told apart')

    # a slow line: GarlicSaves' files are on their way for a long time. While this PC sends, nobody else is asked to send too
    was = smart.SEND_AFTER, smart.LOOK_OUT, smart.bytes_sent, smart.KEEP_ON, smart.UNLOCK_BUDGET
    smart.SEND_AFTER, smart.LOOK_OUT, smart.UNLOCK_BUDGET, smart.KEEP_ON = 0.5, 0.05, 1.0, 1.5
    for moving in (True, False):
        w = World(tmp)
        real_many, sent = w.decrypt_many, [0]

        def slow_line(paths, out, on_status=None, on_log=None, abort=None, wait_out=True):
            end = time.monotonic() + (1.6 if moving else 30)            # longer than the task's own time (1 s)
            while time.monotonic() < end:
                if abort and abort():
                    w.stopped.append('g')
                    raise garlic.GarlicStopped('stopped')
                time.sleep(0.02)
            return real_many(paths, out, on_status=on_status, on_log=on_log, abort=abort, wait_out=wait_out)
        w.decrypt_many = slow_line

        def counter():
            sent[0] += 10 << 20 if moving else 100
            return sent[0]
        smart.bytes_sent = counter
        got, secs, _ = run_unlock(w, files, tmp)
        if moving:
            check(names(got) == want and w.calls == [('g', 6)] and secs > 1.5, 'U: a slow line, the files are still going out: no second upload beside it, and the time does not run out meanwhile', (names(got), w.calls, round(secs, 1)))
        else:
            check(names(got) == normal and [c[0] for c in w.calls] == ['v'] * 5 and w.stopped == ['g'], 'U: GarlicSaves takes the files and nothing moves: Velocity starts soon and does it', (names(got), w.calls, w.stopped))
    smart.SEND_AFTER, smart.LOOK_OUT, smart.bytes_sent, smart.KEEP_ON, smart.UNLOCK_BUDGET = was
    check(isinstance(smart.bytes_sent(), int), 'U: this PC can say how much it has sent (psutil)')

    real = dict(smart.JOIN_AFTER)
    smart.JOIN_AFTER['unlock'] = 0.4
    w = World(tmp); w.g = 'slow'
    got, secs, rings = run_unlock(w, files, tmp)
    check(names(got) == normal and secs < 6 and w.stopped == ['g'], 'U: GarlicSaves is slow: Velocity joins, finishes, and GarlicSaves\' job is let go', (names(got), round(secs, 1), w.stopped))
    check(min(rings) > 0 or rings[1] > 0, 'U: ... the ring does not sit at 0', rings[:4])
    smart.JOIN_AFTER.update(real)

    w = World(tmp); w.g = garlic.GarlicError('network: could not resolve host')
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == normal and secs < 6, 'U: GarlicSaves does not answer: Velocity does it', round(secs, 1))

    w = World(tmp); w.g = garlic.GarlicError('Invalid API key')
    seen = []
    got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state')))
    check(names(got) == normal and 'refused' in seen and app.public_state()['garlic'].get('trouble') == 'refused', 'U: GarlicSaves refuses the key: Velocity does it, the page says the key is the trouble', set(seen))
    check(smart.services(app)[0] == 'velocity', 'U: ... and that key is not used first again')
    app.KEY_BAD.update(smart=False, job=None)

    app.G.key = ''
    w = World(tmp)
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == normal and not [c for c in w.calls if c[0] == 'g'], 'U: no key on this PC: Velocity alone', (names(got), w.calls))
    w = World(tmp)
    got, secs, _ = run_unlock(w, [files[-1]], tmp)
    check(names(got) == [AUTO], 'U: ... the Autosave too when it is the only save', names(got))

    w = World(tmp); w.v = 'slow'
    seen = []

    def login(j):
        seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state'))
        if len(seen) == 60:
            app.G.key = 'the new key'                  # the user logs in to GarlicSaves while Velocity's queue is long
    got, secs, _ = run_unlock(w, files, tmp, watch=login)
    check(names(got) == want and 'nokey' in seen and ('g', 6) in w.calls and secs < 6 and 'v' in w.stopped,
          'U: a key arrives in the middle: GarlicSaves joins at once and finishes, Velocity\'s jobs are cancelled', (names(got), round(secs, 1), w.stopped))
    app.G.key = 'stand-in key'

    app.KEY_BAD['smart'] = time.monotonic()                 # GarlicSaves refused this key in the task before
    w = World(tmp); w.v = 'slow'
    seen = []

    def login2(j):
        seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state'))
        if len(seen) == 60:
            app.G.key = 'the new key'
            app.KEY_BAD['smart'] = False                    # as app._save_key does
    got, secs, _ = run_unlock(w, files, tmp, watch=login2)
    check(names(got) == want and seen[5:40].count('refused') == 35 and [c for c in w.calls if c[0] == 'g'] == [('g', 6)] and secs < 6,
          'U: the key was refused before: the page says so from the start, it is not asked again, and a new key is used at once', (names(got), round(secs, 1), w.calls[:3]))
    app.G.key = 'stand-in key'

    real_again = smart.KEY_AGAIN
    smart.KEY_AGAIN = 0.01
    app.KEY_BAD['smart'] = time.monotonic() - 1
    w = World(tmp)
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == want and w.calls == [('g', 6)] and app.KEY_BAD['smart'] is False, 'U: a refused key gets another chance by itself after a while; it works again: forgotten', (w.calls, app.KEY_BAD))
    smart.KEY_AGAIN = real_again

    smart.REST.update(key=app.G.key, kind='closed', until=time.monotonic() + 1.2)
    w = World(tmp); w.v = 'slow'
    seen = []
    got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state')))
    check(names(got) == want and 'closed' in seen and [c for c in w.calls if c[0] == 'g'] == [('g', 6)] and 1 < secs < 6,
          'U: the free queue of GarlicSaves was full a moment ago, Velocity is slow: GarlicSaves goes on by itself when its pause is over', (names(got), round(secs, 1), w.calls[:3]))
    smart.REST['until'] = 0

    app.G.key = ''
    w = World(tmp)
    seen, bad = [], {}

    real_one = w.decrypt_one

    def third(path, *a, **k):                               # every save fails two times, then a console does it
        n = os.path.basename(path)
        bad[n] = bad.get(n, 0) + 1
        if bad[n] < 3:
            raise velocity.VelocityFailed('Velocity could not do it: failed to mount')
        return real_one(path, *a, **k)
    w.decrypt_one = third
    got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: seen.append(((j.get('svc') or {}).get('velocity') or {}).get('state')))
    check(names(got) == normal and set(bad.values()) == {3} and 'failed' in seen and app.LAST_UNLOCK['left'] == [], 'U: no login, and Velocity\'s consoles fail two times: after a pause it is tried again by itself, and every save opens', (names(got), bad))
    app.G.key = 'stand-in key'

    w = World(tmp); w.g = garlic.GarlicError('job failed'); w.v = velocity.VelocityFailed('Velocity could not do it: failed to mount')
    t = smart.G_TRIES
    smart.G_TRIES = 1
    got, secs, _ = run_unlock(w, files, tmp)
    smart.G_TRIES = t
    check(got == [] and sorted(app.LAST_UNLOCK['left']) == normal and secs < 8, 'U: both fail: it ends by itself, soon', (got, round(secs, 1)))
    why = app.LAST_UNLOCK['why']
    check('GarlicSaves: its console could not do it' in why and 'Velocity: its consoles could not do it' in why and 'Error' not in why, 'U: ... and says why in plain words', why)

    w = World(tmp); w.bad = {normal[1]}
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == [n for n in want if n != normal[1]] and app.LAST_UNLOCK['left'] == [normal[1]], 'U: one save that nobody can unlock: the others are there, that one is named', (names(got), app.LAST_UNLOCK))

    w = World(tmp); w.g = w.v = 'slow'
    t0 = time.monotonic()
    threading.Timer(0.5, app.CANCEL.set).start()
    got, secs, _ = run_unlock(w, files, tmp)
    check(got == 'cancelled' and secs < 3 and w.stopped, 'U: Cancel: it stops within a moment', (got, round(secs, 1), w.stopped))
    app.CANCEL.clear()

    b = smart.UNLOCK_BUDGET
    smart.UNLOCK_BUDGET = 1.0
    w = World(tmp); w.g = w.v = 'slow'
    got, secs, _ = run_unlock(w, files, tmp)
    smart.UNLOCK_BUDGET = b
    check(got == [] and secs < 4 and 'longer than' in app.LAST_UNLOCK['why'], 'U: nobody finishes: it ends when its time is used, never "for ever"', (round(secs, 1), app.LAST_UNLOCK['why']))

    q, smart.QUIET = smart.QUIET, 0.8
    app.G.key = ''
    w = World(tmp)
    slow = {normal[0]}
    one = w.decrypt_one

    def some(path, *a, **k):
        w.v = 'slow' if os.path.basename(path) in slow else 'ok'
        return one(path, *a, **k)
    w.decrypt_one = some
    n6, smart.V_AT_ONCE = smart.V_AT_ONCE, 1
    got, secs, _ = run_unlock(w, sorted(files, reverse=True), tmp)
    smart.V_AT_ONCE, smart.QUIET = n6, q
    check(isinstance(got, list) and got and secs < 8 and normal[0] in app.LAST_UNLOCK['left'], 'U: one save hangs at Velocity: the editor goes on with the others, that one waits on the page', (names(got), round(secs, 1)))
    app.G.key = 'stand-in key'

    w = World(tmp)
    make = w.folder
    w.folder = lambda out, name, kind='JSAV': make(out, name, 'EMPTY' if name == normal[2] else kind)
    got, secs, _ = run_unlock(w, files, tmp)
    check(len(got) == 6 and w.calls == [('g', 6)] and next(s for s in got if s['file'] == normal[2])['locked'], 'U: an empty save (the game never wrote it) is shown as it is, never sent again', w.calls)

    app.VELOCITY_FILE.write_text(json.dumps({'on': True, 'mode': 'velocity'}), 'utf-8')
    w = World(tmp)
    got, secs, _ = run_unlock(w, files, tmp)
    check(names(got) == normal and not [c for c in w.calls if c[0] == 'g'], 'U: Velocity only: GarlicSaves is not asked, also with a key here', w.calls)
    app.VELOCITY_FILE.unlink()


def part_full(tmp):
    """F  both services full (2026-12-21, 14:00: Velocity "artifact store full" with 450 jobs waiting, GarlicSaves' free line
    closed with 279 waiting): the newest saves first, waiting for room, and as little load on them as can be."""
    files = images(tmp)
    when = app.save_times(files)
    want, normal = sorted(f.name for f in files), sorted(f.name for f in files if f.name != AUTO)
    new3 = sorted(sorted(normal, key=lambda n: -when[n])[:3])
    keep = {k: getattr(smart, k) for k in ('V_FIRST', 'SHORT_REST', 'WAIT_MAX', 'LINE_EVERY', 'LINE_LOOKS', 'UNLOCK_BUDGET', 'KEEP_ON', 'JOIN_AFTER')}
    stats0 = app.G.stats
    try:
        smart.V_FIRST, smart.SHORT_REST = 3, 60
        app.G.key = ''
        w = World(tmp)
        page = []
        got, secs, rings = run_unlock(w, files, tmp, watch=lambda j: page.append(j.get('svc') or {}))
        check(names(got) == new3 and sorted(c[1] for c in w.calls) == new3 and app.LAST_UNLOCK['later'] is True and app.LAST_UNLOCK['why'] == ''
              and app.LAST_UNLOCK['left'] == sorted(set(normal) - set(new3)) and rings[-1] == 100.0,
              'F: no login: Velocity gets the 3 newest saves, not all of them; the others are named, nothing went wrong with them', (names(got), w.calls, app.LAST_UNLOCK, rings[-3:]))
        check({p.get('total') for p in page if p} == {3}, 'F: ... the page counts 3 saves', {p.get('total') for p in page if p})
        w = World(tmp)
        app.G.decrypt_many, app.V._decrypt_one = w.decrypt_many, w.decrypt_one
        rest = [f for f in files if f.name in app.LAST_UNLOCK['left']]
        got = app.unlock_slots(tmp / 'more', rest, every=True)
        check(names(got) == [f.name for f in rest] and app.LAST_UNLOCK['left'] == [], 'F: "Open these too": the others come', (names(got), app.LAST_UNLOCK))

        app.G.key = 'stand-in key'
        smart.JOIN_AFTER = {'unlock': 0.2, 'lock': 0.2}
        w = World(tmp); w.g_time = 1.2
        got, secs, _ = run_unlock(w, files, tmp)
        check(names(got) == want and len([c for c in w.calls if c[0] == 'v']) == 3, 'F: GarlicSaves has all of them in hand, only slow: Velocity helps with the 3 newest, and the task goes on until all are here', (names(got), w.calls))
        w = World(tmp); w.g = 'slow'
        moves = [0]

        def moving(j):                                  # GarlicSaves' line: one place further at every look
            if isinstance(app.JOB.get('garlicJob'), dict):
                moves[0] += 1
                app.JOB['garlicJob'] = {'op': 'decrypt', 'step': 'queued', 'pos': 500 - moves[0], 'total': 500}
            if moves[0] > 150:
                w.g = 'ok'
                w._do = lambda *a: None
        real_do = w._do

        def do(how, secs, abort, who):
            end = time.monotonic() + 1.2
            while time.monotonic() < end and not (abort and abort()):
                time.sleep(0.01)
        w._do = do
        got, secs, _ = run_unlock(w, files, tmp, watch=moving)
        check(names(got) == want and not [c for c in w.calls if c[0] == 'v'] and secs > 1 and moves[0] > 20, 'F: a long line at GarlicSaves that moves: Velocity is left alone', (names(got), w.calls, moves[0], round(secs, 1)))
        smart.JOIN_AFTER = keep['JOIN_AFTER']

        line = [True] * 3                               # the free line: closed at three looks, then open
        app.G.stats = lambda max_age=15: {'workers': 35, 'waiting': 279, 'closed': line.pop(0) if len(line) > 1 else line[0] if smart.LINE_LOOKS > 50 else False, 'reopen': 0}
        w = World(tmp)
        seen = []
        got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: seen.append(((j.get('svc') or {}).get('garlic') or {}).get('state')))
        check(names(got) == want and w.calls == [('g', 6)] and 'closed' in seen, 'F: GarlicSaves\' free line is closed: nothing is sent for nothing; it opens a moment later and does all; Velocity is not asked', (names(got), w.calls, set(seen)))
        app.G.stats = lambda max_age=15: {'workers': 35, 'waiting': 279, 'closed': True, 'reopen': 0}
        w = World(tmp)
        got, secs, _ = run_unlock(w, files, tmp)
        check(names(got) == new3 and not [c for c in w.calls if c[0] == 'g'] and app.LAST_UNLOCK['later'] and secs < 4, 'F: it stays closed: Velocity opens the 3 newest saves, and the user can start', (names(got), w.calls, round(secs, 1)))
        app.G.priority = lambda: True
        w = World(tmp)
        got, secs, _ = run_unlock(w, files, tmp)
        check(names(got) == want and w.calls == [('g', 6)], 'F: an account that pays GarlicSaves: its closed free line does not matter', w.calls)
        app.G.priority = lambda: False
        app.G.stats = lambda max_age=15: {}['no such number']
        w = World(tmp)
        got, secs, _ = run_unlock(w, files, tmp)
        check(names(got) == want and w.calls == [('g', 6)], 'F: the public numbers cannot be read: that never costs the saves', w.calls)
        app.G.stats = stats0

        w = World(tmp)
        n = [0]

        def once_refused():
            n[0] += 1
            if n[0] == 1:
                raise garlic.GarlicRateLimited('rate limit exceeded', 5)
        w.g = once_refused
        real_nap, smart.Both.nap = smart.Both.nap, lambda self, s, unless=None: real_nap(self, min(s, 0.3), unless)
        got, secs, _ = run_unlock(w, files, tmp)
        smart.Both.nap = real_nap
        smart.REST['until'] = 0
        check(names(got) == want and w.calls == [('g', 6)] * 2, 'F: "rate limit exceeded" once, for a short time: waited out, GarlicSaves does it, Velocity is left alone', w.calls)

        app.G.key = ''
        smart.UNLOCK_BUDGET, smart.KEEP_ON, smart.WAIT_MAX = 0.4, 0.5, 3
        for step, wait in (('queue', 0), ('full', 1)):
            w = World(tmp)
            page = []

            def in_line(path, out, on_status, abort=None, end=None, on_step=None):
                w.calls.append(('v', os.path.basename(path)))
                on_step(step, **({'wait': wait} if wait else {}))
                stop = time.monotonic() + 1.3                       # far longer than the task's own time (0.4 s)
                while time.monotonic() < stop:
                    if abort():
                        raise velocity.VelocityCancelled('stopped')
                    if time.monotonic() > end():
                        raise velocity.VelocityError('Velocity did not finish the job in time')
                    time.sleep(0.02)
                return w.folder(out, os.path.basename(path))
            w.decrypt_one = in_line
            got, secs, _ = run_unlock(w, files, tmp, watch=lambda j: page.append((j.get('svc') or {}).get('velocity') or {}))
            states = {(p.get('state'), p.get('step')) for p in page if p}
            check(names(got) == new3 and secs > 1.2 and ((('run', 'queue') in states) if step == 'queue' else any(s == 'full' for s, _ in states) and any(p.get('until') for p in page)),
                  'F: %s: that is no failure: the task waits, and the page says so' % ('a long line at Velocity' if step == 'queue' else 'Velocity has no room'), (names(got), round(secs, 1), states))
        smart.WAIT_MAX = 1
        w = World(tmp)
        w.decrypt_one = lambda path, out, on_status, abort=None, end=None, on_step=None: (on_step('queue'), [time.sleep(0.02) for _ in iter(lambda: abort(), True)], (_ for _ in ()).throw(velocity.VelocityCancelled('x')))
        got, secs, _ = run_unlock(w, files, tmp)
        check(got == [] and secs < 5, 'F: ... and even that has an end', (got, round(secs, 1)))
        for k in ('UNLOCK_BUDGET', 'KEEP_ON'):
            setattr(smart, k, keep[k])
        smart.WAIT_MAX = 0

        # a folder with saves somebody sent (Save Swap): one of them could not be opened that day
        src = tmp / 'sent'
        src.mkdir()
        for f in files[:3]:
            (src / f.name).write_bytes(f.read_bytes() * 256)         # a save image is 1 MB at least
        app.SWAP_LIB = tmp / 'swaplib'
        app.SWAP_LIB.mkdir()
        app.JOB.update(status='running')
        w = World(tmp); w.bad = {files[1].name}
        app.G.decrypt_many, app.V._decrypt_one = w.decrypt_many, w.decrypt_one
        shutil.rmtree(app.UNLOCKED, ignore_errors=True)
        smart.V_FIRST = 1                               # all of them are wanted here
        app.job_swap_folder(str(src))
        d = next(p for p in app.SWAP_LIB.iterdir() if not p.name.startswith('.'))
        one = sorted(p.name[2:] for p in d.iterdir() if p.is_dir()), json.loads((d / 'source.json').read_text('utf-8')).get('missing')
        w.bad = set(); w.calls.clear()
        app.job_swap_folder(str(src))
        d = next(p for p in app.SWAP_LIB.iterdir() if not p.name.startswith('.'))
        two = sorted(p.name[2:] for p in d.iterdir() if p.is_dir()), json.loads((d / 'source.json').read_text('utf-8')).get('missing')
        check(one == ([files[0].name, files[2].name], [files[1].name]) and two == ([f.name for f in files[:3]], None) and w.calls == [('v', files[1].name)],
              'F: a folder of saves, one could not be opened: adding it again opens only that one', (one, two, w.calls))
        app.JOB.update(status='idle')
    finally:
        for k, v in keep.items():
            setattr(smart, k, v)
        app.G.stats, app.G.priority = stats0, lambda: False
        app.G.key = 'stand-in key'
        app.CANCEL.clear()


def main():
    tmp = Path(tempfile.mkdtemp(prefix='smart-test-'))
    try:
        setup(tmp)
        for name, part in (('U', part_unlock), ('F', part_full), ('L', part_lock), ('R', part_resume), ('K', part_login), ('E', part_errors), ('W', part_wire)):
            if len(sys.argv) < 2 or name in sys.argv[1:]:
                print('-- ' + name, flush=True)
                part(tmp / name.lower())
    finally:
        app.CANCEL.set()
        shutil.rmtree(tmp, ignore_errors=True)
    print('test_smart.py: %d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)), flush=True)
    return 1 if FAILED else 0


def real_folders():
    """(a manual save, the Autosave) of one download on this PC that GarlicSaves unlocked, with the images the PS5 gave, or None."""
    for chives in sorted(Path.home().glob('GTA6SaveEditor/consoles/*/sessions/2026*-*/dec/sdimg_SAVEDATASARC*/chives.dat'), reverse=True):
        d, sess = chives.parent, chives.parents[2]
        a = sess / 'dec' / AUTO
        if sess.name.count('-') == 1 and (sess / 'orig' / d.name).is_file() and (sess / 'orig' / AUTO).is_file() and (a / 'chives.dat').is_file():
            return [(d, sess / 'orig' / d.name), (a, sess / 'orig' / AUTO)]
    return None


def zipped(folder, to, name):
    with zipfile.ZipFile(to, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(Path(folder).rglob('*')):
            if p.is_file() and velocity.SIDE_DIR not in p.parts:
                z.write(p, name + '/' + p.relative_to(folder).as_posix())
    return to


def part_lock(tmp):
    tmp.mkdir(parents=True)
    img = tmp / 'sdimg_SAVEDATASARC0001'
    img.write_bytes(os.urandom(8192))
    tree = tmp / 'tree' / img.name
    (tree / 'sce_sys').mkdir(parents=True)
    (tree / 'sce_sys' / 'param.sfo').write_bytes(b'\0PSF')
    (tree / 'SARC0001').write_bytes(b'EDITED')
    (tree / 'chives.dat').write_bytes(velocity.slayer('SARC0001', b'ASAV' + b'x' * 400))
    (tree / 'chives.json').write_text(json.dumps({'original_image_size_bytes': 8192}), 'utf-8')
    z, out = zipped(tree, tmp / 'z.zip', img.name), tmp / 'out'
    calls = []

    def g_ok(zz, acc, to, on_status=None, abort=None, wait_out=True):
        calls.append('g'); Path(to).write_bytes(b'G' * 8192); return to

    def g_bad(*a, **k):
        calls.append('g'); raise garlic.GarlicRateLimited('rate limit exceeded', 60)

    def v_ok(zz, acc, to, on_status=None, folder=None, image=None, abort=None, end=None, on_step=None):
        calls.append('v'); Path(to).write_bytes(b'V' * 8192); return to

    def v_bad(*a, **k):
        calls.append('v'); raise velocity.VelocityFailed('Velocity could not do it: PS5 encrypt needs saved image geometry /data/velocity/work/api-129447/save')

    def go(g, v, key='stand-in key'):
        calls.clear(); app.G.encrypt, app.V.encrypt, app.G.key, smart.REST['until'] = g, v, key, 0
        app.CANCEL.clear(); out.unlink(missing_ok=True); app.JOB.update(stage='encrypting', svc=None)
        t0 = time.monotonic()
        try:
            r = Path(app.lock_save(z, '0123456789abcdef', out, tree, img)).read_bytes()[:1]
        except app.Fail as e:
            r = (e.code, e.detail)
        return r, list(calls), time.monotonic() - t0
    real_v, real_g = app.V.encrypt, app.G.encrypt
    r, c, s = go(g_ok, v_ok)
    check(r == b'G' and c == ['g'], 'L: a key is here: GarlicSaves locks it, Velocity is not asked', (r, c))
    r, c, s = go(g_bad, v_ok)
    check(r == b'V' and c[:2] == ['g', 'v'] and s < 3, 'L: "rate limit exceeded" at Prepare: Velocity locks it at once', (r, c, round(s, 1)))
    r, c, s = go(g_ok, v_ok, key='')
    check(r == b'V' and c == ['v'], 'L: no key: Velocity locks it', (r, c))
    t, smart.G_TRIES = smart.G_TRIES, 1

    def g_err(*a, **k):
        calls.append('g'); raise garlic.GarlicError('job failed')
    r, c, s = go(g_err, v_bad)
    smart.G_TRIES = t
    check(isinstance(r, tuple) and r[0] == 'lock_failed' and s < 4 and 'Velocity: its consoles could not do it' in r[1] and '/data/' not in r[1] and 'Error' not in r[1],
          'L: nobody can lock it: lock_failed in plain words, soon', (r, round(s, 1)))
    check(not list(tmp.glob('out*')), 'L: ... nothing half-made is left', list(tmp.glob('out*')))
    # a few saves GarlicSaves unlocked have no chives.dat (5 of 1,150 folders on the owner's PC): it locks them as always
    (tree / 'chives.dat').rename(tmp / 'kept.dat')
    (tree / 'chives.json').rename(tmp / 'kept.json')
    r, c, s = go(g_ok, v_ok)
    check(r == b'G' and c == ['g'], 'L: a save GarlicSaves unlocked without its two extra files: GarlicSaves locks it, as before 2.1.23', (r, c))
    r, c, s = go(g_ok, v_ok, key='')
    check(isinstance(r, tuple) and r[0] == 'lock_failed' and 'this PC is not logged in' in r[1] and not c and s < 3, 'L: ... with no login here: it says so at once', (r, c, round(s, 1)))
    (tree / velocity.SIDE_DIR).mkdir()
    r, c, s = go(g_ok, v_ok)
    check(isinstance(r, tuple) and r[0] == 'lock_failed' and not c, 'L: such a folder of Velocity\'s (nothing to lock it with): nothing is sent, it says what to do', (r, c))
    (tree / velocity.SIDE_DIR).rmdir()
    (tmp / 'kept.dat').rename(tree / 'chives.dat')
    (tmp / 'kept.json').rename(tree / 'chives.json')
    app.V.encrypt, app.G.encrypt = real_v, real_g

    # a real save: what Velocity gets of one GarlicSaves unlocked, and what GarlicSaves gets of one Velocity unlocked
    got = real_folders()
    try:
        import xboxsave
        keys = xboxsave.parse_keys((Path.home() / 'GTA6SaveEditor' / 'xbox' / 'keys.json').read_bytes())
    except (OSError, xboxsave.XboxSaveError):
        keys = None
    if not got or not keys:
        print('     L: no real save (or key list) on this PC: its checks are skipped')
        return
    app.V.asav_keys = lambda: keys
    for folder, image in got:
        inner = 'memory.dat' if folder.name == AUTO else folder.name.replace('sdimg_SAVEDATA', '')
        jsav, orig = (folder / inner).read_bytes(), image.read_bytes()
        work = tmp / 'real' / folder.name
        shutil.copytree(folder, work)
        edited = jsav.replace(b'"CodeSaveBlocks"', b'"CodeSaveBlocks"', 1)        # the same content: only the way through is tested here
        (work / inner).write_bytes(edited)
        zz, sent = zipped(work, tmp / (folder.name + '.zip'), folder.name), {}

        def job(op, name, data, options=None, on_status=None, timeout=0, abort=None, on_step=None, end=None):
            sent.update(op=op, data=data, options=options)
            return 'api-1', 't', {}
        real_job, real_out = app.V._job, app.V._output
        app.V._job, app.V._output = job, lambda *a, **k: orig[:4096] + bytes(64) + orig[4160:]
        try:
            app.V.encrypt(str(zz), '0123456789abcdef', str(tmp / 'locked'), folder=work, image=image)
        finally:
            app.V._job, app.V._output = real_job, real_out
        zf = zipfile.ZipFile(io.BytesIO(sent['data']))
        n = sorted(i.filename for i in zf.infolist())
        sealed = zf.read(inner)
        back, h = xboxsave.decode(sealed, keys)
        what = 'the Autosave' if folder.name == AUTO else 'a manual save'
        check(back == edited and zf.read('PS5IMAGE') == orig and zf.read('chives.json') == (folder / 'chives.json').read_bytes(),
              'L: %s GarlicSaves unlocked, for Velocity: sealed as the game does (opens to the very same save), with its image and geometry' % what)
        check(n == sorted([inner, 'PS5IMAGE', 'chives.json'] + ['sce_sys/' + p.name for p in (folder / 'sce_sys').iterdir()]), 'L: ... and nothing else goes into the save', n)
        check(len(sealed) == (2 * 1024 * 1024 if folder.name == AUTO else h.end), 'L: ... its file size as the game writes it (%d bytes)' % len(sealed), (len(sealed), h.end))
        # the other way: the same save as a worker of Velocity gives it back (the ASAV, its geometry file)
        v = tmp / 'fromv' / folder.name
        shutil.copytree(folder / 'sce_sys', v / 'sce_sys')
        (v / inner).write_bytes(xboxsave.unwrap_slayer((folder / 'chives.dat').read_bytes()))
        geo = json.loads((folder / 'chives.json').read_text('utf-8'))
        geo.update(encrypted_name='sdimg_velocity', sfo={'savedata_blocks': 64, 'system_blocks': 64})
        geo['ownership'].insert(0, {'path': 'vty.json', 'uid': 0, 'gid': 0, 'mode': 511})
        (v / velocity.SIDE_DIR).mkdir()
        (v / velocity.SIDE_DIR / 'vty.json').write_text(json.dumps(geo), 'utf-8')
        app.V._open_inner(v)
        same = {p.relative_to(folder).as_posix(): (v / p.relative_to(folder)).is_file() and (v / p.relative_to(folder)).read_bytes() == p.read_bytes()
                for p in folder.rglob('*') if p.is_file()}
        check(all(same.values()) and len(same) >= 5, 'L: %s Velocity unlocked is, file by file, what GarlicSaves gives: GarlicSaves can lock it' % what, same)


def finish(secs=20):
    end = time.monotonic() + secs
    while app.JOB['status'] == 'running' and time.monotonic() < end:
        time.sleep(0.02)
    return app.JOB['status'], (app.JOB.get('error') or {}).get('code')


def part_resume(tmp):
    files = images(tmp)
    normal = sorted(f.name for f in files if f.name != AUTO)
    acc = {'entryId': 109, 'owner': '1e3b5489', 'title': 'PPSA01547', 'name': 'Tester', 'saved': 1797800000, 'downloaded': True}
    app.export_saves = app.mark_took = lambda *a: None
    app.G.key, smart.REST['until'] = 'stand-in key', 0
    app.CANCEL.clear()
    w = World(tmp)

    def world(g='ok', v='ok'):
        w.g, w.v, w.bad = g, v, set()
        w.calls.clear()
        app.G.decrypt_many, app.V._decrypt_one = w.decrypt_many, w.decrypt_one
        shutil.rmtree(app.UNLOCKED, ignore_errors=True)
    t, smart.G_TRIES = smart.G_TRIES, 1
    app.STATE.update(session=None, slots=[], console=None)
    world(garlic.GarlicError('job failed'), velocity.VelocityFailed('Velocity could not do it: x'))
    app.start_job('download', lambda: app.load_account(tmp, acc))
    r = finish()
    wait = app.STATE['unlockWait']
    check(r == ('error', 'unlock_failed') and wait and wait['count'] == 6 and 'plain' not in wait and app._unlock_mark(tmp)['state'] == 'failed',
          'R: nobody could unlock the download: unlock_failed, and the page knows the saves are here', (r, wait))
    detail = (app.JOB.get('error') or {}).get('detail', '')
    check('Velocity: its consoles could not do it' in detail and 'Error' not in detail, 'R: ... in plain words', detail)

    # the program starts again: never by itself after a failure (a user could not leave "Decrypting your save")
    def restart(state=None, tries=0):
        app.STATE.update(session=None, slots=[], unlockWait=None)
        f = tmp / 'unlock.json'
        f.unlink(missing_ok=True) if state is None else f.write_text(json.dumps({'state': state, 'tries': tries}), 'utf-8')
        n = app.JOB['id']
        with app.LOCK:
            app.RESTORE['gen'] += 1
            ticket = {'gen': app.RESTORE['gen'], 'job': n, 'hostId': None, 'sess': tmp}
        app._restore_install(ticket, {'sess': tmp, 'accounts': [acc], 'resume': acc})
        started = app.JOB['id'] != n
        end = finish()
        return started, end, bool(app.STATE['unlockWait'])
    world()
    check(restart('failed', 1) == (False, ('error', 'unlock_failed'), True), 'R: after a failure the next start does not begin again: the page asks')
    check(restart('cancelled', 1)[::2] == (False, True), 'R: after a Cancel neither')
    check(restart('running', 2)[::2] == (False, True), 'R: cut off twice (closed, crashed): it asks too: no loop')
    a = restart('running', 1)
    check(a == (True, ('done', None), False) and names(app.STATE['slots']) == sorted(normal + [AUTO]), 'R: cut off once: it goes on by itself, as before', a)
    check(not (tmp / 'unlock.json').exists(), 'R: ... and is done with it')

    # Unlock again: no PS5
    restart('failed', 1)
    app.unlock_again()
    r = finish()
    check(r == ('done', None) and len(app.STATE['slots']) == 6 and app.STATE['unlockWait'] is None, 'R: Unlock now unlocks what is on this PC: the PS5 is not needed', r)
    restart('failed', 1)
    app.JOB['error'] = {'code': 'unlock_failed', 'detail': ''}
    app.key_arrived()
    check(finish() == ('done', None) and len(app.STATE['slots']) == 6, 'R: a GarlicSaves key arrives: the saves that waited are unlocked by themselves')

    # one save missing: later, without touching the others
    w.bad = {normal[2]}
    shutil.rmtree(app.UNLOCKED, ignore_errors=True)
    app.start_job('download', lambda: app.load_account(tmp, acc))
    r = finish()
    nu = app.STATE['notUnlocked']
    check(r == ('done', None) and nu and nu['files'] == [normal[2]] and len(app.STATE['slots']) == 5, 'R: one save did not come back: the others open, that one is named', (r, nu))
    app.STATE['slots'][0]['modified'] = True
    w.bad = set()
    app.unlock_again()
    r = finish()
    check(r == ('done', None) and len(app.STATE['slots']) == 6 and app.STATE['notUnlocked'] is None and app.STATE['slots'][0]['modified'], 'R: ... Try again brings only that one; an edit made meanwhile stays', r)
    w.g = w.v = 'slow'
    shutil.rmtree(app.UNLOCKED, ignore_errors=True)
    app.start_job('download', lambda: app.load_account(tmp, acc))
    time.sleep(0.4)
    app.CANCEL.set()
    r = finish()
    check(r == ('cancelled', None) and app.JOB['error'] is None and app.STATE['unlockWait'] and app._unlock_mark(tmp)['state'] == 'cancelled', 'R: Cancel: no error page, the saves wait on this PC', r)
    app.CANCEL.clear()
    smart.G_TRIES = t
    app.STATE.update(session=None, slots=[], unlockWait=None, notUnlocked=None)
    app.UNLOCK_WAIT.update(sess=None, acc=None)
    try:
        app.unlock_again(); code = None
    except app.Fail as e:
        code = e.code
    check(code == 'no_session', 'R: nothing waits: Unlock now is refused')


def part_login(tmp):
    app.LOGIN_EVERY = 0.01
    app.G.key = ''
    app.UNLOCK_WAIT.update(sess=None, acc=None)
    code = {'device_code': 'd1', 'user_code': 'AAAA-1111', 'expires_in': 600, 'interval': 0}
    saved = []
    real = app._garlic_post, app._save_key

    def go(answers, expires=600):
        saved.clear()
        asked, it = [], iter(answers)

        def post(path, body):
            asked.append(path.rsplit('/', 1)[1])
            a = next(it)
            if isinstance(a, Exception):
                raise a
            return a
        app._garlic_post = post
        app._save_key = lambda r, run=None: saved.append(r['worker_key']) or True
        app.LOGIN_RUN['n'] += 1
        app.LOGIN.update(status='pending', code='AAAA-1111', error=None)
        app._login_poll(app.LOGIN_RUN['n'], dict(code, expires_in=expires))
        return asked
    pend, ok = (202, {'status': 'authorization_pending'}), (200, {'status': 'authorized', 'worker_key': 'k-1', 'installation_id': 'i'})
    go([pend, (504, {'error': 'timeout'}), (200, {'error': 'timeout'}), (0, {}), OSError('no network'), (502, {'error': 'GarlicSaves answered HTTP 502'}), (429, {}), pend, ok])
    check(saved == ['k-1'] and app.LOGIN['status'] == 'pending', 'K: "timeout", a server error, no network for a moment: the login goes on and gets the key', (saved, app.LOGIN['error']))
    new = (200, {'device_code': 'd2', 'user_code': 'BBBB-2222', 'verification_uri_complete': 'https://garlicsaves.com/device?c=BBBB', 'expires_in': 600})
    seen = []
    real_log = app.log
    app.log = lambda m: (seen.append(app.LOGIN['code']), real_log(m))
    asked = go([(400, {'error': 'expired_token'}), (400, {'error': 'expired_token'}), new, pend, ok])
    app.log = real_log
    check(saved == ['k-1'] and 'BBBB-2222' in seen and asked.count('code') == 1, 'K: a code that ran out is replaced by a new one by itself, and that one works', (asked, seen))
    go([pend, (403, {'error': 'access_denied'})])
    check(not saved and app.LOGIN['status'] == 'error' and 'not approved' in app.LOGIN['error'], 'K: a No in the browser ends it, in plain words', app.LOGIN['error'])
    go([(400, {'error': 'expired_token'})] * 2 + [(500, {})])
    check(app.LOGIN['status'] == 'error' and 'ran out' in app.LOGIN['error'], 'K: no new code to be had: it says so', app.LOGIN['error'])
    n = app.LOGIN_RUN['n']
    app._garlic_post = lambda *a: (202, {})
    th = threading.Thread(target=app._login_poll, args=(n + 1, dict(code)), daemon=True)
    app.LOGIN_RUN['n'] = n + 1
    th.start(); time.sleep(0.1); app.LOGIN_RUN['n'] += 1; th.join(2)
    check(not th.is_alive(), 'K: Keep my old key (or a newer login) ends the wait')
    app._garlic_post, app._save_key = real
    app.LOGIN.update(status=None, code=None, error=None)

    keep = app.DATA, app.G.key, dict(app.CFG), app.JOB['status']
    try:                                            # the real _save_key, in a data folder of its own
        app.DATA = tmp / 'key-data'

        def saving(svc, running=True):
            app.G.key = 'the old key'
            app.KEY_BAD['smart'] = time.monotonic()
            app.JOB.update(status='running' if running else 'idle', svc=svc)
            app.LOGIN_RUN['n'] += 1
            app.LOGIN.update(status='pending', approved=False)
            th = threading.Thread(target=app._save_key, args=({'worker_key': 'the new key'}, app.LOGIN_RUN['n']), daemon=True)
            th.start(); th.join(0.4)
            return th
        for state in ('refused', 'daily', 'limit', 'closed', 'failed'):
            th = saving({'garlic': {'state': state}, 'velocity': {'state': 'run'}})
            if th.is_alive() or app.G.key != 'the new key' or app.KEY_BAD['smart']:
                break
        check(not th.is_alive() and app.G.key == 'the new key' and not app.KEY_BAD['smart'] and app.LOGIN['status'] == 'done', 'K: GarlicSaves does nothing for the running task (key refused, free jobs used, a pause): the new key is used at once', state)
        th = saving({'garlic': {'state': 'run'}, 'velocity': None})
        held = th.is_alive() and app.G.key == 'the old key' and app.LOGIN['approved']
        app.JOB.update(status='idle', svc=None); th.join(2)
        check(held and not th.is_alive() and app.G.key == 'the new key', 'K: GarlicSaves works on the task: the key it started with stays until the end, then the new one', held)
        th = saving(None)
        held = th.is_alive()
        app.JOB.update(status='idle'); th.join(2)
        check(held and app.G.key == 'the new key', 'K: any other task keeps its key as before', held)
        smart.REST.update(key='the old key', kind='daily', until=time.monotonic() + 3600)
        before = app.public_state()['garlic'].get('trouble')
        saving(None, running=False)
        check(before == 'daily' and app.public_state()['garlic'].get('trouble') is None and smart.services(app)[0] == 'garlic', 'K: the free jobs of the old key were used: a new key is used first again, and the page says nothing is wrong', before)

        class Silent:                                   # the page's state is made without a look at GarlicSaves' client
            key = 'k'

            def __getattr__(self, k):
                raise AssertionError('GarlicSaves reached (%s)' % k)
        real_g, app.G = app.G, Silent()
        app.SERVICES.update(garlic=(time.monotonic(), {'workers': 30, 'waiting': 5, 'closed': False, 'reopen': None}), velocity=(time.monotonic() - 1000, {'queued': 1, 'claimed': 1}))
        try:
            st = app.public_state()
        except AssertionError as e:
            st = {'services': str(e)}
        finally:
            app.G = real_g
            app.SERVICES.update(garlic=None, velocity=None)
        check(st['services'] == {'garlic': {'workers': 30, 'waiting': 5, 'closed': False, 'reopen': None}, 'velocity': None}, 'K: the page gets what was last read about both services, old news not; nothing is asked for it', st['services'])
    finally:
        app.JOB.update(status=keep[3], svc=None)
        app.DATA, app.G.key = keep[0], keep[1]
        app.CFG.clear(); app.CFG.update(keep[2])
        app.KEY_BAD.update(smart=False, job=None)
        app.LOGIN.update(status=None, code=None, error=None, approved=False, replaced=None)


def part_errors(tmp):
    app.CANCEL.clear()
    app.KEY_BAD.update(job=None, smart=False)

    def ends(stage, exc):
        def fn():
            app.stage(stage)
            raise exc
        app.start_job('patch', fn)
        finish()
        return app.JOB['error'] or {}
    e = ends('encrypting', velocity.VelocityError('Velocity could not do it: PS5 encrypt needs saved image geometry /data/velocity/work/api-129447/save'))
    check(e.get('code') == 'lock_failed' and 'Error(' not in e['detail'] and '/data/' not in e['detail'], 'E: the error of the user\'s picture: lock_failed and plain words, no program text', e)
    e = ends('decrypting', garlic.GarlicError('network: (28) Operation timed out'))
    check(e.get('code') == 'unlock_failed' and e['detail'] == 'GarlicSaves: no answer (internet, VPN or its server).', 'E: an unlock without an answer: unlock_failed, plain words', e)
    e = ends('encrypting', garlic.GarlicRateLimited('limit of 50 jobs per day reached'))
    check(e.get('code') == 'garlic_busy' and '50 a day' in e['detail'], 'E: the free jobs of today are used: it says so (not "rate limit exceeded")', e)
    e = ends('encrypting', ValueError('x'))
    check(e.get('code') == 'internal', 'E: any other failure as before', e)

    # the PS5 transfer key: both at once when the first one is slow
    app.VELOCITY_FILE.unlink(missing_ok=True)
    app.KEYSRC['bad'] = {}
    app.G.key, app.KEYSRC_HEDGE = 'stand-in key', 0.3
    let_go = []

    def v_slow(c, s, timeout=None, abort=None):
        while not abort():
            time.sleep(0.01)
        let_go.append('v'); raise velocity.VelocityCancelled('x')
    real = app.V.derive, app.G.derive
    app.V.derive, app.G.derive = v_slow, lambda c, s, timeout=None, abort=None: b'g' * 40
    t0 = time.monotonic()
    k = app._KeySource().derive('00' * 16, '11' * 16)
    secs = time.monotonic() - t0
    time.sleep(0.1)
    check(k == b'g' * 40 and 0.2 < secs < 2 and let_go == ['v'], 'E: no transfer key from Velocity yet: GarlicSaves is asked too, the first key is used, the other one stops', (round(secs, 2), let_go))
    check('velocity' not in app._ks_bad(), 'E: ... being slower is no failure to remember')

    def gone(c, s, timeout=None, abort=None):
        time.sleep(0.05); raise velocity.VelocityError('nobody waits')
    app.V.derive = gone
    try:
        app._KeySource().derive('00' * 16, '11' * 16, abort=lambda: True)
    except Exception:
        pass
    check('velocity' not in app._ks_bad(), 'E: the PS5 hung up: that is no service\'s failure, nothing is remembered')
    app.V.derive, app.G.derive = real

    # the page's network check heals itself
    n = []
    app.service_reachable = lambda: (n.append(1), len(n) >= 3)[1]
    app.xbox_keys = lambda: object()
    app.NET_AGAIN = 0.05
    app.STATE['network'] = None
    threading.Thread(target=app.network_watch, daemon=True).start()
    time.sleep(0.09)
    first = dict(app.STATE['network'] or {})
    time.sleep(0.4)
    check(first.get('ok') is False and app.STATE['network']['ok'] is True and len(n) == 3, 'E: no internet at the start: asked again until it is there, then the page is free; then no more questions', (first, app.STATE['network'], len(n)))


# ================= W  both real clients (curl to GarlicSaves, urllib to Velocity) against two small servers on this PC =================
class GarlicApi:
    """A stand-in of garlicsaves.com: jobs, their status, results. mode: ok | rate | closed | daily | key | fail | stuck."""
    def __init__(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import re
        self.mode, self.jobs, self.made, self.keys = 'ok', {}, [], []
        api = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj=None, raw=None, head=()):
                data = raw if raw is not None else json.dumps(obj).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/zip' if raw is not None else 'application/json')
                self.send_header('Content-Length', str(len(data)))
                for k, v in head:
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path == '/api/v1/stats':
                    return self._send(200, {'workers_online': 35, 'free_queued': 279 if api.mode == 'closed' else 12, 'free_queue_closed': api.mode == 'closed', 'free_queue_reopen_in': 0})
                if self.path == '/api/v1/account':
                    return self._send(200, {'username': 'x', 'supporter': False})
                m = re.match(r'/api/v1/jobs/([0-9a-f-]+)(/result)?$', self.path)
                j = api.jobs.get(m.group(1)) if m else None
                if not j:
                    return self._send(404, {'error': 'Job not found'})
                if m.group(2):
                    return self._send(200, raw=j['out'])
                j['polls'] += 1
                if api.mode == 'stuck':
                    return self._send(200, {'status': 'running', 'logs': [{'msg': 'Downloading files...'}]})
                if api.mode == 'fail':
                    return self._send(200, {'status': 'failed', 'error': 'worker error', 'logs': []})
                if j['polls'] == 1:
                    return self._send(200, {'status': 'queued', 'queue_position': 2, 'queue_total': 9, 'logs': []})
                return self._send(200, {'status': 'done', 'logs': [{'msg': 'Decrypting %s (1/1)...' % j['names'][0]}]})

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                api.keys.append(self.headers.get('X-Worker-Key'))
                no = {'rate': (429, 'rate limit exceeded', '5'), 'closed': (429, 'GarlicSaves has closed its free queue until it is shorter', '20'),
                      'daily': (429, '50 jobs per day limit reached', '3600'), 'key': (401, 'Invalid API key', None)}.get(api.mode)
                if no:
                    return self._send(no[0], {'error': no[1]}, head=[('Retry-After', no[2])] if no[2] else ())
                sep = b'--' + self.headers['Content-Type'].split('boundary=')[1].encode()
                op, files = '', []
                for part in body.split(sep)[1:-1]:
                    top, data = part.strip(b'\r\n').split(b'\r\n\r\n', 1) if b'\r\n\r\n' in part else (part, b'')
                    fn = re.search(rb'filename="?([^";\r\n]+)', top)
                    if fn:
                        files.append((fn.group(1).decode(), data))
                    elif b'name="operation"' in top:
                        op = data.decode().strip()
                jid = '%08x-0000-4000-8000-000000000000' % (len(api.jobs) + 1)
                api.jobs[jid] = {'polls': 0, 'names': [n for n, _ in files], 'out': api.result(op, files)}
                api.made.append((op, len(files)))
                return self._send(200, {'job_id': jid, 'job_token': 't'})
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.base = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def result(self, op, files):
        import test_velocity as TV
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z:
            if op == 'decrypt':                                     # one folder per save, as GarlicSaves' worker makes it
                for name, image in files:
                    inner = zipfile.ZipFile(io.BytesIO(TV.tree_zip(image)))
                    for n in ('sce_sys/param.sfo', 'sce_sys/keystone', 'SARC0006', 'chives.json'):
                        z.writestr(name + '/' + n, inner.read(n))
                    z.writestr(name + '/chives.dat', velocity.slayer('SARC0006', b'ASAV' + b'x' * 400))
            else:
                z.writestr('sdimg_result', b'GARL' + b'\0' * 0x2000)
        return b.getvalue()


def part_wire(tmp):
    import test_velocity as TV
    ga, va = GarlicApi(), TV.Api()
    keep = app.G.server, app.V.base, app.G.key, app.V.key_log
    app.G.server, app.V.base = ga.base, va.base
    app.V.key_log = app.V.unlock_log = app.G.unlock_log = lambda m: None
    app.VELOCITY_FILE.write_text('{"mode": "auto"}', 'utf-8')
    for obj, names_ in ((app.G, ('decrypt_many', 'encrypt')), (app.V, ('_decrypt_one', 'encrypt')), (app.G, ('stats', 'priority'))):      # the stand-ins of the parts before go: the real clients
        for n in names_:
            obj.__dict__.pop(n, None)
    real_nap, real_read = app.G._nap, app.read_slot
    app.read_slot = lambda name, top, standalone=False: {'file': name, 'dir': str(top), 'locked': not (Path(top) / 'sce_sys' / 'param.sfo').is_file()}
    sess = [0]

    took = []

    def way(mode, key='stand-in key', v_closed=False, v_down=False):
        """A download (3 saves) and a Prepare of the first one, start to end -> ({name: files}, seconds, locked by, texts)."""
        sess[0] += 1
        d = tmp / ('w%d' % sess[0])
        (d / 'orig').mkdir(parents=True)
        (d / 'enc').mkdir()
        files = [d / 'orig' / ('sdimg_SAVEDATASARC%04d' % i) for i in range(3)]
        for p in files:
            p.write_bytes(b'ENC' + os.urandom(6000))
        ga.mode, va.closed = mode, v_closed
        app.V.base = 'http://127.0.0.1:9' if v_down else va.base
        app.G.key = key
        app.G.refused_until = app.G.rate_limited_at = smart.REST['until'] = 0
        app.G._last_job = app.G._stats = app.G._prio = None
        app.V.saves_closed, app.V._probe = False, None
        app.KEY_BAD.update(smart=False, job=None)
        app.CANCEL.clear()
        shutil.rmtree(app.UNLOCKED, ignore_errors=True)
        app.UNLOCKED.mkdir(parents=True, exist_ok=True)
        app.JOB.update(id=(app.JOB.get('id') or 0) + 1, status='running', stage='decrypting', log=[], svc=None, progress=None)
        ga.made.clear()
        n, t0, who = len(va.bodies), time.monotonic(), None
        try:
            got = app.unlock_slots(d, files)
        except app.Fail as e:
            got = e.code
        t1 = time.monotonic() - t0
        have = {p.name: sorted(x.relative_to(p).as_posix() for x in p.rglob('*') if x.is_file() and velocity.SIDE_DIR not in x.parts) for p in (d / 'dec').iterdir()} if (d / 'dec').is_dir() else {}
        left = [p.name for p in (d / 'dec').glob('.work')] if (d / 'dec').is_dir() else []
        if isinstance(got, list) and got:
            top = Path(got[0]['dir'])
            z = d / 'p.zip'
            with zipfile.ZipFile(z, 'w') as zf:
                for p in sorted(top.rglob('*')):
                    if p.is_file() and velocity.SIDE_DIR not in p.parts:
                        zf.write(p, got[0]['file'] + '/' + p.relative_to(top).as_posix())
            app.JOB.update(stage='encrypting', svc=None, progress=None)
            try:
                who = {b'GARL': 'garlic', b'ASAV': 'velocity'}.get(Path(app.lock_save(z, '0123456789abcdef', d / 'enc' / got[0]['file'], top)).read_bytes()[:4])
            except app.Fail as e:
                who = (e.code, e.detail)
        app.JOB.update(status='idle', stage=None, svc=None)
        took.append('%s%s%s %.0f s' % (mode, ' no key' * (not key), ' velocity off' * (v_closed or v_down), time.monotonic() - t0))
        return have, round(t1, 1), who, list(ga.made), len(va.bodies) - n, left
    want = ['SARC0006', 'chives.dat', 'chives.json', 'sce_sys/keystone', 'sce_sys/param.sfo']
    v_want = [x for x in want if x != 'chives.dat']                  # the stand-in's save is no real ASAV: no container to keep
    names3 = ['sdimg_SAVEDATASARC%04d' % i for i in range(3)]
    app.G._nap = lambda s, abort=None: real_nap(min(s, 0.3), abort)
    limits, smart.G_LIMITS = smart.G_LIMITS, 2
    try:
        have, secs, who, made, v, left = way('ok')
        check(sorted(have) == names3 and all(x == want for x in have.values()) and who == 'garlic' and made == [('decrypt', 3), ('encrypt', 1)] and v == 0 and not left,
              'W: a good key: GarlicSaves unlocks the 3 saves in one job and locks one; Velocity is not asked', (secs, who, made, v, left))
        for mode, text in (('rate', '"rate limit exceeded"'), ('closed', 'its free queue is full'), ('daily', 'its 50 free jobs of today are used'), ('key', 'it refuses the key'), ('fail', 'its console fails every time')):
            have, secs, who, made, v, left = way(mode)
            check(sorted(have) == names3 and all(x in (want, v_want) for x in have.values()) and who == 'velocity' and v == 4 and secs < 15 and not left
                  and not (mode == 'closed' and made),
                  'W: GarlicSaves, %s: Velocity unlocks the 3 saves and locks one, nothing is asked of the user' % text, (secs, who, made, v, left, {k: x for k, x in have.items() if x not in (want, v_want)}))
        ga_base, app.G.server = app.G.server, 'http://127.0.0.1:9'
        have, secs, who, made, v, left = way('ok')
        app.G.server = ga_base
        check(sorted(have) == names3 and who == 'velocity' and secs < 8, 'W: GarlicSaves\' server is gone: Velocity starts at once and does it all', (secs, who))
        have, secs, who, made, v, left = way('ok', v_closed=True)
        check(sorted(have) == names3 and who == 'garlic' and v == 0, 'W: Velocity takes no saves: GarlicSaves does it all', (secs, who))
        va.full, pause, velocity.FULL_PAUSE = 3, velocity.FULL_PAUSE, (0.3,)
        have, secs, who, made, v, left = way('ok', key='')
        velocity.FULL_PAUSE = pause
        check(sorted(have) == names3 and who == 'velocity' and va.full == 0 and v == 7 and not left, 'W: "artifact store full" three times (Velocity, live on 2026-12-21): sent again after a pause, every save opens, nothing is asked of the user', (secs, who, v, left))
        have, secs, who, made, v, left = way('ok', key='')
        check(sorted(have) == names3 and who == 'velocity' and not made and v == 4, 'W: no login on this PC: Velocity does it all, GarlicSaves gets nothing', (secs, who, made, v))
        have, secs, who, made, v, left = way('rate', v_down=True)
        check(have == {} and secs < 40 and 'GarlicSaves' in app.LAST_UNLOCK['why'] and 'Velocity: no answer' in app.LAST_UNLOCK['why'] and not left, 'W: both cannot: it ends soon, says why, and leaves nothing half-made', (secs, who, app.LAST_UNLOCK['why']))
    finally:
        app.G._nap, app.read_slot, smart.G_LIMITS = real_nap, real_read, limits
        app.G.server, app.V.base, app.G.key, app.V.key_log = keep
        smart.REST['until'] = 0
        print('     (unlock and lock took: %s)' % ', '.join(took))
        ga.srv.shutdown()
        va.srv.shutdown()


if __name__ == '__main__':
    code = main()
    sys.stdout.flush()
    os._exit(code)

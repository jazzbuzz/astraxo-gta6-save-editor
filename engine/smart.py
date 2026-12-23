# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.23 The smart connection: GarlicSaves and Velocity do one save task together (unlock, lock).

The owner, 2026-12-21: "fix the garlic and velocity properly ... Let it be very smart. If any error happens, it will fix
itself. Don't let it go in a loop or get stuck." What that morning showed (public health pages, his own logs, their GitHub):
  GarlicSaves  about 30 consoles online, 2 - 14 s for all saves of a download in one job; needs a free account's key, 50 jobs
               a day for a free account, and its free queue closes for a while when 200 jobs wait;
  Velocity     no account; 1 or 2 consoles for 35 - 50 waiting jobs, about a minute per job, 4 of 10 jobs failed (often one
               console only: the next one does it).
So the service that is likely the fastest starts, and the other one joins as soon as the first has any trouble or is slow;
the first good result counts and the other is stopped. Both give the same files (velocity.twin, lock_kit), so either one
locks a save the other one unlocked. A key that arrives in the middle (the user logs in to GarlicSaves while he waits) is
used at once. Every wait has an end: the task's budget, or earlier when nothing can bring a result any more.

Here is only the race; app.py (A) gives the services, the log and the page's state. Which services take part: services()."""
import os
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import garlic
import velocity

MODES = ('auto', 'velocity', 'garlic')      # velocity.json "mode": both, or one of them only
UNLOCK_BUDGET = 15 * 60                     # s: an unlock never takes longer; what came back by then is used
LOCK_BUDGET = 8 * 60
WAIT_MAX = 45 * 60                          # s: while a service has the job in its line, or has no room yet, the task goes on this long
JOIN_AFTER = {'unlock': 120, 'lock': 75}    # s after GarlicSaves has the files (its usual 2 - 14 s long gone, its line too): Velocity joins
SHORT_REST = 60                             # s: a pause GarlicSaves asks for, not longer than this, is waited out once before Velocity is asked
LINE_EVERY = 10                             # s between two looks at GarlicSaves' closed free line (its public page)
LINE_LOOKS = 4                              # still closed at this look (30 s): Velocity joins
SEND_AFTER = 45                             # s: GarlicSaves does not even have the files yet and this PC sends nothing (it is stuck): Velocity joins
SEND_MAX = 8 * 60                           # s: the same while this PC still sends: a slow line; a second service would only make it slower
LOOK_OUT = 5                                # s between two looks at what this PC sends (Both.look_out)
SEND_RATE = 20 << 10                        # bytes a second this PC sends at least while an upload moves
KEEP_ON = 6 * 60                            # s left at least while files are still on their way: a slow line never uses up the task's time
QUIET = 150                                 # s with nothing new, some saves unlocked and only Velocity working: go on with those
V_AT_ONCE = 6                               # saves at Velocity at the same time (few consoles, many users)
V_FIRST = 3                                 # Velocity opens the newest saves first; the others when the user asks for them (its store was
                                            # full on 2026-12-21: every download sent it all 8 - 10 saves, and one of them is edited)
G_TRIES = 3                                 # GarlicSaves jobs that failed (not refused) before it is left out
G_LIMITS = 6                                # refusals in one task (its limits, its full free queue), each waited out, before it is left out
V_PAUSE = (20, 40)                          # s: what no Velocity console could do is tried again after these pauses, then no more
LIMIT_WAIT = 45                             # s: GarlicSaves refused a job and did not say for how long
KEY_AGAIN = 30 * 60                         # s: a key GarlicSaves refused is tried again after this (its server may have been wrong)
AUTOSAVE = 'sdimg_sce_sdmemory'
# how far a save is at each step (the % ring moves with every step, it never sits at 0)
V_PART = {'full': (0.02, 0.02), 'send': (0.02, 0.25), 'queue': (0.30, 0.30), 'work': (0.65, 0.65), 'get': (0.85, 0.85)}
G_PART = {'send': 0.10, 'queued': 0.20, 'start': 0.35, 'fetch': 0.45, 'work': 0.55, 'return': 0.85, 'backup': 0.45, 'result': 0.92}


REFUSED = 'GarlicSaves: it refused this PC\'s key (log in to GarlicSaves again)'
# GarlicSaves told this key to stay away until then (time.monotonic()), and why ('daily' | 'closed' | 'rate'); a new key forgets it
REST = {'key': None, 'kind': 'rate', 'until': 0.0}


def bytes_sent():
    """What this PC has sent over its network so far (all programs), or None when it cannot be known."""
    try:
        import psutil
        return psutil.net_io_counters().bytes_sent
    except Exception:                               # noqa: BLE001 - no psutil, or a system without the counters
        return None


def garlic_words(e):
    """Why GarlicSaves did not do it, in plain words (never its own raw text, a key or a job id)."""
    if isinstance(e, garlic.GarlicNoKey):
        return 'GarlicSaves: this PC is not logged in'
    if isinstance(e, garlic.GarlicRateLimited):
        return {'daily': 'GarlicSaves: your free jobs of today are used (50 a day)',
                'closed': 'GarlicSaves: its free queue is full right now'}.get(e.kind, 'GarlicSaves: too many requests in one minute')
    s = str(e).lower()
    if isinstance(e, (OSError, subprocess.SubprocessError)) or s.startswith('network: '):
        return 'GarlicSaves: no answer (internet, VPN or its server)'
    if 'timed out' in s or 'no usable answer' in s:
        return 'GarlicSaves: it took too long'
    return 'GarlicSaves: its console could not do it'


def key_bad(A):
    """GarlicSaves refused this PC's key a short while ago (KEY_BAD['smart']: when, 0 or False: it did not). A new key, or a
    job it did, forgets it; after KEY_AGAIN the same key gets another chance by itself."""
    t = A.KEY_BAD.get('smart')
    return bool(t) and time.monotonic() - t < KEY_AGAIN


def trouble(A):
    """state.garlic.trouble, what is wrong with this PC's GarlicSaves key: 'refused', 'daily' (its free jobs of today are used)
    or None. From what the last tasks were told; GarlicSaves is not asked."""
    return 'refused' if key_bad(A) else 'daily' if REST['kind'] == 'daily' and REST['until'] > time.monotonic() else None


def velocity_words(e):
    if isinstance(e, velocity.VelocityClosed):
        return 'Velocity: it takes no saves from apps right now'
    if isinstance(e, velocity.VelocityBusy):
        return 'Velocity: it is full right now (many users)'
    s = str(e)
    low = s.lower()
    if 'could not be reached' in low:
        return 'Velocity: no answer (internet, VPN or its server)'
    if 'in time' in low:
        return 'Velocity: no free console in time'
    if velocity.NOT_WRITTEN in s:
        return 'Velocity: %s (is the disk full, or does an antivirus hold them?)' % velocity.NOT_WRITTEN
    if 'key list' in low:
        return 'Velocity: this PC could not get the list it needs to open the save (GitHub blocked?)'
    if s == velocity.RELOCK:
        return 'Velocity: the original save file is not on this PC'
    return 'Velocity: its consoles could not do it'


class Both:
    """One task at both services. The contenders (threads) ask stop() between their steps, say trouble() when the other one
    should start now, and wake the loop with news(). run() is the only one that waits, and it always ends."""

    def __init__(self, A, op, total, budget, done=0):
        self.A, self.op, self.total = A, op, total
        self.over, self.wake, self.join = threading.Event(), threading.Event(), threading.Event()
        self.lock = threading.RLock()
        self.t0 = self.news_at = time.monotonic()
        self.end = self.t0 + budget
        self.said, self.sent_at, self.done, self.parts, self.top, self.refusals = {}, None, done, {}, 0.0, 0
        self.out, self.out_at = bytes_sent(), self.t0
        self.send_t0 = self.moving_at = self.t0
        self.where = None                           # where GarlicSaves' job was at the last look (at_garlic)
        self.sending()
        self.page = {'op': op, 'since': round(time.time(), 1), 'done': done, 'total': total, 'garlic': None, 'velocity': None}

    # ---- for the contenders
    def stop(self):
        return self.over.is_set() or self.A.CANCEL.is_set()

    def nap(self, seconds, unless=None):
        """Wait up to `seconds`; earlier when the task is over or unless() says so. False once the task is over."""
        end = time.monotonic() + seconds
        while time.monotonic() < end and not self.stop() and not (unless and unless()):
            self.over.wait(min(0.25, max(0.01, end - time.monotonic())))
        return not self.stop()

    def news(self):
        self.news_at = time.monotonic()
        self.wake.set()

    def sending(self):
        """GarlicSaves gets a new job: its files go out from now on. When this PC cannot say what it sends, 150 s are waited."""
        self.sent_at, self.send_t0 = None, time.monotonic()
        self.moving_at = self.send_t0 + (0 if self.out is not None else 150 - SEND_AFTER)

    def moved(self):
        """Files are on their way right now: that is news, and the task's time does not run out while they are."""
        self.news_at = self.moving_at = time.monotonic()
        self.end = max(self.end, self.moving_at + KEEP_ON)

    def keep_on(self):
        """The task waits in a line (a full service, a long queue): no failure, so it goes on, WAIT_MAX in all. The page says
        what it waits for, with Cancel."""
        self.end = max(self.end, min(self.t0 + WAIT_MAX, time.monotonic() + KEEP_ON))

    def in_line(self):
        v, g = self.page.get('velocity') or {}, self.page.get('garlic') or {}
        return (v.get('state') == 'full' or v.get('state') == 'run' and v.get('step') == 'queue' or g.get('state') in ('closed', 'limit')
                or g.get('state') == 'run' and (self.A.JOB.get('garlicJob') or {}).get('step') == 'queued')

    def at_garlic(self):
        """GarlicSaves' job moves (its place in the line, its step, its next save): then it is not slow, however long the line."""
        j = self.A.JOB.get('garlicJob') or {}
        where = (j.get('step'), j.get('pos'), j.get('n'))
        if where != self.where:
            self.where = where
            if self.sent_at is not None:
                self.sent_at = time.monotonic()

    def plan(self, total):
        """How many saves this task brings (the page's "2 / 3 saves")."""
        with self.lock:
            self.total = self.page['total'] = max(total, self.done)
        self._publish()

    def look_out(self):
        """Every few seconds: does this PC send? GarlicSaves' upload (curl) says nothing about how far it is."""
        now = time.monotonic()
        if now - self.out_at < LOOK_OUT:
            return
        b, was, secs = bytes_sent(), self.out, now - self.out_at
        self.out, self.out_at = b, now
        if b is not None and was is not None and b - was >= SEND_RATE * secs:
            self.moved()

    def trouble(self, who, words):
        """`who` failed, or cannot now: the other one starts at once."""
        with self.lock:
            self.said[who] = words
        self.A.log(words)
        self.join.set()
        self.wake.set()

    def show(self, who, **kw):
        """What the page says about a service: state, and the numbers that go with it."""
        with self.lock:
            now = dict(self.page.get(who) or {})
            if kw.get('state') not in (None, now.get('state')):
                now = {}
            now.update(kw)
            if now != self.page.get(who):
                self.page[who] = now
                self._publish()

    def _publish(self):
        with self.A.LOCK:
            if not self.over.is_set():
                self.A.JOB['svc'] = {k: dict(v) if isinstance(v, dict) else v for k, v in self.page.items()}

    def part(self, name, share):
        """How far one save is (0 - 1): the % ring."""
        with self.lock:
            self.parts[name] = max(self.parts.get(name, 0.0), share)
        self._ring()

    def _ring(self):
        with self.lock:
            open_ = sorted((v for v in self.parts.values()), reverse=True)[:max(0, self.total - self.done)]
            pct = 100.0 * (self.done + sum(open_)) / max(1, self.total)
            self.top = max(self.top, min(99.0 if self.done < self.total else 100.0, pct))      # it never goes back
            n, pct = self.done, round(self.top, 1)
        with self.A.LOCK:
            if not self.over.is_set():
                self.A.JOB['progress'] = {'done': n, 'total': self.total, 'percent': pct}

    def one_done(self, name):
        with self.lock:
            self.done += 1
            self.parts.pop(name, None)
            self.page['done'] = self.done
        self._publish()
        self._ring()
        self.news()

    # ---- GarlicSaves refused, or has no key
    def rest(self, key):
        """(seconds, kind) GarlicSaves told this key to stay away, from an earlier task: it is not asked before that."""
        left = REST['until'] - time.monotonic()
        return (left, REST['kind']) if left > 0 and REST['key'] == key else (0, None)

    def garlic_waits(self):
        """GarlicSaves cannot take a job now: no key, a refused one, or it wants to be left alone. Its side then starts with
        the task all the same: it says so on the page, and works the moment it can (a new key, its pause is over)."""
        key = self.A.G.key
        return not key or key_bad(self.A) or bool(self.rest(key)[0])

    def wait_key(self, old=''):
        """This PC has no GarlicSaves key, or GarlicSaves refuses the one it has: wait for another one (the user may log in
        while Velocity works). False when the task is over first."""
        while not self.stop():
            if self.A.G.key and self.A.G.key != old:
                self.A.log('a GarlicSaves key is here: GarlicSaves joins')
                return True
            self.nap(0.5)
        return False

    def ask(self, what, *a):
        """A question that only helps to decide (GarlicSaves' public numbers, its account): None when it goes wrong, never an
        error that costs the save."""
        try:
            return getattr(self.A.G, what)(*a)
        except Exception as e:                      # noqa: BLE001
            self.A.log('GarlicSaves %s: not known (%s)' % (what, type(e).__name__))
            return None

    def line_closed(self, key):
        """GarlicSaves' free line is closed right now and this is a free account: its files are not sent for nothing. An
        account that did not say what it is gets its try, and Velocity starts beside it."""
        st = self.ask('stats', 200)                     # what was read a moment ago; when that says closed, it is looked at now
        if not (st and st.get('closed') and (self.ask('stats', 5) or {}).get('closed')):
            return False
        paying = self.ask('priority')
        if paying is None:
            self.join.set()
        return paying is False

    def wait_open(self, key):
        """The free line is closed: looked at every LINE_EVERY s (its public page), and on as soon as it is open or a new key is
        here. It opens again every few minutes, so Velocity is asked only when it stays closed (LINE_LOOKS). False when the task
        is over first, or after G_LIMITS refusals."""
        words = garlic_words(garlic.GarlicRateLimited('', kind='closed'))
        with self.lock:
            self.said['garlic'] = words
        self.A.log(words)
        blind = looks = 0
        while not self.stop() and self.refusals < G_LIMITS:
            self.show('garlic', state='closed', until=round(time.time() + LINE_EVERY))
            looks += 1
            if looks == LINE_LOOKS:
                self.trouble('garlic', words)
            if not self.nap(LINE_EVERY, unless=lambda: self.A.G.key != key):
                return False
            if self.A.G.key != key:
                return True
            st = self.ask('stats', LINE_EVERY / 2)
            blind = 0 if st else blind + 1
            if st and not st.get('closed') or blind >= 6:       # open, or nothing to be seen for a minute: asked itself
                return True
        return False

    def limited(self, e, key):
        """GarlicSaves took no new job. Its free jobs of today used: only another key helps. Else it is asked again when it
        said (its Retry-After, or when its free queue opens again). False when the task is over first."""
        words = garlic_words(e)
        self.refusals += 1
        if e.kind == 'daily':
            REST.update(key=key, kind='daily', until=time.monotonic() + 3600)
            self.show('garlic', state='daily')
            self.trouble('garlic', words)
            return self.wait_key(key)
        if e.kind == 'closed':
            return self.wait_open(key)
        secs = min(300, max(5, e.retry_after or LIMIT_WAIT))
        REST.update(key=key, kind=e.kind, until=time.monotonic() + secs)
        self.show('garlic', state='limit', until=round(time.time() + secs))
        if self.refusals == 1 and secs <= SHORT_REST:       # one short pause: GarlicSaves is sooner back than Velocity done
            with self.lock:
                self.said['garlic'] = words
            self.A.log('%s: asking again in %d s' % (words, secs))
            return self.nap(secs, unless=lambda: self.A.G.key != key)
        if self.refusals >= G_LIMITS:
            self.trouble('garlic', words)
            return False
        self.trouble('garlic', '%s: asking again in %d s' % (words, secs))
        return self.nap(secs, unless=lambda: self.A.G.key != key)

    def velocity_loop(self, once, has_work):
        """Velocity's side: once() does all that is left and says whether another try can help (a console that failed, no
        answer; not a save that is no save). Again after V_PAUSE, while the other service has not done it."""
        A = self.A
        for pause in V_PAUSE + (None,):
            if not A.V.saves_open():
                self.show('velocity', state='closed')
                return self.trouble('velocity', velocity_words(velocity.VelocityClosed('')))
            self.show('velocity', state='run', step='send')
            again = once()
            if self.stop() or not has_work():
                return self.show('velocity', state='done')
            self.show('velocity', state='failed')
            if not again or pause is None:
                return None
            A.log('Velocity: trying again in %d s' % pause)
            if not self.nap(pause, unless=lambda: not has_work()) or not has_work():
                return None

    def garlic_loop(self, once, has_work):
        """GarlicSaves' side: once() makes one job (True: more to do), again after a refusal or a failure, G_TRIES failures."""
        A, tries = self.A, 0
        while not self.stop() and has_work():
            key = A.G.key
            if not key:
                self.show('garlic', state='nokey')
                with self.lock:
                    self.said['garlic'] = garlic_words(garlic.GarlicNoKey())
                if not self.wait_key():
                    return
                with self.lock:
                    self.said.pop('garlic', None)
                continue
            if key_bad(A):                              # refused a moment ago, in another task: not asked with it again
                self.show('garlic', state='refused')
                with self.lock:
                    self.said['garlic'] = REFUSED
                if not self.wait_key(key):
                    return
                continue
            left, kind = self.rest(key)
            if left:                                    # it said so a moment ago, in another task
                e = garlic.GarlicRateLimited('', kind=kind)
                self.show('garlic', state={'daily': 'daily', 'closed': 'closed'}.get(kind, 'limit'), until=round(time.time() + left))
                with self.lock:
                    self.said['garlic'] = garlic_words(e)
                if not (self.wait_key(key) if kind == 'daily' else self.nap(left, unless=lambda: A.G.key != key)):
                    return
                continue
            if self.line_closed(key):
                if not self.wait_open(key):
                    return
                continue
            self.show('garlic', state='run')
            try:
                more = once()
                if A.KEY_BAD.get('smart'):              # the key it refused once works again
                    A.KEY_BAD.update(smart=False, job=None)
                if not more:
                    return
                continue
            except garlic.GarlicStopped:
                return
            except garlic.GarlicNoKey:
                continue
            except garlic.GarlicRateLimited as e:
                if not self.limited(e, key):
                    return
                continue
            except (garlic.GarlicError, OSError, subprocess.SubprocessError) as e:
                if self.stop():
                    return
                if A.key_refused(e):
                    A.KEY_BAD['smart'] = time.monotonic()
                    self.show('garlic', state='refused')
                    self.trouble('garlic', REFUSED)
                    if not self.wait_key(key):
                        return
                    continue
                tries += 1
                A.log('GarlicSaves: %s' % str(e)[:160])
                self.show('garlic', state='failed')
                self.trouble('garlic', garlic_words(e))
                if tries >= G_TRIES or not self.nap(4 * tries):
                    return

    def on_garlic(self, label):
        """on_status for a GarlicSaves job: its lines go to the log, and its first status says it has the files."""
        def status(m):
            if self.stop():
                return
            if self.sent_at is None:
                self.sent_at = time.monotonic()
            self.A.log('%s: %s' % (label, m))
        return status

    def garlic_part(self):
        """The ring while GarlicSaves works: its step (job.garlicJob), the same for every save of its job."""
        g = self.A.JOB.get('garlicJob')
        if not isinstance(g, dict):
            return 0.0
        p = G_PART.get(g.get('step'), 0.0)
        if g.get('step') == 'work' and g.get('n') and g.get('of'):
            p = 0.45 + 0.40 * min(1.0, float(g['n']) / float(g['of']))
        return p

    def on_step(self, name):
        """on_step for a Velocity job: the ring and the page's Velocity line."""
        def step(s, sent=0, all=0, wait=0):
            if s == 'send' and sent:
                self.moved()
            if s == 'full':                             # no room there: sent again after `wait` s; the other service starts now
                self.full_until = round(time.time() + wait)
                if 'velocity' not in self.said:
                    self.trouble('velocity', velocity_words(velocity.VelocityBusy('')))
            a, b = V_PART.get(s, (0.5, 0.5))
            self.part(name, a + (b - a) * (sent / all if s == 'send' and all else 1.0))
            with self.lock:
                steps = self.__dict__.setdefault('steps', {})
                steps[name] = s
                order = ('get', 'work', 'queue', 'send', 'full')
                best = min(steps.values(), key=order.index)
            if best == 'full':
                self.show('velocity', state='full', until=self.full_until)
            else:
                self.show('velocity', state='run', step=best)
        return step

    # ---- the only one that waits
    def run(self, contenders, first, done, partial=lambda: False, enough=lambda: False):
        """contenders: {service: function}; first: the service that starts, the other joins (trouble, or slow). True once
        done(); False when the budget is used, nothing can bring a result any more, or (partial()) enough is here and
        nothing new came for QUIET s, or enough(): what the user needs now is here. Cancel: Fail('cancelled')."""
        A, threads = self.A, {}

        def go(name):
            def body():
                try:
                    contenders[name]()
                except Exception as e:          # noqa: BLE001 - a contender never takes the task down with it
                    self.trouble(name, '%s: %s' % ({'garlic': 'GarlicSaves', 'velocity': 'Velocity'}[name], type(e).__name__))
                finally:
                    self.wake.set()
            threads[name] = threading.Thread(target=body, daemon=True, name='smart-' + name)
            threads[name].start()
        self._publish()
        for name in contenders:
            if name == first or name == 'garlic' and self.garlic_waits():
                go(name)
        busy_at = 0.0
        try:
            while True:
                self.wake.wait(0.25)
                self.wake.clear()
                if A.CANCEL.is_set():
                    raise A.Fail('cancelled', 'you cancelled it')
                if done():
                    return True
                if enough():
                    return False
                if self.in_line():
                    self.keep_on()
                now = time.monotonic()
                if now >= self.end:
                    A.log('out of time after %d min' % ((now - self.t0) / 60))
                    return False
                rest = [n for n in contenders if n not in threads]
                alive = [n for n, t in threads.items() if t.is_alive()]
                # GarlicSaves' side that only waits for a key brings nothing, unless the user is logging in right now
                login = (getattr(A, 'LOGIN', None) or {}).get('status') == 'pending'
                working = [n for n in alive if login or not (n == 'garlic' and (self.page.get('garlic') or {}).get('state') in ('nokey', 'daily', 'refused'))]
                if 'garlic' in alive and self.sent_at is None and (self.page.get('garlic') or {}).get('state') == 'run':
                    self.look_out()                     # its files are still on their way
                self.at_garlic()
                if rest:
                    # a pause or a closed line of GarlicSaves is not slow: limited() and wait_open() say when Velocity is needed
                    slow = (self.page.get('garlic') or {}).get('state') in (None, 'run') and (
                        now - self.sent_at > JOIN_AFTER[self.op] if self.sent_at is not None
                        else now - self.moving_at > SEND_AFTER or now - self.send_t0 > SEND_MAX)
                    if self.join.is_set() or slow or not working:
                        A.log('%s joins%s' % ({'garlic': 'GarlicSaves', 'velocity': 'Velocity'}[rest[0]], ' (the other one is slow)' if slow and not self.join.is_set() else ''))
                        go(rest[0])
                elif not working:
                    return done()                       # nobody left who could bring a result
                elif partial() and 'garlic' not in working and now - self.news_at > QUIET:
                    return False
                if 'velocity' in threads and now - busy_at > 20:
                    busy_at = now
                    threading.Thread(target=self._busy, daemon=True).start()
        finally:
            self.over.set()
            for t in threads.values():                  # a moment to let go of their files; none is waited for longer
                t.join(1.5)
            with A.LOCK:
                A.JOB['svc'] = None

    def _busy(self):
        """How many jobs wait at Velocity, for the page ("36 jobs wait, 2 consoles work")."""
        h = self.A.V.health()
        if h and not self.stop() and (self.page.get('velocity') or {}).get('state') == 'run':
            self.show('velocity', queued=h['queued'], claimed=h['claimed'])

    def words(self):
        """Why nobody could do it, one plain line for the error page's details."""
        with self.lock:
            said = [self.said[k] for k in ('garlic', 'velocity') if self.said.get(k)]
        if time.monotonic() >= self.end:
            said.append('it took longer than %d minutes' % ((self.end - self.t0) / 60))
        return '. '.join(said or ['no service answered in time']) + '.'


def services(A):
    """Who takes part in unlocking and locking saves now, the likely fastest first."""
    if A.garlic_only() or not A.velocity_on():
        return ['garlic']
    if A.velocity_only():
        return ['velocity']
    resting = REST['until'] > time.monotonic() + SHORT_REST and REST['key'] == A.G.key        # a short pause is waited out
    return ['garlic', 'velocity'] if A.G.key and not key_bad(A) and not resting else ['velocity', 'garlic']


def unlock(A, dec, files, take, order=None, base=None, every=False):
    """Unlock the save images `files` (Paths, the most wanted first). take(f, folder): the unlocked folder of f goes to its
    place and is read; True when that save is done (also one that is damaged for good), False when it must be tried again.
    base: (saves unlocked before, all saves) for the ring. Returns (the names that are not unlocked, plain words why, True when
    nothing went wrong with them: they were not asked for yet).
    GarlicSaves brings all of them in one go. Velocity opens the V_FIRST newest ones; with those the user can start (unless
    GarlicSaves has the others in its hands right now), and the others wait for his press (every=True: all of `files`).
    The Autosave (21 MB, hidden on the page beside a normal save) is
    no reason to wait: GarlicSaves brings it with the others; Velocity leaves it out when there are others."""
    order = order or services(A)
    before, total = base or (0, len(files))
    left, taking, missed = {f.name: f for f in files}, set(), {}
    extra = {AUTOSAVE} & set(left) if len(files) > 1 else set()
    both = Both(A, 'unlock', total - len(extra), UNLOCK_BUDGET, before)       # the page counts the saves it shows
    work = Path(dec) / '.work'
    shutil.rmtree(work, ignore_errors=True)
    mine = [f for f in files if f.name not in extra] or list(files)
    first = mine if every else mine[:V_FIRST]                  # Velocity's part
    whole = total - len(extra)
    if 'garlic' not in order or both.garlic_waits():
        both.plan(before + len(first))                          # nobody brings the others now

    def got(f, folder):
        with both.lock:
            if both.over.is_set() or f.name not in left or f.name in taking:
                return
            taking.add(f.name)
        ok = False
        try:
            ok = take(f, Path(folder))
        except Exception as e:                      # noqa: BLE001 - an odd file: this save only, never the whole task
            A.log('%s could not be read (%s)' % (f.name, type(e).__name__))
        if ok and f.name not in extra:
            both.one_done(f.name)                   # before it leaves `left`: the ring is at its end when done() says so
        with both.lock:
            taking.discard(f.name)
            if ok:
                left.pop(f.name, None)
        both.news()
        if not ok:
            A.log('%s came back, but not readable: it is tried again' % f.name)

    def with_garlic():
        n = [0]

        def todo():
            with both.lock:
                return [f for f in left.values() if missed.get(f.name, 0) < 2]

        def once():
            files_now = todo()
            alone = [f for f in files_now if missed.get(f.name)]                  # a shared job did not bring it back: on its own
            group = alone[:1] or (A.unlock_groups(files_now)[0] if files_now else [])
            if not group:
                return False
            n[0] += 1
            both.sending()
            both.plan(whole)
            label = 'unlock %s' % (group[0].name if len(group) == 1 else '%d saves in one job' % len(group))

            def on_log(m):
                A.log('GarlicSaves worker: ' + m[:200])
                for f in group:
                    both.part(f.name, both.garlic_part())
            status = both.on_garlic(label)

            def on_status(m):
                status(m)
                for f in group:
                    both.part(f.name, both.garlic_part())
            try:
                back = A.G.decrypt_many([str(f) for f in group], str(work / ('g%d' % n[0])), on_status=on_status, on_log=on_log,
                                        abort=both.stop, wait_out=False)
            except garlic.GarlicTooLarge:
                for f in group:
                    missed[f.name] = missed.get(f.name, 0) + 1
                if len(group) == 1:
                    raise
                back = {}
            hold = [f for f in group if back.get(f.name)]
            with both.lock:
                taking.update('+' + f.name for f in hold)                         # done() waits for the whole job's saves
            for f in group:
                if back.get(f.name):
                    got(f, back[f.name])
                    with both.lock:
                        taking.discard('+' + f.name)
                if f.name in left:
                    missed[f.name] = missed.get(f.name, 0) + 1
            both.news()
            return bool(todo())
        both.garlic_loop(once, lambda: bool(todo()))

    def with_velocity():
        A.log('Velocity (free, no account) unlocks %s' % ('%d saves' % len(first) if len(first) == len(mine) else 'the %d newest of %d saves' % (len(first), len(mine))))
        hopeless = set()

        def one(f):
            gone = lambda: both.stop() or f.name not in left
            if gone():
                return
            try:
                folder = A.V._decrypt_one(str(f), str(work / 'v'), lambda m: None if gone() else A.log('%s: %s' % (f.name, m)),
                                          abort=gone, end=lambda: both.end, on_step=both.on_step(f.name))
                got(f, folder)
            except velocity.VelocityCancelled:
                pass
            except velocity.VelocityError as e:
                if not gone():
                    A.log('%s: %s' % (f.name, str(e)[:200]))
                    both.trouble('velocity', velocity_words(e))
                    if velocity.FOR_GOOD.search(str(e)):
                        hopeless.add(f.name)
            finally:
                with both.lock:
                    both.__dict__.setdefault('steps', {}).pop(f.name, None)

        def todo():
            return [f for f in first if f.name in left and f.name not in hopeless]

        def once():
            with ThreadPoolExecutor(max_workers=min(V_AT_ONCE, len(first)), thread_name_prefix='smart-v') as pool:
                list(pool.map(one, todo()))
            return bool(todo())
        both.velocity_loop(once, lambda: any(f.name in left for f in first))

    def done():
        with both.lock:
            return not taking and all(n in extra for n in left)

    def enough():
        """The newest saves are open and GarlicSaves has none of the others in hand: the user can start."""
        with both.lock:
            if len(first) == len(mine) or taking or any(f.name in left for f in first):
                return False
        return (both.page.get('garlic') or {}).get('state') != 'run'
    try:
        both.run({'garlic': with_garlic, 'velocity': with_velocity} if len(order) > 1 else {order[0]: with_garlic if order[0] == 'garlic' else with_velocity},
                 order[0], done, partial=lambda: both.done > before, enough=enough)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    names = sorted(n for n in left if n not in extra)
    return names, both.words(), bool(names) and not any(f.name in names for f in first)


def lock(A, z, account, out, folder, image):
    """Lock the prepared save (the zip `z` of its folder) for `account` into `out`. folder: its unlocked folder; image: the
    locked save as the PS5 gave it. GarlicSaves takes back what it unlocked, always as before (a few of its folders have no
    chives.dat: 5 of 1,150 on the owner's PC); of a save Velocity unlocked (its .velocity folder) it needs its two files in the
    zip (velocity.twin). Velocity needs the original image and its geometry (velocity.lock_kit). The first good result takes
    its place; Fail('lock_failed') when nobody could."""
    order = services(A)
    folder, out = Path(folder), str(out)
    can = {'garlic': not (folder / velocity.SIDE_DIR).is_dir() or all((folder / n).is_file() for n in (velocity.CHIVES_DAT, velocity.CHIVES_JSON)),
           'velocity': velocity.lock_kit(folder, image) is not None}
    if not any(can[s] for s in order):
        raise A.Fail('lock_failed', velocity.RELOCK)
    order = [s for s in order if can[s]]
    both = Both(A, 'lock', 1, LOCK_BUDGET)
    won = []

    def finish(who, tmp):
        with both.lock:
            if won or both.over.is_set():
                return
            os.replace(tmp, out)
            won.append(who)
        A.log('%s locked the save' % {'garlic': 'GarlicSaves', 'velocity': 'Velocity'}[who])
        both.one_done('save')

    def with_garlic():
        def once():
            status = both.on_garlic('encrypt')

            def on_status(m):
                status(m)
                both.part('save', both.garlic_part())
            both.sending()
            tmp = A.G.encrypt(str(z), account, out + '.g', on_status=on_status, abort=both.stop, wait_out=False)
            finish('garlic', tmp)
            return False
        both.garlic_loop(once, lambda: not won)

    def with_velocity():
        A.log('Velocity (free, no account) locks the save')

        def once():
            try:
                tmp = A.V.encrypt(str(z), account, out + '.v', on_status=lambda m: None if both.stop() else A.log('encrypt: ' + m), folder=folder,
                                  image=image, abort=both.stop, end=lambda: both.end, on_step=both.on_step('save'))
                finish('velocity', tmp)
            except velocity.VelocityCancelled:
                pass
            except velocity.VelocityError as e:
                if not both.stop():
                    A.log('encrypt: ' + str(e)[:200])
                    both.trouble('velocity', velocity_words(e))
                    return not velocity.FOR_GOOD.search(str(e))
            return False
        both.velocity_loop(once, lambda: not won)
    fns = {'garlic': with_garlic, 'velocity': with_velocity}
    try:
        both.run({s: fns[s] for s in order}, order[0], lambda: bool(won))
    finally:
        for f in (out + '.g', out + '.v', out + '.g.zip'):
            try:
                os.remove(f)
            except OSError:
                pass
    if not won:
        raise A.Fail('lock_failed', both.words())
    return out

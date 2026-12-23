# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of the PS5 transfer key: garlic.Garlic.derive and garlic.OracleRelay, and how long the pairing side
(vendor/poc/dt_pair.py) waits for it. No GarlicSaves, no PS5, no network: a fake GarlicSaves on a spare 127.0.0.1 port
answers curl, scenario by scenario, and records every request.

  python engine/test_derive.py

Not part of the build (nothing imports it). JOB_GAP, HEDGE_AFTER, the deadline and the pauses are shrunk; the real values
and the real curl command lines are checked at the end. The scenarios run on a clock of the test's own (Clock): the real
curl, sockets and threads, but the time they take to start on a busy PC counts for nothing, so the result is the same on
any PC. The whole run takes under a minute. Section 10 runs the same code once more on the real clock.
Also covered: a second job only when a GarlicSaves helper took the first and is slow (statuses queued / running), asked
about again right before it goes out; no job but the first while GarlicSaves recently turned a new job down, and an
end at once when that lasts past the deadline; a refused read held 5 s at most and never into the last LAST_READ s;
and the line each derive writes to keys.log (through app.py too, into a temp folder).
"""
import contextlib, faulthandler, hashlib, itertools, json, math, os, re, select, shutil, socket, subprocess, sys, tempfile
import threading, time, types, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

os.environ['NO_PROXY'] = '*'                # curl talks to the fake GarlicSaves directly, never through a proxy
sys.stdout.reconfigure(errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import garlic

garlic.DEFAULT_SERVER = 'http://127.0.0.1:9'    # nothing here may reach the real GarlicSaves, not even by mistake
NAMES = ('DERIVE_TIMEOUT', 'HEDGE_AFTER', 'JOB_GAP', 'DERIVE_JOBS', 'DERIVE_TRIES', 'DERIVE_RUNNING', 'READ_CONNECT',
         'READ_LIMIT', 'READ_LIMIT_MAX', 'RETRY_FIRST', 'RETRY_MAX', 'POLL_FIRST', 'POLL_MAX', 'LATE_JOB', 'MALFORMED_MAX',
         'GONE_TRIES', 'GONE_SPAN', 'CALM_FIRST', 'CALM_STEP', 'CALM_MAX', 'LAST_READ', 'RATE_WINDOW', 'WAIT_MAX')
REAL = {k: getattr(garlic, k) for k in NAMES}
FAST = dict(REAL, JOB_GAP=0.8, HEDGE_AFTER=60, DERIVE_TIMEOUT=12, READ_CONNECT=1, READ_LIMIT=1.5, READ_LIMIT_MAX=3.5,
            RETRY_FIRST=0.3, RETRY_MAX=0.8, POLL_FIRST=0.2, POLL_MAX=0.4, LATE_JOB=0.5, GONE_SPAN=1.0, CALM_FIRST=0.8,
            CALM_STEP=0.4, CALM_MAX=1.6, LAST_READ=0.4, RATE_WINDOW=1, WAIT_MAX=5)
CURL_UP, CURL_DOWN = 0.03, 0.01                 # s of the test's clock: starting a curl, and reading its answer (a quick PC)
EPS = 0.05                                      # s: timing slack (0.15 while the clock was the real one)
SENT = 0.05                                     # s: a request may still arrive this long after a refusal: sent before it
CLIENT, SERVER = os.urandom(16), os.urandom(16)
FIELDS = {'operation': 'ppr_derive', 'client_value': CLIENT.hex(), 'server_value': SERVER.hex()}
STALL_LINE = 'still waiting on the same key job'
QUEUED_LINE = 'still queued at GarlicSaves, not sending a second request'
SLOW_LINE = 'a GarlicSaves helper is slow: asking a second one'
OLD_HEDGE_LINE = 'second GarlicSaves host'          # the status does not say whether a helper took the job: as before
RATE_LINE = 'turned a new job down lately'
NOT_FOUND = ('json', 404, {'error': 'Job not found'})
# keys.log: one line per derive, fixed words and numbers only
KEY_LINE = re.compile(r'key (?P<res>ok|failed: (?P<why>[^|]+)|cancelled: PS5 gave up) \| (?P<secs>\d+\.\d) s \| '
                      r'jobs (?P<jobs>\d+)( \(\+(?P<asked>\d+) asked\))? \| '
                      r'(?P<hedge>hedge sent|hedge asked|hedge tried, no job|hedge no( \((still queued|rate limit)\))?) \| '
                      r'queued (?P<queue>(?P<qs>\d+\.\d) s|>(?P<qmore>\d+\.\d) s|\?|-)')
WHY = re.compile(r'no key in \d+ s|rate limited( \(retry after \d+ s\))?|key refused|new job refused \(HTTP 40[13]\)|job not taken|'
                 r'job failed|job unknown to GarlicSaves|not a key|error')
PASSED, FAILED = [], []


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)


# ---------------- the clock ----------------
class Like:
    """A module with some names of its own; every other name is the module's."""
    def __init__(self, real, **own):
        self.real = real
        self.__dict__.update(own)

    def __getattr__(self, name):
        return getattr(self.real, name)


class Clock:
    """The one clock of garlic.py (wear) and of the fake GarlicSaves. It stands still while anything works: a thread of
    garlic.py, a curl, the fake GarlicSaves answering one. Once all of them wait, it goes on at once to the first moment
    one of them waits for. So nothing here depends on how fast this PC is, and no time is spent waiting.

    Why (2026-12-13): this test failed on GitHub's Windows PC now and then, 1 check of 1770 (its log cut off which one). On
    the real clock every time measured here also held how long Windows took to start each curl: 0.03 s on a quiet PC, 0.2
    to 0.5 s on one with all its cores busy (GitHub runs four tests at once on four). One curl 0.2 s late was enough: a
    job sent JOB_GAP s after the one before, as it should be, arrived only 0.6 s after it when that one had been late; or
    three "Job not found" spanned GONE_SPAN s where the plan has them closer together, and the job was dropped.

    busy: how many work now. A thread of garlic.py counts from its start to its end, except while it waits (wait); the
    thread of the fake GarlicSaves that answers a curl works in place of the garlic.py thread that waits for that curl."""
    EPOCH = 1_795_400_000.0                         # time() = EPOCH + monotonic()
    HANG = 120                                      # s, real: nothing moved that long: something hangs for good

    def __init__(self):
        self.lock = threading.Lock()
        self.t, self.busy, self.waits = 1000.0, 1, []       # busy: the test's own thread
        self.threads, self.moves, self.taken = set(), 0, 0  # threads: garlic.py's, still running
        self.calls, self.ids = {}, itertools.count(1)       # curl calls: when curl's own limit is, and whether it passed

    def monotonic(self):
        return self.t

    def time(self):
        return self.EPOCH + self.t

    def sleep(self, seconds):
        self.wait(seconds)

    def wait(self, seconds=None, event=None):
        """Waits until `event` is set (True) or `seconds` are over (False)."""
        w = types.SimpleNamespace(event=event, set=None, go=threading.Event())
        with self.lock:
            if event is not None and event.on:
                return True
            if seconds is not None and seconds <= 0:
                return False
            w.due = math.inf if seconds is None else self.t + seconds
            self.waits.append(w)
            self._works(-1)
        moves = -1
        while not w.go.wait(self.HANG):
            if moves == self.moves:
                self.hangs()
            moves = self.moves
        return w.set

    def _works(self, n):
        """n more (or fewer) work now. None left: on to the next moment something waits for (call under lock)."""
        self.busy += n
        self.moves += 1
        due = min((w.due for w in self.waits), default=math.inf)
        if self.busy == 0 and due < math.inf:
            self.t = max(self.t, math.ceil(due * 2 ** 20) / 2 ** 20)    # whole steps of 1 us: t + 30 - t is 30 exactly
            for w in [w for w in self.waits if w.due <= self.t]:
                self._wake(w, False)

    def _wake(self, w, is_set):
        """w goes on. It works from now on, not only once its thread really runs again (call under lock)."""
        self.waits.remove(w)
        self.busy += 1
        self.moves += 1
        w.set = is_set
        w.go.set()

    def works(self, n):
        with self.lock:
            self._works(n)

    @contextlib.contextmanager
    def aside(self):
        """Around a call that waits outside this clock (a socket): the clock may go on meanwhile."""
        self.works(-1)
        try:
            yield
        finally:
            self.works(1)

    def hangs(self):
        print('    FAIL the clock stands still: something waits for good (%d at work, %d waiting)' % (self.busy, len(self.waits)), flush=True)
        faulthandler.dump_traceback(file=sys.stdout, all_threads=True)
        sys.stdout.flush()
        os._exit(1)

    def wear(self, mod):
        """garlic.py, the module `mod`, goes by this clock: its time, its threads and their events, its curl calls, and
        the relay's wait for a connection. Other ways to wait are refused: the clock would not see the time they take."""
        mod.time = Like(time, time=self.time, monotonic=self.monotonic, sleep=self.sleep)
        def unknown(name):
            def refuse(*a, **kw):
                raise AssertionError('garlic.py waits with %s, which this clock does not know' % name)
            return refuse
        mod.threading = Like(threading, Event=ClockEvent, Thread=ClockThread,
                             **{n: unknown('threading.' + n) for n in ('Condition', 'Semaphore', 'BoundedSemaphore', 'Barrier', 'Timer')})
        mod.select = Like(select, select=lambda r, w, x, t=None: select.select(r, w, x, 0) if t == 0 else unknown('select.select')())
        mod.socket = Like(socket, socket=Listener)
        if not isinstance(mod.subprocess, Like):
            run = mod.subprocess.run
            mod.subprocess = Like(mod.subprocess, run=lambda cmd, **kw: self.curl(run, cmd, **kw))

    def off(self, mod):
        """`mod` goes by the real clock again, with nothing of this one in between."""
        for name in ('time', 'threading', 'socket', 'select', 'subprocess'):
            if isinstance(getattr(mod, name), Like):
                setattr(mod, name, getattr(mod, name).real)

    def curl(self, run, cmd, **kw):
        """subprocess.run for one curl. On this clock it takes CURL_UP s to reach GarlicSaves and CURL_DOWN s to read the
        answer, and its -m runs on this clock too: Handler.stall ends it (28) when the answer comes later than that. The
        real curl gets a minute, so that a busy PC does not end it."""
        cmd = list(cmd)
        limit, n = float(cmd[cmd.index('-m') + 1]), next(self.ids)
        call = self.calls[n] = types.SimpleNamespace(end=self.t + limit, late=False)
        for flag in ('-m', '--connect-timeout'):
            if flag in cmd:
                cmd[cmd.index(flag) + 1] = '60'
        self.sleep(CURL_UP)
        r = run(cmd + ['-H', 'X-Test-Call: %d' % n], **dict(kw, timeout=90))
        if call.late:
            r = subprocess.CompletedProcess(r.args, 28, b'', b'curl: (28) Operation timed out after %d milliseconds with 0 bytes received'
                                            % (limit * 1000))
        self.sleep(CURL_DOWN)
        return r

    def until_taken(self, n):
        """Until the relay has taken n connections in all (a real wait)."""
        end = time.monotonic() + self.HANG
        with self.aside():
            while self.taken < n:
                if time.monotonic() > end:
                    self.hangs()
                time.sleep(0.002)


clock = Clock()
faulthandler.dump_traceback_later(1200, exit=True, file=sys.stdout)     # whatever hangs, also where no one waits on the clock


class ClockEvent:
    """threading.Event on the test's clock."""
    def __init__(self):
        self.on = False

    def is_set(self):
        return self.on

    def set(self):
        with clock.lock:
            self.on = True
            for w in [w for w in clock.waits if w.event is self]:
                clock._wake(w, True)

    def clear(self):
        with clock.lock:
            self.on = False

    def wait(self, timeout=None):
        return clock.wait(timeout, self)


class ClockThread(threading.Thread):
    """threading.Thread on the test's clock: it works from start() until its function returns."""
    def start(self):
        with clock.lock:
            clock.threads.add(self)
            clock._works(1)
        super().start()

    def run(self):
        try:
            super().run()
        finally:
            with clock.lock:
                clock.threads.discard(self)
                clock._works(-1)


class Listener(socket.socket):
    """The relay's listening socket: the clock may go on while it waits for a connection."""
    def accept(self):
        with clock.aside():
            got = super().accept()
        clock.taken += 1                            # only the relay's own thread counts here
        return got


clock.wear(garlic)


def key_of(jid):
    return hashlib.sha512(jid.encode()).digest()[:40]


def pick(seq, i):
    return seq[min(i, len(seq) - 1)]


def form_fields(ctype, body):
    """The fields of a multipart/form-data body (curl -F / --form-string)."""
    m = re.search(r'boundary=("?)([^";]+)\1', ctype or '')
    out = {}
    if m and body:
        for part in body.split(b'--' + m.group(2).encode()):
            head, sep, val = part.partition(b'\r\n\r\n')
            name = re.search(rb'name="([^"]*)"', head)
            if sep and name:
                out[name.group(1).decode()] = (val[:-2] if val.endswith(b'\r\n') else val).decode('utf-8', 'replace')
    return out


# ---------------- the fake GarlicSaves ----------------
class Fake:
    """creates: what successive new-job requests (POST) get; plans: what each job made does, in order:
    {'status': [...], 'result': [...]}. In every list the last entry repeats. Actions: 'ok' (POST: a new job, said to
    be queued), 'bare' (POST: a new job, no status in the answer); 'queued', 'running', 'done', ('failed', why) (status);
    'key', 'short' (result: the key, or 39 bytes of it); 'drop' (close without an answer); ('stall', s, then) (answer
    `then` after s); ('when', event, then) (`then` once a threading.Event is set, 'running' until then); ('hold', event)
    (real clock only: no answer before a threading.Event is set); ('html',
    code); ('json', code, obj); ('text', code, body) (text/plain); ('429', retry_after or None); ('html429', retry_after).
    Each request is recorded: arrival time t, kind, job, headers, form fields, and the answer's code, time
    (answered), Retry-After (ra) and, for a status, the status it said (said)."""

    def __init__(self, creates=('ok',), plans=({},)):
        self.creates, self.plans = list(creates), list(plans)
        self.reqs, self.jobs, self.posts, self.n429, self.lock = [], {}, 0, 0, threading.Lock()
        self.closed = ClockEvent()
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.srv.daemon_threads = True
        self.srv.handle_error = lambda *a: None         # a stalled answer that curl stopped waiting for
        self.srv.fake = self
        self.url = 'http://127.0.0.1:%d' % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()   # quick to close

    def close(self):
        self.closed.set()                               # an answer still held back is not given any more
        self.srv.shutdown()
        self.srv.server_close()

    def job(self, n):
        return next((j for j in self.jobs.values() if j['n'] == n), None)

    def of(self, kind, n=None):
        if n is not None and self.job(n) is None:
            return []                                   # no such job was made
        jid = None if n is None else self.job(n)['jid']
        return [q for q in self.reqs if q['kind'] == kind and (jid is None or q['jid'] == jid)]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.serve('GET')

    def do_POST(self):
        self.serve('POST')

    def answer(self, code, body, ctype='application/json', headers=()):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.q.update(code=code, answered=clock.monotonic())
        try:
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass                                        # curl gave up already

    def serve(self, method):
        self.call = clock.calls.get(int(self.headers.get('X-Test-Call') or 0))      # None: a curl on the real clock
        self.alone = False                              # its curl gave up: this thread counts for itself (stall)
        try:
            self.take(method)
        finally:
            if self.alone:
                clock.works(-1)

    def stall(self, s):
        """Holds the answer back s s. When curl's own limit (-m) comes first, that curl ends without an answer and this
        thread goes on by itself, as GarlicSaves would. False: this fake GarlicSaves was closed meanwhile."""
        F, left = self.server.fake, self.call.end - clock.monotonic()
        if left <= s:
            if clock.wait(left, F.closed):
                return False
            s, self.alone, self.call.late = s - left, True, True
            clock.works(1)                              # before its curl can end
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        return not clock.wait(s, F.closed)

    def take(self, method):
        F = self.server.fake
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n) if n else b''
        m = re.fullmatch(r'/api/v1/jobs/([0-9a-f-]+)(/result)?', self.path)
        kind = ('create' if method == 'POST' and self.path == '/api/v1/jobs' else
                ('result' if m.group(2) else 'status') if m and method == 'GET' else 'other')
        q = {'t': clock.monotonic(), 'kind': kind, 'jid': m.group(1) if m else None, 'wkey': self.headers.get('X-Worker-Key'),
             'token': self.headers.get('X-Job-Token'), 'fields': form_fields(self.headers.get('Content-Type'), body)}
        self.q = q
        with F.lock:
            F.reqs.append(q)
            job = F.jobs.get(q['jid'])
            if kind == 'create':
                act = pick(F.creates, F.posts)
                F.posts += 1
            elif job:
                q['token_ok'] = q['token'] == job['token']
                act = pick(job['plan'].get(kind) or {'status': ['done'], 'result': ['key']}[kind], job[kind])
                job[kind] += 1
            else:
                act = NOT_FOUND
        self.act(F, act, q['jid'])

    def act(self, F, act, jid):
        act = (act,) if isinstance(act, str) else act
        what = act[0]
        if what == 'stall':                             # answers only after that long
            return self.act(F, act[2] if len(act) > 2 else 'running', jid) if self.stall(act[1]) else None
        if what == 'hold':
            act[1].wait(clock.HANG)
            return self.act(F, 'running', jid)
        if what == 'when':                              # ('when', event, then): `then` once the event is set, 'running' until
            return self.act(F, act[2] if act[1].is_set() else 'running', jid)
        if what == 'drop':                              # closes without an answer: curl reports an empty reply
            self.q.update(code=None, answered=clock.monotonic())
            self.close_connection = True
            return
        if what in ('ok', 'bare'):
            with F.lock:
                jid = str(uuid.uuid4())
                F.jobs[jid] = {'jid': jid, 'n': len(F.jobs), 'token': uuid.uuid4().hex, 'plan': pick(F.plans, len(F.jobs)),
                               'status': 0, 'result': 0, 'made': clock.monotonic()}
            body = {'job_id': jid, 'job_token': F.jobs[jid]['token']}
            if what == 'ok':
                body['status'] = 'queued'
            return self.answer(200, body)
        if what in ('running', 'done', 'queued'):
            self.q['said'] = what
            return self.answer(200, {'job_id': jid, 'status': what})
        if what == 'failed':
            self.q['said'] = what
            return self.answer(200, {'job_id': jid, 'status': 'failed', 'error': act[1] if len(act) > 1 else None})
        if what in ('key', 'short'):
            k = key_of(jid)
            return self.answer(200, {'key1': k[:16].hex(), 'key2': k[16:32].hex(), 'nonce1': k[32:36].hex(),
                                     'nonce2': k[36:40 if what == 'key' else 39].hex()})
        if what == 'html':
            return self.answer(act[1], b'<!DOCTYPE html><html><body><h1>Bad gateway</h1></body></html>', 'text/html')
        if what == 'json':
            self.q['said'] = act[2].get('status') if isinstance(act[2], dict) else None
            return self.answer(act[1], act[2])
        if what == 'text':
            return self.answer(act[1], act[2].encode(), 'text/plain')
        if what in ('429', 'html429'):
            ra = act[1] if len(act) > 1 else None
            self.q['ra'] = ra
            with F.lock:
                F.n429 += 1
            hdr = [] if ra is None else [('Retry-After', str(ra))]
            if what == '429':
                return self.answer(429, {'error': 'Rate limit exceeded'}, headers=hdr)
            return self.answer(429, b'<html><body>Too Many Requests</body></html>', 'text/html', hdr)
        raise ValueError(act)


# ---------------- running one derive ----------------
def use(**consts):
    for k, v in dict(FAST, **consts).items():
        setattr(garlic, k, v)


def settle(limit=6.0):
    """Waits for every derive job thread to end; True when they all did."""
    t = clock.monotonic() + limit
    while clock.monotonic() < t:
        if not any(th.name == 'garlic-derive' for th in list(clock.threads)):
            return True
        clock.sleep(0.05)
    return False


def overlap(F):
    """The most jobs alive at once, each from its creation to the last request about it."""
    events = []
    for jid, j in F.jobs.items():
        last = max([q['t'] for q in F.reqs if q['jid'] == jid] + [j['made']])
        events += [(j['made'], 1), (last, -1)]
    most = now = 0
    for _, d in sorted(events):
        now += d
        most = max(most, now)
    return most


class Run:
    def key(self, n):
        job = self.fake.job(n)
        return key_of(job['jid']) if job else 'no job %d' % n

    def of(self, kind, n=None):
        return self.fake.of(kind, n)

    def stalls(self):
        return [m for m in self.notes if STALL_LINE in m]

    def failed(self, text=''):
        return isinstance(self.out, garlic.GarlicError) and not isinstance(self.out, garlic.GarlicRateLimited) and text in str(self.out)

    def line(self):
        """Its keys.log line, matched against KEY_LINE (None unless there is exactly one, in that form)."""
        return KEY_LINE.fullmatch(self.keys[0]) if len(self.keys) == 1 else None

    def said(self, n, what):
        """The status requests of job n whose answer said `what`."""
        return [q for q in self.of('status', n) if q.get('said') == what]


def refused_before(retry=None, then=0.0):
    """For derive(before=...): GarlicSaves turns a new job of this key down just before the derive (a decrypt, or the
    derive of another connection), with Retry-After `retry` or none; then `then` s pass. Gives that request."""
    def go(g):
        f = Fake(creates=[('429', retry)])
        try:
            g._json(['-X', 'POST', f.url + '/api/v1/jobs', '--form-string', 'operation=decrypt'], timeout=20)
        except garlic.GarlicRateLimited:
            pass
        finally:
            f.close()
        clock.sleep(then)
        return f.of('create')
    return go


def waiting_out(event, late=0.0):
    """For derive(before=...): `event` is set as a refused new job's wait (_wait_out) begins, that is once the derive has
    had that refusal's answer (a fake GarlicSaves can hold the key back until then: ('when', event, 'done')); with `late`,
    the thread that waited it out runs on only `late` s after its wait was cut short, as a thread the system is slow to
    run again would. Makes no request (r.before is empty)."""
    def go(g):
        real = g._wait_out

        def wait_out(seconds, cancel=None):
            event.set()
            try:
                real(seconds, cancel)
            finally:
                clock.sleep(late)
        g._wait_out = wait_out
        return []
    return go


def derive(name, creates=('ok',), plans=({},), before=None, **consts):
    """One derive against a fresh fake GarlicSaves (consts: garlic constants for this run, else FAST). before: called
    with the Garlic first (refused_before); the requests it made are kept in r.before."""
    use(**consts)
    r = Run()
    r.name, r.fake, r.notes, r.waits, r.keys = name, Fake(creates, plans), [], [], []
    r.g = garlic.Garlic(server=r.fake.url, key='test-key', proxy='')
    r.g.note, r.g.on_wait, r.g.key_log = r.notes.append, r.waits.append, r.keys.append
    r.before = before(r.g) if before else []
    r.t0 = clock.monotonic()
    try:
        r.out = r.g.derive(CLIENT.hex(), SERVER.hex())
    except Exception as e:
        r.out = e
    r.t1 = clock.monotonic()
    r.dt = r.t1 - r.t0
    r.settled = settle()
    clock.sleep(0.05)                                   # a request still on its way would arrive now
    r.fake.close()
    audit(r)
    print('  %-62s %5.1f s  %s' % (name, r.dt, 'key from job %d' % next((n for n in range(len(r.fake.jobs)) if r.key(n) == r.out), -1)
                                    if isinstance(r.out, bytes) else '%s: %s' % (type(r.out).__name__, str(r.out)[:70])), flush=True)
    print('      keys.log: %s' % ' / '.join(r.keys), flush=True)
    return r


def audit(r):
    """What every derive must keep to, whatever GarlicSaves does."""
    n, F = r.name, r.fake
    check(isinstance(r.out, (bytes, garlic.GarlicError)), n + ': a key or a GarlicError (%r)' % r.out)
    check(not isinstance(r.out, bytes) or len(r.out) == 40, n + ': the key is 40 bytes')
    check(r.settled, n + ': every job thread stopped')
    check(all(q['wkey'] == 'test-key' for q in F.reqs), n + ': only the configured worker key is sent')
    check(all(q.get('token_ok') for q in F.reqs if q['kind'] in ('status', 'result')), n + ': the job token goes with every status/result request')
    check(not any(q['kind'] == 'other' for q in F.reqs), n + ': only the job API is used')
    posts = F.of('create')
    check(all(q['fields'] == FIELDS for q in posts), n + ': each new job carries the handshake values')
    gaps = [b['t'] - a['t'] for a, b in zip(posts, posts[1:])]
    check(all(g >= garlic.JOB_GAP - EPS for g in gaps), n + ': new jobs at least JOB_GAP apart (%s)' % ['%.2f' % g for g in gaps])
    check(len(posts) <= garlic.DERIVE_TRIES + 1, n + ': at most %d attempts at a new job, one sent again after a rate limit (%d)'
          % (garlic.DERIVE_TRIES, len(posts)))
    refused = [q for q in posts if q.get('code') == 429]
    check(len(refused) <= 2 and (len(refused) < 2 or refused[-1] is posts[-1]),
          n + ': a refused new job is waited out once per derive; after a second refusal no new job is asked for')
    early = ['%.2f' % (p['t'] - q['answered']) for q in refused if q.get('ra') for p in posts
             if q['answered'] < p['t'] < q['answered'] + q['ra'] - EPS]
    check(not early, n + ': no new job within the Retry-After of a refused one (%s s after)' % early)
    # a refused read holds every request CALM_FIRST s, or the Retry-After, CALM_MAX s at most; and never into the last
    # LAST_READ s before the deadline (then RETRY_FIRST s at least)
    end = r.t0 + garlic.DERIVE_TIMEOUT
    calm = [(q, w if q['answered'] + w <= end - garlic.LAST_READ else max(end - garlic.LAST_READ - q['answered'], min(w, garlic.RETRY_FIRST)))
            for q in F.reqs if q['kind'] in ('status', 'result') and q.get('code') == 429
            for w in [min(garlic.CALM_MAX, max(q.get('ra') or 0, garlic.CALM_FIRST))]]
    early = ['%s %.2f s after' % (p['kind'], p['t'] - q['answered']) for q, w in calm for p in F.reqs
             if q['answered'] + SENT < p['t'] < q['answered'] + w - EPS]
    check(not early, n + ': nothing asked of GarlicSaves while it said slow down (%s)' % early)
    check(len(F.jobs) <= garlic.DERIVE_JOBS, n + ': at most %d jobs (%d)' % (garlic.DERIVE_JOBS, len(F.jobs)))
    check(overlap(F) <= garlic.DERIVE_RUNNING, n + ': at most %d jobs at once (%d)' % (garlic.DERIVE_RUNNING, overlap(F)))
    pause = min(garlic.POLL_FIRST, garlic.RETRY_FIRST) - 0.05
    close = [b['t'] - a['t'] for jid in F.jobs for qs in [[q for q in F.reqs if q['jid'] == jid]] for a, b in zip(qs, qs[1:])
             if not (a['kind'] == 'status' and b['kind'] == 'result') and b['t'] - a['t'] < pause]
    check(not close, n + ': no request about a job sooner than %.2f s after the last (%s)' % (pause, close))
    late = [q['kind'] for q in F.reqs if q['t'] > r.t1 + 0.5]
    check(not late, n + ': nothing asked of GarlicSaves after derive returned (%s)' % late)
    if isinstance(r.out, garlic.GarlicError):
        check(r.dt <= garlic.DERIVE_TIMEOUT + 0.7, n + ': gave up within the deadline (%.1f s)' % r.dt)
    # GarlicSaves turned a new job down (here or just before): RATE_WINDOW s, or its Retry-After when longer, without
    # any new job but the derive's first (its attempts until one is made)
    made = next((i for i, q in enumerate(posts) if q.get('code') == 200), len(posts))
    windows = [(q['answered'], max(garlic.RATE_WINDOW, q.get('ra') or 0)) for q in r.before + posts if q.get('code') == 429]
    early = ['%.2f s after' % (p['t'] - a) for p in posts[made + 1:] for a, w in windows if a < p['t'] < a + w - EPS]
    check(not early, n + ': no job but the first while GarlicSaves lately turned a new job down (%s)' % early)
    # keys.log: one line, fixed words and numbers
    m = r.line()
    check(m is not None, n + ': one line in keys.log, in its usual form (%s)' % r.keys)
    if m:
        check((m.group('res') == 'ok') == isinstance(r.out, bytes), n + ': keys.log says ok exactly when the key came (%s)' % m.group('res'))
        check(m.group('why') is None or WHY.fullmatch(m.group('why')), n + ': keys.log says why in its own words (%s)' % m.group('why'))
        made_now, asked = int(m.group('jobs')), int(m.group('asked') or 0)      # asked: no answer yet, GarlicSaves may make them
        check(made_now <= len(F.jobs) <= made_now + asked, n + ': keys.log counts the jobs made (%s, %d)' % (m.group('jobs'), len(F.jobs)))
        check(asked <= len([q for q in posts if q.get('code') is None or q['answered'] > r.t1 - 0.05]),
              n + ': keys.log counts as asked only requests still unanswered when it ended (%s)' % r.keys)
        check(abs(float(m.group('secs')) - r.dt) <= 0.3, n + ': keys.log has the time it took (%s s, %.2f s)' % (m.group('secs'), r.dt))
    check(not any(re.search('[0-9a-fA-F]{8}', k) or 'test-key' in k for k in r.keys),
          n + ': keys.log holds no key, handshake value, worker key or job id (%s)' % r.keys)


# ---------------- 1. the key comes ----------------
print('derive against a fake GarlicSaves:', flush=True)
r = derive('fast key')
check(r.out == r.key(0), 'fast key: the key of the job')
check(len(r.of('create')) == 1 and len(r.of('status')) == 1 and len(r.of('result')) == 1, 'fast key: one job, one status, one result request')
check(r.dt < 1.5 and not r.notes, 'fast key: quick and quiet (%.2f s, %s)' % (r.dt, r.notes))
m, done = r.line(), r.said(0, 'done')
check(m and m.group('res') == 'ok' and m.group('jobs') == '1' and m.group('hedge') == 'hedge no' and m.group('qs') and done
      and abs(float(m.group('qs')) - (done[0]['answered'] - r.fake.job(0)['made'])) <= 0.2,
      'fast key: keys.log: ok, 1 job, no hedge, queued until the status said done (%s)' % r.keys)

# ---------------- 2. GarlicSaves stalls or answers badly: the same job is asked again ----------------
# 2026-11-30 21:35: one status request timed out (curl 28) -> the job was dropped -> a new one -> 3 jobs -> no key
r = derive('a status request stalls past the request limit, then done', plans=[{'status': ['running', ('stall', 4, 'running'), 'done']}])
check(r.out == r.key(0), 'stall: the key of the same job')
check(len(r.of('create')) == 1, 'stall: no second job (%d)' % len(r.of('create')))
check(len(r.of('status', 0)) == 3, 'stall: that job asked again after the timeout (%d)' % len(r.of('status', 0)))
check(len(r.stalls()) == 1 and 'timed out' in r.stalls()[0], 'stall: logged once, plainly (%s)' % r.notes)
check(r.dt < garlic.READ_LIMIT + 1.5, 'stall: a stalled request costs READ_LIMIT, not more (%.1f s)' % r.dt)

r = derive('GarlicSaves slow but working: each request takes longer than the first limit',
           plans=[{'status': [('stall', 1.0, 'running'), ('stall', 1.0, 'done')], 'result': [('stall', 1.0, 'key')]}], READ_LIMIT=0.8)
check(r.out == r.key(0) and len(r.of('create')) == 1, 'slow GarlicSaves: still read, the key of the same job (%r)' % r.out)
check((len(r.of('status', 0)), len(r.of('result', 0))) == (2, 1),
      'slow GarlicSaves: after one timeout the limit grows and stays while answers are slow (%d status, %d result)'
      % (len(r.of('status', 0)), len(r.of('result', 0))))

r = derive('5xx, Cloudflare pages and a 429 on status requests, then done',
           plans=[{'status': ['running', ('html', 502), ('html', 502), ('html', 503), ('json', 500, {'error': 'internal error'}),
                              ('429', 0), 'done']}])
check(r.out == r.key(0) and len(r.of('create')) == 1, 'bad answers: the key of the same job, no second job')
check(len(r.stalls()) == 1, 'bad answers: logged once (%s)' % r.notes)
st = [q['t'] for q in r.of('status', 0)]
waits = [b - a for a, b in zip(st[1:5], st[2:6])]
check(all(w >= garlic.RETRY_FIRST - 0.05 for w in waits) and waits[-1] >= garlic.RETRY_MAX - 0.05,
      'bad answers: backing off from RETRY_FIRST to RETRY_MAX (%s)' % ['%.2f' % w for w in waits])
check(len(st) == 7 and st[6] - st[5] >= garlic.CALM_FIRST - EPS and any('busy (rate limit)' in m for m in r.notes),
      'bad answers: a 429 (Retry-After 0) holds the next request CALM_FIRST s, logged (%s)' % r.notes)

r = derive('one answer between failures does not reset the backoff',
           plans=[{'status': ['running', ('html', 502), 'running', ('html', 502), 'running', ('html', 502), 'done']}])
st = [q['t'] for q in r.of('status', 0)]
after = [st[i + 1] - st[i] for i in (1, 3, 5)] if len(st) == 7 else []
check(r.out == r.key(0) and after and after[0] >= garlic.RETRY_FIRST - 0.05 and after[2] >= after[0] + 0.25,
      'flapping: the wait after each failure keeps growing (%s)' % ['%.2f' % w for w in after])

r = derive('status requests refused for the rate limit: every job waits, no new job meanwhile',
           plans=[{'status': ['running', ('429', 1), 'running']}, {'status': ['running', ('429', None), 'done']}], HEDGE_AFTER=0.5,
           CALM_FIRST=0.5, CALM_STEP=0.3)
p, s1 = r.of('create'), r.of('status', 1) if len(r.fake.jobs) > 1 else []
first429 = r.of('status', 0)[1] if len(r.of('status', 0)) > 1 else {'answered': 0}
check(r.out == r.key(1) and len(p) == 2, 'rate-limited reads: the hedge brings the key (%r)' % r.out)
check(len(p) == 2 and p[1]['t'] >= first429['answered'] + 1 - EPS, 'rate-limited reads: the hedge waited for the Retry-After (1 s)')
check(len(s1) == 3 and s1[2]['t'] - s1[1]['answered'] >= garlic.CALM_FIRST + garlic.CALM_STEP - EPS,
      'rate-limited reads: a second refusal without Retry-After holds longer (CALM_FIRST + CALM_STEP)')
check(sum('busy (rate limit)' in m for m in r.notes) == 2, 'rate-limited reads: each refusal logged once (%s)' % r.notes)


def after_429(r, n=0):
    """The first refused (429) status request of job n and the request about that job that came next."""
    s = r.of('status', n) + r.of('result', n)
    s.sort(key=lambda q: q['t'])
    i = next((i for i, q in enumerate(s) if q.get('code') == 429), None)
    return (s[i], s[i + 1] if i + 1 < len(s) else None) if i is not None else (None, None)


# 2026-12-01 review (K5): a 429 on a read held the derive 10-30 s and could hide a key that was done right after it
r = derive('a status request refused near the deadline: read once more before it, and the key still comes',
           plans=[{'status': ['running', ('429', None), 'done']}], DERIVE_TIMEOUT=3, CALM_FIRST=5, CALM_STEP=1, CALM_MAX=5, LAST_READ=0.6)
ref, nxt = after_429(r)
check(r.out == r.key(0) and len(r.of('create')) == 1, 'late 429 on a read: the key of the job, not "no key in 3 s" (%r)' % r.out)
check(ref and nxt and r.t0 + 3 - 0.6 - EPS <= nxt['t'] <= r.t0 + 3 - 0.6 + 0.35,
      'late 429 on a read: held until LAST_READ s before the deadline, then asked again (%.2f s after the start)'
      % (nxt['t'] - r.t0 if nxt else -1))

r = derive('a status request refused with Retry-After 30: held CALM_MAX s, not 30', plans=[{'status': ['running', ('429', 30), 'done']}])
ref, nxt = after_429(r)
check(r.out == r.key(0) and ref and nxt and garlic.CALM_MAX - EPS <= nxt['t'] - ref['answered'] <= garlic.CALM_MAX + 0.35,
      'long Retry-After on a read: the next request after CALM_MAX s (%.2f s)' % (nxt['t'] - ref['answered'] if nxt else -1))

r = derive('result request fails, then works', plans=[{'status': ['done'], 'result': ['drop', ('html', 502), 'key']}])
check(r.out == r.key(0) and len(r.of('create')) == 1 and len(r.of('result', 0)) == 3, 'result fails: asked again, same job')

r = derive('result stalls past the request limit, then works', plans=[{'status': ['done'], 'result': [('stall', 3, 'key'), 'key']}])
check(r.out == r.key(0) and len(r.of('create')) == 1 and len(r.of('result', 0)) == 2, 'result stalls: asked again, same job')

r = derive('the only job is done, its result is slow to come: no second host',
           plans=[{'status': ['done'], 'result': [('stall', 1.2, 'key')]}], HEDGE_AFTER=0.5)
check(r.out == r.key(0) and len(r.of('create')) == 1 and not any('second GarlicSaves host' in m for m in r.notes),
      'done job: no hedge while only its result is left (%d jobs, %s)' % (len(r.of('create')), r.notes))

r = derive('malformed result (39 bytes), then the key', plans=[{'status': ['done'], 'result': ['short', 'key']}])
check(r.out == r.key(0) and len(r.of('result', 0)) == 2 and len(r.of('create')) == 1, 'malformed: not taken as a key, asked again')

r = derive('malformed result every time: that job counts as failed', plans=[{'status': ['done'], 'result': ['short']}, {'status': ['done']}])
check(r.out == r.key(1) and len(r.of('result', 0)) == garlic.MALFORMED_MAX and len(r.of('create')) == 2,
      'malformed every time: replaced after %d tries' % garlic.MALFORMED_MAX)

# ---------------- 3. a job ends without a key: it may be replaced; a hiccup is not the end ----------------
r = derive('failed job is replaced', plans=[{'status': ['running', ('failed', 'host went away')]}, {'status': ['done']}])
check(r.out == r.key(1) and len(r.of('create')) == 2, 'failed: a second job brings the key')
check(any('job failed: host went away' in m for m in r.notes), 'failed: logged with the reason (%s)' % r.notes)

r = derive('job GarlicSaves no longer knows (404) is replaced', plans=[{'status': ['running', NOT_FOUND]}, {'status': ['done']}])
gone = [q for q in r.of('status', 0) if q.get('code') == 404]
check(r.out == r.key(1) and len(r.of('create')) == 2, '404: a second job brings the key')
check(len(gone) >= garlic.GONE_TRIES and r.of('create')[1]['t'] - gone[0]['answered'] >= garlic.GONE_SPAN - EPS,
      '404: dropped only after %d answers over GONE_SPAN s (%d)' % (garlic.GONE_TRIES, len(gone)))

r = derive('404 and 403 hiccups, also on the first request: the job is kept',
           plans=[{'status': [NOT_FOUND, 'running', 'running', ('json', 403, {'error': 'Forbidden'}), NOT_FOUND, NOT_FOUND, 'done']}])
check(r.out == r.key(0) and len(r.of('create')) == 1, 'hiccups: the key of the same job, no second job (%r)' % r.out)

r = derive('404 pages from in front of GarlicSaves (not its JSON): the job is kept',
           plans=[{'status': [('html', 404), ('html', 404), ('html', 404), ('html', 404), 'done']}])
check(r.out == r.key(0) and len(r.of('create')) == 1, 'HTML 404: the key of the same job, no second job (%r)' % r.out)

r = derive('three jobs at most', plans=[{'status': ['running', ('failed', 'no host')]}])
check(r.failed('job failed: no host') and len(r.of('create')) == 3, 'three jobs: then a GarlicError with the reason (%s)' % r.out)
check(r.dt < 4, 'three jobs: gives up when nothing is left to try, not at the deadline (%.1f s)' % r.dt)
check(r.line() and r.line().group('why') == 'job failed' and 'no host' not in r.keys[0],
      'three jobs: keys.log says job failed, in its own words (%s)' % r.keys)

r = derive('two jobs at once at most: slow first job, failing hedge, its replacement',
           plans=[{'status': ['running']}, {'status': ['running', ('failed', 'bad host')]}, {'status': ['running']}],
           HEDGE_AFTER=1, DERIVE_TIMEOUT=3)
check(r.failed('no key from GarlicSaves in 3 s') and len(r.of('create')) == 3 and overlap(r.fake) == 2,
      'two at once: the failed hedge is replaced while the first still works, never three (%s)' % r.out)
check(sum(SLOW_LINE in m for m in r.notes) == 1, 'two at once: the hedge is logged, once, as a slow helper (%s)' % r.notes)
check(r.line() and r.line().group('hedge') == 'hedge sent' and r.line().group('why') == 'no key in 3 s',
      'two at once: keys.log: no key in 3 s, hedge sent (%s)' % r.keys)

# ---------------- 4. new jobs: network errors, 5xx, rate limits, a refused key ----------------
r = derive('network error on a new job: sent again, not counted as a job', creates=['drop', 'ok'],
           plans=[{'status': ['running', ('failed', 'x')]}, {'status': ['running', ('failed', 'y')]}, {'status': ['done']}])
check(r.out == r.key(2) and len(r.of('create')) == 4 and len(r.fake.jobs) == 3, 'network on create: still three jobs after it')
check(any('did not take the key job' in m for m in r.notes), 'network on create: logged (%s)' % r.notes)

r = derive('Cloudflare 502 page on a new job: sent again', creates=[('html', 502), 'ok'])
check(r.out == r.key(0) and len(r.of('create')) == 2, '502 on create: the second attempt brings the key')

r = derive('four attempts at a new job at most, further and further apart', creates=['drop'], JOB_GAP=0.4)
p = [q['t'] for q in r.of('create')]
gaps = [b - a for a, b in zip(p, p[1:])]
check(r.failed('did not take the key job') and len(p) == 4 and not r.fake.jobs, 'four attempts: then a GarlicError (%s)' % r.out)
check(len(gaps) == 3 and all(g >= w - EPS for g, w in zip(gaps, (0.4, 0.8, 1.6))),
      'four attempts: JOB_GAP, then 2 and 4 times that apart (%s)' % ['%.2f' % g for g in gaps])
check(r.line() and (r.line().group('why'), r.line().group('jobs'), r.line().group('queue')) == ('job not taken', '0', '-'),
      'four attempts: keys.log: job not taken, no job, no queue time (%s)' % r.keys)

r = derive('429 on a new job, twice: waited out once, then GarlicRateLimited', creates=[('429', 1)])
p = r.of('create')
check(isinstance(r.out, garlic.GarlicRateLimited) and len(p) == 2, 'rate limit: GarlicRateLimited after 2 requests (%r)' % r.out)
check(r.waits == [1, 0] and p[1]['t'] - p[0]['t'] >= 1 - EPS, 'rate limit: the 1 s asked for was waited out, with the countdown (%s)' % r.waits)
check(getattr(r.g, 'rate_limited_at', 0) > 0, 'rate limit: noted for the page (rate_limited_at)')
check(r.line() and r.line().group('why') == 'rate limited (retry after 1 s)', 'rate limit: keys.log says so, with the wait asked for (%s)' % r.keys)

r = derive('429 on a new job, once: waited out, then the key', creates=[('429', 1), 'ok'])
check(r.out == r.key(0) and len(r.of('create')) == 2 and r.waits == [1, 0], 'rate limit once: key after the wait')

r = derive('429, then a 502, then 429 again: one wait per derive', creates=[('429', 1), ('html', 502), ('429', 1)])
check(isinstance(r.out, garlic.GarlicRateLimited) and len(r.of('create')) == 3 and r.waits == [1, 0],
      'rate limit per derive: the second refusal is not waited out again (%r, %d requests, %s)' % (r.out, len(r.of('create')), r.waits))

r = derive('429 asking for more than WAIT_MAX', creates=[('429', 600)])
check(isinstance(r.out, garlic.GarlicRateLimited) and len(r.of('create')) == 1 and r.waits == [] and r.dt < 1,
      'long rate limit: GarlicRateLimited at once, no wait (%r)' % r.out)

r = derive('Cloudflare 429 page on a new job counts as a rate limit', creates=[('html429', 1)])
check(isinstance(r.out, garlic.GarlicRateLimited) and len(r.of('create')) == 2 and r.waits == [1, 0],
      'Cloudflare 429: waited out once, then GarlicRateLimited (%r)' % r.out)

r = derive('429 on the hedge: the first job still brings the key', creates=['ok', ('429', 1)],
           plans=[{'status': ['running'] * 7 + ['done']}], HEDGE_AFTER=0.5)
check(r.out == r.key(0) and len(r.of('create')) == 3 and len(r.fake.jobs) == 1, 'rate limit on the hedge: key from the first job (%r)' % r.out)

r = derive('a job fails while the hedge waits out a rate limit: no new job inside that wait', creates=['ok', ('429', 2), 'ok'],
           plans=[{'status': ['running', 'running', 'running', ('failed', 'host went away')]}, {'status': ['done']}], HEDGE_AFTER=0.5)
p = r.of('create')
check(r.out == r.key(1) and len(p) == 3 and p[2]['t'] >= p[1]['answered'] + 2 - EPS,
      'rate limit while a job fails: the replacement only after the wait (%r)' % r.out)

r = derive('the key is refused while the hedge waits out a rate limit: nothing more is sent', creates=['ok', ('429', 3)],
           plans=[{'status': ['running', 'running', 'running', ('json', 401, {'error': 'Invalid API key'})]}], HEDGE_AFTER=0.5)
check(r.failed('Invalid API key') and len(r.of('create')) == 2 and r.dt < 2 and r.waits == [3, 0],
      'refused key during a wait: the wait ends, no new job, GarlicError at once (%r, %.1f s, %s)' % (r.out, r.dt, r.waits))

# 2026-12-01 review: a refused second job is sent again only when it still helps (K1 window, then K2), and keys.log
# counts every second request that went out
r = derive('the second job refused (429, Retry-After 1): asked again only once RATE_WINDOW is over',
           creates=['ok', ('429', 1), 'ok'], plans=[{'status': ['running']}, {'status': ['done']}], HEDGE_AFTER=0.5, RATE_WINDOW=3.0)
p = r.of('create')
check(r.out == r.key(1) and len(p) == 3 and p[2]['t'] >= p[1]['answered'] + 3.0 - EPS,
      'refused second job: sent again after RATE_WINDOW, not after its Retry-After (%s s after the refusal)'
      % ('%.2f' % (p[2]['t'] - p[1]['answered']) if len(p) > 2 else '-'))
check(r.line() and r.line().group('hedge') == 'hedge sent', 'refused second job: keys.log: hedge sent (%s)' % r.keys)

r = derive('the second job refused, then the first goes back to GarlicSaves\' queue: not sent again beside it',
           creates=['ok', ('429', 1), 'ok'], plans=[{'status': ['running'] * 4 + ['queued'] * 16 + ['done']}, {'status': ['done']}],
           HEDGE_AFTER=0.5, RATE_WINDOW=3.0)
check(r.out == r.key(0) and len(r.of('create')) == 2 and len(r.fake.jobs) == 1,
      'refused second job, first queued again: no second job beside it (%r, %d requests)' % (r.out, len(r.of('create'))))
check(any('back in GarlicSaves\' queue: not sending a second request' in m for m in r.notes), 'refused second job, first queued again: logged (%s)' % r.notes)
check(r.line() and r.line().group('hedge') == 'hedge tried, no job', 'refused second job, first queued again: keys.log: hedge tried, no job (%s)' % r.keys)

# 2026-12-01 (0.3.2, no-key item): this check failed once in a full run, keys.log saying "jobs 1 | hedge asked": the
# refusal had been answered (no "+1 asked"), but garlic.py counted a refused second request as tried only once its
# Retry-After had been waited out, so a key that came during that wait was logged "hedge asked" or "hedge tried, no job"
# depending on which thread ran first, in real use too. garlic.py now counts the answer as it comes. The scenario also
# took for granted that the refusal is answered before the key comes: the key is now held back until the derive is
# waiting the refusal out (waiting_out), and the next case has the waiting thread run on late.
gate = threading.Event()
r = derive('the second job refused (429) and the key comes while that is waited out: keys.log says it was tried',
           creates=['ok', ('429', 2)], plans=[{'status': ['running'] * 5 + [('when', gate, 'done')]}], HEDGE_AFTER=0.5,
           before=waiting_out(gate))
check(r.out == r.key(0) and len(r.of('create')) == 2 and r.line() and r.line().group('hedge') == 'hedge tried, no job'
      and r.line().group('jobs') == '1', 'refused second job, key meanwhile: keys.log: 1 job, hedge tried, no job (%s)' % r.keys)

gate = threading.Event()
r = derive('the same, and the thread waiting that refusal out runs on only 0.5 s after the key came: keys.log the same',
           creates=['ok', ('429', 2)], plans=[{'status': ['running'] * 5 + [('when', gate, 'done')]}], HEDGE_AFTER=0.5,
           before=waiting_out(gate, late=0.5))
check(r.out == r.key(0) and len(r.of('create')) == 2 and r.line() and r.line().group('hedge') == 'hedge tried, no job'
      and r.line().group('jobs') == '1' and not r.line().group('asked') and r.waits == [2, 0],
      'refused second job, key meanwhile, its thread late: keys.log: 1 job, hedge tried, no job (%s, %s)' % (r.keys, r.waits))

# Control: garlic.py as it was before (backups\before-0.3.2-merge\engine\garlic.py, the same as 0.3.1's) writes that
# late case as "hedge asked", although the second request had been answered (refused) before the key came.
OLD_GARLIC = os.path.join(HERE, '..', 'backups', 'before-0.3.2-merge', 'engine', 'garlic.py')
if os.path.isfile(OLD_GARLIC):
    old_garlic = types.ModuleType('garlic_before_no_key')
    old_garlic.__file__ = OLD_GARLIC
    with open(OLD_GARLIC, encoding='utf-8') as f:
        exec(compile(f.read(), OLD_GARLIC, 'exec'), old_garlic.__dict__)     # not imported: nothing is written beside it
    clock.wear(old_garlic)
    garlic, new_garlic = old_garlic, garlic             # derive(), use() and audit() use the module named garlic
    try:
        gate = threading.Event()
        r = derive('control: garlic.py before the fix, the same late thread', creates=['ok', ('429', 2)],
                   plans=[{'status': ['running'] * 5 + [('when', gate, 'done')]}], HEDGE_AFTER=0.5, before=waiting_out(gate, late=0.5))
    finally:
        garlic = new_garlic
    check(r.out == r.key(0) and r.line() and r.line().group('hedge') == 'hedge asked' and r.line().group('jobs') == '1'
          and not r.line().group('asked'),
          'control: garlic.py before the fix logs that case "hedge asked", the refusal already answered (%s)' % r.keys)
else:
    print('  control skipped: %s is not there' % OLD_GARLIC, flush=True)

r = derive('the second job\'s request is slow to answer and the key comes meanwhile: keys.log counts it as asked',
           creates=['ok', ('stall', 1.5, 'ok')], plans=[{'status': ['running'] * 4 + ['done']}, {'status': ['done']}], HEDGE_AFTER=0.5)
m = r.line()
check(r.out == r.key(0) and m and (m.group('jobs'), m.group('asked'), m.group('hedge')) == ('1', '1', 'hedge asked') and len(r.fake.jobs) == 2,
      'second request unanswered at the end: keys.log: jobs 1 (+1 asked), hedge asked; GarlicSaves made it later (%s, %d jobs)'
      % (r.keys, len(r.fake.jobs)))

r = derive('the second job refused late (its wait ends after the deadline), then the first fails: GarlicRateLimited at once',
           creates=['ok', ('429', 1), 'ok'], plans=[{'status': ['running'] * 6 + [('failed', 'host went away')]}, {'status': ['done']}],
           HEDGE_AFTER=0.5, RATE_WINDOW=10.0, DERIVE_TIMEOUT=6)
fail = next((q for q in r.of('status', 0) if q.get('said') == 'failed'), None)
check(isinstance(r.out, garlic.GarlicRateLimited) and fail and r.t1 - fail['answered'] < 0.8 and len(r.of('create')) == 2 and r.waits == [],
      'refused late, first fails: GarlicRateLimited soon after, not at the deadline, no wait shown (%r, %s s after the failure)'
      % (r.out, '%.2f' % (r.t1 - fail['answered']) if fail else '-'))
check(r.line() and r.line().group('why') == 'rate limited (retry after 1 s)', 'refused late, first fails: keys.log: rate limited (%s)' % r.keys)

r = derive('invalid api key on a new job: stops at once', creates=[('json', 401, {'error': 'Invalid API key'})])
check(r.failed('Invalid API key') and len(r.of('create')) == 1 and r.dt < 1, 'invalid key: GarlicError at once (%r)' % r.out)
check(r.line() and r.line().group('why') == 'key refused', 'invalid key: keys.log says key refused (%s)' % r.keys)

r = derive('invalid api key in a page that is not JSON, on a new job: stops at once',
           creates=[('text', 401, '<html><body><p>' + 'x' * 150 + '</p><p>Invalid API key</p></body></html>')])
check(r.failed('Invalid API key') and len(r.of('create')) == 1 and r.dt < 1, 'invalid key, not JSON: GarlicError at once (%r)' % r.out)

r = derive('invalid api key while asking about a job: stops at once',
           plans=[{'status': ['running', ('json', 401, {'error': 'Invalid API key'})]}])
check(r.failed('Invalid API key') and len(r.of('create')) == 1 and r.dt < 1.5, 'invalid key while polling: GarlicError at once (%r)' % r.out)

r = derive('invalid api key as plain text while asking about a job: stops at once',
           plans=[{'status': ['running', ('text', 401, 'Invalid API key')]}])
check(r.failed('Invalid API key') and len(r.of('create')) == 1 and len(r.of('status', 0)) == 2 and r.dt < 1.5,
      'invalid key as text while polling: GarlicError at once (%r)' % r.out)

r = derive('the hedge is refused (invalid api key): the first job still brings the key',
           creates=['ok', ('json', 401, {'error': 'Invalid API key'})], plans=[{'status': ['running'] * 4 + ['done']}], HEDGE_AFTER=0.5)
check(r.out == r.key(0) and len(r.of('create')) == 2, 'refused hedge: the first job is not dropped (%r)' % r.out)

r = derive('the hedge is refused (403, another reason): the first job still brings the key',
           creates=['ok', ('json', 403, {'error': 'Too many active jobs for this key'})], plans=[{'status': ['running'] * 4 + ['done']}],
           HEDGE_AFTER=0.5)
check(r.out == r.key(0) and len(r.of('create')) == 2, 'refused hedge (403): the first job is not dropped (%r)' % r.out)
check(r.line() and r.line().group('hedge') == 'hedge tried, no job', 'refused hedge (403): keys.log: hedge tried, no job (%s)' % r.keys)

r = derive('a new job refused (403, another reason): stops, keys.log says so', creates=[('json', 403, {'error': 'Too many active jobs'})])
check(r.failed('Too many active jobs') and len(r.of('create')) == 1 and r.line() and r.line().group('why') == 'new job refused (HTTP 403)',
      'refused new job (403): GarlicError at once, keys.log: new job refused (HTTP 403) (%r, %s)' % (r.out, r.keys))

# ---------------- 5. hedging and the deadline ----------------
r = derive('hedge: slow first host, fast second one', plans=[{'status': ['running']}, {'status': ['running', 'done']}], HEDGE_AFTER=1.5)
p, took = r.of('create'), r.said(0, 'running')
check(r.out == r.key(1) and len(p) == 2, 'hedge: the second job\'s key wins')
check(took and 1.5 - EPS <= p[1]['t'] - took[0]['answered'] <= 1.5 + 0.3,
      'hedge: when a helper has had the first job HEDGE_AFTER s, not before nor much later (%.2f s)' % (p[1]['t'] - took[0]['answered']))
check(max(q['t'] for q in r.of('status', 0)) <= r.t1 + 0.1, 'hedge: the first job is no longer asked about once the key came')
check(sum(SLOW_LINE in m for m in r.notes) == 1 and not any(QUEUED_LINE in m for m in r.notes),
      'hedge: logged once as a slow helper (%s)' % r.notes)
m = r.line()
check(m and m.group('hedge') == 'hedge sent' and m.group('jobs') == '2' and m.group('qs')
      and abs(float(m.group('qs')) - (took[0]['answered'] - r.fake.job(0)['made'])) <= 0.2,
      'hedge: keys.log: 2 jobs, hedge sent, the first queued until a helper took it (%s)' % r.keys)

r = derive('no second job while the first gets no answers: the hedge waits for one',
           plans=[{'status': ['running', ('html', 502), ('html', 502), ('html', 502), ('html', 502), 'running']}, {'status': ['done']}],
           HEDGE_AFTER=0.5)
s0, p = r.of('status', 0), r.of('create')
back = next((q['answered'] for q in s0[5:] if q.get('code') == 200), None)
check(r.out == r.key(1) and len(p) == 2 and back is not None and back - 0.05 <= p[1]['t'] <= back + 0.4,
      'stalled first job: the hedge is made once it answers again (%r)' % r.out)

r = derive('a request of the first job waits long for its answer: the hedge waits for that answer',
           plans=[{'status': ['running', ('stall', 1.2, 'running'), 'running']}, {'status': ['done']}], HEDGE_AFTER=0.8)
s0, p = r.of('status', 0), r.of('create')
check(r.out == r.key(1) and len(p) == 2 and len(s0) >= 2 and s0[1]['answered'] - 0.05 <= p[1]['t'] <= s0[1]['answered'] + 0.3,
      'slow answer: no second job while a request of the first waits for its answer, then at once (%r)' % r.out)

r = derive('no hedge for a job that replaced a failed one', plans=[{'status': ['running', ('failed', 'x')]}, {'status': ['running'] * 3 + ['done']}],
           HEDGE_AFTER=1)
check(r.out == r.key(1) and len(r.of('create')) == 2, 'no hedge after a replacement (%d jobs)' % len(r.of('create')))

r = derive('deadline with a slow host', plans=[{'status': ['running']}], DERIVE_TIMEOUT=2, HEDGE_AFTER=0.8)
check(r.failed('no key from GarlicSaves in 2 s') and 2 - EPS <= r.dt <= 2.6, 'deadline: GarlicError at 2 s (%.2f s, %s)' % (r.dt, r.out))
check(len(r.of('create')) == 2, 'deadline: the slow host got a second one alongside')
check(r.line() and r.line().group('why') == 'no key in 2 s' and r.line().group('hedge') == 'hedge sent',
      'deadline: keys.log: no key in 2 s, hedge sent (%s)' % r.keys)

r = derive('deadline while every status request stalls', plans=[{'status': ['running', ('stall', 10, 'running')]}], DERIVE_TIMEOUT=2)
check(r.failed('no key from GarlicSaves in 2 s') and r.dt <= 2.6, 'deadline with stalls: GarlicError at 2 s (%.2f s)' % r.dt)
check('timed out' in str(r.out) and len(r.of('create')) == 1 and len(r.stalls()) == 1, 'deadline with stalls: same job, last problem named (%s)' % r.out)

# ---------------- 5b. a second job only when a GarlicSaves helper took the first and is slow ----------------
# GarlicSaves (2026-11-30): "the queue is so long that by the time a worker gets to your job, the client has already
# timed out". A job's status says queued until a helper takes it, then running: a second job beside one still queued
# would only wait in the same queue.
r = derive('the only job waits in GarlicSaves\' queue: no second job, however long', plans=[{'status': ['queued'] * 8 + ['done']}],
           HEDGE_AFTER=0.5)
done = r.said(0, 'done')
check(r.out == r.key(0) and len(r.of('create')) == 1, 'queued: no second job while the first waits for a helper (%d jobs)' % len(r.of('create')))
check(sum(QUEUED_LINE in m for m in r.notes) == 1 and not any(SLOW_LINE in m or OLD_HEDGE_LINE in m for m in r.notes),
      'queued: "still queued at GarlicSaves, not sending a second request", logged once (%s)' % r.notes)
m = r.line()
check(m and m.group('hedge') == 'hedge no (still queued)' and m.group('qs') and done
      and abs(float(m.group('qs')) - (done[0]['answered'] - r.fake.job(0)['made'])) <= 0.2,
      'queued: keys.log: hedge no (still queued), queued until it was done (%s)' % r.keys)

r = derive('a helper takes the job, then is slow: a second job HEDGE_AFTER s after it took it',
           plans=[{'status': ['queued'] * 4 + ['running']}, {'status': ['done']}], HEDGE_AFTER=0.8)
p, took = r.of('create'), r.said(0, 'running')
check(r.out == r.key(1) and len(p) == 2 and took and took[0]['answered'] + 0.8 - EPS <= p[1]['t'] <= took[0]['answered'] + 0.8 + 0.35,
      'taken, slow: the second job HEDGE_AFTER s after a helper took the first (%s s)'
      % ('%.2f' % (p[1]['t'] - took[0]['answered']) if took and len(p) > 1 else '-'))
check(sum(QUEUED_LINE in m for m in r.notes) == 1 and sum(SLOW_LINE in m for m in r.notes) == 1,
      'taken, slow: both cases logged, once each (%s)' % r.notes)
m = r.line()
check(m and m.group('hedge') == 'hedge sent' and m.group('qs') and took
      and abs(float(m.group('qs')) - (took[0]['answered'] - r.fake.job(0)['made'])) <= 0.2,
      'taken, slow: keys.log: hedge sent, the first job queued until a helper took it (%s)' % r.keys)

r = derive('the status says processing (another word for running): the same rule',
           plans=[{'status': ['queued'] * 3 + [('json', 200, {'job_id': 'x', 'status': 'processing'})]}, {'status': ['done']}],
           HEDGE_AFTER=0.8)
p, took = r.of('create'), r.said(0, 'processing')
check(r.out == r.key(1) and len(p) == 2 and took and took[0]['answered'] + 0.8 - EPS <= p[1]['t'] <= took[0]['answered'] + 0.8 + 0.35,
      'processing: the second job HEDGE_AFTER s after a helper took the first (%s s)'
      % ('%.2f' % (p[1]['t'] - took[0]['answered']) if took and len(p) > 1 else '-'))
check(sum(SLOW_LINE in m for m in r.notes) == 1, 'processing: logged as a slow helper (%s)' % r.notes)
check([garlic._phase(s) for s in ('queued', ' Running ', 'PROCESSING', 'done', 'failed', 'assigned', '', None, 5)]
      == ['queued', 'picked', 'picked', None, None, None, None, None, None],
      'statuses: queued waits for a helper, running or processing (any case) has one, anything else does not say')

r = derive('a helper takes the job and brings the key within HEDGE_AFTER: no second job',
           plans=[{'status': ['queued'] * 3 + ['running', 'done']}], HEDGE_AFTER=1.2)
check(r.out == r.key(0) and len(r.of('create')) == 1, 'taken, quick: no second job, though the job was made HEDGE_AFTER s ago (%d jobs)'
      % len(r.of('create')))

r = derive('a helper gives the job back (queued again): no second job while it waits again',
           plans=[{'status': ['running'] + ['queued'] * 6 + ['done']}], HEDGE_AFTER=0.6)
check(r.out == r.key(0) and len(r.of('create')) == 1, 'queued again: no second job (%d jobs)' % len(r.of('create')))
check(r.line() and r.line().group('hedge') == 'hedge no (still queued)', 'queued again: keys.log: hedge no (still queued) (%s)' % r.keys)

r = derive('a helper takes the job, gives it back, another takes it: the second job HEDGE_AFTER s after the second pick-up',
           plans=[{'status': ['running'] + ['queued'] * 5 + ['running']}, {'status': ['done']}], HEDGE_AFTER=1.0)
s0, p = r.of('status', 0), r.of('create')
again = next((q for q in s0[1:] if q.get('said') == 'running'), None)
check(r.out == r.key(1) and len(p) == 2 and again and again['answered'] + 1.0 - EPS <= p[1]['t'] <= again['answered'] + 1.0 + 0.35,
      'taken again: the second job HEDGE_AFTER s after the second pick-up, not at once (%s s)'
      % ('%.2f' % (p[1]['t'] - again['answered']) if again and len(p) > 1 else '-'))

r = derive('a status that says neither queued nor running: the second job as before, HEDGE_AFTER s after the first was made',
           plans=[{'status': [('json', 200, {'job_id': 'x', 'status': 'assigned'})]}, {'status': ['done']}], HEDGE_AFTER=1.0)
p = r.of('create')
check(r.out == r.key(1) and len(p) == 2 and 1.0 - EPS <= p[1]['t'] - p[0]['t'] <= 1.0 + 0.35,
      'unknown status: the second job HEDGE_AFTER s after the first was made (%s s)' % ('%.2f' % (p[1]['t'] - p[0]['t']) if len(p) > 1 else '-'))
check(sum(OLD_HEDGE_LINE in m for m in r.notes) == 1 and not any(QUEUED_LINE in m or SLOW_LINE in m for m in r.notes),
      'unknown status: logged as before (%s)' % r.notes)
check(r.line() and r.line().group('queue') == '?', 'unknown status: keys.log: queue time unknown (%s)' % r.keys)

r = derive('no status at all, neither on the new job nor after: as before', creates=['bare'],
           plans=[{'status': [('json', 200, {'job_id': 'x'})]}, {'status': [('json', 200, {'job_id': 'y', 'status': 'done'})]}],
           HEDGE_AFTER=1.0)
p = r.of('create')
check(r.out == r.key(1) and len(p) == 2 and 1.0 - EPS <= p[1]['t'] - p[0]['t'] <= 1.0 + 0.35,
      'no status: the second job HEDGE_AFTER s after the first was made (%s s)' % ('%.2f' % (p[1]['t'] - p[0]['t']) if len(p) > 1 else '-'))

r = derive('the second job\'s replacement is not made beside one still queued',
           plans=[{'status': ['running'] * 6 + [('failed', 'host went away')]}, {'status': ['queued'] * 8 + ['done']}, {'status': ['done']}],
           HEDGE_AFTER=0.5)
check(r.out == r.key(1) and len(r.of('create')) == 2,
      'replacement: none beside the second job while it is queued; that job brings the key (%r, %d jobs)' % (r.out, len(r.of('create'))))

r = derive('still queued at the deadline', plans=[{'status': ['queued']}], DERIVE_TIMEOUT=2, HEDGE_AFTER=0.5)
m = r.line()
check(r.failed('no key from GarlicSaves in 2 s') and len(r.of('create')) == 1, 'queued to the end: one job, GarlicError at 2 s (%s)' % r.out)
check(m and m.group('why') == 'no key in 2 s' and m.group('hedge') == 'hedge no (still queued)' and m.group('qmore')
      and 1.7 <= float(m.group('qmore')) <= 2.3, 'queued to the end: keys.log: still queued after about 2 s (%s)' % r.keys)

# ---------------- 5c. no job but the first while GarlicSaves lately turned a new job down ----------------
r = derive('GarlicSaves turned a new job down just before: the first job goes, a second one only after RATE_WINDOW',
           plans=[{'status': ['running']}, {'status': ['done']}], before=refused_before(), HEDGE_AFTER=0.3, RATE_WINDOW=2.0)
a, p = r.before[0]['answered'], r.of('create')
check(p and p[0]['t'] - a < 0.5, 'refused before: the first job is not held (%.2f s after)' % (p[0]['t'] - a if p else -1))
check(r.out == r.key(1) and len(p) == 2 and a + 2.0 - EPS <= p[1]['t'] <= a + 2.0 + 0.4,
      'refused before: the second job only once RATE_WINDOW has passed (%s s)' % ('%.2f' % (p[1]['t'] - a) if len(p) > 1 else '-'))
check(sum(RATE_LINE in m for m in r.notes) == 1, 'refused before: logged once (%s)' % r.notes)

r = derive('GarlicSaves turned a new job down just before: a failed job\'s replacement waits too',
           plans=[{'status': ['running', ('failed', 'host went away')]}, {'status': ['done']}], before=refused_before(), RATE_WINDOW=2.0)
a, p = r.before[0]['answered'], r.of('create')
check(r.out == r.key(1) and len(p) == 2 and a + 2.0 - EPS <= p[1]['t'] <= a + 2.0 + 0.4,
      'refused before: the replacement only once RATE_WINDOW has passed (%s s)' % ('%.2f' % (p[1]['t'] - a) if len(p) > 1 else '-'))

r = derive('a Retry-After longer than RATE_WINDOW holds the second job that long',
           plans=[{'status': ['running']}, {'status': ['done']}], before=refused_before(3), HEDGE_AFTER=0.3, RATE_WINDOW=1.0)
a, p = r.before[0]['answered'], r.of('create')
check(r.out == r.key(1) and len(p) == 2 and a + 3 - EPS <= p[1]['t'] <= a + 3 + 0.4,
      'Retry-After 3 s: the second job after 3 s (%s s)' % ('%.2f' % (p[1]['t'] - a) if len(p) > 1 else '-'))

r = derive('its own first job refused: sent again after the Retry-After, a second job only after RATE_WINDOW',
           creates=[('429', 1), 'ok'], plans=[{'status': ['running']}, {'status': ['done']}], HEDGE_AFTER=0.3, RATE_WINDOW=2.5)
p = r.of('create')
check(len(p) == 3 and 1 - EPS <= p[1]['t'] - p[0]['answered'] <= 1 + 0.4,
      'own refusal: the first job sent again after its Retry-After, not held for RATE_WINDOW (%s)' % ['%.2f' % (q['t'] - p[0]['answered']) for q in p])
check(r.out == r.key(1) and len(p) == 3 and p[2]['t'] >= p[0]['answered'] + 2.5 - EPS,
      'own refusal: the second job only once RATE_WINDOW has passed (%r)' % r.out)

r = derive('the key comes while the second job is held: it never goes out',
           plans=[{'status': ['running'] * 4 + ['done']}], before=refused_before(), HEDGE_AFTER=0.3, RATE_WINDOW=4.0)
check(r.out == r.key(0) and len(r.of('create')) == 1, 'held, then the key: one job only (%d)' % len(r.of('create')))
check(r.line() and r.line().group('hedge') == 'hedge no (rate limit)', 'held, then the key: keys.log: hedge no (rate limit) (%s)' % r.keys)

r = derive('GarlicSaves turned a job down for 60 s just before, then the first job fails: GarlicRateLimited at once',
           plans=[{'status': ['running', ('failed', 'host went away')]}, {'status': ['done']}], before=refused_before(60), DERIVE_TIMEOUT=6)
fail = next((q for q in r.of('status', 0) if q.get('said') == 'failed'), None)
check(isinstance(r.out, garlic.GarlicRateLimited) and fail and r.t1 - fail['answered'] < 0.8 and len(r.of('create')) == 1,
      'refused for 60 s before, first fails: GarlicRateLimited at once, not idle to the deadline (%r, %s s after the failure)'
      % (r.out, '%.2f' % (r.t1 - fail['answered']) if fail else '-'))
check(r.line() and re.fullmatch(r'rate limited \(retry after (59|60) s\)', r.line().group('why') or ''),
      'refused for 60 s before, first fails: keys.log: rate limited, retry after about 60 s (%s)' % r.keys)

r = derive('a refusal whose window is over holds nothing',
           plans=[{'status': ['running']}, {'status': ['done']}], before=refused_before(then=1.2), HEDGE_AFTER=0.3, RATE_WINDOW=1.0)
p = r.of('create')
check(r.out == r.key(1) and len(p) == 2 and p[1]['t'] - p[0]['t'] <= garlic.JOB_GAP + 0.4 and not any(RATE_LINE in m for m in r.notes),
      'window over: the second job on its usual time, nothing logged (%s s, %s)' % ('%.2f' % (p[1]['t'] - p[0]['t']) if len(p) > 1 else '-', r.notes))

# ---------------- 6. the relay: what the transfer side sees ----------------
print('OracleRelay over a real socket:', flush=True)


def relay_for(creates=('ok',), plans=({},), **consts):
    """A fake GarlicSaves and a relay to it; relay.keys gets the keys.log lines."""
    use(**consts)
    fake, lines, keys = Fake(creates, plans), [], []
    g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
    g.note, g.key_log = lines.append, keys.append
    relay = garlic.OracleRelay(g, lines.append)
    relay.keys = keys
    return fake, relay, lines


def transfer_side(port, data, hang_up_after=None):
    """As vendor/poc/dt_ppr_client.py: connect, send 32 bytes, read the answer (here: until the relay closes)."""
    taken, got, t = clock.taken, b'', clock.monotonic()
    with socket.create_connection(('127.0.0.1', port), timeout=60) as s:
        s.sendall(data)
        clock.until_taken(taken + 1)                # the relay is at work from here on
        if hang_up_after is None:
            with clock.aside():
                while True:
                    x = s.recv(64)
                    if not x:
                        break
                    got += x
            if clock.monotonic() - t > 30:          # the limit of 30 s the socket had while the clock was the real one
                raise TimeoutError('the relay took %.0f s' % (clock.monotonic() - t))
            return got
        clock.sleep(hang_up_after)
    time.sleep(0.05)                                # real, the clock stands still: the relay's socket gets to know


fake, relay, lines = relay_for(plans=[{'status': ['running', 'done']}])
got = transfer_side(relay.port, CLIENT + SERVER)
check(len(got) == 40 and got == key_of(fake.job(0)['jid']), 'relay: 32 bytes in, the 40-byte key out')
check(fake.of('create')[0]['fields'] == FIELDS, 'relay: the handshake values reach GarlicSaves as hex')
got2 = transfer_side(relay.port, SERVER + CLIENT)
check(len(got2) == 40 and got2 == key_of(fake.job(1)['jid']), 'relay: the next connection gets its own key')
check(sum('key derived in' in m for m in lines) == 2, 'relay: both logged (%s)' % lines)
check(len(relay.keys) == 2 and all(KEY_LINE.fullmatch(k) and k.startswith('key ok |') for k in relay.keys),
      'relay: one keys.log line per connection (%s)' % relay.keys)
settle(); fake.close()
print('  relay: key out; keys.log: %s' % ' / '.join(relay.keys), flush=True)

fake, relay, lines = relay_for(creates=[('json', 401, {'error': 'Invalid API key'})])
t = clock.monotonic()
got = transfer_side(relay.port, CLIENT + SERVER)
check(got == b'' and clock.monotonic() - t < 2, 'relay: closes without a byte when there is no key (%r)' % got)
check(any('key derive failed' in m and 'Invalid API key' in m for m in lines), 'relay: the refused key is in the log (%s)' % lines)
check(len(relay.keys) == 1 and relay.keys[0].startswith('key failed: key refused |'), 'relay: keys.log: key refused (%s)' % relay.keys)
settle(); fake.close()
print('  relay: no key -> closed without a byte', flush=True)

fake, relay, lines = relay_for(plans=[{'status': ['running']}], HEDGE_AFTER=1.0)
transfer_side(relay.port, CLIENT + SERVER, hang_up_after=0.6)
gone = clock.monotonic()
clock.sleep(1.6)                                    # past HEDGE_AFTER: a derive still going would have made a second job
check(len(fake.of('create')) == 1, 'relay: no new job once the transfer side hung up (%d)' % len(fake.of('create')))
check(not [q for q in fake.reqs if q['t'] > gone + 1.0], 'relay: GarlicSaves no longer asked soon after the hang-up')
check(any('no longer waits for the key' in m for m in lines), 'relay: the hang-up is in the log (%s)' % lines)
check(settle(), 'relay: job threads stopped after the hang-up')
m = KEY_LINE.fullmatch(relay.keys[0]) if len(relay.keys) == 1 else None
check(m and m.group('res') == 'cancelled: PS5 gave up' and m.group('jobs') == '1' and m.group('hedge') == 'hedge no',
      'relay: keys.log: cancelled: PS5 gave up, 1 job, no hedge (%s)' % relay.keys)
fake.close()
print('  relay: transfer side hung up -> its job dropped; keys.log: %s' % ' / '.join(relay.keys), flush=True)


class Flaky:
    """The relay's listening socket, with accept() failing once (a connection reset before it was taken)."""
    def __init__(self, real):
        self.real, self.left = real, 1

    def accept(self):
        if self.left:
            self.left -= 1
            raise ConnectionResetError(10054, 'reset before accept')
        return self.real.accept()

    def fileno(self):
        return self.real.fileno()


fake, relay, lines = relay_for()
relay.sock = Flaky(relay.sock)
taken = clock.taken
socket.create_connection(('127.0.0.1', relay.port)).close()              # sends nothing
clock.until_taken(taken + 1)
with socket.create_connection(('127.0.0.1', relay.port)) as s:          # sends too little
    s.sendall(b'x' * 10)
clock.until_taken(taken + 2)
clock.sleep(0.3)
got = transfer_side(relay.port, CLIENT + SERVER)
check(len(got) == 40 and relay.sock.left == 0, 'relay: keeps serving after a failed accept() and broken clients')
check(len(fake.of('create')) == 1, 'relay: broken clients made no job')
check(len(relay.keys) == 1, 'relay: broken clients wrote nothing to keys.log (%s)' % relay.keys)
settle(); fake.close()
print('  relay: survives a failed accept() and broken clients', flush=True)

# keys.log through app.py: the engine's Garlic writes one line per derive to DATA\logs\keys.log (a temp folder here,
# never the real data folder), with the same rotation as helpers.log
print('keys.log through app.py (temp data folder):', flush=True)
try:
    import app
except Exception as e:                              # app needs its own modules (axo_limits: cryptography)
    app = None
    check(False, 'app: imports here (%r)' % e)
if app:
    from pathlib import Path
    clock.wear(garlic)                              # Mac and Linux: app.py put its own curl runner into garlic.py
    use()
    tmp = Path(tempfile.mkdtemp(prefix='gse-keys-'))
    # 2.1.21: Velocity is on by default now; this part is of GarlicSaves' keys, so Velocity is off (a file of this test's own)
    app.VELOCITY_FILE = tmp.parent / (tmp.name + '-velocity.json')
    app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
    saved = (app.DATA, app.LOG_MAX, app.G.server, app.G.key, app.G.proxy)
    fake = Fake(plans=[{'status': ['queued', 'running', 'done']}])
    try:
        app.DATA = tmp
        app.G.server, app.G.key, app.G.proxy = fake.url, 'test-key', ''
        got = transfer_side(app.relay().port, CLIENT + SERVER)
        log = tmp / 'logs' / 'keys.log'
        text = log.read_text('utf-8') if log.is_file() else ''
        m = re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} engine=%d (key .*)\n' % os.getpid(), text)
        check(len(got) == 40 and m and KEY_LINE.fullmatch(m.group(1)) and m.group(1).startswith('key ok | '),
              'app: a relay connection writes one line to DATA\\logs\\keys.log, time and engine first (%r)' % text)
        check(not re.search('[0-9a-fA-F]{8}', m.group(1) if m else 'x' * 8) and 'test-key' not in text,
              'app: keys.log holds no key, handshake value or worker key')
        check(saved[1] == 1 << 20, 'app: log files rotate at 1 MB (LOG_MAX %d)' % saved[1])
        app.LOG_MAX = 300                           # a file over LOG_MAX moves to keys.log.1 before the next line
        for i in range(8):
            app.G.key_log('key ok | 1.0 s | jobs 1 | hedge no | queued 0.5 s')
        size = log.stat().st_size if log.is_file() else -1
        check((tmp / 'logs' / 'keys.log.1').is_file() and 0 < size <= 300 + 150,
              'app: keys.log rotates (%d bytes, keys.log.1: %s)' % (size, (tmp / 'logs' / 'keys.log.1').is_file()))
        print('  app: %s' % (m.group(1) if m else text.strip()), flush=True)
    finally:
        app.DATA, app.LOG_MAX, app.G.server, app.G.key, app.G.proxy = saved
        settle(); fake.close()
        shutil.rmtree(tmp, ignore_errors=True)

# ---------------- 7. pairing waits for the relay as long as the transfer does ----------------
print('pairing (vendor/poc/dt_pair.py) and the relay:', flush=True)
POC = os.path.join(HERE, '..', 'vendor', 'poc')
with open(os.path.join(POC, 'dt_ppr_client.py'), encoding='utf-8') as f:
    waits_for = {'dt_ppr_client.py': int(re.search(r'settimeout\((\d+)\)', f.read()).group(1))}
with open(os.path.join(POC, 'dt_pair.py'), encoding='utf-8') as f:
    m = re.search(r'^ORACLE_WAIT = (\d+)', f.read(), re.M)
waits_for['dt_pair.py'] = int(m.group(1)) if m else 30
for name, s in waits_for.items():
    check(REAL['DERIVE_TIMEOUT'] + 5 <= s, 'real: derive gives up (%d s) well before %s stops waiting for it (%d s)' % (REAL['DERIVE_TIMEOUT'], name, s))
sys.path.insert(0, os.path.join(HERE, '..', 'vendor'))
try:
    from poc import dt_pair
except ImportError as e:                            # the transfer code needs `cryptography`
    dt_pair = None
    print('  (vendor/poc cannot be imported here: %s; only its source was checked)' % e, flush=True)
if dt_pair:
    KEY = os.urandom(40)
    oracle = socket.socket()
    oracle.bind(('127.0.0.1', 0))
    oracle.listen(1)

    def answer_late():
        c, _ = oracle.accept()
        with c:
            got = b''
            while len(got) < 32:
                got += c.recv(32 - len(got))
            time.sleep(0.4)                         # the relay takes its time (GarlicSaves)
            c.sendall(KEY)

    threading.Thread(target=answer_late, daemon=True).start()
    limits = []

    class Spy:
        """The pairing side's socket to the relay, noting each read limit it sets."""
        def __init__(self, s):
            self.s = s

        def settimeout(self, t):
            limits.append(t)
            self.s.settimeout(t)

        def __getattr__(self, name):
            return getattr(self.s, name)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.s.close()

    dt_pair.socket = types.SimpleNamespace(create_connection=lambda *a, **k: Spy(socket.create_connection(*a, **k)))
    try:
        out = dt_pair.derive_receive_key('127.0.0.1', oracle.getsockname()[1], CLIENT, SERVER, time.monotonic() + 300)
    except Exception as e:
        out = e
    finally:
        dt_pair.socket = socket
        oracle.close()
    check(out == (KEY[:16], KEY[32:36]), 'pairing: the key read from the relay (%r)' % (out,))
    check(limits and min(limits) >= REAL['DERIVE_TIMEOUT'] + 5,
          'pairing: each read waits for the relay longer than derive may take, not 30 s (%s)' % limits)
    print('  pairing: waits %s s for the relay' % limits, flush=True)

# ---------------- 8. decrypt/encrypt keep their own ways; pacing ----------------
print('decrypt/encrypt job creation unchanged; pacing:', flush=True)
use()
fake = Fake(creates=[('429', 1), 'ok'], plans=[{'status': ['done']}])
g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
waits = []
g.on_wait = waits.append
tmp = tempfile.mkdtemp()
try:
    img = os.path.join(tmp, 'sdimg_SAVEDATA00')
    with open(img, 'wb') as f:
        f.write(b'\0' * 64)
    jid = g._submit({'operation': 'decrypt', 'platform': 'ps5'}, [(img, 'sdimg_SAVEDATA00')])
    check(jid == fake.job(0)['jid'] and waits == [1, 0] and len(fake.of('create')) == 2,
          '_submit: a rate limit waited out once, then the job (%s, %s)' % (jid, waits))
    check(fake.of('create')[1]['fields'].get('operation') == 'decrypt', '_submit: its own fields')
    check(g._wait(jid, timeout=10).get('status') == 'done', '_wait: the job is done')
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    fake.close()
print('  _submit and _wait', flush=True)

# A clock set back (time sync, waking from sleep) between two new jobs: the gap stays JOB_GAP, not an hour.
real_time, shift, cancel = garlic.time, [0], ClockEvent()
garlic.time = types.SimpleNamespace(time=lambda: real_time.time() - shift[0], monotonic=real_time.monotonic, sleep=real_time.sleep)
ClockThread(target=lambda: cancel.wait(3) or cancel.set(), daemon=True).start()     # a pace still waiting by then counts as held
try:
    g = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
    g._pace()
    shift[0] = 3600
    t = clock.monotonic()
    went = g._pace(cancel)
    dt = clock.monotonic() - t
finally:
    garlic.time = real_time
    cancel.set()
check(went is True and garlic.JOB_GAP - EPS <= dt <= garlic.JOB_GAP + 0.5,
      'pacing: a clock set back an hour neither holds the next job nor skips the gap (%r after %.2f s)' % (went, dt))
print('  pacing: monotonic', flush=True)

# The window after GarlicSaves turned a new job down (derive makes no job but its first meanwhile)
g = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
check(g.refused_until == 0.0, 'refusal window: none at first')
g._refused(None)
w = g.refused_until - clock.monotonic()
check(garlic.RATE_WINDOW - 0.1 <= w <= garlic.RATE_WINDOW, 'refusal window: RATE_WINDOW s without a Retry-After (%.2f s)' % w)
g._refused(30)
g._refused(None)
w = g.refused_until - clock.monotonic()
check(29.5 <= w <= 30, 'refusal window: a longer Retry-After counts, and a later shorter refusal does not cut it (%.2f s)' % w)
real_time = garlic.time
garlic.time = types.SimpleNamespace(time=lambda: real_time.time() - 3600, monotonic=real_time.monotonic, sleep=real_time.sleep)
try:
    g = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
    g._refused(None)
    w = g.refused_until - real_time.monotonic()
finally:
    garlic.time = real_time
check(garlic.RATE_WINDOW - 0.1 <= w <= garlic.RATE_WINDOW, 'refusal window: a clock set back an hour changes nothing (%.2f s)' % w)
fake = Fake(creates=[('html429', 5)])
g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
try:
    g._json(['-X', 'POST', fake.url + '/api/v1/jobs', '--form-string', 'operation=decrypt'], timeout=20)
    out = None
except garlic.GarlicError as e:
    out = e
finally:
    fake.close()
w = g.refused_until - clock.monotonic()
check(type(out) is garlic.GarlicError and 'HTTP 429' in str(out) and getattr(g, 'rate_limited_at', None) is None and 4.5 <= w <= 5,
      'refusal window: a 429 page on a decrypt still raises the same GarlicError, and holds derive\'s other jobs (%r, %.2f s)' % (out, w))
print('  refusal window: monotonic, Retry-After, any new job', flush=True)

# ---------------- 9. the real constants and the real curl command lines ----------------
print('real limits and command lines:', flush=True)
check(REAL['DERIVE_TIMEOUT'] == 170 and REAL['HEDGE_AFTER'] == 12 and REAL['JOB_GAP'] == 10, 'real: DERIVE_TIMEOUT 170, HEDGE_AFTER 12, JOB_GAP 10')
check((REAL['DERIVE_JOBS'], REAL['DERIVE_TRIES'], REAL['DERIVE_RUNNING']) == (3, 4, 2), 'real: 3 jobs, 4 attempts, 2 at once')
check((REAL['READ_CONNECT'], REAL['READ_LIMIT'], REAL['READ_LIMIT_MAX'], REAL['RETRY_FIRST'], REAL['RETRY_MAX']) == (6, 12, 30, 1.5, 5),
      'real: 6 s / 12 s per request (to 30 s), retries 1.5 s to 5 s')
check((REAL['GONE_TRIES'], REAL['GONE_SPAN'], REAL['CALM_FIRST'], REAL['CALM_STEP'], REAL['CALM_MAX'], REAL['LAST_READ']) == (3, 5, 3, 1, 5, 3),
      'real: a job is gone after 3 answers over 5 s; a refused read holds 3 s, growing by 1 s to 5 s at most, never into the last 3 s')
check(REAL['RATE_WINDOW'] == 60 and garlic.QUEUED == ('queued',) and garlic.PICKED == ('running', 'processing'),
      'real: a refused new job holds the others 60 s; statuses queued, and running or processing (as Save Garage reads them)')

use(**REAL)
seen = []
JID = '0123abcd-0000-4000-8000-000000000001'
TIMED_OUT = [0]                                     # status requests that "time out" (curl 28) before one is answered


def fake_run(cmd, **kw):
    """subprocess.run for curl, answering like GarlicSaves; records each command line."""
    seen.append((cmd, kw))
    url = next(a for a in cmd if a.startswith('http'))
    if 'POST' in cmd:
        body = {'job_id': JID, 'job_token': 'tok'}
    elif url.endswith('/result'):
        k = key_of('x')
        body = {'key1': k[:16].hex(), 'key2': k[16:32].hex(), 'nonce1': k[32:36].hex(), 'nonce2': k[36:].hex()}
    elif TIMED_OUT[0]:
        TIMED_OUT[0] -= 1
        return subprocess.CompletedProcess(cmd, 28, b'', b'curl: (28) Operation timed out after 12002 milliseconds with 0 bytes received')
    else:
        body = {'status': 'done'}
    return subprocess.CompletedProcess(cmd, 0, json.dumps(body).encode() + b'\n#gse#200 ', b'')


def opt(cmd, flag):
    return cmd[cmd.index(flag) + 1] if flag in cmd else None


real_run = garlic.subprocess.run
garlic.subprocess.run = fake_run
try:
    g = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
    out = g.derive(CLIENT.hex(), SERVER.hex())
    check(out == key_of('x'), 'real: the key through the real code path')
    post, status, result = [c for c, kw in seen[:3]]
    kws = [kw for c, kw in seen[:3]]
    check(opt(post, '-m') == '30' and '--connect-timeout' not in post and kws[0]['timeout'] == 40,
          'real: a new job: curl -m 30 and no connect limit, as before (%s)' % post[:6])
    check('X-Worker-Key: test-key' in post and 'operation=ppr_derive' in post and 'client_value=' + CLIENT.hex() in post,
          'real: a new job: the worker key and the form fields')
    check(all(opt(c, '-m') == '12' and opt(c, '--connect-timeout') == '6' and kw['timeout'] == 22 for c, kw in zip((status, result), kws[1:])),
          'real: status and result: curl -m 12, --connect-timeout 6')
    check(all('X-Job-Token: tok' in c for c in (status, result)) and status[-3].endswith('/jobs/' + JID) and result[-3].endswith('/result'),
          'real: status and result: the job token, the right URLs (%s)' % status[-3:])
    settle()
    seen.clear()
    TIMED_OUT[0] = 1
    g = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
    out = g.derive(CLIENT.hex(), SERVER.hex())
    lim = [(opt(c, '-m'), opt(c, '--connect-timeout')) for c, kw in seen[1:]]
    check(out == key_of('x') and lim == [('12', '6'), ('21', '10.5'), ('12', '6')],
          'real: after a curl timeout the next request may take 21 s (connecting 10.5 s); a quick answer brings back 12 s (%s)' % lim)
    settle()
    seen.clear()
    g2 = garlic.Garlic(server='http://127.0.0.1:9', key='test-key', proxy='')
    g2._wait(JID, timeout=10)
    g2._curl([g2.server + '/api/v1/jobs/%s/result' % JID, '-o', os.devnull])
    g2._submit({'operation': 'encrypt', 'account_id': '00', 'platform': 'ps5'}, [(os.path.join(HERE, 'garlic.py'), 'workspace.zip')])
    (w, wk), (d, dk), (s, sk) = seen
    check(opt(w, '-m') == '50' and wk['timeout'] == 60 and '--connect-timeout' not in w, '_wait: curl -m 50 as before, no connect limit')
    check(opt(d, '-m') == '310' and dk['timeout'] == 320 and '--connect-timeout' not in d, 'result download: curl -m 310 as before')
    check(opt(s, '-m') == '310' and sk['timeout'] == 320 and '--connect-timeout' not in s and '-F' in s, '_submit: curl -m 310 as before')
finally:
    garlic.subprocess.run = real_run

# ---------------- 10. the same on the real clock ----------------
# Time, threads, sockets and curl just as the editor has them, nothing of the test's clock. A busy PC may take as long as
# it likes here: these checks ask what happened and in which order, never how fast.
print('on the real clock:', flush=True)
settle()
clock.off(garlic)
check((garlic.time, garlic.threading, garlic.socket) == (time, threading, socket) and not isinstance(garlic.subprocess, Like),
      'real clock: garlic.py has the real time, threads, sockets and curl again')
use(DERIVE_TIMEOUT=120, READ_LIMIT=1.0, READ_LIMIT_MAX=30)
gate = threading.Event()
fake = Fake(plans=[{'status': [('hold', gate)]}])
g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
try:
    jid = g._json(['-X', 'POST', fake.url + '/api/v1/jobs', '--form-string', 'operation=ppr_derive'], timeout=70)['job_id']
    t = time.monotonic()
    kind, why, _ = g._ask(fake.url + '/api/v1/jobs/' + jid, 1.0)
    dt = time.monotonic() - t
finally:
    gate.set()
    fake.close()
check(kind == 'slow' and 'curl: (28)' in why and dt >= 0.9,
      'real clock: a request without an answer is ended by curl itself at its -m 1, told as slow (%s, %s, %.1f s)' % (kind, why, dt))
print('  curl gives up by itself: %s' % why, flush=True)

gate, notes, keys = threading.Event(), [], []
fake = Fake(plans=[{'status': ['queued', ('hold', gate), ('html', 502), 'running', 'done'], 'result': ['drop', 'key']}])
g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
g.note, g.key_log = notes.append, keys.append
try:
    out = g.derive(CLIENT.hex(), SERVER.hex())
except Exception as e:
    out = e
finally:
    gate.set()
    fake.close()
check(fake.job(0) and out == key_of(fake.job(0)['jid']) and len(fake.of('create')) == 1,
      'real clock: a stall, a 502 page and a dropped answer, then the key of the same job, no second job (%r, %s)' % (out, notes))
check(len(fake.of('status')) >= 5 and len(fake.of('result')) >= 2 and sum(STALL_LINE in m for m in notes) >= 1,
      'real clock: that job was asked again after each of them (%d status, %d result, %s)'
      % (len(fake.of('status')), len(fake.of('result')), notes))
check(len(keys) == 1 and KEY_LINE.fullmatch(keys[0]) and keys[0].startswith('key ok | '), 'real clock: one keys.log line, key ok (%s)' % keys)
print('  derive: %s' % ' / '.join(keys), flush=True)

fake, lines, keys = Fake(), [], []
g = garlic.Garlic(server=fake.url, key='test-key', proxy='')
g.key_log = keys.append
relay = garlic.OracleRelay(g, lines.append)
got = b''
with socket.create_connection(('127.0.0.1', relay.port), timeout=120) as s:
    s.sendall(CLIENT + SERVER)
    while len(got) < 64:
        x = s.recv(64)
        if not x:
            break
        got += x
fake.close()
check(len(got) == 40 and fake.job(0) and got == key_of(fake.job(0)['jid']) and len(fake.of('create')) == 1,
      'real clock: the relay: 32 bytes in, the 40-byte key out (%d bytes, %s)' % (len(got), lines))
print('  relay: %s' % ' / '.join(keys), flush=True)

print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
sys.exit(1 if FAILED else 0)

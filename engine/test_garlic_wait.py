# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of the 0.3.3 GarlicSaves waiting timer: the real engine/garlic.py's decrypt_many and encrypt (the clock
and step the page shows, job.garlicJob; the "still waiting" lines; ONE backup job for a stalled decrypt; logs\unlocks.log)
and app.py's two hooks for them.

  python -I engine/test_garlic_wait.py

  R  the real constants, unshrunk: STALL_AFTER 60, TELL_EVERY 30, BACKUP_EVERY 600, BACKUP_SEND_MAX 120, READ_TRIES 3,
     LOST_AFTER 60
  W  the wait, scenarios 1-38: decrypt_many and encrypt against a fake GarlicSaves that replaces subprocess.run and
     answers curl's own command lines (so _curl, _json, _create, _pace, the job tokens and curl -m run for real), on a
     fake clock (garlic.time only) that moves only when the code sleeps or a request takes time. Every run is audited: at
     most one backup job, and only while it can still help; each job's own token; one result; one unlocks.log line of
     fixed words; the page's seven fields, its stepSince going back only where documented; a "still waiting" line every
     30 s at most. The red team's probes P1-P11 are scenarios. Control: garlic.py as it was before 0.3.3 (0.3.2's, in
     backups\before-0.3.3, run with exec, never imported): the fast path asks and says exactly what it did. Added after
     the first full check (verify r1): one backup request in a whole 4- or 8-save wait; waits chained on one engine
     (BACKUP_EVERY counts from the backup request and from a wait that left a job, not from a failed one); status reads
     with no answer at all (READ_TRIES decides); a blank, null or non-text status; a 429 storm on status reads; a refused
     backup after an earlier refusal (rate_limited_at); a console that says a lower save number again (n only goes up)
  C  code identity (scenario 39): against that control only the 21 definitions of 0.3.3 changed or are new
  A  app.py: A1 its hooks at import; A2 an account job through start_job and load_account whose first GarlicSaves job
     stalls (the page infos, the job log, logs\unlocks.log in a temp data folder); A3 public_state carries job.garlicJob;
     A4 against backups\before-0.3.3: only garlic_job and unlock_line are new, the JOB literal, the two hook lines
  S  static: garlic.py never mentions axo_limits; hold_save, settle_save and axo_limits.hold/spend/refund are reached
     only from job_upload
  Z  no process and no socket: the real subprocess.run and subprocess.Popen were never called; nothing written in the
     project's own data folder or in backups\before-0.3.3 (no __pycache__)

No PS5, no LAN, no GarlicSaves, no port, no socket, no process: GarlicSaves is a fake inside this process, the data and
documents folders are temp folders. Printed: counts and check names only, never a key.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import ast, difflib, json, os, re, shutil, stat, subprocess, sys, tempfile, time, traceback, types, uuid, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                       # -I leaves the script's own folder off sys.path
sys.dont_write_bytecode = True                      # nothing is written beside the sources or into backups
os.environ['NO_PROXY'] = '*'                        # no proxy, should anything here ever be asked to use one
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]                              # this process only: no port, key service, bridge or mode from outside
ROOT = HERE.parent
BEFORE = ROOT / 'backups' / 'before-0.3.3' / 'engine'     # garlic.py and app.py as they were before 0.3.3 (0.3.2's)
FAKE_SERVER = 'http://127.0.0.1:9'                  # the only GarlicSaves anything here knows; the fake answers for it
TMP = Path(tempfile.mkdtemp(prefix='gse-garlicwait-'))
os.environ['GSE_DOCUMENTS'] = str(TMP / 'documents')  # documents_dir(): never the real Documents
PASSED, FAILED = [], []


def names_and_times(root):
    """{relative path: (is a folder, modified time in ns)} of `root` and everything in it: names and times only, never a
    file's content (the project's data folder may hold a user's files)."""
    root, out = Path(root), {}
    if not root.is_dir():
        return out
    for p in [root, *root.rglob('*')]:
        try:
            st = p.lstat()
        except OSError:
            continue
        out[p.relative_to(root).as_posix()] = (stat.S_ISDIR(st.st_mode), st.st_mtime_ns)
    return out


DATA_BEFORE, BACKUPS_BEFORE = names_and_times(ROOT / 'data'), names_and_times(BEFORE.parent)     # Z, before anything ran

# ---- Z: no process and no socket. The fakes below answer every curl command line; nothing else may start ----
REAL_RUN, REAL_POPEN = subprocess.run, subprocess.Popen     # put back at the end (main)
CALLED = []         # the real subprocess.run or subprocess.Popen asked for: the program's name only (a command line may hold a key)
STRAY = []          # a fake asked for anything but curl's command line for the fake GarlicSaves: the program's name only
AUDITED = []        # audit events of a program started or ended, or of a socket, while this file ran
ROUTES = []         # app.same_subnet asked (stubbed in A: public_state must look up no route to the PS5 port 1006)
CURL_KW = ('capture_output', 'timeout', 'creationflags')    # what garlic's _curl passes to subprocess.run
PROCESS_EVENTS = ('subprocess.Popen', 'os.system', 'os.startfile', 'os.startfile/2', 'os.spawn', 'os.exec', 'os.posix_spawn',
                  'os.fork', 'os.forkpty', 'os.kill', 'os.killpg', '_winapi.CreateProcess', '_winapi.TerminateProcess')


def program(cmd):
    """The base name of the program a command line would start, and nothing else of it."""
    try:
        first = os.fsdecode(cmd).split()[0] if isinstance(cmd, (str, bytes, os.PathLike)) else str(list(cmd)[0])
    except Exception:
        first = '?'
    return os.path.basename(first.strip('"')) or '?'


def _no_run(*a, **k):
    CALLED.append('subprocess.run ' + program(a[0] if a else k.get('args')))
    raise AssertionError('subprocess.run outside the fake GarlicSaves: no program may start here')


def _no_popen(*a, **k):
    CALLED.append('subprocess.Popen ' + program(a[0] if a else k.get('args')))
    raise AssertionError('subprocess.Popen: no program may start here')


def _audit(event, args):
    if event.startswith('socket.') or event in PROCESS_EVENTS:
        AUDITED.append(event)


def for_fake(cmd, other=()):
    """`cmd` as strings when it is curl's command line for the fake GarlicSaves (FAKE_SERVER, no proxy, nothing but what
    garlic's _curl passes); anything else is noted in STRAY (the program's name only) and raises AssertionError."""
    try:
        parts = [os.fsdecode(cmd)] if isinstance(cmd, (str, bytes, os.PathLike)) else [str(a) for a in cmd]
    except TypeError:
        parts = []
    urls = [a for a in parts if '://' in a]
    if (other or len(parts) < 2 or os.path.basename(parts[0]).lower() not in ('curl', 'curl.exe') or '-x' in parts
            or '--proxy' in parts or len(urls) != 1 or not urls[0].startswith(FAKE_SERVER + '/')):
        STRAY.append(program(cmd))
        raise AssertionError("not curl's command line for the fake GarlicSaves: nothing else may start here")
    return parts


sys.addaudithook(_audit)                            # it only records, never raises: it watches, it blocks nothing
subprocess.run, subprocess.Popen = _no_run, _no_popen

import garlic                                       # the real engine/garlic.py
garlic.DEFAULT_SERVER = 'http://127.0.0.1:9'        # nothing here may reach the real GarlicSaves, not even by mistake
import app
# 2.1.23: Velocity is on by default since 2.1.21; these checks stand in for GarlicSaves, so Velocity is off here, in a switch
# file of this test's own (as test_no_key; never the real api.vty.dev, never the project's data folder)
import tempfile as _tf
app.VELOCITY_FILE = __import__('pathlib').Path(_tf.mkdtemp(prefix='gse-vty-')) / 'velocity.json'
app.VELOCITY_FILE.write_text('{"on": false}', 'utf-8')
sys.stdout.reconfigure(errors='replace')
A1_AT_IMPORT = (getattr(app.G, 'on_job', None) is getattr(app, 'garlic_job', 0),
                getattr(app.G, 'unlock_log', None) is getattr(app, 'unlock_line', 0), app.JOB.get('garlicJob', 0) is None)
new, old = garlic, None                             # old: the control, loaded in main (load_old_garlic)


def load_old_garlic():
    """garlic.py as it was before 0.3.3 (0.3.2's), as a module of its own: run with exec, never imported, so nothing is
    written beside it (as test_no_key.load_old_garlic)."""
    f = BEFORE / 'garlic.py'
    m = types.ModuleType('garlic_032')
    m.__file__ = str(f)
    exec(compile(f.read_text('utf-8'), str(f), 'exec'), m.__dict__)
    m.DEFAULT_SERVER = 'http://127.0.0.1:9'
    return m


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('  ok   ' if ok else '  FAIL ') + name + ('' if ok or detail == '' else '  --  ' + str(detail)[:1500]), flush=True)
    return ok


def wait_for(pred, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.02)
    return pred()


class Clock:
    EPOCH = 1_795_400_000.0                         # time.time() = EPOCH + monotonic: since/stepSince must come out epoch

    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.EPOCH + self.t

    def monotonic(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


L1, DL = 'Decrypting with GarlicSaves', 'Downloading files...'
D1, D2, UP = 'Decrypting sdimg_SAVEDATASARC0000 (1/2)...', 'Decrypting sdimg_SAVEDATASARC0001 (2/2)...', 'Uploading result...'
QUICK = [(0, 'running', [L1]), (2, 'running', [L1, DL]), (6, 'running', [L1, DL, D1]), (8, 'running', [L1, DL, D1, D2]),
         (9, 'done', [L1, DL, D1, D2, UP])]
STUCK = [(0, 'running', [L1]), (16, 'running', [L1, DL])]                    # 2026-12-01: never a new step after 16 s
E_LINES = ['Downloading files...', 'Reusing original PS5 PFS image...', 'Copying files into PFS...', 'Uploading result...']


class Fake:
    """GarlicSaves as curl sees it. It replaces subprocess.run: anything but curl's command line for the fake GarlicSaves
    raises AssertionError (for_fake). creates: what successive new jobs (POST) get: ('ok', s) a job, its upload taking
    s; ('429', retry_after, s) refused as JSON; ('html429', retry_after, s) Cloudflare's page; ('neterr', s) no
    connection; ('ghost', s) GarlicSaves makes the job but the answer never comes (curl -m runs out); ('pytimeout',) no
    answer within subprocess.run's own time-out. plans: per job made, a list [(age s, status, [console lines])] (the last
    entry whose age has passed answers) or a function (age, reads so far) -> (status, lines); status '!neterr' (no
    connection), '!timeout' (no answer within curl -m), '!pytimeout' (no answer within subprocess.run's time-out),
    '!html' (a 502 page), '!badkey' (401 Invalid API key as JSON), '!gone' (404 Job not found as JSON), '!json503' (503
    with a JSON error and no status), '!429' (refused for the rate limit, as JSON), '!empty', '!ws', '!none', '!int' (an
    answer whose status is "", "   ", null or 5, with the plan's console lines). names: the saves the result holds."""

    def __init__(self, clk, creates, plans, read=0.3, fetch=5.0, op='decrypt', names=None):
        self.clk, self.creates, self.plans, self.read, self.fetch, self.op = clk, list(creates), list(plans), read, fetch, op
        self.names = list(names or ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001'))
        self.reqs, self.jobs, self.posts, self.ghosts = [], [], 0, []
        self.badzip = self.netresult = False

    def job_of(self, url):
        m = re.search(r'/api/v1/jobs/([0-9a-f-]{36})', url)
        return next((j for j in self.jobs if m and j['id'] == m.group(1)), None)

    def run(self, cmd, capture_output=True, timeout=None, creationflags=0, **other):
        cmd = for_fake(cmd, other)
        url = next(a for a in cmd if a.startswith('http'))
        limit = float(cmd[cmd.index('-m') + 1])
        hdr = dict(cmd[i + 1].split(': ', 1) for i, a in enumerate(cmd) if a == '-H')
        trail = '-w' in cmd
        t = self.clk.t

        def reply(code, body, ra=None, took=0.0):
            if took > limit:                          # curl -m: gave up
                self.clk.t += limit
                q.update(code=None, answered=self.clk.t)
                return subprocess.CompletedProcess(cmd, 28, b'', b'curl: (28) Operation timed out after %d milliseconds' % (limit * 1000))
            self.clk.t += took
            q.update(code=code, answered=self.clk.t)
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            if trail:
                data += b'\n#gse#%d %s' % (code, str(ra or '').encode())
            return subprocess.CompletedProcess(cmd, 0, data, b'')

        if 'POST' in cmd:
            q = {'t': t, 'kind': 'create', 'job': None, 'm': limit, 'wkey': hdr.get('X-Worker-Key'), 'timeout': timeout}
            self.reqs.append(q)
            act = self.creates[min(self.posts, len(self.creates) - 1)]
            self.posts += 1
            if act[0] in ('ok', 'ghost'):
                jid = str(uuid.uuid4())
                job = {'id': jid, 'n': len(self.jobs), 'token': uuid.uuid4().hex, 'plan': self.plans[len(self.jobs)], 'made': None}
                if act[0] == 'ghost':                 # made at GarlicSaves, the answer is lost to curl -m
                    job['made'] = self.clk.t + min(act[1], limit)
                    self.jobs.append(job)
                    self.ghosts.append(job)
                    self.clk.t += limit
                    q.update(code=None, answered=self.clk.t)
                    return subprocess.CompletedProcess(cmd, 28, b'', b'curl: (28) Operation timed out')
                r = reply(200, {'job_id': jid, 'job_token': job['token'], 'status': 'queued'}, took=act[1])
                if r.returncode == 0:
                    job['made'] = self.clk.t
                    self.jobs.append(job)
                    q['job'] = job['n']
                return r
            if act[0] == '429':
                return reply(429, {'error': 'Rate limit exceeded'}, ra=act[1], took=act[2])
            if act[0] == 'html429':
                return reply(429, b'<html><body>Too Many Requests</body></html>', ra=act[1], took=act[2])
            if act[0] == 'neterr':
                self.clk.t += act[1]
                q.update(code=None, answered=self.clk.t)
                return subprocess.CompletedProcess(cmd, 7, b'', b'curl: (7) Failed to connect to garlicsaves.com port 443')
            if act[0] == 'pytimeout':                 # subprocess.run's own time-out ran out first
                self.clk.t += timeout
                q.update(code=None, answered=self.clk.t)
                raise subprocess.TimeoutExpired(cmd, timeout)
            raise ValueError(act)
        job = self.job_of(url)
        kind = 'result' if url.endswith('/result') else 'status'
        q = {'t': t, 'kind': kind, 'job': job and job['n'], 'm': limit, 'token_ok': bool(job) and hdr.get('X-Job-Token') == job['token'],
             'timeout': timeout}
        self.reqs.append(q)
        if job is None:
            return reply(404, {'error': 'Job not found'}, took=self.read)
        if kind == 'result':
            out = cmd[cmd.index('-o') + 1]
            if self.netresult:
                self.clk.t += limit
                q.update(code=None, answered=self.clk.t)
                return subprocess.CompletedProcess(cmd, 28, b'', b'curl: (28) Operation timed out')
            self.clk.t += self.fetch
            if self.badzip:
                open(out, 'wb').write(b'<html>not a zip</html>')
                q.update(code=200, answered=self.clk.t)
                return subprocess.CompletedProcess(cmd, 0, b'', b'')
            with zipfile.ZipFile(out, 'w') as zf:
                if self.op == 'encrypt':
                    zf.writestr('sdimg_SAVEDATASARC0000', b'ENCR' + bytes(0x1000) + b'job %d' % job['n'])
                else:
                    for n in self.names:
                        zf.writestr(n + '/SARC' + n[-4:], b'JSAV' + bytes(64) + b'job %d' % job['n'])
            q.update(code=200, answered=self.clk.t)
            return subprocess.CompletedProcess(cmd, 0, b'', b'')
        age = t - job['made']
        if callable(job['plan']):
            status, lines = job['plan'](age, len([x for x in self.reqs if x['kind'] == 'status' and x['job'] == job['n']]))
        else:
            status, lines = [(s, ls) for a, s, ls in job['plan'] if a <= age][-1]
        if status == '!neterr':
            self.clk.t += self.read
            q.update(code=None, answered=self.clk.t)
            return subprocess.CompletedProcess(cmd, 7, b'', b'curl: (7) Failed to connect')
        if status == '!timeout':
            return reply(200, {}, took=limit + 1)       # curl -m runs out
        if status == '!pytimeout':
            self.clk.t += timeout
            q.update(code=None, answered=self.clk.t)
            raise subprocess.TimeoutExpired(cmd, timeout)
        if status == '!429':
            return reply(429, {'error': 'Rate limit exceeded'}, took=self.read)
        odd = {'!empty': '', '!ws': '   ', '!none': None, '!int': 5}
        if status in odd:
            return reply(200, {'job_id': job['id'], 'status': odd[status], 'logs': [{'msg': m} for m in lines]}, took=self.read)
        if status == '!html':
            return reply(502, b'<html>Bad gateway</html>', took=self.read)
        if status == '!badkey':
            return reply(401, {'error': 'Invalid API key'}, took=self.read)
        if status == '!gone':
            return reply(404, {'error': 'Job not found'}, took=self.read)
        if status == '!json503':
            return reply(503, {'error': 'Service Unavailable'}, took=self.read)
        q['said'] = status
        return reply(200, {'job_id': job['id'], 'status': status, 'logs': [{'msg': m} for m in lines]}, took=self.read)

    def of(self, kind, n=None):
        return [q for q in self.reqs if q['kind'] == kind and (n is None or q['job'] == n)]


class Run:
    pass


def wait(name, creates, plans, op='decrypt', mod=None, before=None, key='test-key', read=0.3, fetch=5.0, audit_it=True, hooks=True,
         on_status=None, allow_back=False, g=None, nsaves=2):
    """One decrypt_many of `nsaves` made-up saves (8 MB + 20 MB, then 1 MB each; its deadline 600 + 60 s per save), or
    one encrypt, against a fresh fake GarlicSaves and clock (g: a Garlic of an earlier run, to carry its backup_at over;
    the clock then goes on from that run's)."""
    mod = mod or new
    r = Run()
    r.name, r.clk, r.allow_back, r.nsaves = name, Clock(), allow_back, nsaves
    if g is not None:
        r.clk.t = g._clk.t + 1
    names = ['sdimg_SAVEDATASARC%04d' % i for i in range(nsaves)]
    r.fake = Fake(r.clk, creates, plans, read, fetch, op, names)
    r.fake.badzip = False
    tmp = Path(tempfile.mkdtemp(prefix='run-', dir=str(TMP)))
    imgs = []
    for n, size in zip(names, [8_000_000, 20_000_000] + [1_000_000] * (nsaves - 2)):
        p = tmp / 'in' / n
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, 'wb') as f:
            f.truncate(size)                         # sparse: only its size matters here
        imgs.append(str(p))
    wz = tmp / 'in' / 'workspace.zip'
    wz.write_bytes(b'PK\5\6' + bytes(18))
    real_time, real_run = mod.time, mod.subprocess.run
    mod.time = types.SimpleNamespace(time=r.clk.time, monotonic=r.clk.monotonic, sleep=r.clk.sleep)
    mod.subprocess.run = r.fake.run
    if g is None:
        g = mod.Garlic(server=FAKE_SERVER, key=key, proxy='')
        g.curl = 'curl'
    g._clk = r.clk
    r.g, r.status, r.lines, r.pages, r.ulog, r.waits, r.notes = g, [], [], [], [], [], []
    if hooks:
        g.on_job = lambda info: r.pages.append((r.clk.t, info))
        g.unlock_log = r.ulog.append
    g.on_wait, g.note, g.key_log = r.waits.append, r.notes.append, r.notes.append
    if before:
        before(r)
    r.t0 = r.clk.t
    cb = on_status or (lambda s: r.status.append((r.clk.t - r.t0, s)))
    try:
        if op == 'decrypt':
            r.out = g.decrypt_many(imgs, str(tmp / 'out'), on_status=cb, on_log=lambda m: r.lines.append((r.clk.t - r.t0, m)))
            r.won = next((int(re.search(rb'job (\d+)', f.read_bytes()).group(1)) for f in (tmp / 'out').rglob('SARC*')), None)
        else:
            r.out = g.encrypt(str(wz), '0102030405060708', str(tmp / 'enc'), on_status=cb)
            r.won = int(re.search(rb'job (\d+)', (tmp / 'enc').read_bytes()).group(1))
    except Exception as e:
        r.out, r.won = e, None
    finally:
        mod.time, mod.subprocess.run = real_time, real_run
    r.dt = r.clk.t - r.t0
    r.said = [(round(t, 1), s) for t, s in r.status if isinstance(s, str) and len(s) > 12]
    shutil.rmtree(tmp, ignore_errors=True)
    if audit_it:
        audit(r, op)
    print('%-66s %6.1f s  %s' % (name, r.dt, 'result of job %s' % r.won if r.won is not None else type(r.out).__name__), flush=True)
    return r


MARKS = r'[a-z]+ \d+\.\d(, [a-z]+ \d+\.\d)*'
ULINE = re.compile(r'(?P<op>decrypt|encrypt) (?P<res>ok|failed: (job failed|timed out|no answer|key refused|rate limited|too large|'
                   r'job not made|result not fetched|bad result|no key|error)) \| (?P<n>\d+) saves?, \d+\.\d MB \| \d+\.\d s \| '
                   r'first: (?P<first>-|' + MARKS + r') \| '
                   r'backup: (?P<backup>no( \((still queued|slow line|too late|rate limit|recent backup|job left)\))?|'
                   r'asked \d+\.\d, (refused|no answer|' + MARKS + r')) \| '
                   r'result (?P<result>-|\d+\.\d s)')
KEYS = {'op', 'since', 'step', 'n', 'of', 'stepSince', 'backup'}
PAGE_STEPS = {'send', 'queued', 'start', 'fetch', 'work', 'return', 'backup', 'result'}


def deadline(op, n=2):
    return 600 + 60 * n if op == 'decrypt' else 600


def audit(r, op):
    """What every wait must keep to, whatever GarlicSaves does."""
    n, F = r.name, r.fake
    posts = F.of('create')
    if F.jobs:
        made0 = F.jobs[0]['made']
        late = [q for q in posts if q['t'] >= made0]
        check(len(late) <= (1 if op == 'decrypt' else 0), n + ': at most ONE new-job request once the first job was made (decrypt), none for encrypt', len(late))
        check(all(q['t'] - made0 >= new.STALL_AFTER for q in late), n + ': and never sooner than STALL_AFTER s after it')
        check(all(q['m'] <= new.BACKUP_SEND_MAX - 10 for q in late), n + ': the backup\'s upload: curl -m at most BACKUP_SEND_MAX - 10', [q['m'] for q in late])
        end = made0 + deadline(op, r.nsaves)
        check(all(end - q['t'] >= q['m'] + 10 + new.JOB_GAP + new.STALL_AFTER - 0.01 for q in late),
              n + ': a backup only with its upload limit, JOB_GAP and STALL_AFTER s left before the decrypt gives up',
              [(end - q['t'], q['m']) for q in late])
    check(all(q['token_ok'] for q in F.reqs if q['kind'] in ('status', 'result')), n + ': each job\'s own token on its requests')
    check(all(q.get('wkey') == 'test-key' for q in posts), n + ': only the configured key')
    res = F.of('result')
    check(len(res) <= 1, n + ': one result fetched at most (%d)' % len(res))
    if res:
        winner = res[0]['job']
        win_t = max(q['t'] for q in F.of('status', winner))
        after = [q for q in F.of('status') if q['job'] != winner and q['t'] > win_t]
        check(F.of('status', winner)[-1].get('said') == 'done' and not after,
              n + ': the result of the job seen done first; the other one not asked about after that', after)
    check(len(r.ulog) == 1 and ULINE.fullmatch(r.ulog[0] or '') is not None, n + ': one unlocks.log line in its form', r.ulog)
    check(not any(re.search(r'[0-9a-f]{8}-|test-key|\\|/|sdimg|workspace|Garlic|Job not found|Service', x) for x in r.ulog),
          n + ': unlocks.log: no job id, key, path, file name or GarlicSaves text')
    check(all(isinstance(s, str) and s for _, s in r.status), n + ': on_status gets text only (never None)', [s for _, s in r.status if not isinstance(s, str)][:3])
    if r.pages:
        check(r.pages[-1][1] is None and all(p is not None for _, p in r.pages[:-1]), n + ': the page is told the wait ended (None), once, last')
        infos = [p for _, p in r.pages if p]
        check(all(p['since'] == infos[0]['since'] for p in infos) and abs(infos[0]['since'] - (Clock.EPOCH + r.t0)) < 0.11,
              n + ': page: since is the start (epoch) and stays')
        told = [(t, p) for t, p in r.pages if p]
        check(all(p['since'] <= p['stepSince'] <= Clock.EPOCH + t + 0.11 for t, p in told), n + ': page: stepSince between since and the moment it was told')
        moved = [(a, b) for (_, a), (_, b) in zip(told, told[1:]) if b['stepSince'] < a['stepSince']]
        check(all(a['step'] == 'backup' or r.allow_back for a, b in moved),
              n + ': page: stepSince goes back only after the backup step (no job made), or where a job was dropped or requeued', moved)
        check(all(set(p) == KEYS and p['step'] in PAGE_STEPS and p['backup'] in (None, 'sent') and p['op'] == op
                  and (p['n'] is None) == (p['of'] is None) and (p['n'] is None or p['step'] == 'work') for p in infos),
              n + ': page: its seven fields, known values', infos[:3])
        check(all(a != b for a, b in zip(infos, infos[1:])), n + ': page: told only when something changed')
    ticks = [t for t, s in r.said if s.startswith('still waiting for GarlicSaves')]
    gaps = [b - a for a, b in zip([0.0] + ticks, ticks)]
    check(all(g >= new.TELL_EVERY - 0.01 for g in gaps), n + ': a "still waiting" line at most every %d s, the first after %d s' % (new.TELL_EVERY, new.TELL_EVERY), gaps)
    check(not any(re.search(r'[0-9a-f]{8}-[0-9a-f]{4}', s) for _, s in r.said), n + ': no job id in the job log lines')
    check(sum('no usable answer from GarlicSaves about the' in s and 'asking again' in s for _, s in r.said) <= len(F.jobs),
          n + ': "no usable answer ... asking again" at most once per job')


def page_seq(r):
    return [(round(t - r.t0, 1), p['step'], round(p['stepSince'] - Clock.EPOCH - r.t0, 1), p['n'], p['backup']) for t, p in r.pages if p]


def defs(src):
    """{name: source} of every top-level function and class, and of every method as Class.method."""
    t = ast.parse(src)
    out = {n.name: ast.get_source_segment(src, n) for n in t.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    for c in [n for n in t.body if isinstance(n, ast.ClassDef)]:
        for f in c.body:
            if isinstance(f, ast.FunctionDef):
                out[c.name + '.' + f.name] = ast.get_source_segment(src, f)
    return out


# ================= R the real constants =================
def t_constants():
    real = {'STALL_AFTER': 60, 'TELL_EVERY': 30, 'BACKUP_EVERY': 600, 'BACKUP_SEND_MAX': 120, 'READ_TRIES': 3, 'LOST_AFTER': 60}
    got = {k: getattr(garlic, k, None) for k in real}
    check(got == real, 'R the real constants, unshrunk: STALL_AFTER 60, TELL_EVERY 30, BACKUP_EVERY 600, BACKUP_SEND_MAX 120, '
                       'READ_TRIES 3, LOST_AFTER 60', got)


# ================= W the wait: scenarios 1-38 =================
def t_wait():
    if old is None:                                 # wait(mod=None) would run the new garlic.py as its own control
        raise RuntimeError('no control: backups\\before-0.3.3\\engine\\garlic.py did not load')
    print('decrypt_many against a fake GarlicSaves, fake clock:')
    r = wait('fast job (as on 11-28..30)', [('ok', 6)], [QUICK])
    check(r.won == 0 and len(r.fake.of('create')) == 1 and not r.said, 'fast: its result, one job, no line of the editor\'s own', r.said)
    check([s for _, s in r.status] == ['running', 'done'] and [m for _, m in r.lines] == [L1, DL, D1, D2, UP],
          'fast: on_status and on_log get exactly what they got before (no tag)', (r.status, r.lines))
    m = ULINE.fullmatch(r.ulog[0])
    check(m and m.group('res') == 'ok' and m.group('backup') == 'no' and 'fetch' in m.group('first') and 'done' in m.group('first'),
          'fast: unlocks.log: ok, the steps, no backup', r.ulog)
    steps = [p['step'] for _, p in r.pages if p]
    check(steps[0] == 'send' and steps[-1] == 'result' and 'start' in steps, 'fast: page: send ... result', steps)
    check(getattr(r.g, 'backup_at', None) is None, 'fast: a job that was done holds no later backup (backup_at not set)')

    r = wait('today replayed: a console stuck on "Downloading files..."', [('ok', 23), ('ok', 22)],
             [STUCK + [(320, 'running', [L1, DL, D1]), (330, 'done', [L1, DL, D1, D2, UP])], QUICK])
    posts = r.fake.of('create')
    stuck_at = r.fake.jobs[0]['made'] + 16
    check(r.won == 1 and len(posts) == 2, 'today: the backup job\'s result (%s), 2 jobs in all' % r.won)
    check(stuck_at + 60 <= posts[1]['t'] <= stuck_at + 60 + 3.7, 'today: the backup goes out 60 s after the last new step (+%.1f s)' % (posts[1]['t'] - stuck_at))
    check(r.dt < 160, 'today: %.0f s instead of about 6 min' % r.dt)
    check(float(posts[1]['m']) == max(60, 2 * 23) - 10, 'today: the backup\'s upload limited to max(60, 2 x the first upload) s (curl -m %s)' % posts[1]['m'])
    tags = [m for _, m in r.lines if m.startswith(('first job: ', 'backup job: '))]
    check(all(not m.startswith(('first job', 'backup job')) for t, m in r.lines if t < posts[1]['t'] - r.t0) and tags and
          any(m.startswith('backup job: ') for m in tags), 'today: lines untagged while one job, tagged once two', r.lines)
    check(any('sending a backup job' in s for _, s in r.said) and any('backup job made' in s for _, s in r.said)
          and any(s.startswith('the backup job finished first: using its result; the first job is not asked about again') for _, s in r.said),
          'today: the job log says the backup went out, was made, and was used', r.said)
    seq = page_seq(r)
    check('backup' in [s[1] for s in seq] and any(s[4] == 'sent' for s in seq), 'today: page: step backup while it goes out, then backup sent', seq)
    check(any(s[1] == 'work' and s[3] == 1 for s in seq), 'today: page: the backup\'s work 1 of 2 shows once it is the furthest')
    check(re.search(r'first: made 23\.0, start 23\.\d, fetch 3\d\.\d, left \d+\.\d \| backup: asked \d+\.\d, made', r.ulog[0]), 'today: unlocks.log first left, backup made and done', r.ulog)
    check(r.g.backup_left is True and abs(r.g.backup_at - r.clk.t) < 10, 'today: the first job left at GarlicSaves holds backups for 10 min from the end of the wait')

    r = wait('queued 5 min, then quick', [('ok', 5)], [[(0, 'queued', []), (300, 'running', [L1]), (303, 'done', [L1, D1, D2])]])
    check(r.won == 0 and len(r.fake.of('create')) == 1, 'queued: no backup job while no console has it')
    check(sum('still queued at GarlicSaves' in s for _, s in r.said) == 1 and 'backup: no (still queued)' in r.ulog[0], 'queued: said once; unlocks.log says why', r.said)
    check(any(p and p['step'] == 'queued' for _, p in r.pages), 'queued: page step queued')

    r = wait('P1 backup refused (429, Retry-After 60)', [('ok', 5), ('429', 60, 1)], [STUCK + [(300, 'done', [L1, DL, D1, D2])]])
    check(r.won == 0 and len(r.fake.of('create')) == 2 and re.search(r'backup: asked \d+\.\d, refused \|', r.ulog[0]),
          'refused: the first job\'s result, 2 requests only, unlocks.log "asked T, refused"', r.ulog)
    check(r.g.refused_until > r.t0 and getattr(r.g, 'rate_limited_at', None) is None and not r.waits,
          'refused: refused_until set (derive holds its second jobs), rate_limited_at left as it was (no garlic_busy later), no page countdown',
          (r.g.refused_until, getattr(r.g, 'rate_limited_at', None), r.waits))
    check(not any(p and p['backup'] for _, p in r.pages), 'refused: page backup stays null')
    seq = page_seq(r)
    back = [(a, b) for a, b in zip(seq, seq[1:]) if b[2] < a[2]]
    check(len(back) == 1 and back[0][0][1] == 'backup' and back[0][1][1] == 'fetch' and abs(back[0][1][2] - 21.8) < 0.11,
          'P1: stepSince goes back once, from the backup step to the first job\'s fetch and its own time (documented)', seq)

    r = wait('backup refused by a Cloudflare 429 page', [('ok', 5), ('html429', 30, 1)], [STUCK + [(200, 'done', [L1, DL, D2])]])
    check(r.won == 0 and len(r.fake.of('create')) == 2 and 'refused' in r.ulog[0], 'html429: not sent again, unlocks.log refused')

    r = wait('backup: no connection', [('ok', 5), ('neterr', 2)], [STUCK + [(200, 'done', [L1, DL, D2])]])
    check(r.won == 0 and len(r.fake.of('create')) == 2 and re.search(r'asked \d+\.\d, no answer \|', r.ulog[0]), 'neterr: no retry, the first job\'s result, "no answer"', r.ulog)

    r = wait('backup upload slower than its limit', [('ok', 5), ('ok', 500)], [STUCK + [(250, 'done', [L1, DL, D2])], QUICK])
    check(r.won == 0 and len(r.fake.of('create')) == 2 and r.dt < 330 and 'no answer' in r.ulog[0],
          'slow upload: cut at its limit, not sent again; first job used (%.0f s), "no answer"' % r.dt)

    r = wait('P6 backup made at GarlicSaves, its answer lost', [('ok', 5), ('ghost', 30)], [STUCK + [(300, 'done', [L1, DL, D1, D2])], QUICK])
    check(r.won == 0 and len(r.fake.ghosts) == 1 and re.search(r'asked \d+\.\d, no answer \|', r.ulog[0]),
          'P6: a backup whose answer was lost is logged "no answer", never "no job"', r.ulog)

    r = wait('first job done while the backup uploads', [('ok', 5), ('ok', 40)], [[(0, 'running', [L1]), (95, 'done', [L1, D2])], QUICK])
    check(r.won == 0 and not r.fake.of('status', 1) and any('the first job finished first: using its result; the backup job is not asked about again' in s for _, s in r.said),
          'race: the first job wins, the backup job is never asked about', r.said)

    r = wait('first job fails after the backup went out', [('ok', 5), ('ok', 5)], [STUCK + [(86, 'failed', [L1, DL])], QUICK], allow_back=True)
    check(r.won == 1 and any('the first job failed' in s for _, s in r.said), 'first failed: the backup job\'s result')
    seq = page_seq(r)
    i = next((k for k, s in enumerate(seq) if s[4] == 'sent'), None)
    check(i is not None and any(s[4] is None and s[1] != 'result' for s in seq[i:]), 'first failed: page backup back to null once only one job is left', seq)

    r = wait('backup job fails, first one goes on', [('ok', 5), ('ok', 5)],
             [STUCK + [(250, 'done', [L1, DL, D2])], [(0, 'running', [L1]), (4, 'failed', [L1])]], allow_back=True)
    check(r.won == 0 and any('the backup job failed' in s for _, s in r.said), 'backup failed: the first job\'s result')
    check(not any(p and p['backup'] == 'sent' and p['step'] == 'result' for _, p in r.pages), 'backup failed: the note no longer says a backup runs')

    r = wait('one job, two reads without an answer, then done', [('ok', 5)],
             [[(0, 'running', [L1]), (4, '!neterr', []), (10, 'done', [L1, D1, D2])]])
    check(r.won == 0 and len(r.fake.of('create')) == 1 and sum('no usable answer' in s for _, s in r.said) == 1,
          'blip: failed reads are asked again (said once), the job goes on (0.3.2 raised at the first)', r.said)

    r = wait('one job, its status cannot be read (no connection)', [('ok', 5)], [[(0, 'running', [L1]), (10, '!neterr', [])]])
    reads = r.fake.of('status')
    heard = max(q['t'] for q in reads if q.get('said')) - r.fake.jobs[0]['made']
    check(isinstance(r.out, new.GarlicError) and 'failed: no answer' in r.ulog[0] and len(r.fake.of('create')) == 1
          and r.clk.t - r.fake.jobs[0]['made'] >= heard + new.LOST_AFTER and 'test-key' not in str(r.out),
          'read error, one job: GarlicError only after LOST_AFTER s without a usable answer (%.0f s), no backup, no key in its text'
          % (r.clk.t - r.fake.jobs[0]['made']), (r.out, r.ulog))
    check(any('no usable answer for' in s for _, s in r.said if s.startswith('still waiting')), 'read error: the "still waiting" line says how long no usable answer came', r.said)

    r = wait('backup job cannot be read, first one goes on', [('ok', 5), ('ok', 5)],
             [STUCK + [(200, 'done', [L1, DL, D2])], [(0, '!html', [])]], allow_back=True)
    check(r.won == 0 and 'lost' in r.ulog[0] and any('no usable answer from GarlicSaves about the backup job for' in s for _, s in r.said),
          'backup unreadable: dropped after LOST_AFTER s, first job used', r.said)

    r = wait('first job unreadable after the backup went out', [('ok', 5), ('ok', 5)],
             [STUCK + [(90, '!neterr', [])], [(0, 'running', [L1]), (20, 'done', [L1, D2])]], allow_back=True)
    check(r.won == 1, 'first unreadable: the backup job\'s result')

    r = wait('both stuck: timed out, never a third job', [('ok', 5), ('ok', 5)], [STUCK, STUCK])
    made = r.fake.jobs[0]['made']
    check(isinstance(r.out, new.GarlicError) and str(r.out) == 'job timed out' and len(r.fake.of('create')) == 2
          and r.clk.t - made <= 600 + 60 * 2 + 4, 'stuck: "job timed out" at the first job\'s deadline, 2 jobs only (%.0f s)' % (r.clk.t - made))
    check('failed: timed out' in r.ulog[0] and r.ulog[0].count('left') == 2, 'stuck: unlocks.log failed: timed out, both left', r.ulog)
    check(r.g.backup_left is True and abs(r.g.backup_at - r.clk.t) < 1, 'stuck: jobs left at GarlicSaves hold backup jobs for 10 min from the end')
    r2 = wait('a slow decrypt right after a wait that left two jobs (the fallback)', [('ok', 5), ('ok', 5)], [STUCK + [(200, 'done', [L1, DL, D2])], QUICK], g=r.g)
    check(len(r2.fake.of('create')) == 1 and 'backup: no (job left)' in r2.ulog[0] and sum('may still run there' in s for _, s in r2.said) == 1,
          'job left: no backup within BACKUP_EVERY s of a wait that left jobs (said once)', (r2.ulog, r2.said))

    def refused_lately(r):
        r.g.refused_until = r.clk.monotonic() + 200
    r = wait('GarlicSaves turned a job down lately (200 s)', [('ok', 5), ('ok', 5)], [STUCK + [(400, 'done', [L1, DL, D2])], QUICK], before=refused_lately)
    posts = r.fake.of('create')
    check(r.won == 1 and len(posts) == 2 and posts[1]['t'] >= r.g.refused_until - 0.01 and sum('turned a new job of this key down' in s for _, s in r.said) == 1,
          'refused lately: the backup waits for the window (said once), then goes', (posts[1]['t'] - r.t0, r.said))

    def recent(r):
        r.g.backup_at = r.clk.monotonic() - 300            # this engine sent a backup job 5 min ago
    r = wait('a backup job went out 5 min ago', [('ok', 5), ('ok', 5)], [STUCK + [(500, 'done', [L1, DL, D2])], QUICK], before=recent)
    posts = r.fake.of('create')
    check(len(posts) == 2 and posts[1]['t'] >= r.t0 + 300 - 0.01 and sum('a backup job went out' in s for _, s in r.said) == 1,
          'recent backup: none within BACKUP_EVERY s of the last one (said once), then it goes', (posts[1]['t'] - r.t0, r.said))
    r2 = wait('two slow decrypts in a row on one engine', [('ok', 5)], [STUCK + [(200, 'done', [L1, DL, D2])]],
              before=lambda x: setattr(x.g, 'backup_at', x.clk.monotonic() - 100))
    check(len(r2.fake.of('create')) == 1 and 'backup: no (recent backup)' in r2.ulog[0], 'recent backup: a second slow decrypt 100 s later gets none', r2.ulog)

    r = wait('stalls only near the deadline', [('ok', 5)],
             [[(a, 'running', [L1] + ['Working %d' % i for i in range(k)]) for k, (i, a) in enumerate((i, i * 50) for i in range(14))]])
    check(len(r.fake.of('create')) == 1 and 'backup: no (too late)' in r.ulog[0], 'late: no backup in the last stretch', r.ulog)

    end_at = deadline('decrypt')
    for gap, want in ((130, 1), (200, 2)):
        plan = [(0, 'running', [L1])] + [(a, 'running', [L1] + ['Working %d' % i for i in range(k)]) for k, a in enumerate(range(55, end_at - gap, 55), 1)]
        plan.append((end_at - gap, 'running', [L1] + ['Working %d' % i for i in range(len(plan) + 1)]))
        r = wait('P5c the last step %d s before the end, backup upload 49 s' % gap, [('ok', 5), ('ok', 49)], [plan, QUICK])
        posts = r.fake.of('create')
        left = (r.fake.jobs[0]['made'] + end_at - r.fake.jobs[1]['made']) if len(r.fake.jobs) > 1 else None
        check(len(posts) == want and (left is None or left >= new.STALL_AFTER),
              'P5c: stall %d s before the end: %s' % (gap, 'no backup (too late)' if want == 1 else 'a backup made with %.0f s left' % (left or 0)), (r.ulog, left))

    r = wait('GarlicSaves refuses the key on a status read', [('ok', 5)], [[(0, 'running', [L1]), (10, '!badkey', [])]])
    check(isinstance(r.out, new.GarlicError) and 'invalid api key' in str(r.out).lower() and 'failed: key refused' in r.ulog[0]
          and len(r.fake.of('create')) == 1 and r.dt < 20, 'key refused on a read: ends at once (no backup, no 12-min wait)', (r.out, r.dt))

    r = wait('no key', [('ok', 5)], [QUICK], key='', audit_it=False)
    check(isinstance(r.out, new.GarlicNoKey) and not r.fake.reqs and not r.ulog and not r.pages and not r.status,
          'no key: GarlicNoKey at once, nothing asked, no unlocks.log line, the page not told', (r.out, r.ulog, r.pages))

    # the ring: two jobs, the first got to 2/2, then the backup says 1/2: on_log never goes back because of the other job
    r = wait('ring: the backup says 1/2 after the first said 2/2', [('ok', 5), ('ok', 5)],
             [[(0, 'running', [L1]), (16, 'running', [L1, DL]), (40, 'running', [L1, DL, D1, D2]), (500, 'done', [L1, DL, D1, D2, UP])],
              [(0, 'running', [L1]), (30, 'running', [L1, DL, D1]), (40, 'running', [L1, DL, D1, D2]), (45, 'done', [L1, DL, D1, D2, UP])]])
    ns = [int(m.group(1)) for _, x in r.lines for m in [re.search(r'\((\d+)/\d+\)', x)] if m]
    check(ns == sorted(ns), 'ring: the save numbers on_log gets never go down (%s)' % ns)
    seq = page_seq(r)
    i = next((k for k, s in enumerate(seq) if s[4] == 'sent'), 0)
    check(all(not (s[1] in ('queued', 'start', 'fetch')) for s in seq[i:] if s[1] not in ('backup', 'result')),
          'ring: page shows the job that got furthest (decrypting save 2 of 2), not the backup\'s fetch', seq)
    check(any(s[1] == 'work' for s in seq[i:]) and all(s[3] == 2 for s in seq[i:] if s[1] == 'work'),
          'ring: page: save 2 of 2 throughout, also while the backup\'s newer line says 1/2 (furthest by save number, then newest)', seq)

    r = wait('P8 one job, its console says 1/2 again', [('ok', 5)],
             [[(0, 'running', [L1]), (2, 'running', [L1, DL, D1, D2]), (6, 'running', [L1, DL, D1, D2, D1]), (8, 'done', [L1, DL, D1, D2, D1, D2, UP])]])
    b = wait('P8 0.3.2, the same', [('ok', 5)],
             [[(0, 'running', [L1]), (2, 'running', [L1, DL, D1, D2]), (6, 'running', [L1, DL, D1, D2, D1]), (8, 'done', [L1, DL, D1, D2, D1, D2, UP])]],
             mod=old, audit_it=False, hooks=False)
    check([m for _, m in r.lines] == [m for _, m in b.lines] and [s for _, s in r.status] == [s for _, s in b.status],
          'P8: one job: on_log and on_status get the same lines as 0.3.2', ([m for _, m in r.lines], [s for _, s in r.status]))
    ns = [p['n'] for _, p in r.pages if p and p['step'] == 'work']
    check(ns and ns == sorted(ns) and ns[-1] == 2, 'P8: page: its save number only goes up (section 3: a job\'s n only goes up but on a requeue)', ns)

    # a console that says a lower save number again (verify r1): with two jobs, the backup's "1/2" after its "2/2" lowered its
    # n, so the page switched to the first job's older news and stepSince went back outside the two documented cases
    r = wait('two jobs: the backup\'s console says 2/2, then 1/2 again', [('ok', 5), ('ok', 5)],
             [[(0, 'running', [L1]), (16, 'running', [L1, DL]), (40, 'running', [L1, DL, D1, D2])],
              [(0, 'running', [L1]), (6, 'running', [L1, DL, D1, D2]), (12, 'running', [L1, DL, D1, D2, D1]),
               (60, 'done', [L1, DL, D1, D2, D1, D2, UP])]])
    seq = page_seq(r)
    i = next((k for k, s in enumerate(seq) if s[4] == 'sent'), None)
    work = [s for s in seq[i:] if s[1] == 'work'] if i is not None else []
    back = [(a, b) for a, b in zip(seq, seq[1:]) if b[2] < a[2]]
    check(r.won == 1 and work and all(s[3] == 2 for s in work) and all(a[1] == 'backup' for a, b in back),
          'n down: the page keeps save 2 of 2 and its stepSince goes back only after the backup step', seq)

    r = wait('requeued at 2/2: its console starts over at 1/2', [('ok', 5)],
             [[(0, 'running', [L1]), (3, 'running', [L1, DL, D1, D2]), (10, 'queued', [L1, DL, D1, D2]),
               (250, 'running', [L1, DL, D1, D2, L1, DL, D1]), (256, 'running', [L1, DL, D1, D2, L1, DL, D1, D2]),
               (258, 'done', [L1, DL, D1, D2, L1, DL, D1, D2, UP])]])
    ns = [p['n'] for _, p in r.pages if p and p['step'] == 'work']
    check(r.won == 0 and ns == [2, 1, 2] and 'backup: no (still queued)' in r.ulog[0],
          'requeued: the save number starts over after a requeue (the one way back), no backup while queued', (ns, r.ulog))

    r = wait('GarlicSaves never knew the first job (404 Job not found)', [('ok', 5), ('ok', 5)], [[(0, '!gone', [])], QUICK])
    check(isinstance(r.out, new.GarlicError) and len(r.fake.of('create')) == 1 and 'failed: no answer' in r.ulog[0]
          and new.LOST_AFTER <= r.clk.t - r.fake.jobs[0]['made'] <= new.LOST_AFTER + 5,
          'never known: no backup (no console, no usable answer); lost after LOST_AFTER s, as 0.3.2\'s lost job but not 12 min later', (r.ulog, r.dt))

    r = wait('requeued: running, back to queued for 4 min, then done', [('ok', 5)],
             [[(0, 'running', [L1]), (10, 'queued', [L1]), (250, 'running', [L1, DL]), (256, 'done', [L1, DL, D1, D2, UP])]])
    check(len(r.fake.of('create')) == 1 and 'backup: no (still queued)' in r.ulog[0] and any(p and p['step'] == 'queued' for _, p in r.pages[3:]),
          'requeued: the step goes back to queued, no backup while it waits', r.ulog)

    r = wait('first upload refused once (429, 30 s), then made; later stuck', [('429', 30, 1), ('ok', 10), ('ok', 5)], [STUCK + [(400, 'done', [L1, DL, D2])], QUICK])
    posts = r.fake.of('create')
    check(r.waits == [30, 0] and len(posts) == 3 and float(posts[2]['m']) == min(120, max(60, 2 * 10)) - 10,
          "wait-out on the first upload: the page countdown as before; the backup's limit counts only the request that made the job (curl -m %s)" % posts[2]['m'],
          (r.waits, [q['m'] for q in posts]))
    check(any(p and p['step'] == 'send' for _, p in r.pages), 'wait-out: page step send meanwhile')

    r = wait('P9 slow line: first upload 150 s, first job stuck then done at 300 s', [('ok', 150), ('ok', 150)],
             [STUCK + [(300, 'done', [L1, DL, D1, D2])], QUICK])
    check(len(r.fake.of('create')) == 1 and r.won == 0 and 'backup: no (slow line)' in r.ulog[0] and sum('would not fit' in s for _, s in r.said) == 1,
          'P9: a backup whose upload could not fit its limit is not sent (no blind 110 s, no BACKUP_EVERY spent)', (r.ulog, r.said))
    r = wait('slow-line edge: first upload 73 s', [('ok', 73), ('ok', 20)], [STUCK + [(400, 'done', [L1, DL, D2])], QUICK])
    check(len(r.fake.of('create')) == 2 and r.fake.of('create')[1]['m'] == 110, 'slow-line edge: 73 s (x1.5 fits in 110): the backup goes, curl -m 110')
    r = wait('slow-line edge: first upload 74 s', [('ok', 74), ('ok', 20)], [STUCK + [(400, 'done', [L1, DL, D2])], QUICK])
    check(len(r.fake.of('create')) == 1 and 'slow line' in r.ulog[0], 'slow-line edge: 74 s: none')

    r = wait('P10 first job done 5 s into the backup upload (first upload 50 s)', [('ok', 50), ('ok', 95)],
             [[(0, 'running', [L1]), (16, 'running', [L1, DL]), (81, 'done', [L1, DL, D1, D2, UP])], QUICK])
    posts = r.fake.of('create')
    done_at = r.fake.jobs[0]['made'] + 81 - r.t0
    seen = max(q['t'] for q in r.fake.reqs if q['kind'] == 'status' and q.get('job') == 0) - r.t0
    check(r.won == 0 and seen - done_at <= posts[-1]['m'] + 4, 'P10: the first job\'s result is seen at most one backup upload limit late (%.1f s; curl -m %s): the known blind window'
          % (seen - done_at, posts[-1]['m']))

    r = wait('P3 status reads answered 503 JSON from 30 s', [('ok', 5), ('ok', 5)], [[(0, 'running', [L1]), (30, '!json503', [])], QUICK])
    check(len(r.fake.of('create')) == 1 and isinstance(r.out, new.GarlicError) and 'failed: no answer' in r.ulog[0] and not any(s is None for _, s in r.status),
          'P3: no backup while GarlicSaves gives no usable answer; lost after LOST_AFTER s; no None line', (r.ulog, [s for _, s in r.status][:6]))

    flaky = lambda age, n: ('running', [L1, DL]) if n % 2 else ('!json503', [])
    r = wait('P4 status alternates running / 503 JSON, console stuck', [('ok', 5), ('ok', 5)], [flaky, QUICK])
    posts = r.fake.of('create')
    check(len(posts) == 2 and r.won == 1 and [s for _, s in r.status].count('running') == 1 and posts[1]['t'] - r.fake.jobs[0]['made'] <= 70,
          'P4: a flaky GarlicSaves: no news from its errors, "running" said once, the backup after about 60 s (%.0f s)' % (posts[1]['t'] - r.fake.jobs[0]['made']),
          (len(posts), [s for _, s in r.status][:6]))

    logged = []
    r = wait('P2 encrypt, job gone after running (app.py\'s on_status)', [('ok', 2)], [[(0, 'running', ['Downloading files...']), (20, '!gone', [])]],
             op='encrypt', on_status=lambda s: logged.append('encrypt: ' + s))
    check(not isinstance(r.out, TypeError) and isinstance(r.out, new.GarlicError) and 'failed: no answer' in r.ulog[0],
          'P2: encrypt with an answer without a status: no TypeError (0.3.2: TypeError -> internal), lost after LOST_AFTER s', (r.out, r.ulog))

    hic = lambda age, n: ('!gone', []) if n % 13 == 0 else ('running', [L1, DL])
    r = wait('P11 stuck console, a "Job not found" hiccup every ~40 s', [('ok', 5), ('ok', 5)], [hic, QUICK])
    posts = r.fake.of('create')
    quiet = sorted({round(p['stepSince'] - Clock.EPOCH - r.t0) for _, p in r.pages if p and p['step'] in ('fetch', 'start')})
    check(len(posts) == 2 and r.won == 1 and posts[1]['t'] - r.fake.jobs[0]['made'] <= 70 and len(quiet) <= 2,
          'P11: hiccups are no news: the backup after about 60 s, stepSince stays put (%s)' % quiet, (len(posts), r.ulog))

    r = wait('P7 the result download times out', [('ok', 5)], [QUICK], before=lambda x: setattr(x.fake, 'netresult', True))
    check(isinstance(r.out, new.GarlicError) and 'failed: result not fetched' in r.ulog[0], 'P7: a result download that failed is "result not fetched", not "bad result"', r.ulog)

    r = wait('the result is not a ZIP', [('ok', 5)], [QUICK], before=lambda x: setattr(x.fake, 'badzip', True))
    check(isinstance(r.out, new.GarlicError) and 'no unlocked files' in str(r.out) and 'failed: bad result' in r.ulog[0] and r.pages[-1][1] is None,
          'bad result: GarlicError as 0.3.2, unlocks.log failed: bad result, page cleared', (r.out, r.ulog))

    print('found by the first full check (verify r1):')
    # ONE backup in a whole wait, also one longer than BACKUP_EVERY plus the last stretch (4 saves: 840 s, 8 saves: 1080 s).
    # After a backup that was refused or got no answer only st['backup'] keeps a second one away: the BACKUP_EVERY hold ends
    # about 685 s into the wait, before the too-late hold begins
    for saves in (4, 8):
        for label, act in (('refused (429)', ('429', 5, 1)), ('refused (a Cloudflare page)', ('html429', 5, 1)),
                           ('no connection', ('neterr', 2)), ('made, its answer lost', ('ghost', 30)),
                           ('no answer within its time-out', ('pytimeout',)), ('upload cut at its limit', ('ok', 500))):
            r = wait('%d saves, the first job stuck to the end, its backup %s' % (saves, label), [('ok', 5), act, ('ok', 5), ('ok', 5)],
                     [STUCK, STUCK, STUCK], nsaves=saves)
            posts = r.fake.of('create')
            check(len(posts) == 2 and isinstance(r.out, new.GarlicError) and str(r.out) == 'job timed out'
                  and posts[1]['t'] - r.fake.jobs[0]['made'] < 16 + new.STALL_AFTER + 10,
                  '%d saves, backup %s: exactly ONE backup request in the whole %d s wait, then "job timed out"'
                  % (saves, label, deadline('decrypt', saves)), [round(q['t'] - r.t0, 1) for q in posts])

    # BACKUP_EVERY's two sources, waits chained on one engine: backup_at is the backup request itself, made or not (the next
    # slow decrypt is held "recent backup" until it + BACKUP_EVERY), or the end of a wait whose job may still run at
    # GarlicSaves (lost, the key refused: held "job left"); a wait whose only job failed leaves nothing to hold
    for label, creates, plans, kind in (
            ('its backup refused (429), then the first job done', [('ok', 5), ('429', 5, 1)], [STUCK + [(300, 'done', [L1, DL, D1, D2])]], 'request'),
            ('its backup without an answer, then the first job done', [('ok', 5), ('neterr', 2)], [STUCK + [(300, 'done', [L1, DL, D1, D2])]], 'request'),
            ('its only job lost (no usable answer)', [('ok', 5)], [[(0, 'running', [L1]), (10, '!neterr', [])]], 'end'),
            ('the key refused on a status read', [('ok', 5)], [[(0, 'running', [L1]), (10, '!badkey', [])]], 'end'),
            ('its only job failed', [('ok', 5)], [[(0, 'running', [L1]), (10, 'failed', [L1])]], None)):
        r1 = wait('chain, wait 1: ' + label, creates, plans)
        asked = r1.fake.of('create')[1:]
        at, left = getattr(r1.g, 'backup_at', None), getattr(r1.g, 'backup_left', None)
        want = {'request': (asked[0]['t'] if asked else -1, False), 'end': (r1.clk.t, True), None: (None, None)}[kind]
        check((at is None and want[0] is None or at is not None and want[0] is not None and abs(at - want[0]) < 1e-6) and left is want[1],
              'chain, wait 1 (%s): backup_at %s' % (label, {'request': 'is the backup request, backup_left False',
                                                             'end': 'is the end of the wait, backup_left True', None: 'not set'}[kind]),
              (at, left, want))
        r2 = wait('chain, wait 2 right after "%s": 8 saves, stuck at once' % label, [('ok', 5), ('ok', 5)], [STUCK, QUICK], g=r1.g, nsaves=8)
        posts, made = r2.fake.of('create'), r2.fake.jobs[0]['made']
        if kind is None:
            ok = (len(posts) == 2 and posts[1]['t'] - made < 16 + new.STALL_AFTER + 10
                  and not any('no other one within' in s or 'may still run there' in s for _, s in r2.said))
            what = 'nothing held: its backup at the usual time'
        else:
            until = (asked[0]['t'] if kind == 'request' else r1.clk.t) + new.BACKUP_EVERY
            said = 'a backup job went out' if kind == 'request' else 'may still run there'
            ok = len(posts) == 2 and until - 0.01 <= posts[1]['t'] <= until + 3.7 and sum(said in s for _, s in r2.said) == 1
            what = ('held "recent backup" (said once) until the backup request + BACKUP_EVERY, then sent' if kind == 'request'
                    else 'held "job left" (said once) until the end of wait 1 + BACKUP_EVERY, then sent')
        check(ok and r2.won == 1, 'chain, wait 2 after "%s": %s' % (label, what),
              ([round(q['t'] - made, 1) for q in posts], [s for _, s in r2.said if 'backup' in s][:3]))

    # READ_TRIES decides too: status reads that get no answer at all take curl -m 50 (or the 60 s time-out) each, so
    # LOST_AFTER passes at the first or second of them; the job is lost only at the READ_TRIES-th in a row
    for kind, label in (('!timeout', 'no answer within curl -m'), ('!pytimeout', "no answer within subprocess.run's time-out")):
        r = wait('one job, from 10 s its status reads get %s' % label, [('ok', 5)], [[(0, 'running', [L1]), (10, kind, [])]])
        reads = r.fake.of('status', 0)
        heard = max(q['answered'] for q in reads if q.get('said'))
        bad = [q for q in reads if q['t'] >= heard]
        check(isinstance(r.out, new.GarlicError) and 'failed: no answer' in r.ulog[0] and len(r.fake.of('create')) == 1
              and len(bad) == new.READ_TRIES and r.clk.t - heard >= new.LOST_AFTER,
              'READ_TRIES (%s): lost only at the 3rd unusable read in a row (%d), %.0f s after its last usable answer'
              % (label, len(bad), r.clk.t - heard), (r.ulog, [round(q['t'] - r.t0, 1) for q in bad]))

    # a status that is blank, null or not text is no usable answer: never on_status, and its console lines are no news
    for odd, shown in (('!empty', '""'), ('!ws', '"   "'), ('!none', 'null'), ('!int', '5')):
        hic = lambda age, k, odd=odd: (odd, [L1, DL, 'Something new']) if k % 4 == 0 else ('running', [L1, DL] if age >= 16 else [L1])
        r = wait('every 4th status read answers status %s, console stuck' % shown, [('ok', 5), ('ok', 5)], [hic, QUICK])
        posts = r.fake.of('create')
        check(r.won == 1 and len(posts) == 2 and posts[1]['t'] - r.fake.jobs[0]['made'] <= 16 + new.STALL_AFTER + 7
              and all(isinstance(s, str) and s.strip() for _, s in r.status) and not any('Something new' in m for _, m in r.lines + r.status),
              'status %s: no usable answer: nothing to on_status, its console line no news, the backup about 60 s after the last real step' % shown,
              ([s for _, s in r.status][:6], [round(q['t'] - r.fake.jobs[0]['made'], 1) for q in posts]))

    # status reads refused for the rate limit (429): _json (as in 0.3.2) waits each one out inside the read and says so
    # (note). Only a refused new job holds a backup (refused_until, "rate limit"): such reads set no refused_until, and the
    # backup goes at the first usable read after them once the job has shown no new step for STALL_AFTER s
    r = wait('status reads refused for the rate limit (429) from 40 s to 160 s, console stuck since 16 s', [('ok', 5), ('ok', 5)],
             [STUCK + [(40, '!429', []), (160, 'running', [L1, DL])], QUICK], nsaves=8)
    reads, posts = r.fake.of('status', 0), r.fake.of('create')
    refused = [q for q in reads if q.get('code') == 429]
    after = next((q for q in reads if refused and q['t'] > refused[-1]['t'] and q.get('said')), None)
    check(len(refused) >= 3 and r.g.refused_until == 0 and any(x.startswith('GarlicSaves is busy (rate limit): waiting') for x in r.notes)
          and after is not None and len(posts) == 2 and abs(posts[1]['t'] - after['answered']) < 0.01 and r.won == 1,
          'status reads refused (429): waited out inside the read (said in the notes), no refused_until, the backup held by none of '
          'them: it goes at the first usable read after them (%d refused reads)' % len(refused),
          (len(refused), r.g.refused_until, r.notes[:3], after and round(after['answered'] - r.t0, 1), [round(q['t'] - r.t0, 1) for q in posts]))

    # a refused backup leaves rate_limited_at as it was, also when that is an earlier refusal of this wait's first upload
    r = wait('first upload refused once (429, 20 s), then made; stuck; its backup refused too', [('429', 20, 1), ('ok', 5), ('429', 5, 1)],
             [STUCK + [(400, 'done', [L1, DL, D1, D2])]])
    posts = r.fake.of('create')
    first = Clock.EPOCH + posts[0]['answered']
    check(r.won == 0 and len(posts) == 3 and r.waits == [20, 0] and re.search(r'backup: asked \d+\.\d, refused \|', r.ulog[0])
          and abs((getattr(r.g, 'rate_limited_at', None) or 0) - first) < 1e-6,
          'refused backup after an earlier refusal: rate_limited_at keeps the first upload\'s refusal (garlic_limited still sees it)',
          (getattr(r.g, 'rate_limited_at', None), first, r.waits, r.ulog))

    print('encrypt:')
    r = wait('encrypt, fast', [('ok', 2)], [[(0, 'running', E_LINES[:1]), (3, 'done', E_LINES)]], op='encrypt')
    check(r.won == 0 and [s for _, s in r.status] == ['running', 'done'] and 'encrypt ok | 1 save' in r.ulog[0], 'encrypt fast: statuses as before, one unlocks.log line', (r.status, r.ulog))
    r = wait('encrypt, stuck 5 min', [('ok', 2), ('ok', 2)], [[(0, 'running', E_LINES[:1]), (300, 'running', E_LINES[:3]), (310, 'done', E_LINES)], QUICK], op='encrypt')
    check(r.won == 0 and len(r.fake.of('create')) == 1 and any(s.startswith('still waiting for GarlicSaves (its console is fetching the files') for _, s in r.said)
          and 'backup: no |' in r.ulog[0], 'encrypt stuck: never a backup, the timer lines come', r.said)
    check(any(p and p['step'] == 'work' and p['n'] is None for _, p in r.pages), 'encrypt: page work without numbers')

    print('the fast path as before (0.3.2 garlic.py as the control):')

    def same(op, plan, hooks):
        a = wait('control new %s hooks=%s' % (op, hooks), [('ok', 6)], [plan], op=op, mod=new, audit_it=False, hooks=hooks)
        b = wait('control 0.3.2 %s' % op, [('ok', 6)], [plan], op=op, mod=old, audit_it=False, hooks=False)
        pick = lambda r: ([(q['kind'], q['m'], q['timeout'], q['t'] - r.t0) for q in r.fake.reqs], r.status, r.lines, r.notes,
                          sorted(os.path.basename(k) for k in (r.out if isinstance(r.out, dict) else {})) if op == 'decrypt' else os.path.basename(str(r.out)))
        return pick(a), pick(b)

    for op, plan in (('decrypt', QUICK), ('encrypt', [(0, 'running', E_LINES[:1]), (3, 'done', E_LINES)])):
        for hooks in (False, True):
            a, b = same(op, plan, hooks)
            check(a == b, 'fast %s (hooks %s): the same requests (kind, curl -m, timeout, when), statuses, lines, notes and result as 0.3.2' % (op, hooks), (a, b))

    # test_derive section 8 and 9 replicas
    for mod in (new, old):
        clk = Clock(); waits = []; seen = []

        def run(cmd, **kw):
            cmd = for_fake(cmd, {k: v for k, v in kw.items() if k not in CURL_KW}); seen.append((cmd, kw))
            if len(seen) == 1:
                return subprocess.CompletedProcess(cmd, 0, b'{"error":"Rate limit exceeded"}\n#gse#429 1', b'')
            return subprocess.CompletedProcess(cmd, 0, b'{"job_id":"0123abcd-0000-4000-8000-000000000002","job_token":"t"}\n#gse#200 ', b'')
        real_t, real_run = mod.time, mod.subprocess.run
        mod.time = types.SimpleNamespace(time=clk.time, monotonic=clk.monotonic, sleep=clk.sleep)
        mod.subprocess.run = run
        try:
            g = mod.Garlic(server=FAKE_SERVER, key='test-key', proxy=''); g.curl = 'curl'; g.on_wait = waits.append
            jid = g._submit({'operation': 'decrypt', 'platform': 'ps5'}, [(__file__, 'x')])
        finally:
            mod.time, mod.subprocess.run = real_t, real_run
        check(waits == [1, 0] and len(seen) == 2 and seen[1][0][seen[1][0].index('-m') + 1] == '310' and seen[1][1]['timeout'] == 320
              and getattr(g, 'rate_limited_at', None),
              'test_derive 8/9 (%s): _submit waits a refusal out once, curl -m 310, rate_limited_at set as before' % mod.__name__, (waits, len(seen)))


# ================= C code identity (scenario 39), against the control =================
def t_code():
    src_new, src_old = (HERE / 'garlic.py').read_text('utf-8'), (BEFORE / 'garlic.py').read_text('utf-8')
    dn, do = defs(src_new), defs(src_old)
    changed = sorted(k for k in set(dn) | set(do) if dn.get(k) != do.get(k))
    # 0.6.4 (the owner: "the engine tests that fail now ... how to fix it?"): pinned to the last published editor, line for
    # line (engine\test_pins.py: 0.6.3, plus this update's own lines); every update since this round changed some of these
    # definitions on purpose, each with its own tests, so the old base could never pass again
    import test_pins
    mine = ['Garlic', 'Garlic._submit', 'Garlic.decrypt_many', 'Garlic.encrypt', 'Garlic._save_wait', 'Garlic._own_step', 'Garlic._read',
            'Garlic._watch', 'Garlic._backup', 'Garlic._made', 'Garlic._page', 'Garlic._wait_over', '_size', '_mmss', '_no_answer', '_mark',
            '_move', '_line', '_words', '_wait_cause', '_unlock_line']
    drifted = test_pins.drift('garlic.py')
    check(set(mine) <= set(changed) and not drifted and test_pins.module_same('garlic.py'),
          'code: this round\'s definitions changed or are new, and garlic.py is as in %s, line for line' % test_pins.BASE_NAME,
          ([k for k in mine if k not in changed], drifted))
    # OracleRelay changed on purpose on 2026-12-05 (it counts the transfer key's failures: app._send_upload stops its helper)
    kept = ['Garlic._wait', 'Garlic._json', 'Garlic._create', 'Garlic._pace', 'Garlic._wait_out', 'Garlic._curl', 'Garlic._ask',
            'Garlic.derive', '_key_line']
    check(all(k in dn and k in do and dn[k] == do[k] for k in kept),
          'code: _wait, _json, _create, _pace, _wait_out, _curl, _ask, derive and _key_line are there and as they were',
          [k for k in kept if not (k in dn and k in do and dn[k] == do[k])])
    sub = [x for x in difflib.unified_diff(do['Garlic._submit'].splitlines(), dn['Garlic._submit'].splitlines(), lineterm='', n=0)
           if x[:1] in '+-' and not x.startswith(('+++', '---'))]
    check(len([x for x in sub if x.startswith('-')]) == 6, '_submit: 6 lines replaced (signature, docstring, last/was, the loop, _create; 2.1.23 the pause between two tries: it ends with the task), the rest added', sub)


# ================= A app.py =================
def job_literal(src):
    """The JOB literal of an app.py source, as a dict."""
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'JOB' for t in n.targets))
    return ast.literal_eval(node.value)


def t_app():
    # A1 at import
    check(all(A1_AT_IMPORT), 'A1 the hooks are set at import; JOB["garlicJob"] is None', A1_AT_IMPORT)

    # A2 an account job (start_job, load_account, unlock_slots) whose first GarlicSaves job stalls, as today
    OWNER, TITLE = '1a2b3c4d', 'PPSA01547'          # made up
    sess = TMP / 'sess'
    saves = sess / 'lib' / 'Saves' / OWNER / TITLE
    saves.mkdir(parents=True)
    for n, size in (('sdimg_SAVEDATASARC0000', 8_000_000), ('sdimg_SAVEDATASARC0001', 20_000_000)):
        with open(saves / n, 'wb') as f:
            f.truncate(size)
    acc = {'entryId': 1, 'owner': OWNER, 'title': TITLE, 'name': 'Player', 'downloaded': True}

    clk = Clock()
    fake = Fake(clk, [('ok', 23), ('ok', 22)], [STUCK + [(320, 'running', [L1, DL]), (330, 'done', [L1, DL])], QUICK])
    infos = []
    real_run, real_time = garlic.subprocess.run, garlic.time
    saved_g, saved_tokens = dict(vars(app.G)), dict(app.G.tokens)
    app.G.server, app.G.key, app.G.proxy, app.G.curl = FAKE_SERVER, 'test-key', '', 'curl'
    garlic.subprocess.run = fake.run
    garlic.time = types.SimpleNamespace(time=clk.time, monotonic=clk.monotonic, sleep=clk.sleep)     # app.time stays real
    app.G.on_job = lambda info: (infos.append(info), app.garlic_job(info))
    try:
        app.JOB['status'] = 'idle'
        app.start_job('account', lambda: app.load_account(sess, acc))
        t_end = time.monotonic() + 10
        while app.JOB['status'] == 'running' and time.monotonic() < t_end:
            time.sleep(0.05)
    finally:
        garlic.subprocess.run, garlic.time = real_run, real_time
        vars(app.G).clear(); vars(app.G).update(saved_g)          # app.G as at import: its hooks, server, key, proxy and curl
        app.G.tokens.clear(); app.G.tokens.update(saved_tokens)
    job = json.loads(json.dumps(app.JOB))
    steps = [(i['step'], i['backup']) if i else None for i in infos]
    check(job['status'] == 'error' and job['error']['code'] == 'no_story_slot', 'A2 the job ends (no_story_slot: the fake result holds no readable save)', job['error'])
    check(steps and steps[0] == ('send', None) and ('backup', None) in steps and any(s and s[1] == 'sent' for s in steps)
          and ('result', 'sent') in steps and steps[-1] is None and app.JOB['garlicJob'] is None,
          'A2 the page infos: send ... backup ... backup sent ... result, then None; JOB["garlicJob"] is None after', steps)
    msgs = [x['m'] for x in job['log']]
    check(any(m.startswith('unlock 2 saves in one job: still waiting for GarlicSaves (') for m in msgs)
          and any('sending a backup job' in m for m in msgs) and any('backup job made' in m for m in msgs)
          and any(m.startswith('GarlicSaves worker: backup job: ') for m in msgs), 'A2 the job log: still waiting, the backup sent and made, its worker lines tagged', msgs)
    ul = (app.DATA / 'logs' / 'unlocks.log').read_text('utf-8').splitlines()
    check(len(ul) == 1 and ' engine=%d decrypt ok | 2 saves, 28.0 MB | ' % os.getpid() in ul[0], 'A2 logs\\unlocks.log: exactly one line, "<time> engine=<pid> decrypt ok | 2 saves, 28.0 MB | ..."', ul)

    # A3 public_state carries it (no route lookup: same_subnet would connect a UDP socket to the PS5 port 1006)
    real_subnet = app.same_subnet
    app.same_subnet = lambda host: ROUTES.append(host)
    real_ipv6, app.ipv6_view = app.ipv6_view, lambda: None      # 0.9.1: nor this PC's network adapters
    try:
        sample = {'op': 'decrypt', 'since': 1795400000.1, 'step': 'fetch', 'n': None, 'of': None, 'stepSince': 1795400039.2, 'backup': None}
        app.garlic_job(sample)
        s = app.public_state()
        check(json.loads(json.dumps(s['job']))['garlicJob'] == sample, 'A3 public_state()["job"] carries garlicJob, JSON-safe')
        app.garlic_job(None)
        check(app.public_state()['job']['garlicJob'] is None, 'A3 garlic_job(None) clears it')
    finally:
        app.same_subnet, app.ipv6_view = real_subnet, real_ipv6

    # A4 app.py against backups\before-0.3.3\engine\app.py: module level only, two new definitions (no VERSION pin here)
    src_new, src_old = (HERE / 'app.py').read_text('utf-8'), (BEFORE / 'app.py').read_text('utf-8')
    dn, do = defs(src_new), defs(src_old)
    changed = sorted(k for k in set(dn) | set(do) if dn.get(k) != do.get(k))
    import test_pins
    drifted = test_pins.drift('app.py')
    check({'garlic_job', 'unlock_line'} <= set(changed) and 'garlic_job' not in do and 'unlock_line' not in do and not drifted,
          'A4 app.py: garlic_job and unlock_line are new against backups\\before-0.3.3, and every definition is as in %s, line for '
          'line (but for this update\'s pinned lines)' % test_pins.BASE_NAME, drifted)
    lit_new, lit_old = job_literal(src_new), job_literal(src_old)
    # 2.1.23: and 'svc': None, what both services do for a save task (engine/smart.py; its checks: test_smart.py)
    check(lit_new.get('garlicJob', 0) is None and lit_new.get('svc', 0) is None and not {'garlicJob', 'svc'} & set(lit_old)
          and {k: v for k, v in lit_new.items() if k not in ('garlicJob', 'svc')} == lit_old,
          'A4 app.py: the JOB literal holds \'garlicJob\': None and \'svc\': None, its other keys as before', (lit_new, lit_old))
    check(src_new.count('G.on_job = garlic_job') == 1 and src_new.count('G.unlock_log = unlock_line') == 1,
          'A4 app.py: "G.on_job = garlic_job" and "G.unlock_log = unlock_line" each appear once',
          (src_new.count('G.on_job = garlic_job'), src_new.count('G.unlock_log = unlock_line')))


# ================= S static =================
def t_static():
    check('axo_limits' not in (HERE / 'garlic.py').read_text('utf-8'),
          'S garlic.py never mentions axo_limits: a backup job holds, spends or refunds no save')
    users = {}          # what -> the top-level definitions of app.py that use it
    for top in ast.parse((HERE / 'app.py').read_text('utf-8')).body:
        owner = top.name if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else '<module>'
        for x in ast.walk(top):
            if isinstance(x, ast.Name) and x.id in ('hold_save', 'settle_save'):
                users.setdefault(x.id, set()).add(owner)
            elif isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == 'axo_limits' and x.attr in ('hold', 'spend', 'refund'):
                users.setdefault('axo_limits.' + x.attr, set()).add(owner)
    check(users == {'hold_save': {'job_upload'}, 'settle_save': {'job_upload'}, 'axo_limits.hold': {'hold_save'},
                    'axo_limits.spend': {'settle_save'}, 'axo_limits.refund': {'settle_save'}},
          'S app.py: hold_save and settle_save are used by job_upload only, axo_limits.hold by hold_save only, spend and refund by '
          'settle_save only: saves are held and spent for an upload only', users)


# ================= main =================
def changed_names(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))[:20]


def has_pycache(snapshot):
    return any('__pycache__' in k.split('/') for k in snapshot)


def main():
    global old
    t0 = time.monotonic()
    saved = {k: getattr(app, k) for k in ('DATA', 'HISTORY_FILE', 'UNLOCKED', 'SWAP_LIB', 'OUTFIT_NAMES', 'CLEANUP_SCOPE')}
    quiet = True
    try:
        app.DATA = TMP / 'data'                             # never the editor's real data folder
        app.DATA.mkdir(parents=True)
        app.HISTORY_FILE = app.DATA / 'history.jsonl'
        app.UNLOCKED, app.SWAP_LIB = app.DATA / 'cache' / 'unlocked', app.DATA / 'swaplib'
        app.OUTFIT_NAMES = app.DATA / 'outfit_names.json'
        app.CLEANUP_SCOPE = lambda proc: False              # the editor's cleanup may end nothing here
        try:
            old = load_old_garlic()
        except Exception:
            check(False, 'the control: backups\\before-0.3.3\\engine\\garlic.py runs', traceback.format_exc()[-2000:])
        for name, fn in (('R the real constants', t_constants), ('W the wait: decrypt_many and encrypt, scenarios 1-38', t_wait),
                         ('C code identity against 0.3.2\'s garlic.py (scenario 39)', t_code), ('A app.py', t_app), ('S static', t_static)):
            print('---- ' + name, flush=True)
            t1 = time.monotonic()
            try:
                fn()
            except Exception:
                check(False, '%s raised' % name, traceback.format_exc()[-2000:])
            print('     (%.1f s)' % (time.monotonic() - t1), flush=True)
    finally:
        quiet = wait_for(lambda: app.JOB['status'] != 'running', 30)     # A2's job thread is over before anything goes back
        if quiet:                                           # else the guards and the temp folders stay: that thread meets only them
            subprocess.run, subprocess.Popen = REAL_RUN, REAL_POPEN
            for k, v in saved.items():
                setattr(app, k, v)
        print('---- Z no process, no socket, nothing written', flush=True)
        if not quiet:
            check(False, 'A2\'s job is over', app.JOB['status'])
        procs = [e for e in AUDITED if not e.startswith('socket.')]
        check(not CALLED and not STRAY and not procs,
              'no process: the real subprocess.run and subprocess.Popen were never called (the fake GarlicSaves got only curl\'s '
              'command lines for it), and nothing else started or ended a program', CALLED + STRAY + procs)
        socks = [e for e in AUDITED if e.startswith('socket.')]
        check(not socks and not ROUTES, 'no socket: none was made, connected, bound or looked up, and public_state asked no route to the PS5',
              (socks[:20], ROUTES))
        data_after, backups_after = names_and_times(ROOT / 'data'), names_and_times(BEFORE.parent)
        check(data_after == DATA_BEFORE and not has_pycache(data_after),
              'nothing written in the project\'s own data folder (names and times as before, no __pycache__)', changed_names(DATA_BEFORE, data_after))
        check(backups_after == BACKUPS_BEFORE and not has_pycache(backups_after),
              'nothing written into backups\\before-0.3.3 (names and times as before, no __pycache__)', changed_names(BACKUPS_BEFORE, backups_after))
        if quiet:
            shutil.rmtree(TMP, ignore_errors=True)
    print('     (%.0f s in all)' % (time.monotonic() - t0), flush=True)
    print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)), flush=True)
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()

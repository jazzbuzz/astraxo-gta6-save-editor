# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-12 (Trial, "Add anyway"): a ready outfit of the game's Saved Outfits list that is blocked ONLY by costume pieces the
character can not own (Save Garage's unowned_garment / unverified_garment; Save Garage by NotHGM, GPL-3.0) goes in when the
page asks for it by name: the 'named' change's allow [n] (neon_outfits._allow_refusal, named_blocked's 'allow',
_refuse_blocked, apply_changes, named_say, trial_picks; app._trial_picks). On the owner's newest decrypted save (session
20261212-170119, SARC0005; read only) and the saves of testdata/outfits (test_neon_outfits.py says where each came from), in
memory only: nothing is written to a file.

  "Main's engine" is the engine of commit 06162f3 (main as this branch started from it), taken with git archive into a
  temp folder and run in a process of its own; without git or that commit, the checks against it are skipped.

  A  the 4 outfits of that save (Lucia's Checkered Racer 1057, What's in the Bag? 1058, Black Cat 1059; Jason's Jason Police
     1056; and on a test save): marked allow, on the page's list too; refused without allow exactly as main's engine refuses
     them; written with allow [n], and the log names it with its costume pieces' ids (Trial); allow is per outfit. An
     outfit in allow that is not blocked (Lucia's Dirt Bike 11 on save02) goes in exactly as without allow, no Trial words
  B  read back after the write (money.patch, as the Prepare writes it): the record in its place, the other character's data
     the same, Active / Preferred the same, no new Save Doctor finding, outfit_list shows it held; the clothes rows added
     are exactly look_clothes' give (no costume piece is given); its record undoes it
  C  allow lifts no other block: the cases the lead named and one outfit of each other kind found on the saves, each with
     allow [n]: refused with the same entry as main's engine gives without it, nothing written
  D  a bad allow (not a list, not whole numbers, not one of pick, one twice) is refused as a bad request (not_in_catalog),
     nothing written
  E  every entry without allow is exactly main's, every outfit of both characters on 6 saves; an entry with allow is
     main's plus 'allow': True
  F  the rule against the Outfit editor's own guard: every outfit marked allow passes app._oe_guard (its LOOK RECORDS rule
     too) and Save Garage's check with allowUnwritten, in the same place on the same save; none it refuses is marked. And
     the trial marks (trial_picks, app._trial_picks); the probe is not kept after a check

  python -I -X utf8 -B engine/test_outfit_anyway.py [--pin <commit>]      exit 0 = every check passed
"""
import atexit, glob, io, json, os, random, re, shutil, subprocess, sys, tarfile, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import app, money as M, neon_outfits as O, save_doctor   # noqa: E402
from sgx import outfiteditor as OE                       # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
MP = {'presets': True, 'outfitwear': True, 'garments': True}
PIN = sys.argv[sys.argv.index('--pin') + 1] if '--pin' in sys.argv else '06162f3'   # main as this branch started from it
FOUR = {0: (1057, 1058, 1059), 1: (1056,)}
PASSED, FAILED, SKIPPED = [], [], []


def check(ok, name, info=''):
    (PASSED if ok else FAILED).append(name)
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  %s' % (info,)), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('SKIP %s (%s)' % (name, why), flush=True)


def plain(x):
    """As JSON has it (main's answers come that way)."""
    return json.loads(json.dumps(x))


def entries(b):
    ents, secs, *_ = M._load(b)
    return O._outfit_entries(secs[M._sec(ents, O.SEC_LOOKS)])


def offer(n):
    return {o['n']: o for o in O.named_offer(n)}


def change_for(b, n, k, allow=None):
    """The 'named' change the page sends to add outfit k alone, and its place: into the place the list fills first; on a full
    list a replace of the first place in use nobody wears (as named_blocked checks it). With allow when given."""
    ents, secs, *_ = M._load(b)
    e = O._outfit_entries(secs[M._sec(ents, O.SEC_LOOKS)])[n]
    by_key = {x['key']: x for x in e['slots']}
    v = next(r for r in O.unlock_rows(ents, secs) if r['kind'] == 'named' and r['inv'] == n)['value']
    full = sum(not O._vacant(by_key[x]) for x in O.LABEL_ORDER) >= O.LIST_LIMIT
    free = [] if full else [x for x in O.LISTED if O._vacant(by_key[x])]
    at = free[0] if free else next(x for x in O.LISTED if not O._vacant(by_key[x]) and x not in (e['active'], e['preferred']))
    clear = [] if free else ['%08x' % at]
    ch = {'src': 'named', 'inv': n, 'idx': 0, 'value': v, 'newValue': v + 1 - len(clear), 'pick': [k], 'clear': clear,
          'place': [[k, '%08x' % at]] if clear else []}
    if allow is not None:
        ch['allow'] = allow
    return ch, at


def attempt(b, changes):
    """apply_changes on the save's sections in memory: (refusal or None, the sections after, log, records, sections before)."""
    ents, secs, *_ = M._load(b)
    work, log = list(secs), []
    try:
        done = O.apply_changes(ents, work, changes, log)
    except M.SaveError as e:
        return e, work, log, None, secs
    return None, work, log, done, secs


def refusal(err):
    return None if err is None else plain([str(err), getattr(err, 'detail', None), getattr(err, 'blocked', None)])


def costume(x):
    """The costume pieces ['%08x'] a block entry marked allow names (its why), in order: the ones let in as they are."""
    return list(dict.fromkeys(p for _, ps in x.get('why') or [] for p in ps))


# ======================================================================= the saves
def owner_save():
    """The owner's newest save the lead named (session 20261212-170119, SARC0005), read only; None when not on this PC."""
    hits = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '20261212-170119',
                                         'dec', '*', 'SARC0005')))
    return hits[0] if hits else None


PATHS = {f: os.path.join(DATA, f) for f in sorted(os.listdir(DATA)) if f.endswith('.dat')}
check(len(PATHS) >= 10, 'the test saves are there (%d)' % len(PATHS))
OWNER = owner_save()
if OWNER:
    PATHS['owner SARC0005'] = OWNER
else:
    skip('the owner\'s save of 2026-12-12 (A, B, C on it)', 'not on this PC: the test saves only')
BYTES = {k: open(p, 'rb').read() for k, p in PATHS.items()}
E_SAVES = [s for s in ('owner SARC0005', 'save01.dat', 'save02.dat', 'save03.dat', 'owner_jason_police_SARC0002.dat', 'save10.dat')
           if s in BYTES]
A_SAVES = [s for s in ('owner SARC0005', 'save02.dat') if s in BYTES]

# ======================================================================= our answers (each refusal of Save Garage's check seen)
print('our named_blocked on %d saves' % len(E_SAVES), flush=True)
SEEN, OURS = {}, {}                     # (save, n, outfit) -> (probe, place, kits, _allow_refusal's answer); save -> n -> entries
_real = O._allow_refusal


def _spy(nth, o, have, probe, slot, kits, why, *a, **k):
    r = _real(nth, o, have, probe, slot, kits, why, *a, **k)
    SEEN[(CUR, nth, o['n'])] = (probe, slot, kits, r)
    return r


O._allow_refusal = _spy
try:
    for CUR in E_SAVES:
        OURS[CUR] = {}
        for n in (0, 1):
            O._BLOCKED.clear()                       # worked out again, so the spy sees each check
            OURS[CUR][n] = O.named_blocked(BYTES[CUR], n)
finally:
    O._allow_refusal = _real
OFFER = {n: offer(n) for n in (0, 1)}


def kinds_of(name, n, k):
    """The kinds of block of outfit k (C): its code; for one of Save Garage's check, each reason it has beyond costume pieces,
    or, when costume pieces are its only reasons, the rule _allow_refusal keeps it out by. [] for one marked allow."""
    x = OURS[name][n][k]
    if x['code'] != 'sg_refused':
        return [x['code']]
    codes = [c for c, _ in x.get('why') or []]
    s = SEEN.get((name, n, k))
    if s is None:                                   # not from the check: its item cap, after it
        return ['Save Garage\'s item cap' if codes == ['item_limit'] else 'sg_refused ' + '/'.join(codes)]
    if s[3] is None:
        return []
    if s[3] == 'reasons':
        return ['Save Garage: %s' % c for c in codes if c not in O.ALLOW_LIFTS]
    return ['costume pieces only, kept out by %s' % s[3]]


# the cases of C: the lead's (on the owner's save), then the first outfit of each kind not covered yet
NAMED_CASES = [('owner SARC0005', 0, 10054, 'Lucia The Missing Link 02: a hideout watch and the item cap'),
               ('owner SARC0005', 0, 10213, 'Lucia Flashback scenes 04: the item cap'),
               ('owner SARC0005', 1, 10282, 'Jason Fresh Evidence 01: a story piece'),
               ('owner SARC0005', 1, 1034, 'Jason Swim shorts: a piece the PS5 deletes (garment_dropped)'),
               ('owner SARC0005', 0, 1014, 'Lucia Tactical shirt and cargo pants: a way of wearing the game never uses (bad_state)')]
C_CASES, covered = [], set()
for name, n, k, what in NAMED_CASES:
    if name in OURS:
        C_CASES.append((name, n, k, what))
        covered.update(kinds_of(name, n, k) if k in OURS[name][n] else [])
for name in E_SAVES:
    for n in (0, 1):
        for k in OURS[name][n]:
            new = [x for x in kinds_of(name, n, k) if x not in covered]
            if new:
                covered.update(new)
                C_CASES.append((name, n, k, ', '.join(new)))

# ======================================================================= main's engine: 06162f3's, in a process of its own
def pinned_engine(pin):
    """The engine folder of commit `pin`, taken with git archive into a new temp folder that goes when the test ends (but
    for the 4,985 pictures of engine/rims, 63 MB; its JSON files, outfits.json among them, come): (folder, None), or
    (None, why) without git or that commit. Never the live main checkout: another session may be changing it, and after
    the merge it holds this very code."""
    git = shutil.which('git')
    if not git:
        return None, 'git is not on this PC'
    try:
        p = subprocess.run([git, '-C', os.path.dirname(HERE), 'archive', '--format=tar', pin, 'engine', ':(exclude)engine/rims/*.webp'],
                           capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        return None, 'git archive could not run: %s' % e
    if p.returncode or not p.stdout:
        return None, 'git archive %s: %s' % (pin, p.stderr.decode('utf-8', 'replace').strip()[:200] or 'nothing came')
    tmp = tempfile.mkdtemp(prefix='test_outfit_anyway_')
    atexit.register(shutil.rmtree, tmp, True)
    with tarfile.open(fileobj=io.BytesIO(p.stdout)) as t:
        t.extractall(tmp, filter='data')
    return os.path.join(tmp, 'engine'), None


MAIN_RUN = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import money as M, neon_outfits as O
job = json.loads(sys.stdin.read())
out = {'file': O.__file__, 'blocked': {}, 'refuse': []}
for name, path in job['blocked']:
    b = open(path, 'rb').read()
    out['blocked'][name] = {str(n): {str(k): v for k, v in O.named_blocked(b, n).items()} for n in (0, 1)}
for path, ch in job['refuse']:
    ents, secs, *_ = M._load(open(path, 'rb').read())
    work, log = list(secs), []
    try:
        O.apply_changes(ents, work, [ch], log)
        out['refuse'].append(None)
    except M.SaveError as e:
        out['refuse'].append([str(e), getattr(e, 'detail', None), getattr(e, 'blocked', None)])
print(json.dumps(out))
'''
main_engine, why_not = pinned_engine(PIN)
A_REFUSE = [(name, n, k, change_for(BYTES[name], n, k)[0]) for name in A_SAVES for n, ks in FOUR.items() for k in ks
            if k in OURS[name][n]]
C_REFUSE = [(name, n, k, change_for(BYTES[name], n, k, [k])[0]) for name, n, k, _ in C_CASES if k in OURS[name][n]]
THEIRS = None
if main_engine is None:
    skip('main\'s engine, commit %s (A, C and E against it)' % PIN, why_not)
else:
    job = {'blocked': [[name, PATHS[name]] for name in E_SAVES], 'refuse': [[PATHS[name], ch] for name, n, k, ch in A_REFUSE + C_REFUSE]}
    print('main\'s engine: commit %s, from git archive in %s' % (PIN, main_engine), flush=True)
    p = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-B', '-c', MAIN_RUN, main_engine], input=json.dumps(job), capture_output=True,
                       text=True, encoding='utf-8', timeout=1800, cwd=main_engine)
    try:
        THEIRS = json.loads(p.stdout)
    except ValueError:
        THEIRS = None
    check(THEIRS is not None and os.path.dirname(os.path.abspath(THEIRS['file'])) == os.path.abspath(main_engine),
          'main\'s engine (commit %s) answered from its own folder' % PIN, (p.returncode, p.stderr[-800:]))
# 2.2.0: five pieces have a name now that main's engine of then could only call by their number: its sentences, with these names in
NAMED = {'1aaa794b': 'Black Cat mask', '41102f7b': 'Briefs', 'b86d267c': 'Briefs', 'b2613700': 'Bra', 'b577082f': 'Bathrobe'}
named = lambda t: re.sub('|'.join(NAMED), lambda m: NAMED[m[0]], t) if isinstance(t, str) else t   # noqa: E731
says = lambda v: dict(v, text=named(v['text'])) if isinstance(v, dict) and 'text' in v else v   # noqa: E731
if THEIRS is not None:
    THEIRS['refuse'] = [r and [r[0], named(r[1]), says(r[2])] for r in THEIRS['refuse']]
    THEIRS['blocked'] = {f: {n: {k: says(v) for k, v in x.items()} for n, x in y.items()} for f, y in THEIRS['blocked'].items()}
NEWER = {'20023', '20024'}                          # SWAT gear, added after main's commit: no entry there to compare with
MAIN_A = dict(zip([(a, b, c) for a, b, c, _ in A_REFUSE], (THEIRS or {}).get('refuse', [])[:len(A_REFUSE)]))
MAIN_C = dict(zip([(a, b, c) for a, b, c, _ in C_REFUSE], (THEIRS or {}).get('refuse', [])[len(A_REFUSE):]))

# ======================================================================= A. the 4 outfits
print('A. the 4 outfits', flush=True)
WROTE = {}                                          # (save, n, k) -> the change written (B reads it back)
for name in A_SAVES:
    b = BYTES[name]
    for n, ks in FOUR.items():
        L = {x['n']: x for x in O.outfit_list(b, n)['named']['items']}
        for k in ks:
            o = OFFER[n][k]
            x = OURS[name][n].get(k)
            tag = '%s %s %d %s' % (name, O.WHO[n], k, o['name'])
            if not check(x is not None and x['code'] == 'sg_refused' and x.get('allow') is True and x.get('why')
                         and {c for c, _ in x['why']} <= set(O.ALLOW_LIFTS), 'A1 %s: blocked by costume pieces only, marked allow' % tag, x):
                continue
            check(L[k]['have'] is None and L[k].get('blocked') == x and L[k]['blocked']['allow'] is True,
                  'A2 %s: outfit_list (what the page gets) carries blocked.allow' % tag, L[k].get('blocked'))
            ch, at = change_for(b, n, k)
            err, work, log, _, secs = attempt(b, [ch])
            ok = err is not None and str(err) == 'outfit_blocked' and work == secs and not log and err.blocked == dict(x, n=k) \
                and err.detail == '%s: %s' % (O.WHO[n], x['text'])
            if THEIRS is not None:
                m = MAIN_A.get((name, n, k))
                bare = lambda v: {kk: vv for kk, vv in (v or {}).items() if kk != 'allow'}   # noqa: E731 - a main with this change marks it too
                ok = ok and m is not None and m[:2] == refusal(err)[:2] and bare(refusal(err)[2]) == bare(m[2])
            check(ok, 'A3 %s: without allow refused%s' % (tag, ' exactly as main\'s engine refuses it' if THEIRS is not None else ''),
                  (refusal(err), MAIN_A.get((name, n, k))))
            check(refusal(attempt(b, [dict(ch, allow=[])])[0]) == refusal(err), 'A3b %s: allow [] is no allow' % tag)
            err, work, log, done, secs = attempt(b, [dict(ch, allow=[k])])
            got = {q['key']: q for q in O._outfit_entries(work[M._sec(M._load(b)[0], O.SEC_LOOKS)])[n]['slots']}[at] if err is None else None
            check(err is None and got['label'] == o['label'] and len(log) == 1 and log[0]['what'] == 'named' and log[0]['added'] == [o['name']]
                  and log[0]['allowed'] == [o['name']] and log[0]['allowedPieces'] == [costume(x)] and costume(x)
                  and log[0]['trial'] is True and len(done[n]) == 1,
                  'A4 %s: with allow [n] it is written into %08x; the log names it, with its %d costume pieces' % (tag, at, len(costume(x))),
                  (refusal(err), log[0].get('allowedPieces') if log else None))
            if err is None:
                said = O.named_say(log[0])
                check(said.startswith("%s's Saved Outfits (Trial)" % O.WHO[n]) and 'can not own' not in said
                      and 'costume pieces let in as they are (Trial): %s (%s)' % (o['name'], ', '.join(costume(x))) in said,
                      'A5 %s: the log line says its costume pieces were let in as they are (Trial), with their ids' % tag, said)
                WROTE[(name, n, k)] = (dict(ch, allow=[k]), at)

# allow is per outfit: Lucia's three in one change
for name in A_SAVES:
    b = BYTES[name]
    st = O.named_state(entries(b)[0], 0)
    three = [k for k in FOUR[0] if OURS[name][0].get(k, {}).get('allow')]
    if st['room'] < 3 or len(three) < 3:
        skip('A6 %s: Lucia\'s three in one change' % name, 'room %d, %d marked' % (st['room'], len(three)))
        continue
    ch = dict(change_for(b, 0, three[0])[0], pick=three, newValue=change_for(b, 0, three[0])[0]['value'] + 3)
    err1 = attempt(b, [dict(ch, allow=three[:2])])[0]
    err, work, log, done, secs = attempt(b, [dict(ch, allow=three)])
    check(err1 is not None and str(err1) == 'outfit_blocked' and err1.blocked['n'] == three[2]
          and err is None and log[0]['allowed'] == [OFFER[0][k]['name'] for k in three] and len(log[0]['slots']) == 3
          and log[0]['allowedPieces'] == [costume(OURS[name][0][k]) for k in three],
          'A6 %s: Lucia\'s three in one change: refused while one of them is not in allow (that one named); with all three, all go in' % name,
          (refusal(err1), refusal(err)))

# allow on an outfit that is not blocked: it goes in exactly as without allow (the page's list may be older than the save)
name = 'save02.dat'
b = BYTES[name]
L = {x['n']: x for x in O.outfit_list(b, 0)['named']['items']}
free = [k for k, v in L.items() if v['have'] is None and 'blocked' not in v and not v.get('locked') and k not in OURS[name][0]]
k = 11 if 11 in free else free[0] if free else None
if k is None:
    skip('A7 %s: allow on an outfit that is not blocked' % name, 'no such outfit there')
else:
    tag = '%s Lucia %d %s' % (name, k, OFFER[0][k]['name'])
    ch, rng = change_for(b, 0, k)[0], M._RNG
    try:                                                # the same numbers for the new clothes rows in both writes
        M._RNG = random.Random(5)
        e0, w0, l0 = attempt(b, [ch])[:3]
        M._RNG = random.Random(5)
        e1, w1, l1 = attempt(b, [dict(ch, allow=[k])])[:3]
    finally:
        M._RNG = rng
    check(e0 is None and e1 is None and w1 == w0 and l1 == l0 and len(l1) == 1 and not {'allowed', 'allowedPieces'} & set(l1[0])
          and O.named_say(l1[0]) == O.named_say(l0[0]) and 'let in' not in O.named_say(l1[0]),
          'A7 %s, not blocked: with allow [n] written exactly as without it; no \'allowed\' in the log, no Trial words for costume pieces'
          % tag, (refusal(e0), refusal(e1), l1))
    said = app._trial_picks([dict(ch, allow=[k])])
    check(said == ['outfit list add %d' % k, 'outfit list add %d with Add anyway (costume pieces may go in as they are)' % k],
          'A7 %s: the trial line, written before the save is read, only says costume pieces may go in' % tag, said)

# the log in words (2026-12-12, review): the job log keeps 300 characters a line (app.log), so each outfit let in gets a line
# of its own with all its pieces' ids (the owner's PS5 test needs them), and app.py logs each line
x = {'what': 'named', 'inv': 0, 'added': ['Outfit %d' % i for i in range(10)], 'cleared': [], 'slots': [], 'clothes': 0,
     'leftOut': [], 'needs': [], 'trial': True, 'allowed': ['Outfit %d' % i for i in range(10)],
     'allowedPieces': [['%08x' % (0x2b000000 + i * 16 + j) for j in range(13)] for i in range(10)]}
lines = O.named_say(x).split('\n')
with open(os.path.join(HERE, 'app.py'), encoding='utf-8') as f:
    src = f.read()
check(len(lines) == 11 and all(len(s) <= 300 for s in lines) and lines[0].startswith("Lucia's Saved Outfits (Trial): added Outfit 0")
      and all(lines[i + 1].endswith('Outfit %d (%s)' % (i, ', '.join(x['allowedPieces'][i]))) for i in range(10))
      and "for line in neon_outfits.named_say(x).split('\\n'):" in src,
      'A8 the log: 10 outfits let in, each on a line of its own (all under 300 characters) with all its 13 pieces\' ids; '
      'app.py logs each line', [len(s) for s in lines])

# ======================================================================= B. read back
print('B. read back', flush=True)
for (name, n, k), (ch, at) in WROTE.items():
    b, o = BYTES[name], OFFER[n][k]
    tag = '%s %s %d %s' % (name, O.WHO[n], k, o['name'])
    ents, secs, *_ = M._load(b)
    i_inv, i_look = M._sec(ents, O.SEC_INV), M._sec(ents, O.SEC_LOOKS)
    have = O._owned_by(secs, i_inv, n)
    try:
        nb, mlog = M.patch(b, [ch], policy=MP)
    except M.SaveError as e:
        check(False, 'B %s: money.patch writes it' % tag, e)
        continue
    ents2, secs2, *_ = M._load(nb)
    E0, E1 = O._outfit_entries(secs[i_look]), O._outfit_entries(secs2[M._sec(ents2, O.SEC_LOOKS)])
    rec = lambda e: [(x['key'], x['kits'], x['label'], x['order']) for x in e['slots']]   # noqa: E731
    got = {x['key']: x for x in E1[n]['slots']}[at]
    check(got['kits'] == O._kits_for(o, have) and got['label'] == o['label'] and got['order'] == o['flag']
          and [r for r in rec(E0[n]) if r[0] != at] == [r for r in rec(E1[n]) if r[0] != at]
          and O.named_state(E1[n], n)['slots'][O.LABEL_ORDER.index(at)]['named'] == k,
          'B1 %s: the record (kits, label, flag) is in %08x; the other places as they were' % (tag, at))
    other = 1 - n
    inv0, inv1 = M._invs(secs[i_inv]), M._invs(secs2[M._sec(ents2, O.SEC_INV)])
    check(rec(E0[other]) == rec(E1[other]) and (E0[other]['active'], E0[other]['preferred']) == (E1[other]['active'], E1[other]['preferred'])
          and len(inv0) == len(inv1) and all(inv0[i] == inv1[i] for i in range(len(inv0)) if i != n),
          'B2 %s: the other character\'s outfits and inventory are the same' % tag)
    check((E0[n]['active'], E0[n]['preferred']) == (E1[n]['active'], E1[n]['preferred']), 'B3 %s: Active / Preferred unchanged' % tag)
    d0 = {p['id'] for p in save_doctor.scan(b)['problems']}
    d1 = {p['id'] for p in save_doctor.scan(nb)['problems']}
    check(d1 <= d0, 'B4 %s: no new Save Doctor finding' % tag, sorted(d1 - d0))
    item = next(x for x in O.outfit_list(nb, n)['named']['items'] if x['n'] == k)
    check(item['have'] == '%08x' % at and 'blocked' not in item and k not in O.named_blocked(nb, n),
          'B5 %s: outfit_list shows it held (%s), no longer blocked' % (tag, item['have']))
    check(any(x.get('what') == 'named' and x.get('allowed') == [o['name']] for x in mlog), 'B6 %s: money.patch\'s log names it as allowed' % tag)
    e2, s2, g2, h2, t2 = M._load(b)
    err, work, log, done, _ = attempt(b, [ch])     # its own write: the clothes' rows get new numbers each time
    check(err is None and O.undo(M._rebuild(h2, e2, work, g2, t2), plain(done[n][0])) == b, 'B7 %s: its record undoes it, byte for byte' % tag)
    if err is None:
        give = sorted(g & O.MASK for g in O.look_clothes(n, o['kits'], have)['give'])
        rows = sorted(it & O.MASK for _, it, _ in done[n][0]['garments']['rows'])
        new = sorted(g & O.MASK for g in O._owned_by(secs2, M._sec(ents2, O.SEC_INV), n) - have)    # in the save money.patch wrote
        pieces = {int(p, 16) & O.MASK for p in costume(OURS[name][n][k])}
        check(rows == give and new == give and not pieces & (set(rows) | set(new)),
              'B8 %s: the clothes rows added are exactly look_clothes\' give (%d), none of its %d costume pieces is given'
              % (tag, len(give), len(pieces)), (give, rows, new))

# ======================================================================= C. allow lifts no other block
print('C. allow lifts no other block (%d cases)' % len(C_CASES), flush=True)
EXPECT = {10054: lambda x: x['code'] == 'sg_refused' and x.get('why') and x['why'][0][0] == 'item_limit',
          10213: lambda x: x['code'] == 'sg_refused' and x.get('why') and x['why'][0][0] == 'item_limit',
          10282: lambda x: x['code'] == 'story_pieces',
          1034: lambda x: x['code'] == 'sg_refused' and {c for c, _ in x['why']} <= set(O.ALLOW_LIFTS),
          1014: lambda x: x['code'] == 'sg_refused' and 'bad_state' in {c for c, _ in x['why']}}
for name, n, k, what in C_CASES:
    x = OURS[name][n].get(k)
    tag = '%s %s %d %s' % (name, O.WHO[n], k, OFFER[n][k]['name'])
    if (name, n, k, what) in NAMED_CASES and not check(x is not None and EXPECT[k](x) and 'allow' not in x,
                                                        'C0 %s is blocked as the lead says (%s)' % (tag, what), x):
        continue
    if k == 1034 and name == 'owner SARC0005':
        check(SEEN.get((name, n, k), (0, 0, 0, None))[3] == 'garment_dropped',
              'C0 %s: with allowUnwritten Save Garage\'s check says garment_dropped' % tag)
    ch, at = change_for(BYTES[name], n, k, [k])
    err, work, log, _, secs = attempt(BYTES[name], [ch])
    ok = err is not None and str(err) == 'outfit_blocked' and work == secs and not log and err.blocked == dict(x, n=k) and 'allow' not in err.blocked
    if THEIRS is not None:
        ok = ok and refusal(err) == MAIN_C.get((name, n, k))
    check(ok, 'C %s (%s): with allow [n] refused, the same entry%s, nothing written'
          % (tag, what, ' as main\'s engine without allow' if THEIRS is not None else ''), (refusal(err), MAIN_C.get((name, n, k))))
print('  kinds of block met: %s' % ', '.join(sorted(covered)))
check(len(covered) >= 6, 'C: at least 6 kinds of block met (%d)' % len(covered))

# ======================================================================= D. a bad allow
print('D. a bad allow', flush=True)
name = A_SAVES[0]
b = BYTES[name]
ch, _ = change_for(b, 0, 1058)
BAD = [('a number', 1058), ('text', '1058'), ('None', None), ('a dict', {'1058': True}), ('a bool', [True]), ('text in it', ['1058']),
       ('a float', [1058.0]), ('not one of pick', [1059]), ('one twice', [1058, 1058]), ('with no pick', None)]
for what, a in BAD:
    c = dict(ch, pick=[], place=[], newValue=ch['value'], allow=[1058]) if what == 'with no pick' else dict(ch, allow=a)
    err, work, log, _, secs = attempt(b, [c])
    check(err is not None and str(err) == 'not_in_catalog' and work == secs and not log, 'D %s: allow %r -> not_in_catalog, nothing written'
          % (what, c['allow']), refusal(err))
try:
    M.patch(b, [dict(ch, allow='1058')], policy=MP)
    check(False, 'D through money.patch: a bad allow is refused')
except M.SaveError as e:
    check(str(e) == 'not_in_catalog', 'D through money.patch: a bad allow is refused (not_in_catalog)', e)

# ======================================================================= E. every other entry as main's
print('E. every entry as main\'s', flush=True)
if THEIRS is not None:
    total = marked = 0
    for name in E_SAVES:
        for n in (0, 1):
            ours, theirs = plain({str(k): v for k, v in OURS[name][n].items()}), THEIRS['blocked'][name][str(n)]
            bare = lambda v: {kk: vv for kk, vv in v.items() if kk != 'allow'}   # noqa: E731
            ours = {k: v for k, v in ours.items() if k in theirs or k not in NEWER}
            off = [k for k in ours if k not in theirs or ('allow' in ours[k] and (ours[k]['allow'] is not True or bare(ours[k]) != bare(theirs[k])))
                   or ('allow' not in ours[k] and ours[k] != theirs[k])] + [k for k in theirs if k not in ours]
            total += len(ours)
            marked += sum('allow' in v for v in ours.values())
            check(not off, 'E %s %s: %d entries, %d exactly as main\'s, %d main\'s plus allow' % (
                name, O.WHO[n], len(ours), sum('allow' not in v for v in ours.values()), sum('allow' in v for v in ours.values())), off[:5])
    check(total >= 300 and marked >= 50, 'E: %d entries compared, %d of them marked allow' % (total, marked))

# ======================================================================= F. the Outfit editor's own guard, the trial marks
print('F. the Outfit editor\'s guard, the trial marks', flush=True)
n_allow, n_refused, off = 0, 0, []
for (name, n, k), (probe, slot, kits, r) in SEEN.items():
    o, x = OFFER[n][k], OURS[name][n][k]
    who, sk = OE.WHO[n], '%08x' % slot
    edit = {who: {'slots': {sk: {'kits': [['%08x' % g, '%08x' % s] for g, s in kits], 'label': '%08x' % o['label'], 'flag': o['flag'],
                                 'allowUnwritten': True}}}}
    try:
        app._oe_guard(OE, probe, edit)
        takes = all(p in OE.ALLOWED_CODES for p in OE.check(probe, edit)[who][sk])
    except Exception:                    # noqa: BLE001 - the guard's or the check's refusal
        takes = False
    if x.get('allow'):
        n_allow += 1
        if not takes or r is not None:
            off.append((name, who, k, 'marked, the guard refuses'))
    elif not takes:
        n_refused += 1
    if (r is None) != bool(x.get('allow')):
        off.append((name, who, k, 'the mark is not _allow_refusal\'s answer'))
check(not off and n_allow >= 50 and n_refused >= 1,
      'F1 every outfit marked allow (%d) passes app._oe_guard and Save Garage\'s check with allowUnwritten in its place; '
      '%d the guard refuses, none of them marked' % (n_allow, n_refused), off[:5])
ch = {'src': 'named', 'inv': 0, 'idx': 0, 'value': 9, 'newValue': 10, 'pick': [1058], 'clear': [], 'place': [], 'allow': [1058]}
check(O.trial_picks([ch]) == [('named', 0, 1058, 'outfit'), ('named', 0, 'allow:1058', 'outfit')]
      and O.trial_picks([dict(ch, allow='x')]) == [('named', 0, 1058, 'outfit')],
      'F2 trial_picks: the add, and the allow as a trial of its own (a bad allow adds nothing there; apply_changes refuses it)')
check(app._trial_picks([ch]) == ['outfit list add 1058', 'outfit list add 1058 with Add anyway (costume pieces may go in as they are)'],
      'F3 app._trial_picks counts it as a Trial change, by name', app._trial_picks([ch]))
ents, secs, *_ = M._load(BYTES['save02.dat'])
nth_probe = O._probe(ents, secs)
o = OFFER[0][1058]
check(O._allow_refusal(0, o, None, nth_probe, O.LISTED[0], O._kits_for(o, ()), [['unowned_garment', []]]) == 'no_wardrobe'
      and O._allow_refusal(0, o, frozenset(), nth_probe, O.HIDDEN_SLOT, O._kits_for(o, ()), [['unowned_garment', []]]) == 'hidden_place'
      and O._allow_refusal(0, o, frozenset(), nth_probe, O.LISTED[0], O._kits_for(o, ()), [['unowned_garment', []], ['bad_state', []]]) == 'reasons'
      and O._allow_refusal(0, o, frozenset(), nth_probe, O.LISTED[0], O._kits_for(o, ()), []) == 'reasons',
      'F4 the rule itself: never without a clothing table that reads, never into the hidden place, never with another reason')
# no ready outfit on the saves holds these two, so they are put into one here (the rule's own answer, nothing written)
for g, want, what in ((0xaa9decef, 'hides_outfit', 'Lucia\'s Body Armor vest, not owned: only an owner can wear it'),
                      (0x03fc7fc1, 'not_compatible', 'Jason\'s vest: a piece of the other body')):
    got = O._allow_refusal(0, o, frozenset(), nth_probe, O.LISTED[0], O._kits_for(o, ()) + [(g, O.STATE_BASE)], [['unowned_garment', []]])
    check(got == want, 'F5 %s keeps it out, allowUnwritten or not (%s)' % (what, want), got)

# Save Garage's reading of a probe (_SG_EV) is kept while that probe's outfits are checked, then dropped with the probe
b2, seen = BYTES['save02.dat'], []


def _spy_ev(*a, **k):
    r = _real(*a, **k)
    seen.append(any(p is a[3] for p, _, _ in O._SG_EV))        # a[3]: the probe being checked
    return r


O._allow_refusal = _spy_ev
try:
    O._BLOCKED.clear()
    O.named_blocked(b2, 0)
    kept_list = len(O._SG_EV)
    attempt(b2, [dict(change_for(b2, 0, 1058)[0], allow=[1058])])
    kept_write = len(O._SG_EV)
finally:
    O._allow_refusal = _real
check(any(seen) and kept_list == 0 and kept_write == 0,
      'F6 the probe (about 2 MB) is kept only while its outfits are checked: not after named_blocked, not after a write',
      (seen[:6], kept_list, kept_write))

print('%d passed, %d failed, %d skipped' % (len(PASSED), len(FAILED), len(SKIPPED)))
sys.exit(1 if FAILED else 0)

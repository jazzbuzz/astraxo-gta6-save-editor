# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of the zero bytes after a save's JSON, as money._rebuild writes them, against the saves on this PC. No PS5,
no GarlicSaves, no network: the editor data folder and the Documents exports are only read, nothing is written there, and a
file named config.json (the editor's settings, with its GarlicSaves key) is never opened, not even for its first bytes.

  python engine/test_padding.py [<editor data folder> [<Documents\\GTA VI Saves>]]

Not part of the build (nothing imports it). The game's rule, measured 2026-12-01 on the 116 distinct game-written saves on
this PC: the JSON document ends at E (the last section's offset + length + the 4-byte tail ']\\r\\n}'), only zero bytes
follow, and the file is 16 * ceil((E + 2) / 16) bytes, so 2..17 zero bytes. The rule is written out again here, on its
own, and every check compares money's output with it:
  1. every game-written save on this PC follows the rule, and _load + _rebuild with no change gives back the same bytes;
     every other save (our edits, Save Swap sources) comes back with the same JSON and the game's padding
  2. one game save per value of E % 16 grows and shrinks by 0..64 bytes (a longer or shorter amount in a money field,
     written with money._set as money.patch writes amounts); money.patch money edits that grow or shrink a save
  3. the edits that grow a save the most, as the page sends them (Tier 4 plus every outfit and trophy set, checking and
     savings to 999,999,999, wallet cash full), through money.patch as app.py runs it, on a sample of game saves
  4. the uploads that got the padding wrong (0 or 1 zero bytes where the game writes 16 or 17, and one padded back to its
     original length): their edits run again on the same downloaded save, and their own JSON rebuilt
Saves are named by session, slot and date only, never by PS5 user.
"""
import collections, hashlib, json, os, struct, sys, tempfile, time, zipfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money

sys.stdout.reconfigure(errors='replace')
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'GTA6SaveEditor'
DOCS = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / 'Documents' / 'GTA VI Saves'
TAIL, GROW = b']\r\n}', 64
N_PATCH, N_TIER4 = 8, 10                     # saves for the money edits (2) and for the biggest edits (3)
# (session, slot folder, game file, zero bytes in the upload, zero bytes the game writes after that JSON)
BAD_UPLOADS = (('20261126-164645', 'sdimg_SAVEDATASARC0002', 'SARC0002', 1, 17),
               ('20261127-232738', 'sdimg_SAVEDATASARC0001', 'SARC0001', 0, 16),
               ('20261127-232738', 'sdimg_sce_sdmemory', 'memory.dat', 1, 17),
               ('20261128-000809', 'sdimg_SAVEDATASARC0002', 'SARC0002', 1, 17),
               ('20261129-211921', 'sdimg_SAVEDATASARC0000', 'SARC0000', 2967, 7))      # shrank, padded to its old length
PASSED, FAILED, SKIPPED = [], [], []
T0 = time.monotonic()


def check(ok, name):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, flush=True)
    return ok


def skip(name):
    SKIPPED.append(name)
    print('    SKIP', name, flush=True)


# ---------------- the game's rule, on its own ----------------
def json_end(b):
    """Just past the JSON document's closing '}': the last section's offset + length + the 4-byte tail."""
    n = sum(struct.unpack_from('<II', b, 8))
    e = struct.unpack_from('<IIIII', b, 16 + 20 * (n - 1))
    return e[3] + e[4] + len(TAIL)


def game_size(end):
    return (end + 2 + 15) // 16 * 16


def zeros(b):
    return len(b) - json_end(b)


def follows(b):
    """b is what the game writes for its JSON: the tail, then only zero bytes, 16 * ceil((E + 2) / 16) bytes in all."""
    e = json_end(b)
    return b[e - len(TAIL):e] == TAIL and len(b) == game_size(e) and not b[e:].strip(b'\0')


def doc_ok(b):
    """The whole JSON document (from its '{' after the entry table to E) reads as JSON."""
    n = sum(struct.unpack_from('<II', b, 8))
    try:
        json.loads(b[b.index(b'{', 16 + 20 * n):json_end(b)])
        return True
    except ValueError:
        return False


def save_time(b):
    try:
        ents, secs, *_ = money._load(b)
        j = json.loads(secs[money._sec(ents, money.SEC_SPAWN)])
        for k in money.SPAWN_TIME:
            j = j[k]
        return j if isinstance(j, int) and j > 1 else None
    except (money.SaveError, KeyError, IndexError, TypeError, ValueError, struct.error):
        return None


def rebuild(parts, new=None):
    """money._rebuild of loaded parts, as money.patch calls it; new = {section index: new text}."""
    ents, secs, gaps, head, tail = parts
    secs = list(secs)
    for i, t in (new or {}).items():
        secs[i] = t
    return money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def describe(b):
    e = json_end(b)
    return '%d B, E %% 16 = %d, %d zero bytes' % (len(b), e % 16, len(b) - e)


# ---------------- every JSAV save on this PC, by content ----------------
def place(base, p):
    """(dl | ours | other, label). dl: a download (a session's dec, the unlock cache, a Documents copy); ours: what the editor
    wrote or took from elsewhere (a session's mod and swap, the swap library). The label has no PS5 user name in it."""
    rel = p.relative_to(base).parts
    if base == DOCS:
        return 'dl', 'docs %s/%s' % (rel[0].split(' - ')[0], p.name)
    if rel[0] == 'consoles' and len(rel) > 5 and rel[2] == 'sessions':
        w = rel[4]
        return ('dl' if w == 'dec' else 'ours' if w in ('mod', 'swap') else 'other'), '%s %s %s' % (rel[3], w, '/'.join(rel[5:]))
    if rel[0] == 'cache':
        return 'dl', 'cache %s' % p.name
    if rel[0] == 'swaplib':
        return 'ours', 'swaplib %s' % p.name
    return 'other', 'other %s' % p.name


SAVES = {}                                   # sha256 -> {where, labels, src (path, zip member or None), slot}


def add(b, where, label, src):
    s = SAVES.setdefault(hashlib.sha256(b).hexdigest(), {'where': set(), 'labels': [], 'src': src, 'slot': 'SARC'})
    s['where'].add(where)
    s['labels'].append(label)
    if label.endswith('memory.dat'):
        s['slot'] = 'memory.dat'


def read(src):
    path, member = src
    if member is None:
        return path.read_bytes()
    with zipfile.ZipFile(path) as z:
        return z.read(member)


# 0.3.2 merge review: never opened, not even for its first 4 bytes: the editor's settings, whose workerKey is that PC's own
# GarlicSaves key (a JSAV save or a ZIP is never named so, so no save is left out)
UNOPENED = {'config.json'}


def walk(bases, add, seen):
    """Every JSAV save under `bases` (ZIP members too) to add(); returns the number of copies. A file named as in UNOPENED
    is never opened; seen['opened'] and seen['unopened'] get the names of the files opened and of those not."""
    n = 0
    for base in bases:
        for root, ds, fs in os.walk(base) if base.is_dir() else ():
            ds.sort()
            for f in sorted(fs):
                p = Path(root) / f
                if f.lower() in UNOPENED:
                    seen['unopened'].append(f)
                    continue
                seen['opened'].append(f)
                try:
                    with open(p, 'rb') as fh:
                        magic = fh.read(4)
                        b = magic + fh.read() if magic == b'JSAV' else None
                except OSError:
                    continue
                where, label = place(base, p)
                if b is not None:
                    add(b, where, label, (p, None)); n += 1
                elif magic[:2] == b'PK' and p.suffix.lower() == '.zip':
                    try:
                        with zipfile.ZipFile(p) as z:
                            for m in z.infolist():
                                with z.open(m) as fh:
                                    if m.is_dir() or fh.read(4) != b'JSAV':
                                        continue
                                add(z.read(m), where, label + '!' + m.filename, (p, m.filename)); n += 1
                    except (OSError, zipfile.BadZipFile):
                        pass
    return n


# the editor's config.json is never opened: first in a temp folder where an opened config.json would count as a save
with tempfile.TemporaryDirectory(prefix='gse-padding-canary-') as _canary:
    _c = Path(_canary)
    (_c / 'sub').mkdir()
    for _name in ('config.json', 'sub/CONFIG.JSON', 'sub/SARC0001'):
        (_c / _name).write_bytes(b'JSAV' + bytes(60))
    _seen, _got = {'opened': [], 'unopened': []}, []
    _n = walk([_c], lambda b, where, label, src: _got.append(label), _seen)
    if not check(_n == 1 and _seen['opened'] == ['SARC0001'] and sorted(_seen['unopened']) == ['CONFIG.JSON', 'config.json'],
                 'a file named config.json is never opened (temp folder: config.json and CONFIG.JSON start with JSAV and are '
                 'not read; SARC0001 is)'):
        sys.exit(1)                          # the folders on this PC are not walked then
SEEN = {'opened': [], 'unopened': []}
copies = walk((DATA, DOCS), add, SEEN)
print('%d JSAV copies, %d distinct (%.0f s); config.json files left unopened: %d' % (copies, len(SAVES), time.monotonic() - T0,
                                                                                     len(SEEN['unopened'])), flush=True)
check(SEEN['opened'] and not [n for n in SEEN['opened'] if n.lower() in UNOPENED], 'no config.json opened on this PC (%d files opened)'
      % len(SEEN['opened']))
if not check(len(SAVES) > 0, 'saves found under %s' % DATA):
    sys.exit(1)

# ---------------- 1. no change: game saves come back byte for byte ----------------
print('1. _load + _rebuild with no change', flush=True)
META = {}
for h, s in SAVES.items():
    b = read(s['src'])
    out = rebuild(money._load(b))
    e = json_end(b)
    META[h] = {'end': e, 'zeros': len(b) - e, 'size': len(b), 'follows': follows(b), 'doc': doc_ok(b), 'saved': save_time(b),
               'same': out == b, 'out_follows': follows(out), 'out_json': out[:json_end(out)] == b[:e], 'out_size': len(out)}
# Game-written: only ever seen as a download. A download that shares the game's save time with another download is left
# out (an edit of ours downloaded again after its mod folder was cleared would look like that); there is none today. A
# game save that Save Swap also copied into a mod folder counts as another save here, checked byte for byte all the same.
shared = collections.Counter(m['saved'] for h, m in META.items() if SAVES[h]['where'] == {'dl'} and m['saved'])
GAME = sorted((h for h in SAVES if SAVES[h]['where'] == {'dl'} and not (META[h]['saved'] and shared[META[h]['saved']] > 1)),
              key=lambda h: (META[h]['size'], h))
OTHER = sorted(h for h in SAVES if h not in GAME)
print('  game-written: %d distinct (%d copies; %d memory.dat, %d SARC); left out for a shared save time: %d'
      % (len(GAME), sum(len(SAVES[h]['labels']) for h in GAME), sum(SAVES[h]['slot'] == 'memory.dat' for h in GAME),
         sum(SAVES[h]['slot'] == 'SARC' for h in GAME), sum(1 for h in SAVES if SAVES[h]['where'] == {'dl'} and h not in GAME)))
table = collections.defaultdict(collections.Counter)
for h in GAME:
    table[META[h]['end'] % 16][META[h]['zeros']] += 1
print('  E %% 16 -> {zero bytes: saves}: %s' % ', '.join('%d: %s' % (a, dict(table[a])) for a in range(16) if table[a]))
print('  sizes %d..%d B' % (META[GAME[0]]['size'], META[GAME[-1]]['size']) if GAME else '  no game-written save', flush=True)
for h in GAME:
    m, lab = META[h], SAVES[h]['labels'][0]
    check(m['doc'] and m['follows'], '1 game save follows the rule: %s (%d B, E %% 16 = %d, %d zero bytes)'
          % (lab, m['size'], m['end'] % 16, m['zeros']))
    check(m['same'], '1 game save comes back byte for byte: %s (%d B -> %d B)' % (lab, m['size'], m['out_size']))
check(len(GAME) > 0, '1 at least one game-written save on this PC')
repadded = 0
for h in OTHER:
    m, lab = META[h], SAVES[h]['labels'][0]
    check(m['out_follows'] and m['out_json'], '1 other save: the same JSON, the game\'s padding: %s (%d B -> %d B)'
          % (lab, m['size'], m['out_size']))
    if m['follows']:
        check(m['same'], '1 other save that follows the rule comes back byte for byte: %s' % lab)
    else:
        repadded += 1
        print('  re-padded: %s: %d B with %d zero bytes -> %d B with %d' % (lab, m['size'], m['zeros'], m['out_size'],
                                                                         m['out_size'] - m['end']), flush=True)
print('  other saves (our edits, Save Swap sources, downloads of them): %d distinct, %d already as the game writes them, '
      '%d re-padded (%.0f s)' % (len(OTHER), len(OTHER) - repadded, repadded, time.monotonic() - T0), flush=True)

# ---------------- 2. growth and shrinking by 0..64 bytes ----------------
print('2. growth and shrinking by 0..%d bytes' % GROW, flush=True)


def amount_item(b):
    """A single amount of the save to make longer or shorter: wallet cash, else another money row, else ammo.
    Checking and savings are left out here: since the money boxes they are the sum of several rows, money.patch writes
    them with _set_account (section 3 runs them), so one row of them is not the amount the scan shows."""
    items = [i for i in money.scan(b)['items'] if 'src' not in i]
    for kind in ('cash', 'other', 'ammo'):
        for i in items:
            if i['kind'] == kind:
                return i
    return None


def number(digits, avoid):
    return next(v for v in (int(d * digits) for d in '8796') if v != avoid)


picked = []
for a in range(16):
    cands = sorted((h for h in GAME if META[h]['end'] % 16 == a), key=lambda h: (SAVES[h]['slot'] != ('memory.dat', 'SARC')[a % 2], h))
    for h in cands:
        b = read(SAVES[h]['src'])
        it = amount_item(b)
        if it:
            picked.append((h, b, it))
            break
    else:
        skip('2 no game save with E %% 16 = %d and a money field' % a)
grown = shrunk = smaller = 0
ends = set()                                 # E % 16 of every rebuilt file
for h, b, it in picked:
    lab, parts = SAVES[h]['labels'][0], money._load(b)
    i = money._sec(parts[0], money.SEC_INV)
    txt, e0, digits, bad = parts[1][i], json_end(b), len(str(it['value'])), []
    big = None
    for g in range(GROW + 1):                    # the amount g digits longer
        v = number(digits + g, it['value'])
        new = money._set(txt, money._qty_span(txt, it['inv']), it['idx'], it['value'], v)
        out = rebuild(parts, {i: new})
        back = money._load(out)[1]
        if not (follows(out) and json_end(out) == e0 + g and back[i] == new and back[:i] + back[i + 1:] == parts[1][:i] + parts[1][i + 1:]):
            bad.append('+%d: %s' % (g, describe(out)))
        grown += 1
        ends.add(json_end(out) % 16)
        if g == GROW:
            big, big_v = out, v
    bparts = money._load(big)
    btxt, be = bparts[1][i], json_end(big)
    for g in range(GROW + 1):                    # from the longest amount back down by g digits
        v = number(digits + GROW - g, big_v)
        new = money._set(btxt, money._qty_span(btxt, it['inv']), it['idx'], big_v, v)
        out = rebuild(bparts, {i: new})
        if not (follows(out) and json_end(out) == be - g and money._load(out)[1][i] == new):
            bad.append('-%d: %s' % (g, describe(out)))
        shrunk += 1
        smaller += len(out) < len(big)
        ends.add(json_end(out) % 16)
    check(not bad, '2 %s (E %% 16 = %d, %s %d): every size from -%d to +%d bytes follows the rule %s'
          % (lab, e0 % 16, it['kind'], it['value'], GROW, GROW, bad[:4]))
check(picked and len(ends) == 16, '2 rebuilt files cover all 16 values of E %% 16 (%d)' % len(ends))
print('  %d saves, %d grown and %d shrunk rebuilds; %d of the shrunk files are shorter than the file they came from'
      % (len(picked), grown, shrunk, smaller), flush=True)
check(smaller > 0, '2 a save whose JSON got shorter gets shorter too (never padded back to its old length)')

edits = refused = below = 0
for h, b, it in picked[::max(1, len(picked) // N_PATCH)][:N_PATCH]:      # the same edits money.patch makes for the page
    lab, items = SAVES[h]['labels'][0], money.scan(b)['items']
    asks = []
    for i in items:
        if 'src' in i:
            continue
        if i['kind'] == 'cash':
            asks += [(i, 0), (i, money.CASH_MAX), (i, i['value'] + 1)]
        elif i['kind'] in money.ACCOUNTS:
            asks += [(i, i['value'] + 1), (i, money.ACCOUNT_MAX), (i, i['value'] // 2)]
    for i, nv in asks:
        if min(nv, i['max']) == i['value']:
            continue
        try:
            out, log = money.patch(b, [{'inv': i['inv'], 'idx': i['idx'], 'value': i['value'], 'newValue': nv}])
        except money.SaveError as x:
            refused += 1
            print('  refused (%s): %s %s %d -> %d' % (x, lab, i['kind'], i['value'], nv))
            continue
        edits += 1
        below += len(out) < len(b)
        check(follows(out) and doc_ok(out), '2 money.patch %s %s %d -> %d: %s' % (lab, i['kind'], i['value'], nv, describe(out)))
print('  money.patch: %d edits (%d made the file shorter than the download), %d refused by the editor (%.0f s)'
      % (edits, below, refused, time.monotonic() - T0), flush=True)
check(edits > 0, '2 money.patch made at least one money edit')

# ---------------- 3. the edits that grow a save the most ----------------
print('3. Tier 4, every outfit and trophy set, checking and savings to %d, wallet full' % money.ACCOUNT_MAX, flush=True)
MAXED = {'ammo', 'ammotypes', 'wardrobe', 'skill', 'health', 'armour', 'focus', 'fog', 'relationship', 'record', 'clean',
         'collect', 'trophyset', 'gun', 'outfit', 'carfix'}


def everything(info):
    """What the page sends for Max everything (Tier 4 Ultimate, every outfit and trophy set; ui/app.js maxEverything) with
    the most money typed in: [{src, inv, idx, value, newValue}] as job_patch gets it."""
    out, free = [], int(info.get('garageFree') or 0)
    for i in info['items']:
        v = nv = i['value']
        if i['kind'] in money.ACCOUNTS:
            nv = money.ACCOUNT_MAX
        elif i['kind'] == 'cash':
            nv = money.CASH_MAX
        elif i['kind'] == 'car':
            if not v and free > 0:
                nv, free = 1, free - 1
        elif i['kind'] in MAXED:
            nv = max(v, i['max'])
        if nv != v:
            c = {'inv': i['inv'], 'idx': i['idx'], 'value': v, 'newValue': nv}
            if 'src' in i:
                c['src'] = i['src']
            out.append(c)
    return out


spread = [GAME[round(k * (len(GAME) - 1) / max(1, N_TIER4 - 1))] for k in range(N_TIER4)] if GAME else []
spread = list(dict.fromkeys(spread))
made, most = 0, 0
for h in spread:
    b, lab = read(SAVES[h]['src']), SAVES[h]['labels'][0]
    changes = everything(money.scan(b))
    t = time.monotonic()
    try:
        out, log = money.patch(b, changes)
    except money.SaveError as x:
        print('  refused (%s): %s' % (x, lab), flush=True)
        continue
    made += 1
    most = max(most, len(out) - len(b))
    info = money.scan(out)
    money_rows = [i for i in info['items'] if i['kind'] in money.ACCOUNTS]
    check(follows(out) and doc_ok(out), '3 %s, %d changes: %s' % (lab, len(changes), describe(out)))
    check(bool(log) and all(i['value'] == money.ACCOUNT_MAX for i in money_rows),
          '3 %s: loads again with _load and scan, the edits in place' % lab)
    print('  %-58s %8d B -> %8d B (+%d), %2d zero bytes, %3d changes, %.1f s'
          % (lab[:58], len(b), len(out), len(out) - len(b), zeros(out), len(changes), time.monotonic() - t), flush=True)
check(made > 0, '3 at least one save took every edit')
print('  %d of %d saves took every edit; the most growth %d bytes (%.0f s)' % (made, len(spread), most, time.monotonic() - T0), flush=True)

# ---------------- 4. the uploads that got the padding wrong ----------------
print('4. the uploads with the wrong padding, again', flush=True)
history = collections.defaultdict(list)       # (session, slot folder) -> [(kind, from, to)] from history.jsonl
try:
    for line in (DATA / 'history.jsonl').read_text('utf-8').splitlines():
        try:
            j = json.loads(line)
            for s in j.get('slots') or []:
                history[(j.get('session'), s.get('file'))] += [(c['kind'], c['from'], c['to']) for c in s.get('changes') or []]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
except OSError:
    pass


def key(i):
    return i.get('src', 'inv'), i['inv'], i['idx'], i['kind']


for sess, folder, inner, had, want in BAD_UPLOADS:
    hits = sorted((DATA / 'consoles').glob('*/sessions/%s' % sess)) if (DATA / 'consoles').is_dir() else []
    mod_f = hits[0] / 'mod' / folder / inner if hits else None
    dec_f = hits[0] / 'dec' / folder / inner if hits else None
    name = '%s %s' % (sess, inner)
    if not (mod_f and mod_f.is_file() and dec_f.is_file()):
        skip('4 %s: the upload or its download is not on this PC' % name)
        continue
    up, src = mod_f.read_bytes(), dec_f.read_bytes()
    check(follows(src) and not follows(up) and zeros(up) == had,
          '4 %s: the download follows the rule, the upload had %d zero bytes (%s)' % (name, had, describe(up)))
    # its own JSON again: the same bytes up to E, then the game's padding
    out = rebuild(money._load(up))
    check(follows(out) and out[:json_end(out)] == up[:json_end(up)] and zeros(out) == want,
          '4 %s: its own JSON rebuilt gets %d zero bytes (%s)' % (name, want, describe(out)))
    # its edits again, from the same download: every value the upload holds where the download holds another
    before, after = ({key(i): i for i in money.scan(x)['items']} for x in (src, up))
    diff = [(i, after[k]['value']) for k, i in before.items() if k in after and after[k]['value'] != i['value']]
    changes = [dict({'inv': i['inv'], 'idx': i['idx'], 'value': i['value'], 'newValue': nv}, **({'src': i['src']} if 'src' in i else {}))
               for i, nv in diff]
    told = history.get((sess, folder))
    if told is not None:
        print('  %s: the edits read from the upload %s the %d history.jsonl recorded'
              % (name, 'are' if sorted(told) == sorted((i['kind'], i['value'], nv) for i, nv in diff) else 'are NOT', len(told)))
    try:
        again, log = money.patch(src, changes)
    except money.SaveError as x:
        check(False, '4 %s: its %d edits run again (%s)' % (name, len(changes), x))
        continue
    check(follows(again) and doc_ok(again), '4 %s: its %d edits run again: %s' % (name, len(changes), describe(again)))
    (ea, sa, *_), (eu, su, *_) = money._load(again), money._load(up)
    differ = ['%08x' % x[0] for x, y, p, q in zip(ea, eu, sa, su) if p != q or x[0] != y[0]]
    print('  %s: uploaded %s; its JSON rebuilt now %s; its edits run again %s, %s'
          % (name, describe(up), describe(out), describe(again),
             'the same JSON as uploaded' if not differ else 'sections that differ from the upload: %s' % ', '.join(differ)), flush=True)

print('%d/%d passed, %d skipped (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(SKIPPED), time.monotonic() - T0))
sys.exit(1 if FAILED else 0)

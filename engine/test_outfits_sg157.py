# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-11 PROOF (plan sg157, agent4.md section 3): every ready outfit of the Outfits tab ("Add to wardrobe") and every
Create edit of the Outfit editor writes what Save Garage 1.57.0 writes for the same input. Save Garage is by NotHGM
(GPL-3.0, https://github.com/NotHGM/save-garage). The 12 decrypted saves of testdata/outfits are read into memory; nothing
is written anywhere.

Two kinds of process, because both engines have modules named money, app, main and garlic:
  judge  python -I -B -X utf8 <this file> --judge "<Save Garage>\\app": on sys.path only <app>\\engine and the standard
         library; socket.socket a stub that raises; an import guard refuses app, main, garlic, updater, relayworker,
         localworker, cloudcheck, saveline, curlshim, inproc, netifs and assetgrant. build.json and engine\\app.py must say
         1.57.0. It takes the sha256 of every file under <app> before and after (relay.token: its size and time only, it is
         never read): equal, no file new or gone. For each case it runs Save Garage's own write:
           its own outfits (outfitdata, by the id our data files keep)   outfits.apply(b, {who: {'add': [id]}})
           its modded and costume looks                                  outfiteditor.apply of moddedlooks.target(look) in
                                                                         the first free listed slot (its page's pick)
           our presets                                                   outfiteditor.apply of the record, in that slot,
                                                                         without the pieces only an owner wears that the
                                                                         character does not own (outfits.left_out's rule)
           a Create edit                                                 outfiteditor.apply(b, our body), allowUnwritten
                                                                         exactly as we send it
         Where ours refuses and Save Garage writes, it also says what the allowed reasons below need: the outfits in the
         11 places before and after (outfits._in_use), whether its write fills a1205245, the pieces of its written record
         the character lacks by its own reading (outfits._have: every row of the inventory, the lockers too), and, for a
         target with allowUnwritten (its "experimental" switch), whether outfiteditor.apply refuses it without the switch.
  ours   python -I -B -X utf8 <this file> --ours: app._list_and_editor(b, [named change], None, MPU) for "Add to wardrobe",
         app._list_and_editor(b, [], body, None) for Create, as app._patch_one calls it. MPU is the USERS' money policy
         (app.money_policy(app.policy_now()) with OWNER_BUILD False), with its item cap, whatever that is: the run says it.
         Only its exploration pack's scan rows are off ('explore': rows no outfit change reads, 0.3 s a ready outfit).

Cases, for each save and character:
  a   the 11 places (order, listed, worn, unknown): outfit_builder.studio against Save Garage's outfiteditor.read
  N   each ready outfit the Outfits tab offers (not in the list yet, room for one more), alone, into the first free place
  K1  each ready look of Create as useLook builds it, the 11 places picked in turn (a locked or the hidden place: the look
      goes into the first free place, as on the page)
  K2  Copy to, into each listed place that is not locked, from another place or Wearing now (in turn)
  K3  one piece off each place holding two or more (a locked place: its copy into the first free place)
  K4  one owned piece on each place, at its wardrobe place as put() does it (a locked place: the same way)
  K5  Empty, on each place that holds an outfit and is not worn
  K6  one piece the character does not own on each place (a catalogue piece with no reason against it on every other
      place, one with a reason on the rest; never one the page offers Allow for), as K4
  K7  another way of wearing one piece of each place that is not locked (the Advanced list: d.ways)
  K8  Bare ("Remove all clothing", d.bare) into each place, as useLook does it
  K9  Allow: a piece the page offers Allow for (not owned) put on each place as K4, then Allow (allowUnwritten)
  The bodies are the page's (ui/outfit-studio.js set, edit, put, useLook, change, ostAllow; ui/app.js oeBody).

"The same", where both write:
  1  the same place is written
  2  the PlayerAppearance section (9653b39d) is Save Garage's byte for byte
  3  the same (character, item, wardrobe place, parent) clothing rows are added, none removed (ids and order may differ)
  4  each garment of the written outfit the character owns (Save Garage's reading of its output) has an unlock state
     that is not 0 in ours wherever Save Garage's is not 0
  5  every other section, but the inventory and the unlock lists, is the input's byte for byte
  6  Save Garage's reading of our output: the outfit in that place, listed (not a1205245), not empty and not unknown, at
     most max(10, the outfits before) in the 11 places, and outfiteditor.check of it raises nothing
We may refuse where Save Garage writes only for (the lead's decisions, 2026-12-11):
  Q1         story_pieces, story_garment, hideout_watch, stall_locked: the written record holds a story, Mud Club stall
             or hideout-watch piece the character lacks (Save Garage's reading), one ours names when it names any
  Q2         sg_refused (or any code): Save Garage writes it only with its experimental switch (allowUnwritten)
  hidden     hidden_place: Save Garage's write puts an outfit into a1205245 (that place is only ever emptied)
  room       list_full, no_outfit_slot: Save Garage's write ends with more than max(10, the outfits before)
Anything else is DIFFERENT; exit 0 only with none.
The gaps known on 23afe34 (agent4.md): G1 Create writes looks with an unowned vest (a piece Save Garage lets only an
owner wear: its items.OWNER_ONLY or outfits.owned_only, outfiteditor.py:97-103, 787-789), G2 "Add to wardrobe" has no
Save Garage check, G3 Save Garage gives a story, stall or watch piece ours neither gives nor blocks (Q1: block it), G4
Create writes the hidden place, G5 a write that ends with more than max(10, the outfits before) in the 11 places. The
DIFFERENT lines are grouped by these and any other reason (other catalogue pieces Save Garage gives: "rows (rule 3)").

  python -I -B -X utf8 engine/test_outfits_sg157.py [--sg "<Save Garage app folder>"] [--quick] [--jobs N] [--list]
    --quick  a few cases of each kind per save and character; --jobs  processes (default: by the CPUs);
    --list   every DIFFERENT case, not 3 of each reason
"""
import collections, hashlib, json, os, queue, random, re, struct, subprocess, sys, threading, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
SG_APP = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'Programs', 'Save Garage', 'app')
SG_VERSION = '1.57.0'
FORBIDDEN = frozenset(('app', 'main', 'garlic', 'updater', 'relayworker', 'localworker', 'cloudcheck', 'saveline', 'curlshim',
                       'inproc', 'netifs', 'assetgrant'))
NEVER_READ = frozenset(('relay.token',))         # Save Garage's relay key: its size and time only
BUDGET = 480                                     # seconds: no case starts later in ours, none 80 s later in a judge
                                                 # (the whole run stays under 10 minutes; what is left out is logged)
QUICK_N = 6                                      # --quick: ready outfits per save and character

M32 = 0xffffffff
CODE = '$0x7a47cb05'
SEC_LOOKS, SEC_INV = 0x9653b39d, 0xd3f59a5e     # PlayerAppearance, Inventories
K_PLAYERS, K_OUTFITS, K_ACTIVE = '$0x32fe6867', '$0x05d6ce7c', '$0x6a7e136d'
K_KITS, K_KIT, K_STATE, K_LABEL, K_FLAG = '$0xfb5bb20d', '$0x65121749', '$0x3eaddcd7', '$0xce95106e', '$0xd690d968'
K_INVS, K_INV_ID, K_WARD, K_PARENTS = '$0x789bdd41', '$0x3e226822', '$0x9098d12e', '$0xd558e4da'
K_PARENT, K_ITEM, K_SLOT = '$0xc5730137', '$0xbe8e255c', '$0x12ae4287'
K_UIDS, K_USTATES = '$0xc17a88eb', '$0xd681b464'                      # UnlockItemHashArray, UnlockItemPackedDataArray
WHO = ('lucia', 'jason')                                              # nth 0 and 1, as both engines number them
WHO_KEY = {'0xd058819f': 'lucia', '0x072b3ff4': 'jason'}
NAME = {'lucia': 'Lucia', 'jason': 'Jason'}
HIDDEN, LIMIT = 'a1205245', 10
GENERIC, NONE = 'cbe62f7c', '00000000'
RECORD = re.compile(rb'\{"\$key":"0x[0-9a-f]{8}","\$0xfb5bb20d":\[[^\]]*\],"\$0x890aca98":\[\],'
                    rb'"\$0xce95106e":\{"\$data":"0x[0-9a-f]{8}"\},"\$0xd690d968":\d+\}')
# ours may refuse where Save Garage writes only for these (the module docstring: Q1, hidden, room; Q2 needs no code)
Q1 = frozenset(('story_pieces', 'story_garment', 'hideout_watch', 'stall_locked'))
ROOM = frozenset(('list_full', 'no_outfit_slot'))
GAPS = ('G1', 'G2', 'G3', 'G4', 'G5')


# ---------------------------------------------------------------------------------------------------- a save (stdlib only)
def sha(b):
    return hashlib.sha256(b).hexdigest()


def data(x):
    return (x.get('$data') or []) if isinstance(x, dict) else (x or [])


def sections(b):
    """[(hash, bytes)] of a decrypted save (JSAV)."""
    if b[:4] != b'JSAV':
        raise ValueError('not a decrypted save')
    out = []
    for i in range(sum(struct.unpack_from('<II', b, 8))):
        h, _, _, at, n = struct.unpack_from('<IIIII', b, 16 + 20 * i)
        out.append((h, b[at:at + n]))
    return out


def records(pa):
    """({'who:slot': (kits ((garment, state), ...), label, flag)}, {who: ActiveOutfitSlot}), all hex, of a PlayerAppearance."""
    recs, worn = {}, {}
    for e in json.loads(pa)[CODE]['$0x%08x' % SEC_LOOKS][K_PLAYERS]:
        who = WHO_KEY.get(e.get('$key'))
        if who is None:
            continue
        a = e.get(K_ACTIVE)
        worn[who] = a['$data'][2:] if isinstance(a, dict) and isinstance(a.get('$data'), str) else None
        for r in e[K_OUTFITS]:
            kits = tuple((k[K_KIT]['$data'][2:], k[K_STATE]['$data'][2:]) for k in r[K_KITS])
            recs['%s:%s' % (who, r['$key'][2:])] = (kits, r[K_LABEL]['$data'][2:], r[K_FLAG])
    return recs, worn


def rows(inv):
    """Counter of (nth, item, wardrobe place, parent guid) of both characters' clothing rows (an Inventories text)."""
    c = collections.Counter()
    invs = json.loads(inv)[CODE]['$0x%08x' % SEC_INV][K_INVS]
    for nth in (0, 1):
        x = invs[nth] if nth < len(invs) else None
        if not isinstance(x, dict) or not isinstance(x.get(K_INV_ID), int) or x[K_INV_ID] & M32 != 0xc0000002 + nth:
            continue
        t = x.get(K_WARD) if isinstance(x.get(K_WARD), dict) else {}
        par, item, slot, parents = data(t.get(K_PARENT)), data(t.get(K_ITEM)), data(t.get(K_SLOT)), data(x.get(K_PARENTS))
        for i, it in enumerate(item):
            p = par[i] if i < len(par) else None
            c[(nth, '%08x' % (it & M32), '%08x' % (slot[i] & M32) if i < len(slot) else '',
               parents[p] if type(p) is int and 0 <= p < len(parents) else -1)] += 1
    return c


def unlock_at(secs):
    """The sections holding an unlock list (both keys)."""
    return [i for i, (_, s) in enumerate(secs) if K_UIDS.encode() in s and K_USTATES.encode() in s]


def unlocks(secs, at):
    """{garment or kit hex: unlock state} of the unlock lists."""
    out = {}
    for i in at:
        h, s = secs[i]
        top = json.loads(s)[CODE].get('$0x%08x' % h) or {}
        for g, st in zip(data(top.get(K_UIDS)), data(top.get(K_USTATES))):
            out['%08x' % (g & M32)] = st
    return out


def pa_diff(a, b):
    """[p, s, middle]: b is a[:p] + middle + a[len(a) - s:] (so the judge can rebuild our PlayerAppearance)."""
    lo, hi = 0, min(len(a), len(b))
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lo, hi = (mid, hi) if a[:mid] == b[:mid] else (lo, mid - 1)
    p, lo, hi = lo, 0, min(len(a), len(b)) - lo
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lo, hi = (mid, hi) if a[len(a) - mid:] == b[len(b) - mid:] else (lo, mid - 1)
    return [p, lo, b[p:len(b) - lo].decode('latin-1')]


def pa_patch(a, d):
    p, s, mid = d
    return a[:p] + mid.encode('latin-1') + a[len(a) - s:]


class Input:
    """One save as read, with what the rules compare (both processes)."""

    def __init__(self, b):
        self.b = b
        self.secs = sections(b)
        self.hashes = [h for h, _ in self.secs]
        self.i_pa, self.i_inv = self.hashes.index(SEC_LOOKS), self.hashes.index(SEC_INV)
        self.i_unl = unlock_at(self.secs)
        self.pa, self.inv = self.secs[self.i_pa][1], self.secs[self.i_inv][1]
        self.recs, self.worn = records(self.pa)
        self.rows = rows(self.inv)
        self.unl = unlocks(self.secs, self.i_unl)
        self.owned = {n: {k[1] for k in self.rows if k[0] == n} for n in (0, 1)}


def features(inp, out, nth):
    """What the rules compare of an output (bytes) against its input, for character nth."""
    if out == inp.b:
        return {'noop': True}
    so = sections(out)
    if [h for h, _ in so] != inp.hashes:
        return {'noop': False, 'layout': True, 'recs': {}}
    changed = [i for i, (_, s) in enumerate(so) if s != inp.secs[i][1]]
    f = {'noop': False, 'layout': False,
         'sections': sorted('%08x' % so[i][0] for i in changed if i not in (inp.i_pa, inp.i_inv) and i not in inp.i_unl)}
    pa = so[inp.i_pa][1]
    recs, worn = records(pa) if pa != inp.pa else (inp.recs, inp.worn)
    f['recs'] = {k: [[list(x) for x in v[0]], v[1], v[2]] for k, v in recs.items() if inp.recs.get(k) != v}
    f['worn'] = worn != inp.worn
    f['pa'], f['paRest'] = sha(pa), sha(RECORD.sub(b'R', pa))
    f['paDiff'] = pa_diff(inp.pa, pa) if pa != inp.pa else None
    inv = so[inp.i_inv][1]
    r = rows(inv) if inv != inp.inv else inp.rows
    f['added'] = sorted(list(k) for k in (r - inp.rows).elements())
    f['removed'] = sorted(list(k) for k in (inp.rows - r).elements())
    owned = {k[1] for k in r if k[0] == nth} if r is not inp.rows else inp.owned[nth]
    unl = unlocks(so, inp.i_unl) if set(changed) & set(inp.i_unl) else inp.unl
    f['unlock'] = {g: [unl.get(g), g in owned] for g in sorted({g for v in f['recs'].values() for g, _ in v[0]})}
    return f


def read_input(name, cache):
    if name not in cache:
        with open(os.path.join(DATA, name), 'rb') as fh:
            cache[name] = Input(fh.read())
    return cache[name]


def answer(reply, r):
    reply.write(json.dumps(r).encode() + b'\n')
    reply.flush()


# ---------------------------------------------------------------------------------------------------- the judge
def tree(root):
    """{path: sha256} of every file under root; a file of NEVER_READ by its size and time only (it is never opened)."""
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            if fn.lower() in NEVER_READ:
                st = os.stat(p)
                out[rel] = 'size %d, time %d' % (st.st_size, st.st_mtime_ns)
                continue
            h = hashlib.sha256()
            with open(p, 'rb') as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b''):
                    h.update(chunk)
            out[rel] = h.hexdigest()
    return out


def tree_digest(t):
    return sha(json.dumps(sorted(t.items())).encode())


def judge_main(app_dir):
    """The judge (module docstring): Save Garage's own write for each case read from stdin, one JSON line each way."""
    reply = sys.stdout.buffer
    sys.stdout = sys.stderr                    # nothing Save Garage prints can mix into the answers
    app_dir = os.path.abspath(app_dir)
    eng = os.path.join(app_dir, 'engine')
    before = tree(app_dir)
    net = []
    import socket
    import importlib.abc

    class NoSocket:
        def __init__(self, *a, **k):
            net.append('socket')
            raise OSError('no network in the judge')

    def no_network(*a, **k):
        net.append('connect')
        raise OSError('no network in the judge')
    socket.socket = NoSocket
    socket.create_connection = socket.getaddrinfo = socket.socketpair = socket.fromfd = no_network

    class Guard(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name.partition('.')[0] in FORBIDDEN:
                raise ImportError('the judge never imports %s' % name)
            return None
    sys.meta_path.insert(0, Guard())
    tree_ours = os.path.normcase(os.path.dirname(HERE))
    sys.path[:] = [eng] + [p for p in sys.path if p and p != '.' and 'site-packages' not in p.lower()
                           and not os.path.normcase(os.path.abspath(p)).startswith(tree_ours)]
    why = []
    try:
        import featurelib as fl, money as sgm, outfits as O, outfiteditor as OE, moddedlooks as ML, items as I
    except Exception:                          # noqa: BLE001 - said in the hello, the run fails
        answer(reply, {'hello': {'ok': False, 'why': [traceback.format_exc()[-800:]]}})
        return 1
    mine = os.path.normcase(eng)
    for m in (fl, sgm, O, OE, ML, I):
        if os.path.normcase(os.path.dirname(os.path.abspath(m.__file__))) != mine:
            why.append('%s came from %s' % (m.__name__, m.__file__))
    with open(os.path.join(app_dir, 'build.json'), encoding='utf-8') as fh:
        build = json.load(fh).get('version')
    with open(os.path.join(eng, 'app.py'), encoding='utf-8') as fh:     # read as text, never imported
        lines = fh.read().splitlines()
    m = re.fullmatch(r"VERSION = '([^']*)'", lines[46]) if len(lines) > 46 else None
    app_v = m.group(1) if m else None
    if build != SG_VERSION or app_v != SG_VERSION:
        why.append('build.json says %s and engine\\app.py:47 %s, not %s' % (build, app_v, SG_VERSION))
    loaded = lambda: sorted(n for n, x in list(sys.modules.items()) if getattr(x, '__file__', None)
                            and os.path.normcase(os.path.dirname(os.path.abspath(x.__file__))) == mine)
    answer(reply, {'hello': {'ok': not why, 'why': why, 'build': build, 'app': app_v, 'files': len(before),
                             'digest': tree_digest(before), 'outfits': len(O.BY_ID), 'looks': len(ML.LOOKS),
                             'forbidden': sorted(FORBIDDEN & set(sys.modules))}})
    if why:
        return 1
    looks = {lk['id']: lk for lk in ML.LOOKS}
    saves, owns, used, frees = {}, {}, {}, {}

    def have_of(name, b, who):
        """outfits._have of the input (each save and character once)."""
        if (name, who) not in owns:
            owns[(name, who)] = O._have(b, who)
        return owns[(name, who)]

    def lacking(name, b, who, gs):
        """The garments of gs (hex) character `who` lacks on the input, by Save Garage's own reading (outfits._have: every
        row of its inventory, the lockers too; None, an inventory it cannot read: it lacks them all)."""
        have = have_of(name, b, who)
        return sorted(g for g in gs if have is None or int(g, 16) not in have)

    def in_use(b, who):
        """How many of the character's 11 places hold an outfit, as Save Garage counts them (outfits._in_use)."""
        t = fl.Save(b).text(O.SEC)
        return O._in_use(O._slots(t, O._layout(t)[who]))

    def used_before(name, b, who):
        """in_use of the input (each save and character once)."""
        if (name, who) not in used:
            used[(name, who)] = in_use(b, who)
        return used[(name, who)]

    def bare(edit):
        """The edit without Save Garage's experimental switch (allowUnwritten) in any target, or None when none has it."""
        out, had = {}, False
        for w, c in edit.items():
            slots = {}
            for sk, x in (c.get('slots') or {}).items():
                if isinstance(x, dict) and 'allowUnwritten' in x:
                    had, x = True, {k: v for k, v in x.items() if k != 'allowUnwritten'}
                slots[sk] = x
            out[w] = dict(c, slots=slots)
        return out if had else None

    def refusal(e, who):
        d = getattr(e, 'detail', None)
        d = d if isinstance(d, str) else None
        piece = d if d and re.fullmatch(r'[0-9a-f]{8}', d) else None
        # armour: a piece only an owner can wear, by Save Garage's own two lists (outfiteditor.py:97-103, 413, 787-789)
        return {'code': str(e) or 'refused', 'detail': (d or '')[:200], 'piece': piece,
                'armour': bool(piece) and (int(piece, 16) in I.OWNER_ONLY or bool(O.owned_only(piece, who)))}

    def first_free(name, b, who):
        """The slot Save Garage's page picks for a look on the input: the first listed one that is free, known and not
        worn (each save and character once)."""
        if (name, who) not in frees:
            t = fl.Save(b).text(O.SEC)
            recs = O._slots(t, O._layout(t)[who])
            odd, worn = O.unknown_slots(recs), O._worn(t).get(who)
            frees[(name, who)] = next((s for s in O.LISTED if O._vacant(s, recs[s]) and s not in odd and s != worn), None)
        return frees[(name, who)]

    def six(inp, sg_out, ours, allow, was, same):
        """Rule 6 on our output: our PlayerAppearance with Save Garage's inventory when it wrote, else the input's. was:
        {who: the outfits in its 11 places before}. same: our PlayerAppearance is Save Garage's byte for byte, so that
        save is Save Garage's own output: it is checked as it is, not built again (the check itself always runs)."""
        pa = pa_patch(inp.pa, ours['paDiff'])
        if sha(pa) != ours['pa']:
            return {'err': 'our PlayerAppearance could not be rebuilt'}
        b6 = None
        try:
            spans = O._layout(pa)
        except sgm.SaveError as e:
            return {'layout': getattr(e, 'detail', None) or str(e)}
        res = {}
        for key in ours['slots']:
            who, _, sk = key.partition(':')
            si = int(sk, 16)
            if who not in spans or si not in O.OUTFIT_SLOTS:
                res[key] = {'notOutfit': True}
                continue
            recs = O._slots(pa, spans[who])
            x = {'hidden': si == O.HIDDEN, 'vacant': O._vacant(si, recs[si]), 'unknown': si in O.unknown_slots(recs),
                 'inUse': O._in_use(recs), 'before': was.get(who), 'check': None}
            if not x['vacant'] and not x['unknown']:
                label, flag, kits = O._what(recs[si])
                if label is None:
                    x['check'] = 'not_a_record'
                else:
                    tgt = {'kits': [list(k) for k in kits], 'label': '%08x' % label, 'flag': flag}
                    if allow:
                        tgt['allowUnwritten'] = True
                    if b6 is None and same:
                        b6 = sg_out
                    elif b6 is None:
                        s = fl.Save(sg_out if sg_out is not None else inp.b)
                        s.set_text(O.SEC, pa)
                        b6 = s.build()
                    try:
                        OE.check(b6, {who: {'slots': {sk: tgt}}})
                    except sgm.SaveError as e:
                        x['check'], x['piece'] = str(e) or 'refused', refusal(e, who)['piece']
            res[key] = x
        return res

    def run(job):
        case, ours = job['case'], job.get('ours') or {}
        inp = read_input(case['save'], saves)
        b, nth = inp.b, case['nth']
        who = WHO[nth]
        mode, out, ref, t0, sent = 'create', None, None, time.time(), None
        try:
            if case['kind'] == 'create':
                sent = case['body']
                out = OE.apply(b, sent)[0]
            else:
                o = O.BY_ID.get(case.get('sgid'))
                if o is not None and o['who'] == who:
                    mode = 'outfits'
                    out = O.apply(b, {who: {'add': [o['id']]}})[0]
                    if out == b:                # nothing written: why, in its own words ('has', 'slot_in_use')
                        t = fl.Save(b).text(O.SEC)
                        have = O._have(b, who) if o['id'] in O.OWNED_ONLY else None
                        state = O._plan(O._slots(t, O._layout(t)[who]), [o['id']], (), {}, have)[1][o['id']]
                        out, ref = None, {'code': state, 'detail': '', 'piece': None}
                else:
                    lk = looks.get(case.get('sgid'))
                    if lk is not None and lk['who'] == who:
                        mode, tgt = 'look', ML.target(lk)
                    else:
                        mode = 'editor'
                        have = have_of(case['save'], b, who)
                        tgt = {'kits': [k for k in case['kits'] if not (O.owned_only(k[0], who) and (have is None or int(k[0], 16) not in have))],
                               'label': case['label'], 'flag': case['flag']}
                    slot = first_free(case['save'], b, who)
                    if slot is None:
                        out, ref = None, {'code': 'no_free_slot', 'detail': '', 'piece': None}
                    else:
                        sent = {who: {'slots': {'%08x' % slot: tgt}}}
                        out = OE.apply(b, sent)[0]
        except sgm.SaveError as e:
            out, ref = None, refusal(e, who)
        r = {'mode': mode, 'ref': ref, 'f': features(inp, out, nth) if out is not None else None}
        wrote = out is not None and out != b
        f = r['f'] or {}
        if ours.get('paDiff') is not None and ours.get('slots'):
            r['six'] = six(inp, out if wrote else None, ours, bool(case.get('allow')),
                           {w: used_before(case['save'], b, w) for w in {k.partition(':')[0] for k in ours['slots']} if w in WHO},
                           wrote and f.get('pa') == ours.get('pa'))
        if wrote and ours.get('zero') and f.get('unlock'):          # rule 4: owned by Save Garage's reading of its output
            cand = [x for x in ours['zero'] if (f['unlock'].get(x) or [0])[0]]
            if cand:
                have = O._have(out, who)
                r['sgOwns'] = sorted(x for x in cand if have is not None and int(x, 16) in have)
        if wrote and ours.get('ref'):                                # ours refused: what an allowed reason needs
            mine = [k for k in f.get('recs') or {} if k.partition(':')[0] == who]
            gs = sorted({x[0] for k in mine for x in f['recs'][k][0]})
            w = {'before': used_before(case['save'], b, who), 'after': in_use(out, who),
                 'intoHidden': bool((f['recs'].get('%s:%s' % (who, HIDDEN)) or [[]])[0]),
                 'lacking': lacking(case['save'], b, who, gs)}
            off = bare(sent) if sent else None
            if off is not None:                                      # Q2: written only with its experimental switch?
                try:
                    w['needsSwitch'] = OE.apply(b, off)[0] == b
                except sgm.SaveError as e:
                    w['needsSwitch'], w['without'] = True, str(e) or 'refused'
            r['why'] = w
        r['took'] = round(time.time() - t0, 3)
        return r

    def places(job):
        r = OE.read(read_input(job['save'], saves).b)
        out = {}
        for nth, c in enumerate(r['characters']):
            cur = (c.get('current') or {}).get('slot')
            out[nth] = [[s['slot'], s.get('listed') is not False, s['slot'] == cur, bool(s.get('unknown'))] for s in c.get('slots') or []]
        return {'places': out}

    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            break
        job = json.loads(line)
        try:
            r = run(job) if job['op'] == 'run' else places(job)
        except Exception:                      # noqa: BLE001 - the case is DIFFERENT (harness error), never a pass
            r = {'err': traceback.format_exc()[-1500:]}
        r['id'] = job.get('id')
        answer(reply, r)
    after = tree(app_dir)
    answer(reply, {'bye': {'files': len(after), 'digest': tree_digest(after), 'network': len(net),
                           'new': sorted(set(after) - set(before)), 'gone': sorted(set(before) - set(after)),
                           'changed': sorted(k for k in set(before) & set(after) if before[k] != after[k]),
                           'forbidden': sorted(FORBIDDEN & set(sys.modules)), 'modules': len(loaded())}})
    return 0


# ---------------------------------------------------------------------------------------------------- ours
def sg_ids():
    """{n: Save Garage's outfit id} from our data files (named_outfits.json: n is its index; story_looks.json: its n)."""
    neon = os.path.join(HERE, 'neon')
    with open(os.path.join(neon, 'named_outfits.json'), encoding='utf-8') as fh:
        ids = {j: x.get('id') for j, x in enumerate(json.load(fh)['outfits'])}
    with open(os.path.join(neon, 'story_looks.json'), encoding='utf-8') as fh:
        ids.update({x['n']: x.get('id') for x in json.load(fh)['looks']})
    return ids


def create_cases(d, name, nth, quick):
    """Create's edits (K1-K5, module docstring) as the page builds and sends them: ([case], Counter of the ones not sent)."""
    who, skip, cases = WHO[nth], collections.Counter(), []
    places = d.get('outfits') or []
    if d.get('problem') or len(places) != 11:
        skip['K: no Create data for this character'] += 1
        return cases, skip
    tile = {v['id']: (t, v) for t in d.get('tiles') or [] for v in t['v']}
    extra = dict(d.get('others') or {}, **(d.get('pieces') or {}))

    def slot_of(i):                            # info(h, n, id).slot
        x = tile.get(i)
        return (x[0].get('slot') or None) if x else ((extra.get(i) or {}).get('slot') or None)

    def free():                                # freePlace
        return next((o for o in places if not o['lock'] and o['listed'] is not False and not o['kits']), None)

    def held(o):                               # full(o)
        return {'kits': [list(k) for k in o['kits']], 'label': o['label'] or NONE, 'flag': o['flag'] or 0, 'allow': False}

    def same_kits(a, b):                       # kitsEq
        return len(a) == len(b) and all(any(k[0] == i and k[1] == s for k in b) for i, s in a)

    def settle(o, nxt):                        # set() into place o, then oeBody: the target sent, None (empty) or 'back'
        if nxt['kits']:
            t = {'kits': nxt['kits'], 'label': GENERIC if not nxt['label'] or nxt['label'] == NONE else nxt['label'],
                 'flag': nxt['flag'] or 0, 'allow': bool(nxt['allow']) and any(i not in tile or tile[i][1].get('allow') for i, _ in nxt['kits'])}
        else:
            t = {'kits': [], 'label': NONE, 'flag': 0, 'allow': False}
        if same_kits(t['kits'], o['kits']) and (t['label'] == o['label'] or (o['label'] == NONE and t['label'] == GENERIC)) \
                and t['flag'] == (o['flag'] or 0):
            return 'back'
        if not t['kits'] and t['label'] == NONE:
            return None
        x = {'kits': t['kits'], 'label': t['label']}
        if t['flag']:
            x['flag'] = t['flag']
        if t['allow']:
            x['allowUnwritten'] = True
        return x

    def add(sub, place, to, x, info):
        if x == 'back':
            skip['%s: the place holds that already (nothing to send)' % sub] += 1
            return
        cases.append({'kind': 'create', 'sub': sub, 'save': name, 'nth': nth, 'place': place['slot'], 'dest': to['slot'],
                      'body': {who: {'slots': {to['slot']: x}}}, 'info': info, 'allow': bool(x and x.get('allowUnwritten'))})

    def edit(sub, P, kits, info, allow=False):  # edit(): in place, or a locked place's copy into the first free place;
        if not P['lock']:                       # allow: then Allow on the place it went to (ostAllow)
            return add(sub, P, P, settle(P, dict(held(P), kits=kits, allow=allow)), info)
        to = free()
        if to is None:
            skip['%s: no free place for the copy' % sub] += 1
            return None
        return add(sub, P, to, settle(to, {'kits': kits, 'label': GENERIC, 'flag': 0, 'allow': allow}), info)

    def put(sub, P, t, v, info, allow=False):   # put(): one piece per wardrobe place, a new one takes the old one's line
        sl = t.get('slot') or None
        kits = [list(y) for y in P['kits']]
        at = next((j for j, y in enumerate(kits) if slot_of(y[0]) == sl), -1) if sl else -1
        nxt = [y for y in kits if slot_of(y[0]) != sl] if sl else kits
        if len(nxt) >= most:
            skip['%s: too many pieces' % sub] += 1
            return
        nxt.insert(len(nxt) if at < 0 else min(at, len(nxt)), [v['id'], v['state']])
        edit(sub, P, nxt, info, allow)

    labels, looks = d.get('labels') or [], d.get('looks') or []
    for i, lk in enumerate(looks[:11] if quick else looks):                       # K1
        P = places[i % 11]
        to = P if not P['lock'] and P['listed'] is not False else free()
        if to is None:
            skip['K1: no free place (the page asks which outfit to replace)'] += 1
            continue
        lab = next((x.get('hash') for x in labels if x.get('name') == lk.get('name')), None) or GENERIC
        add('K1', P, to, settle(to, {'kits': [list(k) for k in lk['kits']], 'label': lab, 'flag': 0, 'allow': False}),
            'look %s %r' % (lk.get('id'), lk.get('name')))
    now = (d.get('now') or {}).get('kits') or []
    srcs = [o for o in places if o['kits']] + ([None] if now else [])
    for qi, Q in enumerate(places):                                               # K2
        if Q['lock'] or Q['listed'] is False:
            continue                                                              # not offered by Copy to
        cand = [s for s in srcs if s is not Q]
        if not cand:
            skip['K2: nothing to copy'] += 1
            continue
        s = cand[(qi * 3 + nth) % len(cand)]
        t = held(s) if s is not None else {'kits': [list(k) for k in now], 'label': GENERIC, 'flag': 0, 'allow': False}
        add('K2', Q, Q, settle(Q, dict(t, kits=[list(k) for k in t['kits']], flag=0)), 'copy of %s' % (s['slot'] if s else 'Wearing now'))
    for pi, P in enumerate(places):                                               # K3
        if len(P['kits']) >= 2:
            k = P['kits'][(pi + nth) % len(P['kits'])]
            edit('K3', P, [list(y) for y in P['kits'] if y[0] != k[0]], 'without %s' % k[0])
    tv_all = [(t, v) for t in d.get('tiles') or [] for v in t['v']]
    mine = [(t, v) for t, v in tv_all if v.get('owned') and not v.get('why')]
    most = d.get('maxKits') or 60
    for pi, P in enumerate(places):                                               # K4
        cand = [tv for tv in mine if tv[1]['id'] not in {y[0] for y in P['kits']}]
        if not cand:
            skip['K4: no owned piece to put on'] += 1
            continue
        t, v = cand[(pi * 37 + nth * 11) % len(cand)]
        put('K4', P, t, v, 'with %s %r' % (v['id'], t.get('name')))
    for P in places:                                                              # K5
        if P['kits'] and P['lock'] != 'worn':
            add('K5', P, P, None, 'Empty')
    # K6: a piece the character does not own (never one the page offers Allow for: K9). On every other place one with no
    # reason against it (Save Garage gives it through its Wardrobe add path), on the rest one with a reason (story, watch,
    # a way of wearing not seen ...), each pool standing in for the other when it is empty
    plain = [(t, v) for t, v in tv_all if not v.get('owned') and not v.get('allow') and not v.get('why')]
    odd = [(t, v) for t, v in tv_all if not v.get('owned') and not v.get('allow') and v.get('why')]
    for pi, P in enumerate(places):
        pools = (plain, odd) if (pi + nth) % 2 == 0 else (odd, plain)
        on = {y[0] for y in P['kits']}
        cand = [tv for tv in pools[0] if tv[1]['id'] not in on] or [tv for tv in pools[1] if tv[1]['id'] not in on]
        if not cand:
            skip['K6: no piece it does not own'] += 1
            continue
        t, v = cand[(pi * 41 + nth * 13) % len(cand)]
        put('K6', P, t, v, 'with %s %r (not owned%s)' % (v['id'], t.get('name'), ', %s' % v['why'] if v.get('why') else ''))
    ways = d.get('ways') or {}
    for pi, P in enumerate(places):                                               # K7
        if P['lock'] or not P['kits']:
            continue                                                              # the Advanced list is off there
        alts = [(j, k, [s for s in dict.fromkeys(ways.get(k[0]) or []) if s != k[1]]) for j, k in enumerate(P['kits'])]
        alts = [x for x in alts if x[2]]
        if not alts:
            skip['K7: no other way of wearing a piece of the place'] += 1
            continue
        j, k, ss = alts[(pi + nth) % len(alts)]
        s = ss[(pi * 7 + nth) % len(ss)]
        kits = [list(y) for y in P['kits']]
        kits[j] = [k[0], s]
        add('K7', P, P, settle(P, dict(held(P), kits=kits)), '%s worn %s, not %s' % (k[0], s, k[1]))
    bare = (d.get('bare') or {}).get('kits') or []
    lab = next((x.get('hash') for x in labels if x.get('name') == ''), None) or GENERIC   # useLook's label of {name: ''}
    for P in places if bare else []:                                              # K8
        to = P if not P['lock'] and P['listed'] is not False else free()
        if to is None:
            skip['K8: no free place (the page asks which outfit to replace)'] += 1
            continue
        add('K8', P, to, settle(to, {'kits': [list(k) for k in bare], 'label': lab, 'flag': 0, 'allow': False}), 'Bare')
    if not bare:
        skip['K8: no Bare for this character'] += 1
    lets = [(t, v) for t, v in tv_all if not v.get('owned') and v.get('allow')]   # K9: the pieces Allow is offered for
    for pi, P in enumerate(places):
        cand = [tv for tv in lets if tv[1]['id'] not in {y[0] for y in P['kits']}]
        if not cand:
            skip['K9: no piece Allow is offered for'] += 1
            continue
        t, v = cand[(pi * 43 + nth * 17) % len(cand)]
        put('K9', P, t, v, 'with %s %r (%s), Allow' % (v['id'], t.get('name'), v.get('why')), allow=True)
    return cases, skip


def ours_main():
    """Our engine for each case read from stdin, one JSON line each way."""
    reply = sys.stdout.buffer
    sys.stdout = sys.stderr
    sys.path.insert(0, HERE)
    import app, money as M, neon_outfits as O, outfit_builder as OB
    ids, saves = sg_ids(), {}
    cat = O.catalog()
    # Q1: the story, Mud Club stall and hideout-watch pieces, never given (an outfit needing one the character lacks is blocked)
    q1 = sorted('%08x' % g for g in set(M.STORY_GARMENTS) | set(M.LUXURY_WATCHES) | set().union(*M.STALL_GARMENTS.values())
                | set(cat['story']) | set(cat['watch']))
    app.OWNER_BUILD = False                    # the users' build: their money policy, with its item cap
    pol = app.policy_now()
    mpu = app.money_policy(pol)
    # but without the exploration pack's scan rows: money.scan adds them (explore_items, which never raises: no rows when
    # it cannot read a save) and no outfit change reads them; they cost about 0.3 s a ready outfit and the run has its
    # time limit. Probed on 4 ready outfits: the same save with and without them (only section 3 moves, also run to run)
    explore = mpu.get('explore')
    mpu['explore'] = False
    said_pol = {'owner': pol.get('owner'), 'items': pol.get('items'), 'itemsMaxNew': mpu.get('items_max_new'),
                'explore': explore}
    # the codes a refusal of ours can carry, longest first (an outfit_refused detail names its code since round 2)
    codes = sorted(set(app.OE_SAY) | {'slot_unknown', 'too_many_kits', 'outfit_blocked', 'sg_refused', 'story_pieces',
                                      'stall_locked', 'no_outfit_slot', 'untested_state', 'item_limit', 'inventory_damaged',
                                      'guid_overflow'}, key=len, reverse=True)

    def enum(job):
        name, nth, quick = job['save'], job['nth'], job['quick']
        b = read_input(name, saves).b
        ents, secs, *_ = M._load(b)
        skip, cases = collections.Counter(), []
        L = O.outfit_list(b, nth)
        N = L.get('named') if L.get('ok') else None
        row = next((r for r in O.unlock_rows(ents, secs) if r['src'] == 'named' and r['inv'] == nth), None)
        items = (N or {}).get('items') or []
        if N is None or row is None:
            skip['N: no outfit list in this save'] += max(1, len(items))
        elif not N.get('room'):
            skip['N: the list is full (the page offers none)'] += len(items)
        else:
            offer = {o['n']: o for o in O.named_offer(nth)}
            owned = O._owned_by(secs, M._sec(ents, O.SEC_INV), nth)
            for it in items:
                if it.get('have'):
                    skip['N: in the list already'] += 1
                    continue
                if quick and sum(c['kind'] == 'named' for c in cases) >= QUICK_N:
                    skip['N: --quick'] += 1
                    continue
                o = offer[it['n']]
                need = O.look_clothes(nth, o['kits'], owned or frozenset())['need']
                cases.append({'kind': 'named', 'save': name, 'nth': nth, 'n': it['n'], 'name': it.get('name'),
                              'set': o.get('set') or o.get('src'), 'value': row['value'], 'sgid': ids.get(it['n']),
                              'kits': [['%08x' % g, '%08x' % s] for g, s in o['kits']], 'label': '%08x' % o['label'],
                              'flag': o['flag'], 'need': sorted('%08x' % g for g, _ in need), 'blocked': it.get('blocked')})
        d = OB.studio(b, nth)
        more, why = create_cases(d, name, nth, quick)
        return {'cases': cases + more, 'skip': dict(skip + why), 'q1': q1, 'policy': said_pol,
                'places': [[o['slot'], o['listed'], o['worn'], o['unknown']] for o in d.get('outfits') or []]}

    def refusal(e, case):
        code, detail = str(getattr(e, 'code', '') or ''), str(getattr(e, 'detail', '') or '')
        inner, named = None, None
        if code == 'outfit_refused':           # app._oe_fail: "Outfit editor (outfit who:slot): Piece x <OE_SAY words>."
            named = next((k for k in codes if re.search(r'\b%s\b' % k, detail)), None)    # its code, when the detail has it
            for k, txt in sorted(app.OE_SAY.items(), key=lambda kv: -len(kv[1])):
                if txt in detail:
                    inner = k
                    break
            inner = named or inner
            if inner is None:
                m = re.search(r'([a-z_]+)\.$', detail)
                inner = m.group(1) if m else code
        reason = inner or (code[5:] if code.startswith('save_') else code)
        pieces = re.findall(r'Piece ([0-9a-f]{8})', detail)
        if reason == 'outfit_blocked':
            bl = case.get('blocked') if isinstance(case.get('blocked'), dict) else {}
            reason = bl.get('code') or next((k for k in ('not_shown', 'sg_refused', 'story_pieces') if re.search(r'\b%s\b' % k, detail)), reason)
            pieces = [p for p in bl.get('pieces') or [] if isinstance(p, str)] or pieces
        return {'code': code, 'reason': reason, 'detail': detail[:300], 'piece': pieces[0] if pieces else None, 'pieces': pieces[:40],
                'coded': None if code != 'outfit_refused' else bool(re.search(r'\b%s\b' % re.escape(reason), detail))}

    def run(job):
        case = job['case']
        inp, nth, t0 = read_input(case['save'], saves), case['nth'], time.time()
        try:
            if case['kind'] == 'named':
                v = case['value']
                todo = [{'src': 'named', 'inv': nth, 'idx': 0, 'value': v, 'newValue': v + 1, 'pick': [case['n']], 'clear': [], 'place': []}]
                out = app._list_and_editor(inp.b, todo, None, dict(mpu))[0]
            else:                              # Create alone: no other change, so no policy (app._patch_one)
                out = app._list_and_editor(inp.b, [], case['body'], None)[0]
        except app.Fail as e:
            return {'ref': refusal(e, case), 'took': round(time.time() - t0, 3)}
        return {'ref': None, 'f': features(inp, out, nth), 'took': round(time.time() - t0, 3)}

    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            break
        job = json.loads(line)
        try:
            r = enum(job) if job['op'] == 'enum' else run(job)
        except Exception:                      # noqa: BLE001 - the case is DIFFERENT (harness error), never a pass
            r = {'err': traceback.format_exc()[-1500:]}
        r['id'] = job.get('id')
        answer(reply, r)
    return 0


# ---------------------------------------------------------------------------------------------------- the parent
class Worker:
    """One child process: a JSON line out, a JSON line back."""

    def __init__(self, args, name):
        self.name = name
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  cwd=os.path.dirname(HERE))
        self.err = collections.deque(maxlen=30)
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self):
        for line in self.p.stderr:
            self.err.append(line.decode('utf-8', 'replace').rstrip())

    def recv(self):
        line = self.p.stdout.readline()
        if not line:
            raise EOFError('%s ended (%s)' % (self.name, ' | '.join(list(self.err)[-4:]) or 'no message'))
        return json.loads(line)

    def ask(self, msg):
        self.p.stdin.write(json.dumps(msg).encode() + b'\n')
        self.p.stdin.flush()
        return self.recv()

    def close(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass


def rec_words(key, a, b):
    """Two records of one place, in short: what ours has that Save Garage's lacks and the other way round."""
    ka, kb = {tuple(k) for k in a[0]}, {tuple(k) for k in b[0]}
    bits = []
    if ka - kb:
        bits.append('ours also %s' % ' '.join('%s/%s' % k for k in sorted(ka - kb)[:3]))
    if kb - ka:
        bits.append('Save Garage also %s' % ' '.join('%s/%s' % k for k in sorted(kb - ka)[:3]))
    if ka == kb and a[0] != b[0]:
        bits.append('other order')
    if a[1] != b[1] or a[2] != b[2]:
        bits.append('label/flag ours %s/%s, Save Garage %s/%s' % (a[1], a[2], b[1], b[2]))
    return '%s: %s' % (key, ', '.join(bits) or 'other text')


def allowed(oref, w, q1):
    """The allowed reason (module docstring: Q1, hidden, room, Q2) for ours refusing where Save Garage writes, or None.
    w: the judge's facts of that write (its 'why')."""
    r = oref['reason']
    if r in Q1:                                 # a story, stall or watch piece the character lacks, in the written record
        lack = set(w.get('lacking') or []) & q1
        named = set(oref.get('pieces') or [])
        if lack & named if named else lack:
            return r
    if r == 'hidden_place' and w.get('intoHidden'):
        return r
    if r in ROOM and isinstance(w.get('after'), int) and w['after'] > max(LIMIT, w.get('before') or 0):
        return r
    if w.get('needsSwitch'):                    # Q2: Save Garage writes it only with its experimental switch
        return 'sg_refused' if r == 'sg_refused' else 'Q2 (%s)' % r
    return None


def verdict(case, o, g, q1):
    """(outcome, tags, words): 'same', 'both' (both refuse or write nothing), 'stricter' (tags: our allowed reason) or
    'DIFFERENT' (tags: why; G1-G5 for the known gaps)."""
    err = o.get('err') or g.get('err')
    if err:
        return 'DIFFERENT', ['harness error'], err.strip().splitlines()[-1][:200]
    oref, gref, of, gf = o.get('ref'), g.get('ref'), o.get('f') or {}, g.get('f') or {}
    ours_w, sg_w = oref is None and not of.get('noop'), gref is None and not gf.get('noop')
    if not ours_w and not sg_w:
        return ('same', [], 'neither changes the save') if oref is None and gref is None else ('both', [], '')
    if ours_w and not sg_w:
        if gref is None:
            return 'DIFFERENT', ['Save Garage changes nothing, ours writes'], ''
        code, piece = gref['code'], gref.get('piece')
        if code == 'item_limit':
            tag = 'item_limit: Save Garage refuses (inventory full), ours writes'
        elif case['kind'] == 'create' and code == 'unowned_garment' and gref.get('armour'):
            tag = 'G1'
        elif case['kind'] == 'named' and g.get('mode') in ('look', 'editor'):
            tag = 'G2'
        else:
            tag = 'Save Garage refuses %s, ours writes' % code
        return 'DIFFERENT', [tag], 'Save Garage: %s%s; ours writes %s' % (code, ' ' + piece if piece else '', ', '.join(sorted(of.get('recs') or {})) or '?')
    if sg_w and not ours_w:
        if oref is None:
            return 'DIFFERENT', ['ours changes nothing, Save Garage writes'], ''
        r, w = oref['reason'], g.get('why') or {}
        ok = allowed(oref, w, q1)
        if ok:
            return 'stricter', [ok], ''
        tag = 'ours refuses %s, Save Garage writes' % r
        if r in Q1:
            tag += ' (no story, stall or watch piece it lacks, by Save Garage\'s reading)'
        elif r in ROOM:
            tag += ' (%s outfits before, %s after)' % (w.get('before'), w.get('after'))
        return 'DIFFERENT', [tag], oref.get('detail') or ''
    tags, words = [], []
    mine, theirs = of.get('recs') or {}, gf.get('recs') or {}
    if of.get('layout') or gf.get('layout'):
        tags.append('sections added or moved')
    if sorted(mine) != sorted(theirs):
        tags.append('place (rule 1)')
        words.append('ours writes %s, Save Garage %s' % (', '.join(sorted(mine)) or 'nothing', ', '.join(sorted(theirs)) or 'nothing'))
    elif of.get('pa') != gf.get('pa'):
        diff = [k for k in sorted(mine) if mine[k] != theirs[k]]
        tags.append('record (rule 2)' if diff else 'PlayerAppearance outside the records (rule 2)')
        words += [rec_words(k, mine[k], theirs[k]) for k in diff[:2]]
    if of.get('removed'):
        tags.append('rows removed (rule 3)')
    a, b = collections.Counter(map(tuple, of.get('added') or [])), collections.Counter(map(tuple, gf.get('added') or []))
    sg_only, ours_only = b - a, a - b
    if sg_only or ours_only:
        g3 = not ours_only and all(r[1] in q1 for r in sg_only)        # Q1: such an outfit is blocked, never written
        tags.append('G3' if g3 else 'rows (rule 3)')
        if sg_only:
            words.append('Save Garage also gives %s' % ' '.join(sorted({r[1] for r in sg_only})[:5]))
        if ours_only:
            words.append('ours also gives %s' % ' '.join(sorted({r[1] for r in ours_only})[:5]))
    gave = {r[1] for r in sg_only}             # a piece only Save Garage gave is rule 3's already
    lost = [x for x in g.get('sgOwns') or [] if x not in gave]   # owned by Save Garage's reading, state not 0 there, 0 in ours
    if lost:
        tags.append('unlock state (rule 4)')
        words.append('state 0 in ours, not in Save Garage: %s' % ' '.join(lost[:5]))
    if of.get('sections'):
        tags.append('other sections (rule 5)')
        words.append('ours also changes %s' % ' '.join(of['sections'][:5]))
    six = g.get('six') or {}
    if 'err' in six or 'layout' in six:
        tags.append('read back (rule 6)')
        words.append(str(six.get('err') or six.get('layout')))
    else:
        for key, x in sorted(six.items()):
            rec = mine.get(key)
            if rec is not None and not rec[0]:                 # written empty (Empty): it must read as free
                if not x.get('vacant'):
                    tags.append('read back (rule 6)')
                continue
            if x.get('hidden'):
                tags.append('G4')
                words.append('the outfit is in the hidden place %s' % HIDDEN)
            if x.get('inUse', 0) > max(LIMIT, x.get('before') or 0):      # never more than 10, unless there were more
                tags.append('G5')
                words.append('%d outfits in the 11 places, %s before' % (x['inUse'], x.get('before')))
            if x.get('vacant') or x.get('unknown') or x.get('notOutfit'):
                tags.append('read back (rule 6)')
            if x.get('check'):
                tags.append('check %s (rule 6)' % x['check'])
                words.append('Save Garage check(): %s %s' % (x['check'], x.get('piece') or ''))
    if not tags:
        return 'same', [], ''
    return 'DIFFERENT', list(dict.fromkeys(tags)), '; '.join(words)


def label(case, g):
    """A case in a few words."""
    who = NAME[WHO[case['nth']]]
    if case['kind'] == 'named':
        what = 'N %s %r (%s; Save Garage %s)' % (case['n'], case.get('name') or 'Outfit', case.get('set') or '?', (g or {}).get('mode') or '?')
    else:
        what = '%s place %s -> %s, %s' % (case['sub'], case['place'], case['dest'], case.get('info'))
    return '%s %s %s' % (case['save'], who, what)


def run(sg, quick, show, jobs):
    t0 = time.time()
    names = sorted(f for f in os.listdir(DATA) if f.lower().endswith('.dat'))
    problems = []                              # failures of the harness itself: each one fails the run
    if not names:
        print('no saves in %s' % DATA)
        return 1
    cpu = os.cpu_count() or 4
    total = jobs or max(4, min(24, cpu - 4))
    n_judge = max(2, total // 4)                # ours costs about 3 times the judge's time (a ready outfit: 1.3 s)
    n_ours = max(2, total - n_judge)
    py = [sys.executable, '-I', '-B', '-X', 'utf8', os.path.abspath(__file__)]
    judges = [Worker(py + ['--judge', sg], 'judge %d' % k) for k in range(n_judge)]
    ours = [Worker(py + ['--ours'], 'ours %d' % k) for k in range(n_ours)]
    hello = []
    for w in judges:
        try:
            hello.append(w.recv()['hello'])
        except Exception as e:                 # noqa: BLE001
            problems.append('%s: no hello (%s)' % (w.name, e))
    for h in hello:
        if not h.get('ok'):
            problems.append('judge: %s' % '; '.join(h.get('why') or ['not ready']))
    if len({h.get('digest') for h in hello}) > 1:
        problems.append('the judges hashed different Save Garage folders')
    if problems:
        for w in judges + ours:
            w.close()
        print('\n'.join('HARNESS: ' + p for p in problems))
        return 1
    h0 = hello[0]
    print('Save Garage %s at %s (build.json %s, engine\\app.py:47 %s): %d outfits, %d looks of its own'
          % (SG_VERSION, sg, h0['build'], h0['app'], h0['outfits'], h0['looks']))
    print('%d saves of %s, read into memory only; %d processes of ours, %d judges' % (len(names), DATA, n_ours, n_judge))

    oq, jq, lock = queue.Queue(), queue.Queue(), threading.Lock()
    res_o, res_g, enums, reads = {}, {}, {}, {}
    left = collections.Counter()
    phase = {'todo': 2 * len(names) + len(names), 'cases': None}
    ev1, ev2 = threading.Event(), threading.Event()

    def count_down(key):
        with lock:
            phase[key] -= 1
            if phase[key] <= 0:
                (ev1 if key == 'todo' else ev2).set()

    def on_ours(job, r):
        if job['kind'] == 'enum':
            enums[(job['msg']['save'], job['msg']['nth'])] = r
            return count_down('todo')
        res_o[job['id']] = r
        if r.get('err') or r.get('skip'):
            return count_down('cases')
        f, ref = r.get('f') or {}, r.get('ref')
        if ref is None and not f.get('noop') and f.get('paDiff') is not None:      # ours wrote: rules 4 and 6 need this
            said = {'paDiff': f['paDiff'], 'pa': f['pa'], 'slots': sorted(f['recs']),
                    'zero': sorted(x for x, (st, _) in (f.get('unlock') or {}).items() if not st)}
        elif ref is not None:                                                       # ours refused: the allowed reasons
            said = {'ref': ref.get('reason'), 'pieces': ref.get('pieces') or []}
        else:
            said = None
        jq.put({'kind': 'run', 'id': job['id'], 'case': job['case'],
                'msg': {'op': 'run', 'id': job['id'], 'case': job['case'], 'ours': said}})

    def on_judge(job, r):
        if job['kind'] == 'read':
            reads[job['msg']['save']] = r
            return count_down('todo')
        res_g[job['id']] = r
        count_down('cases')

    def pump(w, q, done):
        late = BUDGET if w.name.startswith('ours') else BUDGET + 80     # the judges finish what ours started in time
        while True:
            job = q.get()
            if job is None:
                return
            if job['kind'] == 'run' and time.time() - t0 > late:
                with lock:                     # out of time: logged as left out, never counted as a pass
                    left['%s %s' % (job['case']['kind'], job['case'].get('sub', ''))] += 1
                done(job, {'skip': True})
                continue
            try:
                r = w.ask(job['msg'])
            except Exception as e:             # noqa: BLE001 - this job gets the error; another process takes the next
                r = {'err': '%s: %s' % (w.name, e)}
            done(job, r)

    threads = [threading.Thread(target=pump, args=(w, oq, on_ours), daemon=True) for w in ours] + \
              [threading.Thread(target=pump, args=(w, jq, on_judge), daemon=True) for w in judges]
    for t in threads:
        t.start()
    for name in names:
        jq.put({'kind': 'read', 'msg': {'op': 'read', 'save': name}})
        for nth in (0, 1):
            oq.put({'kind': 'enum', 'msg': {'op': 'enum', 'save': name, 'nth': nth, 'quick': quick}})
    ev1.wait()
    cases, skip, q1, pols = [], collections.Counter(), set(), set()
    a_same, a_diff = 0, []
    for name in names:
        for nth in (0, 1):
            e = enums.get((name, nth)) or {'err': 'no answer'}
            if e.get('err'):
                problems.append('listing the cases of %s %s: %s' % (name, NAME[WHO[nth]], e['err'].strip().splitlines()[-1]))
                continue
            q1 |= set(e['q1'])
            pols.add(json.dumps(e.get('policy'), sort_keys=True))
            skip.update(e['skip'])
            for c in e['cases']:
                c['id'] = len(cases)
                cases.append(c)
            sgp = ((reads.get(name) or {}).get('places') or {}).get(str(nth))
            if sgp is not None and sgp == e['places']:
                a_same += 1
            else:
                a_diff.append('%s %s: ours %s, Save Garage %s' % (name, NAME[WHO[nth]], e['places'],
                                                                 sgp if sgp is not None else (reads.get(name) or {}).get('err', '?')))
    for p in sorted(pols):
        p = json.loads(p) or {}
        items = p.get('items') or {}
        print("ours: the users' money policy (owner %s): items rule %s, cap %s (items_max_new %s); its exploration pack's "
              "scan rows (%s there) off, no outfit change reads them; Create alone: no policy, as a Prepare"
              % (p.get('owner'), items.get('rule'), items.get('max'), p.get('itemsMaxNew'), 'on' if p.get('explore') else 'off'))
    if len(pols) > 1:
        problems.append('the processes of ours got different money policies')
    print('cases listed in %.0f s: %d' % (time.time() - t0, len(cases)))
    phase['cases'] = len(cases)
    if not cases:
        ev2.set()
    order = list(range(len(cases)))
    random.Random(157).shuffle(order)          # a time limit would leave out a spread of every kind, not one kind
    for i in order:
        oq.put({'kind': 'run', 'id': i, 'case': cases[i], 'msg': {'op': 'run', 'id': i, 'case': cases[i]}})
    next_note = time.time() + 60
    while not ev2.wait(5):
        if time.time() >= next_note:
            print('  ... %d of %d cases done, %.0f s' % (len(cases) - phase['cases'], len(cases), time.time() - t0), flush=True)
            next_note += 60
    for _ in ours:
        oq.put(None)
    for _ in judges:
        jq.put(None)
    for t in threads:
        t.join()
    for w in ours:
        w.close()
    byes = []
    for w in judges:
        w.close()
        try:
            byes.append(w.recv()['bye'])
        except Exception as e:                 # noqa: BLE001
            problems.append('%s: no last word (%s)' % (w.name, e))
    for w in judges + ours:
        try:
            w.p.wait(30)
        except subprocess.TimeoutExpired:
            problems.append('%s did not end' % w.name)
    for b in byes:
        if b['digest'] != h0['digest'] or b['new'] or b['gone'] or b['changed']:
            problems.append('the Save Garage folder changed: new %s, gone %s, changed %s' % (b['new'][:3], b['gone'][:3], b['changed'][:3]))
        if b['network']:
            problems.append('a judge tried the network %d times' % b['network'])
        if b['forbidden']:
            problems.append('a judge loaded %s' % b['forbidden'])
    if not problems:
        print('Save Garage folder: %d files, sha256 the same before and after in each judge, none new or gone (relay.token: '
              'size and time only, never read); no network call; none of the %d refused modules loaded'
              % (h0['files'], len(FORBIDDEN)))

    # ---- the verdicts
    per = collections.defaultdict(collections.Counter)
    stricter, groups, modes, took = collections.Counter(), collections.defaultdict(list), collections.Counter(), collections.defaultdict(list)
    n_diff, uncoded = 0, collections.Counter()
    for c in cases:
        o, g = res_o.get(c['id']), res_g.get(c['id'])
        key = (c['save'], c['nth'])
        if (o or {}).get('skip') or (g or {}).get('skip'):
            per[key]['left out'] += 1
            continue
        if o is None or (g is None and not o.get('err')):
            o, g = o or {'err': 'no answer from ours'}, {'err': 'no answer from the judge'}
        g = g or {}
        kind = 'N' if c['kind'] == 'named' else c['sub']
        took['ours ' + kind].append(o.get('took') or 0)
        took['judge ' + kind].append(g.get('took') or 0)
        if c['kind'] == 'named' and g.get('mode'):
            modes[g['mode']] += 1
        if (o.get('ref') or {}).get('coded') is False:
            uncoded[o['ref']['reason']] += 1
        out, tags, words = verdict(c, o, g, q1)
        per[key][out] += 1
        if out == 'stricter':
            stricter[tags[0]] += 1
        elif out == 'DIFFERENT':
            n_diff += 1
            groups[' + '.join(tags)].append('%s: %s' % (label(c, g), words))
    for x in a_diff:
        n_diff += 1
        groups['a: the 11 places differ'].append(x)
    print('a  the 11 places (order, listed, worn, unknown): %d of %d save/characters as Save Garage reads them' % (a_same, a_same + len(a_diff)))
    print('%-34s %6s %6s %6s %8s %9s %8s' % ('save, character', 'cases', 'same', 'both', 'stricter', 'DIFFERENT', 'left out'))
    tot = collections.Counter()
    for (name, nth), x in sorted(per.items()):
        tot.update(x)
        print('%-34s %6d %6d %6d %8d %9d %8d' % ('%s %s' % (name, NAME[WHO[nth]]), sum(x.values()), x['same'], x['both'],
                                                x['stricter'], x['DIFFERENT'], x['left out']))
    print('%-34s %6d %6d %6d %8d %9d %8d' % ('all', sum(tot.values()), tot['same'], tot['both'], tot['stricter'], tot['DIFFERENT'], tot['left out']))
    print('  both = both refuse (or both change nothing); stricter = ours refuses where Save Garage writes, for an allowed reason')
    if stricter:
        print('ours stricter, by reason: %s' % ', '.join('%s %d' % kv for kv in stricter.most_common()))
    print('Save Garage wrote the ready outfits by: %s' % ', '.join('%s %d' % kv for kv in sorted(modes.items())))
    print('not tried (the page sends none of these): %s' % (', '.join('%s %d' % kv for kv in sorted(skip.items())) or 'none'))
    if left:
        print('LEFT OUT (time limit of %d s): %s' % (BUDGET, ', '.join('%s %d' % kv for kv in sorted(left.items()))))
    print('seconds a case (mean): %s' % ', '.join('%s %.2f' % (k, sum(v) / len(v)) for k, v in sorted(took.items()) if v))
    if uncoded:                                # not counted as DIFFERENT: the page shows its own words only with the code
        print('note: outfit_refused without its code in the detail (the page then shows the general error): %s'
              % ', '.join('%s %d' % kv for kv in uncoded.most_common()))
    known = 0
    if groups:
        print('DIFFERENT, by reason (count, %s):' % ('all' if show else '3 examples'))
        for key, xs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            gap = all(t in GAPS for t in key.split(' + '))
            known += len(xs) if gap else 0
            print('  %s%s: %d' % (key, '' if gap else '   <- not one of G1-G5', len(xs)))
            for x in (xs if show else xs[:3]):
                print('      ' + x)
    for p in problems:
        print('HARNESS: ' + p)
    print('RESULT: %d cases in %.0f s: %d same, %d both refuse, %d ours stricter, %d DIFFERENT (%d of them G1-G5, %d other)'
          % (sum(tot.values()) - tot['left out'], time.time() - t0, tot['same'], tot['both'], tot['stricter'], n_diff, known, n_diff - known))
    return 1 if n_diff or problems else 0


def main(argv):
    if len(argv) == 2 and argv[0] == '--judge':
        return judge_main(argv[1])
    if argv == ['--ours']:
        return ours_main()
    sys.stdout.reconfigure(errors='replace')
    sg = argv[argv.index('--sg') + 1] if '--sg' in argv else SG_APP
    jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else None
    return run(sg, '--quick' in argv, '--list' in argv, jobs)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

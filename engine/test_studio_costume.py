# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-13 (Trial): costume pieces in the Outfit editor (the owner, 2026-12-12: "add the missing pieces to the studio
outfit", so he can build outfits like the community ones himself, piece by piece). engine/outfit_builder.py: a colour is a
costume piece (its flag allow; the page marks it "Costume · Trial") when Save Garage's check (by NotHGM, GPL-3.0) refuses it
only as one the character can not own (unowned_garment, unverified_garment), lets it in with the place's allowUnwritten as
'unwritten_garment' alone, the PS5 does not delete it, and (new) our own check, app._oe_guard, lets it in with Allow too:
never a piece made for the other body, never one only an owner can wear that the character does not own.

On the 12 saves of testdata/outfits (test_neon_outfits.py says where each came from) and the owner's newest decrypted saves
(read only), in memory only: nothing is written to a file.

  A  the 29 pieces of the community outfits 65-89 that garment_catalog does not hold (Lucia 18, Jason 11): each is a colour
     of its character's tiles on every save; the 26 costume pieces have allow, the 3 others are normal pieces (no reason,
     or a way of wearing not tested on that save, as any normal piece). The ones that are a colour of a style with another
     name bring their own (name: "Police duty belt", as the ready looks call it), no normal piece does
  B  each of the 29, alone in a free place of the game's list (when the list is full: one with an outfit nobody wears) in its
     studio state, with allowUnwritten for a costume piece (the page's "Allow it · Trial"): the Outfit editor's check finds
     nothing; the Prepare's own write (app._list_and_editor,
     as app._patch_one calls it for Create) writes it; read back, Save Garage's reading has exactly that record there, no
     other place of either character and nothing worn changed, the Outfit editor shows it there, Save Doctor finds nothing
     new. A costume piece without allowUnwritten is refused as one the character can not own. A normal one whose way is
     not tested on a save is refused for that (unknown_state), as before, and listed. A normal one the character does not
     own goes into the wardrobe with the outfit: refused as before on a save whose wardrobe is full by Save Garage's own
     count (item_limit), and listed; a costume piece adds nothing there. Each of the 29 is written and read back on at
     least 8 saves
  C  never offered and refused: the other character's costume pieces of the 29 (no colour of this one; with allowUnwritten
     refused), the pieces only an owner can wear that the character does not own (no allow; refused with allowUnwritten),
     Lucia's 9 piercings of Jason's model (no colour of hers; refused with allowUnwritten), but one a save holds on her
     already (written there in memory, as another editor could) stays offered, and our check lets it in, as before
  D  the rule: every allow colour passes app._oe_guard and Save Garage's check with allowUnwritten alone in a free place
     (all of them on three saves, 40 a character on the others); every colour shown with hides_outfit is refused for it
  E  normal pieces as before: main's engine (commit 6603087, git archive, a process of its own) gives the same answer on
     every save, but for a costume colour's own name and the colours the new rule changed (an owner-only costume piece:
     hides_outfit, no allow; one of the other body: gone) and what follows from a colour gone (its ways, an unnamed way
     only it had, the piece listed under pieces when an outfit holds it). Pictures are not compared (main's copy has none
     of the 63 MB of pictures)

  python -I -X utf8 -B engine/test_studio_costume.py [--pin <commit>]      exit 0 = every check passed
"""
import atexit, collections, glob, io, json, os, random, shutil, subprocess, sys, tarfile, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(errors='replace')
import app, lookcodes, neon_outfits as N, outfit_builder as B, save_doctor   # noqa: E402
from sgx import outfiteditor as OE                        # noqa: E402
from sgx import items, money as sgmoney, savedit          # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), 'testdata', 'outfits')
PIN = sys.argv[sys.argv.index('--pin') + 1] if '--pin' in sys.argv else '6603087'   # main as this branch started from it
GENERIC = 'cbe62f7c'
# the 29 (2026-12-12, the task's list: community outfits 65-89, engine/rims/outfits.json); NORMAL: not costume pieces
P29 = {0: {'e91b96f1': 'Black gloves', 'ccffceef': 'Police duty belt', '796bab68': 'The Cartel Heist neck gaiter',
           '11a1bdcf': 'Fishnet sleeves', 'fbb7879a': '1 Hole Ski Mask (Paisley Pattern)', '4615f86c': 'Tactical gloves',
           '0ae2597b': 'Name tag', '77da5ffb': 'Scared Shit Coveralls', 'e5783f10': 'Police tactical boots', '4336720c': 'SWAT vest',
           'b66db61e': 'Police jeans', 'a6e45ac6': 'Bird in the Hand night vision goggles', 'ee156d7e': 'Mayhem Racing Gloves',
           'bc6fec64': 'Ripped black jeans', 'bad36614': 'Operation Savage Glory military belt', '5fbc5b9f': 'Thigh-high boots',
           '843b3916': 'Ankle monitor', 'e088ad64': 'Baggy Cargos (Black)'},
       1: {'098e4f2d': 'Soldier tactical helmet', 'b83b6662': 'Soldier safety goggles', 'e3305e00': 'Soldier tactical gloves',
           '09561c2f': 'Soldier tactical boots', 'c59565e5': 'Soldier SWAT loadout vest', '5eeafd66': 'Soldier SWAT vest',
           '7b3dc03d': 'Black tactical gloves, fingerless', 'cbab7572': 'The Cartel Heist neck gaiter', '03b49e0f': 'Police duty belt',
           '24844eac': 'Police military belt', '82c4094b': 'Body Armor'}}
NORMAL = {'fbb7879a', 'e088ad64', '7b3dc03d'}
# the own names of the 29 that stand under another style's name, with that style (2026-12-13, review: not found by name)
OWN_NAME = {0: {'ccffceef': ('Operation Savage Glory military belt', 'Police duty belt'), 'b66db61e': ('Jeans', 'Police jeans'),
                'e91b96f1': ('Tactical gloves', 'Black gloves')}, 1: {'e3305e00': ('Tactical gloves', 'Soldier tactical gloves')}}
# Lucia's piercings of Jason's model (Save Garage's families list them for her: L:piercinginv..._mr1_000)
PIERCINGS = ('1a212810', '1f6e891f', '01c26b79', '76b9075c', '2bed3f5a', '1cfb2342', 'dbf362ab', 'c0572a5d', '86c2d59b')
PASSED, FAILED, SKIPPED = [], [], []


def check(ok, name, info=''):
    (PASSED if ok else FAILED).append(name)
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  %s' % (info,)), flush=True)
    return ok


def skip(name, why):
    SKIPPED.append(name)
    print('SKIP %s (%s)' % (name, why), flush=True)


# ======================================================================= the saves
def owner_saves():
    """The decrypted saves of the owner's newest session on this PC (read only), {name: path}; {} when there is none."""
    sessions = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*')),
                      key=os.path.basename)
    for s in reversed(sessions):
        hits = sorted(glob.glob(os.path.join(s, 'dec', '*', 'SARC*')))
        if hits:
            return {'owner %s %s' % (os.path.basename(s), os.path.basename(p)): p for p in hits}
    return {}


PATHS = {f: os.path.join(DATA, f) for f in sorted(os.listdir(DATA)) if f.endswith('.dat')}
check(len(PATHS) >= 10, 'the test saves are there (%d)' % len(PATHS))
OWN = owner_saves()
if not OWN:
    skip('the owner\'s newest saves', 'not on this PC: the test saves only')
for name, p in OWN.items():
    try:
        if not any(c.get('problem') for c in OE.read(open(p, 'rb').read())['characters']):
            PATHS[name] = p
    except Exception:                    # noqa: BLE001 - a file Save Garage's reader can not read is not one to test with
        pass
BYTES = {k: open(p, 'rb').read() for k, p in PATHS.items()}
FULL_D = [k for k in BYTES if k.startswith('owner ') and k.endswith('SARC0005')][:1] \
    + [k for k in ('save02.dat', 'owner_jason_police_SARC0002.dat') if k in BYTES]
print('%d saves: %s' % (len(BYTES), ', '.join(BYTES)), flush=True)

STUDIO = {(name, nth): B.studio(b, nth) for name, b in BYTES.items() for nth in (0, 1)}   # the Outfit editor's answers


def colours(name, nth):
    return {v['id']: (t, v) for t in STUDIO[(name, nth)]['tiles'] for v in t['v']}


def free_place(b, d, nth):
    """The place to fill, as a user would: a free one of the game's list while the list has room (the game lists 10 outfits
    a character, the hidden place counted: app._oe_ten refuses one more, list_full), else one of the list that holds an
    outfit nobody wears now (a replace, the count stays). Never the hidden place, a locked one or the one worn."""
    busy = app._oe_places(b).get(nth) or {}
    listed = [o for o in d['outfits'] if o['listed'] and not o['lock'] and not o['worn'] and not o.get('unknown')]
    free = [o for o in listed if not busy.get(int(o['slot'], 16))]
    if free and sum(busy.values()) < N.LIST_LIMIT:
        return free[0]
    return next((o for o in listed if busy.get(int(o['slot'], 16))), None)


def refused_as(got, code):
    """Whether the Outfit editor's check refused it with `code`: its guard or Save Garage's check raising it, or Save Garage's
    check naming it as the place's problem (the page shows both the same way)."""
    return got in (('refused', code), ('problems', [code]))


def edit_of(who, slot, kits, allow):
    x = {'kits': [list(k) for k in kits], 'label': GENERIC}
    if allow:
        x['allowUnwritten'] = True
    return {who: {'slots': {slot: x}}}


def ask(b, edit):
    """The Outfit editor's check of an edit, as app.outfit_editor_check(soft) answers it: ('refused', code) when its guard or
    Save Garage's check refuses it, else ('ok', []) or ('problems', [codes]); the codes a place with allowUnwritten lets in
    are no problem there, as the page reads them."""
    try:
        app._oe_guard(OE, b, edit)
        r = OE.check(b, edit)
    except savedit.SaveError as e:
        return 'refused', str(e)
    who = next(iter(edit))
    slot, x = next(iter(edit[who]['slots'].items()))
    left = [p for p in r[who][slot] if not (x.get('allowUnwritten') and p in OE.ALLOWED_CODES)]
    return ('problems', left) if left else ('ok', [])


def doctor(b):
    return {p['id']: p.get('n') for p in save_doctor.scan(b)['problems']}


def places(r, nth):
    return {x['slot']: ([[k['id'], k['state']] for k in x['kits']], x['label'], x['flag']) for x in r['characters'][nth]['slots']}


def owned_by(b, who):
    ev = lookcodes._evidence(b, who)
    return ev, ({x & 0xffffffff for x in ev.owned} if ev.inv_ok else set())


# ======================================================================= A. the 29 are offered, marked
print('A. the 29 are colours of their character, marked', flush=True)
for name in BYTES:
    for nth in (0, 1):
        vs, at, normal_n = colours(name, nth), '%s %s' % (name, OE.WHO[nth]), len(NORMAL & set(P29[nth]))
        missing = [h for h in P29[nth] if h not in vs]
        costume = [h for h in P29[nth] if h not in NORMAL and h in vs and vs[h][1].get('allow')
                   and vs[h][1]['why'] in ('unowned_garment', 'unverified_garment')]
        normal = [h for h in P29[nth] if h in NORMAL and h in vs and not vs[h][1].get('allow') and vs[h][1]['why'] in (None, 'unknown_state')]
        check(not missing and len(costume) == len(P29[nth]) - normal_n and len(normal) == normal_n,
              'A %s: all %d are colours of %s: %d costume pieces (allow), %d normal' % (at, len(P29[nth]), OE.WHO[nth], len(costume), len(normal)),
              (missing, [(h, vs[h][1].get('why'), vs[h][1].get('allow')) for h in P29[nth] if h in vs and h not in costume + normal]))

        got = {h: (vs[h][0]['name'], vs[h][1].get('name')) for h in P29[nth] if h in vs and vs[h][1].get('name')}
        check(got == OWN_NAME[nth] and not [h for h, (t, v) in vs.items() if v.get('name') and not v.get('allow')],
              'A %s: %d of the 29 bring their own name, no normal piece does' % (at, len(OWN_NAME[nth])), got)

# ======================================================================= B. each put on, saved, read back
print('B. each of the 29 alone in a free place: checked, written, read back', flush=True)
untested, full, written = [], [], collections.Counter()
for name, b in BYTES.items():
    r0, d0, have = OE.read(b), doctor(b), sgmoney.item_counts(b)
    for nth in (0, 1):
        who, d, vs = OE.WHO[nth], STUDIO[(name, nth)], colours(name, nth)
        o = free_place(b, d, nth)
        if o is None:
            skip('B %s %s' % (name, who), 'no place of the list to write')
            continue
        bad, wrote, costume = [], 0, 0
        owned = owned_by(b, who)[1]
        no_room = items.item_over(have[nth], 1)              # Save Garage's own count: not one thing more
        for h in P29[nth]:
            if h not in vs:
                bad.append((h, 'no colour'))
                continue
            v = vs[h][1]
            kits, allow = [[h, v['state']]], bool(v.get('allow'))
            if v['why'] == 'unknown_state':                  # a normal piece whose way is not tested on this save: as before
                got = ask(b, edit_of(who, o['slot'], kits, False))
                untested.append('%s %s %s' % (name, who, h))
                if h not in NORMAL or not refused_as(got, 'unknown_state'):
                    bad.append((h, 'not tested, but the check says', got))
                continue
            edit = edit_of(who, o['slot'], kits, allow)
            got = ask(b, edit)
            if got != ('ok', []):
                bad.append((h, 'check', got))
                continue
            if allow and not refused_as(ask(b, edit_of(who, o['slot'], kits, False)), v['why']):
                bad.append((h, 'without Allow not refused as', v['why']))
            try:
                out, _log, n, _todo = app._list_and_editor(b, [], edit, None)
            except app.Fail as e:
                if no_room and h in NORMAL and int(h, 16) not in owned and e.code == 'outfit_refused' \
                        and str(e.detail).startswith('Outfit editor (item_limit)'):
                    full.append('%s %s %s' % (name, who, h))  # a normal piece needs room in the wardrobe: as before
                else:
                    bad.append((h, 'write', e.code, e.detail))
                continue
            if no_room and h in NORMAL and int(h, 16) not in owned:
                bad.append((h, 'written, but the wardrobe is full', have[nth]))
                continue
            r1 = OE.read(out)
            want = places(r0, nth)
            want[o['slot']] = (kits, GENERIC, 0)
            same = places(r1, nth) == want and places(r1, 1 - nth) == places(r0, 1 - nth) \
                and [c['current'] for c in r1['characters']] == [c['current'] for c in r0['characters']]
            shown = next(x for x in B.studio(out, nth)['outfits'] if x['slot'] == o['slot'])
            new = {k: x for k, x in doctor(out).items() if k not in d0 or (x or 0) > (d0[k] or 0)}
            if n != 1 or not same or shown['kits'] != kits or shown['label'] != GENERIC or new:
                bad.append((h, 'read back', n, same, shown['kits'], new))
                continue
            wrote += 1
            costume += allow
            written[(nth, h)] += 1
        check(not bad, 'B %s %s: %d of the 29 checked, written into %s (%s) and read back, %d of them costume pieces with Allow'
              % (name, who, wrote, o['slot'], 'a free place' if o['empty'] else 'replacing an outfit: the list is full', costume), bad[:4])
print('B: normal ones of the 29 whose way of wearing is not tested on a save (refused for it, as any normal piece): %d %s'
      % (len(untested), untested), flush=True)
print('B: normal ones of the 29 refused because the wardrobe is full on a save (Save Garage\'s item cap, as any normal piece): %d %s'
      % (len(full), full), flush=True)
least = {(OE.WHO[n], h): written[(n, h)] for n in (0, 1) for h in P29[n]}
check(min(least.values()) >= 8, 'B: each of the 29 was written and read back on at least 8 saves (the fewest: %d of %d)' % (min(least.values()), len(BYTES)),
      {k: x for k, x in least.items() if x < 8})

# ======================================================================= C. never offered: the other's, owner-only, other body
print('C. the other character\'s pieces, owner-only pieces and the piercings of Jason\'s model stay out', flush=True)
only_n = collections.Counter()
for name, b in BYTES.items():
    for nth in (0, 1):
        who, d, vs = OE.WHO[nth], STUDIO[(name, nth)], colours(name, nth)
        o = free_place(b, d, nth)
        if o is None:
            continue
        ev, owned = owned_by(b, who)
        theirs = [h for h in P29[1 - nth] if h not in NORMAL]
        offered = [h for h in theirs if h in vs]
        let = [(h, ask(b, edit_of(who, o['slot'], [[h, '44e21c90']], True))) for h in theirs]
        check(not offered and all(refused_as(g, 'not_compatible') for _, g in let),
              'C %s %s: none of the other character\'s %d costume pieces is offered; with Allow each is refused (not_compatible)' % (name, who, len(theirs)),
              (offered, [x for x in let if not refused_as(x[1], 'not_compatible')]))
        only = sorted(h for h in B.static(nth)['only'] if h in vs and int(h, 16) not in owned)
        let = [(h, ask(b, edit_of(who, o['slot'], [[h, vs[h][1]['state']]], True))) for h in only]
        only_n[who] += len(only)
        check(not [h for h in only if vs[h][1].get('allow')] and all(g == ('refused', 'hides_outfit') for _, g in let),
              'C %s %s: the %d pieces only an owner can wear that %s does not own: none with allow, each refused with Allow (hides_outfit)'
              % (name, who, len(only), who),
              [(h, vs[h][1].get('why'), vs[h][1].get('allow'), g) for h, g in let if g != ('refused', 'hides_outfit') or vs[h][1].get('allow')][:4])
        if nth == 0:
            seen = {h for h in PIERCINGS if int(h, 16) in ev.states or int(h, 16) in ev.story_states}
            let = [(h, ask(b, edit_of(who, o['slot'], [[h, '44e21c90']], True))) for h in PIERCINGS if h not in seen]
            check(not [h for h in PIERCINGS if h in vs and h not in seen] and all(g[1] in ('not_compatible', ['not_compatible']) for _, g in let),
                  'C %s lucia: the 9 piercings of Jason\'s model are no colour of hers (the game put %d on her); with Allow refused' % (name, len(seen)),
                  ([h for h in PIERCINGS if h in vs], [x for x in let if x[1][1] not in ('not_compatible', ['not_compatible'])]))
# a save that holds such a piece on her already: the game, or another editor, put it there
name = next(k for k in BYTES if k.endswith('save09.dat'))
o, P = free_place(BYTES[name], STUDIO[(name, 0)], 0), PIERCINGS[0]
held, _log = OE.apply(BYTES[name], edit_of('lucia', o['slot'], [[P, '44e21c90']], True))        # past our own check, in memory
v = {v['id']: v for t in B.studio(held, 0)['tiles'] for v in t['v']}
two = next(x['slot'] for x in STUDIO[(name, 0)]['outfits'] if x['listed'] and not x['lock'] and x['slot'] != o['slot'])
got = [ask(held, edit_of('lucia', s, [[P, '44e21c90']], True)) for s in (o['slot'], two)]
check(P in v and not [h for h in PIERCINGS[1:] if h in v] and got == [('ok', [])] * 2,
      'C %s lucia: a piercing of Jason\'s model that a place of hers holds already stays offered and passes our check; the other 8 stay out' % name,
      (v.get(P), got))
check(min(only_n['lucia'], only_n['jason']) >= 10, 'C: owner-only pieces the characters do not own, on all saves: %s' % dict(only_n))

# ======================================================================= D. the rule: allow = the Outfit editor lets it in
print('D. every allow colour passes the Outfit editor\'s own check with Allow; one with hides_outfit is refused for it', flush=True)
rnd = random.Random(1213)
checked = 0
for name, b in BYTES.items():
    for nth in (0, 1):
        who, d, vs = OE.WHO[nth], STUDIO[(name, nth)], colours(name, nth)
        o = free_place(b, d, nth)
        if o is None:
            continue
        held = {k[0] for k in o['kits']}
        allow = sorted(h for h, (t, v) in vs.items() if v.get('allow') and h not in held)
        pick = allow if name in FULL_D else rnd.sample(allow, min(40, len(allow)))
        bad = [(h, g) for h in pick for g in [ask(b, edit_of(who, o['slot'], [[h, vs[h][1]['state']]], True))] if g != ('ok', [])]
        checked += len(pick)
        check(allow and not bad, 'D %s %s: %d allow colours, %d of them alone with Allow: the Outfit editor lets each in'
              % (name, who, len(allow), len(pick)), bad[:5])
        hid = sorted(h for h, (t, v) in vs.items() if v['why'] == 'hides_outfit' and h not in held)
        let = [(h, ask(b, edit_of(who, o['slot'], [[h, vs[h][1]['state']]], True))) for h in hid]
        bad = [x for x in let if x[1] not in (('refused', 'hides_outfit'), ('problems', ['hides_outfit']))]
        check(not bad, 'D %s %s: the %d colours shown with hides_outfit are refused for it with Allow too' % (name, who, len(hid)), bad[:4])
check(checked >= 2000, 'D: %d allow colours checked one by one' % checked)


# ======================================================================= E. normal pieces as before: main's engine
def pinned_engine(pin):
    """The engine folder of commit `pin`, taken with git archive into a new temp folder that goes when the test ends (but
    for the pictures of engine/rims, 63 MB): (folder, None), or (None, why) without git or that commit. Never the live
    main checkout: another session may be changing it."""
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
    tmp = tempfile.mkdtemp(prefix='test_studio_costume_')
    atexit.register(shutil.rmtree, tmp, True)
    with tarfile.open(fileobj=io.BytesIO(p.stdout)) as t:
        t.extractall(tmp, filter='data')
    return os.path.join(tmp, 'engine'), None


MAIN_RUN = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import outfit_builder as B
job = json.loads(sys.stdin.read())
out = {'file': B.__file__, 'studio': {}}
for name, path in job:
    b = open(path, 'rb').read()
    out['studio'][name] = [B.studio(b, n) for n in (0, 1)]
print(json.dumps(out))
'''


def no_pics(d):
    """An answer as JSON has it, without its pictures (main's copy has none): 'pic' of tiles, colours, pieces and models."""
    d = json.loads(json.dumps(d))
    for t in d.get('tiles') or []:
        t.pop('pic', None)
        for v in t['v']:
            v.pop('pic', None)
    for p in (d.get('pieces') or {}).values():
        p.pop('pic', None)
    for m in d.get('models') or []:
        m.pop('pic', None)
        for v in m.get('v') or []:
            v.pop('pic', None)
    return d


print('E. normal pieces as before: main\'s engine (commit %s)' % PIN, flush=True)
main_engine, why_not = pinned_engine(PIN)
if main_engine is None:
    skip('E: main\'s engine, commit %s' % PIN, why_not)
else:
    p = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-B', '-c', MAIN_RUN, main_engine], input=json.dumps(list(PATHS.items())),
                       capture_output=True, text=True, encoding='utf-8', timeout=1800, cwd=main_engine)
    try:
        THEIRS = json.loads(p.stdout)
    except ValueError:
        THEIRS = None
    if check(THEIRS is not None and os.path.dirname(os.path.abspath(THEIRS['file'])) == os.path.abspath(main_engine),
             'E: main\'s engine (commit %s) answered from its own folder' % PIN, (p.returncode, p.stderr[-800:])):
        changed = collections.Counter()
        for name in BYTES:
            for nth in (0, 1):
                at, mine, main = '%s %s' % (name, OE.WHO[nth]), no_pics(STUDIO[(name, nth)]), no_pics(THEIRS['studio'][name][nth])
                vm = {v['id']: (t['k'], v) for t in main['tiles'] for v in t['v']}
                vo = {v['id']: (t['k'], v) for t in mine['tiles'] for v in t['v']}
                S = B.static(nth)
                bad, gone, hides = [], set(), []
                for h, (k, v) in vm.items():
                    if h not in vo:
                        (gone.add(h) if v.get('allow') and h in S['other'] else bad.append((h, 'gone')))
                        continue
                    k2, v2 = vo[h]
                    if v2.get('name') and v2.get('allow') and v2['name'] == S['names'].get(h):     # new: a costume colour's own name
                        v2 = {x: y for x, y in v2.items() if x != 'name'}
                    if v2 == v and k2 == k:
                        continue
                    if k2 == k and v.get('allow') and not v2.get('allow') and v2['why'] == 'hides_outfit' and h in S['only'] \
                            and {x: y for x, y in v2.items() if x != 'why'} == {x: y for x, y in v.items() if x not in ('allow', 'why')}:
                        hides.append(h)
                        continue
                    bad.append((h, v, v2))
                bad += [(h, 'new') for h in vo if h not in vm]
                # the tiles: the same keys, names, categories and slots, but one whose colours all went
                tm = {t['k']: {x: y for x, y in t.items() if x != 'v'} for t in main['tiles'] if any(v['id'] not in gone for v in t['v'])}
                to = {t['k']: {x: y for x, y in t.items() if x != 'v'} for t in mine['tiles']}
                # what follows from a colour gone: its ways, an unnamed way only it had, a piece an outfit holds listed under pieces
                ways = {h: w for h, w in main['ways'].items() if h not in gone}
                used = {x for w in mine['ways'].values() for x in w}
                lost = {x for h in gone for x in main['ways'].get(h, ())} - used
                states = [s for s in main['states'] if not (s['name'] is None and s['id'] in lost)]
                pieces_ok = set(mine['pieces']) - set(main['pieces']) <= gone and all(mine['pieces'][h] == x for h, x in main['pieces'].items())
                tips = {k: [h for h in xs if h not in gone or h in mine['pieces']] for k, xs in main['tips'].items()}
                rest = [k for k in main if k not in ('tiles', 'ways', 'states', 'pieces', 'tips') and main[k] != mine.get(k)]
                ok = not bad and tm == to and ways == mine['ways'] and states == mine['states'] and pieces_ok and tips == mine['tips'] \
                    and not rest and set(mine) == set(main)
                changed['other body, gone'] += len(gone)
                changed['owner-only, hides_outfit'] += len(hides)
                check(ok, 'E %s: as main\'s engine, but %d colours of the other body gone and %d owner-only ones shown with hides_outfit'
                      % (at, len(gone), len(hides)),
                      (bad[:4], tm == to, ways == mine['ways'], states == mine['states'], pieces_ok, tips == mine['tips'], rest))
        check(changed['other body, gone'] >= 9 and changed['owner-only, hides_outfit'] >= 1,
              'E: the colours the new rule changed, on all saves: %s' % dict(changed))

print('%d passed, %d failed, %d skipped' % (len(PASSED), len(FAILED), len(SKIPPED)))
sys.exit(1 if FAILED else 0)

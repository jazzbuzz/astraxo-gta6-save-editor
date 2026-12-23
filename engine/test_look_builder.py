# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2.0.1 Look builder (Trial; ui/look-builder.js). The page writes nothing itself: "Put this look in my save" hands the hair to
the Hair editor's basket (Prepare's 'barber': Save Garage's Barber by NotHGM), the clothes to ONE free outfit place (Prepare's
'outfitEditor', after the Outfit editor's own check) and a face, alien or monster to Characters (Prepare's characters change).
This test builds looks the way the page does and writes them in Prepare's order, on real saves of this PC:

  A. per save (about 20, newest first) and per character: clothes from /api/outfit_studio (outfit_builder.studio) as the page
     offers them (a colour that can be saved, one piece per wardrobe place, no pair the game never wears, nothing 18+), into the
     first free listed place; hair (and Jason's beard) with a colour from the Barber's offer, ones with a 3D model, not worn now.
     The check passes; Prepare's order writes it (_list_and_editor, then _barber_apply); read back: the place holds exactly the
     look, the Barber reads the picks as worn; the same Prepare again changes nothing new; the save still reads everywhere
     (money.scan, the Barber, Characters, Parts from other characters, the Fitting room) with the same sections.
  B. on a few saves: a face (Characters) for Lucia with the clothes in the same Prepare, and Jason's hair beside it: the face is
     on, the clothes are in their place, Jason's hair is his pick; 2.2.0: a hairstyle for Lucia goes on with her new face too.
Runs only where the editor's own downloads are in this home folder (the maintainer's PC). Never contacts a PS5."""
import glob, os, random, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app, money, characters, look_parts, outfit_builder

ok = bad = 0
def check(c, what, detail=''):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', what, str(detail)[:300])

WHO = ('lucia', 'jason')
GENERIC = 'cbe62f7c'
ADULT = re.compile(r'\b(nud(e|ist)|naked|g-?string|thong|lingerie|strip(per|tease)|pasties|topless|bra|bikini|underwear|briefs|panties|boxers)\b', re.I)   # look-builder.js ADULT
HEX8 = re.compile(r'[0-9a-f]{8}$')
BB, FE = app._barber_mod()
OE, SE = app._oe()
from sgx import featurelib as fl

def can(v):
    return HEX8.match(str(v.get('id', ''))) and HEX8.match(str(v.get('state', ''))) and not v.get('why')

def page_cat(t):   # ui/outfit-catalog.js place(): the page's category of a tile
    cat, sub = t.get('cat') or 'other', t.get('sub') or 'more'
    if cat == 'tops' and sub in ('jackets', 'gilets'): return 'jackets'
    if cat == 'hats' and sub == 'masks': return 'masks'
    if cat == 'other': return 'gloves' if sub == 'gloves' else 'gear'
    return cat

def clothes(d, rnd):
    """The page's wearOn for a top, bottoms, shoes and maybe a hat: [[id, state]] (the Fitting room's own rules)."""
    never = [(x.get('a'), x.get('b')) for x in ((d.get('fit') or {}).get('never') or []) if isinstance(x, dict)]
    clash = lambda a, b: a and b and ((a, b) in never or (b, a) in never)
    out, slots = [], []
    for part in ('tops', 'bottoms', 'shoes', 'hats'):
        tiles = [t for t in d.get('tiles') or [] if page_cat(t) == part and not t.get('npc') and not ADULT.search(t.get('name') or '') and any(can(v) for v in t['v'])]
        if not tiles or (part == 'hats' and rnd.random() < 0.4):
            continue
        t = rnd.choice(tiles); v = rnd.choice([v for v in t['v'] if can(v)]); s = t.get('slot')
        if s and (s in slots or any(clash(s, y) for y in slots)):
            continue
        out.append([v['id'], v['state']]); slots.append(s)
    return out

def free_place(b, n):
    """The page's place when the Outfits list can't be read: the first listed place, not worn, that holds nothing."""
    st = outfit_builder.studio(b, n)
    outs, worn = st.get('outfits') or [], (st.get('now') or {}).get('slot')
    # the game lists 10 outfits: one more is not written (app._oe_ten, list_full); the Outfits page's free place counts the same
    # (outfits.js spots: room), Save Garage's count of a place that holds an outfit (outfit-studio.js busy)
    busy = lambda o: bool(o.get('kits')) or o.get('label') == GENERIC or (o.get('label') == '00000000' and bool(o.get('flag')))
    if sum(1 for o in outs if busy(o)) >= sum(1 for o in outs if o.get('listed') is not False):
        return None
    for o in outs:
        if o.get('listed') is not False and not o.get('lock') and not o.get('worn') and o.get('slot') != worn and HEX8.match(str(o.get('slot', ''))) and not busy(o):
            return o['slot']
    return None

def hair_pick(b, n, rnd):
    cur = {c['key']: c for c in BB.read(b)['characters']}[WHO[n]]
    if cur.get('problem'):
        return None
    now = {k: (v or {}).get('id') for k, v in (cur.get('current') or {}).items()}
    pick = {}
    for kind, tone in (('style', 'colour'), ('beard', 'beardColour')):
        lst = [o for o in BB.OFFER[WHO[n]].get(kind, []) if o.get('model') and o['id'] != now.get(kind) and o.get('source') == 'barber' and not ADULT.search(o.get('name') or '')]
        if not lst:
            continue
        pick[kind] = rnd.choice(lst)['id']
        tones = [o for o in BB.OFFER[WHO[n]].get(tone, []) if o['id'] != now.get(tone)]
        if tones:
            pick[tone] = rnd.choice(tones)['id']
    return pick or None

def worn_as(who, kind, oid):
    """The ids the Barber reads back for a pick: a bought beard or beard colour reads as the piece the game wears for it
    (barber_shop.py: Heavy Growth 195a26f5 wears eac6dd23; the offer's 'wears', 'rowItem' and 'pieces')."""
    o = next((x for x in BB.OFFER[who].get(kind, []) if x['id'] == oid), {})
    return {oid, o.get('wears'), o.get('rowItem'), *(o.get('pieces') or [])} - {None}

def reads_everywhere(new, name):
    """The save still reads in the editor's other parts (they would fail the page's load)."""
    try:
        money.scan(new); BB.read(new); characters.read(new); look_parts.read(new)
        for n in (0, 1): outfit_builder.studio(new, n)
        return True
    except Exception as e:                       # any reader failing is a broken save for the page
        print('  reader failed on %s: %r' % (name, e))
        return False

saves = sorted(glob.glob(os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'consoles', '*', 'sessions', '*', 'dec', 'sdimg_SAVEDATASARC*', 'SARC*')), key=os.path.getmtime, reverse=True)
seen, picked = set(), []
for f in saves:
    b = open(f, 'rb').read()
    if b in seen:
        continue
    seen.add(b)
    try:
        if any(c.get('problem') for c in BB.read(b)['characters']):
            continue
    except Exception:
        continue
    picked.append(f)
    if len(picked) >= 20:
        break
print('saves:', len(picked))
rnd = random.Random(2012)
t0 = time.time(); wrote = refused = full = 0
for f in picked:
    name = '%s/%s' % (f.split(os.sep)[-4][-6:], os.path.basename(f))
    b = open(f, 'rb').read()
    oe, barber, want = {}, {}, {}
    for n in (0, 1):
        d = outfit_builder.studio(b, n)
        kits = clothes(d, rnd)
        at = free_place(b, n)
        if at is None:
            full += 1
        elif kits:
            one = {WHO[n]: {'slots': {at: {'kits': kits, 'label': GENERIC}}}}
            try:
                app._oe_guard(OE, b, one); app._oe_room(OE, b, one)
                probs = (OE.check(b, one).get(WHO[n]) or {}).get(at)
            except SE as e:
                probs = [str(e)]
            if probs:                            # the page says why and puts nothing in
                refused += 1
            else:
                oe.update(one); want[n] = (at, kits)
        h = hair_pick(b, n, rnd)
        if h:
            barber[WHO[n]] = h
    if not oe and not barber:
        continue
    # Prepare's order: the list's changes (none here), the Outfit editor's places, then the hair
    data, plog, oe_n, _ = app._list_and_editor(b, [], oe or None, None)
    new, bb_n = app._barber_apply(data, barber or None, b)
    wrote += 1
    places = sum(len(w['slots']) for w in oe.values())
    check(new != b and oe_n == places and (bb_n > 0 or not barber), '%s: the look is written (%d outfit place(s), %d hair piece(s))' % (name, oe_n, bb_n))
    for n, (at, kits) in want.items():
        st = outfit_builder.studio(new, n)
        o = next((x for x in st.get('outfits') or [] if x.get('slot') == at), None)
        check(o is not None and sorted(map(tuple, o.get('kits') or [])) == sorted(map(tuple, kits)), '%s: %s: the outfit place %s holds exactly the look' % (name, WHO[n], at), (o or {}).get('kits'))
    after = {c['key']: {k: (v or {}).get('id') for k, v in (c.get('current') or {}).items()} for c in BB.read(new)['characters']}
    for who, pick in barber.items():
        check(all(after[who].get(k) in worn_as(who, k, v) for k, v in pick.items()), '%s: %s: the Barber reads the picks as worn' % (name, who), (pick, after[who]))
    s0, s1 = fl.Save(b), fl.Save(new)
    check(len(s0.secs) == len(s1.secs), '%s: the same sections' % name)
    check(reads_everywhere(new, name), '%s: the save still reads everywhere (list, hair, characters, parts, outfits)' % name)
    again, _, oe_n2, _ = app._list_and_editor(new, [], oe or None, None)
    again, bb_n2 = app._barber_apply(again, barber or None, new)
    check(bb_n2 == 0 and all(sorted(map(tuple, (next((x for x in outfit_builder.studio(again, n).get('outfits') or [] if x.get('slot') == at), {}) or {}).get('kits') or [])) == sorted(map(tuple, kits)) for n, (at, kits) in want.items()),
          '%s: the same Prepare again: the hair is worn already, the place holds the same look' % name)

# B. a face with the clothes in the same Prepare (Characters first, as Prepare's changes), Jason's hair beside it
L = [l for l in characters.looks() if l.get('inv') == 0 and l.get('seen') and not ADULT.search(l.get('name') or '')]
faces = 0
for f in picked[:12]:
    name = os.path.basename(f)
    b = open(f, 'rb').read()
    if not L:
        break
    if any(r.get('inv') == 0 and r.get('now') not in (None, 'own') for r in characters.read(b)):
        continue
    look = L[faces % len(L)]
    d = outfit_builder.studio(b, 0); kits = clothes(d, rnd); at = free_place(b, 0)
    oe = {'lucia': {'slots': {at: {'kits': kits, 'label': GENERIC}}}} if at and kits else None
    if oe:
        try:
            app._oe_guard(OE, b, oe); app._oe_room(OE, b, oe)
            if (OE.check(b, oe).get('lucia') or {}).get(at): oe = None
        except SE:
            oe = None
    on, _ = characters.apply(b, [{'inv': 0, 'look': look['id'], 'clothes': False}])   # Prepare's changes first (the characters change),
    data = app._oe_apply(on, oe, b)[0] if oe else on                                   # then the Outfit editor's place
    jh = hair_pick(data, 1, rnd)
    new, n = app._barber_apply(data, {'jason': jh} if jh else None, b)
    r = {x['inv']: x for x in characters.read(new)}
    check(r[0].get('now') == look['id'], '%s: the face of %s is on' % (name, look.get('name')), r[0].get('now'))
    if oe:
        o = next((x for x in outfit_builder.studio(new, 0).get('outfits') or [] if x.get('slot') == at), None)
        check(o is not None and sorted(map(tuple, o.get('kits') or [])) == sorted(map(tuple, kits)), '%s: with the face, the clothes are in their place' % name)
    if jh:
        aj = {c['key']: {k: (v or {}).get('id') for k, v in (c.get('current') or {}).items()} for c in BB.read(new)['characters']}['jason']
        check(all(aj.get(k) in worn_as('jason', k, v) for k, v in jh.items()), '%s: Jason’s hair beside Lucia’s face' % name, (jh, aj))
    # 2.2.0 (a player: "whenever I add hair from other npcs it removes my character swap"): a hairstyle goes on together with the new
    # face (until 2.1.25 refused); the face stays, and it is the same save as the hairstyle in a Prepare of its own after the face's
    pick = next(o['id'] for o in BB.OFFER['lucia']['style'] if o.get('source') == 'barber' and o.get('model'))
    e = both = later = None
    try:
        both, later = app._barber_apply(new, {'lucia': {'style': pick}}, b)[0], app._barber_apply(new, {'lucia': {'style': pick}}, new)[0]
    except app.Fail as x:
        e = x
    al = {c['key']: {k: (v or {}).get('id') for k, v in (c.get('current') or {}).items()} for c in BB.read(both)['characters']}['lucia'] if both else {}
    check(e is None and both == later and {x['inv']: x for x in characters.read(both)}[0].get('now') == look['id'] and al.get('style') in worn_as('lucia', 'style', pick),
          '%s: a hairstyle goes on in the same Prepare as the face of %s, which stays on' % (name, look.get('name')), (e and (e.code, e.detail), both == later, al.get('style')))
    check(reads_everywhere(new, name), '%s: with a face, the save still reads everywhere' % name)
    faces += 1

# C. the parts of other characters (2.0.1 v2: ui/look-parts.js's set, Prepare's 'parts') beside the barber and a costume piece:
#    Lucia another character's hair, Jason a tattoo set and a barber beard, an outfit with a piece only others wear (allowUnwritten);
#    Prepare's order (the editor's places, the hair, the parts); the engine's own refusal the page never sends: a part hair with
#    barber hair of the same character; 2.2.0: parts together with a new face of that character go on (until 2.1.25 refused)
LPO = look_parts.offer()
lp_hair = [e for e in LPO['lucia'] if e['kind'] == 'hair' and not ADULT.search(' '.join(e.get('names') or []))]
lp_ink = [e for e in LPO['jason'] if e['kind'] == 'tattoos']
# (2026-12-23: the newest ten saves WITHOUT another look on, out of all of them. Nine of the ten newest saves of this PC had a person on, so
# parts were tried on one save only)
plain, seen = [], set()
for f in saves:
    b = open(f, 'rb').read()
    if b in seen:
        continue
    seen.add(b)
    try:
        if not any(c.get('problem') for c in BB.read(b)['characters']) and all(r.get('now') in (None, 'own') for r in characters.read(b)):
            plain.append(f)
    except Exception:
        continue
    if len(plain) >= 10:
        break
parts_done = 0
for f in plain:
    name = 'C ' + os.path.basename(f)
    b = open(f, 'rb').read()
    try:
        now = {r['inv']: r for r in characters.read(b)}
    except Exception:
        continue
    if any(now.get(i, {}).get('now') not in (None, 'own') for i in (0, 1)):
        continue                                     # a save with another look on: parts wait for it (the page's own rule)
    eh, ei = rnd.choice(lp_hair), rnd.choice(lp_ink)
    parts = {'lucia': {'on': [{'id': eh['id'], 'colour': 'its'}]}, 'jason': {'on': [{'id': ei['id']}]}}
    jh = hair_pick(b, 1, rnd)
    barber = {'jason': {k: v for k, v in (jh or {}).items() if k in ('beard', 'beardColour')}} if jh and 'beard' in jh else None
    oe = None
    d = outfit_builder.studio(b, 1)
    cos = [t for t in d.get('tiles') or [] if t.get('npc') and any(v.get('allow') and can(dict(v, why=None)) for v in t['v']) and not ADULT.search(t.get('name') or '')]
    at = free_place(b, 1)
    if cos and at:
        t = rnd.choice(cos); v = next(v for v in t['v'] if v.get('allow'))
        kits = clothes(d, rnd) + [[v['id'], v['state']]]
        kits = list({k[0]: k for k in kits}.values())
        oe = {'jason': {'slots': {at: {'kits': kits, 'label': GENERIC, 'allowUnwritten': True}}}}
        try:
            app._oe_guard(OE, b, oe); app._oe_room(OE, b, oe)
            probs = [x for x in (OE.check(b, oe).get('jason') or {}).get(at) or [] if x not in ('unwritten_garment', 'untested_state')]
        except SE as e:
            probs = [str(e)]
        if probs:
            oe = None
    try:
        data, _, oe_n, _ = app._list_and_editor(b, [], oe, None)
        data, bb_n = app._barber_apply(data, barber, b)
        new, lp_n, _ = app._parts_apply(data, parts, b, {'account': 'lbtest', 'file': os.path.basename(f)}, barber)
    except app.Fail as e:
        check(False, '%s: hair, parts and a costume piece in one Prepare' % name, '%s %s' % (e.code, e.detail))
        continue
    on = {c['who']: {(x.get('id') if isinstance(x, dict) else x) for x in c.get('on') or []} for c in look_parts.read(new)['characters']}
    check(lp_n >= 2 and eh['id'] in on['lucia'] and ei['id'] in on['jason'], '%s: the parts of other characters are written and read back on (%d)' % (name, lp_n), on)
    if oe:
        o = next((x for x in outfit_builder.studio(new, 1).get('outfits') or [] if x.get('slot') == at), None)
        check(o is not None and sorted(map(tuple, o.get('kits') or [])) == sorted(map(tuple, oe['jason']['slots'][at]['kits'])), '%s: the outfit with a costume piece is in its place' % name)
    if barber:
        aj = {c['key']: {k: (v or {}).get('id') for k, v in (c.get('current') or {}).items()} for c in BB.read(new)['characters']}['jason']
        check(all(aj.get(k) in worn_as('jason', k, v) for k, v in barber['jason'].items()), '%s: Jason’s barber beard beside his tattoo set' % name)
    check(reads_everywhere(new, name), '%s: the save still reads everywhere' % name)
    e1 = e2 = None
    try:
        app._parts_apply(b, {'lucia': {'on': [{'id': eh['id'], 'colour': 'its'}]}}, b, {'account': 'lbtest', 'file': 'x'}, {'lucia': {'style': BB.OFFER['lucia']['style'][0]['id']}})
    except app.Fail as x:
        e1 = x
    try:
        look = next(l for l in characters.looks() if l['inv'] == 0 and l.get('seen'))
        faced = characters.apply(b, [{'inv': 0, 'look': look['id'], 'clothes': False}])[0]
        two = app._parts_apply(faced, {'lucia': {'on': [{'id': eh['id'], 'colour': 'its'}]}}, b, {'account': 'lbtest', 'file': 'x'}, None)[0]
    except app.Fail as x:
        e2 = x
    check(e1 is not None and e1.code == 'parts_refused', '%s: the engine refuses part hair with barber hair (the page never sends them)' % name, e1 and e1.code)
    # 2.2.0: another character's hair goes on together with a new face, and the face stays (until 2.1.25 refused; test_look_parts F)
    check(e2 is None and look_parts.looks(two)['lucia'] == look['id'] and any((x.get('id') if isinstance(x, dict) else x) == eh['id']
          for c in look_parts.read(two)['characters'] if c['who'] == 'lucia' for x in c.get('on') or []),
          "%s: another character's hair goes on together with the face of %s, which stays on" % (name, look.get('name')), e2 and (e2.code, e2.detail))
    parts_done += 1
check(parts_done >= 5, 'C: parts tried on at least 5 saves', parts_done)
print('looks written: %d saves, %d outfits refused by the check (the page says why), %d characters with no free place; faces: %d; parts: %d; %.0f s' % (wrote, refused, full, faces, parts_done, time.time() - t0))
print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad or wrote < 10 else 0)

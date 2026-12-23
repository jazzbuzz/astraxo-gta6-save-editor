# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""An NPC by its hash code (2.2.0, Trial; display only: nothing here reads or writes a save). A player asked for "an option to type hash
codes for npc"; the owner, 2026-12-22: "he will put the hash and it will detect the NPC, or it will let him load it".

THE CODES OF AN NPC. The game knows an NPC's model by numbers made from its name (cs_dook, s_f_x_pg_tattooparlour_casual_mixed_low_00):
  h8    8 digits: Jenkins' one-at-a-time hash of the name (joaat), what mod menus show as 0x0036FEBB
  h16   16 digits: the first half of MurmurHash3 x64-128 of the name, what players call the NPC's key: 0xF3A25086EBB63A46
Both were checked against a real pair players shared (that tattoo artist), and h8 against the numbers the ped_ looks of our tables carry.

read(text, who, n) -> None when the text holds no code (then it is a name: npc_find), else
  {'kind': 'npc'     an NPC's own code or model name, alone or in a mod menu's line (npc.22=<model>|look:125,...)
           'face'    the code of a face (head piece): who has that face
           'piece'   the code of their hair, eyes, a body part or a piece of clothing: who wears it
           'list'    several pieces of one person: the one they are the most of ('share' 0..1; 'noface': no face among them, only what they wear)
           'player'  Lucia's or Jason's own code
           'known'   an NPC of the game whose face no list has yet: it can't go on Lucia or Jason; 'rows': others of the same kind of crowd
           'left'    an NPC this tool leaves out
           'none'    the form of a code, but no list knows it
   'code': as typed, 'h8', 'h16', 'model' (their own codes, None when not known), 'name': the name in the game's lists or None,
   'same': the person of 'rows' has the same face under another name, 'total', 'rows': [npc_find's rows]}
codes(who, sg) -> {'h8', 'h16', 'model'} of one look, for its card.
"""
import re
import struct
import threading

import characters as C
import npc_find as F
import npc_card as K

try:
    import npc_codes_data as D
except ImportError:                                      # pragma: no cover - always in a build
    D = None

CL = C.CL
MAX_TEXT = 64000                                         # a whole mod menu file (npc_ids.MAX_PASTE)
M32, M64 = 0xffffffff, 0xffffffffffffffff
_HEX = re.compile(r'(?<![0-9A-Za-z_])(?:0[xX]([0-9a-fA-F]{1,16})|([0-9a-fA-F]{16}|[0-9a-fA-F]{8}))(?![0-9A-Za-z_])')
_DEC = re.compile(r'(?<![0-9A-Za-z_.])(-\d{4,20}|\d{6,20})(?![0-9A-Za-z_])')     # (only one that is somebody's counts)
_NAME = re.compile(r'(?<![0-9A-Za-z_])((?:cs|csb|css|ig|hc|mp|player|ped|npc|[a-z]_[a-z])_[a-z0-9_]{2,60})(?![0-9A-Za-z_])')
_NUM = re.compile(r'(?:0x|npc_|ped_)([0-9a-f]{8}|[0-9a-f]{16})(?:_(?:hair|face)\d+)?')
_CROWD = re.compile(r'[a-z]_([mf])_[a-z]_[a-z]{2}_([a-z0-9]+?)(?:_([a-z]+))?(?:_[a-z]+)*_\d\d')
PLAYER = {'player_story000_00': 'Lucia', 'player_story000_01': 'Jason'}
_IX = {}
_IX_LOCK = threading.Lock()   # 2026-12-23: built once, also from the background (warm); a search meanwhile waits for that build


def joaat_part(h, s):
    for c in s.lower().encode():
        h = (h + c) & M32
        h = (h + (h << 10)) & M32
        h ^= h >> 6
    return h


def joaat_end(h):
    h = (h + (h << 3)) & M32
    h ^= h >> 11
    return (h + (h << 15)) & M32


def joaat(s):
    """The game's 32-bit number of a name."""
    return joaat_end(joaat_part(0, s))


def murmur(s):
    """The game's 64-bit number of a name: the first half of MurmurHash3 x64-128 (Austin Appleby, public domain), seed 0."""
    d = s.lower().encode()
    rot = lambda x, r: ((x << r) | (x >> (64 - r))) & M64

    def mix(k):
        k ^= k >> 33
        k = k * 0xff51afd7ed558ccd & M64
        k ^= k >> 33
        k = k * 0xc4ceb9fe1a85ec53 & M64
        return k ^ k >> 33
    c1, c2, h1, h2, n = 0x87c37b91114253d5, 0x4cf5ad432745937f, 0, 0, len(d) // 16
    for i in range(n):
        k1, k2 = struct.unpack_from('<QQ', d, i * 16)
        h1 ^= rot(k1 * c1 & M64, 31) * c2 & M64
        h1 = ((rot(h1, 27) + h2) * 5 + 0x52dce729) & M64
        h2 ^= rot(k2 * c2 & M64, 33) * c1 & M64
        h2 = ((rot(h2, 31) + h1) * 5 + 0x38495ab5) & M64
    t = d[n * 16:]
    if len(t) > 8:
        h2 ^= rot(int.from_bytes(t[8:], 'little') * c2 & M64, 33) * c1 & M64
    if t:
        h1 ^= rot(int.from_bytes(t[:8], 'little') * c1 & M64, 31) * c2 & M64
    h1, h2 = h1 ^ len(d), h2 ^ len(d)
    h1 = (h1 + h2) & M64
    h2 = (h2 + h1) & M64
    return (mix(h1) + mix(h2)) & M64


def number(model):
    """The number a table holds in the place of a model's name ('0x0036febb', 'npc_d692374c', 'ped_...'), or None for a name."""
    m = _NUM.fullmatch((model or '').lower())
    return int(m.group(1), 16) if m else None


def _index():
    """{'at': {number (h8 or h16): entry}, 'name': {model name: entry}, 'kit': {piece: [rows]}, 'head': {piece: [rows]}} once built. An entry:
    {'h8', 'h16', 'model', 'name' (the table's), 'rows', 'same', 'left'}."""
    if 'row' in _IX:                                     # 'row' is the last name the build puts in: the whole index is there
        return _IX
    with _IX_LOCK:
        if 'row' not in _IX:
            _build_index()
    return _IX


def warm():
    """Builds the index in the background (2026-12-23): npc_find starts it once its list is built, so the first code typed into a search
    does not wait about 0.08 s for it (engine/test_npc_find.py B3: every search under 0.1 s)."""
    if 'row' not in _IX:
        threading.Thread(target=_index, name='npc-code-index', daemon=True).start()


def _build_index():
    named = {joaat(n): n for n in (D.MODELS if D else ())}
    rows = {(r['who'], r['id']): r for r in F.everyone() if r.get('look')}
    heads, kit, head = {}, {}, {}
    for (who, sg), r in rows.items():
        p = CL.PRESETS[(who, sg)]
        for h in C._heads_of(who, p):
            heads.setdefault((who, h), r)
            head.setdefault(h, []).append(r)
        for g in ('face', 'hair', 'body', 'outfit'):
            for k, _ in p.get(g) or ():
                x = kit.setdefault(k, [])
                if r not in x[-1:]:
                    x.append(r)
    at, name = {}, {}
    for (who, sg), p in CL.PRESETS.items():
        num = number(p['model'])
        model = p['model'] if num is None else named.get(num)
        if model in PLAYER:
            continue
        key = joaat(model) if model else num
        e = at.get(key)
        if e is None:
            e = {'h8': '%08x' % key if key <= M32 else None, 'h16': '%016x' % (murmur(model) if model else num) if model or key > M32 else None,
                 'model': model, 'name': None, 'rows': [], 'same': False, 'left': False}
            at[key] = e
        r, table = rows.get((who, sg)), K._clean(p.get('name')) or None
        if r:
            if r not in e['rows']:
                e['rows'].append(r)
            e['name'] = e['name'] or table
        elif C._NOT.search(p.get('name') or ''):
            e['left'] = True
        else:                                            # another hairstyle, or another NPC with a face we have
            e['name'] = e['name'] or (table.split(',')[0] if table else None)
            r = next((heads[(who, h)] for h in C._heads_of(who, p) if (who, h) in heads), None)
            if r and not e['rows']:
                e['rows'].append(r)
                e['same'] = True
    for e in list(at.values()):
        if e['h16']:
            at.setdefault(int(e['h16'], 16), e)
        if e['model']:
            name[e['model']] = e
    # models no table has a face for: a name of the wearers' index leads to that person (a face of ours, or only their clothes), the kind of
    # a crowd model to others of the same kind
    people, crowd = {}, {}
    for x, r in F._ALL['names'].items():
        people.setdefault(F.fold(x).replace(' ', ''), r)
        crowd.setdefault((F._sex(x), F._type(x)), r)
    for n in D.ALONE if D else ():
        if joaat(n) not in at:
            r = people.get(re.sub(r'^(?:csb|css|cs)_', '', n).replace('_', '')) if n.startswith('cs') else None
            e = {'h8': '%08x' % joaat(n), 'h16': '%016x' % murmur(n), 'model': n, 'name': None, 'rows': [r] if r else [], 'same': False, 'left': False, 'near': []}
            m = None if r else _CROWD.fullmatch(n)
            for t in ((m.group(2) + (m.group(3) or ''), m.group(2)) if m else ()):
                r = crowd.get(({'m': 'jason', 'f': 'lucia'}[m.group(1)], t))
                if r and r not in e['near']:
                    e['near'].append(r)
            at[joaat(n)] = at[murmur(n)] = name[n] = e
    row = {}                                             # the codes of a card: the model that is this very person's first
    for e in sorted(name.values(), key=lambda e: e['same']):
        for r in e['rows']:
            row.setdefault((r['who'], r['id']), e)
    _IX.update(at=at, name=name, kit=kit, head=head, row=row)


def codes(who, sg):
    """The codes of one look's NPC: {'h8', 'h16', 'model'} (module text)."""
    X, p = _index(), CL.PRESETS.get((who, sg))
    num = number(p['model']) if p else None
    e = X['at'].get(joaat(p['model']) if num is None else num) if p else X['row'].get((who, sg))
    return {k: e[k] if e else None for k in ('h8', 'h16', 'model')}


def _wearers(kit):
    """Everybody who wears a piece: the rows of our looks, then those the wearers' index names."""
    rows = list(_index()['kit'].get(kit) or ())
    names = F._ALL['names']
    for i in (F.ND.PIECES.get(kit) or ((),) * 5)[4]:
        r = names.get(F.ND.PEOPLE[i])
        if r and r not in rows:
            rows.append(r)
    order = {id(r): i for i, r in enumerate(F.everyone())}
    return sorted(rows, key=lambda r: order.get(id(r), 9999))


def _answer(kind, code, rows=(), n=F.PAGE, e=None, **more):
    rows = list(rows)
    e = e or {}
    return {'kind': kind, 'code': code[:80], 'h8': e.get('h8'), 'h16': e.get('h16'), 'model': e.get('model'), 'name': e.get('name'),
            'same': bool(e.get('same')), 'total': len(rows), 'rows': [F._out(r) for r in rows[:max(1, n)]], **more}


_LOOK = re.compile(r'\|\s*look\s*:\s*(\d{1,6})', re.I)


def _crowd(ans, code, e, text, kits):
    """2026-12-22 ONE MODEL, MANY PEOPLE (engine/crowd.py): a crowd model has many looks, so its code alone is never one person. With the
    people players exported for the model: 'many' True, 'pick' 'face', 'people' [crowd.row()] and 'name' the model's (not a person's);
    a look number (model|look:N) is exactly that person ('exact' True, 'people' [them], 'rows' only a look of ours that IS them), or
    'lookUnknown'; pieces given beside it are matched as the whole set ('sure' 0..1, 'differs' {'missing', 'extra'})."""
    import crowd
    if ans['kind'] == 'left':
        return ans                                       # a model the page leaves out by its name stays left out: nothing told
    keys = [code] + ['0x' + e[k] for k in ('h8', 'h16') if e and e.get(k)] + ([e['model']] if e and e.get('model') else [])
    folks = next((f for f in (crowd.by_model(k) for k in keys) if f), [])
    if not folks:
        return dict(ans, many=True, pick='face') if len(ans['rows']) > 1 else ans
    m = _LOOK.search(text or '')
    look = int(m.group(1)) if m else None
    x = next((f for f in folks if f['look'] == look), None) if look is not None else None
    out = dict(ans, many=True, pick='face', name=crowd.group(folks[0]), people=[crowd.row(f) for f in folks])
    if look is not None:
        out['look'] = look
        if x is None:
            out.update(lookUnknown=True, total=len(out['rows']) + len(out['people']))
        else:
            rows = [r for r in F.everyone() if x['same'] and r['who'] == x['who'] and r.get('look') == x['same']]
            out.update(many=False, pick=None, exact=True, name=x['name'], people=[crowd.row(x)], rows=[F._out(r) for r in rows], total=len(rows) + 1)
            if kits:
                b = crowd.compare(x['id'], kits)
                out.update(sure=b['share'], differs={'missing': b['missing'], 'extra': b['extra']})
        return out
    if kits:
        b = crowd.best(kits)
        if b:
            f = crowd.get(b['id'])
            out.update(sure=b['share'], differs={'missing': b['missing'], 'extra': b['extra']},
                       people=[crowd.row(f)] + [p for p in out['people'] if p['id'] != f['id']])
            if b['exact']:
                out.update(many=False, pick=None, exact=True, name=f['name'])
    out['total'] = len(out['rows']) + len(out['people'])
    return out


def _npc(code, e, n, kits=(), text=''):
    return _crowd(_npc0(code, e, n, kits), code, e, text, kits)


def _npc0(code, e, n, kits=()):
    rows = e['rows']
    if len(rows) > 1 and kits:                           # a crowd model with several faces, and pieces beside it: the face named, else the most pieces
        want = set(kits)
        mine = lambda r: C._heads_of(r['who'], CL.PRESETS[(r['who'], r['id'])]) if r.get('look') else ()
        rows = [r for r in rows if want & set(mine(r))] or sorted(rows, key=lambda r: -sum(k in want for g in ('face', 'hair', 'body', 'outfit') for k, _ in CL.PRESETS[(r['who'], r['id'])].get(g) or ()) if r.get('look') else 0)
    if rows:
        return _answer('npc', code, rows, n, e)
    return _answer('left', code) if e['left'] else _answer('known', code, e.get('near') or (), n, e)


def _crowd_only(h):
    import crowd
    return bool(crowd.by_model(h if '_' in h else '0x' + h))


def _best(text, n):
    """Several pieces: the person they are the most of (npc_ids.match), for Lucia or for Jason; None when no face is among them."""
    import npc_ids
    got = []
    for who in K.WHO:
        try:
            r = npc_ids.read(who, text)
        except npc_ids.NpcError:
            continue
        m = r.get('match')
        if m:
            row = next((x for x in F.everyone() if x['who'] == who and x.get('look') == m['id']), None)
            if row:
                got.append((m['share'], row))
    import crowd                                         # 2026-12-22: the whole set, also against the people players exported
    kits = [m.group(1).lower() for m in re.finditer(r'(?<![0-9a-f])([0-9a-f]{8})(?![0-9a-f])', text.lower())]
    b = crowd.best(kits)
    if not got and not b:
        return None
    share, row = max(got, key=lambda x: x[0]) if got else (0.0, None)
    out = dict(_answer('list', text.strip(), [row] if row else [], n), share=round(share, 3))
    if row:
        m = next((r['match'] for who in (row['who'],) for r in (npc_ids.read(who, text),)), None)
        out['differs'] = {'missing': m['missing'], 'extra': m['extra']} if m else None
    if b and (b['exact'] or b['share'] > share):
        f = crowd.get(b['id'])
        out.update(people=[crowd.row(f)], sure=b['share'], exact=b['exact'], crowdDiffers={'missing': b['missing'], 'extra': b['extra']})
        if b['exact']:
            out.update(name=f['name'], share=1.0)
    return out


def _most(kits, n):
    """Several pieces without a face: the people who wear the most of them, at least two."""
    count = {}
    for k in kits:
        for r in _wearers(k):
            count[id(r)] = count.get(id(r), 0) + 1
    top = max(count.values(), default=0)
    rows = [r for r in F.everyone() if count.get(id(r)) == top] if top > 1 else []
    return dict(_answer('list', ' '.join(kits), rows, n), share=round(top / len(kits), 3), noface=True) if rows else None


def read(text, who=None, n=F.PAGE):
    """The NPC a text's code names (module text), or None when the text holds no code."""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise K.CardError('bad_request', 'code')
    X, t = _index(), text.strip()
    mine = lambda rows: [r for r in rows if not who or r['who'] == who]
    low = t.lower()
    # (a word of the letters a-f alone, without 0x, is a word unless it is the code of somebody)
    hexes = [((m.group(1) or m.group(2)).zfill(8 if len(m.group(1) or m.group(2)) <= 8 else 16), bool(m.group(1)) or any(c.isdigit() for c in m.group(2))) for m in _HEX.finditer(low)]
    hexes = [h for h, sure in hexes if sure or int(h, 16) in X['at'] or h in X['kit']]
    # the NPC itself: its model's name or one of its numbers, wherever it stands in the text (a mod menu's line has it first)
    names = [m.group(1) for m in _NAME.finditer(low)]
    for x in names:
        if x in PLAYER:
            return dict(_answer('player', x), name=PLAYER[x])
        num = number(x)
        e = X['name'].get(x) or (X['at'].get(num) if num is not None else None)
        if e:
            return _npc(x, e, n, [h[:8] for h in hexes], low)
        if _crowd_only(x):                                   # 2026-12-22: a model only the posted lists have
            if (X['at'].get(joaat(x)) or {}).get('left') or C._NOT.search(x.replace('_', ' ')):
                return _answer('left', x)                    # (left out by its name, as by its number)
            return _crowd(_answer('npc', x, e={'h8': '%08x' % joaat(x), 'h16': '%016x' % murmur(x), 'model': x}), x, None, low, [h[:8] for h in hexes])
    for h in hexes:
        e = X['at'].get(int(h, 16))
        if e:
            return _npc(h, e, n, [k[:8] for k in hexes if k != h], low)
        if len(h) == 16 and _crowd_only(h):                  # 2026-12-22: a model no table of ours has, whose people players exported
            return _crowd(_answer('npc', h, e={'h16': h}), '0x' + h, None, low, [k[:8] for k in hexes if k != h])
        if int(h, 16) in _PLAYER_NUM:
            return dict(_answer('player', h), name=_PLAYER_NUM[int(h, 16)])
    for m in _DEC.finditer(low):
        v = int(m.group(1))
        for x in (v & M32, v & M64) if -(1 << 63) <= v < 1 << 64 else ():
            if x in X['at'] and (x == v or v < 0):
                return _npc(m.group(1), X['at'][x], n)
    if not hexes:
        if names and re.fullmatch(r'\S+', t):
            return _answer('left' if C._NOT.search(names[0].replace('_', ' ')) or F.CHILD.search(names[0].replace('_', ' ')) else 'none', names[0])
        return None
    # pieces of an NPC: 8 digits, or 16 with the state behind them
    kits = list(dict.fromkeys(h[:8] for h in hexes if len(h) in (8, 16)))
    kits = [k for k in kits if k != F.K.BASE] or kits
    if len(kits) > 1:
        got = _best(text, n) or _most(kits, n)
        if got:
            return got
    for k in kits:
        rows = mine(X['head'].get(k) or ())
        if rows:
            return _answer('face', k, rows, n)
    for k in kits:
        rows = mine(_wearers(k))
        if rows and not K._adult(k, None):
            return _answer('piece', k, rows, n, piece=K._piece_name(rows[0]['who'], k, None) if len(kits) == 1 else None)
    return _answer('none', hexes[0] if hexes else t)


_PLAYER_NUM = {f(k): v for k, v in PLAYER.items() for f in (joaat, murmur)}

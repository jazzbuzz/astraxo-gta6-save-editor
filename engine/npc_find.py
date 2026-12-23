# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""AI Detection without a photo: every NPC we know, found by a name or by the kind of people (2026-12-22, Trial; display only: nothing
here reads or writes a save). The owner, 2026-12-22: "We have this folder. It has all NPCs, the one in the gym, everything" ...
"all add them to the AI detection. Yeah, all the NPCs, whatever you see". Astra XO by JazzBuzz.

POST /api/npc_card {find: text, part?, who?, start?} (npc_card.route hands it here). WHO IS IN THE LIST:
  * every look of our Characters page (characters.looks()): it can go on Lucia or Jason with its face. Its words: its name, the table's
    own name, its other names, who it is in the story, where it works (npc_card_data), the kind of people it belongs to
  * every name of the wearers' index (npcindexdata.PEOPLE, 1,654 names: the same list as the owner's npc_master_catalog.json). A name
    that is a look, or that is one of our looks with another hairstyle (one look a head: characters._more), finds that look. The few
    names no look has a face for are people of whom only the clothes are known: 'only' 'clothes', their card (card()) has the pieces and
    their codes, and says so. Never a guessed face.
LEFT OUT: the names our Characters page leaves out (characters._NOT: nudists, sexual names) and children.
"""
import re
import unicodedata

import characters as C
import npc_card as K
import npcindexdata as ND
try:
    import search_words as SW                            # 2026-12-22 HOOK (SEARCH)
except ImportError:                                      # pragma: no cover - always in a build
    SW = None

WHO, CL = K.WHO, C.CL
PAGE, MOST = 24, 60                                      # rows an answer holds when none are asked for, and at most
ID = re.compile(r'npcwear_(\d{1,4})')
CHILD = re.compile(r'\bkid\b|\bkids\b|\bchild(?:ren)?\b|\bteen\b|\bbaby\b|\btoddler\b', re.I)
# words people type for a kind of people, beside its name in the game's lists
MORE = {'story': 'story character', 'mission': 'story mission character', 'police': 'police cop cops officer guard', 'gang': 'gang gangster crew',
        'club': 'club nightclub bar nightlife', 'shop': 'shop store worker staff', 'street': 'street people crowd', 'monster': 'monster creature alien demon ghost'}
# names of the index that are one of our people by another name (story people: the table's names against the index's, by face or by story)
SAME = {'francisco delgado': ('jason', 'francisco'), 'kordell grant': ('jason', 'kordell'), 'nate bozer': ('jason', 'nate'), 'raina koleva': ('lucia', 'raina'),
        'the hitman': ('jason', 'hitman'), 'buck wilder': ('jason', 'amb_race_organizer'), 'mister mangrove': ('jason', 'mister_mangrove')}
# the people with the game's own bodybuilder body (their body and clothes models are mb1 / fb1), and one called so: what players look for
STRONG = 'bodybuilder body builder gym muscles muscular buff strong big'
STRONG_ONES = frozenset((('jason', 'kordell'), ('jason', 'nate'), ('jason', 'francisco'), ('lucia', 'raina'), ('jason', 'manny_muscles')))
ORDER = {k: i for i, k in enumerate(('story', 'mission', 'monster', 'club', 'gang', 'police', 'shop', 'street', 'unknown'))}
_ALL = {}                                                # {'rows': [...], 'names': {name of the index: row id}} once built


_MARKS = re.compile(r"[’'`]")
_SPACES = {ord(c): ' ' for c in '()-,./#&:_"'}


def fold(s):
    """A text as it is searched: no accents, no marks, small letters, single spaces. (2026-12-23: a text of plain ASCII letters skips the
    accent step, which cannot change it; the same answer, about three times faster: the first code search builds npc_code's index with it.)"""
    s = s or ''
    t = s.lower() if s.isascii() else ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).lower()
    return ' '.join(_MARKS.sub('', t).replace('$', 's').translate(_SPACES).split())


def _bare(name):
    """... without the table's marks for woman, man and age, and without the hairstyle behind a comma ('San4San (M), Box braids')."""
    return fold(re.sub(r'\((?:F|M)(?:, \w+)?\)', ' ', (name or '').split(',')[0] if ')' in (name or '') and re.search(r'\)[^,]*,', name) else name or ''))


def _type(name):
    """The kind of crowd a name is, in one word: the index writes 'Genpopcuban Casual (M)', 'San4san Grd (M)', our cards 'Genpop Cuban Casual 2',
    'San4San - guard'."""
    t = re.sub(r'\bgrd\b', 'guard', re.sub(r'\bldr\b', 'boss', _bare(name)))
    return re.sub(r'\d+$', '', re.sub(r'\s+\d+$', '', t).replace(' ', ''))


def _sex(name):
    m = re.search(r'\((F|M)\b', name or '')
    return {'F': 'lucia', 'M': 'jason'}.get(m.group(1)) if m else None


def _pieces(i):
    """The pieces of name number i in the wearers' index: [code], the clothes first."""
    order = {'tops': 0, 'full': 1, 'bottoms': 2, 'feet': 3, 'under': 4, 'acc': 5, 'other': 6}
    return sorted((k for k, p in ND.PIECES.items() if i in p[4]), key=lambda k: (order.get(ND.PIECES[k][1], 9), k))


def _taken():
    """{(who, his id): (our story look, his old name)} of the street looks characters.py took out because a story look has their head
    (characters._TAKEN, 2026-12-22: Sprunk Security is Chuck now): their names in the wearers' index lead to that story card, not to
    clothes alone. His old names are read from his table of the game's people (sgx164.charlooksnpc, read only)."""
    taken = getattr(C, '_TAKEN', None) or {}
    if not taken:
        return {}
    try:
        from sgx164 import charlooksnpc as N
        names = {(row[2], row[0]): row[4] for row in N.LOOKS if len(row) > 4}
    except (ImportError, AttributeError, TypeError, IndexError):
        return {}
    return {k: (v, names[k]) for k, v in taken.items() if k in names and isinstance(names[k], str)}


def _build():
    rows, at, by = [], {}, {}
    data = K.D
    for (who, sg), lk in K._ours().items():
        p = CL.PRESETS.get((who, sg))
        if p is None or C._NOT.search(lk['name']) or CHILD.search(lk['name']):
            continue
        key = '%s/%s' % (who, sg)
        story, where = (data.STORY.get(key), data.WHERE.get(key) or ((), ())) if data else (None, ((), ()))
        in3d = (data.LOOKS.get(who, {}).get(sg) if data else None) or None
        part = K._part(p, lk, story)
        row = {'who': who, 'id': sg, 'look': lk['id'], 'name': lk['name'], 'hash': in3d[0] if in3d else None, 'part': part,
               'pic': K.story_pic(who, lk['id']), 'no3d': K._proof('NO_3D', who, lk['id']),      # (2026-12-22: the picture of whom you get)
               'tested': K.TESTED.get(lk.get('seen')), 'clothes': bool(lk.get('clothes')),
               '_w': [lk['name'], lk.get('aka'), p.get('name'), story[1] if story else '', *where[1], *where[0], MORE.get(part, ''), STRONG if (who, sg) in STRONG_ONES else '']}
        at[(who, sg)] = row
        rows.append(row)
        by.setdefault((who, _bare(lk['name'])), row)
        by.setdefault((who, _bare(p.get('name'))), row)
        by.setdefault((who, fold(lk['id'].replace('_', ' '))), row)
    heads = {}
    for (who, sg), row in at.items():
        for h in C._heads_of(who, CL.PRESETS[(who, sg)]):
            heads.setdefault((who, h), row)
    table = {}
    for (who, sg), p in CL.PRESETS.items():
        table.setdefault(fold(p.get('name')), []).append((who, sg))
    for (who, sg), mine in _taken().items():           # 2026-12-22: a street look whose head a story look has now: that story card
        table.setdefault(fold(mine[1]), []).append((who, mine[0]))
    kinds = {}
    for row in rows:
        kinds.setdefault(row['who'], []).append((_type(row['name']), row))
    names, alone = {}, []
    for i, name in enumerate(ND.PEOPLE):
        if C._NOT.search(name) or CHILD.search(name):
            continue
        got = None
        for who, sg in table.get(fold(name), ()):        # the same look, or the look here that has its head (another hairstyle)
            got = got or at.get((who, sg)) or next((heads[(who, h)] for h in C._heads_of(who, CL.PRESETS[(who, sg)]) if (who, h) in heads), None)
        sexes = (_sex(name),) if _sex(name) else WHO
        for who in sexes:
            got = got or by.get((who, _bare(name)))
        got = got or at.get(SAME.get(_bare(name)))
        t = _type(name)
        for who in sexes:                                # ... or one of our people of the same kind of crowd, the shortest name first
            if not got and len(t) >= 5:
                near = [(k != t, len(k), row['name'], row['id']) for k, row in kinds.get(who, ()) if k.startswith(t)] if '(' in name else [(k != t, 0, '', row['id']) for k, row in kinds.get(who, ()) if k == t]
                got = at[(who, min(near)[3])] if near else None
        if got:
            got['_w'].append(name)
            names[name] = got
        else:
            alone.append((i, name))
    for i, name in alone:
        kits = [k for k in _pieces(i) if not K._adult(k, ND.PIECES[k][2])]
        bodies = [ND.PIECES[k][3] for k in kits]
        who = _sex(name) or max(WHO, key=bodies.count)
        kits = [k for k in kits if ND.PIECES[k][3] in (who, None, 'other')]
        if not kits:
            continue
        clean = K._clean(name) or name
        words = clean.lower()
        part = 'police' if re.search(r'police|\bcop\b|dirtycop|swat|coastguard|guardia|tactical', words) else 'gang' if re.search(r'\b(?:grd|ldr|mafia|m7mara|san4san|guardia|polilla|kingfishers|billysgang)\b', words) \
            else 'club' if re.search(r'club|tattoo|promoter', words) else 'shop' if re.search(r'fastfood|firefighter|psychic|pilot', words) else 'street' if '(' in name else 'story'
        row = {'who': who, 'id': 'npcwear_%d' % i, 'look': None, 'name': clean, 'hash': None, 'pic': None, 'no3d': False, 'part': part, 'tested': None, 'clothes': True, 'only': 'clothes',
               '_w': [clean, name, MORE.get(part, '')], '_k': kits}
        rows.append(row)
        names[name] = row
    for r in rows:
        text = ' '.join(x for x in r['_w'] if x)         # ("Dre’Quan" is found as drequan and as dre quan)
        r['_w'] = ' ' + ' '.join(dict.fromkeys((fold(text) + ' ' + fold(re.sub(r"[’'`]", ' ', text))).split()))
        r['_n'] = fold(r['name'])
    rows.sort(key=lambda r: (r.get('only') == 'clothes', ORDER.get(r['part'], 9), r['tested'] != 'ps5', r['tested'] is None, r['_n'], r['who']))
    _ALL.update(rows=rows, names=names)


def everyone():
    """Every row of the list, best known first (module text): built once."""
    if not _ALL:
        _build()
        try:                                             # 2026-12-23: npc_code's index of codes, built in the background now (see npc_code.warm)
            import npc_code
            npc_code.warm()
        except Exception:                                # noqa: BLE001 - only a head start; the first code search builds it anyway
            pass
    return _ALL['rows']


def _out(r):
    return {k: v for k, v in r.items() if not k.startswith('_')}


def find(q='', part='', who=None, start=0, n=PAGE):
    """{'q', 'total', 'start', 'list': [{'who', 'id', 'look', 'name', 'hash', 'part', 'tested', 'clothes', 'only'?}], 'parts': {part: how many of
    the text's hits}}. Every word of the text must start a word of the person's; the name itself first."""
    if not isinstance(q, str) or len(q) > 80 or part not in ('',) + K.PARTS or who not in (None, '') + WHO or not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 9999 for x in (start, n)):
        raise K.CardError('bad_request', 'find')
    f = fold(q)
    words, hits, parts = f.split(), [], {}
    # 2026-12-22 HOOK (SEARCH): engine/search_words.py (the page's words for the same thing, plurals, typing mistakes), its order kept
    found = None if not f or SW is None else {id(r): k for k, r in enumerate(SW.rank([r for r in everyone() if not who or r['who'] == who], q, name=lambda r: r['name'], text=lambda r: r['_w'], codes=lambda r: r['id']))}
    for r in everyone():
        if who and r['who'] != who or (found is None and not all(' ' + x in r['_w'] for x in words)) or (found is not None and id(r) not in found):
            continue
        parts[r['part']] = parts.get(r['part'], 0) + 1
        if part and r['part'] != part:
            continue
        nm = r['_n']
        hits.append((found[id(r)] if found is not None else 0 if not f or nm == f else 1 if nm.startswith(f) else 2 if all(' ' + x in ' ' + nm for x in words) else 3, len(hits), r))
    hits.sort(key=lambda x: x[:2])
    n = max(1, min(n, MOST))
    return {'q': q, 'total': len(hits), 'start': start, 'list': [_out(r) for *_, r in hits[start:start + n]], 'parts': parts}


def card(who, i):
    """The card of a person of whom only the clothes are known, in the form of npc_card.card (module text). CardError: not_in_catalog."""
    row = next((r for r in everyone() if r['id'] == i and r['who'] == who and r.get('only') == 'clothes'), None)
    if row is None:
        raise K.CardError('not_in_catalog', i)
    wears = []
    for kit in row['_k'][:K.NPC_MAX['outfit'] * 2]:
        w = K._wear_row(who, kit, K.BASE)
        w.pop('role', None)
        wears.append(w)
    credit = []                                          # (2026-12-22: no maker's name in the tool: NOTICE.md)
    return {'id': i, 'who': who, 'look': None, 'only': 'clothes', 'name': row['name'], 'other': [], 'kind': 'people', 'hash': None, 'in3d': False,
            'story': {'part': row['part'], 'line': None, 'missions': [], 'where': [], 'jobs': [], 'source': None},
            'face': {'head': None, 'pieces': []}, 'eyes': None, 'hair': None, 'brows': None, 'beard': None, 'makeup': [], 'skin': [], 'tattoos': [],
            'wears': wears, 'left': max(0, len(row['_k']) - len(wears)), 'hashes': K.npc_codes(who, i), 'codes': {'npc': '', 'face': [], 'hair': [], 'body': [], 'clothes': [w['id'] for w in wears]},
            'dressed': bool(wears), 'tested': None, 'credit': credit, 'trial': True}


def route(body):
    """{find, part?, who?, start?, n?} -> {'found': find(...)}. 2.2.0: a text that is an NPC's hash code (or a piece's of theirs, a model's
    name, a mod menu's line: npc_code.read) finds that NPC: 'found' then has 'code' too, npc_code's answer."""
    q, part, who, start, n = body.get('find') or '', body.get('part') or '', body.get('who') or None, body.get('start') or 0, body.get('n') or PAGE
    if isinstance(q, str) and q.strip() and who in (None,) + WHO and isinstance(n, int) and not isinstance(n, bool):
        import npc_code
        if len(q) > npc_code.MAX_TEXT:
            raise K.CardError('bad_request', 'find')
        at = start if isinstance(start, int) and not isinstance(start, bool) and 0 <= start <= 9999 else 0
        c = npc_code.read(q, None, at + max(1, min(n, MOST)))
        if c:
            rows = c.pop('rows')[at:]
            return {'ok': True, 'found': {'q': q[:80], 'total': c['total'], 'start': at, 'list': rows, 'parts': {}, 'code': c}}
        q = q.strip()[:80]                               # (a long text without a code: its first words)
    return {'ok': True, 'found': find(q, part, who, start, n)}

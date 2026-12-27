# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.1.8 Trial, "Paste a code" and "Share" (the owner, 2026-12-18: sharing codes must be easy and premium; ONE paste box from
everywhere: the user pastes anyone's code, the app says what it is and ONE button puts it where it belongs). This module is the
"what is it, and where does it go" of that box. It reads; NOTHING HERE WRITES A SAVE. Every code is read by the reader that
reads it today (nothing new reads a share code), and every answer names the existing, tested writer the page hands it to:

  kind      what was pasted                                go (and 'also')        the writer (page side)
  outfit    an outfit code (SG2-/SG1- of Save Garage)     outfits (also wear)    Share codes' Add: a free outfit place through the
                                                                                 Outfit editor (/api/share_apply), or "Wear it now"
  pieces    a list of clothing ids (2 or more, the same   outfits (also wear)    the same, with the long code lookcodes.kits_code
            character)                                                           makes of them ('read': sharecodes.read's answer)
  piece     one clothing id (six.mics.dev's "Item ids")   wardrobe (also wear)   the Clothes page's own pick, or "Wear it now"
  car       a car code (SGV2-/SGV1-)                      cars                   Share codes' Add: the Scooter Bros list
  parts     a car parts code (SGP3-/SGP2-/SGP1-)          parts                  the car open in the Car Editor, else the Share
                                                                                 codes page's "Put on this car"
  look      a look: our AXNPC1- code, or a list of ids    characters             Characters: the card it IS (npc_ids.match
            that holds a face, hair or body                                      'same'), else the look from ids (characters.apply)
  body      a body code (SGBODY1-, our AXBODY1-)          body                   the Body Editor's "Use a body code"
  item      one id that is no clothing (a weapon, a car,  weapons / vehicles /   that page (it shows; the user adds)
            hair, make-up, a tattoo)                      styles / tattoos / ''
  unknown   ids no list here knows                        create / lookbuilder   Create's "Add clothing by item ID" or Build from
                                                                                 IDs: both have Use anyway (Trial)
  choose    a piece of clothing named without its colour    '' (2026-12-22)      the page re-reads the colour picked ('0x<id>'): then
            (a model's name or file hash, a picture or a                                 'piece'; 'read': {'choices': [{'id', 'state', 'name',
            link of six.mics.dev: engine/anypiece.py)                                    'c', 'way', 'use'}], 'model', 'pic', 'way', 'use', ...}
  bad       nothing we can read                           ''                     none: 'problem' says why

detect(b, text, who=None, looks=True) -> {'kind': 'paste', 'trial': True, 'n', 'more', 'items': [item, ...]}
  b      the open save's bytes (the id lookups ask it what the character owns, as Create does); None: no save (then one
         clothing id is looked up without it: its kind and body only)
  who    0 / 1: the character the page shows now, the first choice when an id fits both
  looks  whether the Characters category is on in this build (app.money_policy 'characters'); off: a look is told, never offered
  item   {'kind', 'who' (0, 1 or None), 'name' (the text's own name for it, else the code's), 'n' (pieces or parts), 'go', 'also',
          'code' (what the writer takes: the long outfit code, the car, parts or body code, the AXNPC1 code), 'read' (the reader's
          own answer: sharecodes.read, item_id.lookup, npc_ids.read ...), 'problem' ('' or why it cannot go in), 'detail'}
  The text is a stranger's: it is capped before any work (sharecodes.MAX_TEXT), and every refusal is a code, never a traceback.

XONPC1, OUR LOOK CODE (AXNPC1 until 2.2.1: the same bits, both are read; made in the Look builder, ui/look-builder.js npcMake / npcRead; ported here so the engine can tell a pasted
look and check it): after 'XONPC1-' bits, highest first, 5 a letter in Crockford's base 32 (no I, L, O, U; small letters and
I/L/O read as 1/1/0), groups of 4 with '-':  2 for whom (1 Lucia, 2 Jason), 1 a name follows, 1 with its clothes; then for face,
hair, body and clothes: 7 how many, then per piece 32 its id, 1 a state follows (else base), 32 the state; the name: 5 its length
in UTF-8 bytes less one (1..32), the bytes; zeros to a whole letter; 15 a check sum (CRC-15, 0x4599, start 0x7fff).
card_code(who, look) gives a Characters card as such a code: pasted, npc_ids.match says it IS that card, and the card goes in.

car_parts(b, key=None, pick=None): the parts of one car (an own car by its record key, or a Car Editor build by its pick), each
with a parts code of its own (one part), and the code of them all: "each piece its own code, and Copy all" for cars.
"""
import re

import lookcodes
import modkitlook
import npc_ids
import partscode
import sharecodes
import sharescan
from sgx import featurelib as fl

WHO = ('lucia', 'jason')
BASE = '44e21c90'
MAX_ITEMS = 12                         # cards of one paste (Share codes' own list takes more: Add all)
ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
NPC_GROUPS = ('face', 'hair', 'body', 'outfit')
NPC_MAX = {'face': 64, 'hair': 64, 'body': 64, 'outfit': 24}       # ui/look-builder.js NPC_MAX
CODE_MAX = 4000                        # characters of an AXNPC code read (ui/look-builder.js CODE_MAX)
NAME_MAX = 40
AX_HEAD = re.compile(r'(?<![A-Za-z0-9_/-])(?:AX|X[O0])NPC(\d{1,3})-', re.I)      # 2026-12-24 every code we give out is an XO one; AXNPC1 is read as before
AX_CODE = re.compile(r'(?:AX|X[O0])NPC(\d{1,3})-([0-9A-Za-z-]+)', re.I)
HEX8 = re.compile(r'[0-9a-f]{8}')
ID_ONLY = re.compile(r'(?:0[xX])?[0-9a-fA-F]{8}')
# where the page opens an id that is no clothing (item_id.not_clothing's kinds)
ITEM_GO = {'weapon': 'weapons', 'vehicle': 'vehicles', 'hair': 'styles', 'makeup': 'styles', 'tattoo': 'tattoos'}
ERRORS = ('share_empty', 'share_too_long', 'share_not_code', 'share_checksum', 'share_bad_code', 'share_version', 'bad_request',
          'looks_off', 'npc_refused', 'other_body', 'not_clothing', 'unknown_id', 'ids_none', 'share_no_parts')


def _err(code, detail=None):
    return fl.FeatureError(code, detail)


# ---------------------------------------------------------------- AXNPC1, our look code
def _crc15(bits):
    c = 0x7fff
    for x in bits:
        t = ((c >> 14) & 1) ^ x
        c = (c << 1) & 0x7fff
        if t:
            c ^= 0x4599
    return c


def _clean_name(s):
    """The name as the Look builder keeps it (cleanNpc): no control characters or angle brackets, one space, 40 characters."""
    s = re.sub(r'[\x00-\x1f\x7f<>]', ' ', s if isinstance(s, str) else '')
    return re.sub(r'\s+', ' ', s).strip()[:NAME_MAX]


def _utf8(name):
    """At most 32 bytes of the name, never half a character (ui/look-builder.js utf8)."""
    out = b''
    for ch in name:
        e = ch.encode('utf-8')
        if len(out) + len(e) > 32:
            break
        out += e
    return out


def npc_encode(who, npc, dressed=False):
    """The XONPC1 code of a look {'face', 'hair', 'body', 'outfit': [[id, state]], 'name'} for who ('lucia' / 'jason'), exactly
    as the Look builder writes it (npcMake). Raises bad_request for a look of another shape."""
    if who not in WHO or not isinstance(npc, dict):
        raise _err('bad_request', 'who')
    bits = []

    def put(x, k):
        bits.extend((x >> i) & 1 for i in range(k - 1, -1, -1))

    name = _utf8(_clean_name(npc.get('name')))
    put(WHO.index(who) + 1, 2)
    put(1 if name else 0, 1)
    put(1 if dressed else 0, 1)
    for g in NPC_GROUPS:
        lst = npc.get(g) or []
        if not isinstance(lst, (list, tuple)) or len(lst) > NPC_MAX[g]:
            raise _err('bad_request', g)
        put(len(lst), 7)
        for x in lst:
            if not (isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(y, str) and HEX8.fullmatch(y) for y in x)):
                raise _err('bad_request', g)
            put(int(x[0], 16), 32)
            put(0 if x[1] == BASE else 1, 1)
            if x[1] != BASE:
                put(int(x[1], 16), 32)
    if name:
        put(len(name) - 1, 5)
        for x in name:
            put(x, 8)
    while len(bits) % 5:
        bits.append(0)
    put(_crc15(bits), 15)
    t = ''.join(ABC[int(''.join(map(str, bits[i:i + 5])), 2)] for i in range(0, len(bits), 5))
    return 'XONPC1-' + '-'.join(t[i:i + 4] for i in range(0, len(t), 4))


def npc_decode(text):
    """An XONPC (or AXNPC) code in a text -> {'who': 'lucia' | 'jason', 'dressed', 'npc': {'name', 'face', 'hair', 'body', 'outfit'}}, read
    as strictly as the Look builder reads it (npcRead). Refusals: share_not_code (none in the text), share_version (not 1),
    share_checksum (a letter typed wrong), share_bad_code."""
    if not isinstance(text, str):
        raise _err('share_not_code')
    m = AX_CODE.search(text[:CODE_MAX])
    if not m:
        raise _err('share_not_code')
    if m.group(1) != '1':
        raise _err('share_version', 'XONPC%s' % m.group(1))
    s = m.group(2).upper().replace('-', '').replace('O', '0').replace('I', '1').replace('L', '1')
    bits = []
    for ch in s:
        v = ABC.find(ch)
        if v < 0:
            raise _err('share_bad_code', 'letter')
        bits.extend((v >> i) & 1 for i in range(4, -1, -1))
    if len(bits) < 45:
        raise _err('share_bad_code', 'short')
    body = bits[:-15]
    if int(''.join(map(str, bits[-15:])), 2) != _crc15(body):
        raise _err('share_checksum')
    at = [0]

    def get(k):
        if at[0] + k > len(body):
            raise _err('share_bad_code', 'short')
        v = int(''.join(map(str, body[at[0]:at[0] + k])), 2) if k else 0
        at[0] += k
        return v

    who, named, dressed = get(2), get(1), get(1)
    if who not in (1, 2):
        raise _err('share_bad_code', 'who')
    npc = {'name': ''}
    for g in NPC_GROUPS:
        k, lst = get(7), []
        if k > NPC_MAX[g]:
            raise _err('share_bad_code', g)
        for _ in range(k):
            kid = '%08x' % get(32)
            lst.append([kid, '%08x' % get(32) if get(1) else BASE])
        npc[g] = lst
    if named:
        raw = bytes(get(8) for _ in range(get(5) + 1))
        try:
            npc['name'] = _clean_name(raw.decode('utf-8'))
        except UnicodeDecodeError:
            raise _err('share_bad_code', 'name')
    while at[0] < len(body):
        if len(body) - at[0] >= 5 or get(1):
            raise _err('share_bad_code', 'left')
    return {'who': WHO[who - 1], 'dressed': bool(dressed), 'npc': npc}


def card_code(who, look):
    """/api/share_card_code {who, look}: a look of our Characters page as an XONPC1 code (no save is read): {'code', 'who',
    'look', 'name', 'n', 'dressed', 'pieces': [{'id', 'state', 'group', 'name'}], 'trial'}. Its face, hair and body are the card's, its clothes
    the card's outfit (when there are 24 or fewer: an XONPC1 code holds no more). Pasted, npc_ids.match says it is that very card
    ('same'), so the card goes in, through the Characters writer. Refusals: bad_request (who), not_in_catalog (no such card)."""
    import characters as CH
    if who not in WHO:
        raise _err('bad_request', 'who')
    inv = WHO.index(who)
    if not isinstance(look, str) or not any(x['id'] == look and x['inv'] == inv for x in CH.looks() + CH.heads()):
        raise _err('not_in_catalog', 'look')
    p = CH._preset(inv, look)
    if (inv, look) in CH._ONLY:                              # 2.2.0 FACES AND HEADS: the code of that card is its face alone
        p = {'face': p['face']}
    npc = {g: [[k, s] for k, s in p.get(g) or ()] for g in ('face', 'hair', 'body')}
    out = [[k, s] for k, s in p.get('outfit') or ()]
    dressed = 0 < len(out) <= NPC_MAX['outfit']
    npc['outfit'] = out if dressed else []
    npc['name'] = CH._NAMES.get((inv, look)) or look
    code = npc_encode(who, npc, dressed)
    pieces = [{'id': k, 'state': s, 'group': g, 'name': npc_ids.piece(who, k).get('name') or ''} for g in NPC_GROUPS for k, s in npc[g]]      # (state: the page makes each garment's own code with its colour)
    return {'code': code, 'who': who, 'look': look, 'name': npc['name'], 'n': len(pieces), 'dressed': dressed,
            'pieces': pieces, 'trial': True}


# ---------------------------------------------------------------- what a pasted text is
def _item(kind, **x):
    out = {'kind': kind, 'who': None, 'name': '', 'n': 0, 'go': '', 'also': '', 'code': '', 'read': None, 'problem': '',
           'detail': ''}
    out.update(x)
    return out


def _nth(who):
    return who if who in (0, 1) else None


def _from_scan(x, looks):
    """One item of sharescan.scan -> a paste item."""
    r, title, kind = x.get('read') or {}, (x.get('title') or '').strip(), x.get('kind')
    if kind == 'outfit':
        n = 1 if r.get('nth') == 1 or r.get('who') == 'jason' else 0
        own = r.get('labelName') if r.get('label') and r.get('label') != lookcodes.GENERIC else ''
        return _item('outfit', who=n, name=title or own or '', n=len(r.get('kits') or ()), go='outfits', also='wear',
                     code=r.get('code') or x.get('code'), read=r)
    if kind == 'vehicle':
        return _item('car', name=title or r.get('game') or r.get('name') or '', n=int(r.get('n') or 0), go='cars' if r.get('pick') else '',
                     code=r.get('code') or x.get('code'), read=r, problem='' if r.get('pick') else str(r.get('pickWhy') or 'share_unsupported'))
    if kind == 'parts':
        return _item('parts', name=title or r.get('name') or '', n=int(r.get('n') or 0), go='parts', code=r.get('code') or x.get('code'), read=r)
    if kind == 'body':                                   # the Body Editor reads and checks it (ui/body-share.js)
        return _item('body', name=title, go='body', code=x.get('code') or '', read={'format': x.get('format')})
    return _item('bad', name=title, code=x.get('code') or '', problem=str(x.get('problem') or 'share_bad_code'), detail=str(x.get('detail') or ''))


def _modkit(code):
    """2026-12-27 Trial: a look code of the Astra XO Modkit -> a car card (read: sharecodes.read's answer for a car, plus 'look'), or why not."""
    try:
        r = modkitlook.card(code)
    except fl.FeatureError as e:
        return _item('bad', code=code[:80], problem=str(e))
    return _item('car', name=r['look']['name'], n=r['n'], go='cars' if r['pick'] else '', code=r['code'], read=r,
                 problem='' if r['pick'] else 'look_refused')


def _look(who, npc, dressed, name, code, looks):
    """A look (from an AXNPC1 code or a list of ids) for who: the card it is, or the look from ids, or why it cannot go in."""
    look = {g: [tuple(y) for y in npc.get(g) or ()] for g in NPC_GROUPS}
    m = npc_ids.match(who, look)
    same = m['id'] if m and m.get('same') else None
    n = sum(len(look[g]) for g in NPC_GROUPS)
    read = {'match': m, 'npc': {g: [list(y) for y in look[g]] for g in NPC_GROUPS}, 'card': same, 'dressed': bool(dressed)}
    it = _item('look', who=WHO.index(who), name=name or (m['name'] if same else ''), n=n, go='characters', code=code, read=read)
    if not looks:
        return dict(it, go='', problem='looks_off')
    if same:
        return it
    try:
        npc_ids.custom(who, dict(read['npc'], name=name or 'NPC'))
    except npc_ids.NpcError as e:
        return dict(it, go='lookbuilder', problem='npc_refused', detail=str(e.detail or e.code)[:120])
    return it


def _axnpc(text, title, looks):
    try:
        d = npc_decode(text)
    except fl.FeatureError as e:
        return _item('bad', name=title, problem=str(e), detail=str(getattr(e, 'detail', '') or ''))
    code = npc_encode(d['who'], d['npc'], d['dressed'])            # the clean code (the same one, read back)
    return _look(d['who'], d['npc'], d['dressed'], title or d['npc'].get('name') or '', code, looks)


def _ax_codes(flat, pos):
    """[(where in the pasted text, title, code text)] of the AXNPC codes in a text (flat: as sharescan looks at it, pos: where
    each of its characters stands in the pasted text), each with the name on its line before it (as sharescan names a code)."""
    out = []
    for m in AX_HEAD.finditer(flat):
        line_start = flat.rfind('\n', 0, m.start()) + 1
        title = sharescan.clean(flat[line_start:m.start()]) if m.start() > line_start else ''
        out.append((pos[m.start()] if m.start() < len(pos) else m.start(), title, flat[m.start():m.start() + CODE_MAX]))
    return out


def _heard(kit):
    """2026-12-23 (SHARE, CODES-6): what players call a code nobody has a record of (anypiece.PLAYERS_SAID, the one list), for the card's words."""
    import anypiece
    x = anypiece.PLAYERS_SAID.get(kit.lower())
    return {'heard': {'said': x[0], 'why': x[1], 'like': '0x' + x[2].upper() if x[2] else ''}} if x else {}


def wholes(text):
    """2026-12-23 (SHARE, review): our XO2 codes that hold more than clothes (hair, tattoos, make-up, nails, body, an NPC): one 'whole' card each,
    read as Paste anything reads it (anypiece._set), so nothing of it is cut; its button puts the whole look on in the Character Studio."""
    import anypiece
    import xo_codes
    out = []
    for x in xo_codes.find(text if isinstance(text, str) else ''):
        if x.get('problem') or not (x.get('parts') or x.get('npc')):
            continue
        s = anypiece._set(x['nth'], x['kits'], x['code'], x['name'], x['look'], x['lookName'], x['lookGone'], parts=x['parts'], npc=x['npc'])
        rows = [p['rows'][0] for p in s['parts']]
        kinds = {'wear': len(s['items']), 'hair': sum(r['how'] == 'bb' or r['how'] == 'lp' and r['kind'] in ('hair', 'beard', 'brows', 'lashes') for r in rows),
                 'eyes': sum(r['how'] == 'lp' and r['kind'] == 'eyes' for r in rows), 'cos': sum(r['how'] == 'cos' for r in rows),
                 'ink': sum(r['how'] == 'ink' or r['how'] == 'lp' and r['kind'] in ('tattoos', 'skin', 'nails') for r in rows), 'body': sum(r['how'] == 'body' for r in rows),
                 'npc': bool(s['npc']), 'look': (s['look'] or {}).get('name') or '', 'skin': bool(s.get('skin')), 'without': list(s.get('without') or [])}
        out.append(_item('whole', who=x['nth'], name=s['name'], n=len(s['items']) + len(rows) + bool(s['npc']) + bool(s['look']), go='lookbuilder', code=x['code'],
                         read={'kinds': kinds, 'left': [g.get('name') or g.get('id') or g.get('kind') for g in s['leftNames']] + (['+%d' % s['left']] if s['left'] else []),
                               'items': [{'id': i['id'], 'name': i['name']} for i in s['items']]}))
    return out


def _wearable(kit, state=None, who=None):
    """2026-12-26 (the owner: "all the codes we have to have them"; one of five codes, most of them from our own cards, was "Unknown ID, we have never seen this ID" here): a code the
    readers of a save do not know, or have no place for, as Custom Build knows it (engine/anypiece.py: the clothes site and the big list, 36,239 codes): a piece card with "Wear now",
    which puts it, or the closest one that shows, on there. None: nobody knows it."""
    try:
        import anypiece
        got = anypiece.read('0x%s%s' % (kit.upper(), ' \u00b7 0x' + state.upper() if state else ''), who=who, limit=2)['items']
    except Exception:                                    # noqa: BLE001 - the new reader never takes the old ones away
        return None
    it = next((x for x in got if (x['id'] == kit or x['template']) and x['use'] and x['way'] != 'none'), None)       # (a colour pattern of the clothes site: Custom Build says so, and its piece goes on)
    if it is None:
        return None
    n = it['who'] if it['who'] in (0, 1) else who if who in (0, 1) else 0
    read = {'id': kit, 'state': it['state'] or BASE, 'npc': True, 'name': '' if it.get('adult') else it['name'], 'pic': None if it.get('adult') else it['pic'], 'way': it['way']}
    return _item('piece', who=n, name=read['name'], n=1, go='', also='wear', code='0x' + kit.upper(), read=read)


def _one_id(b, kit, who, state=None):
    """One id: a clothing piece (for the character whose body it fits), or what else it is."""
    import item_id
    if b is None:
        return _item('unknown', name='', code='0x' + kit.upper(), go='create', problem='unknown_id', read=dict({'id': kit}, **_heard(kit)))
    tries = [who] if who in (0, 1) else []
    tries += [n for n in (0, 1) if n not in tries]
    got = [(n, item_id.lookup(b, n, kit)) for n in tries]
    ok = [(n, r) for n, r in got if r['ok']]
    if ok:
        n, r = ok[0]
        import npcwear as NW
        if (NW.PIECES.get(kit) or {}).get('body') == WHO[n]:       # 2026-12-23: a piece of NPC clothes (its drawing data is npcwear's): the
            r = dict(r, npc=True)                                  # page offers "Wear it now", not a wardrobe row that would draw nothing
        return _item('piece', who=n, name=r.get('name') or '', n=1, go='wardrobe', also='wear', code='0x' + kit.upper(), read=r)
    n, r = got[0]
    if not (r['why'] == 'not_clothing' and r.get('kind') in ('weapon', 'vehicle')):       # (2026-12-26: what Custom Build can put on, nails and a polish too; a weapon and a car keep their page)
        new = _wearable(kit, state, who)
        if new:
            return new
    if r['why'] == 'not_clothing':
        return _item('item', name=r.get('name') or '', code='0x' + kit.upper(), go=ITEM_GO.get(r.get('kind'), ''), read=r,
                     problem='not_clothing', detail=str(r.get('kind') or ''))
    if r['why'] == 'other_body':                         # made for the other character: told by that character's answer
        made = WHO.index(r['made']) if r.get('made') in WHO else 1 - n
        r2 = dict(got)[made]
        return _item('piece', who=made, name=r2.get('name') or r.get('name') or '', n=1, go='', code='0x' + kit.upper(), read=r2,
                     problem=str(r2.get('why') or 'other_body'))
    if r['why'] == 'unknown_id':                         # nobody knows it: Create's ID box has Use anyway (Trial)
        part = npc_ids.piece(WHO[n], kit)
        if part.get('why') == 'animal':                      # 2026-12-23: an animal's piece of the game: named, and why it can't go on
            return _item('item', who=n, name=part.get('name') or '', code='0x' + kit.upper(), go='', read=part, problem='animal', detail=part.get('role') or '')
        if part.get('cat') in ('face', 'hair', 'body') and part.get('ok'):
            return _item('item', who=n, name=part.get('name') or '', code='0x' + kit.upper(), go='lookbuilder', read=part,
                         problem='look_part', detail=part.get('cat'))
        return _item('unknown', who=n, code='0x' + kit.upper(), go='create', read=dict(r, **_heard(kit)), problem='unknown_id')
    return _item('piece', who=n, name=r.get('name') or '', n=1, go='create', code='0x' + kit.upper(), read=r,
                 problem=str(r.get('why') or 'not_offered'))


def _id_list(b, text, ids, who, looks, title):
    """Two or more ids: a look (a face, hair or body among them) or clothes, for the character they fit better."""
    order = [who] if who in (0, 1) else []
    order += [n for n in (0, 1) if n not in order]
    best = None
    for n in order:
        r = npc_ids.read(WHO[n], text)
        ok = [x for x in r['pieces'] if x['ok']]
        score = (len(ok), -sum(1 for x in r['pieces'] if x.get('why') == 'other'))
        if best is None or score > best[0]:
            best = (score, n, r)
    _, n, r = best
    ok = [x for x in r['pieces'] if x['ok']]
    if not any(x['cat'] in ('face', 'hair', 'body') for x in ok):        # 2026-12-26: clothes with pieces in it that only Custom Build knows: one of two was left out without a word
        st = {i[0]: i[1] for i in ids}
        new = {x['id']: w for x in r['pieces'] if not x['ok'] and x.get('why') == 'unknown' for w in (_wearable(x['id'], st.get(x['id']), n),) if w}
        if new:
            on = [x['id'] for x in r['pieces'] if x['ok'] or x['id'] in new]
            who_of = next((w['who'] for w in new.values()), n) if not ok else n
            return _item('whole', who=who_of, name=title, n=len(on), go='lookbuilder',
                         code='\n'.join('0x%s%s' % (i.upper(), '.0x' + st[i].upper() if st.get(i) else '') for i in on)[:6000],
                         read={'kinds': {'wear': len(on), 'hair': 0, 'eyes': 0, 'cos': 0, 'ink': 0, 'body': 0, 'npc': False, 'look': '', 'skin': False, 'without': []},
                               'left': ['0x' + x['id'].upper() for x in r['pieces'] if not x['ok'] and x['id'] not in new][:12],
                               'items': [{'id': i, 'name': new[i]['name'] if i in new else ''} for i in on]})
    if not ok:
        unknown = sum(1 for x in r['pieces'] if x.get('why') == 'unknown')
        return _item('unknown', who=n, name=title, n=len(ids), go='lookbuilder' if looks else 'create', code=text.strip()[:2000],
                     read={'pieces': r['pieces']}, problem='ids_none', detail=str(unknown))
    if any(x['cat'] in ('face', 'hair', 'body') for x in ok):
        it = _look(WHO[n], r['npc'], bool(r['npc'].get('outfit')), title, '', looks)
        it['read'] = dict(it['read'], pieces=r['pieces'], problems=r['problems'])
        it['code'] = text.strip()[:2000]
        if r['problems'] and not it['read'].get('card'):
            it.update(go='lookbuilder', problem='npc_refused', detail=','.join(r['problems'])[:120])
        return it
    kits = [[x['id'], x.get('state') or BASE] for x in ok][:60]
    try:
        long = lookcodes.kits_code(WHO[n], kits)['code']
        rd = sharecodes.read(long)
    except fl.FeatureError as e:
        return _item('pieces', who=n, name=title, n=len(kits), go='', code=text.strip()[:2000], problem=str(e))
    return _item('pieces', who=n, name=title, n=len(kits), go='outfits', also='wear', code=rd['code'], read=dict(rd, left=len(ids) - len(kits)))


def _any(text, who):
    """2026-12-22 Paste anything: (the text for npc_ids.parse, [(plain, a 'choose' item) for each model the text names]). A text with none
    of the new forms (anypiece._new_forms) is read exactly as before: (text, []). plain: a bare id that stands for a colour pattern: in a
    list of ids (an NPC's) the list readers read it, so it asks nothing here (our tester: 397 of our 1,284 NPCs have one)."""
    try:
        import anypiece
        if not anypiece._new_forms(text[:anypiece.MAX_TEXT]):
            return text, []
        plain = anypiece.lines(text)
        plain = text if plain is None else plain
        got = anypiece.read(text, who=who, limit=MAX_ITEMS)
    except Exception:                                    # noqa: BLE001 - the new reader never takes the old ones away
        return text, []
    pick = []
    for it in got['items']:
        if it['as'] in ('model', 'file', 'picture', 'name', 'template') or (it['as'] == 'link' and it['model'] and 'customize' not in it['in']):
            choices = [dict(c, use=it['use'] if c['way'] not in ('shop', 'npc') else None) for c in it['colours']] or (
                [{'id': it['use']['id'], 'state': it['use']['state'], 'name': it['use']['name'], 'c': it['use']['c'], 'way': it['use']['src']}] if it['use'] else [])
            pick.append((bool(it['as'] == 'template' and ID_ONLY.fullmatch(it['in'])),
                         _item('choose', who=it['who'], name=it['name'], n=len(choices), go='', code=it['model'] or '',
                               read={'choices': choices[:24], 'model': it['model'], 'pic': it['pic'], 'way': it['way'], 'use': it['use'],
                                     'credit': it['credit'], 'url': it['url']},
                               problem='' if choices else 'unknown_id')))
    return plain, pick


def _npc_code(text, looks, b=None, who=None, seen=None):
    """2.2.0 An NPC's own hash code or model name (engine/npc_code.py): the looks it leads to, each as its AXNPC1 code, so the card it IS goes
    in; [] when the text holds none. 2026-12-22 ONE MODEL, MANY PEOPLE (engine/crowd.py): the people players exported for that model too,
    each as the list of their pieces ("NPC from IDs"), so a model's code gives every face to pick from and model|look:N exactly that one."""
    import npc_code
    c = npc_code.read(text)
    if seen is not None:
        seen['c'] = c
    rows = [r for r in c['rows'] if r.get('look')] if c and c['kind'] == 'npc' else []
    out = [_axnpc(card_code(r['who'], r['look'])['code'], r['name'], looks) for r in rows]
    if c and c['kind'] == 'npc' and c.get('people'):
        import crowd
        for p in c['people']:
            got = crowd.npc(p['id'])
            if got:
                plain = '\n'.join('0x%s.0x%s' % (k.upper(), st.upper()) for g in ('face', 'hair', 'body') for k, st in got[g])
                it = _id_list(b, plain, npc_ids.parse(plain), who, looks, p['name'])
                it['read'] = dict(it.get('read') or {}, crowd=p['id'], many=bool(c.get('many')))
                out.append(it)
    return out


def detect(b, text, who=None, looks=True):
    """What a pasted text is, and where each thing in it goes (the module text). Nothing written."""
    if not isinstance(text, str) or not text.strip():
        raise _err('share_empty')
    if len(text) > sharecodes.MAX_TEXT:
        raise _err('share_too_long')
    who = _nth(who)
    # 2026-12-27 Trial: the look of a modkit car (XOMOD1-, engine/modkitlook.py): the closest real car with that look, a car card. The
    # code goes out of the text the other readers see, so a look code alone is never "not a code"
    mods = [(at, _modkit(code)) for at, end, code in modkitlook.find(text)]
    for at, end, code in reversed(modkitlook.find(text)):
        text = text[:at] + ' ' * (end - at) + text[end:]
    if mods and not text.strip():
        return {'kind': 'paste', 'trial': True, 'n': min(len(mods), MAX_ITEMS), 'more': max(0, len(mods) - MAX_ITEMS), 'items': [x for _, x in mods][:MAX_ITEMS]}
    flat, pos = sharescan._flat(text)
    items, more = list(mods), 0                          # items: (where in the text, item), in the text's order at the end
    ax = _ax_codes(flat, pos)
    if sharescan.ANY_HEAD.search(flat):
        got = sharescan.scan(text)
        items += [(int(x.get('at') or 0), _from_scan(x, looks)) for x in got['items']]
        more = int(got.get('more') or 0)
    elif not ax:
        # 2026-12-22 Paste anything (anypiece.lines): what the new forms name (a site link or line, a number, 16 hex digits,
        # item/state, a model's name) is written as the ids these readers read, and a model (several colours) asks for its colour
        plain, pick = _any(text, who)
        try:
            ids = npc_ids.parse(plain)
        except npc_ids.NpcError:
            ids = []
        seen = {}
        npc = _npc_code(text, looks, b, who, seen) if len(ids) < 2 else []        # (several pieces: that very person is built of them, below)
        if npc:
            items += [(0, x) for x in npc]
            c = seen.get('c') or {}                      # 2026-12-23: one piece id beside a model name keeps its piece card (not the NPC's own number)
            if len(ids) == 1 and ids[0][0] not in (c.get('h8'), (c.get('h16') or '')[:8]):
                items.append((0, _one_id(b, ids[0][0], who, ids[0][1])))
        elif len(ids) == 1:
            items.append((0, _one_id(b, ids[0][0], who, ids[0][1])))
        elif ids:
            title = ''
            first = text.strip().splitlines()[0] if text.strip() else ''
            if first and not HEX8.search(first.lower()) and plain is text:
                title = sharescan.clean(first)
            items.append((0, _id_list(b, plain, ids, who, looks, title)))
        items += [(1 + k, x) for k, (plain, x) in enumerate(pick) if not plain or not ids]
    for at, title, code in ax:
        items.append((at, _axnpc(code, title, looks)))
    items = [x for _, x in sorted(items, key=lambda y: y[0])]
    if mods:                                             # a look code with some words around it: the words are no wrong code
        items = [x for x in items if not (x['kind'] == 'bad' and x['problem'] == 'share_not_code')]
    if not items:
        items.append(_item('bad', problem='share_not_code'))
    more += max(0, len(items) - MAX_ITEMS)
    return {'kind': 'paste', 'trial': True, 'n': min(len(items), MAX_ITEMS), 'more': more, 'items': items[:MAX_ITEMS]}


# ---------------------------------------------------------------- a car, part by part
def car_parts(b, key=None, pick=None):
    """/api/share_car_parts {slot, key | pick}: the parts of one car that differ from its plain build (partscode.car_code, or
    build_code for a Car Editor pick), each with a parts code of its own (one part: "the rims of my car"), and the code of them
    all. {'code', 'name', 'id', 'model', 'n', 'parts': [{'slot', 'label', 'name', 'code'}], 'trial'}. Refusals: partscode's."""
    r = partscode.build_code(b, pick) if pick is not None else partscode.car_code(b, key)
    parts = []
    for item in r['items']:
        one = partscode.info({'name': r['name'], 'model': r['model'], 'items': [item], 'version': 3})
        row = one['items'][0] if one['items'] else {}
        label = row.get('label') or row.get('slot') or ''
        name = ('%s: %s' % (r['name'], label) if r['name'] and label else r['name'] or label)[:partscode.MAX_NAME]
        parts.append({'slot': row.get('slot'), 'label': label, 'name': row.get('name') or '',
                      'code': partscode.encode(name, r['model'], [item])})
    return {'code': r['code'], 'name': r['name'], 'id': r['id'], 'model': r['model'], 'n': r['n'], 'parts': parts,
            'key': r.get('key'), 'trial': True}

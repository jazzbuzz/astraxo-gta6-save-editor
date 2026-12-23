# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""XO1, OUR OWN SHARE CODE FOR CLOTHES (2.2.0, Trial; the owner, 2026-12-22: "where did you get this necklace? ... he can copy the
code for him and he will share it straight away ... the other guy ... will just click on the shirt and paste it ... he will wear
it. Or he can give him like full outfit, what he's wearing"). One piece or everything a character wears, with each piece's way of
wearing, a name when there is one, and the look (Character Swap) when the sharer wants it in. NOTHING HERE READS OR WRITES A SAVE.

  XO1-L-7K3M-9QX2-RT4      L Lucia, J Jason; the rest is letters of Crockford's base 32 (no I, L, O, U: read as 1, 1, 0; any case),
                           five bits a letter, highest first, in groups of four:
      5   how many pieces (0..24: what one character can wear, wear_now.MOST)
      1   a name follows        1   a look follows
      per piece: 32 its id; 1 another way of wearing than the base; then 4: which one of WAYS (15: its 32 bits follow)
      the look: 32, the CRC-32 of 'lucia/<its id on our Characters page>' (so a code needs no list, and an id never changes)
      the name: 5 its length in UTF-8 bytes less one (1..32); the bytes
      zeros to a whole letter
      15  a check sum (the CRC-15 of our look code AXNPC1, share_route) over the character's bit and all of the above
  A code says itself how long it is, so words or a dash behind it never become part of it. One piece at its base way is 19
  letters with the dashes; WAYS never changes: a new table needs a new number (XO2).

make(who, kits, name='', look=None) -> 'XO1-L-...'    who 'lucia' / 'jason' or 0 / 1; kits [[id, state]] as 8 hex, each piece once
find(text) -> [{'at', 'end', 'code' (as made, clean), 'who', 'nth', 'kits': [[id, state]], 'name', 'look': its id | None,
                'lookName', 'lookGone': a look this version does not have} | {'at', 'end', 'problem', 'code'}] in the text's order
expand(text, how) -> the text with every good XO1 code written the way the other readers read clothes ('sg': an outfit as "name: SG1-...",
                one piece as '0x<id>.0x<state>'; 'ids': always the ids, one a line), or the text itself when it holds none. So every
                box that takes Save Garage's codes or ids takes ours too.
The page makes the same codes (ui/xo-codes.js); test_xo_codes.py holds the two against each other. The text is a stranger's: capped,
matched and counted, never run.

XO2, THE WHOLE LOOK (2026-12-23, Trial; the owner: "He can give him the full outfit, what he's wearing, copy, and he can paste it
somewhere. The other guy, he will get everything, he will wear everything"). XO1 as above, with what is no clothes behind the look and
before the name: a code holds XO2 only when there is such a part, so a code of clothes alone is the XO1 code it always was.
      4   how many groups; per group 3 its kind, 7 how many in it less one, then each:
          0 BB   the barber's (hair, beard, brows, lashes and the colours): 3 which of BB_KINDS, 32 its id
          1 LP   another character's part of one piece (look_parts id '<l|j>-<kind>-<8 hex>'): 3 which of LP_KINDS, 32 the piece
          2 LPS  another character's set (tattoos, skin details: '<l|j>-<kind>-<10 hex>'): 3 which of LP_KINDS, 40 its number
          3 INK  a tattoo of the Tattoo editor: 32 its id          4 COS  the shop's teeth, nails, make-up or piercing: 32 its id
          5 BODY the body sliders: 1 the whole body (sliders not named are the game's own), then per position 32 its piece
          6 NPC  one only: an NPC from IDs or a person of the crowd: 1 with its clothes; for face, hair, body and clothes 7 how
                 many, per piece 32 its id, 1 another way than base, then 32 that way; 1 a person of the crowd follows: 1 its model
                 is 16 hex (else 8), 32 or 64 the model, 7 the person's number
          7 MORE one entry each, 4 bits which: 0 "the body in the colour of the face" (Match body to face; no data; once, only with a look or an
                 NPC in the code); 1 / 2 / 3 the look WITHOUT its face / hair / body (Take from this NPC: only with a look of the list, each once,
                 never all three; none written when the whole person comes); any other number: a newer code (2026-12-23)
  The parts read back as {'how': 'bb'|'lp'|'ink'|'cos'|'body', 'kind', 'id'} ('body': 'kits', 'whole'), the NPC as {'face', 'hair',
  'body', 'outfit': [[id, state]], 'dressed', 'crowd': 'x_<model>_<n>' | None}. Only ids go in: what they are, and whether they can go
  on in a save, the readers of the pasting side say (anypiece.py), never the code."""
import itertools
import re
import zlib

WHO = ('lucia', 'jason')
BASE = '44e21c90'
MOST = 24                              # pieces in one code
MAX_TEXT = 64000                       # characters read
MAX_CODES = 60                         # codes read in one text
MAX_LETTERS = 400                      # letters of the longest code there can be: 24 pieces with a way of wearing no list has, a name, a look (395)
MAX_LETTERS2 = 1580                    # XO2: what fits in one Discord message (2,000) with its dashes
PARTS_MOST = 160                       # parts in one XO2 code
NPC_MOST = {'face': 64, 'hair': 64, 'body': 64, 'outfit': 24}
# NEVER CHANGED: a code names a kind by its number here
BB_KINDS = ('style', 'colour', 'beard', 'beardColour', 'brows', 'lashes')
LP_KINDS = ('hair', 'beard', 'brows', 'lashes', 'tattoos', 'skin', 'eyes', 'nails')   # (3 bits: full; one more kind needs a type of its own)
WITHOUT = ('face', 'hair', 'body')                       # NEVER CHANGED: MORE 1, 2, 3 (Take from this NPC: what of the look does not come)
HOW_TYPE = {'bb': 0, 'lp': 1, 'ink': 3, 'cos': 4, 'body': 5}
LP_ID = re.compile(r'([lj])-([a-z]+)-([0-9a-f]{8}|[0-9a-f]{10})')
CROWD = re.compile(r'x_([0-9a-f]{8}|[0-9a-f]{16})_(\d{1,3})')
NAME_BYTES = 32
ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
# the ways of wearing that are not the base, the most common ones of the wardrobe pages and of real saves (2026-12-22). NEVER CHANGED:
# a code names them by their number
WAYS = ('1e2f0834', 'cf0f312f', 'd0e9dcbf', '9ed83011', '47dd78c2', '774659a2', 'cb0c56d7', '3e73c25e', '0ca9532a', '1465a09b', '82f8d2cb',
        'c6aad2b1', 'd859b1dc', '69b66474', 'fb4bee45')
HEX8 = re.compile(r'[0-9a-f]{8}')
DASH = re.compile('[\u2010-\u2015\u2212\u00ad\ufe58\ufe63\uff0d]')          # what a phone writes for '-'
HIDDEN = re.compile('[\u200b-\u200f\u2060\ufeff]')
HIDDEN_IN = re.compile('(?<=[0-9A-Za-z-])[\u200b-\u200f\u2060\ufeff](?=[0-9A-Za-z-])')      # one inside a code: read as a dash
# 2.2.0, our tester: a zero for the O, I or l for the 1, the first dash left out, dots, underscores or two dashes for one, and "-XO1-..." in a
# list with dashes are read too (the checksum at the end says whether it is one)
_HEAD = r'_*X[O0][ \t]?([\dIl]{1,3})[ \t]?[-_.]{0,3}[ \t]?([LJ])[ \t]?[-_.]{1,3}[ \t]?(?=[0-9A-Za-z])'
HEAD = re.compile(r'(?:(?<![A-Za-z0-9_/-])|(?<=^-)|(?<=\s-))' + _HEAD, re.I | re.M)
GLUED = re.compile(r'[-_.,;|]*' + _HEAD, re.I)          # the next code, right behind a good one
INSIDE = re.compile(_HEAD, re.I)                        # one in the letters of a broken one (only a good one counts)
RUN = re.compile(r'[0-9A-Za-z]+(?:[-_.]+[0-9A-Za-z]+)*')
WRAPPED = re.compile(r'[0-9A-Za-z]+(?:[-_.\s]+[0-9A-Za-z]+)*')      # a code a line break or a space cut in two
WIDE = {i: i - 0xfee0 for i in range(0xff01, 0xff5f)}   # letters as wide as a Chinese or Japanese one, one for one
_LOOKS = {}                            # crc32 -> (inv, id, name), filled once


class XoError(ValueError):
    pass


def _nth(who):
    if who in WHO:
        return WHO.index(who)
    if who in (0, 1) and not isinstance(who, bool):
        return who
    raise XoError('bad_request')


def _crc15(bits):
    c = 0x7fff
    for x in bits:
        t = ((c >> 14) & 1) ^ x
        c = (c << 1) & 0x7fff
        if t:
            c ^= 0x4599
    return c


LINK = re.compile(r'(?:[A-Za-z][A-Za-z0-9+.-]{1,9}:/+|www\.|(?:javascript|data|vbscript|file):)[^\s]*|[^\s/]*[A-Za-z0-9]\.(?:com|gg|net|org|io|dev|ly|me|co|app|xyz|ru|tk)(?:[/:?#][^\s]*)?(?![A-Za-z0-9])', re.I)


def clean_name(s):
    """A name as it goes into a code and comes out of one: no control characters or angle brackets, one space, 32 bytes at most."""
    s = re.sub(r'[\x00-\x1f\x7f-\x9f<>`\u2028\u2029]', ' ', s if isinstance(s, str) else '')
    s = LINK.sub(' ', s)                                 # 2026-12-23 no address in a name: it is shown to a stranger
    out = b''
    for ch in re.sub(r'\s+', ' ', HIDDEN.sub('', s)).strip():
        e = ch.encode('utf-8', 'ignore')
        if len(out) + len(e) > NAME_BYTES:
            break
        out += e
    return out.decode('utf-8').strip()


def look_hash(nth, look):
    return zlib.crc32(('%s/%s' % (WHO[nth], look)).encode('utf-8'))


def _looks():
    """{hash: (inv, id, name)} of every look of our Characters page."""
    if not _LOOKS:
        import characters
        for x in characters.looks() + characters.heads():
            _LOOKS.setdefault(look_hash(x['inv'], x['id']), (x['inv'], x['id'], x['name']))
    return _LOOKS


def _hex8(x):
    return isinstance(x, str) and bool(HEX8.fullmatch(x.lower())) and int(x, 16) > 0


def _groups(n, parts, npc):
    """[(type, [entry])] of the parts (the module text), in the order of their types; XoError('bad_request') for anything else."""
    by = {t: [] for t in range(8)}
    if not isinstance(parts, (list, tuple)) or len(parts) > PARTS_MOST:
        raise XoError('bad_request')
    seen = set()
    for x in parts:
        how = x.get('how') if isinstance(x, dict) else None
        if how == 'bb' and x.get('kind') in BB_KINDS and _hex8(x.get('id')):
            e = (BB_KINDS.index(x['kind']), x['id'].lower())
            t = 0
        elif how == 'lp' and isinstance(x.get('id'), str) and LP_ID.fullmatch(x['id']):
            w, kind, tail = LP_ID.fullmatch(x['id']).groups()
            if w != WHO[n][0] or kind not in LP_KINDS or int(tail, 16) == 0:
                raise XoError('bad_request')
            t, e = (1 if len(tail) == 8 else 2), (LP_KINDS.index(kind), tail)
        elif how in ('ink', 'cos') and _hex8(x.get('id')):
            t, e = HOW_TYPE[how], x['id'].lower()
        elif how == 'skin':                              # 2026-12-23 Match body to face
            t, e = 7, 0
        elif how == 'without' and x.get('id') in WITHOUT:   # 2026-12-23 Take from this NPC: a part of the look that does not come
            t, e = 7, 1 + WITHOUT.index(x['id'])
        elif how == 'body' and isinstance(x.get('kits'), (list, tuple)) and x['kits'] and all(_hex8(k) for k in x['kits']):
            if by[5]:
                raise XoError('bad_request')             # (one body)
            t, e = 5, (bool(x.get('whole')), sorted({k.lower() for k in x['kits']}))
        else:
            raise XoError('bad_request')
        if (t, repr(e)) in seen:
            raise XoError('bad_request')
        seen.add((t, repr(e)))
        by[t].append(e)
    if npc is not None:
        if not isinstance(npc, dict):
            raise XoError('bad_request')
        rows = {}
        for g, most in NPC_MOST.items():
            got = npc.get(g) or []
            if not isinstance(got, (list, tuple)) or len(got) > most or not all(isinstance(k, (list, tuple)) and len(k) == 2 and _hex8(k[0]) and _hex8(k[1]) for k in got):
                raise XoError('bad_request')
            rows[g] = [(k[0].lower(), k[1].lower()) for k in got]
        crowd = npc.get('crowd')
        crowd = CROWD.fullmatch(crowd) if isinstance(crowd, str) else None
        if crowd and int(crowd.group(2)) > 127:
            crowd = None
        if not rows['face']:                             # (an NPC from IDs is its face first: ui/look-builder.js cleanNpc)
            raise XoError('bad_request')
        by[6].append((bool(npc.get('dressed')), rows, crowd.groups() if crowd else None))
    by[7].sort()                                         # (one code for one look, whatever order the parts came in)
    return [(t, by[t]) for t in range(8) if by[t]]


def make(who, kits, name='', look=None, parts=None, npc=None):
    """The code of these pieces (the module text): XO1, or XO2 when parts or an NPC come along. XoError('bad_request') for anything that is not
    a list of pieces, ('empty') for none, ('too_long') for more than one message holds."""
    n = _nth(who)
    bits = []

    def put(x, k):
        bits.extend((x >> i) & 1 for i in range(k - 1, -1, -1))

    if not isinstance(kits, (list, tuple)) or len(kits) > MOST:
        raise XoError('bad_request')
    rows = []
    for k in kits:
        if not (isinstance(k, (list, tuple)) and len(k) == 2 and all(isinstance(x, str) and HEX8.fullmatch(x.lower()) and int(x, 16) for x in k)):
            raise XoError('bad_request')
        rows.append((k[0].lower(), k[1].lower()))
    if len({k for k, _ in rows}) != len(rows) or look is not None and (not isinstance(look, str) or not look):
        raise XoError('bad_request')
    groups = _groups(n, parts or [], npc) if parts or npc is not None else []
    if any(t == 7 for t, _ in groups) and not look and npc is None:
        raise XoError('bad_request')                     # (Match body to face is about a face: only with a look or an NPC)
    gone = sum(1 for t, es in groups if t == 7 for e in es if e > 0)
    if gone and (not look or gone >= len(WITHOUT)):
        raise XoError('bad_request')                     # (Take from this NPC: only with a look of the list, never nothing of it)
    if not rows and not look and not groups:
        raise XoError('empty')
    called = clean_name(name).encode('utf-8')
    put(len(rows), 5)
    put(1 if called else 0, 1)
    put(1 if look else 0, 1)
    for kit, state in rows:
        put(int(kit, 16), 32)
        put(0 if state == BASE else 1, 1)
        if state != BASE:
            put(WAYS.index(state) if state in WAYS else 15, 4)
            if state not in WAYS:
                put(int(state, 16), 32)
    if look:
        put(look_hash(n, look), 32)
    if groups:
        whole = False
        for i, (t, es) in enumerate(groups):
            if t == 5:                                   # (a body is a group of its positions)
                whole, groups[i] = es[0][0], (5, [(k,) for k in es[0][1]])
        chunks = [(t, es[i:i + 128]) for t, es in groups for i in range(0, len(es), 128)]
        if len(chunks) > 15:
            raise XoError('too_long')
        put(len(chunks), 4)
        for t, es in chunks:
            put(t, 3)
            put(len(es) - 1, 7)
            if t == 5:
                put(1 if whole else 0, 1)
            for e in es:
                if t == 0:
                    put(e[0], 3)
                    put(int(e[1], 16), 32)
                elif t in (1, 2):
                    put(e[0], 3)
                    put(int(e[1], 16), 32 if t == 1 else 40)
                elif t in (3, 4):
                    put(int(e, 16), 32)
                elif t == 5:
                    put(int(e[0], 16), 32)
                elif t == 7:
                    put(e, 4)
                else:
                    dressed, nrows, crowd = e
                    put(1 if dressed else 0, 1)
                    for g in NPC_MOST:
                        put(len(nrows[g]), 7)
                        for kit, state in nrows[g]:
                            put(int(kit, 16), 32)
                            put(0 if state == BASE else 1, 1)
                            if state != BASE:
                                put(int(state, 16), 32)
                    put(1 if crowd else 0, 1)
                    if crowd:
                        put(1 if len(crowd[0]) == 16 else 0, 1)
                        put(int(crowd[0], 16), len(crowd[0]) * 4)
                        put(int(crowd[1]), 7)
    if called:
        put(len(called) - 1, 5)
        for x in called:
            put(x, 8)
    while len(bits) % 5:
        bits.append(0)
    put(_crc15([n] + bits), 15)
    t = ''.join(ABC[int(''.join(map(str, bits[i:i + 5])), 2)] for i in range(0, len(bits), 5))
    if len(t) > (MAX_LETTERS2 if groups else MAX_LETTERS):
        raise XoError('too_long')
    return 'XO%d-%s-%s' % (2 if groups else 1, 'LJ'[n], '-'.join(t[i:i + 4] for i in range(0, len(t), 4)))


def _letters(run, most=MAX_LETTERS):
    """[the value of a letter] of a run, and where each stands in it; a letter the alphabet has not ends it."""
    out = []
    for i, ch in enumerate(run):
        if ch in '-_.' or ch.isspace():
            continue
        v = ABC.find({'O': '0', 'I': '1', 'L': '1'}.get(ch.upper(), ch.upper()))
        if v < 0 or len(out) >= most:
            break
        out.append((v, i))
    return out


def _read(n, run, v=1):
    """What the letters behind a head say: ({'kits', 'name', 'look', 'parts', 'npc'}, how much of the run is the code) or XoError."""
    lets = _letters(run, MAX_LETTERS2 if v == 2 else MAX_LETTERS)
    bits = [(v >> i) & 1 for v, _ in lets for i in range(4, -1, -1)]
    at = [0]

    def get(k):
        if at[0] + k > len(bits):
            raise XoError('share_bad_code')              # it ends too early: a part of a code
        v = 0
        for x in bits[at[0]:at[0] + k]:
            v = v * 2 + x
        at[0] += k
        return v

    many, named, looked = get(5), get(1), get(1)
    if many > MOST or not many and not looked and v == 1:
        raise XoError('share_checksum')
    kits = []
    for _ in range(many):
        kit, state = get(32), BASE
        if get(1):
            w = get(4)
            state = WAYS[w] if w < 15 else '%08x' % get(32)
        kits.append(['%08x' % kit, state])
    look = get(32) if looked else None
    parts, npc = [], None
    if v == 2:
        groups = get(4)
        if not groups:
            raise XoError('share_checksum')
        for _ in range(groups):
            t, k = get(3), get(7) + 1
            whole = bool(get(1)) if t == 5 else False
            body = []
            for _ in range(k):
                if t == 0:
                    w = get(3)
                    if w >= len(BB_KINDS):
                        raise XoError('share_bad_code')
                    parts.append({'how': 'bb', 'kind': BB_KINDS[w], 'id': '%08x' % get(32)})
                elif t in (1, 2):
                    w = get(3)
                    if w >= len(LP_KINDS):
                        raise XoError('share_bad_code')
                    parts.append({'how': 'lp', 'kind': LP_KINDS[w], 'id': '%s-%s-%0*x' % (WHO[n][0], LP_KINDS[w], 8 if t == 1 else 10, get(32 if t == 1 else 40))})
                elif t in (3, 4):
                    parts.append({'how': 'ink' if t == 3 else 'cos', 'id': '%08x' % get(32)})
                elif t == 5:
                    body.append('%08x' % get(32))
                elif t == 7:
                    w = get(4)
                    if w > len(WITHOUT):
                        raise XoError('share_version')       # (a newer kind of MORE)
                    x = {'how': 'skin'} if w == 0 else {'how': 'without', 'id': WITHOUT[w - 1]}
                    if x in parts:
                        raise XoError('share_bad_code')
                    parts.append(x)
                else:
                    if npc is not None or k != 1:
                        raise XoError('share_bad_code')
                    npc = {'dressed': bool(get(1))}
                    for g in NPC_MOST:
                        npc[g] = []
                        for _ in range(get(7)):
                            kit = '%08x' % get(32)
                            npc[g].append([kit, '%08x' % get(32) if get(1) else BASE])
                        if len(npc[g]) > NPC_MOST[g]:
                            raise XoError('share_bad_code')
                    if not npc['face']:
                        raise XoError('share_bad_code')
                    npc['crowd'] = None
                    if get(1):
                        wide = get(1)
                        npc['crowd'] = 'x_%0*x_%d' % (16 if wide else 8, get(64 if wide else 32), get(7))
            if body:
                old = next((x for x in parts if x['how'] == 'body'), None)
                if old:
                    old['kits'] += body
                else:
                    parts.append({'how': 'body', 'kits': body, 'whole': whole})
    raw = bytes(get(8) for _ in range(get(5) + 1)) if named else b''
    zeros = get(-at[0] % 5)
    whole = at[0]
    if get(15) != _crc15([n] + bits[:whole]):
        raise XoError('share_checksum')
    try:
        name = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise XoError('share_bad_code')
    if any(p['how'] == 'skin' for p in parts) and look is None and npc is None:
        raise XoError('share_bad_code')                  # (Match body to face without a face: no code of ours)
    gone = [p for p in parts if p['how'] == 'without']
    if gone and (look is None or len(gone) >= len(WITHOUT)):
        raise XoError('share_bad_code')                  # (a part of a look without the look, or nothing of it left)
    if zeros or len({k for k, _ in kits}) != len(kits) or any(int(x, 16) == 0 for k in kits for x in k) or _zero(parts, npc):
        raise XoError('share_bad_code')
    return {'kits': kits, 'name': clean_name(name), 'look': look, 'parts': parts, 'npc': npc}, lets[at[0] // 5 - 1][1] + 1


def _zero(parts, npc):
    """A part with the empty id (no code of ours has one)."""
    ids = [k for x in parts if x['how'] not in ('skin', 'without') for k in (x.get('kits') or [x['id'].rsplit('-', 1)[-1]])]
    ids += [k for g in NPC_MOST for kit in (npc or {}).get(g, []) for k in kit]
    return any(int(k, 16) == 0 for k in ids)


def find(text):
    """Every XO code of a text (the module text)."""
    if not isinstance(text, str):
        return []
    # (each of these is one character for one, so a place in t is a place in the text)
    t = DASH.sub('-', HIDDEN.sub(' ', HIDDEN_IN.sub('-', text[:MAX_TEXT].translate(WIDE))))
    out, m = [], HEAD.search(t)
    while m and len(out) < MAX_CODES:
        end = _one(t, m, out)
        m = GLUED.match(t, end) or HEAD.search(t, end)
    return out


def _version(m):
    """1 or 2 of a head, else None (a newer one)."""
    g = m.group(1).upper()
    return 1 if g in ('1', 'I', 'L') else 2 if g == '2' else None


def _next(t, run, at):
    """Where a good code starts in the letters of a broken one (run, from at), or None: "XO1-L-<a letter lost>XO1-J-..."."""
    for m in itertools.islice(INSIDE.finditer(run[:3 * MAX_LETTERS2]), 20):
        if m.start() and _version(m):
            try:
                _read('LJ'.index(m.group(2).upper()), run[m.end():m.end() + 3 * MAX_LETTERS2], _version(m))
                return at + m.start()
            except XoError:
                pass
    return None


def _one(t, m, out):
    """The code behind a head put to out -> where it ends."""
    run = RUN.match(t, m.end())
    run = run.group(0) if run else ''
    n, v = 'LJ'.index(m.group(2).upper()), _version(m)
    if not v:
        out.append({'at': m.start(), 'end': m.end() + len(run), 'problem': 'share_version', 'code': t[m.start():m.end() + len(run)][:80]})
        return out[-1]['end']
    try:
        got, used = _read(n, run, v)
    except XoError as e:
        more = WRAPPED.match(t, m.end(), m.end() + 4000) if str(e) == 'share_bad_code' else None
        try:                                         # it ends too early: the rest may stand behind a space or on the next line
            got, used = _read(n, more.group(0) if more else '', v)
        except XoError:
            end = _next(t, run, m.end()) or m.end() + len(run)
            out.append({'at': m.start(), 'end': end, 'problem': str(e), 'code': t[m.start():end][:80]})
            return end
    x = {'at': m.start(), 'end': m.end() + used, 'who': WHO[n], 'nth': n, 'kits': got['kits'], 'name': got['name'], 'look': None, 'lookName': None,
         'lookGone': False, 'parts': got['parts'], 'npc': got['npc']}
    if got['look'] is not None:
        row = _looks().get(got['look'])
        if row and row[0] == n:
            x['look'], x['lookName'] = row[1], row[2]
        else:
            x['lookGone'] = True
    letters = re.sub(r'[-_.\s]', '', t[m.end():m.end() + used]).upper().translate(str.maketrans('OIL', '011'))
    x['code'] = 'XO%d-%s-%s' % (v, 'LJ'[n], '-'.join(letters[i:i + 4] for i in range(0, len(letters), 4)))
    out.append(x)
    return x['end']


def ids(kits):
    return ['0x%s%s' % (k.upper(), '' if s == BASE else '.0x' + s.upper()) for k, s in kits]


def expand(text, how='sg', looks=False):
    """The text for the readers that know Save Garage's codes and ids (the module text). how: 'sg'; 'code': one piece too as an SG1 code;
    'bare': one piece as its id alone (a box that finds the way of wearing itself); 'ids'. looks: a code's look follows as our look
    code (AXNPC1), for the reader that takes those."""
    found = [x for x in find(text) if not x.get('problem')]
    # 2026-12-23 (review): a whole look (parts or an NPC) is never cut down to its clothes for the readers of clothes codes ('sg'): it is taken out
    # of the text here and read whole by share_route.wholes; the other boxes ('bare', 'ids', 'code') take its clothes as before and say the rest
    whole = [x for x in found if how == 'sg' and (x.get('parts') or x.get('npc'))]
    got = [x for x in found if x not in whole and (x['kits'] or looks and x['look'])] + whole
    if not got:
        return text
    t = text[:MAX_TEXT]
    for x in sorted(got, key=lambda y: -y['at']):
        new = ''
        if x in whole:
            t = t[:x['at']] + ' ' + t[x['end']:]
            continue
        if x['kits'] and (how == 'ids' or how in ('sg', 'bare') and len(x['kits']) == 1):
            new = '0x' + x['kits'][0][0].upper() if how == 'bare' else '\n'.join(ids(x['kits']))
        elif x['kits']:
            import lookcodes
            new = lookcodes.kits_code(x['who'], x['kits'])['code']
            if x['name']:
                new = '\n%s: %s' % (x['name'].replace(':', ' '), new)
        if looks and x['look']:
            import share_route
            new += '\n' + share_route.card_code(x['who'], x['look'])['code'] + '\n'
        t = t[:x['at']] + new + t[x['end']:]
    return t + text[MAX_TEXT:]

# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""ONLY XO CODES ARE GIVEN OUT (2026-12-24, Trial; the owner: "Only they can paste, but people they can't copy. Only they can copy XO codes
... So people will always come to us when they ask like, whose code is this? They will tell them, this is Astra XO code").

What this editor gives out, all of it ours:
  XO1-L-... XO2-J-...   clothes, one piece or an outfit; a whole look (engine/xo_codes.py)
  XOCAR1-...            a car            XOPARTS1-...  the parts of a car            XOFIT1-...  an outfit of more than 24 pieces      (here)
  XOBODY1-...           a body (ui/body-code.js; AXBODY1- until 2.2.1)               XONPC1-...  an NPC's card (share_route.py; AXNPC1- until 2.2.1)
What it takes: these, the AX ones of before, and every code of other tools as before (SG1, SG2, SGV1, SGV2, SGP1-3, SGBODY1, ids).

HOW A CAR CODE IS BUILT. What is in a car (or its parts) is written by the module that has always done it and is tested on real saves
(vehiclecode, partscode, sgx/sharecode2: a car's words as places in tables), and here it gets our own letters, so only this editor reads it:
  XOCAR1-<letters>      0-9 A-Z a-z, one number in base 62, highest digit first (a code is copied, never typed; no dash or underscore in it, so
                        a double click takes it whole and no chat makes it cursive). Its bits, highest first:
      1   a one: it keeps the length
      24  a check sum: the low 24 bits of the CRC-32 of the head, the bits below (as whole bytes) and how many they are (2 bytes)
      3   FORM: 0 an SGV2 code, 1 an SGV1 code (a car the short tables cannot hold), 2 an SGP3 code, 3 / 4 an SG2 code of Lucia / of Jason
      n   the letters of that code as one number, a one in front, mixed (exclusive or) with a fixed row of n bits (_row)
  Heads and FORM never change; another way of writing needs a new number (XOCAR2). A code says itself whether it is whole.

NOTHING HERE READS OR WRITES A SAVE. give(code) -> our code for one code of Save Garage's kinds, or None when it is none that can be read.
back(text) -> the text with every good code of these three written the way the other readers know it, so every box that takes theirs takes ours.
find(text) -> the codes of these three in a text. out(text) -> a text to be copied: every code of another tool in it turned into ours.
A pasted text is a stranger's: capped, matched and counted, never run; every check of the readers behind it counts as before."""
import re
import zlib

import xo_codes

M32 = 0xffffffff
MAX_TEXT = 64000                       # characters read (xo_codes.MAX_TEXT)
MAX_LETTERS = 12000                    # letters of one code: the longest car code there can be (vehiclecode.MAX_CODE, 8,000) and room
MAX_CODES = 60                         # codes read in one text
MAX_JOIN = 200                         # pieces of a code a chat wrapped over lines
SUM_BITS, FORM_BITS = 24, 3
B62 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'      # base64url, as SGV1 is written
B32 = xo_codes.ABC                     # Crockford's, as SGP3 and SG2 are written
# NEVER CHANGED: FORM -> (our head, their head, their letters)
FORMS = (('XOCAR1', 'SGV2-', B62), ('XOCAR1', 'SGV1-', B64), ('XOPARTS1', 'SGP3-', B32), ('XOFIT1', 'SG2-L-', B32), ('XOFIT1', 'SG2-J-', B32))
GROUP = 5                              # these stand in groups of five letters with dashes (sharecode2.GROUP)
# a head in a text: a zero for the O, a space before the number or the dash, chat markup right before it (as xo_codes.HEAD)
HEAD = re.compile(r'(?<![A-Za-z0-9_/-])_*X[O0][ \t]?(CAR|PARTS?|FIT)[ \t]?([\dIl]{1,3})[ \t]?-[ \t]?(?=[0-9A-Za-z])', re.I)
PIECE = re.compile(r'\s*([0-9A-Za-z]+)')
KIND = {'CAR': 'XOCAR', 'PART': 'XOPARTS', 'PARTS': 'XOPARTS', 'FIT': 'XOFIT'}
# a code of another tool in a text that is copied: outfits, cars, car parts, bodies
THEIRS = re.compile(r'(?<![A-Za-z0-9_/-])(?:SGBODY1-[0-9a-f]{8}(?:\.[0-9a-f]{8})*|SG(?:[VP]\d{1,3}-|\d{1,3}-[LJ]-)[0-9A-Za-z_-]+)', re.I)


def _row(n):
    """n bits that are always the same for one n (a xorshift generator): what the content is mixed with."""
    x, v, have = (0x584f3143 ^ (n * 0x9e3779b1)) & M32 or 1, 0, 0
    while have < n:
        x ^= (x << 13) & M32
        x ^= x >> 17
        x ^= (x << 5) & M32
        v, have = (v << 32) | x, have + 32
    return v >> (have - n)


def _sum(head, v, n):
    return zlib.crc32(head.encode('ascii') + v.to_bytes((n + 7) // 8, 'big') + n.to_bytes(2, 'big')) & ((1 << SUM_BITS) - 1)


def _number(letters, abc):
    """The letters as one number with a one in front, or None for a letter that is not of them."""
    v, base, at = 1, len(abc), {c: i for i, c in enumerate(abc)}
    for c in letters:
        if c not in at:
            return None
        v = v * base + at[c]
    return v


def _letters(v, abc):
    out, base = [], len(abc)
    while v > 1:
        v, d = divmod(v, base)
        out.append(abc[d])
    return ''.join(reversed(out)) if v == 1 else None      # (a number that has no one in front is no code of ours)


def _wrap(form, letters):
    head, _, abc = FORMS[form]
    v = _number(letters, abc)
    if not letters or v is None:
        return None
    n = v.bit_length()
    body, k = (form << n) | (v ^ _row(n)), FORM_BITS + n
    if k > 0xffff:
        return None
    v = (1 << (SUM_BITS + k)) | (_sum(head, body, k) << k) | body
    out = []
    while v:
        v, d = divmod(v, 62)
        out.append(B62[d])
    return '%s-%s' % (head, ''.join(reversed(out)))


def _grow(v, letters):
    """The number v of some of our letters with these behind it, or None for a letter that is not of them."""
    p = 0
    for c in letters:
        i = B62.find(c)
        if i < 0:
            return None
        p = p * 62 + i
    return v * 62 ** len(letters) + p


def _unwrap(head, letters):
    """The code inside (their form) of the letters behind one of our heads, or None when they do not add up."""
    v = _grow(0, letters)
    return None if v is None or letters[:1] == '0' else _open(head, v)


def _open(head, v):
    """The same from the number of those letters (a long text pasted in pieces: _one grows it, so it is not read from the start each time)."""
    k = v.bit_length() - 1 - SUM_BITS
    if k <= FORM_BITS or k > 0xffff:
        return None
    v &= (1 << (SUM_BITS + k)) - 1
    body = v & ((1 << k) - 1)
    if _sum(head, body, k) != v >> k:
        return None
    n = k - FORM_BITS
    form = body >> n
    if form >= len(FORMS) or FORMS[form][0] != head:
        return None
    _, theirs, abc = FORMS[form]
    x = _letters((body & ((1 << n) - 1)) ^ _row(n), abc)
    if not x:
        return None
    return theirs + ('-'.join(x[i:i + GROUP] for i in range(0, len(x), GROUP)) if abc is B32 else x)


def _plain(data):
    return re.sub(r'[^0-9A-Z]', '', data.upper()).translate(str.maketrans('OIL', '011'))


# ---------------------------------------------------------------- giving out
def _name(label):
    """The name an outfit has in the game's list, for our code; '' for the game's own "Outfit" and for one no list has."""
    import lookcodes
    import sharecodes
    x = str(label or '').lower()[-8:]
    if not re.fullmatch('[0-9a-f]{8}', x) or x in ('00000000', lookcodes.GENERIC):
        return ''
    return str(sharecodes._label_name(int(x, 16)) or '')


def outfit(who, kits, label=None, flag=0, name=''):
    """Our code of an outfit [[id, state]]: XO1 (XOFIT1 when it has more pieces than one of those holds)."""
    kits = [[str(a).lower()[-8:], str(b).lower()[-8:]] for a, b in kits]
    if len(kits) <= xo_codes.MOST:
        return xo_codes.make(who, kits, name or _name(label))
    import lookcodes
    from sgx import outfitshare as osh
    from sgx import sharecode2 as sc2
    w = who if who in xo_codes.WHO else xo_codes.WHO[int(who)]
    return give(sc2.encode_outfit(osh.LETTER[w], [(int(a, 16), int(b, 16)) for a, b in kits], int(str(label or '') or lookcodes.GENERIC, 16), int(flag or 0)))


def car(car_dict, code):
    """Our code of a car: from its short form where that reads back to the same car, else from its long one."""
    import sharecodes
    return give(sharecodes.short_car(car_dict) or code)


def give(code):
    """Our code for one code of Save Garage's kinds (SG1, SG2, SGV1, SGV2, SGP1-3); one of ours comes back as it is; None for anything else and for
    one that cannot be read. It is read first by the reader of its kind, so a broken code never becomes one of ours."""
    if not isinstance(code, str) or not code.strip() or len(code) > MAX_TEXT:
        return None
    t = code.strip()
    if re.match(r'(?i)X[O0]', t):
        return t
    import partscode
    import sharecodes
    from sgx import featurelib as fl
    from sgx import outfitshare as osh
    import vehiclecode as vc
    try:
        if re.match(r'(?i)SGV\d', t):
            c = vc.decode_any(t)
            short = sharecodes.short_car(c)
            t = short or vc.encode_any(c)
            return _wrap(0 if t.startswith('SGV2-') else 1, t[5:])
        if re.match(r'(?i)SGP\d', t):
            d = partscode.decode(t)
            if not re.match(r'(?i)SGP3-', t):
                t = partscode.encode(d['name'], d['model'], d['items'])
            return _wrap(2, _plain(t[5:]))
        m = re.match(r'(?i)SG(\d{1,3})-([LJ])-', t)
        if m:
            o = sharecodes._decode_outfit2(t, osh.HEAD.search(t)) if m.group(1) == '2' else osh.decode(t)
            if len(o['kits']) <= xo_codes.MOST:
                return xo_codes.make(o['character'], o['kits'], _name(o['label']))
            if m.group(1) != '2':
                t = sharecodes.short_outfit(t)
            return _wrap(3 + 'LJ'.index(t[4].upper()), _plain(t[6:])) if t else None
    except (fl.FeatureError, xo_codes.XoError, KeyError, IndexError, TypeError, ValueError):
        return None
    return None


def out_left(text):
    """(a text that is copied out of the editor, with every code of another tool in it as ours; how many could not be read and were taken out).
    A body code is turned on the page, ui/body-code.js knows its sliders: here it is taken out."""
    if not isinstance(text, str) or not THEIRS.search(text):
        return text, 0
    left = []

    def one(m):
        mine = give(m.group(0))
        if not mine:
            left.append(m.group(0)[:12])
        return mine or ''
    return THEIRS.sub(one, text), len(left)      # (the whole text, however long: nothing of it is cut)


def out(text):
    return out_left(text)[0]


# ---------------------------------------------------------------- reading
def _flat(text):
    """The text as the readers look at it: phone dashes, invisible and wide characters; one character for one."""
    return xo_codes.DASH.sub('-', xo_codes.HIDDEN.sub(' ', text[:MAX_TEXT].translate(xo_codes.WIDE)))


def _one(t, m):
    kind, v = KIND[m.group(1).upper()], m.group(2).upper().translate(str.maketrans('IL', '11'))
    x = {'at': m.start(), 'end': m.end(), 'kind': kind, 'code': None, 'theirs': None, 'problem': None}
    joined, at, n, num = '', m.end(), 0, 0
    first = None
    while n < MAX_JOIN and len(joined) < MAX_LETTERS:
        p = PIECE.match(t, at)
        if not p:
            break
        joined, at, n = joined + p.group(1), p.end(), n + 1
        first = first or at
        if v == '1' and joined[0] != '0':
            num = _grow(num, p.group(1))
            theirs = _open(kind + '1', num)
            if theirs:
                x.update(end=at, code='%s1-%s' % (kind, joined), theirs=theirs)
                return x
    x.update(end=first or m.end(), problem='share_checksum' if v == '1' else 'share_version')
    x['code'] = t[x['at']:x['end']][:80]
    return x


def find(text):
    """Every code of these three in a text, in its order: {'at', 'end', 'kind': 'XOCAR' | 'XOPARTS' | 'XOFIT', 'code' (clean), 'theirs' (the same as
    the readers behind know it), 'problem': None | 'share_checksum' | 'share_version'}."""
    if not isinstance(text, str):
        return []
    t, out_, at = _flat(text), [], 0
    while len(out_) < MAX_CODES:
        m = HEAD.search(t, at)
        if not m:
            break
        x = _one(t, m)
        out_.append(x)
        at = max(x['end'], m.end())
    return out_


def back(text):
    """(the text with every good code of these three as the other readers know it, the problem when every one of them is broken or None)."""
    got = find(text)
    if not got:
        return text, None
    t = text
    for x in reversed(got):
        if x['theirs']:
            t = t[:x['at']] + x['theirs'] + t[x['end']:]
    return t, None if any(x['theirs'] for x in got) else got[0]['problem']

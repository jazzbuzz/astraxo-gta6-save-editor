# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The one search, for the lists the engine searches (AI Detection's list of every NPC: npc_find.find). Astra XO by JazzBuzz, GPL-3.0.

2026-12-22: the same rules as the page's ui/search-words.js, and the same tables: its words for the same thing (SYN, the JSON between
/*JSON*/ and /*END*/ in that file, ten languages) and its filler words (FILL), and ui/search-names.js (what players call single
pieces and people, from real posts). A text is normalised (small letters, no accents, "Dre'Quan" -> drequan, "2x" -> 2, "style2" ->
style 2); every typed word must fit a word of the item (the same word, its stem, the start of a word, a word for the same thing);
the order: the whole name, a name that starts so, all words in the name, the rest; a typing mistake (one letter for 4-7 letters,
two for longer) only when nothing fits; then the items that hold the most words, the rare ones first. Display only: no save.

rank(items, q, name, text='', codes='', kind='') -> the items that fit, the best first (name/text/codes/kind: functions of an item)."""
import json
import math
import re
import unicodedata
from pathlib import Path
import sys

_UI = Path(getattr(sys, '_MEIPASS', None) or Path(__file__).resolve().parent.parent) / 'ui'
_CJK = re.compile('[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]')
_HEX = re.compile(r'^(?:0x)?(?:[0-9a-f]{8}|[0-9a-f]{16})$')
_T = {}


def _tables():
    """SYN rows, FILL words and the players' names, read once from the page's two files (one truth for both)."""
    if _T:
        return _T
    try:
        js = (_UI / 'search-words.js').read_text(encoding='utf-8')
        syn = json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', js, re.S).group(1))
        fill = set(re.search(r"const FILL = new Set\('([^']*)'", js).group(1).split())
    except (OSError, AttributeError, ValueError):            # pragma: no cover - the page is always beside the engine
        syn, fill = [], set()
    try:
        names = json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', (_UI / 'search-names.js').read_text(encoding='utf-8'), re.S).group(1))
    except (OSError, AttributeError, ValueError):            # pragma: no cover
        names = {}
    syn_map = {}
    for typed, data in syn:
        alts = [a.split() for a in (norm(x) for x in str(data).split(',')) if a]
        for part in typed.split():
            k = norm(part.replace('_', ' '))
            if not k:
                continue
            was = syn_map.setdefault(k, [])
            was.extend(a for a in alts if a not in was)
            if ' ' not in k and stem(k) != k and stem(k) not in syn_map:
                syn_map[stem(k)] = was
    _T.update(syn=syn_map, fill=fill, names={k.lower(): [norm(x).split() for x in v] for k, v in names.items()})
    return _T


_POSS, _APO, _TIMES, _NONW = re.compile(r"['’`]s\b"), re.compile(r"['’`]"), re.compile(r'\b(\d+)x\b|\bx(\d+)\b'), re.compile(r'[\W_]+')
_LD, _DL, _DIG, _CYR = re.compile(r'([^\W\d])(\d)'), re.compile(r'(\d)([^\W\d])'), re.compile(r'\d'), re.compile('[\u0400-\u04ff]')
_RU = re.compile(r'(ами|ями|ого|его|ому|ему|ыми|ими|ах|ях|ые|ие|ый|ий|ой|ая|яя|ое|ее|ую|юю|ых|их|ом|ем|ам|ям|ы|и|а|я|о|е|у|ю|ь)$')
_ES = re.compile(r'(ss|sh|ch|x|z)es$')
_NC = {}


def norm(s):
    s = str(s or '')
    got = _NC.get(s)
    if got is not None:
        return got
    t = unicodedata.normalize('NFD', s)
    t = unicodedata.normalize('NFC', ''.join(c for c in t if not unicodedata.combining(c))).lower().replace('ß', 'ss')
    t = _TIMES.sub(lambda m: m.group(1) or m.group(2), _APO.sub('', _POSS.sub('', t)))
    out = []
    for w in _NONW.sub(' ', t).split():
        if _HEX.match(w):
            out.append(w[2:] if w.startswith('0x') else w)
        elif _DIG.search(w):
            out.append(_DL.sub(r'\1 \2', _LD.sub(r'\1 \2', w)))
        else:
            out.append(w)
    got = ' '.join(out)
    if len(_NC) > 50000:
        _NC.clear()
    _NC[s] = got
    return got


_SC = {}


def stem(w):
    got = _SC.get(w)
    if got is not None:
        return got
    s = w
    if len(w) < 4 or _DIG.search(w) or _CJK.search(w):
        pass
    elif _CYR.search(w):
        s = _RU.sub('', w)
    elif len(s) >= 6 and s.endswith('ed') and s[-3] != 'e':
        s = s[:-2]
    elif s.endswith('ies'):
        s = s[:-3] + 'y'
    elif _ES.search(s):
        s = s[:-2]
    elif s.endswith('s') and s[-2] not in 'su':
        s = s[:-1]
    got = s if len(s) >= 3 else w
    if len(_SC) > 100000:
        _SC.clear()
    _SC[w] = got
    return got


def _segment(w, syn):
    if not _CJK.search(w) or w in syn:
        return [w]
    keys = sorted((k for k in syn if _CJK.search(k) and ' ' not in k), key=len, reverse=True)
    out, i, rest = [], 0, ''
    while i < len(w):
        k = next((x for x in keys if w.startswith(x, i)), None)
        if k:
            if rest and not re.fullmatch('[\u3040-\u309f]+', rest):
                out.append(rest)
            rest = ''
            out.append(k)
            i += len(k)
        else:
            rest += w[i]
            i += 1
    if rest and not re.fullmatch('[\u3040-\u309f]+', rest):
        out.append(rest)
    return out or [w]


def terms(q):
    """[{'w': typed words, 'alts': [[words]], 'whole': bool}]: phrases first (up to three words), then the filler words dropped."""
    T = _tables()
    raw = [x for w in norm(q).split() for x in _segment(w, T['syn'])]
    out, i = [], 0
    while i < len(raw):
        n = min(3, len(raw) - i)
        while n > 1 and ' '.join(raw[i:i + n]) not in T['syn']:
            n -= 1
        self = raw[i:i + n]
        key = ' '.join(self)
        i += n
        alts = T['syn'].get(key) or (T['syn'].get(stem(key)) if n == 1 else None) or []
        al = [a for a in alts if ' '.join(a) != key]
        out.append({'w': self, 'alts': al, 'whole': bool(alts) and n == 1, 'q': [_qw(x) for x in self], 'qa': [[_qw(x) for x in a] for a in al]})
    kept = [t for t in out if len(t['w']) > 1 or t['w'][0] not in T['fill']]
    return kept or out


def _field(ws):
    st = set()
    for i, w in enumerate(ws):
        st.update((w, stem(w)))
        if i + 1 < len(ws):
            st.update((w + ws[i + 1], stem(w + ws[i + 1])))
    return {'ws': ws, 'set': st, 'str': ' ' + ' '.join(ws) + ' '}


def _qw(w):
    """A typed word, ready: itself, its stem, ' ' + itself, whether it may be the start of a word, whether it is Chinese/Japanese/Korean."""
    return (w, stem(w), ' ' + w, len(w) > 1 or w.isdigit(), bool(_CJK.search(w)))


def _fit_w(F, x, whole):
    if x[0] in F['set'] or x[1] in F['set']:
        return 3
    if whole:
        return 0
    if x[4]:
        return 2 if x[0] in F['str'] else 0
    return 2 if x[3] and x[2] in F['str'] else 0


def _fit_all(F, ws, whole):
    m = 3
    for x in ws:
        f = _fit_w(F, x, whole and len(ws) == 1)
        if not f:
            return _fit_w(F, _qw(ws[0][0] + ws[1][0]), False) if len(ws) == 2 else 0
        m = min(m, f)
    return m


def _fit_t(F, t):
    own = _fit_all(F, t['q'], t['whole'])
    if own:
        return own
    for i, a in enumerate(t['qa']):                     # the first word for the same thing a little before the others
        if _fit_all(F, a, True):                        # (2026-12-23, as the page: a one-word one as a whole word: "camiseta" -> tee, not "Teeth")
            return 1 - min(i, 4) * 0.05
    if t.get('typo') and any(_fit_w(F, y, True) for y in t['typo']):
        return 0.5
    return 0


_PTS = {'name': (0, 4, 20, 30, 25), 'alias': (0, 3, 18, 28, 23), 'kind': (0, 4, 21, 32, 27), 'text': (0, 2, 8, 15, 12)}


def _prep(name, text, codes, kind):
    T = _tables()
    al = [a for c in re.split(r'[\s,|]+', codes or '') for a in T['names'].get(c.lower().replace('0x', ''), [])]
    P = {'name': _field(norm(name).split()), 'alias': [_field(a) for a in al], 'kind': _field(norm(kind).split()), 'text': _field(norm(text).split())}
    P['all'] = [(k, F) for k, F in [('name', P['name'])] + [('alias', a) for a in P['alias']] + [('kind', P['kind']), ('text', P['text'])] if F['ws']]
    P['any'] = _field([w for _, F in P['all'] for w in F['ws'] + ['\0']])
    return P


def _points(P, T, q, got=None):
    total, in_name = 0, 0
    if got is None and not all(_fit_t(P['any'], t) for t in T):
        return 0
    for i, t in enumerate(T):
        b, bk, named, name_fit = 0, '', False, False
        for k, F in P['all']:
            f = _fit_t(F, t)
            if not f:
                continue
            p = _PTS[k][1] if f == 0.5 else _PTS[k][2] - (1 - f) * 10 if f <= 1 else _PTS[k][3 if f == 3 else 4]
            if p > b:
                b, bk = p, k
            name_fit = name_fit or k == 'name'
            named = named or (k in ('name', 'kind') and f >= 2)
        if bk == 'kind' and name_fit:
            b += 3
        if not b and got is None:
            return 0
        if got is not None:
            got.append(b > 0)
        in_name += named
        total += b
    if not total:
        return 0
    qs = ' ' + q + ' '
    whole = P['name']['str'] == qs or any(a['str'] == qs for a in P['alias'])
    start = P['name']['str'].startswith(qs) or any(a['str'].startswith(qs) for a in P['alias'])
    # (2026-12-23, as the page: a piece with no name of its own, "Police costume piece", after the named ones of the same points)
    return (400 if whole else 200 if start else 0) + (60 if in_name >= len(T) else 0) + total / len(T) * 4 - min(len(P['name']['ws']), 12) * 0.5 \
        - (1.5 if P['name']['str'].endswith(' costume piece ') else 0) + (0 if got is not None else 100000)


def dist(a, b, most):
    """Letters to change, add, drop or swap, stopping above most."""
    p2, p = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        c, low = [i], i
        for j in range(1, len(b) + 1):
            v = min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] != b[j - 1]))
            if p2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                v = min(v, p2[j - 2] + 1)
            c.append(v)
            low = min(low, v)
        if low > most:
            return most + 1
        p2, p = p, c
    return p[len(b)]


def _mend(w, vocab):
    if len(w) < 4 or re.search(r'\d', w) or _HEX.match(w) or _CJK.search(w):
        return []
    most = 2 if len(w) >= 8 else 1
    out = sorted((d, y) for y in vocab if abs(len(y) - len(w)) <= most for d in (dist(w, y, most),) if 0 < d <= most)
    return [y for _, y in out[:6]]


_VOC, _PC = {}, {}


def _prep_kept(*k):
    """An item's words, kept (the lists the engine searches are built once)."""
    P = _PC.get(k)
    if P is None:
        if len(_PC) > 20000:
            _PC.clear()
        P = _PC[k] = _prep(*k)
    return P


def rank(items, q, name, text=lambda x: '', codes=lambda x: '', kind=lambda x: ''):
    """The items that fit q, the best first; the same points keep the list's order (module text)."""
    T0, qn = terms(q), norm(q)
    if not T0:
        return list(items)
    items = list(items)
    P = [_prep_kept(name(x) or '', text(x) or '', codes(x) or '', kind(x) or '') for x in items]

    def run(T, part):
        s = []
        if not part:
            s = [(p, i) for i in range(len(P)) for p in (_points(P[i], T, qn),) if p > 0]
        else:
            G, df, most = [], [0] * len(T), 0
            def ok(F, t):                                # a word fits well: 3 letters and more, the start of a word 4, no mended mistake
                n = len(''.join(t['w']))
                f = _fit_t(F, t) if n >= 3 else 0
                return f > 0.5 and (f != 2 or n >= 4)
            for i in range(len(P)):
                g = [ok(P[i]['any'], t) for t in T]
                n = sum(g)
                if not n:
                    continue
                for k, x in enumerate(g):
                    df[k] += x
                most = max(most, n)
                G.append((n, i, g))
            if most < max(1, len(T) // 2):               # at least half the words (rounded down): "zzzz no such name" finds nothing
                return s
            for n, i, g in G:
                if n == most:
                    p = _points(P[i], T, qn, [])
                    if p > 0:
                        s.append((n * 1000 + sum(300 / (1 + math.log2(1 + df[k])) for k, x in enumerate(g) if x) + p / 10, i))
        s.sort(key=lambda x: (-x[0], x[1]))
        return s

    s = run(T0, False)
    if not s and len(T0) > 1:                            # (2026-12-23, as the page: two words typed apart that are one in the list, "dre quan")
        ws = norm(q).split()
        for i in range(len(ws) - 1):
            s = run(terms(' '.join(ws[:i] + [ws[i] + ws[i + 1]] + ws[i + 2:])), False)
            if s:
                break
    if not s:
        key = (len(P), id(items[0]) if items else 0)
        vocab = _VOC.get(key)
        if vocab is None:
            vocab = {w for p in P for w in p['any']['ws'] if len(w) >= 3 and not _DIG.search(w)}
            if len(_VOC) > 8:
                _VOC.clear()
            _VOC[key] = vocab
        T1 = []
        for t in T0:
            if len(t['w']) == 1 and not any(_fit_t(p['any'], t) for p in P):
                fix = _mend(t['w'][0], vocab)
                if fix:
                    t = dict(t, typo=[_qw(y) for y in fix])
            T1.append(t)
        if any(a is not b for a, b in zip(T1, T0)):
            s = run(T1, False)
        if not s and len(T0) > 1:                        # ("no such thing": not "thong", nothing)
            s = run(T0, True)
    return [items[i] for _, i in s]

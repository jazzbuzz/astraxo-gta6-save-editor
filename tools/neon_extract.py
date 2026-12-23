# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Extracts Neon Tide's vehicle, weapon and wardrobe data into engine/neon/ (Neon Tide is only read, never changed).

Neon Tide (GPL-3.0-or-later, https://github.com/NeonTideVI/neon-tide) keeps its data as Rust tables. This reads them as
text and writes:
  engine/neon/vehicles.json        every model Neon Tide knows: id, joaat hash, names, maker, class, picture (with its
                                   source and the credit label to show on it), special versions, and for each model it
                                   can build the whole build (spec, configuration, item, parts, police build, markings,
                                   rows) plus the vehicle-table constants of its builder
  engine/neon/weapons.json         weapons with kind and ammunition, stock kits, mods per slot, named finishes
  engine/neon/garments.json        garments (item hash, code, type name, cut, character, slot) and their tables
  engine/neon/outfit_presets.json  the whole outfits cloned from a game-written save
  engine/neon/pictures/vehicles/<model>.webp and pictures/CREDITS.txt (one row per picture), from two sources:
    - the GTA Wiki's GTA VI vehicle pictures: the GTA Wiki allowed the owner of this editor on 2026-12-01 to use them
      in this editor, on the condition that the GTA Wiki is credited, so each is labelled "via GTA Wiki" and its file
      page on the wiki (the link back the wiki's file pages ask for) is listed in CREDITS.txt. They show Grand Theft
      Auto VI, (c) Rockstar Games: not GPL, and not under CC BY-NC-SA 3.0, which is the licence of the wiki's text;
    - the pictures of the XenoKing save editor site's vehicle list: XenoKing allowed the owner of this editor on
      2026-12-01 to use them in this editor only, on the condition that XenoKing is credited, so each is labelled
      "via XenoKing" (not GPL, not CC).
    Withheld: a picture Neon Tide credits to more than one source (its terms and label would be unclear), the pictures
    in NOT_TAKEN (they do not show their model), a GTA Wiki picture whose row does not give its file page (a problem:
    its credit could not link back), and the SixStarMods thumbnails (no licence), which are never copied.
    Extra pictures: tools/neon_extra/vehicles/ is this editor's own folder, not part of Neon Tide. It holds pictures
    the owner of this editor asked for (from 2026-12-01 on) of models Neon Tide has no usable picture of, from the
    same two sources only (EXTRA_SITES), each named <model>.png or .jpg and credited by one row of the folder's
    _credits.txt, in the layout of Neon Tide's assets/vehicles/_credits.txt (GTA Wiki rows: model, vehicle, file on
    GTA Wiki, and that file's page https://gta.wiki/w/File:<file>; XenoKing rows, in their own section: model,
    vehicle, source URL). A picture there is used under the same permission as the others of its source: a GTA Wiki
    one (a GTA VI vehicle picture of the wiki's) with the GTA Wiki's, a XenoKing one with XenoKing's (that folder's
    _credits.txt says more).
    The pictures there are read after Neon Tide's: one is used only for a model that has no picture of Neon Tide's
    taken (one withheld stays withheld and listed), and is resized, converted, labelled and credited like the others
    of its source (read_extra). Without that folder the output is the same as before it existed.
  engine/neon/NOTICE.md            what came from Neon Tide (and from tools/neon_extra/), and the terms of each source
Every name has a source tag next to it (`name_src` and the like; legend in each file's _meta.sources) so that names
needing permission (OnlyMoisties, SixStarMods) can be filtered out; every picture has the label the page must show on
it (`picture_credit`; legend in vehicles.json's _meta.picture_sources). Weapon pictures are not made here:
tools/neon_weapon_pictures.py makes pictures/weapons/, which this tool never touches.
Deterministic: the same Neon Tide folder, extra folder and Pillow version give byte-identical files. A file is written
only when its bytes change, and pictures no longer produced are removed, so it can be run again at any time.
Usage: python tools/neon_extract.py [--neon <neon-tide folder>] [--extra <folder>] [--out <folder>] [--width 360]
                                    [--quality 72] [--no-pictures] [--check]
  --neon     Neon Tide's folder (default: the newest neon-tide-* folder next to this project)
  --extra    the folder of extra pictures, read from its vehicles/ (default: tools/neon_extra; none when missing); the
             files written name one outside this project only "<--extra folder>", never by its path on this computer
  --check    build everything in memory and list the files that would change; writes nothing (exit 1 when any would)
Standard library only; Pillow (with WebP) for the pictures, which are skipped without it. Exit 2 on a parse problem."""
import argparse, glob, hashlib, io, json, os, re, sys, textwrap, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, '..'))
NT_URL = 'https://github.com/NeonTideVI/neon-tide'
SRC = 'neon-save-editor/src'
PROBLEMS = []   # something in Neon Tide's files that could not be read as expected
NOTES = []      # facts worth knowing (pictures left out and why, ...)

SOURCES = {
    'neon': {'needs_permission': False,
             'what': "written or worked out by Neon Tide's authors; GPL-3.0-or-later like the rest of this data"},
    'id': {'needs_permission': False,
           'what': "the name is just the words of the game's own id, so it is free to use whichever list "
                   "Neon Tide took it from"},
    'community': {'needs_permission': False,
                  'what': 'community hash lists / in-game labels (public), as Neon Tide names them'},
    'durtyfree': {'needs_permission': None,
                  'what': 'DurtyFree/gta-vi-data-dumps (https://github.com/DurtyFree/gta-vi-data-dumps), public data '
                          'dump; its licence was not checked (no network): check before shipping'},
    'onlymoisties': {'needs_permission': True,
                     'what': 'OnlyMoisties/gta6-native-db (https://github.com/OnlyMoisties/gta6-native-db), used with '
                             'permission for Neon Tide only: ask OnlyMoisties before shipping'},
    'sixstarmods': {'needs_permission': True,
                    'what': 'SixStarMods vehicle list (https://sixstarmods.com/wiki/vehicles/), no licence stated: '
                            'version names are facts read from the game files, descriptions are their writing'},
    'saverift': {'needs_permission': None,
                 'what': 'vehicle generator and native vehicle catalog of Malygos and the SaveRift contributors '
                         '(also published in HTOS-web); terms not stated'},
    'htos': {'needs_permission': None,
             'what': 'HTOS-web community car library (https://github.com/Joshhooger/HTOS-web): cars players shared from '
                     'their saves; repository licence not checked'},
    'save': {'needs_permission': False, 'what': "read from saves the game wrote (facts of the game's data)"},
}
SOURCES_NOTE = ('A tag "a|b" means Neon Tide does not say which of the two a value came from: treat it as the stricter. '
                'needs_permission null = terms unknown.')

# Vehicle pictures (picture_source): whether this tool takes them, and the label the page must show on each one taken.
GTAWIKI_SITE = 'https://gta.wiki'
GTAWIKI_GRANTED = '2026-12-01'   # when the GTA Wiki allowed the owner of this editor to use its pictures, if credited
XENOKING_SITE = 'https://www.xenoverse2saveeditor.fun'
XENOKING_GRANTED = '2026-12-01'   # when XenoKing allowed the owner of this editor to use the pictures, if credited
PICTURE_SOURCES = {
    'gtawiki': {'taken': True, 'credit': 'via GTA Wiki',
                'what': f"GTA VI vehicle pictures from the GTA Wiki ({GTAWIKI_SITE}); used with the GTA Wiki's "
                        f'permission, given to the owner of this editor on {GTAWIKI_GRANTED} for this editor, on the '
                        "condition that the GTA Wiki is credited: show the label on every one, and keep each one's "
                        "file page on the wiki (the link back the wiki's file pages ask for) listed in "
                        'pictures/CREDITS.txt. They show Grand Theft Auto VI, (c) Rockstar Games. Not GPL, and not '
                        "under CC BY-NC-SA 3.0, which is the licence of the wiki's text: ask the GTA Wiki before "
                        'reusing them elsewhere'},
    'xenoking': {'taken': True, 'credit': 'via XenoKing',
                 'what': f'pictures from the vehicle list of the XenoKing save editor site ({XENOKING_SITE}, run by '
                         "XenoKing), which states no licence for them; used with XenoKing's permission, given to the "
                         f'owner of this editor on {XENOKING_GRANTED} for this editor only, on the condition that '
                         'XenoKing is credited: show the label on every one. Not GPL, not CC: not to be reused '
                         "elsewhere without XenoKing's permission"},
    'sixstarmods': {'taken': False, 'credit': None,
                    'what': "the game's own menu thumbnails as SixStarMods publishes them "
                            '(https://sixstarmods.com/wiki/vehicles/): no licence stated and no permission, so withheld'},
    'other': {'taken': False, 'credit': None, 'what': 'a site this tool does not know, so withheld'},
    'no credit line': {'taken': False, 'credit': None, 'what': 'Neon Tide does not say where it comes from, so withheld'},
}
PICTURE_CREDIT = {k: v['credit'] for k, v in PICTURE_SOURCES.items() if v['taken']}
PICTURE_NAMES = {'gtawiki': 'the GTA Wiki', 'xenoking': 'the XenoKing save editor site',
                 'sixstarmods': "SixStarMods' game thumbnails", 'other': 'other sites', 'no credit line': 'no credit line'}
# Pictures of a source this tool takes that it still leaves out, because they do not show their model: {picture name:
# (why, the first 16 hex digits of the SHA-256 of the picture in Neon Tide that was looked at)}. Listed with the reason
# in vehicles.json (_meta.picture_sources.<source>.not_taken), pictures/CREDITS.txt and NOTICE.md.
NOT_TAKEN = {
    'polmav': ('it mostly shows a speedboat; the police helicopter is cut off at the right edge', '99d5dfb416874c5d'),
}
# This editor's own extra vehicle pictures (read_extra): <EXTRA>/vehicles/<model>.png|.jpg and its _credits.txt. A
# picture there is taken only when its row's address starts with the address of its source here (no other site; a
# GTA Wiki row's must be the page of the file it names), and is then used under the same permission, label and credit
# as the other pictures of that source (PICTURE_SOURCES).
EXTRA = os.path.join(HERE, 'neon_extra')
EXTRA_SITES = {'gtawiki': GTAWIKI_SITE + '/', 'xenoking': XENOKING_SITE + '/'}


def problem(where, msg):
    PROBLEMS.append(f'{where}: {msg}')


def joaat(text):
    h = 0
    for b in text.encode('utf-8'):
        if 65 <= b <= 90:
            b += 32
        h = (h + b) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


_ESC = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', '\\': '\\', '"': '"', "'": "'"}


def rstr(s):
    """The text of a Rust string literal's inside."""
    out, i = [], 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            n = s[i + 1]
            if n == 'u' and s[i + 2:i + 3] == '{':
                j = s.index('}', i)
                out.append(chr(int(s[i + 3:j], 16)))
                i = j + 1
                continue
            out.append(_ESC.get(n, n))
            i += 2
            continue
        out.append(s[i])
        i += 1
    return ''.join(out)


def rnum(tok):
    return int(tok.replace('_', ''), 0)


def hexes(text):
    return [rnum(x) for x in re.findall(r'0x[0-9a-fA-F_]+', text)]


PIECES = {'<S>': r'"((?:[^"\\]|\\.)*)"', '<H>': r'(0x[0-9a-fA-F_]+)', '<N>': r'(0x[0-9a-fA-F_]+|\d[\d_]*)',
          '<B>': r'(true|false)', '<L>': r'\[([^\]]*)\]'}


def pat(template):
    for k, v in PIECES.items():
        template = template.replace(k, v)
    return template


class Rs:
    """One Rust source file of Neon Tide, read as text."""

    def __init__(self, root, rel):
        self.rel = rel
        with open(os.path.join(root, rel), encoding='utf-8') as f:
            self.text = f.read().replace('\r\n', '\n')
        self._consts = {}

    def block(self, const):
        m = re.search(r'^[ \t]*(?:pub )?const ' + const + r'\b[^\n]*=\s*&?\[[ \t]*\n', self.text, re.M)
        if not m:
            problem(self.rel, f'table {const} not found')
            return None
        end = self.text.find('\n];', m.end())
        return self.text[m.end():end if end >= 0 else len(self.text)]

    def rows(self, const, template):
        """Entries of table `const`, one per line: (groups, comment lines above it, comment after it)."""
        body = self.block(const)
        if body is None:
            return []
        rx = re.compile(r'^\s*' + pat(template) + r',?\s*(?://\s*(.*))?$')
        out, notes = [], []
        for line in body.split('\n'):
            s = line.strip()
            if not s or s.startswith('#['):
                continue
            if s.startswith('//'):
                notes.append(s[2:].strip())
                continue
            m = rx.match(line)
            if m:
                out.append((m.groups()[:-1], notes, m.groups()[-1]))
                notes = []
            else:
                problem(self.rel, f'{const}: line not understood: {s[:140]}')
        return out

    def const(self, name):
        """A simple constant: number, bool, string, or arrays/tuples of those (names of other constants resolved)."""
        if name in self._consts:
            return self._consts[name]
        m = re.search(r'^[ \t]*(?:pub )?const ' + name + r':[^=\n]*=\s*(.+?);[ \t]*(?://[^\n]*)?$', self.text, re.M)
        if not m:
            problem(self.rel, f'constant {name} not found')
            return None
        toks = re.findall(r'"(?:[^"\\]|\\.)*"|0x[0-9a-fA-F_]+|\d[\d_]*|[A-Za-z_]\w*|[\[\](),&]', m.group(1))
        pos = [0]

        def value():
            t = toks[pos[0]]
            pos[0] += 1
            if t == '&':
                return value()
            if t in '[(':
                items, close = [], ']' if t == '[' else ')'
                while toks[pos[0]] != close:
                    if toks[pos[0]] == ',':
                        pos[0] += 1
                        continue
                    items.append(value())
                pos[0] += 1
                return items
            if t.startswith('"'):
                return rstr(t[1:-1])
            if t in ('true', 'false'):
                return t == 'true'
            if t[0].isdigit():
                return rnum(t)
            return self.const(t)
        try:
            v = value()
        except (IndexError, ValueError) as e:
            problem(self.rel, f'constant {name} not understood ({e})')
            v = None
        self._consts[name] = v
        return v


def id_words(name, ident):
    """True when the name is only the words of the id (e.g. "Machete" for weaponspec_melee_machete_default)."""
    joined = ''.join(re.findall(r'[a-z0-9]+', name.lower()))
    tokens = [t for t in re.split(r'[_\s]+', ident.lower()) if t]
    for i in range(len(tokens)):
        acc = ''
        for t in tokens[i:]:
            acc += t
            if acc == joined:
                return True
            if len(acc) >= len(joined):
                break
    return False


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------- pictures' credits

def read_picture_credits(nt):
    """Model (picture name) -> list of (source kind, vehicle, file on GTA Wiki or '', page/url, the line)."""
    path = os.path.join(nt, 'assets', 'vehicles', '_credits.txt')
    if not os.path.exists(path):
        problem('assets/vehicles/_credits.txt', 'missing: no vehicle picture can be credited, none is taken')
        return {}
    return credit_rows(path)


def credit_rows(path):
    """The rows of a _credits.txt in Neon Tide's layout (tab-separated rows; a line without two tabs is text), as
    read_picture_credits returns them."""
    out = {}
    with open(path, encoding='utf-8') as f:
        for line in f.read().splitlines():
            fields = line.split('\t')
            if len(fields) < 3 or fields[0] == 'model':
                continue
            url = fields[-1].split(' ')[0]
            kind = ('gtawiki' if 'gta.wiki/' in url else 'xenoking' if 'xenoverse2saveeditor' in url
                    else 'sixstarmods' if 'sixstarmods.com' in url else 'other')
            out.setdefault(fields[0], []).append((kind, fields[1], fields[2] if len(fields) >= 4 else '', fields[-1], line))
    return out


def wiki_file_page(file):
    """The page of the file named `file` on the GTA Wiki: the link back that the credit of a GTA Wiki picture gives
    (the page column of pictures/CREDITS.txt)."""
    return f"{GTAWIKI_SITE}/w/File:{file.replace(' ', '_')}"


def gives_file_page(row):
    """True when a GTA Wiki row (as credit_rows returns it) names the file on GTA Wiki and gives that file's page as its
    page (wiki_file_page; %-escapes allowed): without it the picture's credit could not link back to its file page."""
    return bool(row[2]) and urllib.parse.unquote(row[3].split(' ')[0]).replace(' ', '_') == wiki_file_page(row[2])


def image_size(path):
    """(width, height) of a JPEG or PNG file, read from its header (no Pillow needed); None when not understood."""
    try:
        with open(path, 'rb') as f:
            data = f.read()
    except OSError:
        return None
    if data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR':
        return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
    i = 2 if data[:2] == b'\xff\xd8' else len(data)
    while i + 9 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker == 0xFF:
            i += 1
        elif 0xD0 <= marker <= 0xD9 or marker == 0x01:
            i += 2
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):   # start of frame: height, then width
            return int.from_bytes(data[i + 7:i + 9], 'big'), int.from_bytes(data[i + 5:i + 7], 'big')
        else:
            i += 2 + int.from_bytes(data[i + 2:i + 4], 'big')
    return None


def picture_plan(nt, credits):
    """Which pictures may be taken: {stem: its source, file, credit line fields and size} for the GTA Wiki and XenoKing
    ones, and {stem: kind} for the rest: other sources, more than one source ('a+b', so whose terms and label apply is
    unclear), the pictures in NOT_TAKEN and a GTA Wiki one whose row does not give its file page (a problem)."""
    folder = os.path.join(nt, 'assets', 'vehicles')
    stems = {}
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        stem, ext = os.path.splitext(f)
        if ext.lower() in ('.jpg', '.jpeg', '.png') and not stem.startswith('_'):
            if stem in stems:
                problem('assets/vehicles', f'two pictures for {stem}: {stems[stem]} and {f}; the first is used')
                continue
            stems[stem] = f
    taken, withheld = {}, {}
    for stem, f in stems.items():
        kinds = sorted({c[0] for c in credits.get(stem, [])})
        kind = '+'.join(kinds) if kinds else 'no credit line'
        usable = bool(PICTURE_SOURCES.get(kind, {}).get('taken'))
        if len(kinds) > 1:
            NOTES.append(f"picture {stem} is credited to {' and '.join(PICTURE_NAMES.get(k, k) for k in kinds)}: "
                         'withheld, since which one it is (and so its terms and label) is unclear')
        elif usable and stem in NOT_TAKEN:
            why, seen = NOT_TAKEN[stem]
            NOTES.append(f'picture {stem} ({PICTURE_NAMES[kind]}) left out: {why}' +
                         ('' if sha(os.path.join(folder, f)) == seen else
                          '; Neon Tide has another picture of it now: look at it again'))
            usable = False
        c = next((c for c in credits[stem] if c[0] == kind), None) if usable else None
        if c and kind == 'gtawiki' and not gives_file_page(c):   # its credit could not link back to its file page
            problem('assets/vehicles/_credits.txt', f'picture {stem} withheld: its GTA Wiki row does not give the page '
                                                     f"of its file on the wiki ({wiki_file_page(c[2] or '<file>')})")
            usable = False
        if not usable:
            withheld[stem] = kind
            continue
        taken[stem] = {'source': kind, 'file': f, 'path': os.path.join(folder, f), 'vehicle': c[1], 'wiki_file': c[2],
                       'page': c[3], 'url': c[3].split(' ')[0], 'size': image_size(os.path.join(folder, f))}
    for stem in sorted(set(credits) - set(stems)):
        NOTES.append(f'picture credit for {stem} but no picture file')
    for stem in sorted(set(NOT_TAKEN) - set(stems)):
        NOTES.append(f'NOT_TAKEN names {stem}, but Neon Tide has no picture of it')
    return taken, withheld


def withheld_why(stem, kind):
    """Why Neon Tide's picture `stem`, credited to `kind`, is withheld: a few words for NOTICE.md and CREDITS.txt."""
    if '+' in kind:
        return 'Neon Tide credits it to more than one source, so whose terms and label apply is unclear'
    if PICTURE_SOURCES.get(kind, {}).get('taken'):   # in NOT_TAKEN, or a GTA Wiki row without its file page
        return NOT_TAKEN[stem][0] if stem in NOT_TAKEN else ("Neon Tide's credit line does not give its file page on "
                                                              'the wiki, so its credit could not link back to it')
    return {'sixstarmods': 'no licence and no permission',
            'no credit line': 'Neon Tide does not say where it comes from'}.get(kind, 'a site this tool does not know')


def in_project(path):
    """A folder's path from the project's folder, with '/', when it is inside the project; None when it is not."""
    try:
        rel = os.path.relpath(path, PROJECT)
    except ValueError:   # on another drive
        return None
    return None if rel == '..' or rel.startswith('..' + os.sep) else rel.replace(os.sep, '/')


def read_extra(extra, taken):
    """This editor's extra pictures (<extra>/vehicles/, read after Neon Tide's): {picture name: as picture_plan's taken,
    plus extra=True and where (the folder as the texts name it)} for each picture there that has exactly one row in
    that folder's _credits.txt, at an address of the GTA Wiki or the XenoKing site (EXTRA_SITES; a GTA Wiki row's is
    the page of the file it names: gives_file_page), and no picture of Neon Tide's taken. Such a picture is used under
    the same permission as the others of its source (the GTA Wiki's or XenoKing's), and labelled and credited like
    them. Any other picture there is not used (a problem, or a note when Neon Tide's is taken). {} when the folder is
    missing."""
    folder = os.path.join(extra, 'vehicles')
    if not os.path.isdir(folder):
        return {}
    # The files written name the folder by its path in the project, and one outside it only "<--extra folder>/vehicles",
    # so that no path of this computer (its user's name, ...) goes into a file that ships; messages print the full path.
    rel = in_project(folder)
    where, here = rel or '<--extra folder>/vehicles', rel or folder.replace(os.sep, '/')
    path = os.path.join(folder, '_credits.txt')
    if os.path.exists(path):
        credits = credit_rows(path)
    else:
        credits = {}
        problem(here, '_credits.txt missing: no extra picture can be credited, none is taken')
    stems = {}
    for f in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(f)
        if ext.lower() in ('.jpg', '.jpeg', '.png') and not stem.startswith('_'):
            if stem in stems:
                problem(here, f'two pictures for {stem}: {stems[stem]} and {f}; the first is used')
                continue
            stems[stem] = f
    out = {}
    for stem, f in stems.items():
        rows = credits.get(stem, [])
        c = rows[0] if len(rows) == 1 else None
        if not (c and c[0] in EXTRA_SITES and c[3].startswith(EXTRA_SITES[c[0]]) and
                (c[0] != 'gtawiki' or gives_file_page(c))):
            problem(here, f'{f} not used: it needs exactly one row in _credits.txt, from the GTA Wiki '
                          f"({EXTRA_SITES['gtawiki']}: model, vehicle, file on GTA Wiki, and that file's page "
                          f"{wiki_file_page('<file>')}) or the XenoKing site "
                          f"({EXTRA_SITES['xenoking']}: model, vehicle, source)")
            continue
        if stem in taken:
            NOTES.append(f"extra picture {stem} not used: Neon Tide's picture of it "
                         f"({PICTURE_NAMES[taken[stem]['source']]}) is taken")
            continue
        out[stem] = {'source': c[0], 'file': f, 'path': os.path.join(folder, f), 'vehicle': c[1], 'wiki_file': c[2],
                     'page': c[3], 'url': c[3].split(' ')[0], 'size': image_size(os.path.join(folder, f)),
                     'extra': True, 'where': where}
    for stem in sorted(set(credits) - set(stems)):
        NOTES.append(f'extra picture credit for {stem} ({here}/_credits.txt) but no picture file')
    return out


# ------------------------------------------------------------------------------------------------------- vehicles

def split_year(s):
    m = re.match(r"^('\d\d) (.*)$", s)
    return (m.group(1), m.group(2)) if m else ('', s)


def read_labels(nt):
    """Neon Tide's earlier names of the models (assets/vehicles/_file names.txt), before the makers were added."""
    path = os.path.join(nt, 'assets', 'vehicles', '_file names.txt')
    labels = {}
    if not os.path.exists(path):
        NOTES.append('assets/vehicles/_file names.txt missing: no label (name without maker) per model')
        return labels
    with open(path, encoding='utf-8') as f:
        for line in f.read().splitlines():
            m = re.match(r'^(.*?\S)\s{2,}([A-Za-z0-9_]+)\.(?:png|jpg)\s*$', line)
            if m and m.group(1) not in ('Vehicle',) and 'one of these two' not in m.group(1):
                labels.setdefault(m.group(2), m.group(1))
    return labels


def build_vehicles(nt, taken, withheld):
    v, b = Rs(nt, f'{SRC}/vehicles.rs'), Rs(nt, f'{SRC}/builds.rs')
    p, s, ui = Rs(nt, f'{SRC}/presets.rs'), Rs(nt, f'{SRC}/save.rs'), Rs(nt, f'{SRC}/ui.rs')
    files = [v, b, p, s, ui]

    models = []
    for (h, i, n, c, road), _, _ in v.rows('MODELS', r'Model \{ hash: <H>, id: <S>, name: <S>, class: <S>, road: <B> \}'):
        m = {'hash': rnum(h), 'id': rstr(i), 'name': rstr(n), 'class': rstr(c), 'road': road == 'true'}
        if joaat(m['id']) != m['hash']:
            problem('vehicles.rs', f"MODELS: hash of {m['id']} is not joaat(id)")
        models.append(m)
    by_id = {m['id']: m for m in models}
    by_hash = {m['hash']: m for m in models}
    no_spec = [rstr(g[0]) for g, _, _ in v.rows('NO_SPEC', '<S>')]
    police_built = v.const('POLICE_BUILT') or []
    variants = v.const('VARIANTS') or []
    service = [tuple(rstr(x) for x in g) for g, _, _ in v.rows('SERVICE', r'\(<S>, <S>, <S>\)')]

    builds = {}
    for g, notes, _ in b.rows('BUILDS', r'Build \{ model: <H>, spec: <H>, config: <H>, item: <H>, air: <B>, sure: <B>, '
                                        r'preset: <N>, donor: <B>, parts: &<L> \}'):
        model, spec, config, item, air, sure, preset, donor, parts = g
        listed = [x for x in parts.split(',') if x.strip()]
        rec = {'model': rnum(model), 'spec': rnum(spec), 'config': rnum(config), 'item': rnum(item), 'air': air == 'true',
               'sure': sure == 'true', 'donor': donor == 'true', 'preset': rnum(preset), 'parts': hexes(parts)}
        if len(rec['parts']) != len(listed):
            problem('builds.rs', f'BUILDS: a part list of {model} has an entry that is not a hash')
        comment = ' '.join(notes)
        cid = re.match(r'([a-z0-9_]+): ', comment)
        if rec['model'] not in by_hash:
            problem('builds.rs', f'BUILDS: build for unknown model {model}')
        elif cid and cid.group(1) != by_hash[rec['model']]['id']:
            problem('builds.rs', f"BUILDS: comment {cid.group(1)} above the build of {by_hash[rec['model']]['id']}")
        k = comment.find('(')
        rec['note'] = comment[k:] if k >= 0 and '(shared car' not in comment else None
        if rec['model'] in builds:
            problem('builds.rs', f'BUILDS: two builds for {model}; the first is kept')
            continue
        builds[rec['model']] = rec

    police = {}
    for (model, parts), notes, _ in b.rows('POLICE', r'\(<H>, &<L>\)'):
        comment = ' '.join(notes)
        spec = re.search(r'\(([a-z0-9_]+_spec)\)', comment)
        tail = comment.split('):', 1)[1].strip() if '):' in comment else None
        police[rnum(model)] = {'spec_name': spec.group(1) if spec else None,
                               'spec': joaat(spec.group(1)) if spec else None, 'parts': hexes(parts),
                               'src': 'save', 'note': tail, 'markings': []}
    mod_rows = {}
    for (model, inner), _, _ in b.rows('MOD_ROWS', r'\(<H>, &<L>\)'):
        rows = [[rnum(i), rnum(sl), f == 'true'] for i, sl, f in re.findall(pat(r'\(<H>, <H>, <B>\)'), inner)]
        if len(rows) != inner.count('('):
            problem('builds.rs', f'MOD_ROWS: a row of {model} not understood')
        mod_rows[rnum(model)] = rows
    mk_block = re.search(r'pub const POLICE_MARKINGS[^=]*=\s*&\[(.*?)\n\)\];', b.text, re.S)
    if not mk_block:
        problem('builds.rs', 'POLICE_MARKINGS not found')
    else:
        found = 0
        for mm in re.finditer(r'\(\s*(0x[0-9a-fA-F_]+),\s*&\[(.*?)\]\s*,?\s*(?:\)|$)', mk_block.group(1) + '\n', re.S):
            for paint, name, about, bare in re.findall(pat(r'Markings \{\s*paint: <H>,\s*name: <S>,\s*about: <S>,'
                                                           r'\s*bare_roof: <B>,?\s*\}'), mm.group(2), re.S):
                found += 1
                entry = {'paint': rnum(paint), 'name': rstr(name), 'name_src': 'neon', 'about': rstr(about),
                         'about_src': 'neon', 'bare_roof': bare == 'true'}
                police.setdefault(rnum(mm.group(1)), {'spec_name': None, 'spec': None, 'parts': None, 'src': None,
                                                      'note': None, 'markings': []})['markings'].append(entry)
        if found != mk_block.group(1).count('Markings {'):
            problem('builds.rs', f"POLICE_MARKINGS: {found} of {mk_block.group(1).count('Markings {')} read")
    specials = {}
    for (model, preset, parts), notes, _ in b.rows('SPECIALS', r'Special \{ model: <H>, preset: <H>, parts: &<L> \}'):
        comment = ' '.join(notes)
        cm = re.match(r'([a-z0-9_]+): (?:special version [0-9a-f]{8} \(name not known\)|([a-z0-9_]+)), (\d+) parts, '
                      r'(.+?)\.?$', comment)
        pid = cm.group(2) if cm and cm.group(2) and joaat(cm.group(2)) == rnum(preset) else None
        if cm and cm.group(2) and not pid:
            problem('builds.rs', f'SPECIALS: comment id {cm.group(2)} does not hash to {preset}')
        rec = {'preset': rnum(preset), 'preset_id': pid, 'parts': hexes(parts), 'state': cm.group(4) if cm else None}
        if cm and int(cm.group(3)) != len(rec['parts']):
            problem('builds.rs', f'SPECIALS: {model}/{preset} says {cm.group(3)} parts, has {len(rec["parts"])}')
        specials.setdefault(rnum(model), []).append(rec)

    presets = {}
    preset_rows = p.rows('PRESETS', r'\(<S>, <S>, <S>, <S>\)')
    for (mid, pid, name, desc), _, _ in preset_rows:
        mid, pid, name, desc = rstr(mid), rstr(pid), rstr(name), rstr(desc)
        om = 'OnlyMoisties' in desc
        presets.setdefault(mid, []).append({
            'preset_id': pid, 'hash': joaat(pid), 'name': name, 'name_src': 'onlymoisties' if om else 'sixstarmods',
            'description': desc, 'description_src': 'neon' if om else 'sixstarmods', 'built_as': None, 'parts': None})

    groups = [(rstr(n), re.findall(r'"((?:[^"\\]|\\.)*)"', inner))
              for (n, inner), _, _ in ui.rows('CATALOG_GROUPS', r'\(<S>, &<L>\)')]

    # Spec and item names, for naming the hashes of a build.
    names = {}
    for m in models:
        for kind in ('base', 'police', 'taxi', 'lifeguard'):
            for n in (f"{m['id']}_{kind}_spec", f"vehiclespec_{m['id']}_{kind}_spec_item",
                      f"vehiclespec_{m['id']}_{kind}_spec"):
                names.setdefault(joaat(n), n)

    # Makers: what a model's name has in front of Neon Tide's earlier name for it (not a word of the model's id).
    labels = read_labels(nt)
    vocab = {}
    for m in models:
        lab = labels.get(m['id'])
        if not lab:
            continue
        rest, lrest = split_year(m['name'])[1], split_year(lab)[1]
        if rest.lower() != lrest.lower() and rest.lower().endswith(' ' + lrest.lower()):
            cand = rest[:len(rest) - len(lrest) - 1]
            if re.sub(r'[^a-z0-9]', '', cand.lower()) not in m['id']:
                vocab.setdefault(cand, []).append(m['id'])
    makers_by_len = sorted(vocab, key=lambda x: (-len(x), x))

    def maker_of(name):
        rest = split_year(name)[1]
        return next((mk for mk in makers_by_len if rest.startswith(mk + ' ')), None)

    def picture_of(stem):
        """picture, picture_source and picture_credit (the label to show on it) of the picture named `stem`."""
        got = taken.get(stem)
        return {'picture': f'pictures/vehicles/{stem}.webp' if got else None,
                'picture_source': got['source'] if got else withheld.get(stem),
                'picture_credit': PICTURE_CREDIT[got['source']] if got else None}

    out_models, n_named, n_build = [], 0, 0
    for m in sorted(models, key=lambda x: x['id']):
        lab = labels.get(m['id'])
        label_src = None if lab is None else ('id' if re.sub(r'[^a-z0-9]', '', lab.lower()) == re.sub(
            r'[^a-z0-9]', '', m['id']) else 'community')
        maker = maker_of(m['name'])
        if lab is None:
            name_src = 'onlymoisties|community'
        elif m['name'].lower() == lab.lower():
            name_src = label_src
        elif maker and not split_year(lab)[1].startswith(maker + ' '):
            name_src = 'onlymoisties'
        else:
            name_src = 'onlymoisties|community'
        maker_src = None if maker is None else (label_src if lab and split_year(lab)[1].startswith(maker + ' ')
                                                else name_src)
        bld = builds.get(m['hash'])
        rec = {'id': m['id'], 'hash': m['hash'], 'name': m['name'], 'name_src': name_src, 'label': lab,
               'label_src': label_src, 'maker': maker, 'maker_src': maker_src, 'class': m['class'],
               'class_src': 'durtyfree', 'group': next((g for g, cl in groups if m['class'] in cl), None),
               'road': m['road'], 'buildable': m['id'] not in no_spec and bld is not None,
               'police_built': m['id'] in police_built, 'police_look_only': None, **picture_of(m['id'])}
        rec['service'] = []
        for sid, kind, pic in service:
            if sid != m['id']:
                continue
            spec, item = f"{sid}_{kind}_spec", f"vehiclespec_{sid}_{kind}_spec_item"
            rec['service'].append({'kind': kind, 'spec_name': spec, 'spec': joaat(spec), 'item_name': item,
                                   'item': joaat(item), **picture_of(pic)})
        versions = [dict(x) for x in presets.pop(m['id'], [])]
        for sp in specials.get(m['hash'], []):
            hit = next((x for x in versions if x['hash'] == sp['preset']), None)
            if hit is None:
                hit = {'preset_id': sp['preset_id'], 'hash': sp['preset'], 'name': None, 'name_src': None,
                       'description': None, 'description_src': None, 'built_as': None, 'parts': None}
                versions.append(hit)
            hit.update({'built_as': 'special build', 'parts': sp['parts'], 'parts_src': 'save', 'state': sp['state']})
        if bld and bld['preset']:
            hit = next((x for x in versions if x['hash'] == bld['preset']), None)
            if hit is None:
                hit = {'preset_id': None, 'hash': bld['preset'], 'name': None, 'name_src': None, 'description': None,
                       'description_src': None, 'built_as': None, 'parts': None}
                versions.append(hit)
                NOTES.append(f"build of {m['id']} is special version {bld['preset']:08x}, which has no name")
            hit['built_as'] = 'stock build'
        rec['special_versions'] = versions
        n_named += sum(1 for x in versions if x['name'])
        if bld:
            n_build += 1
            item_name = names.get(bld['item'])
            rec['build'] = {
                'src': 'htos' if bld['donor'] else 'saverift', 'spec': bld['spec'], 'spec_name': names.get(bld['spec']),
                'config': bld['config'], 'item': bld['item'], 'item_name': item_name, 'air': bld['air'],
                'sure': bld['sure'], 'donor': bld['donor'], 'preset': bld['preset'] or None, 'note': bld['note'],
                'parts': bld['parts']}
        else:
            rec['build'] = None
        pol = police.pop(m['hash'], None)
        if pol and pol['src'] is None and pol['markings']:
            problem('builds.rs', f"POLICE_MARKINGS for {m['id']}, which has no police build")
        rec['police_build'] = pol
        rec['mod_rows'] = mod_rows.pop(m['hash'], None)
        out_models.append(rec)
    look_only = s.const('POLICE_LOOK_ONLY') or []
    for rec in out_models:
        rec['police_look_only'] = rec['id'] in look_only
    for h in police:
        problem('builds.rs', f'POLICE build for unknown model {h:08x}')
    for h in mod_rows:
        problem('builds.rs', f'MOD_ROWS for unknown model {h:08x}')
    for h in sorted(set(specials) - set(by_hash)):
        problem('builds.rs', f'SPECIALS for unknown model {h:08x}')
    orphans = [dict(x, model_id=mid) for mid in sorted(presets) for x in presets[mid]]
    if orphans:
        NOTES.append(f'{len(orphans)} special versions name a model id Neon Tide does not list '
                     f"({', '.join(sorted(presets))}): kept in presets_without_model")

    for sid, kind, pic in service:
        if sid not in by_id:
            problem('vehicles.rs', f'SERVICE names unknown model {sid}')
    for x in no_spec:
        if x not in by_id:
            NOTES.append(f'NO_SPEC lists {x}, which is not a model')

    columns = []
    for (key, cell, text), _, comment in s.rows('VEHICLE_COLUMNS', r'\(<S>, NewCell::(\w+)(?:\(<S>\))?\)'):
        columns.append({'key': rstr(key), 'cell': cell, 'value': rstr(text) if text is not None else None,
                        'comment': comment})
    words = [{'word': rstr(w), 'hash': rnum(h), 'word_src': 'neon'} for (w, h), _, _ in b.rows('NICK_WORDS', r'\(<S>, <N>\)')]
    keys = {k: s.const(k) for k in ('K_VEHICLES_BLOCK', 'K_VEHICLE_LIST', 'K_VEHICLE_KEY', 'K_VEHICLE_CRC',
                                     'K_VEHICLE_DATA', 'K_INV_VEHICLES', 'K_VEH_SAVE_KEYS', 'K_VEH_PRESETS')}
    trunk_item, trunk_slot = s.const('TRUNK_ITEM'), s.const('TRUNK_SLOT')
    builder = {
        'about': "Constants Neon Tide's builder uses to add a vehicle (builds.rs, vehicles.rs, save.rs).",
        'vehicle_columns': columns, 'keys': keys,
        'vehicle_limit': s.const('VEHICLE_LIMIT'), 'plate_len': s.const('PLATE_LEN'),
        'omitted_part': s.const('OMITTED_PART'), 'roof_bar': b.const('ROOF_BAR'),
        'police_shared': b.const('POLICE_SHARED'), 'police_item_seen': s.const('POLICE_ITEM_SEEN'),
        'police_look_only': look_only, 'nick_flying': b.const('NICK_FLYING'), 'nick_words': words,
        'registration_item': s.const('REGISTRATION_ITEM'),
        'wear_rows': [{'kind': k, 'item': i} for k, i in (s.const('WEAR_ROWS') or [])],
        'vehicle_basics': s.const('VEHICLE_BASICS'),
        'trunk_item': {'name': trunk_item, 'hash': joaat(trunk_item)} if trunk_item else None,
        'trunk_slot': {'name': trunk_slot, 'hash': joaat(trunk_slot)} if trunk_slot else None,
        'vehicle_storage': s.const('H_VEHICLE_STORAGE'), 'vehicle_pool': s.const('H_VEHICLE_POOL'),
        'variants': [{'hash': h, 'suffix': suf, 'model_id': next((f"{m['id']}{suf}" for m in models
                                                                   if joaat(f"{m['id']}{suf}") == h), None)}
                     for h, suf in variants],
        'no_spec': no_spec, 'police_built': police_built,
    }
    classes = {}
    for m in models:
        classes[m['class']] = classes.get(m['class'], 0) + 1
    holders = out_models + [x for r in out_models for x in r['service']]   # whatever has a picture field
    held = [r['id'] for r in out_models] + [pic for sid, _, pic in service if sid in by_id]   # their pictures' names
    extra = sorted({x for x in held if taken.get(x, {}).get('extra')})   # those shown from the extra folder
    picture_sources = {k: dict(v) for k, v in PICTURE_SOURCES.items()}
    for stem, kind in sorted(withheld.items()):
        if PICTURE_SOURCES.get(kind, {}).get('taken'):   # withheld although its source is taken: NOT_TAKEN
            picture_sources[kind].setdefault('not_taken', {})[stem] = withheld_why(stem, kind)
    counts = {
        'models': len(out_models), 'buildable': sum(1 for r in out_models if r['buildable']), 'builds': n_build,
        'builds_sure': sum(1 for r in out_models if r['build'] and r['build']['sure']),
        'builds_shared_cars': sum(1 for r in out_models if r['build'] and r['build']['donor']),
        'aircraft_builds': sum(1 for r in out_models if r['build'] and r['build']['air']),
        'special_versions': len(preset_rows), 'special_versions_named_on_models': n_named,
        'special_builds': sum(len(x) for x in specials.values()),
        'police_builds': sum(1 for r in out_models if r['police_build'] and r['police_build']['parts']),
        'police_markings': sum(len(r['police_build']['markings']) for r in out_models if r['police_build']),
        'service_specs': len(service),
        'with_picture': sum(1 for r in out_models if r['picture']),
        'with_picture_by_source': tally(r['picture_source'] for r in out_models if r['picture']),
        'buildable_with_picture': sum(1 for r in out_models if r['picture'] and r['buildable']),
        'buildable_without_picture': sum(1 for r in out_models if r['buildable'] and not r['picture']),
        'service_pictures': sum(1 for r in out_models for x in r['service'] if x['picture']),
        'picture_files': tally(s for _, s in sorted({(x['picture'], x['picture_source']) for x in holders
                                                     if x['picture']})),
        **({'extra_pictures': tally(taken[x]['source'] for x in extra)} if extra else {}),
        # Neon Tide's pictures withheld (by source), also when an extra picture stands in for one
        'pictures_withheld': tally(withheld[x] for x in held if x in withheld),
        'with_maker': sum(1 for r in out_models if r['maker']), 'makers': len(vocab),
        'name_src': tally(r['name_src'] for r in out_models), 'classes': dict(sorted(classes.items())),
    }
    doc = {'_meta': meta(nt, files, counts, [
        'Models are sorted by id. Hashes are joaat values as unsigned 32-bit integers.',
        'label: the name Neon Tide gave the model before maker names were added (assets/vehicles/_file names.txt); '
        'a fallback for name when name_src needs permission.',
        'maker: what the name has in front of that earlier name and is not a word of the model id; null when unknown.',
        'buildable: Neon Tide can add the model (it has a build and its spec name is public). build.sure: tested in '
        'the game by its source; build.donor: a car a player shared (may carry their paint/mods and version); '
        "build.air: an aircraft, whose vehicle-table row Neon Tide gives a car's item (it shows as \"Flying ...\").",
        'special_versions[].built_as: "stock build" when the model\'s build is that version, "special build" when '
        'its own part list (parts) is known; null: name only.',
        'picture: the picture of the model (pictures/vehicles/<name>.webp), from the GTA Wiki or from the XenoKing save '
        'editor site. picture_source: where it comes from; when picture is null, where the withheld one comes from '
        '("a+b": credited to more than one source, withheld), or null when Neon Tide has none. Terms and reasons per '
        'source: picture_sources; a picture withheld although its source is taken is listed with the reason in that '
        "source's not_taken.",
        'picture_credit: the label the page must show, visibly, on the picture wherever it shows it ("via GTA Wiki" or '
        '"via XenoKing": the GTA Wiki and XenoKing each allowed the use of their pictures in this editor only on that '
        'condition); null when there is no picture. service[] builds have the same three fields.'] + ([
        f"Extra pictures, not from Neon Tide: {', '.join(extra)}, from {taken[extra[0]]['where']}/ (this editor's own "
        'folder; credited in pictures/CREDITS.txt like the others): pictures the owner of this editor asked for, of '
        "models Neon Tide has no usable picture of. picture_source and picture_credit are the extra picture's; a "
        "withheld picture of Neon Tide's for the same model stays in its source's not_taken and in "
        'counts.pictures_withheld. counts.extra_pictures: how many, by source.'] if extra else []),
        {'picture_sources': picture_sources}),
        'catalog_groups': [{'name': n, 'name_src': 'neon', 'classes': cl} for n, cl in groups],
        'models': out_models, 'presets_without_model': orphans, 'builder': builder}
    return doc


def tally(values):
    out = {}
    for x in values:
        out[str(x)] = out.get(str(x), 0) + 1
    return dict(sorted(out.items()))


# -------------------------------------------------------------------------------------------------------- weapons

def build_weapons(nt):
    w = Rs(nt, f'{SRC}/weapons.rs')
    weapons = [(rstr(i), rstr(n)) for (i, n), _, _ in w.rows('WEAPONS', r'\(<S>, <S>\)')]
    ammo = [(rstr(i), rstr(n), rnum(full)) for (i, n, full), _, _ in w.rows('AMMO', r'\(<S>, <S>, <N>\)')]

    fn = re.search(r'pub fn kind\(id: &str\)[^{]*\{(.*?)\n\}', w.text, re.S)
    arms = []
    if fn:
        body = fn.group(1)
        arms = re.findall(r'^\s*(?:"([a-z]+)"|(_))(?: if rest\.starts_with\("([a-z_]+)"\))? => \("([^"]+)", '
                          r'(?:ammo\("([a-z_]+)"\)|None)\),', body, re.M)
        if len(arms) != body.count('=>'):
            problem('weapons.rs', f"kind(): {len(arms)} of {body.count('=>')} arms read")
    else:
        problem('weapons.rs', 'kind() not found: weapons get no kind')

    def kind_of(wid):
        rest = wid[len('weaponspec_'):] if wid.startswith('weaponspec_') else wid
        first = rest.split('_')[0]
        for tok, any_, guard, name, am in arms:
            if (any_ or tok == first) and (not guard or rest.startswith(guard)):
                return name, am or None
        return None, None

    stock = {}
    for (wid, kit, slot, parts, seen), _, _ in w.rows('STOCK', r'\(<S>, <H>, <H>, &<L>, <B>\)'):
        pairs = re.findall(pat(r'\(<H>, <H>\)'), parts)
        if len(pairs) != parts.count('('):
            problem('weapons.rs', f'STOCK: a part of {rstr(wid)} not understood')
        stock[rstr(wid)] = (rnum(kit), rnum(slot), [(rnum(a), rnum(c)) for a, c in pairs], seen == 'true')
    mods = {}
    for (wid, slot, sname, part, pname, seen), _, _ in w.rows('MODS', r'\(<S>, <H>, <S>, <H>, <S>, <B>\)'):
        mods.setdefault(rstr(wid), []).append({'slot': rnum(slot), 'slot_name': rstr(sname), 'slot_name_src': 'neon',
                                               'part': rnum(part), 'name': rstr(pname), 'name_src': 'neon',
                                               'seen': seen == 'true'})
    slots = {rnum(h): rstr(n) for (h, n), _, _ in w.rows('SLOTS', r'\(<H>, <S>\)')}
    kits = [(rnum(h), rstr(i), rstr(n)) for (h, i, n), _, _ in w.rows('KITS', r'\(<H>, <S>, <S>\)')]
    for h, i, n in kits:
        if joaat(i) != h:
            problem('weapons.rs', f'KITS: {i} does not hash to {h:08x}')

    # Which weapon a finish belongs to: Neon Tide's finishes() (weapons.rs), ported.
    def family(spec):
        rest = spec[len('weaponspec_'):] if spec.startswith('weaponspec_') else spec
        return rest[:-len('_default')] if rest.endswith('_default') else rest

    def kind2(spec):
        return '_'.join(family(spec).split('_')[:2])

    def last(text):
        parts = text.split()
        return parts[-1].lower() if parts else ''

    def owner(kit_id, kit_name):
        rest = kit_id[len('weaponkit_'):] if kit_id.startswith('weaponkit_') else kit_id
        same = [x for x in weapons if rest.startswith(kind2(x[0]) + '_')]

        def longest(of):
            best = None
            for x in of:   # the last of equals, as Rust's max_by_key
                if rest.startswith(family(x[0]) + '_') and (best is None or len(family(x[0])) >= len(family(best[0]))):
                    best = x
            return best[0] if best else None
        named = [x for x in same if last(x[1]) == last(kit_name)]
        if len(named) == 1:
            return named[0][0]
        if len(named) > 1:
            return longest(named) or longest(same)
        return longest(same)

    owners = {h: owner(i, n) for h, i, n in kits}
    for name, want in re.findall(r'assert_eq!\(owner\("((?:[^"\\]|\\.)*)"\), \["([^"]+)"\]\);', w.text):
        got = sorted({owners[h] for h, i, n in kits if n == rstr(name) and '_bonus_' not in i and owners[h]})
        if got != [want]:
            problem('weapons.rs', f'finish {rstr(name)}: port gives {got}, Neon Tide\'s test says {want}')

    confirmed = set()
    try:
        with open(os.path.join(nt, 'CHANGELOG.md'), encoding='utf-8') as f:
            cm = re.search(r"weapons go by the game's names \(([^)]*)\)", f.read())
        if cm:
            confirmed = {' '.join(x.split()) for x in cm.group(1).split(',')}
    except OSError:
        pass
    if not confirmed:
        NOTES.append("CHANGELOG.md: the list of weapon names taken from OnlyMoisties was not found")

    kinds = []
    for _, _, _, name, am in arms:
        k = next((x for x in kinds if x['kind'] == name), None)
        if k is None:
            k = {'kind': name, 'kind_src': 'neon', 'ammo': []}
            kinds.append(k)
        if am and am not in k['ammo']:
            k['ammo'].append(am)
    out = []
    for wid, name in weapons:
        kind, am = kind_of(wid)
        src = 'onlymoisties' if name in confirmed else 'id' if id_words(name, wid) else 'onlymoisties|community'
        st = stock.pop(wid, None)
        kit_id = f"weaponkit_{family(wid)}_001"
        rec = {'id': wid, 'hash': joaat(wid), 'name': name, 'name_src': src, 'kind': kind, 'kind_src': 'neon',
               'ammo': am, 'stock': None, 'mods': mods.pop(wid, []), 'finishes': []}
        if st:
            rec['stock'] = {'kit': st[0], 'kit_id': kit_id if joaat(kit_id) == st[0] else None, 'kit_slot': st[1],
                            'seen': st[3], 'src': 'save' if st[3] else 'community',
                            'parts': [{'part': a, 'slot': c, 'slot_name': slots.get(c),
                                       'slot_name_src': 'neon' if c in slots else None} for a, c in st[2]]}
        for h, i, n in kits:
            if owners[h] == wid:
                rec['finishes'].append({'kit': h, 'kit_id': i, 'name': n, 'name_src': 'onlymoisties',
                                        'paid_edition': '_bonus_' in i})
        out.append(rec)
    for wid in list(stock) + list(mods):
        problem('weapons.rs', f'STOCK/MODS for {wid}, which is not in WEAPONS')
    loose = [{'kit': h, 'kit_id': i, 'name': n, 'name_src': 'onlymoisties', 'paid_edition': '_bonus_' in i}
             for h, i, n in kits if owners[h] is None]
    for x in loose:
        if not x['paid_edition']:
            problem('weapons.rs', f"finish {x['name']} ({x['kit_id']}) belongs to no weapon")
    counts = {'weapons': len(out), 'kinds': len(kinds), 'ammo': len(ammo),
              'stock_kits': sum(1 for x in out if x['stock']),
              'stock_kits_seen': sum(1 for x in out if x['stock'] and x['stock']['seen']),
              'mods': sum(len(x['mods']) for x in out), 'mods_seen': sum(1 for x in out for m in x['mods'] if m['seen']),
              'weapons_with_mods': sum(1 for x in out if x['mods']), 'part_slot_names': len(slots),
              'finishes': len(kits), 'finishes_paid_edition': sum(1 for _, i, _ in kits if '_bonus_' in i),
              'finishes_on_a_weapon': sum(len(x['finishes']) for x in out),
              'name_src': tally(x['name_src'] for x in out)}
    doc = {'_meta': meta(nt, [w], counts, [
        'Weapons in Neon Tide\'s order (by id). hash = joaat(id), the weapon\'s item in a save.',
        'kind and ammo: Neon Tide\'s kind() of the id; ammo is the id of the ammunition shared by that kind.',
        'stock: how Neon Tide builds the weapon (kit weaponkit_<weapon>_001 with the regular part of each slot); '
        'seen = exactly this kit is in a game-written save, else a trial.',
        'mods: every other part of the weapon in the hash database (paid-edition parts left out); seen = seen on '
        'this weapon in a game-written save.',
        'finishes: the game\'s named kits, given to a weapon the way Neon Tide does; paid_edition ones are not '
        'offered by Neon Tide.',
        'Names that are only the words of the id are tagged id; the names Neon Tide\'s CHANGELOG lists as '
        'OnlyMoisties\' are tagged onlymoisties; the rest come from OnlyMoisties or community lists.']),
        'kinds': kinds,
        'ammo': [{'id': i, 'hash': joaat(i), 'name': n, 'name_src': 'neon', 'full_load': full} for i, n, full in ammo],
        'part_slots': [{'hash': h, 'name': n, 'name_src': 'neon'} for h, n in sorted(slots.items())],
        'weapons': out, 'finishes_without_weapon': loose}
    return doc


# ------------------------------------------------------------------------------------------------ garments, outfits

CHARACTERS = {'fr1': (0, 'Lucia'), 'mr1': (1, 'Jason')}


def build_wardrobe(nt):
    g, o, c = Rs(nt, f'{SRC}/garments.rs'), Rs(nt, f'{SRC}/outfit_presets.rs'), Rs(nt, f'{SRC}/closet.rs')
    garments = [(rnum(i), rnum(sl), rstr(code)) for (i, sl, code), _, _ in g.rows('GARMENTS', r'\(<H>, <H>, <S>\)')]
    details = {rstr(k): rstr(v) for (k, v), _, _ in g.rows('DETAILS', r'\(<S>, <S>\)')}
    types = [(rstr(k), rstr(v)) for (k, v), _, _ in g.rows('TYPES', r'\(<S>, <S>\)')]
    slots = [(rnum(h), rstr(n), comment) for (h, n), _, comment in g.rows('SLOTS', r'\(<H>, <S>\)')]
    type_name = dict(types)
    type_src = {k: ('id' if id_words(v, k) or id_words(' '.join(reversed(v.split())), k) else 'neon|onlymoisties')
                for k, v in types}
    group_of = {h: n for h, n, _ in slots}
    order = []
    for _, n, _ in slots:
        if n not in order:
            order.append(n)

    out = []
    for item, slot, code in garments:
        parts = code.split('_')
        if len(parts) != 4 or parts[1] not in CHARACTERS:
            problem('garments.rs', f'GARMENTS: code {code} is not <type>_<fr1|mr1>_<style>_<colour>')
            continue
        if joaat(f'garment_s01_{code}') != item:
            problem('garments.rs', f'GARMENTS: garment_s01_{code} does not hash to {item:08x}')
        if parts[0] not in type_name:
            problem('garments.rs', f'GARMENTS: type {parts[0]} has no name')
        cut = details.get(code.rsplit('_', 1)[0])
        out.append({'item': item, 'code': code, 'code_src': 'community|onlymoisties', 'type': parts[0],
                    'name': type_name.get(parts[0]), 'name_src': type_src.get(parts[0]),
                    'character': CHARACTERS[parts[1]][1], 'body': parts[1], 'style': int(parts[2]),
                    'colour': int(parts[3]), 'cut': cut, 'cut_src': 'durtyfree' if cut else None, 'slot': slot,
                    'group': group_of.get(slot, 'Other')})
    by_item = {x['item']: x for x in out}
    for k in details:
        if not any(x['code'].startswith(k + '_') for x in out):
            NOTES.append(f'cut for style {k}, which no garment has')

    slot_rows = []
    for h, n, comment in slots:
        sid = comment if comment and comment.startswith('slotid_') else None
        if sid and joaat(sid) != h:
            problem('garments.rs', f'SLOTS: {sid} does not hash to {h:08x}')
            sid = None
        slot_rows.append({'hash': h, 'group': n, 'group_src': 'neon', 'slot_id': sid})
    counts = {'garments': len(out), 'lucia': sum(1 for x in out if x['body'] == 'fr1'),
              'jason': sum(1 for x in out if x['body'] == 'mr1'), 'with_cut': sum(1 for x in out if x['cut']),
              'types': len(types), 'type_name_src': tally(type_src.values()), 'cuts': len(details),
              'slots': len(slots), 'groups': len(order)}
    gdoc = {'_meta': meta(nt, [g], counts, [
        "Garments in Neon Tide's order (by code). item = joaat('garment_s01_' + code), the item in a save; the code "
        'is <type>_<fr1 Lucia | mr1 Jason>_<style>_<colour>.',
        'name is the name of the garment\'s type (Neon Tide\'s way of naming a garment: no shop names are public); '
        'cut is the cut of its style from the clothing model names.',
        'Neon Tide took 60 of the 160 type names and 280 garment codes from OnlyMoisties without saying which: '
        'type names that are only the words of the code are tagged id, the rest neon|onlymoisties.',
        'group: the heading Neon Tide shows the garment under, from its slot (groups lists them in screen order).']),
        'groups': order, 'slots': slot_rows,
        'types': [{'code': k, 'name': v, 'name_src': type_src[k]} for k, v in types],
        'cuts': [{'style': k, 'cut': v, 'cut_src': 'durtyfree'} for k, v in details.items()],
        'garments': out}

    preset_slots = {rnum(a): rnum(b) for (a, b), _, _ in o.rows('PRESET_SLOTS', r'\(<H>, <H>\)')}
    raw = []
    for (ch, name, detail, kits), notes, _ in o.rows('OUTFIT_PRESETS', r'OutfitPreset \{ character: <N>, name: <S>, '
                                                                     r'detail: <S>, kits: &<L> \}'):
        pairs = [(rnum(a), rnum(b)) for a, b in re.findall(pat(r'\(<H>, <H>\)'), kits)]
        if len(pairs) != kits.count('('):
            problem('outfit_presets.rs', 'OUTFIT_PRESETS: a garment of an outfit not understood')
        src = re.search(r'outfit ([0-9a-f]{8}) of the source save', ' '.join(notes))
        raw.append((rnum(ch), rstr(name), rstr(detail), pairs, int(src.group(1), 16) if src else None))

    def rank(group):
        return order.index(group) if group in order else len(order)

    def summary(ch, kits):
        """What Neon Tide's Wardrobe calls an outfit without a name (wardrobe_ui.rs outfit_summary)."""
        if not kits:
            return 'Empty'
        named = next((r for r in raw if r[0] == ch and r[1] and r[3] == kits), None)
        if named:
            return named[1]
        if len(kits) > 12:
            return f'Full set · {len(kits)} garments'
        words = sorted((rank(by_item[i]['group']), by_item[i]['name'] or by_item[i]['type'])
                       for i, _ in kits if i in by_item)
        uniq = []
        for wd in words:
            if not uniq or uniq[-1][1] != wd[1]:
                uniq.append(wd)
        return ', '.join(x[1] for x in uniq[:3]) if uniq else f'{len(kits)} garments'

    presets = []
    for n, (ch, name, detail, kits, src) in enumerate(raw):
        rows = []
        for item, state in kits:
            gm = by_item.get(item)
            slot = gm['slot'] if gm else preset_slots.get(item)
            rows.append({'item': item, 'state': state, 'code': gm['code'] if gm else None, 'slot': slot,
                         'group': group_of.get(slot, 'Other') if slot is not None else None})
        presets.append({'index': n, 'character': ['Lucia', 'Jason'][ch] if ch in (0, 1) else None,
                        'character_index': ch, 'name': name or None, 'name_src': 'neon' if name else None,
                        'detail': detail or None, 'detail_src': 'neon' if detail else None,
                        'summary': summary(ch, kits), 'summary_src': 'neon', 'source_outfit': src,
                        'kits_src': 'save', 'kits': rows})
    counts = {'presets': len(presets), 'lucia': sum(1 for x in presets if x['character_index'] == 0),
              'jason': sum(1 for x in presets if x['character_index'] == 1),
              'named': sum(1 for x in presets if x['name']),
              'garments_listed': sum(len(x['kits']) for x in presets),
              'garments_in_catalog': sum(1 for x in presets for k in x['kits'] if k['code']),
              'garments_without_slot': sum(1 for x in presets for k in x['kits'] if k['slot'] is None)}
    odoc = {'_meta': meta(nt, [o, c], counts, [
        'Whole outfits Neon Tide cloned from the saved outfits of one game-written save (source_outfit = that '
        "outfit's key there). kits: the outfit's IncludedKits as (item, state), in the save's order.",
        'name/detail: Neon Tide\'s own words (null when it names the outfit from its garments: summary does that '
        'the way Neon Tide does).',
        'Saved outfits: PlayerAppearance $0x9653b39d > per character $0x32fe6867 (key joaat player_lucia / '
        'player_jason) > PlayerSavedOutfits $0x05d6ce7c, IncludedKits $0xfb5bb20d (kit $0x65121749, state '
        '$0x3eaddcd7), ActiveOutfitSlot $0x6a7e136d (closet.rs).']),
        'state_default': c.const('STATE_DEFAULT'), 'outfit_max': c.const('OUTFIT_MAX'),
        'keys': {k: c.const(k) for k in ('K_CLOTHING', 'K_WEAR_STATUS', 'K_APPEARANCE', 'K_PER_CHARACTER',
                                          'K_SAVED_OUTFITS', 'K_INCLUDED_KITS', 'K_KIT_NAME', 'K_STATE_NAME',
                                          'K_ACTIVE', 'K_PREFERRED')},
        'presets': presets,
        'preset_slots': [{'item': a, 'slot': b} for a, b in sorted(preset_slots.items())]}
    return gdoc, odoc


# ------------------------------------------------------------------------------------------------------- output

def meta(nt, files, counts, notes, more=None):
    """A file's _meta; `more` (vehicles.json: picture_sources) goes after the legend of the source tags."""
    return {'generator': 'tools/neon_extract.py', 'neon_tide': {'version': NT_VERSION, 'url': NT_URL,
                                                                'licence': 'GPL-3.0-or-later'},
            'source_files': {f.rel: sha(os.path.join(nt, f.rel)) for f in files},
            'sources': SOURCES, 'sources_note': SOURCES_NOTE, **(more or {}), 'counts': counts, 'notes': notes}


def scalar(v):
    return not isinstance(v, (dict, list))


def dump(obj, indent=0):
    """JSON with one key per line, but scalar lists and flat objects on one line."""
    pad, inner = ' ' * indent, ' ' * (indent + 1)
    if isinstance(obj, dict):
        if not obj:
            return '{}'
        if all(scalar(v) or (isinstance(v, list) and all(scalar(x) for x in v)) for v in obj.values()) and \
                len(json.dumps(obj, ensure_ascii=False)) <= 200:
            return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        items = [f'{inner}{json.dumps(k, ensure_ascii=False)}: {dump(v, indent + 1)}' for k, v in obj.items()]
        return '{\n' + ',\n'.join(items) + '\n' + pad + '}'
    if isinstance(obj, list):
        if all(scalar(x) for x in obj) and (not any(isinstance(x, str) for x in obj) or
                                             len(json.dumps(obj, ensure_ascii=False)) <= 160):
            return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        return '[\n' + ',\n'.join(inner + dump(x, indent + 1) for x in obj) + '\n' + pad + ']'
    return json.dumps(obj, ensure_ascii=False)


def to_bytes(doc):
    return (dump(doc) + '\n').encode('utf-8')


def find_neon(arg):
    if arg:
        return os.path.abspath(arg)
    found = glob.glob(os.path.join(os.path.dirname(PROJECT), 'neon-tide-*'))
    found = [f for f in found if os.path.isdir(os.path.join(f, *SRC.split('/')))]
    if not found:
        sys.exit('Neon Tide not found next to the project: pass --neon <folder>')
    return max(found, key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f))])


def pictures(taken, width, quality):
    """WebP bytes of each picture taken (GTA Wiki and XenoKing, Neon Tide's and extra alike: resized to `width` when
    wider, never enlarged), or None when Pillow (with WebP) is missing."""
    try:
        from PIL import Image, features
    except ImportError:
        NOTES.append('Pillow is not installed: pictures were not built (pip install Pillow)')
        return None
    if not features.check('webp'):
        NOTES.append('this Pillow has no WebP support: pictures were not built')
        return None
    lanczos = getattr(getattr(Image, 'Resampling', Image), 'LANCZOS')
    out = {}
    for stem, info in sorted(taken.items()):
        with Image.open(info['path']) as im:
            im = im.convert('RGB')
            if im.width > width:
                im = im.resize((width, max(1, round(im.height * width / im.width))), lanczos)
            im.info = {}
            buf = io.BytesIO()
            im.save(buf, 'WEBP', quality=quality, method=6)
        out[f'pictures/vehicles/{stem}.webp'] = buf.getvalue()
    return out


def resize_words(infos, width):
    """How pictures() resized these pictures, from their sizes in Neon Tide (image_size)."""
    sizes = [i['size'] for i in infos]
    if not sizes or None in sizes:
        return f'Any of them wider than {width} pixels was resized to {width} pixels wide.'
    wider = sum(1 for w, _ in sizes if w > width)
    if wider == 0:
        return (f'They are all {sizes[0][0]} x {sizes[0][1]} pixels' if len(set(sizes)) == 1 else
                f'None of them is wider than {width} pixels') + ', so none was resized.'
    if wider == len(sizes):
        return f'All of them were wider, so all were resized to {width} pixels wide.'
    were, rest = 'was' if wider == 1 else 'were', len(sizes) - wider   # one can be an extra picture (read_extra)
    return (f'{wider} of them {were} wider and {were} resized to {width} pixels wide; the other {rest} '
            f"{'keeps its' if rest == 1 else 'keep their'} size.")


def vehicle_words(stem, text):
    """The vehicle column of CREDITS.txt: Neon Tide's name for the picture, or the model id when that name carries
    Neon Tide's old note "(one of these two vehicle models)", which says it did not know which of two pictures the name
    is (read_labels skips those lines too)."""
    return stem[:1].upper() + stem[1:] if 'one of these two' in text else text


def extra_lines(infos, site):
    """The lines of CREDITS.txt on the extra pictures (read_extra) among one section's pictures, `infos`; [] when it
    has none."""
    stems = sorted(s for s, i in infos.items() if i.get('extra'))
    if not stems:
        return []
    one = len(stems) == 1
    it, names = 'it' if one else 'them', ', '.join(s + '.webp' for s in stems)
    wiki = infos[stems[0]]['source'] == 'gtawiki'
    return textwrap.wrap(
        f"Extra: {names} {'is' if one else 'are'} not from Neon Tide. The owner of this "
        f"editor asked for {it}, for {'a model' if one else 'models'} Neon Tide has no usable picture of; "
        f"tools/neon_extract.py takes {it} from {infos[stems[0]]['where']}/ (as {site} serves {it}), and "
        f"{'its source line is' if one else 'their source lines are'} in that folder's _credits.txt." +
        (f" {'It is' if one else 'They are'} used with the GTA Wiki's permission above, labelled and listed like the "
         'others.' if wiki else ''),
        115, break_long_words=False, break_on_hyphens=False)


def credits_text(taken, withheld, credits, width, quality):
    """pictures/CREDITS.txt: the GTA Wiki section, then the XenoKing section (one row per picture, the extra pictures
    among them), then the pictures withheld although credited to a source taken here, with the reason."""
    wiki = {s: i for s, i in taken.items() if i['source'] == 'gtawiki'}
    xeno = {s: i for s, i in taken.items() if i['source'] == 'xenoking'}
    wiki_extra = sum(1 for i in wiki.values() if i.get('extra'))
    lines = textwrap.wrap(
        'pictures/vehicles/ holds vehicle pictures from two sources, each used with its own permission, one table '
        f"each below: {len(wiki)} from the GTA Wiki (used with the GTA Wiki's permission, in this editor: not "
        f'CC BY-NC-SA, not GPL) and {len(xeno)} from the XenoKing save editor site (used with '
        "XenoKing's permission, in this editor only: not CC BY-NC-SA, not GPL).",
        115, break_long_words=False, break_on_hyphens=False) + [''] if xeno else []
    when, label = GTAWIKI_GRANTED, PICTURE_CREDIT['gtawiki']
    lines += [
        f'The {len(wiki)} vehicle pictures in the table below come from the GTA Wiki ({GTAWIKI_SITE}).' if xeno else
        f'Vehicle pictures in pictures/vehicles/ come from the GTA Wiki ({GTAWIKI_SITE}).',
        'Permission: the GTA Wiki gave the owner of this editor permission to use its GTA VI vehicle pictures in this',
        f'editor on {when}, on the condition that the GTA Wiki is credited. Every one of these pictures is shown with',
        f'a "{label}" label (picture_credit in vehicles.json), and its file page on the wiki is listed in the page',
        "column of the table below: the link back that the wiki's file pages ask for.",
        "These pictures are NOT under this project's GPL licence, nor under CC BY-NC-SA 3.0, which is the licence of",
        "the wiki's text, not of these game pictures. The permission covers this editor: ask the GTA Wiki before",
        'using them anywhere else.']
    ones = 'one' if wiki_extra == 1 else 'ones'
    lines += textwrap.wrap(
        f'Adapted: Neon Tide resized them and converted them to JPEG (all but the extra {ones} below); '
        f'tools/neon_extract.py converted them all to WebP (quality {quality}), which resizes a picture wider than '
        f'{width} pixels to {width} pixels wide and never enlarges one.', 115) if wiki_extra else [
        'Adapted: Neon Tide resized them and converted them to JPEG; tools/neon_extract.py converted them to WebP',
        f'(quality {quality}), which resizes a picture wider than {width} pixels to {width} pixels wide and never '
        'enlarges one.']
    lines += [
        resize_words(wiki.values(), width) + ' Nothing else was changed.',
        'The pictures show Grand Theft Auto VI, (c) Rockstar Games.',
        f'Source lines: Neon Tide {NT_VERSION} ({NT_URL}), assets/vehicles/_credits.txt.',
        *extra_lines(wiki, 'the GTA Wiki'),
        '',
        'picture\tmodel\tvehicle\tfile on GTA Wiki\tpage']
    for stem, info in sorted(wiki.items()):
        vehicle = vehicle_words(stem, info['vehicle'])
        lines.append(f"{stem}.webp\t{stem}\t{vehicle}\t{info['wiki_file']}\t{info['page']}")
    if xeno:
        site, when, label = XENOKING_SITE, XENOKING_GRANTED, PICTURE_CREDIT['xenoking']
        lines += [
            '',
            f'The {len(xeno)} vehicle pictures below do not come from the GTA Wiki and are not under its licence.',
            f'They come from the vehicle list of the XenoKing save editor site ({site}),',
            "which is run by XenoKing and names each file after the model's hash. The site states no licence for them.",
            f'Permission: XenoKing gave the owner of this editor permission to use them in this editor on {when},',
            f'on the condition that XenoKing is credited. Every one of these pictures is shown with a "{label}" label',
            '(picture_credit in vehicles.json).',
            "These pictures are NOT under this project's GPL licence, nor under CC BY-NC-SA: the permission covers this",
            "editor only, and they may not be reused elsewhere without XenoKing's permission.",
            f'Adapted: tools/neon_extract.py converted them to WebP (quality {quality}) the same way as the GTA Wiki',
            f'pictures, which resizes a picture wider than {width} pixels to {width} pixels wide and never enlarges one.',
            resize_words(xeno.values(), width) + ' Nothing else was changed.',
            'The pictures show Grand Theft Auto VI, (c) Rockstar Games.',
            f'Source lines: Neon Tide {NT_VERSION} ({NT_URL}), assets/vehicles/_credits.txt.',
            *extra_lines(xeno, 'the XenoKing site'),
            '',
            'picture\tmodel\tvehicle\tsource']
        for stem, info in sorted(xeno.items()):
            lines.append(f"{stem}.webp\t{stem}\t{vehicle_words(stem, info['vehicle'])}\t{info['url']}")
    held = [(s, k) for s, k in sorted(withheld.items()) if '+' in k or PICTURE_SOURCES.get(k, {}).get('taken')]
    if held:
        instead = [s for s, _ in held if taken.get(s, {}).get('extra')]   # shown with an extra picture instead
        lines += ['',
                  'Not used: Neon Tide credits these pictures to a source used here, but this tool leaves them out.',
                  *([f"{', '.join(instead)} {'has an extra picture' if len(instead) == 1 else 'have extra pictures'} "
                     'instead (see Extra above).'] if instead else []),
                  '',
                  'model\tvehicle\tsource\twhy']
        for stem, kind in held:
            for c in credits[stem]:
                lines.append(f"{stem}\t{vehicle_words(stem, c[1])}\t{c[3].split(' ')[0]}\t{withheld_why(stem, kind)}")
    return ('\n'.join(lines) + '\n').encode('utf-8')


def notice_text(nt, veh, wea, gar, out, taken, withheld, width, quality):
    vc, wc, gc, oc = veh['_meta']['counts'], wea['_meta']['counts'], gar['_meta']['counts'], out['_meta']['counts']
    weap_pics = len([f for f in os.listdir(os.path.join(nt, 'assets', 'weapons'))
                     if not f.startswith('_')]) if os.path.isdir(os.path.join(nt, 'assets', 'weapons')) else 0
    tags = '\n'.join(f"| `{k}` | {'yes' if v['needs_permission'] else 'no' if v['needs_permission'] is False else 'unknown'} "
                     f"| {v['what']} |" for k, v in SOURCES.items())
    models, files = veh['models'], tally(i['source'] for i in taken.values())

    def used_on(source):
        """Where the pictures of one source are used, e.g. '208 models, 11 police builds'."""
        builds = tally(x['kind'] for r in models for x in r['service'] if x['picture'] and x['picture_source'] == source)
        return ', '.join([f"{sum(1 for r in models if r['picture'] and r['picture_source'] == source)} models"] +
                         [f'{n} {k} builds' for k, n in builds.items()])
    model_pics = {r['picture'] for r in models if r['picture']}
    both = sorted({x['picture'].rsplit('/', 1)[1] for r in models for x in r['service']
                   if x['picture'] in model_pics})
    pics = ' and '.join(f'{n} from {PICTURE_NAMES[k]} ({used_on(k)})' for k, n in files.items())
    if both:
        pics += f"; {', '.join(both)} {'is' if len(both) == 1 else 'are'} both a model's and a service build's"
    site, when, label = GTAWIKI_SITE, GTAWIKI_GRANTED, PICTURE_CREDIT['gtawiki']
    wiki = f"""- **Vehicle pictures**: the GTA VI vehicle pictures of the **GTA Wiki** ({site}; `picture_source`
  `gtawiki`), used **with the GTA Wiki's permission**, given to the owner of this editor on {when} on the
  condition that the GTA Wiki is credited: every one must be shown with a visible **"{label}"** label
  (`picture_credit` in `vehicles.json`), and each one's file page on the wiki (the link back the wiki's file pages
  ask for) is listed in `pictures/CREDITS.txt`, which must travel with the pictures. They show Grand Theft Auto VI,
  (c) Rockstar Games, and are **not** under the GPL, nor under CC BY-NC-SA 3.0, which is the licence of the wiki's
  text, not of these game pictures. The permission is for this editor: ask the GTA Wiki before reusing them
  elsewhere. Adapted here (resized, WebP)."""
    xeno = f"""
- **More vehicle pictures**: {files['xenoking']} pictures from the vehicle list of the **XenoKing save editor site**
  ({XENOKING_SITE}, run by XenoKing; `picture_source` `xenoking`), which states no licence for
  them. They are used **with XenoKing's permission**, given to the owner of this editor on {XENOKING_GRANTED} on the
  condition that XenoKing is credited: every one must be shown with a visible **"{PICTURE_CREDIT['xenoking']}"** label
  (`picture_credit` in `vehicles.json`). The permission is for this editor only: these pictures are **not** under the
  GPL nor CC BY-NC-SA, and may not be reused elsewhere without XenoKing's permission. Converted to WebP like the GTA
  Wiki ones; each one's source line is in `pictures/CREDITS.txt`.""" if files.get('xenoking') else ''
    groups = {}   # (source, why) -> the pictures withheld for that reason
    for stem, kind in sorted(withheld.items()):
        groups.setdefault((kind, withheld_why(stem, kind)), []).append(stem)
    rows = ''
    for (kind, why), stems in groups.items():
        names = ' and '.join(PICTURE_NAMES.get(k, k) for k in kind.split('+'))
        row = (f"- {', '.join(stems)}" + ('' if kind == 'no credit line' else f', from {names}') + f': {why}' +
               (" (the SixStarMods thumbnails are the game's own menu pictures, published with no licence)"
                if kind == 'sixstarmods' else '') + '.')
        rows += '\n' + textwrap.fill(row, 118, initial_indent='  ', subsequent_indent='    ', break_on_hyphens=False)
    withheld_line = (f"- **{len(withheld)} vehicle pictures withheld**: those models have `picture: null`, and "
                     "`picture_source` says where the withheld\n  one comes from (legend: `_meta.picture_sources` in "
                     "`vehicles.json`, where a picture withheld although its source is\n  used is listed under that "
                     f"source's `not_taken`):{rows}\n") if withheld else ''
    # The extra pictures (read_extra), which are not Neon Tide's: nothing below is said when there are none.
    extra = sorted(s for s, i in taken.items() if i.get('extra'))
    extra_intro, pics_from, extra_section = '', '`assets/vehicles/*.jpg`, credited in `pictures/CREDITS.txt`', ''
    if extra:
        one, where = len(extra) == 1, taken[extra[0]]['where']
        listed, what = ', '.join(extra), 'One vehicle picture' if one else f'{len(extra)} vehicle pictures'
        extra_intro = '\n' + textwrap.fill(
            f"{what} ({listed}) {'does' if one else 'do'} not come from Neon Tide but from this editor's own "
            f'`{where}/`: see "Extra vehicle pictures" below.', 118, break_long_words=False, break_on_hyphens=False)
        pics_from = (f"`assets/vehicles/*.jpg`; {listed} from `{where}/` (not Neon Tide's); credited in "
                     '`pictures/CREDITS.txt`')
        used = ', '.join(f"{s} ({PICTURE_NAMES[taken[s]['source']]})" for s in extra)
        extra_section = '## Extra vehicle pictures (not from Neon Tide)\n\n' + textwrap.fill(
            f"`{where}/` is this editor's own folder of vehicle pictures: pictures the owner of this editor asked for, "
            'of models Neon Tide has no usable picture of, from the GTA Wiki or the XenoKing save editor site only, '
            "each credited by a row of the folder's `_credits.txt` (in the layout of Neon Tide's). "
            "`tools/neon_extract.py` reads it after Neon Tide's pictures and uses a picture there only for a model "
            "with no picture of Neon Tide's; it is converted to WebP, labelled (`picture_credit`) and credited in "
            '`pictures/CREDITS.txt` like the other pictures of its source. A GTA Wiki picture there (one of the '
            "wiki's GTA VI vehicle pictures) is used with the GTA Wiki's permission, like the others; a XenoKing one "
            f"is used with XenoKing's permission, like the others. Used now: {used}.",
            118, break_long_words=False, break_on_hyphens=False) + '\n\n'
        instead = [s for s in sorted(withheld) if s in extra]   # shown with an extra picture instead
        if instead:
            one = len(instead) == 1
            shows = 'shows an extra picture' if one else 'show extra pictures'
            withheld_line = textwrap.fill(
                f"- **{len(withheld)} vehicle pictures withheld**: those models have `picture: null`, and "
                '`picture_source` says where the withheld one comes from (legend: `_meta.picture_sources` in '
                '`vehicles.json`, where a picture withheld although its source is used is listed under that '
                f"source's `not_taken`); {', '.join(instead)} {shows} instead (above), and "
                f"{'its' if one else 'their'} `picture_source` is the extra picture's source:",
                118, subsequent_indent='  ', break_long_words=False, break_on_hyphens=False) + f'{rows}\n'
    return f"""# Neon Tide data in engine/neon

The files in this folder, except `pictures/weapons/`, are generated by `tools/neon_extract.py` from the source code of
**Neon Tide {NT_VERSION}** ({NT_URL}),
a GTA VI save editor by the Neon Tide contributors, licensed under the **GNU General Public License v3.0 or later**.
They are taken from that program's source (its Rust tables and asset lists) and stay under the GPL-3.0-or-later;
keep this notice with them. Run the tool again to rebuild them; do not edit them by hand.
The vehicle pictures are the exception: they are not under the GPL. Their terms are below and in `pictures/CREDITS.txt`,
and the page must show each picture's credit label (`picture_credit` in `vehicles.json`) on it.{extra_intro}

| File | What | From Neon Tide's |
|---|---|---|
| `vehicles.json` | {vc['models']} vehicle models: id, joaat hash, names, maker, class, picture; {vc['special_versions']} named special versions; {vc['builds']} builds ({vc['builds_sure']} tested by their source, {vc['builds_shared_cars']} shared cars), {vc['special_builds']} special-version builds, {vc['police_builds']} police builds with {vc['police_markings']} markings; the builder's vehicle-table constants | `vehicles.rs`, `builds.rs`, `presets.rs`, `save.rs` (constants), `ui.rs` (catalog groups), `assets/vehicles/_file names.txt` (earlier names) |
| `weapons.json` | {wc['weapons']} weapons with kind and ammunition, {wc['stock_kits']} stock kits ({wc['stock_kits_seen']} seen in game-written saves), {wc['mods']} mods, {wc['part_slot_names']} part-slot names, {wc['finishes']} named finishes, {wc['ammo']} ammunition kinds | `weapons.rs`, `CHANGELOG.md` (which names are OnlyMoisties') |
| `garments.json` | {gc['garments']} garments (Lucia {gc['lucia']}, Jason {gc['jason']}), {gc['types']} garment types, {gc['cuts']} cuts, {gc['slots']} wardrobe slots | `garments.rs` |
| `outfit_presets.json` | {oc['presets']} whole outfits (Lucia {oc['lucia']}, Jason {oc['jason']}; {oc['named']} with a name) and the saved-outfit keys | `outfit_presets.rs`, `closet.rs` |
| `pictures/vehicles/*.webp` | {len(taken)} vehicle pictures, at most {width} px wide, WebP quality {quality}: {pics}; each with the credit label to show on it (`picture_credit`) | {pics_from} |

## Sources Neon Tide credits (its CREDITS.md and asset credits), and their terms

Each name in the JSON files carries a source tag (`name_src`, `label_src`, `description_src`, ...). Ship a name only
when its source allows it.

- **Vehicle builds**: the vehicle generator and native vehicle catalog of **Malygos and the SaveRift contributors**
  (tag `saverift`), and the community car library of **HTOS-web** (https://github.com/Joshhooger/HTOS-web, tag `htos`,
  `build.donor` = true: a car a player shared, which may carry their paint, mod-shop parts and version). Neon Tide states
  no terms for either.
- **Clothing cuts, vehicle ids and classes**: **DurtyFree/gta-vi-data-dumps**
  (https://github.com/DurtyFree/gta-vi-data-dumps, tag `durtyfree`): a public data dump; check its repository licence
  before shipping (not checked here: no network).
- **In-game names of weapons, weapon finishes and vehicles (with their maker), 280 garments, 60 garment types and one
  special version**: **OnlyMoisties/gta6-native-db** (https://github.com/OnlyMoisties/gta6-native-db, tag
  `onlymoisties`), "used with their permission" **for Neon Tide**. That permission is Neon Tide's, not ours: ask
  OnlyMoisties before shipping anything tagged `onlymoisties` (or `...|onlymoisties`). `label` gives a vehicle name
  without that source where Neon Tide had one.
- **Names and descriptions of vehicle special versions**: the **SixStarMods vehicle list**
  (https://sixstarmods.com/wiki/vehicles/, tag `sixstarmods`): no licence stated. The names are facts read from the
  game's files; the descriptions are their writing: ask them, or write our own descriptions.
{wiki}{xeno}
- **Outfit presets and the "seen" flags of weapon kits and mods**: read by Neon Tide from saves the game wrote (tag
  `save`).
- Everything else (kinds, slot and group names, outfit names, police markings' names, earlier vehicle names made from
  ids) was written by Neon Tide's authors (tag `neon`) or is just the game id's own words (tag `id`).

{extra_section}## Not taken

- **Weapon pictures** (`assets/weapons`, {weap_pics} files, GTABase.com): not taken by this tool. `pictures/weapons/` is
  made separately by `tools/neon_weapon_pictures.py`, which states their terms in `pictures/weapons/CREDITS.txt`.
{withheld_line}- The ammunition and healing icons (game-icons.net, CC BY 3.0), Neon Tide's logo, portraits and other artwork.
- Nothing of Save Garage.

## Source tags

{SOURCES_NOTE}

| Tag | Needs permission | What |
|---|---|---|
{tags}

Grand Theft Auto, its names, characters and artwork are the property of Rockstar Games and Take-Two Interactive.
Neither Neon Tide nor this editor is made or endorsed by them.
""".encode('utf-8')


def main():
    global NT_VERSION
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--neon')
    ap.add_argument('--extra', default=EXTRA)
    ap.add_argument('--out', default=os.path.join(PROJECT, 'engine', 'neon'))
    ap.add_argument('--width', type=int, default=360)
    ap.add_argument('--quality', type=int, default=72)
    ap.add_argument('--no-pictures', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    nt = find_neon(a.neon)
    try:
        with open(os.path.join(nt, 'neon-save-editor', 'Cargo.toml'), encoding='utf-8') as f:
            NT_VERSION = re.search(r'^version\s*=\s*"([^"]+)"', f.read(), re.M).group(1)
    except (OSError, AttributeError):
        NT_VERSION = os.path.basename(nt)
        problem('Cargo.toml', 'version not found')
    print(f'Neon Tide {NT_VERSION}: {nt}')

    credits = read_picture_credits(nt)
    taken, withheld = picture_plan(nt, credits)
    taken.update(read_extra(os.path.abspath(a.extra), taken))   # after Neon Tide's: only where none of its is taken
    veh = build_vehicles(nt, taken, withheld)
    used = {m['id'] for m in veh['models']} | {x['picture'].rsplit('/', 1)[1][:-5] for m in veh['models']
                                                for x in m['service'] if x['picture']}
    for stem in sorted(set(taken) - used):
        NOTES.append(f"{'extra ' if taken[stem].get('extra') else ''}picture {stem} "
                     f"({PICTURE_NAMES[taken[stem]['source']]}) belongs to no model: not taken")
        del taken[stem]
    wea = build_weapons(nt)
    gar, out = build_wardrobe(nt)
    files = {'vehicles.json': to_bytes(veh), 'weapons.json': to_bytes(wea), 'garments.json': to_bytes(gar),
             'outfit_presets.json': to_bytes(out),
             'pictures/CREDITS.txt': credits_text(taken, withheld, credits, a.width, a.quality),
             'NOTICE.md': notice_text(nt, veh, wea, gar, out, taken, withheld, a.width, a.quality)}
    pics = None if a.no_pictures else pictures(taken, a.width, a.quality)
    if pics is not None:
        files.update(pics)

    changed, same, removed = [], 0, []
    for rel, data in sorted(files.items()):
        path = os.path.join(a.out, *rel.split('/'))
        try:
            with open(path, 'rb') as f:
                old = f.read()
        except OSError:
            old = None
        if old == data:
            same += 1
            continue
        changed.append(rel)
        if not a.check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(data)
    if pics is not None:
        folder = os.path.join(a.out, 'pictures', 'vehicles')
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if f.endswith('.webp') and f'pictures/vehicles/{f}' not in files:
                removed.append(f'pictures/vehicles/{f}')
                if not a.check:
                    os.remove(os.path.join(folder, f))

    vc, wc, gc, oc = (d['_meta']['counts'] for d in (veh, wea, gar, out))
    print(f"vehicles: {vc['models']} models, {vc['buildable']} buildable ({vc['builds_sure']} sure, "
          f"{vc['builds_shared_cars']} shared cars, {vc['aircraft_builds']} aircraft), {vc['special_versions']} special "
          f"versions ({vc['special_builds']} with own parts), {vc['police_builds']} police builds, "
          f"{vc['police_markings']} markings, {vc['service_specs']} service specs, {vc['with_maker']} with a maker "
          f"({vc['makers']} makers); names: {vc['name_src']}")
    print(f"weapons: {wc['weapons']} ({wc['kinds']} kinds), {wc['stock_kits']} stock kits ({wc['stock_kits_seen']} "
          f"seen), {wc['mods']} mods on {wc['weapons_with_mods']} weapons ({wc['mods_seen']} seen), "
          f"{wc['part_slot_names']} slot names, {wc['finishes']} finishes ({wc['finishes_on_a_weapon']} on a weapon, "
          f"{wc['finishes_paid_edition']} paid edition), {wc['ammo']} ammo; names: {wc['name_src']}")
    print(f"garments: {gc['garments']} (Lucia {gc['lucia']}, Jason {gc['jason']}, {gc['with_cut']} with a cut), "
          f"{gc['types']} types {gc['type_name_src']}, {gc['cuts']} cuts, {gc['slots']} slots")
    print(f"outfit presets: {oc['presets']} (Lucia {oc['lucia']}, Jason {oc['jason']}, {oc['named']} named), "
          f"{oc['garments_listed']} garments listed, {oc['garments_in_catalog']} in the catalog")
    size = sum(len(v) for k, v in files.items() if k.endswith('.webp'))
    by, terms = tally(i['source'] for i in taken.values()), {'gtawiki': "the GTA Wiki's permission, this editor",
                                                             'xenoking': "XenoKing's permission, this editor only"}
    print(f"pictures: {len(taken)}" + (f" ({size / 1048576:.2f} MB as WebP)" if pics else ' (not built)') + ': ' +
          ', '.join(f'{n} from {PICTURE_NAMES[k]} ({terms.get(k, k)}; label "{PICTURE_CREDIT[k]}")'
                    for k, n in by.items()) +
          f"; on {vc['with_picture']} models ({vc['buildable_with_picture']} of {vc['buildable']} buildable) and "
          f"{vc['service_pictures']} service builds; withheld {len(withheld)}: {tally(withheld.values())}")
    extra = sorted(s for s, i in taken.items() if i.get('extra'))
    if extra:
        print(f"extra pictures (not Neon Tide's) from {taken[extra[0]]['where']}/: " +
              ', '.join(f"{s} ({PICTURE_NAMES[taken[s]['source']]})" for s in extra))
    verb = 'would change' if a.check else 'written'
    print(f"{len(changed)} files {verb}, {same} unchanged" + (f", {len(removed)} stale pictures "
                                                             f"{'would be ' if a.check else ''}removed" if removed else ''))
    for rel in changed[:20] + removed[:20]:
        print('  ' + rel)
    for n in NOTES:
        print('note: ' + n)
    for p in PROBLEMS:
        print('PROBLEM: ' + p)
    if PROBLEMS:
        sys.exit(2)
    if a.check and (changed or removed):
        sys.exit(1)


NT_VERSION = '?'

if __name__ == '__main__':
    main()

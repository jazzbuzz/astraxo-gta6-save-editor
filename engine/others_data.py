# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Lists of other people as data files, not code (2026-12-23, 2.2.0). The owner: "We need to protect our sources. Whatever by Xeno
or whoever, we just credit them. We don't put everything like photos online on the sources, just the basic coding source of the tool."

engine/others/<name>.json holds the lists that other people made or let us use (Mic Scripts' six.mics.dev, XENO's list via XenoKing,
GTABase's characters page, Kerosene, the players' lists posted in our Discord): they ship beside the program like its pictures, and the
public source leaves them out (tools/export_source.py; tools/get_pictures.py takes them out of the newest release). The modules that held
them (engine/npc_card_data.py, ...) are now a few lines that call load() and give the same names as before, so their users stay as they
were. A missing file gives empty lists and one plain line, never an error: the editor works without them, it knows less then.

The file: {"about": [the credit lines of the list], "names": {NAME: value}}. JSON has no tuple, set or dict with other keys than text,
so those are written as {"$t": [...]}, {"$f": [...]} (frozenset), {"$s": [...]} (set), {"$d": [[key, value], ...]} and {"$b": base64}
(bytes): load() gives back exactly the objects the module had (tools/others_check.py compares them object by object)."""
import base64
import json
import os
import sys


def folder():
    """engine/others; in a built program the data is under _MEIPASS\\engine\\others (as car_editor._base)."""
    base = getattr(sys, '_MEIPASS', None)
    return os.path.join(base, 'engine', 'others') if base else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'others')


# the modules that load a list of others: {module: (its file in engine/others, the names it gives)}
LISTS = {'npc_card_data': ('npc_card', ('LOOKS', 'STORY', 'WHERE')), 'npc_codes_data': ('npc_codes', ('MODELS', 'ALONE')),
         'animals_data': ('animals', ('XENO_PARTS', 'XENO_NPC', 'SAVES', 'ANY', 'WORN', 'WHEEL', 'OUTFIT', 'LOOK')),
         'sitepieces_data': ('sitepieces', ('SHA', 'DATA_Z')), 'crowd_data': ('crowd', ('PEOPLE',)),
         'allparts_data': ('allparts', ('PLACES', 'STATES', 'MAPS', 'TONES', 'NAMES', 'CARDS', 'NEAR', 'CLOSED')),
         'allpeople_data': ('allpeople', ('CODES', 'GROUPS', 'PEOPLE', 'FACES', 'OUTFITS', 'IDEAS', 'LOOKS', 'BODIES')),
         'npcindexdata': ('npcindex', ('PEOPLE', 'PIECES', 'OUTFIT_SEEN', 'COUNTS')), 'barber_more': ('barber_more', ('BEARDS',)),
         'headcodes_data': ('headcodes', ('PLACE', 'EYES')), 'wornfix_data': ('worn_fix', ('SWAP',))}
# lists with a reader of their own, not the form below: {file in engine/others: the module that reads it}
OWN = {'moreshapes.json': 'moreshapes', 'drawings.bin': 'drawings', 'rig.bin': 'moreshapes', 'inks.json': 'inks', 'inkplaces.json': 'moreshapes', 'inkmap.bin': 'moreshapes',
       'prints.json': 'moreshapes', 'chrome.json': 'allparts', 'partcolours.json': 'moreshapes', 'customs.json': 'customs', 'customs.bin': 'customs',
       'chains.json': 'chains', 'chains.bin': 'chains'}
FOLDER = None           # tests set another folder here before a data module is imported (engine/test_others_data.py)
MISSING = []            # the names whose file was missing or unreadable in this run
_KEYS = ('$t', '$f', '$s', '$d', '$b')


def _back(o):
    if len(o) == 1:
        k = next(iter(o))
        if k in _KEYS:
            v = o[k]
            if k == '$t':
                return tuple(v)
            if k == '$f':
                return frozenset(v)
            if k == '$s':
                return set(v)
            if k == '$d':
                return {a: b for a, b in v}
            return base64.b64decode(v)
    return o


def missing(name, e, ext='.json'):
    """A list that is not here (or can not be read): noted once in MISSING, with one plain line on stderr."""
    MISSING.append(name)
    try:
        print('Astra XO: the list %s is not here (%s); that part shows less. python tools/get_pictures.py brings it.'
              % ('engine/others/%s%s' % (name, ext), type(e).__name__), file=sys.stderr, flush=True)
    except (AttributeError, OSError, ValueError):       # a built program without a console has no stderr
        pass


def load(name, **empty):
    """{NAME: value} of engine/others/<name>.json; every name of `empty` is there (its empty value when the file has no such name
    or is missing). A missing or broken file: the empty values and one plain line on stderr."""
    path = os.path.join(FOLDER or folder(), name + '.json')
    try:
        with open(path, encoding='utf-8') as f:
            got = json.load(f, object_hook=_back)['names']
    except (OSError, ValueError, KeyError, TypeError) as e:
        missing(name, e)
        got = {}
    out = dict(empty)
    out.update(got)
    return out


def lazy(module, name, **empty):
    """A module's __getattr__ (PEP 562) that reads engine/others/<name>.json at the first use of one of its names, not at the
    import: the editor imports some of these modules at its start, and reading a JSON file is slower than a compiled module.
    (2026-12-23: measured, "import app" stayed as fast as before only this way.)"""
    def get(attr):
        if attr not in empty:
            raise AttributeError('module %r has no attribute %r' % (module, attr))
        mod = sys.modules[module]
        mod.__dict__.update(load(name, **empty))       # from now on the names are plain module names
        return mod.__dict__[attr]
    return get


def _to(o):
    if isinstance(o, dict):
        if all(isinstance(k, str) and k not in _KEYS for k in o):
            return {k: _to(v) for k, v in o.items()}
        return {'$d': [[_to(k), _to(v)] for k, v in o.items()]}
    if isinstance(o, tuple):
        return {'$t': [_to(x) for x in o]}
    if isinstance(o, (set, frozenset)):
        return {'$f' if isinstance(o, frozenset) else '$s': [_to(x) for x in sorted(o, key=repr)]}
    if isinstance(o, list):
        return [_to(x) for x in o]
    if isinstance(o, bytes):
        return {'$b': base64.b64encode(o).decode('ascii')}
    if o is None or isinstance(o, (str, int, float, bool)):
        return o
    raise TypeError('engine/others: %s cannot be written' % type(o).__name__)


def dump(name, names, about, out=None):
    """Writes engine/others/<name>.json (or `out`): about = the list's credit lines, names = {NAME: value}. One name a line."""
    path = out or os.path.join(folder(), name + '.json')
    rows = ['{"about": %s,' % json.dumps(list(about), ensure_ascii=False), ' "names": {']
    keys = list(names)
    for i, k in enumerate(keys):
        rows.append('  %s: %s%s' % (json.dumps(k), json.dumps(_to(names[k]), ensure_ascii=False, separators=(',', ':')),
                                    ',' if i < len(keys) - 1 else ''))
    rows.append('}}')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.part', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')
    os.replace(path + '.part', path)
    return path


def head(text):
    """The credit lines of a generated module's text: its first comment lines and its docstring, as they stand."""
    rows, out, i = text.split('\n'), [], 0
    while i < len(rows) and (rows[i].startswith('#') or not rows[i].strip()):
        if rows[i].strip() and not rows[i].startswith('# -*-'):
            out.append(rows[i])
        i += 1
    if i < len(rows) and rows[i].startswith(('"""', "'''")):
        q, first = rows[i][:3], i
        while i < len(rows):
            out.append(rows[i])
            if q in (rows[i][3:] if i == first else rows[i]):     # the line that closes the docstring
                break
            i += 1
    return out


def from_source(name, text, out=None):
    """For the generators in tools/: `text` is the module they used to write (only data, written by them); its names go into
    engine/others/<name>.json instead, with its comment lines and docstring as "about". The module in engine/ stays the loader."""
    ns = {}
    exec(compile(text, '<%s>' % name, 'exec'), ns)        # our own generated data, never a file of someone else
    names = {k: v for k, v in ns.items() if k.isupper() and not k.startswith('_')}
    return dump(name, names, head(text), out)

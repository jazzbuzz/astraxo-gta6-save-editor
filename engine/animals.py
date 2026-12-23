# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""MONSTERS AND ANIMALS (2026-12-22; the owner: "Anything that can fit the character, even animal heads if they can fit the character,
put them on. Literally everything in the game", and his key rule: codes exact and proven, nothing may break a save).

One list of every animal, monster and mascot thing this PC knows, each with whether it can be put on, why not, and which writer of this
editor puts it on. READ ONLY: nothing here writes a save, and there is no new way of writing. A row that can go on names an EXISTING writer
and the exact change it takes ('how'); that writer checks everything again when the save is prepared.

KINDS (row 'kind') and their writers
  look    a monster look (characters.looks() kind 'monster', 16): Character Swap, the change {'src': 'characters', 'inv', 'idx': 0,
          'value': 0, 'newValue': 1, 'now', 'look', 'clothes'} ('now' is the save's, filled by offer(b)).
  wheel   a mascot head on the item wheel's mask list (maskwheel.OURS: wolf, orange, cat): /api/patch 'maskWheel' [{'inv', 'put'}].
          A player showed them working on Jason on a PS5 (maskwheel module text); on Lucia they clip.
  outfit  a mascot or animal costume as a whole outfit of the game's Saved Outfits list: the change {'src': 'named', 'inv', 'idx': 0,
          'value', 'newValue', 'pick': [n]}; 'anyway' adds 'allow': [n] (the page's existing "Add anyway"). The game's own Mascot outfit
          (n 4) and the costume looks of story_looks.json; 'drops' lists the pieces a player's PS5 was seen to drop (maskwheel.NOT_OFFERED,
          neon_outfits.NOT_SHOWN): the outfit goes on, those pieces will not show.
  piece   a shop piece: Wear it now, /api/patch 'wearNow' [{'inv', 'on': [[kit, state]]}], only where wear_now says yes (why None).
          The others are rows with state 'no' (wear_now's reason, mostly npc_only: no shop sells it and there is no drawing data, so
          the game would not draw it); 'also' names the rows that bring the same piece another way (the wheel, a costume outfit).
  head, body, eyes, teeth, hat, extra   XENO's animal parts (animals_data.XENO_PARTS, 575 pieces, 1,240 codes; his 269 "animal head
          codes" are the head codes): state 'no', why 'no_record' (none has the game's drawing record on this PC, none is in our NPC
          tables, no save scanned holds one; the game draws a look's piece only from its drawing record, so the code alone shows
          nothing) and 'animal_rig' (they are pieces of an animal built from head, body, eyes and teeth for its own animal body; the
          same animal's body piece is in the list too). npc_ids' "Use anyway" would take such a code as a head: see the report.
  npc     XENO's demon and alien mixes (animals_data.XENO_NPC): state 'no', why 'unknown_codes' (codes nobody here knows: never
          seen, no drawing record) or 'no_head' (no face piece at all).
STATE: 'ok' (goes on; still Trial where its writer is), 'trial' (goes on, Trial), 'anyway' (only by "Add anyway": the game may hide the
  outfit or drop pieces), 'no' (can't: 'why'). offer(b) adds the save's own reasons (a character's 'problem', a full wheel ...) and 'on': True where it is on already (an outfit the
  list holds then has no 'how': adding it again would change nothing).
SEEN: 'ps5' (the owner saw it in the game), 'player' (a player showed it on a PS5), 'saves' (on in a real save on this PC), ''.
  'saves' counts the distinct real saves on this PC (animals_data, a read-only scan of 559) where it is on: the look on, the head on the
  wheel, the outfit in the Saved Outfits list, the piece worn; for XENO's parts the saves that hold the code anywhere (none).

rows() -> [row]        the list without a save; built once
offer(b=None, parts=False) -> {'trial': True, 'rows': [row], 'counts': {...}, 'best': [ten ids], 'characters': {who: {'problem', 'wheel'}} (with b)}
row = {'id', 'name', 'who' ('lucia'|'jason'), 'kind', 'place', 'state', 'why', 'seen', 'saves', 'pic', 'codes', 'how', 'also', 'drops'}"""
import json
import os
import re
import sys
import threading

import animals_data as D

WHO = ('lucia', 'jason')
BASE = '44e21c90'
PLACE = {'head': 'head', 'body': 'body', 'eyes': 'eyes', 'teeth': 'teeth', 'hat': 'hat', 'extra': 'extra'}
# the game's Mascot outfit (named n 4) and the costume looks of story_looks.json that are animals, mascots or monsters (n 30000 on);
# left out: firefighter, pilot, doctor, maid, security (no animal) and the lingerie one (nothing adult)
OUTFITS = {1: (4, 30000, 30001, 30002, 30003, 30004, 30005, 30006, 30010), 0: (30011, 30012, 30013, 30015)}
# shop pieces by their game model (style): animal, mascot and monster heads, masks and costumes
STYLES = ('masksnovelty_fr1_046', 'masksnovelty_mr1_046', 'masksnovelty_fr1_048', 'masksnovelty_mr1_048', 'masksnovelty_fr1_050',
          'masksnovelty_mr1_050', 'masksnovelty_mr1_012', 'masksnovelty_mr1_057', 'masksnovelty_mr1_058', 'masksnovelty_mr1_059',
          'masksnovelty_mr1_060', 'masksnovelty_mr1_066', 'masksnovelty_mr1_073', 'masksmasquerade_fr1_011', 'masksmasquerade_mr1_011',
          'schelmetdemon_mr1_000', 'costumeanimal_fr1_000', 'costumeanimal_mr1_000', 'costumeanimal_mr1_004', 'costumeanimal_mr1_005',
          'costumetail_mr1_000', 'hatnovelty_mr1_008')
# the ten best to show first (2026-12-22): seen in the game first, then a player's PS5, then what goes on by a writer as it is
BEST = ('look-lord_demon', 'look-demon_save', 'wheel-jason-b6f2da7a', 'wheel-jason-f253ef95', 'wheel-jason-c69879c5', 'outfit-1-4',
        'look-kyle_monster', 'piece-ad37e894', 'look-alien', 'look-merman')
SPECIES = {'shorthairamerican': 'American shorthair', 'bulldogfrench': 'French bulldog', 'collieborder': 'Border collie',
           'foxhoundamerican': 'American foxhound', 'malinoisbelgian': 'Belgian Malinois', 'pinscherdoberman': 'Doberman',
           'poodlestandard': 'poodle', 'retrieverlabrador': 'Labrador', 'shepherdaustralian': 'Australian shepherd',
           'shepherdgerman': 'German shepherd', 'terrierbullpitamerican': 'pit bull', 'terrieryorkshire': 'Yorkshire terrier',
           'catahoulacur': 'Catahoula', 'blackamerican': 'American black', 'redamerican': 'red', 'whitetailed': 'white-tailed',
           'capuchinwhiteheaded': 'capuchin', 'riveramericannorth': 'river', 'yorkshireamerican': 'Yorkshire', 'coastgulf': 'Gulf Coast'}
# the mascot heads' own words (maskwheel.OURS keys; the game's text names only the cat): one model, the wolf in two colours
HEADS = {'b6f2da7a': 'Wolf mascot head', 'c69879c5': 'Wolf mascot head (orange)', 'f253ef95': 'Cat mascot head'}
PARTS = ('body', 'eyes', 'teeth')                         # left out of offer() unless asked for: counted only (about 200 KB)
_L, _LOCK = {}, threading.Lock()


def _xeno_name(model, part):
    """'crm_dog_boxer_f_00_head_00' -> 'Dog, boxer, female: head' (the game's file name in words; its tail word stays as it is)."""
    m = re.match(r'cr[a-z]_([a-z]+)_([a-z]+?)(stray)?_?(?:([fm])_)?(?:\d\d_)?(head|body|eyes?|teeth|hat|crown|rattle|bone)_\d\d_?(.*)$', model)
    if not m:
        return model
    sp, br, stray, sex, pt, tail = m.groups()
    words = [sp.capitalize()]
    if br and br not in ('m', 'f', 'generic'):
        words.append(SPECIES.get(br, br))
    if stray:
        words.append('stray')
    if sex:
        words.append('female' if sex == 'f' else 'male')
    return '%s: %s%s' % (', '.join(words), {'eye': 'eyes'}.get(pt, pt), ' (%s)' % tail.replace('_', ' ') if tail else '')


def _worn(k):
    return D.WORN.get(k, 0)


def _looks():
    import characters as C
    ui = os.path.join(getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ui')   # 2026-12-22: a built program has ui under _MEIPASS
    out = []
    for lk in C.looks():
        if lk.get('kind') != 'monster':
            continue
        pic = 'characters/%s.webp' % {'kyle_monster': 'hulk'}.get(lk['id'], lk['id'])        # as app.characters_looks finds it (_CH_PICS)
        out.append({'id': 'look-' + lk['id'], 'name': lk['name'], 'who': WHO[lk['inv']], 'kind': 'look', 'place': 'whole', 'state': 'trial',
                    'why': None, 'seen': 'ps5' if lk.get('seen') == 'ps5' else 'saves' if lk.get('seen') == 'saves' or D.LOOK.get(lk['id']) else '',
                    'saves': D.LOOK.get(lk['id'], 0),
                    'pic': pic if os.path.isfile(os.path.join(ui, pic)) else None, 'codes': [],
                    'how': {'writer': 'characters', 'change': {'src': 'characters', 'inv': lk['inv'], 'idx': 0, 'value': 0, 'newValue': 1,
                                                               'now': None, 'look': lk['id'], 'clothes': bool(lk.get('clothes'))}},
                    'also': [], 'drops': [], 'ownBody': bool(lk.get('ownBody'))})
    return out


def _wheel(tile):
    import maskwheel as MW
    out = []
    for k, (_key, ways) in MW.OURS.items():
        if _key == 'surgical':
            continue                                      # a surgical mask is no animal
        for who, how in ways.items():
            out.append({'id': 'wheel-%s-%s' % (who, k), 'name': HEADS.get(k) or (tile.get(k) or {}).get('name') or 'Mascot head', 'who': who, 'kind': 'wheel',
                        'place': 'face', 'state': 'trial', 'why': 'clips' if how == 'clips' else None, 'seen': 'player' if who == 'jason' else '',
                        'saves': D.WHEEL.get(k, 0), 'pic': (tile.get(k) or {}).get('pic'), 'codes': [k],
                        'how': {'writer': 'maskWheel', 'want': {'inv': who, 'put': k}}, 'also': [], 'drops': []})
    return out


def _outfits():
    import maskwheel as MW
    import neon_outfits as N
    gone = set(MW.NOT_OFFERED) | {'%08x' % k for k in N.not_shown()}
    out = []
    for nth, ns in OUTFITS.items():
        offer = {o['n']: o for o in N.named_offer(nth)}
        for n in ns:
            o = offer.get(n)
            if not o:
                continue
            kits = ['%08x' % (k[0] & 0xffffffff) if isinstance(k[0], int) else str(k[0]) for k in o['kits']]
            out.append({'id': 'outfit-%d-%d' % (nth, n), 'name': o['name'] or 'Outfit', 'who': WHO[nth], 'kind': 'outfit', 'place': 'whole',
                        'state': 'trial', 'why': None, 'seen': 'saves' if D.OUTFIT.get(n) else '', 'saves': D.OUTFIT.get(n, 0), 'pic': o.get('pic'), 'codes': kits,
                        'how': {'writer': 'named', 'change': {'src': 'named', 'inv': nth, 'idx': 0, 'value': None, 'newValue': None, 'pick': [n]}},
                        'also': [], 'drops': [k for k in kits if k in gone], 'n': n, 'game': o.get('set') is None})
    return out


def _pieces(tile, style_of):
    out = []
    for k, x in sorted(tile.items(), key=lambda y: (STYLES.index(style_of[y[0]]), y[0])):
        out.append({'id': 'piece-' + k, 'name': HEADS.get(k) or x['name'] or 'Costume piece', 'who': WHO[x['n']], 'kind': 'piece', 'place': x['slot'] or '',
                    'state': 'trial' if x['why'] is None else 'no', 'why': x['why'], 'seen': 'saves' if _worn(k) else '', 'saves': _worn(k), 'pic': x.get('pic'),
                    'codes': [k], 'how': {'writer': 'wearNow', 'want': {'inv': x['n'], 'on': [[k, x['state']]]}} if x['why'] is None else None,
                    'also': [], 'drops': []})
    return out


def _xeno():
    out = []
    for model, part, place, codes in D.XENO_PARTS:
        out.append({'id': 'xeno-' + model, 'name': _xeno_name(model, part), 'who': 'both', 'kind': part, 'place': PLACE[part], 'state': 'no',
                    'why': 'no_record', 'why2': 'animal_rig', 'seen': '', 'saves': max([D.ANY.get(k, 0) for k in codes] or [0]), 'pic': None, 'codes': list(codes),
                    'how': None, 'also': [], 'drops': [], 'model': model})
    for no, name, who, codes, unknown, problems in D.XENO_NPC:
        out.append({'id': 'npc-%d' % no, 'name': name, 'who': who, 'kind': 'npc', 'place': 'whole', 'state': 'no',
                    'why': 'no_head' if 'no_head' in problems else 'unknown_codes', 'seen': '', 'saves': 0, 'pic': None, 'codes': list(codes),
                    'how': None, 'also': [], 'drops': [], 'unknown': list(unknown)})
    return out


def rows():
    """Every row without a save (module text), built once; a copy each time."""
    if not _L:
        with _LOCK:
            if not _L:
                import anypiece as A
                eng = os.path.join(sys._MEIPASS, 'engine') if getattr(sys, '_MEIPASS', None) else os.path.dirname(os.path.abspath(__file__))   # 2026-12-22: built: _MEIPASS\engine
                items = json.load(open(os.path.join(eng, 'rims', 'clothes_items.json'), encoding='utf-8'))
                style_of = {k: v for k, v in items.items() if v in STYLES}
                tile = {k: x for k, x in A._live()['tile'].items() if k in style_of}
                r = _looks() + _wheel(tile) + _outfits() + _pieces(tile, style_of) + _xeno()
                by_code = {}
                for x in r:
                    if x['kind'] in ('wheel', 'outfit'):
                        for k in x['codes']:
                            by_code.setdefault(k, []).append(x['id'])
                for x in r:
                    if x['kind'] == 'piece':
                        x['also'] = by_code.get(x['codes'][0], [])
                    elif x['kind'] == 'outfit' and not x['pic']:       # 2026-12-23: no picture of the whole: the one of its mask, glasses or horns (what tells it apart), else of its costume
                        T = A._live()['tile']
                        first = [k for k in x['codes'] if (T.get(k) or {}).get('slot') in ('31ef8d0c', '671df70d')] \
                            + [k for k in x['codes'] if re.search('horn|antler', (T.get(k) or {}).get('name') or '', re.I)] + [k for k in x['codes'] if k in tile]
                        x['pic'] = next((T[k]['pic'] for k in first if (T.get(k) or {}).get('pic')), None)
                _L['rows'] = r
    return json.loads(json.dumps(_L['rows']))


def _counts(r):
    c = {'all': len(r), 'can': sum(x['state'] != 'no' for x in r), 'no': sum(x['state'] == 'no' for x in r), 'kinds': {}}
    for x in r:
        k = c['kinds'].setdefault(x['kind'], {'all': 0, 'can': 0, 'codes': 0})
        k['all'] += 1
        k['can'] += x['state'] != 'no'
        k['codes'] += len(x['codes'])
    return c


def offer(b=None, parts=False):
    """The list (module text), without the rows of PARTS unless parts (they still count); with a save b, each row's state in it: a character's problem, the wheel's room, the outfit list's and
    Wear it now's answers, and the save's own values in 'how' (Character Swap's 'now', the outfit list's 'value' and 'newValue')."""
    r = rows()
    counts = _counts(r)
    r = [x for x in r if parts or x['kind'] not in PARTS]
    out = {'trial': True, 'rows': r, 'best': [i for i in BEST if any(x['id'] == i for x in r)]}
    if b is not None:
        out['characters'] = _on_save(b, r)
    out['counts'] = counts
    return out


def _on_save(b, r):
    import characters as C
    import maskwheel as MW
    import money as M
    import neon_outfits as N
    import wear_now as W
    chars = {w: {'problem': None, 'wheel': None} for w in WHO}
    try:
        cr = {x['inv']: x for x in M.npc_look_items(b)}
    except (M.SaveError, KeyError, ValueError, TypeError):
        cr = {}
    try:
        mw = MW.read(b).get('characters') or {}
    except Exception:                                     # noqa: BLE001 - read() says it never raises for a JSAV save; a broken one: no wheel
        mw = {}
    held = {}
    try:
        ents, secs, *_ = M._load(b)
        named = {x['inv']: x for x in N.unlock_rows(ents, secs) if x['src'] == 'named'}
        E = N._outfit_entries(secs[M._sec(ents, N.SEC_LOOKS)])
        held = {nth: {N._rec(y) for y in e['slots'] if not N._vacant(y)} for nth, e in E.items()}   # the list holds it: named_blocked skips it
    except (M.SaveError, KeyError, ValueError, TypeError, IndexError):
        named = {}
    forms = {(o['nth'], o['n']): set(N._forms(o)) for nth in (0, 1) for o in N.named_offer(nth)}
    blocked, asked = {}, {}
    for nth in (0, 1):
        try:
            blocked[nth] = N.named_blocked(b, nth)
        except (M.SaveError, KeyError, ValueError, TypeError, IndexError, AttributeError):
            blocked[nth] = None
        ks = [(x['codes'][0], None) for x in r if x['kind'] == 'piece' and x['who'] == WHO[nth]]
        asked[nth] = W.ask(b, nth, ks)
        c = cr.get(nth)
        chars[WHO[nth]]['problem'] = (c or {}).get('problem') if c else 'layout'
        w = mw.get(WHO[nth]) or {}
        chars[WHO[nth]]['wheel'] = {'problem': w.get('problem'), 'free': w.get('free', 0),
                                    'on': [x['item'] for x in w.get('rows') or [] if x.get('item')]}
    for x in r:
        nth = WHO.index(x['who']) if x['who'] in WHO else None
        if x['state'] == 'no' or nth is None:
            continue
        if x['kind'] == 'look':
            c = cr.get(nth)
            if not c or c.get('problem'):
                x['state'], x['why'] = 'no', 'save_' + ((c or {}).get('problem') or 'layout')
            else:
                x['how']['change']['now'] = c['now']
                x['on'] = c['now'] == x['how']['change']['look']
        elif x['kind'] == 'wheel':
            w = chars[x['who']]['wheel']
            x['on'] = x['codes'][0] in w['on']
            if w['problem'] and not x['on']:
                x['state'], x['why'] = 'no', 'wheel_' + w['problem']
            elif not w['free'] and not x['on']:
                x['state'], x['why'] = 'no', 'wheel_full'
        elif x['kind'] == 'outfit':
            row, bl = named.get(nth), blocked.get(nth)
            if row is None or bl is None:
                x['state'], x['why'] = 'no', 'save_layout'
                continue
            if held.get(nth, set()) & forms.get((nth, x['n']), set()):
                x['on'], x['how'] = True, None              # in the list already: putting it in again changes nothing (stale_item)
                continue
            x['how']['change'].update(value=row['value'], newValue=row['value'] + 1)
            k = bl.get(x['n'])
            if k and k.get('allow'):
                x['state'], x['why'] = 'anyway', k.get('code')
                x['how']['change']['allow'] = [x['n']]
            elif k:
                x['state'], x['why'] = 'no', k.get('code')
        elif x['kind'] == 'piece':
            st, why = asked[nth].get(x['codes'][0], (None, 'save_layout'))
            if why:
                x['state'], x['why'], x['how'] = 'no', why, None
            else:
                x['how']['want']['on'] = [[x['codes'][0], st]]
    return chars

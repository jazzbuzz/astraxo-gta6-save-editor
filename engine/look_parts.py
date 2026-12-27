# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Parts from other characters (Trial, editor 1.2.7; a player in the owner's Discord: "Raul's hair, Billy's tattoos, older
Jason's beard, makeup"; the owner wants it): ONE part of another character's look of the game on Lucia or Jason, while the
face and the body stay the player's own. Hair, Jason's beards and brows, Lucia's lashes, a character's tattoos and skin
marks (Jason), Lucia's tattoos and skin details. Women's parts on Lucia, men's on Jason.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
  The way one kit is written is his "Custom hash" (charlookshash.py, Save Garage 1.62.0, GPL-3.0): a part goes into every
  look record that holds a head, into the outfit the character wears (9d26590d) with its render-cache entry, and both
  outfit pointers go on that outfit, exactly as a look's drawn piece (engine/sgx164/charlooks.py, his, unchanged: this
  module calls it). The rules of _put below are his _put, ported; the rest (the offer, reading, the way back, the copy on
  this PC) is ours.

WHAT IS OFFERED (offer())
  Every look of our Characters page (characters._TABLE: the names it leaves out, characters._NOT, stay out here too), and
  of each only the pieces made for the player's body (a look on fr1 for Lucia, mr1 for Jason) that have the game's
  drawing data (CL.ALL_CACHE, a render-cache entry built from the game's data): without it the game draws the own hair
  (players, Save Garage #427 and #442). Left out: what the barbers, the Hair editor or the Tattoo editor already sell,
  and the player's own kits. A piece several characters wear is one entry, named after all of them ("Raul's hair and 3
  others"), the best known look first. 2026-12-23 also the pieces only people without a card on the Characters page wear (_street):
  19 hairstyles (the wicks, locs and cornrows of the San4San and PTT Youngin$ gangs), 3 beards, 1 tattoo. 'called': what the style
  itself is called where a list says it ('Thick Wicks', 'Asap Rocky Braids', 'Goatee, wavy': 55 hairstyles, 49 beards), else ''.
    hair      the hairstyle (is_style_kit). With the hair's own colour (the first wearer's hair colours, written as his
              look's Hair part writes them: CL.reskin of the hair group) or with the player's colour (the style alone).
    beard     Jason: a man's 'brows' kit that is facial hair. His 'brows' kits are beards and stubble too (charlooks
              GROOMING). 2026-12-23: the game's own word in the drawing record says which (tattoo_places.word: 'beard', and one
              'chops': the sideburns 180c250c of Wax, worn beside his beard; its 'what' says so). Before, 92 of them were told by a
              rule of thumb (which kit comes beside which); it was right for all it named and left six out, one of them a beard.
    brows     Jason: the kits the game calls 'brows' (27). Lucia's brows of other characters have no drawing data: none.
    lashes    Lucia: other characters' lashes with drawing data.
    tattoos   one entry = one character's whole set (Billy's 3 skin decals). Jason: his 'decal' kits; Lucia: her 'tattoo' kits.
              2026-12-23 ONE BY ONE: a set of two pieces and more also gives each piece as an entry of its own (the id a set of that one
              piece has, so nothing kept before changes), and every entry says what its pieces are by the place the game itself names in
              their drawing record (engine/tattoo_places.py): 'what' ('tattoo', 'makeup', '' not known: a scar, a mark; one body armour is
              clothes and is not here),
              'parts' and 'zones' (the body part, for each kit). No set is of two sorts. The kind stays what it was (it says how a piece is
              written), but Lucia's 'tattoos' are all MAKE-UP (55 of 59 pieces, 4 not known) and her real tattoos are kind 'skin'.
    eyes      (2.2.0, both) another character's eyes: the eye kits npc_ids.eye_choices(who) offers (14 each: made for the body,
              with the game's drawing data, one kit for each eye texture), named after the character ('eyeOf'), with 'colour'
              (the iris, '#rrggbb' read from our 3D view, EYE_COLOUR; None where it could not be read safely). In the place of
              the eye kit of every look record with a head, in the worn record with its drawing record, as the look writer
              wears eyes (npc_ids EYES). Players saw one eye change on a PS5 (PG Tattoo Artist 854153b3 -> 56fa904d, Sam
              Billysgang's: 'seen' 'eyes_ps5'); every other is not tried. "Take off" without a copy gives the eyes of the look
              that is on (a Character Swap look's own), else the own ones.
    skin      Lucia: a character's 'decal' kits as one set, and one by one: her tattoos (51 of 53 pieces by their place, 2 not known).
  Skin overlays are NOT offered: they are the skin itself (Save Garage's npcskin research names them the suspects of the
  "burnt skin" reports), and Lucia's own eleven stay under them.

WHAT IS KNOWN (each entry's 'seen'; the page shows "not tried in the game yet" for every other)
  * Pieces seen as part of a WHOLE look (characters.SEEN of the look: the owner's PS5, working saves, players): 'look'.
    Alone they are not tried.
  * Bones's skin decals on Jason: a player saw the chest and arm ones on a PS5, the ones on top of his head did not show
    (Save Garage issue 312): 'part'.
  * Beards a9fd96f8 and 7c1cedde (our "more beards", pull request 17 on our repo, the owner's friend on his PS5): written
    into the look records only, a9fd96f8 was deleted from every look at load, 7c1cedde stayed and was not shown. Here a
    beard is written the full way (worn record, render-cache entry, pointers): whether that shows is NOT known.
  * How the game itself holds beards (385 different real saves of this PC, 2026-12-16): the barber's beards 6ce0ddaa,
    54c2f03c, 7b5b5658, eac6dd23, 6527af78, ca49803a, d4d4a60c, a2793f3a, bd527351, 29cc4614, 9ce0fb76 are only in the
    look records 3db5f65a, 2750d0b2, 13cbed55, a714bf1a, state base, never in the worn record, never with a cache entry.
    That is the way the game keeps the player's OWN barber beard. Another character's kit written that way did not show
    (above); the working Jason look saves wear the look's brows in the worn record with an entry. So the full way here.
  * Older Jason (cs_jason_old, Save Garage's jason_old) has NO beard of his own in the game's data: his only 'brows' kit
    is Jason's own eyebrow kit 025f155a. His hair f0ad9952 is offered.

READING (read(b))
  Which parts each character wears now: an entry is on when all its kits are in the base look record (else the first
  record with a head), or, for a part the look records lost, in the worn record. While a whole look of another character
  is on (characters.read 'now'), a piece of that look belongs to the look ('look': True): "Take off" is not offered for it.
  A set that is on has each of its pieces on too, and smaller sets: 'on' says every piece once (what this PC put on first, then the
  biggest set), 'also' has the ids of the others that are on (a card of theirs is worn as well, and can come off alone).

WRITING (apply(b, choice, kept))
  choice = {'lucia'|'jason': {'on': [{'id', 'colour': 'its'|'own' (hair only)}], 'off': [id]}}. At most one hair, one
  beard, one brows, one lashes, any number of tattoo and skin sets per character. In the character's entry of
  PlayerAppearance (9653b39d) and the barber's hairstyle row of the inventory, nothing else:
    1. before a part that is drawn (all of them): where neither outfit pointer names 9d26590d, the outfit the Preferred
       pointer names (not empty, no face in it) is copied into 9d26590d first, so the clothes stay (characters._wear,
       the same rule);
    2. each part as Save Garage's custom hash (_put): in every look record with a head it takes the place of the kits it
       replaces (hair: every hairstyle; beard: every beard; brows: the eyebrows; lashes: the lashes), or goes after the
       last kit of its group (a tattoo or skin set: beside those kits; a record without a kit of the group gets none);
       in the worn record in the same place, else at the end;
    3. the render cache from the worn record as for a look (CL._cache_extras; over another character's look its own drawing records
       stay as they are: _in_place); a part whose entry the save's cache cannot
       take is refused (no_cache): written without it, the game draws the own hair;
    4. both outfit pointers on 9d26590d;
    5. hair: the barber's hairstyle row comes out (barber.cut_style): while it is there the game draws that style over
       another hair (Save Garage 1.60.0, hairfix), as every look with hair does.
  Read back: the section parses to the old one with exactly the planned kit lists, cache and pointers; every other
  section is byte for byte the same (the inventory only loses the row); the same choice again changes nothing.

THE WAY BACK ("Take off")
  Before a part goes in, a copy of what it changes is kept on this PC (keep(): DATA/look_parts/<account>-<who>.json):
  the look records, the worn record, the cache and the pointers before and after, and the hairstyle row it took out.
  "Take off" with that copy:
    * when the save still holds exactly what the part wrote, the copy goes back: byte for byte;
    * else (the game saved the file again, or other parts came and went): the part's kits come out of every record and
      the kits it replaced go back at its place, the cache is rebuilt from the worn record, the pointers go back when no
      part with an entry is left, and the hairstyle row goes back where barber.put_style can put it.
  Without a copy (another PC): the part comes out, and the look the game gives the character fills its place (hair:
  her story ponytail or his buzz cut; brows and lashes: the own ones; a beard, tattoos, skin details: nothing).

  A copy says over which look the part went on ('look': the look before and after it): only a copy of the look that is on now
  is used, so the hair of a part put on over Andy never comes back on Lucia's own head (2.2.0; a copy of before counts for any).

UNDER A SWAP (2.2.0; under, back)
  The own look with another character's hair (lashes, a skin detail) on it reads as 'mixed', and own_looks kept no copy of such a look: a
  swap over it and then "Back" gave the look the game starts with, the own hairstyle gone and the part too (2.1.25 as well). Now the
  parts come off first, as "Take off" does, for the copy of the own look, and which ones were on is kept beside the copies ('back' in
  the same file); when the own look comes back, they go on it again. A look the user mixed another way is as before.

TOGETHER WITH OTHER PICKS IN ONE UPLOAD (app.py's /api/patch 'parts')
  After the Characters looks and body sliders, the tattoos and the Hair editor's picks, before the trophies. 2.2.0 (a player:
  "whenever I add hair from other npcs it removes my character swap"): over a look picked in the same upload too: the look goes
  on first and the part on top of it, as in an upload of its own after it (test_look_parts F compares the two); "Take off" then
  brings that look's own hair back. Refused: a hair part with the Hair editor's hairstyle or colour of the same character, a
  beard part with its beard or beard colour, brows or lashes with its brows or lashes (parts_barber).

REFUSED (PartsError, nothing written): bad_request, not_offered, whole_look (2.2.0: Niko Bellic, _whole_look), layout (the entry, the records or the worn record are
not laid out as the game writes them), no_look (no record with a head), no_cache, not_on (Take off of a part the save
does not wear), verify_failed.
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

import characters as CH
import game_face as GF
import headcodes as HC
import money
import tattoo_places as TP
from sgx import charlooksdata as CD, featurelib as fl, guns, hairdata, storyhair as SH
from sgx164 import barber as BB, charlooks as CL

HC.register()                                              # 2026-12-24 ANY CODE: our readers know the heads, eyes ... of the game's records

WHO = CL.WHO                                               # ('lucia', 'jason'); inv 0 = Lucia, 1 = Jason
KINDS = {'lucia': ('hair', 'lashes', 'tattoos', 'skin', 'eyes', 'nails'), 'jason': ('hair', 'beard', 'brows', 'tattoos', 'eyes')}
ONE = ('hair', 'beard', 'brows', 'lashes', 'eyes', 'nails')
NAILS = '%08x' % TP.joaat('fingernails')                # 2026-12-23 (COSFIG) the game's place word of long nails: b7f3eca1
WORN_ONLY = ('nails',)                                     # kinds the game holds in the worn record only (never a look record)         # one of each per character; tattoo and skin sets: any number
SETS = ('tattoos', 'skin')
FIT = {'lucia': 'fr1', 'jason': 'mr1'}
W = '%08x' % CL.WORN
PTR = {CL.K_ACTIVE: W, CL.K_LAST: W}
CREDIT = ''


# 2026-12-24 ANY CODE (headcodes.py): a code of these places counts as one of that kind (one per character in a choice, beside an entry)
_CODE_KIND = {HC.HAIR: 'hair', '44d2709f': 'beard', '7c50ad43': 'brows', '83a664e7': 'lashes', HC.EYES: 'eyes', NAILS: 'nails'}
_PLACE_KINDS = tuple('code-' + p for p in HC.PLACES)


def _kind_of(e):
    return _CODE_KIND.get(e['place'], 'code-' + e['place']) if e.get('code') else e['kind']


def clash_kind(who, x):
    """app.py's parts_barber: the kind of a choice entry ({'id'} of the offer or a code, {'kit', 'state'}) that the Hair editor changes too
    (hair, beard, brows, lashes; a code: the kind of its place, a hair colour counts as hair), else its kind or None."""
    if not isinstance(x, dict):
        return None
    if isinstance(x.get('kit'), str):
        p = HC.place_of(who, x['kit']) if HC.HEX8.match(x['kit']) and who in WHO else ''
    else:
        e = entry(who, x.get('id')) if isinstance(x.get('id'), str) and who in WHO else None
        if not e:
            return None
        if not e.get('code'):
            return e['kind']
        p = e['place']
    return {'83bc550a': 'hair', '1a19ee85': 'beard', 'f693cf81': 'beard', '129c4311': 'beard', '0242a48f': 'brows', '637bc818': 'lashes'}.get(p) \
        or _CODE_KIND.get(p)


def code_id(x):
    """The id 'k-<kit>-<state>' of a choice entry {'kit', 'state'} (base when no state), or None."""
    if isinstance(x, dict) and isinstance(x.get('kit'), str) and HC.HEX8.match(x['kit']):
        st = x.get('state') if isinstance(x.get('state'), str) and HC.HEX8.match(x['state']) else CL.BASE
        return HC.eid(x['kit'], st)
    return None


def _is_hair(e):
    """A hairstyle goes on: a hair part, or a code of the hair place (the barber's row, the second piece of a style, colours)."""
    return e['kind'] == 'hair' or bool(e.get('code')) and e['place'] == HC.HAIR


class PartsError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


# ---------------------------------------------------------------- what is known (module text)
# Bones's skin decals on Jason (Save Garage issue 312, a player on a PS5): the chest and arm ones showed, the head ones not.
SEEN_PART = {frozenset({'cd07ec63', 'e7a05f8b', 'f53f0f66', '7981f253', '2d3ce30b'}): 'bones312'}
# The same one by one, by the place the game names for each: the upper body's showed, the one on the back of the head did not. His report
# says nothing of the other three (face, neck, right hand).
SEEN_ONE = {'2d3ce30b': 'bones312on', 'e7a05f8b': 'bones312head'}
# Our "more beards" written into the look records only (pull request 17, the owner's friend on his PS5).
SEEN_KIT = {'a9fd96f8': 'deleted17', '7c1cedde': 'hidden17'}
# 2026-12-22 eyes: players on a PS5 saw PG Tattoo Artist's eyes 854153b3 become Sam Billysgang's 56fa904d (blue), written the way a part
# writes eyes (records with a head, worn record, its drawing record). Every other eye kit is not tried in the game yet.
SEEN_EYES = {'56fa904d': 'eyes_ps5'}


# ---------------------------------------------------------------- the offer
BEARD_WORDS = ('beard', 'chops')                         # the game's places of a man's facial hair (tattoo_places.word)


def _role(who, kit):
    return CD.OWN[who].get(kit) or CL.ROLES.get(kit)


def _sold():
    """Every kit the barbers, the Hair editor (its offer, our 56 "more beards" aside: it hides them) or a shop sells, as
    8-digit hex."""
    from sgx import barber as OB, items
    out = set()
    for kinds in OB.OFFER.values():
        for lst in kinds.values():
            for o in lst:
                if o.get('source') != 'more':
                    out.update(x for x in (o.get('id'), o.get('wears'), o.get('model')) if isinstance(x, str))
    out.update('%08x' % h for h in OB.BEARD_KITS if h not in OB.EXPLORER_BEARDS)
    out.update('%08x' % h for h, e in items.ITEMS.items() if e.get('k') in ('hair', 'tattoo', 'makeup'))
    return frozenset(out)


def _model(who, kit):
    """The piece's model file in the game where the repo knows it (our more beards, Lucia's NPC styles), else None."""
    import barber_more
    if kit in barber_more.BEARDS:
        return barber_more.BEARDS[kit]
    for i, _, m, _ in SH.NPC_STYLES:
        if i == kit and m:
            return m
    return None


_HAIR = {}


def _called(who, kit):
    """What a hairstyle or a beard itself is called, '' where no list says it. Hair: Save Garage's list has the people of two gangs once a
    hairstyle, each named after it ('San4San (M), Thick Wicks'); no kit has two names there. Beards: their model's name without its number."""
    if not _HAIR:
        for (w, _), p in CL.PRESETS.items():
            m = re.search(r'\)(?: #\d+)?, ([^,()]+)$', p['name'])
            st = [k for k, _ in p['hair'] if CL.is_style_kit(w, k)] if m else ()
            if len(st) == 1:
                n = re.sub(r'\s+\d+$', '', m[1]).strip()
                _HAIR.setdefault((w, st[0]), n[:1].upper() + n[1:])
    if (who, kit) in _HAIR:
        return _HAIR[(who, kit)]
    n = _label(kit) or ''
    return re.sub(r'\s+', ' ', re.sub(r'\s+\d+\b|\s[a-c]$', '', re.sub(r' · (\w+)(?: \w)?$', r', \1', n))).strip()


def _street():
    """2026-12-23 THE PEOPLE THE CHARACTERS PAGE HAS NO CARD FOR: [(inv, '', his id, name, '')] of Save Garage's table. The page shows one look
    a head and leaves some names out (characters._more), but what they wear on the head goes on alone like anybody's. Whose name this tool
    does not say is 'Street man' or 'Street woman'."""
    have, out = {(inv, sg) for inv, _, sg, _, _ in CH._TABLE}, []
    for (who, sg), p in CL.PRESETS.items():
        inv = WHO.index(who)
        if sg != 'own' and (inv, sg) not in have:
            name = ('Street woman', 'Street man')[inv] if CH._NOT.search(p['name']) else re.sub(r'\s*\((?:F|M)(?:, \w+)?\)|\s*#\d+|,.*$', '', p['name']).strip()
            out.append((inv, '', sg, name, ''))
    return sorted(out, key=lambda x: (x[0], x[3].lower(), x[2]))


def _label(kit):
    """A readable name of the piece where the repo has one (hairdata, the barber's names), else None."""
    n = hairdata.NAMES.get(int(kit, 16))
    if n:
        return n
    try:
        return BB.name(kit)
    except Exception:
        return None


_OFFER = None


def offer():
    """{who: [entry]}: entry {'id', 'kind', 'kits' [hex], 'names' [the characters wearing it, best known first],
    'looks' [their Characters ids], 'colours' [hex] and 'colourOf' (hair: the first wearer's colours), 'models' {kit:
    model file}, 'labels' {kit: name}, 'seen' (one of SEEN: '' not tried), 'seenWith' (the look it was seen in),
    'trial': True}. The same for every save."""
    global _OFFER
    if _OFFER is not None:
        return _OFFER
    sold = _sold()
    order = sorted(CH._TABLE, key=lambda x: CH.SEEN.index(x[4])) + _street()
    found = {w: {} for w in WHO}                           # (kind, kits) -> entry
    for inv, cid, sg, name, seen in order:
        who = WHO[inv]
        p = CL.PRESETS[(who, sg)]
        if p.get('fit') not in (None, FIT[who]):
            continue

        def ok(k):                                         # (_OWN_TOO: kits that saves with the own look hold: the
            return (k in CL.ALL_CACHE and k not in CD.OWN[who] and k not in sold   # barber's beards the game keeps, ...)
                    and k not in CH._OWN_TOO[inv])

        got = []
        for k, _ in p['hair']:
            if CL.is_style_kit(who, k) and ok(k):
                cols = [x for x, _ in p['hair'] if not CL.is_style_kit(who, x)]
                got.append(('hair', (k,), cols))
        for k, _ in p['face']:
            r = _role(who, k)
            if not ok(k):
                continue
            if who == 'jason' and r == 'brows':
                if TP.word(k) in BEARD_WORDS:
                    got.append(('beard', (k,), None))
                elif TP.word(k) == 'brows':
                    got.append(('brows', (k,), None))
            elif who == 'lucia' and r in ('brows', 'lashes'):
                got.append((r, (k,), None))
        if who == 'lucia' and p.get('kind') != 'monster':   # 2026-12-23 (COSFIG) long nails: a piece of a look's clothes whose drawing record says 'fingernails' (a monster's are claws)
            got += [('nails', (k,), None) for k, _ in p.get('outfit') or () if ok(k) and TP.hashed(k) == NAILS]
        groups = {'tattoos': ('decal', 'tattoo', 'bodydecal') if who == 'jason' else ('tattoo',),
                  'skin': ('decal',) if who == 'lucia' else ()}
        for kind, roles in groups.items():
            ks = tuple(sorted({k for g in CL.GROUPS for k, _ in p[g] if _role(who, k) in roles and ok(k) and TP.what(k) != 'armour'}))
            if ks:
                got.append((kind, ks, None))
                got += [(kind, (k,), None) for k in ks if len(ks) > 1]           # 2026-12-23 ONE BY ONE
        for kind, ks, cols in got:
            e = found[who].get((kind, ks))
            if e is not None and not cid and e['looks']:   # (a character of the page has it: named after those)
                continue
            if e is None:
                key = hashlib.sha1(('%s:%s:%s' % (who, kind, ','.join(ks))).encode()).hexdigest()[:10]
                e = found[who][(kind, ks)] = {
                    'id': '%s-%s-%s' % (who[0], kind, ks[0] if len(ks) == 1 else key), 'kind': kind, 'who': who,
                    'kits': list(ks), 'names': [], 'looks': [], 'models': {}, 'labels': {}, 'seen': '', 'trial': True}
                if cols is not None:
                    e['colours'], e['colourOf'], e['colourLook'] = cols, name, cid
                if kind in ('hair', 'beard'):
                    e['called'] = _called(who, ks[0])
                if kind in SETS:
                    e['what'], e['parts'], e['zones'] = TP.sort(ks), [TP.part(k) for k in ks], [TP.zone(k) for k in ks]
                for k in ks:
                    m, n = _model(who, k), _label(k)
                    if m:
                        e['models'][k] = m
                    if n:
                        e['labels'][k] = n
                if TP.word(ks[0]) == 'chops':
                    e['what'] = 'chops'
                if frozenset(ks) in SEEN_PART:
                    e['seen'] = SEEN_PART[frozenset(ks)]
                elif kind in SETS and len(ks) == 1 and ks[0] in SEEN_ONE:
                    e['seen'] = SEEN_ONE[ks[0]]
                elif ks[0] in SEEN_KIT:
                    e['seen'] = SEEN_KIT[ks[0]]
            if name not in e['names']:
                e['names'].append(name)
                if cid:
                    e['looks'].append(cid)
            if seen and not e['seen']:
                e['seen'], e['seenWith'], e['seenAs'] = 'look', name, seen
    order = {}
    for w in WHO:                                          # 2.2.0 eyes: in npc_ids' order (blue first, then the most kits of the texture)
        for n, e in enumerate(_eye_entries(w)):
            found[w][('eyes', tuple(e['kits']))] = e
            order[e['id']] = n
    _OFFER = {w: sorted(found[w].values(), key=lambda e: (KINDS[w].index(e['kind']), order.get(e['id'], 0), e['names'][0].lower(), -len(e['kits']), e['id']))
              for w in WHO}
    return _OFFER


def _eye_entries(who):
    """2.2.0 (Trial) the eyes of other characters (module text, eyes): npc_ids.eye_choices(who), each as an entry of the offer with
    'eyeOf' (the character it is named after), 'colour' (EYE_COLOUR or None), 'eye3d' ({'look': a Lucia look of the 3D view whose base
    file draws this eye picture, 'drawing': its eye material's name starts with it} or None: look_parts_eyes.EYE_3D) and the looks of our
    Characters page that wear the kit."""
    import npc_ids
    from look_parts_eyes import EYE_COLOUR, EYE_3D
    inv, out = WHO.index(who), []
    for c in npc_ids.eye_choices(who)['choices']:
        k = c['kit']
        if k in CD.OWN[who] or k not in CL.ALL_CACHE or k in CH._OWN_TOO[inv] or k in RECIPE_KITS():
            continue
        e = {'id': '%s-eyes-%s' % (who[0], k), 'kind': 'eyes', 'who': who, 'kits': [k], 'names': [c['name']], 'looks': [], 'models': {},
             'labels': {}, 'seen': SEEN_EYES.get(k, ''), 'trial': True, 'eyeOf': c['name'], 'colour': EYE_COLOUR.get(k),
             'eye3d': dict(zip(('look', 'drawing'), EYE_3D[k])) if k in EYE_3D else None}
        for x, cid, sg, name, _ in CH._TABLE:
            if x == inv and any(kk == k for kk, _ in CL.PRESETS[(who, sg)]['face']):
                if name not in e['names']:
                    e['names'].append(name)
                e['looks'].append(cid)
        out.append(e)
    return out


def RECIPE_KITS():
    """The kits of the looks written whole (Niko Bellic): never an eye part (npc_ids leaves them out too)."""
    return frozenset(k for r in CL.RECIPE.values() for k in getattr(r, 'CACHE_KITS', ()))


_BY = {}


def entry(who, eid):
    """The entry of an id: one of the offer, or (2026-12-24 ANY CODE) a code 'k-<kit>-<state>' (headcodes.make); None when it is none."""
    if who not in _BY:
        _BY[who] = {e['id']: e for e in offer()[who]}
    got = _BY[who].get(eid)
    if got is None and isinstance(eid, str) and eid.startswith('k-'):
        got = code(who, eid)
    if got is None and isinstance(eid, str) and eid.startswith('none-') and eid[5:] in HC.PLACES and eid[5:] not in HC.NOT_EMPTY:
        got = HC.none_entry(who, eid[5:])
    return got


_CODES = {}


def _heads(who):
    """{head kit: look id}: the heads of our looks that go on as "only the face" of that look (_face_on). Not the one look that is written by its own
    whole recipe (Niko Bellic, 2026-12-24): its face alone is no part of that recipe, and the head was refused in every save; it goes on as any code."""
    if who not in _HEADS_OF:
        inv = WHO.index(who)
        _HEADS_OF[who] = {k: v for k, v in CH._HEADS[inv].items() if not CH._preset(inv, v).get('whole')}
    return _HEADS_OF[who]


_HEADS_OF = {}


def code(who, eid, check=True):
    """The entry of a code id, None when it is not one or the code can't go on (check False: what the save wears, to take it off)."""
    m = HC.ID.match(eid or '') if isinstance(eid, str) else None
    if not m or who not in WHO:
        return None
    key = (who, eid, check)
    if key not in _CODES:
        try:
            _CODES[key] = HC.make(who, m[1], m[2], check, _heads(who))
        except HC.CodeError:
            _CODES[key] = None
        while len(_CODES) > 4000:
            del _CODES[next(iter(_CODES))]
    return _CODES[key]


_KITS = {}


def part_kits(who):
    """Every kit an entry of this character writes (its colours too): for read() and the drawn pieces."""
    if who not in _KITS:
        sold = _sold_set()
        _KITS[who] = frozenset(k for e in offer()[who] for k in e['kits'] + e.get('colours', []) if k not in CD.OWN[who] and k not in sold)
    return _KITS[who]


def teach_barber(barber):
    """NOT used (kept for the lead): teaching the Hair editor (sgx barber) the offered hairstyles lets it read Jason's
    hair while Raul's is on, but it also makes it read (and write rows for) looks it refused before (a Brittney look
    save then hit item_limit in test_barber_editor). So with a part hair on, the Hair editor says 'barber_no_hair' for
    Jason, and the parts area says to take the hair off first."""
    for w in WHO:
        for e in offer()[w]:
            if e['kind'] == 'hair':
                barber.ALL_STYLES.update(int(k, 16) for k in e['kits'])


# ---------------------------------------------------------------- what each part replaces (his fits(), ported)
def _beard(who, k, mine):
    return who == 'jason' and (TP.word(k) in BEARD_WORDS or CL._bkind(who, k) == 'beard' or k in mine.get('beard', ()))


def fits(who, kit, kind, mine):
    """Whether a kit of a record is what a part of this kind takes the place of. mine: {kind: kits} of every entry of
    the character (an earlier part of the same kind is replaced too)."""
    if kit in mine.get(kind, ()):
        return True
    if kind == 'hair':
        return CL.is_style_kit(who, kit)
    if kind == 'beard':
        return _beard(who, kit, mine)
    if kind == 'brows':
        if who == 'jason':
            return (_role(who, kit) == 'brows' and not _beard(who, kit, mine) and int(kit, 16) not in BB.BEARD_KITS)
        return _role(who, kit) == 'brows' or CL._bkind(who, kit) == 'brows'
    if kind == 'lashes':
        return _role(who, kit) == 'lashes' or CL._bkind(who, kit) == 'lashes'
    if kind == 'eyes':                                     # the eyes themselves, never the eye covers ('eyecaps')
        return _role(who, kit) == 'eyes'
    if kind in ('skinhands', 'skinfeet'):                  # 2.2.0 Match body to head (look_skin.py): the body skin, upper and lower
        return _role(who, kit) == kind[4:]
    return False


_MINE = {}


def _mine(who):
    if who not in _MINE:
        d = {}
        for e in offer()[who]:
            d.setdefault(e['kind'], set()).update(e['kits'])
        _MINE[who] = {k: frozenset(v) for k, v in d.items()}
    return _MINE[who]


def _group(who, kit):
    if kit in part_kits(who):
        return _role(who, kit) and CL.GROUP.get(_role(who, kit))
    return CL.group_of(who, kit)


def _set_roles(who, kind):
    return {'tattoos': ('decal', 'tattoo', 'bodydecal') if who == 'jason' else ('tattoo',), 'skin': ('decal',)}[kind]


def _put(who, kits, kind, kit, worn=False):
    """The kits with one kit of a part put in (his charlooksnash._put, ported): a set's kit beside the kits of its role,
    else after the last kit of its group (a look record holding none of the group gets none); any other part in place
    of the kits it replaces, else after its group's last kit (look record) or at the end (worn record)."""
    have = [k for k, _ in kits]
    grp = CL.GROUP.get(_role(who, kit))
    if kind in SETS:
        if kit in have:
            return kits
        roles = _set_roles(who, kind)
        at = [i for i, (k, _) in enumerate(kits) if _role(who, k) in roles]
        if not at and not worn:
            at = [i for i, (k, _) in enumerate(kits) if _group(who, k) == grp]
            if not at:
                return kits
        n = at[-1] + 1 if at else len(kits)
        return kits[:n] + [(kit, CL.BASE)] + kits[n:]
    mine = _mine(who)
    gone = [i for i, (k, _) in enumerate(kits) if k != kit and fits(who, k, kind, mine)]
    rest = [x for i, x in enumerate(kits) if i not in gone]
    if kit in have:
        return rest
    if gone:
        at = gone[0]
    elif worn:
        at = len(kits)
    else:
        g = [i for i, (k, _) in enumerate(kits) if _group(who, k) == grp]
        if not g:
            return kits
        at = g[-1] + 1
    at -= sum(1 for i in gone if i < at)
    return rest[:at] + [(kit, CL.BASE)] + rest[at:]


def _earlier_colours(who, kits, e):
    """The hair colours an earlier hair part (one whose hairstyle the record holds, not e) put in: never the player's own,
    never one a barber sells."""
    have = {k for k, _ in kits}
    sold = _sold_set()
    return {k for x in offer()[who] if x['kind'] == 'hair' and x is not e and x['kits'][0] in have
            for k in x.get('colours', []) if k not in CD.OWN[who] and k not in sold}


_SOLD = []


def _sold_set():
    if not _SOLD:
        _SOLD.append(_sold())
    return _SOLD[0]


def _record(who, kits, ons):
    """A look record's kits with the parts put in, in their order."""
    out = list(kits)
    for e, colour in ons:
        if e.get('code'):                                  # 2026-12-24 ANY CODE: in place of what is at its place (headcodes.put)
            if not e.get('look'):
                gone = _earlier_colours(who, out, e) if _is_hair(e) else set()      # (an earlier hair part's own colours go with its style)
                out = [x for x in HC.put(who, out, e) if x[0] not in gone]
            continue
        if e['kind'] == 'hair' and colour == 'its':
            p = {'id': 'part:' + e['id'], 'src': 'gen', 'face': [], 'body': [],     # (CL._brings caches by the id)
                 'hair': [(k, CL.BASE) for k in e['kits']] + [(k, CL.BASE) for k in e['colours'] if k not in e['kits']]}
            if any(CL.group_of(who, k) == 'hair' for k, _ in out):
                new = CL.reskin(who, out, p, ['hair'])
                # an earlier hair part's colours the look writer keeps (none of the player's own): out
                gone = _earlier_colours(who, out, e) - set(e['colours'])
                out = [x for x in new if x[0] not in gone]
                # and a second hairstyle never stays (CL.reskin keeps kits no group holds: none are styles here)
                out = _put(who, out, 'hair', e['kits'][0])
            continue
        if e['kind'] in WORN_ONLY:                         # (the look records stay as they are: the game holds them in the worn record only)
            continue
        for k in e['kits']:
            out = _put(who, out, e['kind'], k)
        if e['kind'] == 'hair':                            # with the player's colour: an earlier hair part's colours out
            gone = _earlier_colours(who, kits, e)
            if any(k in gone for k, _ in out):
                out = [x for x in out if x[0] not in gone]
    if any(_is_hair(e) for e, _ in ons):                   # 2.2.0 THE NEW FACE SHOWS: the headband of the braids that went out goes with them
        out = GF.one_hair(who, out, {k for e, _ in ons for k in e['kits']})
    return out


def _worn(who, kits, ons):
    """The worn record's kits with the parts put in (hair colours stay in the look records, as every look writes them)."""
    out = list(kits)
    for e, _ in ons:
        if e.get('code'):
            if not e.get('look'):
                out = HC.put(who, out, e, worn=True)
            continue
        for k in e['kits']:
            out = _put(who, out, e['kind'], k, worn=True)
    return out


# ---------------------------------------------------------------- the section
def _texts(b):
    try:
        s = fl.Save(b)
        t = s.text(CL.LOOKS)
    except Exception as e:
        raise PartsError('layout', 'section') from e
    return s, t


_STATES = {}                                               # (sha1 of the section, who) -> _state(): one edit reads it often


def _state(t, who):
    """{'recs': [(slot, span, kits)], 'st': worn_state, 'all': {slot: (span, kits)}} (read only: never changed)."""
    key = (hashlib.sha1(bytes(t)).digest(), who)
    got = _STATES.get(key)
    if got is None:
        got = _state_of(t, who)
        while len(_STATES) >= 16:
            del _STATES[next(iter(_STATES))]
        _STATES[key] = got
    return got


def _state_of(t, who):
    try:
        recs = CL.records(t, who)
        st = CL.worn_state(t, who)
        allr = CL._slots(t, who)
    except fl.FeatureError as e:
        raise PartsError('layout', getattr(e, 'detail', None)) from e
    if any(k is None for _, _, k in recs):
        raise PartsError('layout', 'record')
    return {'recs': recs, 'st': st, 'all': allr}


def _drawn(who, kits):
    """The worn record's kits that take a render-cache entry: a part's, and what a look's write would draw (never the
    player's own facial hair)."""
    pk = part_kits(who)
    return [x for x in kits if x[0] in pk or not CL.grooming(who, x[0])]


def _wear_first(s):
    """characters._wear: (the worn record's kits to start from, why) where neither pointer names 9d26590d and the
    Preferred pointer names a filled record without a face: its kits; else the worn record's own."""
    st = s['st']
    kits = st['kits'][1]
    ptr = {k: v for k, (_, v) in st['ptr'].items()}
    at = ptr.get(CL.K_LAST)
    if at is None or W in (at, ptr.get(CL.K_ACTIVE)):
        return kits
    rec = s['all'].get(int(at, 16))
    faces = {sl for sl, _, _ in s['recs']}
    if not rec or not rec[1] or int(at, 16) in faces:
        return kits
    return list(rec[1])


def _row_text(s):
    try:
        return s.text(money.SEC_INV)
    except Exception:
        return None


def _splice(t, cuts):
    for x, y, new in sorted(cuts, key=lambda c: -c[0]):
        t = t[:x] + new + t[y:]
    return t


def _expect(t, who, recs_new, worn_new, cache_new, ptr_new):
    """The section t parsed, with the character's records, worn record, cache and pointers as planned."""
    exp = json.loads(t)
    e = next(x for x in exp[fl.CODE][fl.key(CL.LOOKS)][CL.K_OUTFITS] if x.get('$key') == '0x%08x' % CL.P.OUTFIT_KEY[who])
    want = dict(recs_new)
    if worn_new is not None:
        want[CL.WORN] = worn_new
    for r in e[CL.K_SAVED]:
        if isinstance(r, dict) and r.get('$key') and int(r['$key'], 16) in want:
            r[CL.K_KITS] = [{CL.K_KIT: {'$data': '0x' + k}, CL.K_STATE: {'$data': '0x' + st}} for k, st in want[int(r['$key'], 16)]]
    if cache_new is not None:
        e[CL.K_CACHE] = [json.loads(x) for x in cache_new]
    for k, v in (ptr_new or {}).items():
        e[k] = {'$data': '0x' + v}
    return exp


def _in_place(st, worn_new, gone, got, src):
    """2.2.0: the drawing list as it was, with only the records of what the part took off out and the part's own in (in the places
    that are free then, first those the game keeps: stay_on.py), or None where the list rebuilt from the worn record (got, None: as
    it was) loses and changes no record of a piece that stays. Rebuilt, a look from a player's save lost those it draws without
    wearing them (hair on Vicki took 7 to 9 of her records out, on Nicole and Valentina 3 to 5), and a look whose brows are a kit the
    barber sells lost their record (Kenny Brewster and others: 16 of 312 looks tried on real saves, 2026-12-22). src: {kit: the
    record a kept copy has of it}."""
    if not st['cache'] or any(e in CL.NK_ENTRIES for e in st['cache'][1]):
        return None
    none, old, kit = '00000000', st['cache'][1], CL._kitid
    now, new = {k for k, _ in worn_new}, st['cache'][1] if got is None else got
    out = {k for k, _ in st['kits'][1]} - now | set(gone)
    if all(e in new for e in old if kit(e) != none and kit(e) not in out):
        return None
    keeps = lambda i: i < CL.CACHE_A or i == CL.CACHE_A + CL.CACHE_B                       # noqa: E731  (the game's own places)
    res = [e if keeps(i) or kit(e) not in out else CL.EMPTY_ENTRY for i, e in enumerate(old)]
    have = {kit(e) for e in res}
    for e in new:
        if kit(e) in now and kit(e) not in have:
            have.add(kit(e))
            i = next((i for i in range(CL.CACHE_A, CL.CACHE_A + CL.CACHE_B) if res[i] == CL.EMPTY_ENTRY), None)
            if i is None:
                res.append(src.get(kit(e), e))
            else:
                res[i] = src.get(kit(e), e)
    return res[:CL.CACHE_N] + [e for e in res[CL.CACHE_N:] if e != CL.EMPTY_ENTRY]


def _rewrite(t, who, s, recs_new, worn_new, ptr_want, gone=(), was=None):
    """(new section text, cache entries or None, pointers written) with these record lists, the worn record and the
    pointers; the cache rebuilt from the worn record (CL._cache_extras, _in_place). was: the drawing records of a kept copy, in
    their order: a list with the same records gets that order again. PartsError('no_cache') when a part's entry cannot go in."""
    st = s['st']
    cuts, info = [], {}
    for slot, span, kits in s['recs']:
        if slot in recs_new and recs_new[slot] != kits:
            cuts.append((span[0], span[1], CL._text(recs_new[slot])))
    for slot, new in recs_new.items():                     # a record without a head (put back from a copy)
        if slot not in {sl for sl, _, _ in s['recs']}:
            span, kits = s['all'][slot]
            if kits != new:
                cuts.append((span[0], span[1], CL._text(new)))
    if worn_new is not None and st['kits'] is not None:
        span, kits = st['kits']
        if worn_new != kits:
            cuts.append((span[0], span[1], CL._text(worn_new)))
        out = []
        CL._cache_extras(t, who, st, worn_new, _drawn(who, worn_new), [], None, None, out, info, gone)
        if info.get('cacheSkipped'):
            raise PartsError('no_cache', info['cacheSkipped'])
        kept = _in_place(st, worn_new, gone, info.get('cache'), {CL._kitid(e): e for e in was or ()})
        if was and st['cache']:
            now = kept if kept is not None else info['cache'] if info.get('cache') is not None else st['cache'][1]
            # 2026-12-27: a piece that comes back with the copy brings the record the copy has of it (the own beard of a man of the street, whose
            # record only the game's list has: it was worn again and drawn no more, where the order of the list had changed since)
            on, have = {k for k, _ in worn_new}, {CL._kitid(e) for e in now}
            back = [e for e in was if e != CL.EMPTY_ENTRY and CL._kitid(e) in on - have]
            if back:
                now = list(now)
                for e in back:
                    i = next((i for i in range(CL.CACHE_A, CL.CACHE_A + CL.CACHE_B) if now[i] == CL.EMPTY_ENTRY), None)
                    now[i if i is not None else len(now):i + 1 if i is not None else len(now)] = [e]
                kept = now
            if now != was and sorted(e for e in now if e != CL.EMPTY_ENTRY) == sorted(e for e in was if e != CL.EMPTY_ENTRY):
                kept = was
        if kept is not None:
            (x, y), info['cache'] = st['cache'][0], kept
            out = [c for c in out if c[:2] != (x, y)] + [(x, y, b'[' + b','.join(kept) + b']')]
        cuts += out
    pout, pinfo = [], {}
    CL._ptr_extras(st, ptr_want, pout, pinfo)
    cuts += pout
    return _splice(t, cuts), info.get('cache'), pinfo.get('ptr', {})


# ---------------------------------------------------------------- reading
def _on(who, recs, worn):
    """[(entry, where)] of the entries the records hold: 'records' (in the base look record, else the first with a head)
    or 'worn' (the look records lost it, the worn record has it)."""
    base = next((k for sl, _, k in recs if sl == CL.BASE_LOOK), None) or (recs[0][2] if recs else [])
    have = {k for k, _ in base or []}
    wk = {k for k, _ in worn or []}
    out = []
    for e in offer()[who]:
        if all(k in have for k in e['kits']):
            out.append((e, 'records'))
        elif all(k in wk for k in e['kits']):
            out.append((e, 'worn'))
    return out


def read(b, kept=None):
    """{'characters': [{'who', 'inv', 'problem', 'look' (characters' 'now'), 'on': [{'id', 'kind', 'where', 'look' (it
    belongs to the whole look that is on), 'colour' ('its' when the hair's colours are there), 'copy' (a kept copy can
    take it off exactly)}], 'also': [ids that are on as a part of those], 'codes': {place (8 hex): [kit, state], [] (EMPTY: nothing where the own look has a piece) or None} (2026-12-24
    ANY CODE: what is on now at each place of headcodes.PLACES; None when the character can't be read), 'own': {place: [kit, state]} (the own
    piece of each place, what "Take off" gives back: headcodes.fill over the look that is on; a place without one is not in it), 'mine': [the places
    where one of the character's own pieces is on]}]}. kept: {who: [copies]} (kept())."""
    out = {'characters': []}
    try:
        _, t = _texts(b)
    except PartsError:
        t = None
    looks = {}
    try:
        sec = CH._section(b)
        for inv, who in enumerate(WHO):
            try:
                looks[who] = CH._state(sec, inv)['now']      # (characters.read's 'now', without its slower parts)
            except CH.PlayAsError:
                looks[who] = None
    except Exception:
        pass
    for inv, who in enumerate(WHO):
        c = {'who': who, 'inv': inv, 'problem': None, 'look': looks.get(who), 'on': [], 'also': [], 'codes': None, 'own': None, 'mine': []}
        out['characters'].append(c)
        if t is None:
            c['problem'] = 'layout'
            continue
        try:
            s = _state(t, who)
        except PartsError as e:
            c['problem'] = e.code
            continue
        if not s['recs']:
            c['problem'] = 'no_look'
            continue
        worn = s['st']['kits'][1] if s['st']['kits'] else None
        lk = c['look'] if c['look'] not in (None, 'own', 'mixed') else None
        theirs = set()
        if lk and (inv, lk) in CH._SG:
            p = CH._preset(inv, lk)
            theirs = {k for part in (*CL.GROUPS, 'worn') for k, _ in p.get(part) or ()}
        copies = {x['id'] for x in (kept or {}).get(who, [])}
        base = {k for k, _ in (next((k for sl, _, k in s['recs'] if sl == CL.BASE_LOOK), None) or s['recs'][0][2])}
        for e, where in _on(who, s['recs'], worn):
            x = {'id': e['id'], 'kind': e['kind'], 'where': where, 'look': bool(theirs) and all(k in theirs for k in e['kits']),
                 'copy': e['id'] in copies}
            if e['kind'] == 'hair':
                x['colour'] = 'its' if any(k in base for k in e['colours'] if k not in CD.OWN[who]) else 'own'
            c['on'].append(x)
        c['on'], c['also'] = _once(who, c['on'])
        c['codes'] = HC.codes(who, s['recs'], worn)       # 2026-12-24 ANY CODE: {place: [kit, state] or None} of what is on now
        c['own'] = HC.owns(who, c['look'])               # ... and {place: [kit, state]} of what "Take off" gives back there
        c['mine'] = sorted(p for p, x in c['codes'].items() if x and (x[0] in CD.OWN[who] or x[0] == (c['own'].get(p) or [''])[0]))      # ... and where one of the character's own is
    return out


def _once(who, rows):
    """(the rows of read's 'on' that say every piece once, the ids of the others): module text, READING."""
    kits = {x['id']: set(entry(who, x['id'])['kits']) for x in rows if x['kind'] in SETS}
    said, more = set(), []
    for x in sorted((x for x in rows if x['id'] in kits), key=lambda x: (not x['copy'], -len(kits[x['id']]))):
        if kits[x['id']] <= said:
            more.append(x['id'])
        said |= kits[x['id']]
    return [x for x in rows if x['id'] not in more], more


# ---------------------------------------------------------------- the choice
def _choice(choice):
    """{who: {'on': [(entry, colour)], 'off': [entry]}}, checked."""
    if not isinstance(choice, dict) or not choice or set(choice) - set(WHO):
        raise PartsError('bad_request')
    out = {}
    for who, c in choice.items():
        if not isinstance(c, dict) or set(c) - {'on', 'off'} or not (c.get('on') or c.get('off')):
            raise PartsError('bad_request', who)
        on, off, kinds, ids = [], [], set(), set()
        for x in c.get('on') or []:
            if isinstance(x, dict) and 'kit' in x:         # 2026-12-24 ANY CODE: {'kit', 'state'}
                if set(x) - {'kit', 'state'}:
                    raise PartsError('bad_request', who)
                try:
                    e = HC.make(who, x['kit'], x.get('state'), True, _heads(who))
                except HC.CodeError as err:
                    raise PartsError(err.code, err.detail) from None
                colour = None
            else:
                if not isinstance(x, dict) or set(x) - {'id', 'colour'} or not isinstance(x.get('id'), str):
                    raise PartsError('bad_request', who)
                e = entry(who, x['id'])
                if e is None:
                    if x['id'].startswith('k-') and HC.ID.match(x['id']):
                        try:
                            HC.make(who, *HC.ID.match(x['id']).groups(), True, _heads(who))
                        except HC.CodeError as err:
                            raise PartsError(err.code, err.detail) from None
                    raise PartsError('not_offered', x['id'][:40])
                colour = x.get('colour', 'its' if e['kind'] == 'hair' else None)
                if e['kind'] == 'hair' and colour not in ('its', 'own') or e['kind'] != 'hair' and colour is not None:
                    raise PartsError('bad_request', who)
            kind = _kind_of(e)
            if e['id'] in ids or kind in ONE + _PLACE_KINDS and kind in kinds or e.get('code') and e['place'] in kinds:
                raise PartsError('bad_request', '%s: one %s' % (who, kind))
            kinds.add(kind)
            if e.get('code'):
                kinds.add(e['place'])
            ids.add(e['id'])
            on.append((e, colour))
        on.sort(key=lambda x: not (x[0].get('code') and x[0]['place'] == HC.HEAD))     # (a head first: its eyes and face, then the rest)
        for x in c.get('off') or []:
            if isinstance(x, dict) and len(x) == 1 and isinstance(x.get('kit'), str) and HC.HEX8.match(x['kit']):
                off.append(('kit', x['kit']))              # (which entry: apply() reads it in the save)
                continue
            if isinstance(x, dict) and set(x) == {'kit', 'own'} and x['own'] is True and isinstance(x['kit'], str) and HC.HEX8.match(x['kit']) \
                    and HC.place_of(who, x['kit']) not in HC.NOT_EMPTY:
                off.append(('own', x['kit']))              # 2026-12-24: the character's own piece comes there, also over somebody's look (not the look's again)
                continue
            if isinstance(x, dict) and len(x) == 1 and x.get('place') in HC.PLACES:
                off.append(('place', x['place']))
                continue
            if isinstance(x, dict) and set(x) == {'place', 'none'} and x['none'] is True and x.get('place') in HC.PLACES:
                if x['place'] in HC.NOT_EMPTY:                 # 2026-12-24 EMPTY (headcodes): never the head or the eyes
                    raise PartsError('face_needed', x['place'])
                e = HC.none_entry(who, x['place'])
                if e['place'] in kinds or e['id'] in ids:
                    raise PartsError('bad_request', '%s: one %s' % (who, e['name']))
                kinds.add(e['place'])
                ids.add(e['id'])
                on.append((e, None))
                continue
            e = entry(who, x) if isinstance(x, str) else None
            if e is None and isinstance(x, str) and HC.ID.match(x):
                e = code(who, x, False)
            if e is None:
                raise PartsError('not_offered', str(x)[:40])
            if e['id'] in ids:
                raise PartsError('bad_request', '%s: on and off' % who)
            ids.add(e['id'])
            off.append(e)
        if len(on) + len(off) > 100:                       # (2026-12-25: 40 before; a body full of tattoos was "not understood". What an outfit may hold: npcwear.KITS_MAX)
            raise PartsError('bad_request', who)
        out[who] = {'on': on, 'off': off}
    return out


def _snap(t, who, s, inv_text):
    """What a part may change, as the save's own text: {'recs': {slot: text} (records with a head), 'worn', 'cache',
    'ptr': {key: slot}}."""
    st = s['st']
    return {'recs': {'%08x' % sl: CL._text(k).decode() for sl, _, k in s['recs']},
            'worn': CL._text(st['kits'][1]).decode() if st['kits'] and st['kits'][1] is not None else None,
            'cache': bytes(t[slice(*st['cache'][0])]).decode() if st['cache'] else None,
            'ptr': {k: v for k, (_, v) in st['ptr'].items()}}


def _kits_of(text):
    return [(x[CL.K_KIT]['$data'][2:], x[CL.K_STATE]['$data'][2:]) for x in json.loads(text)]


def _records(text):
    """The drawing records of a list's text, whatever their places; None for no list."""
    return text and sorted(e for e in _entries(text) if e != CL.EMPTY_ENTRY)


def _entries(text):
    """The drawing records of a kept copy's list, each as the save's own text."""
    raw = text.encode()
    return [raw[a:z] for a, z in fl.elements(raw, 0)]


# ---------------------------------------------------------------- putting on
def _base_of(s):
    return next((k for sl, _, k in s['recs'] if sl == CL.BASE_LOOK), None) or (s['recs'][0][2] if s['recs'] else [])


def _paint_off(who, s, recs_new, inv_t, ons):
    """2026-12-24 ANY CODE (game_face.py, the owner's PS5): another head goes on Lucia: her shop make-up goes out of the look records and no
    make-up row is marked worn; a code that took a kit of her shop make-up out of its place: the rows are not marked either. (records, inv)."""
    codes_ = [e for e, _ in ons if e.get('code')]
    if who != 'lucia' or not codes_:
        return recs_new, inv_t
    base0 = {k for k, _ in _base_of(s)}
    head = any(e['place'] == HC.HEAD and e['kits'][0] not in CD.OWN[who] for e in codes_)
    if head:
        flagged = [r['item'] for r in GF.rows(inv_t, who) if r['on']] if inv_t else []
        rare = GF.unknown(who, _base_of(s), flagged)
        keep = {k for e in codes_ for k in e['kits']}
        recs_new = {sl: [x for x in ks if x[0] not in GF.makeup_in(who, ks, rare, keep)] for sl, ks in recs_new.items()}
    base1 = {k for k, _ in recs_new.get(CL.BASE_LOOK) or next(iter(recs_new.values()), [])}
    if inv_t and (head or (base0 - base1) & GF.KITS):
        inv_t = GF.off(inv_t, who)
    return recs_new, inv_t


def _cache_fit(t2, who, s, cache, mine):
    """2026-12-24 ANY CODE: the cache of a write with codes keeps npcwear's limit (CACHE_MAX entries; more only where the save had more). 2026-12-25 (random looks on
    real saves: with Vicki on, new brows were refused, 'full'): a look like hers fills the list, and the game drops every record past entry 22 at its next save anyway.
    So there the records that are needed least give way: of pieces nothing wears, then of pieces only a look record holds, then the last ones; never one of the new
    pieces (mine). -> (the section text, the entries)"""
    import npcwear
    most = max(npcwear.CACHE_MAX, len(s['st']['cache'][1]) if s['st']['cache'] else 0)
    if cache is None or len(cache) <= most:
        return t2, cache
    s2, left = _state(t2, who), list(cache)
    worn = {k for k, _ in (s2['st']['kits'][1] or [])} if s2['st']['kits'] else set()
    held = {k for _, _, ks in s2['recs'] for k, _ in ks}
    while len(left) > most:
        at = [(0 if k not in worn | held else 1 if k not in worn else 2, -i) for i, k in enumerate(map(CL._kitid, left)) if i > 22 and k not in mine]
        if not at:
            raise PartsError('no_cache', 'full')
        del left[-min(at)[1]]
    (x, y), _ = s2['st']['cache']
    return _splice(t2, [(x, y, b'[' + b','.join(left) + b']')]), left


def _face_on(b, t, inv_t, who, e):
    """2026-12-24 ANY CODE: the head of one of our looks goes on as our tested "only the face" puts it (characters._put_on, take face), then
    the player's shop make-up goes (characters._face_shows' rule). (new section text, new inventory text, None)."""
    inv = WHO.index(who)
    s0 = _state(t, who)
    base0 = _base_of(s0)
    cur = [x for x in base0 if HC.place_of(who, x[0]) in (HC.HEAD, HC.EYES) and x[0] not in CD.OWN[who]]
    t1 = t
    if cur and not any(_heads(who).get(k) for k, _ in cur):
        # another head of a code (no look of ours) is on: the own head and eyes first, so the look's writer sees a face it knows
        e0 = dict(HC.make(who, cur[0][0], cur[0][1], False), kits=[k for k, _ in cur], states=dict(cur), look=None)
        recs = {sl: HC.take(who, ks, e0) for sl, _, ks in s0['recs']}
        worn = HC.take(who, s0['st']['kits'][1], e0, worn=True)
        t1 = _rewrite(t, who, s0, recs, worn, {})[0]
    try:
        t2 = CH._put_on(b, t1, inv, e['look'], False, frozenset({'face'}))
        if who == 'lucia':
            s2 = CH._state(t2, inv)
            flagged = [r['item'] for r in GF.rows(inv_t, who) if r['on']] if inv_t else []
            todo = CH._left_over(inv, s2, CH._brought(inv, e['look']), flagged)
            if todo:
                t2 = CH._write(t2, s2['li'], [CH._set(s2, k, v) for k, v in todo.items()])
    except CH.PlayAsError as err:
        raise PartsError('layout' if str(err) == 'layout' else 'verify_failed', 'face') from err
    head, st = e['kits'][0], e['states'][e['kits'][0]]
    if st != CL.BASE:                                      # (another version of that head: the look writes its base one, the code names this)
        s2 = _state(t2, who)
        cuts = [(span[0], span[1], CL._text([(k, st if k == head else v) for k, v in ks])) for _, span, ks in s2['recs'] if any(k == head for k, _ in ks)]
        if s2['st']['kits'] and any(k == head for k, _ in s2['st']['kits'][1]):
            span, ks = s2['st']['kits']
            cuts.append((span[0], span[1], CL._text([(k, st if k == head else v) for k, v in ks])))
        t2 = _splice(t2, cuts)
    s = _state(t, who)
    s2 = _state(t2, who)
    if not s2['recs'] or not s2['st']['kits']:
        raise PartsError('verify_failed', 'face')
    exp = _expect(t, who, {sl: k for sl, _, k in s2['recs']}, s2['st']['kits'][1], s2['st']['cache'][1] if s2['st']['cache'] else None,
                  {k: v for k, (_, v) in s2['st']['ptr'].items()})
    if json.loads(t2) != exp or {sl for sl, _, _ in s2['recs']} != {sl for sl, _, _ in s['recs']}:
        raise PartsError('verify_failed', 'face')
    t2, _ = _cache_fit(t2, who, s, s2['st']['cache'][1] if s2['st']['cache'] else None, set(e['kits']))
    inv2 = GF.off(inv_t, who) if inv_t and who == 'lucia' else inv_t
    return t2, inv2, None


def _put_on(t, inv_t, who, ons, b=None):
    """(new section text, new inventory text, the row taken out or None) with the parts put on. b: the save (a head of our looks)."""
    s = _state(t, who)
    if not s['recs']:
        raise PartsError('no_look')
    if s['st']['kits'] is None or s['st']['kits'][1] is None:
        raise PartsError('layout', W)
    faces = [e for e, _ in ons if e.get('code') and e.get('look')]
    if faces:
        if len(ons) > 1 or b is None:
            raise PartsError('bad_request', 'face')
        return _face_on(b, t, inv_t, who, faces[0])
    recs_new = {sl: _record(who, k, ons) for sl, _, k in s['recs']}
    recs_new, inv_t = _paint_off(who, s, recs_new, inv_t, ons)
    for sl, new in recs_new.items():
        if not any(CL.is_head(who, k) for k, _ in new):
            raise PartsError('verify_failed', '%08x' % sl)
    drawn = any(not e.get('code') or any(HC.worn_too(who, k, HC.place_of(who, k)) for k in e['kits']) for e, _ in ons)
    start = _wear_first(s) if drawn else s['st']['kits'][1]   # (a colour or an own kit: no outfit is copied into the worn one for it)
    worn_new = _worn(who, start, ons)
    gone = set()
    if any(_is_hair(e) for e, _ in ons):
        gone = {k for k, _ in s['st']['kits'][1] if CL.is_style_kit(who, k)} - {k for k, _ in worn_new}
    want = PTR if any(k in CL.ALL_CACHE for k, _ in _drawn(who, worn_new)) else {}
    t2, cache, ptr = _rewrite(t, who, s, recs_new, worn_new, want, gone)
    final = cache if cache is not None else (s['st']['cache'][1] if s['st']['cache'] else [])
    have = {CL._kitid(x) for x in final}
    wk = {k for k, _ in worn_new}
    if any(k in CL.ALL_CACHE and k not in have and (not e.get('code') or k in wk) for e, _ in ons for k in e['kits']):
        raise PartsError('no_cache')
    if any(e.get('code') for e, _ in ons):
        t2, cache = _cache_fit(t2, who, s, cache, {k for e, _ in ons for k in e['kits']})
    row, inv2 = None, inv_t
    hair = [e for e, _ in ons if _is_hair(e)]
    if hair and inv_t is not None:
        new_inv, row, _why = BB.cut_style(inv_t, who, set(hair[0]['kits']))
        if row is not None:
            if BB.cut_style(new_inv, who, set(hair[0]['kits']))[1] is not None:
                raise PartsError('verify_failed', 'row')
            inv2 = new_inv
    # the read-back: exactly the planned lists, cache and pointers
    exp = _expect(t, who, {sl: v for sl, v in recs_new.items()}, worn_new, cache, ptr)
    if json.loads(t2) != exp:
        raise PartsError('verify_failed', 'section')
    return t2, inv2, row


# ---------------------------------------------------------------- taking off
def _start_kits(who, kind, look=None):
    """What the look the game gives the character has of a kind (CL.OWN_LOOK): the fill without a copy. Eyes (2.2.0): over a look of
    Character Swap that look's own eyes (look: the look that is on)."""
    own = CL.OWN_LOOK[who]
    if kind == 'eyes':
        p = None
        if look not in (None, 'own', 'mixed'):
            try:
                p = CH._preset(WHO.index(who), look)
            except (KeyError, TypeError, ValueError, CH.PlayAsError):
                p = None
        theirs = [k for k, _ in (p or {}).get('face') or () if _role(who, k) == 'eyes']
        return theirs or [k for k in own['face'] if _role(who, k) == 'eyes']
    if kind == 'hair':
        return [k for k in own['hair'] if CL.is_style_kit(who, k)]
    if kind in ('brows', 'lashes'):
        return [k for k in own['face'] if _role(who, k) == kind and not (who == 'jason' and CL._bkind(who, k) == 'beard')]
    return []


def _back(kits, take, put):
    """kits less `take`, with `put` (those not there already) at the place of the first one taken out (none: as it is)."""
    idx = [i for i, (k, _) in enumerate(kits) if k in take]
    if not idx:
        return kits
    have = {k for k, _ in kits if k not in take}
    add = [x for x in put if x[0] not in have and x[0] not in take]
    rest = [x for x in kits if x[0] not in take]
    at = idx[0]
    return rest[:at] + add + rest[at:]


def _merge(before, after, now):
    """A three-way merge of a kit list: `before` the part, `after` it, `now` (the game or other parts changed it since):
    before, less what was taken out since, with what came in since at its place."""
    out = [x for x in before if x in now or x not in after]
    for i, x in enumerate(now):
        if x in after or x in out:
            continue
        nxt = next((now[j] for j in range(i + 1, len(now)) if now[j] in out), None)
        if nxt is not None:                                # before the next kit that stays
            out.insert(out.index(nxt), x)
        else:                                              # nothing that stays after it: at the end
            out.append(x)
    return out


def _take_off(t, inv_t, who, e, copy, look=None):
    """(new section text, new inventory text, 'exact' | 'copy' | 'start') with one part taken off. look: the look that is on (eyes)."""
    s = _state(t, who)
    if s['st']['kits'] is None or s['st']['kits'][1] is None:
        raise PartsError('layout', W)
    now = _snap(t, who, s, inv_t)
    take = set(e['kits'])
    if e['kind'] == 'hair':
        take |= {k for k in e['colours'] if k not in CD.OWN[who]}
    if e.get('look'):                                      # (a head of our looks: the face it brought)
        take |= {k for k, _ in HC.look_kits(who, e['look']) if k not in CD.OWN[who]}
    if not e.get('none') and not any(k in take for sl, _, ks in s['recs'] for k, _ in ks) and not any(k in take for k, _ in s['st']['kits'][1]):
        raise PartsError('not_on', e['id'])
    # (2026-12-27: the drawing records in another order are the same ones: stay_on.py seats them at the end of every Prepare)
    if copy and all(now[x] == copy['after'][x] or x == 'cache' and _records(now[x]) == _records(copy['after'][x]) for x in ('recs', 'worn', 'cache', 'ptr')):
        # nothing else changed: the copy goes back, byte for byte
        recs_new = {int(sl, 16): _kits_of(v) for sl, v in copy['before']['recs'].items()}
        worn_new = _kits_of(copy['before']['worn']) if copy['before']['worn'] else None
        cuts = []
        for sl, new in recs_new.items():
            span, _ = s['all'][sl]
            cuts.append((span[0], span[1], CL._text(new)))
        if worn_new is not None:
            cuts.append((s['st']['kits'][0][0], s['st']['kits'][0][1], CL._text(worn_new)))
        if copy['before']['cache'] is not None and s['st']['cache']:
            cuts.append((s['st']['cache'][0][0], s['st']['cache'][0][1], copy['before']['cache'].encode()))
        for k, v in copy['before']['ptr'].items():
            if k in s['st']['ptr'] and s['st']['ptr'][k][1] != v:
                sp = s['st']['ptr'][k][0]
                cuts.append((sp[0], sp[1], b'{"$data":"0x%s"}' % v.encode()))
        t2 = _splice(t, [c for c in cuts if bytes(t[c[0]:c[1]]) != c[2]])
        how = 'exact'
    else:
        fill = [(k, CL.BASE) for k in _start_kits(who, e['kind'], look)]
        if copy:                                           # what the part put in, as the copy shows it
            take = {k for x in ('recs', 'worn') for v in ([copy['after'][x]] if x == 'worn' else copy['after'][x].values()) if v
                    for k, _ in _kits_of(v)} - {k for x in ('recs', 'worn') for v in ([copy['before'][x]] if x == 'worn' else copy['before'][x].values()) if v
                                                for k, _ in _kits_of(v)}
            take |= set(e['kits'])
        recs_new = {}
        for sl, _, ks in s['recs']:
            b4, af = (copy['before']['recs'].get('%08x' % sl), copy['after']['recs'].get('%08x' % sl)) if copy else (None, None)
            if b4 is not None and af is not None:
                new = _merge(_kits_of(b4), _kits_of(af), ks)
            else:
                if e.get('none'):                          # (EMPTY, no copy: the own piece after the place's group)
                    f = HC.fill(who, e['place'], 'own_only', True)
                    new = ks if any(HC.same(who, k, e['place']) for k, _ in ks) or not f else \
                        HC.put(who, ks, dict(e, none=False, kits=[k for k, _ in f], states=dict(f)))
                else:
                    new = HC.take(who, ks, e, look) if e.get('code') else _back(ks, take, fill)
                if _is_hair(e) and not any(CL._bkind(who, k) == 'colour' or _role(who, k) == 'haircolour' for k, _ in new):
                    col = [(k, CL.BASE) for k in CL.OWN_LOOK[who]['hair'] if not CL.is_style_kit(who, k)]
                    at = next((i + 1 for i, (k, _) in enumerate(new) if CL.is_style_kit(who, k)), len(new))
                    new = new[:at] + [x for x in col if x[0] not in {k for k, _ in new}] + new[at:]
            recs_new[sl] = new
        wk = s['st']['kits'][1]
        worn_new = _back(wk, take, [])                       # without a copy nothing goes in: no own kit is worn there
        if e.get('none'):
            worn_new = wk                                    # (the own pieces are not worn there)
        elif e.get('code'):
            worn_new = HC.take(who, [x for x in wk if x[0] not in take - set(e['kits'])], e, look, worn=True)
        elif e['kind'] == 'eyes' and not copy and fill and fill[0][0] not in CD.OWN[who] and fill[0][0] in CL.ALL_CACHE:
            worn_new = _back(wk, take, fill)                 # (but a Character Swap look's own eyes: worn, as its writer wears them)
        left = [x for x in _drawn(who, worn_new) if x[0] in CL.ALL_CACHE]
        want = {}
        if copy and copy['before']['worn'] and copy['after']['worn']:
            # the outfit worn as before (what the part replaced there too), when the part did not first copy another
            # outfit into it (both pointers were on it), or when the pointers go back now
            moved = any(v != W for v in copy['before']['ptr'].values())
            if not moved or not left:
                worn_new = _merge(_kits_of(copy['before']['worn']), _kits_of(copy['after']['worn']), wk)
                left = [x for x in _drawn(who, worn_new) if x[0] in CL.ALL_CACHE]
        if copy and not left:                              # no part with drawing data is left: the pointers as before
            want = {k: v for k, v in copy['before']['ptr'].items() if s['st']['ptr'].get(k, (None, None))[1] == W}
        gone = {k for k in take if CL.is_style_kit(who, k)}
        t2, _, _ = _rewrite(t, who, s, recs_new, worn_new, want, gone, _entries(copy['before']['cache']) if copy and copy['before']['cache'] else None)
        how = 'copy' if copy else 'start'
    inv2 = inv_t
    row = copy and copy.get('row')
    if _is_hair(e) and row and inv_t is not None and not BB.style_row(inv_t, who)[0]:
        s2 = _state(t2, who)
        # with the copy the hair goes back as it was, and the row with it (also beside a hair the barber does not sell,
        # as the save had it); else only beside its own hair or none (charlooks.wears_row)
        if how in ('exact', 'copy') or CL.wears_row(who, {sl: k for sl, _, k in s2['recs']}, row['item']):
            try:
                inv2 = BB.put_style(inv_t, who, row)
            except fl.FeatureError:
                inv2 = CH._put_row(inv_t, who, row)
    if e.get('code') and who == 'lucia' and inv2 and (copy and copy.get('makeup') is not None or e['place'] == HC.HEAD):
        # 2026-12-24 ANY CODE (game_face.py): with the own head back the marks of her make-up come back (the copy's, else as the game marks them)
        s2 = _state(t2, who)
        if how == 'exact' and copy.get('makeup') is not None:
            rs = GF.rows(inv2, who)                        # (the copy's very marks, under any face)
            inv2 = GF.put(inv2, who, {r['pos']: [r['item'], r['guid']] in copy['makeup'] for r in rs})
        elif any(CD.OWN[who].get(k) == 'head' for k, _ in _base_of(s2)):
            inv2 = GF.flags_back(inv2, who, _base_of(s2), copy.get('makeup') if copy else None)
    return t2, inv2, how


# ---------------------------------------------------------------- the edit
def apply(b, choice, kept=None, _check_again=True):
    """b, the choice (module text), kept {who: [copies]} -> (new bytes, log, copies to keep: [(who, copy)]). The parts
    taken off first (the newest copy first), then the ones put on. A part that is on already is left as it is.
    2026-12-24 ANY CODE: the drawing records of the codes of this write are in CL.ALL_CACHE while it runs (headcodes.records_in)."""
    ch = _choice(choice)
    for who, look in (looks(b) if ch_on(ch) else {}).items():
        if who in ch and ch[who]['on'] and _whole_look(who, look) and CH.recipe_on(WHO.index(who), CH._state(CH._section(b), WHO.index(who))):
            raise PartsError('whole_look', CH._NAMES.get((WHO.index(who), look), look))
    offer()                                                # (made before any record is lent: the offer is the same for every save)
    s0, t = _texts(b)
    with HC.records_in(_lent(t, ch, kept)):
        return _apply(b, ch, kept, _check_again, s0, t)


def _lent(t, ch, kept):
    """The kits whose drawing records a write of these codes needs in CL.ALL_CACHE: the codes asked for and those taken off, and the
    head's pieces the worn record holds now with a drawing record (so the cache is rebuilt the same way whatever came first)."""
    out = set()
    if not any(e.get('code') for c in ch.values() for e, _ in c['on']) and not any(isinstance(e, tuple) or e.get('code') for c in ch.values() for e in c['off']):
        return out                                         # (no code in this write: every other part is written as before, byte for byte)
    for who, c in ch.items():
        for e, _ in c['on']:
            if e.get('code'):
                out.update(e['kits'])
        for e in c['off']:
            if isinstance(e, tuple):
                out.add(e[1]) if e[0] in ('kit', 'own') else None
            elif e.get('code'):
                out.update(e['kits'])
        for x in (kept or {}).get(who, []):
            if isinstance(x, dict) and str(x.get('id', '')).startswith('k-'):
                m = HC.ID.match(x['id'])
                if m:
                    out.add(m[1])
        try:
            st = _state(t, who)['st']
        except PartsError:
            continue
        out.update(k for k, _ in st['kits'][1] or () if HC.place_of(who, k) in HC.PLACES and k not in CD.OWN[who]) if st['kits'] else None
    return {k for k in out if k not in CL.ALL_CACHE and HC.D.has(k)}


def _resolve(t, who, x, copies):
    """The entry an 'off' by {'kit'} or {'place'} names: the kit there now (never the player's own): the entry of the newest kept copy
    that put it on, else a single piece of the offer that is it, else its code. PartsError('not_on') when nothing of another is there."""
    kind, val = x
    if kind == 'own':
        got = code(who, HC.eid(val, next((st for k, st in list(_base_of(_state(t, who))) if k == val), CL.BASE)), False)
        return dict(got, to_own=True)
    s = _state(t, who)
    base, worn = _base_of(s), s['st']['kits'][1] or []
    if kind == 'kit':
        hits = [y for y in list(base) + list(worn) if y[0] == val]
    else:
        src = worn if HC.PLACES[val][2] == 'worn' else base
        hits = [y for y in src if HC.same(who, y[0], val)]
    if kind == 'place':                                    # (an own piece other than the one "Take off" gives there comes off too)
        hits = [y for y in hits if not HC.own(who, y[0]) or y[0] not in {k for k, _ in HC.fill(who, val, 'own_only')}]
    else:
        hits = [y for y in hits if not HC.own(who, y[0]) or y[0] not in {k for k, _ in HC.fill(who, HC.place_of(who, val), 'own_only')}]
    if not hits:
        if kind == 'place':                                # 2026-12-24 EMPTY: an emptied place gets its own piece back
            return HC.none_entry(who, val)                 # (nothing there and no own piece either: taking it off changes nothing)
        raise PartsError('not_on', val)
    k, st = hits[0]
    for c in sorted(copies.values(), key=_age, reverse=True):
        en = entry(who, c['id'])
        if en and k in en['kits']:
            return en
    one = next((en for en in offer()[who] if en['kits'] == [k]), None)
    return one or code(who, HC.eid(k, st), False)


def _code_on(t, who, e):
    s = _state(t, who)
    return HC.on(who, s['recs'], s['st']['kits'][1] if s['st']['kits'] else None, e)


def _code_settled(t, who, e):
    """A code to put on needs no change: it is on, and alone at its place (headcodes.alone)."""
    s = _state(t, who)
    return HC.alone(who, s['recs'], s['st']['kits'][1] if s['st']['kits'] else None, e)


def _is_on(t, who, e, ids=None):
    """The entry is on (read back): a code by its kit and state, another entry as read_text says."""
    if e.get('code'):
        return _code_on(t, who, e)
    return e['id'] in (ids if ids is not None else {x['id'] for x in read_text(t, who)})


def _apply(b, ch, kept, _check_again, s0, t):
    inv0 = _row_text(s0)
    t2, inv2, log, new = t, inv0, [], []
    lk0 = looks(b) if any(isinstance(e, tuple) or e['kind'] in ('eyes', 'code') for c in ch.values() for e in c['off']) else {}
    size = pad = None                                      # the file's length before the oldest part taken off exactly, its zeros
    for who in WHO:
        if who not in ch:
            continue
        s1 = _state(t2, who)
        on_any = {e['id'] for e in offer()[who] if _wears(t2, who, e, s1)}
        copies = {x['id']: x for x in sorted((kept or {}).get(who, []), key=_age)}
        offs, seen = [], set()
        emptied = {i for i in copies if i.startswith('none-')}
        for e in ch[who]['off']:
            e = _resolve(t2, who, e, copies) if isinstance(e, tuple) else e
            if e.get('none') and emptied and e['id'] not in emptied:
                continue                                   # (EMPTY, headcodes: nothing was there when the others were emptied, so nothing comes back)
            if e['id'] not in seen:
                seen.add(e['id'])
                offs.append(e)
                if e.get('code') and _wears(t2, who, e, s1):
                    on_any.add(e['id'])
        ch[who]['off'] = offs
        offs = sorted(offs, key=lambda e: _age(copies.get(e['id'], {})), reverse=True)    # the newest first
        for e in offs:
            if e['id'] not in on_any:
                raise PartsError('not_on', e['id'])
            if not _wears(t2, who, e):
                continue                                   # it came off with a part put on after it (its copy)
            t3, inv3, how = _take_off(t2, inv2, who, e, copies.get(e['id']), lk0.get(who) if e['kind'] in ('eyes', 'code') and not e.get('to_own') else None)
            if how == 'exact' and isinstance(copies[e['id']].get('size'), int):
                size, pad = copies[e['id']]['size'], copies[e['id']].get('pad')
            if t3 != t2 or inv3 != inv2:
                log.append({'what': 'parts', 'who': who, 'id': e['id'], 'kind': e['kind'], 'did': 'off', 'how': how,
                            'name': e['names'][0], 'trial': True, **({'place': e['name']} if e.get('code') else {})})
            t2, inv2 = t3, inv3
        on_now = {x['id'] for x in read_text(t2, who)}     # (2026-12-23 after what came off: a set off and one of its pieces on)
        # 2026-12-24 (found with one of the game's people over another: both have the same teeth and brows): a head comes with its person's teeth, brows,
        # lashes ..., so it goes first, and the codes asked for beside it after it, also those that were on before (the head takes them off)
        todo = sorted(ch[who]['on'], key=lambda x: not (x[0].get('code') and x[0].get('place') == HC.HEAD))
        head = any(e.get('code') and e.get('place') == HC.HEAD and not _code_settled(t2, who, e) for e, _ in todo)
        ons = [(e, c) for e, c in todo if head and e.get('code') or not (_code_settled(t2, who, e) if e.get('code') else _is_on(t2, who, e, on_now))
               or e['kind'] == 'hair' and c != _colour_now(t2, who, e)]
        for n, (e, c) in enumerate(ons):                  # one by one: each its own copy, so each comes off exactly
            if e.get('code') and _code_settled(t2, who, e):
                continue                                   # (on with a code before it: a head's eyes)
            before = _snap(t2, who, _state(t2, who), inv2)
            t3, inv3, row = _put_on(t2, inv2, who, [(e, c)], b)
            if t3 == t2 and inv3 == inv2:
                continue
            after = _snap(t3, who, _state(t3, who), inv3)
            new.append((who, {'id': e['id'], 'kind': e['kind'], 'colour': c, 'n': n, 'before': before, 'after': after,
                              'row': row, 'size': len(b), 'pad': len(b) - len(b.rstrip(b'\0')),
                              **({'makeup': GF.kept(inv2, who) if inv2 else []} if e.get('code') and who == 'lucia' else {})}))
            log.append({'what': 'parts', 'who': who, 'id': e['id'], 'kind': e['kind'], 'did': 'on', 'colour': c,
                        'name': e['names'][0], 'others': len(e['names']) - 1, 'row': bool(row), 'trial': True,
                        **({'place': e['name'], 'kit': e['kits'][0] if e['kits'] else None, 'state': e['states'][e['kits'][0]] if e['kits'] else None,
                           'face': bool(e.get('look')), 'none': bool(e.get('none'))} if e.get('code') else {})})
            t2, inv2 = t3, inv3
    if t2 == t and inv2 == inv0:
        return b, [], []
    s0.set_text(CL.LOOKS, t2)
    if inv2 != inv0:
        s0.set_text(money.SEC_INV, inv2)
    out = s0.build()
    end = len(out.rstrip(b'\0'))                           # 2.2.0: the zeros at the end as the game writes them, 2 to 17 (money._padding;
    out = out[:end] + b'\0' * money._padding(end)          # Save.build() fills a shorter save up to its old length: 12,004 zeros)
    if size and not ch_on(ch) and (size - end == pad or pad is None and 2 <= size - end <= 17):
        out = out[:end] + b'\0' * (size - end)             # as long as before that part: its very zeros again (another tool's, too)
    _check(b, out, inv2 != inv0)
    # settled: the same choice again changes nothing (what is on stays on, what is off stays off)
    again = {w: {'on': [{'id': e['id'], **({'colour': c} if c else {})} for e, c in ch[w]['on']]} for w in ch if ch[w]['on']}
    if again and _check_again and apply(out, again, _check_again=False)[0] != out:
        raise PartsError('verify_failed', 'again')
    tt = fl.Save(out).text(CL.LOOKS)
    for w in ch:
        have = {x['id'] for x in read_text(tt, w)}
        if any(not _is_on(tt, w, e, have) for e, _ in ch[w]['on']):
            raise PartsError('verify_failed', 'read')
        for e in ch[w]['off']:
            if _is_on(tt, w, e, have) and not (e.get('code') and _filled(tt, w, e, lk0.get(w))):
                raise PartsError('verify_failed', 'read')
    return out, log, new


def _filled(t, who, e, look):
    """A code taken off is still there because it is what "Take off" gives back at its place (the look that is on has that very piece); an
    EMPTY place stays empty because the own look has nothing there either."""
    if e.get('none'):
        return not HC.fill(who, e['place'], 'own_only', True)
    return any(x[0] == e['kits'][0] for x in HC.fill(who, e['place'], look))


def ch_on(ch):
    return any(c['on'] for c in ch.values())


def _whole_look(who, look):
    """A look written whole, its drawing list too (Niko Bellic): a part over it would empty that list (CL._cache_extras), so it
    takes none, as the Hair editor changes no hair on it."""
    try:
        return look not in (None, 'own', 'mixed') and CL.recipe_of(CH._preset(WHO.index(who), look)) is not None
    except (KeyError, TypeError, ValueError, CH.PlayAsError):
        return False


def _age(c):
    return (c.get('at', 0), c.get('n', 0))


def _wears(t, who, e, s=None):
    s = s or _state(t, who)
    if e.get('none'):                                      # (an EMPTY place: "worn" while it is empty)
        return HC.on(who, s['recs'], s['st']['kits'][1] if s['st']['kits'] else None, e)
    take = set(e['kits'])
    return any(k in take for _, _, ks in s['recs'] for k, _ in ks) or any(k in take for k, _ in s['st']['kits'][1] or [])


def read_text(t, who):
    s = _state(t, who)
    worn = s['st']['kits'][1] if s['st']['kits'] else None
    return [{'id': e['id'], 'where': where} for e, where in _on(who, s['recs'], worn) if where == 'records' or e['kind'] in WORN_ONLY]   # (long nails: worn only)


def _colour_now(t, who, e):
    s = _state(t, who)
    base = {k for k, _ in (next((k for sl, _, k in s['recs'] if sl == CL.BASE_LOOK), None) or s['recs'][0][2])}
    mine = [k for k in e['colours'] if k not in CD.OWN[who]]
    return 'its' if any(k in base for k in mine) else 'own'


def _check(b, out, inv):
    """Only PlayerAppearance (and the inventory when a row came out or went back) differs."""
    a, z = fl.Save(b), fl.Save(out)
    ok = {a.index(CL.LOOKS)} | ({a.index(money.SEC_INV)} if inv else set())
    if len(a.secs) != len(z.secs) or any(x != y for i, (x, y) in enumerate(zip(a.secs, z.secs)) if i not in ok):
        raise PartsError('verify_failed', 'sections')
    if inv:
        x, y = guns._inventories(a.text(money.SEC_INV))[1], guns._inventories(z.text(money.SEC_INV))[1]
        if len(x) != len(y):
            raise PartsError('verify_failed', 'inventory')


# ---------------------------------------------------------------- the copies on this PC (as own_looks.py keeps own looks)
COPIES = 60


def _file(folder, account, who):
    return Path(folder) / ('%s-%s.json' % (re.sub(r'[^0-9A-Za-z_-]', '_', str(account or 'unknown'))[:64], who))


def _copy_ok(c):
    try:
        return (isinstance(c, dict) and isinstance(c['id'], str) and isinstance(c['slot'], str) and isinstance(c['game'], str)
                and type(c['at']) is int and all(isinstance(c[x], dict) for x in ('before', 'after'))
                and all(isinstance(c[x]['recs'], dict) and isinstance(c[x]['ptr'], dict) for x in ('before', 'after'))
                and all(_kits_of(v) is not None for x in ('before', 'after') for v in c[x]['recs'].values())
                and all(c[x]['worn'] is None or _kits_of(c[x]['worn']) is not None for x in ('before', 'after'))
                and (c.get('row') is None or CL._row_copy_ok(c.get('who') or 'lucia', c['row']))
                and (c.get('makeup') is None or GF.kept_ok(c['makeup'])))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def looks(b):
    """{'lucia'|'jason': the look that is on (characters.read's 'now'), or None where it cannot be read}."""
    out = dict.fromkeys(WHO)
    try:
        sec = CH._section(b)
    except Exception:
        return out
    for inv, who in enumerate(WHO):
        try:
            out[who] = CH._state(sec, inv)['now']
        except (CH.PlayAsError, KeyError, TypeError, ValueError):
            pass
    return out


def went(b, new):
    """{'lucia'|'jason': the ids of the parts that were on in the save b and went when another look came on in new: not on there any
    more, or on because the new look has that very piece itself}: nothing is left of them to take off."""
    def on(x):
        t, out = _texts(x)[1], {}
        for who in WHO:
            try:
                s = _state(t, who)
                out[who] = {e['id'] for e in offer()[who] if _wears(t, who, e, s)}
            except PartsError:
                out[who] = set()
        return out
    was, now, before, after, out = looks(b), looks(new), on(b), on(new), {}
    for inv, who in enumerate(WHO):
        its = set()
        if was[who] != now[who]:
            try:
                p = CH._preset(inv, now[who])
                its = {k for g in CL.GROUPS for k, _ in p[g]}
            except (KeyError, TypeError, ValueError, CH.PlayAsError):      # the own look, a mix, one built from ids
                pass
        out[who] = {i for i in before[who] if i not in after[who] or its & set(entry(who, i)['kits'])}
    return out


def under(b, who, kept_=()):
    """(the save b with the character's parts from others taken off, [{'id', 'colour'}] of them) where that leaves the own look; (None,
    []) otherwise (UNDER A SWAP). kept_: the copies of kept(), those with one come off first."""
    try:
        rows = [x for c in read(b, {who: list(kept_)})['characters'] if c['who'] == who and not c['problem'] for x in c['on']]
    except (PartsError, CH.PlayAsError, money.SaveError, fl.FeatureError, KeyError, TypeError, ValueError):
        return None, []
    for ids in ([x['id'] for x in rows if x['copy']], [x['id'] for x in rows]):
        try:
            out = apply(b, {who: {'off': ids}}, {who: list(kept_)})[0] if ids else b
        except (PartsError, CH.PlayAsError, money.SaveError, fl.FeatureError, KeyError, TypeError, ValueError):
            continue
        if looks(out)[who] == 'own':
            return out, [{k: x[k] for k in ('id', 'colour') if k in x} for x in rows if x['id'] in ids]
    return None, []


def _backs(folder, account, who):
    try:
        d = json.loads(_file(folder, account, who).read_text('utf-8'))
        return [x for x in d.get('back', []) if isinstance(x, dict) and isinstance(x.get('slot'), str) and isinstance(x.get('game'), str)
                and isinstance(x.get('parts'), list) and all(isinstance(p, dict) and set(p) <= {'id', 'colour'} and entry(who, p.get('id')) for p in x['parts'])]
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def back(folder, account, slot, game, who):
    """[{'id', 'colour'}]: the parts that were on this save's own look when another look went over it (UNDER A SWAP)."""
    return next((x['parts'] for x in _backs(folder, account, who) if (x['slot'], x['game']) == (slot, game)), [])


def keep_back(folder, account, slot, game, who, parts):
    """Keep them ([]: none any more). OSError when it did not work."""
    if back(folder, account, slot, game, who) == parts:
        return
    p = _file(folder, account, who)
    try:
        d = json.loads(p.read_text('utf-8'))
        copies = [c for c in d.get('copies', []) if _copy_ok(c)]
    except (OSError, ValueError, AttributeError, TypeError):
        copies = []
    rest = [x for x in _backs(folder, account, who) if (x['slot'], x['game']) != (slot, game)]
    _write(p, copies, rest + ([{'slot': slot, 'game': game, 'parts': parts}] if parts else []))
    if back(folder, account, slot, game, who) != parts:
        raise OSError('the parts under the look do not read back')


def _write(p, copies, backs):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps({'v': 1, 'copies': copies, **({'back': backs[-COPIES:]} if backs else {})}), 'utf-8')
    os.replace(tmp, p)


def _over(c, look):
    """A copy counts for the look that is on: it says so, or it was kept before copies said it, or that look is not known."""
    return look is None or not c.get('look') or look in c['look']


def kept(folder, account, slot, game, who, look=None):
    """The copies kept for this save (slot and game, characters.game) and, with look, over that look, the oldest first; []
    without a readable file."""
    try:
        d = json.loads(_file(folder, account, who).read_text('utf-8'))
        return [c for c in d.get('copies', []) if _copy_ok(c) and c['slot'] == slot and c['game'] == game and _over(c, look)]
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def keep(folder, account, slot, games, new, gone=(), now=None, over=None):
    """Write the copies of apply() for this save; gone: [(who, id)] taken off (their copies go). games: {who: game}. over: {who:
    the looks that were on before and after} (looks()), kept with each copy: a copy over another look stays beside it.
    OSError when it did not work (then no part goes into the save)."""
    for who in WHO:
        mine = [c for w, c in new if w == who]
        off = {i for w, i in gone if w == who}
        if not mine and not off:
            continue
        p = _file(folder, account, who)
        try:
            d = json.loads(p.read_text('utf-8'))
            old = [c for c in d.get('copies', []) if _copy_ok(c)]
        except (OSError, ValueError, AttributeError, TypeError):
            old = []
        g, on = games.get(who) or '', sorted({x for x in (over or {}).get(who) or () if x})
        here = lambda c: c['slot'] == slot and c['game'] == g and (not on or any(_over(c, x) for x in on))          # noqa: E731
        ids = {c['id'] for c in mine} | off
        old = [c for c in old if not (here(c) and c['id'] in ids)]
        at = int(time.time() if now is None else now)
        old += [dict(c, slot=slot, game=g, at=at, who=who, **({'look': on} if on else {})) for c in mine]
        while len(old) > COPIES:
            del old[0]
        _write(p, old, _backs(folder, account, who))
        got = {c['id'] for c in kept(folder, account, slot, g, who) if not on or any(_over(c, x) for x in on)}
        if not {c['id'] for c in mine} <= got or got & off:
            raise OSError('the kept parts do not read back')


def view(b, kept_=None):
    """/api/look_parts: {'offer', 'characters': read()'s, 'kinds', 'credit'}."""
    return {'offer': offer(), 'kinds': KINDS, 'credit': CREDIT, **read(b, kept_)}

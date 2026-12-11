# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Saved Outfits rules (10 limit, hidden 6th slot) from Save Garage's engine/outfits.py notes.
"""Outfits for 0.4.0: each character's garments and saved outfits, read, added and taken back (a Neon Tide 0.5.18 port; the
code is our own, the ideas are credited where they are used, for NOTICE.md).

Every write is made the way engine/money.py makes its edits: money._load, the change on the section text only (values
inserted or replaced in place, never a re-serialised JSON), a check that the section reads back as the old one plus
exactly that change (money._check / money._verify_unlocks), then money._rebuild, which writes the game's tail ']\\r\\n}'
and its zero padding. money.py itself is not changed: it is only called.

  read(b)                          both characters: garments(b, n) and outfits(b, n)
  garments(b, nth)                 the character's clothing rows (owned = under the wardrobe root; lockers apart)
  outfits(b, nth)                  its 31 saved-outfit slots, which preset each one is, Active / Preferred, free safe slots
  wardrobe_list(b, nth)            money.wardrobe_list plus names, groups, codes and trials, plus the Neon Tide garments it lacks
  items_for(nth, picks)            the garment items of the page's picks (wardrobe_list indexes)
  outfit_list(b, nth)              the presets offered to that character, for the page (the plan's /api/catalog 'outfits')
  apply(b, nth, garments, presets, wear)   -> (new bytes, record): add garments, put presets into free safe slots, wear one
  wear_main(b, nth, record=None)   -> (new bytes, record): Active / Preferred off the safe slots again (the record's old
                                      values, else the main outfit 0x9d26590d)
  undo(b, record)                  -> new bytes: exactly what apply / wear_main changed goes back
  unlock_rows(ents, secs), apply_changes(ents, secs, changes, log), trial_picks(changes)   the plan's scan rows, patch
                                      changes and the trial gate's input (KINDS: the row kinds this module writes)
Section-level writers, for money.patch when this is merged: _add_garments, _remove_garments, _put_presets, _wear_back,
_undo_outfits.

FORMAT (evidence in notes/outfits.md: Neon Tide's source and the 149 distinct decrypted saves on this PC, 2026-12-01)
  Garments: each character's clothing table, inventory section 0xd3f59a5e > $0x789bdd41[n] > $0x9098d12e (list 4): 7 columns
    in this order Guids, ParentGuidIndices, ItemIds, SlotIds, Quantities, worn flag $0x63b44f39, state $0x9dac6294 (298/298
    tables); every row is registered in Items $0xabb1e011 as (row << 4) | 4 (rows 0..n-1, 298/298). Owned = a row under the
    character's wardrobe root (main-list row joaat('wardrobe') at joaat('slotid_wardrobe'), one per inventory, 298/298).
    "Unlocked" is the same thing: NinjaSaves' paid "unlock" only added such rows (session 20261127-110315 -> 170322).
    Rows under a container_locker row are owned clothes put away in a locker; they are listed apart and never written.
  Saved outfits: section 0x9653b39d (PlayerAppearance) > $0x32fe6867, one entry per character by $key (joaat player_lucia
    0xd058819f / player_jason 0x072b3ff4; Jason is first in every save, so it is never taken by position), each with
    PlayerSavedOutfits $0x05d6ce7c (31 slots, the same keys in the same order in 298/298 entries, each exactly {$key,
    IncludedKits $0xfb5bb20d, $0x890aca98 [], label $0xce95106e, $0xd690d968}), ActiveOutfitSlot $0x6a7e136d and
    PreferredActiveOutfitSlot $0x8272bc03. A kit is {KitName $0x65121749, StateName $0x3eaddcd7}, every hash written
    {"$data":"0x%08x"}, lowercase, no spaces (36,272 kits in 9,238 slots).
"""
import bisect, hashlib, json, os, re, sys

import money as M      # engine/money.py; only its functions are called (nothing at import time, so money may import this)

# ---- the save's keys and hashes (each joaat name is re-hashed in engine/test_neon_outfits.py) ----
CODE = '$0x7a47cb05'
SEC_INV, SEC_LOOKS = 0xd3f59a5e, 0x9653b39d                 # Inventories; PlayerAppearance (money.SEC_INV, SEC_LOOKS)
K_INV_ID, K_MAIN, K_ITEMS, K_PARENTS = '$0x3e226822', '$0xfc8f2620', '$0xabb1e011', '$0xd558e4da'
K_GUID, K_PARENT, K_ITEM, K_SLOT, K_QTY, K_FLAG = '$0xb4bfeab1', '$0xc5730137', '$0xbe8e255c', '$0x12ae4287', '$0xe3fead7a', '$0x63b44f39'
K_WARD_LIST, K_WEAR = '$0x9098d12e', '$0x9dac6294'          # the clothing table (list 4) and its state column
WARD_COLS = (K_GUID, K_PARENT, K_ITEM, K_SLOT, K_QTY, K_FLAG, K_WEAR)      # the order the game writes them in
LIST_CLOTHING = 4
INVENTORY_ID = (0xc0000002, 0xc0000003)                     # character 0 Lucia, 1 Jason, the inventories' fixed order
WARDROBE_ROOT, WARDROBE_SLOT = 0x350bcc77, 0x3dabbfa7       # joaat('wardrobe'), joaat('slotid_wardrobe')
LOCKER, LOCKER_SLOT = 0x2e49ab82, 0x1dd52122                # joaat('container_locker'), joaat('slotid_locker')
K_PER_CHAR, K_SAVED, K_KITS, K_KIT, K_STATE = '$0x32fe6867', '$0x05d6ce7c', '$0xfb5bb20d', '$0x65121749', '$0x3eaddcd7'
K_ACTIVE, K_PREF, K_X, K_LABEL, K_ORDER = '$0x6a7e136d', '$0x8272bc03', '$0x890aca98', '$0xce95106e', '$0xd690d968'
SLOT_MEMBERS = ('$key', K_KITS, K_X, K_LABEL, K_ORDER)
PEDS, WHO = (0xd058819f, 0x072b3ff4), ('Lucia', 'Jason')    # joaat('player_lucia'), joaat('player_jason') (money.PEDS)
STATE_BASE = 0x44e21c90                                     # joaat('base'), the state of 34,112 of 36,272 kits
# The 31 slot keys, in the order every save lists them (ascending), the same for both characters in 298/298 entries.
SLOT_KEYS = (0x1116fccb, 0x13cbed55, 0x1d58649e, 0x2750d0b2, 0x3db5f65a, 0x41e5e6b6, 0x44a72b72, 0x548503aa, 0x563e915a,
             0x5ced8cf1, 0x5f255430, 0x687cb981, 0x6d89bedc, 0x765d2dbe, 0x85cfe63f, 0x880274e1, 0x89db5aec, 0x9c0b9d3b,
             0x9d26590d, 0x9dc7a0b3, 0xa1205245, 0xa714bf1a, 0xb8a05664, 0xca6379ea, 0xd7dcbfc1, 0xe251a9c6, 0xe2c176d8,
             0xebb951c3, 0xfad4d047, 0xfd375f91, 0xfefd631d)
# Label slots: they carry a non-zero label exactly when they hold kits (never one without the other) and the only non-main
# Preferred values are among them: most likely the in-game "Saved outfits". Written only by _put_named (0.6.5).
LABEL_SLOTS = frozenset((0x563e915a, 0x6d89bedc, 0x880274e1, 0x9c0b9d3b, 0x9dc7a0b3, 0xa1205245, 0xb8a05664, 0xca6379ea,
                         0xe251a9c6, 0xfd375f91, 0xfefd631d))
# 0.6.5, the game's Saved Outfits list (facts from Save Garage 1.51.0 outfits.py, GPL-3.0, NotHGM; PS5-tested there 2-4 Dec
# 2026): the label slots are that list, in the save's order. The game lists at most 10 of them ("10/10 outfits created");
# the 6th, a1205245, it never lists (an outfit put there does not show), so nothing is written into it (it may still be
# emptied). A slot is free when it holds the game's empty record (no kits, label 0, flag 0) or a leftover (no kits, a label
# other than the game's "Outfit": the game empties an outfit it rejects at a load and keeps the name). An outfit is the
# whole record: kits, label (the game's WardrobeName text hash) and flag ($0xd690d968, a small number).
LABEL_ORDER = tuple(k for k in SLOT_KEYS if k in LABEL_SLOTS)
HIDDEN_SLOT = 0xa1205245
LISTED = tuple(k for k in LABEL_ORDER if k != HIDDEN_SLOT)
LIST_LIMIT = 10
OUTFIT_LABEL = 0xcbe62f7c        # "Outfit", the name the game gives an outfit a player saves
MAIN_SLOT = 0x9d26590d          # Preferred in 289/298 entries (the rest: a label slot); full in every save (298/298)
# Where a preset may go (the plan's PRESET_SLOTS): slots without a label that game-written saves leave empty and never
# make Active or Preferred (0 of 298 entries). Re-derived 2026-12-01 on the 149 distinct saves on this PC (298 character
# entries): empty in some entries and never Active/Preferred are these 6 plus e2c176d8 (Lucia's and Jason's bathrobe when
# full) and fad4d047 (empty in 1 of 298 entries); those two are left out, as in the draft plan, as outfits the game fills
# itself. Two kinds (red-team finding 2; survey engine-side in notes/outfits.md, per character, 149 saves):
#   'set'      13cbed55, 2750d0b2, a714bf1a: when the game fills them, always a whole set of 30-60 kits (Lucia 27/111/8,
#              Jason 27/111/11 of 149 saves). Presets go here first. P8 (13cbed55, Jason) releases this kind.
#   'activity' 548503aa, 85cfe63f, d7dcbfc1: when the game fills them, 1-2 swim or sport kits (Jason 90/90/34 of 149;
#              Lucia 548503aa 90/149, 85cfe63f and d7dcbfc1 never: NEVER_FILLED). The game may rewrite them when the
#              character swims or trains (UNPROVEN): used only when a caller allows the kind (owner build, or once a
#              P8c test passes), and only after every free set slot.
SET_SLOTS = (0x13cbed55, 0x2750d0b2, 0xa714bf1a)
ACTIVITY_SLOTS = (0x548503aa, 0x85cfe63f, 0xd7dcbfc1)
PRESET_SLOTS = SET_SLOTS + ACTIVITY_SLOTS                  # the order presets fill them in
SLOT_KIND = dict([(k, 'set') for k in SET_SLOTS] + [(k, 'activity') for k in ACTIVITY_SLOTS])
SLOT_KINDS = ('set', 'activity')
NEVER_FILLED = {0: frozenset((0x85cfe63f, 0xd7dcbfc1)), 1: frozenset()}     # safe slots the game never filled (149 saves)
KITS_MAX = 60                   # Neon Tide closet.rs OUTFIT_MAX; also the most kits a game-written slot holds (10 slots)
# The 6 "body set" presets (Naked and the full sets: 48-56 kits with another player's tattoos, hair style and colour):
# offered only when the owner allows them (the plan's tested().body_sets).
BODY_SETS = frozenset((0, 2, 4, 27, 29, 31))
# Uncensored looks (2026-12-05, the owner's ask: "put them ... in a tab ... uncensored outfits"): the presets that are a
# naked body or underwear only. Display only: the page shows them in their own tab; what is offered and written is the same.
#   Lucia: 0 Naked, 9 Underwear, 10 Shower towel, 12 G-string, 20 Hoodie and underwear, 21 Thong
#   Jason: 27 Naked, 35 Boxers, 36 Shower towel
UNCENSORED = frozenset((0, 9, 10, 12, 20, 21, 27, 35, 36))
# 2026-12-05 (the owner): his own Lucia wears preset 0 (all 48 kits, his 100% save SARC0005) and he wants it shown under
# this name. Display only: the kits written are the same.
NAMES = {0: '+18 Lucia Full Body'}
# The Neon Tide garments that unlocks.json lacks but a game-written save on this PC holds as a clothing row (in the slot
# garments.json gives): the other 22 it lacks were never seen in a save here, so they are trials (their slot is Neon
# Tide's claim). Survey 2026-12-01, 149 distinct saves.
SEEN_EXTRAS = frozenset((0x37327447, 0x1bf9d808, 0x33b8ad09, 0x7beb37b4, 0x48f189d4))
# The scan-row kinds this module writes (money.patch hook 2 takes these changes out BEFORE its newValue cap). 'garments'
# are the garments.json garments unlocks.json lacks (wardrobe_list indexes from len(unlocks wardrobe) on): a new kind of
# their own, so that the release switch, the trial gate (trial_picks) and the Items policy see them; the 0.3.x 'wardrobe'
# row (unlocks.json only, Max included) does not change.
KINDS = ('presets', 'outfitwear', 'garments', 'named')     # 'named' (0.6.5): the game's Saved Outfits list
MASK = 0xffffffff
_HASH = re.compile(r'\{"\$data":"0x([0-9a-f]{8})"\}')
_KEY = re.compile(r'"0x([0-9a-f]{8})"')
_HEX8 = re.compile(r'[0-9a-f]{8}')
_CAT = {}


# ---------------------------------------------------------------------------------------------------- the data
def _neon_dir():
    base = getattr(sys, '_MEIPASS', None)            # the frozen build, as money.unlocks() finds unlocks.json
    return os.path.join(base, 'engine', 'neon') if base else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'neon')


def catalog():
    """engine/neon garments.json and outfit_presets.json, loaded once. On a missing or damaged file it stays empty with
    ok False, so nothing new is offered and nothing new can be written (fail closed); the unlocks.json wardrobe of
    0.3.x stays as it is (garment_catalog)."""
    if _CAT:
        return _CAT
    try:
        with open(os.path.join(_neon_dir(), 'garments.json'), encoding='utf-8') as f:
            g = json.load(f)
        with open(os.path.join(_neon_dir(), 'outfit_presets.json'), encoding='utf-8') as f:
            p = json.load(f)
        garments = [x for x in g['garments'] if _u32(x.get('item')) and _u32(x.get('slot')) and x.get('character') in WHO]
        # 2026-12-04 Trial: clothes game-written saves hold that garments.json lacks (garments_extra.json; item and slot
        # from the saves). A missing or damaged extra file only leaves them out.
        # 2026-12-10 Trial: its rows with src six.mics.dev (ids that site marks as in the character's wardrobe, owned in real
        # saves here) come last, after wardrobe_ps5.json's, so that no older index moves.
        late = []
        try:
            with open(os.path.join(_neon_dir(), 'garments_extra.json'), encoding='utf-8') as f:
                have = {x['item'] for x in garments}
                rows = json.load(f)['garments']
                garments += [dict(x, extra=True, cut=None) for x in rows if _u32(x.get('item')) and _u32(x.get('slot'))
                             and x.get('character') in WHO and x['item'] not in have and x.get('src') != 'six.mics.dev']
                late = [x for x in rows if isinstance(x, dict) and x.get('src') == 'six.mics.dev']
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            late = []
        # 0.6.5 (tools/sg_wardrobe_extract.py, Save Garage 1.51.0 facts): clothes the game keeps that we lacked (Trial),
        # and the story clothes, hideout watches and PS5-dropped garments the bulk unlock leaves out. A missing or damaged
        # file only leaves them out (nothing is flagged then).
        story = watch = drop = frozenset()
        try:
            with open(os.path.join(_neon_dir(), 'wardrobe_ps5.json'), encoding='utf-8') as f:
                w = json.load(f)
            hx = lambda k: frozenset(int(h, 16) for h in w[k] if re.fullmatch(r'[0-9a-f]{8}', h))
            story, watch, drop = hx('story'), hx('watch'), hx('dropped')
            have = {x['item'] for x in garments}
            garments += [dict(x, extra=True, ps5=True, cut=None) for x in w['garments'] if _u32(x.get('item')) and _u32(x.get('slot'))
                         and x.get('character') in WHO and x['item'] not in have and x['item'] not in drop | story | watch]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            story = watch = drop = frozenset()
        # never one a PS5 dropped (none at all without that list: fail closed); story pieces and watches keep their marks
        have = {x['item'] for x in garments}
        garments += [dict(x, extra=True, cut=None) for x in late if drop and _u32(x.get('item')) and _u32(x.get('slot'))
                     and x.get('character') in WHO and x['item'] not in have and x['item'] not in drop]
        groups = {s['hash'] & MASK: s['group'] for s in g['slots']}
        groups.update({x['slot'] & MASK: x['group'] for x in garments if x.get('ps5') and (x['slot'] & MASK) not in groups})
        rank = {name: k for k, name in enumerate(g['groups'])}
        presets = []
        for k, x in enumerate(p['presets']):
            kits = [(int(c['item']), int(c['state'])) for c in x['kits']]
            if x['index'] != k or x['character_index'] not in (0, 1) or not 0 < len(kits) <= KITS_MAX \
                    or not all(_u32(i) and _u32(s) for i, s in kits):
                continue                              # never offered: a preset this module could not write as is
            presets.append({'i': k, 'nth': x['character_index'], 'name': x.get('name'), 'detail': x.get('detail'),
                            'summary': x.get('summary'), 'kits': kits, 'bodySet': k in BODY_SETS, 'pic': None})
        presets += own_presets(len(p['presets']))
        photos = own_photos()
        _photo_on(presets, photos)
        named = named_outfits()
        _photo_on(named, photos)
        named += preset_named(presets, named)
        _CAT.update(ok=True, garments=garments, by_item={x['item']: x for x in garments}, groups=groups, rank=rank,
                    presets=presets, story=story, watch=watch, dropped=drop, named=named, labels=named_labels(),
                    photos=photos)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        _CAT.clear()
        _CAT.update(ok=False, garments=[], by_item={}, groups={}, rank={}, presets=[], story=frozenset(), watch=frozenset(),
                    dropped=frozenset(), named=[], labels={}, photos=[])
    return _CAT


def named_labels():
    """0.6.5: {label: the game's text} of named_outfits.json (display only), or {}."""
    try:
        with open(os.path.join(_neon_dir(), 'named_outfits.json'), encoding='utf-8') as f:
            d = json.load(f)['labels']
        return {int(k, 16): v.strip()[:60] for k, v in d.items() if _HEX8.fullmatch(k) and isinstance(v, str) and v.strip()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def named_outfits():
    """0.6.5: engine/neon/named_outfits.json (tools/sg_outfit_extract.py, Save Garage 1.51.0 facts): Save Garage's 50
    named outfits, for the game's Saved Outfits list (20 of them are also one of our presets: 'preset'). Each {n (its
    index in the file), nth, name, variant, label, flag, src, ps5, kits, pic, preset}. One that is not the known shape is
    left out (the others keep their n); a missing or damaged file: none."""
    try:
        with open(os.path.join(_neon_dir(), 'named_outfits.json'), encoding='utf-8') as f:
            rows = json.load(f)['outfits']
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = []
    for j, x in enumerate(rows if isinstance(rows, list) else []):
        try:
            kits = [(int(i), int(s)) for i, s in x['kits']]
            name, var = x.get('name'), x.get('variant')
            if x['nth'] not in (0, 1) or type(x['nth']) is not int or not 0 < len(kits) <= KITS_MAX \
                    or not all(_u32(i) and _u32(s) for i, s in kits) or len({i for i, _ in kits}) != len(kits) \
                    or not _u32(x['label']) or x['label'] == 0 \
                    or type(x['flag']) is not int or not 0 <= x['flag'] < 100 \
                    or not (name is None or isinstance(name, str) and 0 < len(name) <= 60) \
                    or not (var is None or isinstance(var, str) and 0 < len(var) <= 40):
                continue
            pre = x.get('preset')
            out.append({'n': j, 'nth': x['nth'], 'name': name, 'variant': var, 'label': x['label'], 'flag': x['flag'],
                        'src': str(x.get('src') or '')[:12], 'ps5': x.get('ps5') is True, 'kits': kits, 'pic': None,
                        'preset': pre if type(pre) is int and pre >= 0 else None})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


PRESET_N0 = 1000        # a preset's n in the game's list: 1000 + its preset number (named_outfits.json's are 0, 1, ...)


def preset_named(presets, named):
    """0.6.5 (the owner, 2026-12-06: "all the outfits are broken"): our presets in the game's Saved Outfits list too. A
    preset alone goes into a slot the game's wardrobe does not list (PRESET_SLOTS), so the player never sees it there;
    Save Garage's PS5 tests show the wardrobe lists the label slots (LISTED). Here each preset is offered for the list
    as an outfit the player saved: the game's own "Outfit" label (OUTFIT_LABEL, the name the game gives a saved outfit),
    flag 0, its kits as they are. Left out: the body sets (another player's whole body, tattoos and hair: BODY_SETS)
    and a preset named_outfits.json already has (same character and kits: it is offered under its game name). n =
    PRESET_N0 + the preset number; 'preset' the number, 'pic' the owner's own picture of it (or None). Untested on any
    PS5: a trial like the rest of the list.
    2026-12-11 (review): also left out, an own outfit marked "trial" (ownTrial: from a share code, pieces in no garment
    list, not tried on a PS5). Its note says so on its own tile; a tile of this list has no place for that note, and
    the Outfit editor's check refuses those pieces for a list place, so it is not offered for the list."""
    have = {(x['nth'], tuple(x['kits'])) for x in named}
    out = []
    for p in presets:
        kits = [tuple(k) for k in p['kits']]
        if p.get('bodySet') or p['i'] in BODY_SETS or (p['nth'], tuple(kits)) in have or not 0 < len(kits) <= KITS_MAX \
                or len({i for i, _ in kits}) != len(kits) or p.get('ownTrial'):
            continue
        name = NAMES.get(p['i']) or p.get('name') or p.get('summary')
        out.append({'n': PRESET_N0 + p['i'], 'nth': p['nth'],
                    'name': name.strip()[:60] if isinstance(name, str) and name.strip() else None, 'variant': None,
                    'label': OUTFIT_LABEL, 'flag': 0, 'src': 'preset', 'ps5': False, 'kits': kits,
                    'pic': p.get('pic'), 'preset': p['i']})
        have.add((p['nth'], tuple(kits)))
    return out


def _engine_dir():
    base = getattr(sys, '_MEIPASS', None)
    return os.path.join(base, 'engine') if base else os.path.dirname(os.path.abspath(__file__))


def own_presets(first):
    """2026-12-05: the owner's own outfits, engine/rims/outfits.json (kits copied from his game-written saves, a picture
    of his own in rims/outfits/<pic>.webp): numbered from `first` on (after outfit_presets.json's), in the file's order.
    One that is not the known shape is left out, and the ones after it keep their numbers; a missing or damaged file:
    none (the others stay)."""
    try:
        with open(os.path.join(_engine_dir(), 'rims', 'outfits.json'), encoding='utf-8') as f:
            rows = json.load(f)['presets']
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = []
    for j, x in enumerate(rows if isinstance(rows, list) else []):
        try:
            kits = [(int(c['item']), int(c['state'])) for c in x['kits']]
            pic, sha = x.get('pic'), x.get('pic_sha256')
            if x['character_index'] not in (0, 1) or not 0 < len(kits) <= KITS_MAX or not all(_u32(i) and _u32(s) for i, s in kits)                     or not isinstance(x.get('name'), str) or not x['name'].strip():
                continue
            ok_pic = isinstance(pic, str) and re.fullmatch(r'[a-z0-9_]{1,48}', pic) and isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{64}', sha)
            out.append({'i': first + j, 'nth': x['character_index'], 'name': x['name'].strip()[:60], 'detail': None, 'summary': None,
                        'kits': kits, 'bodySet': False, 'pic': pic if ok_pic else None, 'picSha': sha if ok_pic else None, 'own': True,
                        # 0.8.9: an own outfit marked "trial" (a shared code's, not tried on a PS5) and its note, for the page
                        'ownTrial': x.get('trial') is True, 'note': x['note'].strip()[:300] if isinstance(x.get('note'), str) else None})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


def own_pic(stem):
    """The sha256 an own outfit's picture must have (GET /pic/o/<stem>.webp), or None: an own outfit's or an own photo's."""
    if not stem:
        return None
    c = catalog()
    return next((p['picSha'] for p in c['presets'] if p.get('own') and p.get('pic') == stem), None) \
        or next((x['picSha'] for x in c.get('photos') or [] if x['pic'] == stem), None)


def kits_fp(nth, kits):
    """A look's fingerprint: character nth and its kits (garment, state), in any order. Two records with the same
    fingerprint dress the character the same (the label, the flag and the slot are not part of the look)."""
    txt = '%d|' % nth + ','.join('%08x:%08x' % (int(i) & 0xffffffff, int(s) & 0xffffffff) for i, s in sorted(kits))
    return hashlib.sha256(txt.encode()).hexdigest()[:16]


GAME_GROUPS = ('everyday', 'brands', 'work', 'home')   # 2026-12-07: the Outfits page's filter chips for the game's own outfits


def own_photos():
    """2026-12-06 (the owner: "this have all outfits, we can do them with photos and put the on Jason ... when i change
    out fits it will change on him"): his PS5 screenshots of outfits, engine/rims/outfits.json 'photos' (a picture of his
    own in rims/outfits/<pic>.webp, checked by its sha256). Each {nth, name, fp, pic, picSha, adult, base}: fp =
    kits_fp of the outfit his save held when he took the photo, so a photo goes only on an outfit with exactly those
    kits (_photo_on); base: the character in one of the game's own outfits, the picture the Outfits page starts on
    (no fp). adult: naked or underwear only (shown blurred until asked). One not the known shape is left out; a missing
    or damaged file: none."""
    try:
        with open(os.path.join(_engine_dir(), 'rims', 'outfits.json'), encoding='utf-8') as f:
            rows = json.load(f).get('photos') or []
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    out = []
    for x in rows if isinstance(rows, list) else []:
        try:
            pic, sha, fp, base = x['pic'], x['pic_sha256'], x.get('fp'), x.get('base') is True
            game, group = x.get('game'), x.get('group')     # 2026-12-07: one of the game's own outfits (no fp)
            if game is not None and (type(game) is not int or not 1 <= game <= 99 or group not in GAME_GROUPS or fp is not None):
                continue
            if x['character_index'] not in (0, 1) or not re.fullmatch(r'[a-z0-9_]{1,48}', pic) \
                    or not re.fullmatch(r'[0-9a-f]{64}', sha) or not isinstance(x.get('name'), str) or not x['name'].strip() \
                    or (base and fp is not None) or (not base and game is None and not re.fullmatch(r'[0-9a-f]{16}', str(fp))):
                continue
            note = x.get('note')
            out.append({'nth': x['character_index'], 'name': x['name'].strip()[:60], 'fp': fp, 'pic': pic, 'picSha': sha,
                        'adult': x.get('adult') is True, 'base': base, 'game': game, 'group': group if game else None,
                        'note': note.strip()[:80] if game and isinstance(note, str) and note.strip() else None})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


def _photo_on(looks, photos):
    """Give each look without a picture the owner's photo of exactly its kits (kits_fp), if he has one."""
    by = {x['fp']: x['pic'] for x in photos if x['fp']}
    for x in looks:
        if not x.get('pic'):
            x['pic'] = by.get(kits_fp(x['nth'], x['kits'])) or x.get('pic')


def photo_info(nth):
    """For the Outfits page: {'base': {pic, name} or None (the character's start picture), 'adult': [stems], 'game': the
    game's own outfits with a photo [{n (its number in the game's list), name, pic, group, note, base}], 'names': {pic: the
    name of the outfit a Saved Outfits photo shows}}."""
    ph = catalog().get('photos') or []
    base = next(({'pic': x['pic'], 'name': x['name']} for x in ph if x['base'] and x['nth'] == nth), None)
    game, seen = [], set()      # 2026-12-07: the game's own outfits (Wardrobe -> Outfits), one photo each, in the game's order
    for x in sorted((x for x in ph if x.get('game') and x['nth'] == nth), key=lambda x: x['game']):
        if x['game'] not in seen:
            seen.add(x['game'])
            game.append({'n': x['game'], 'name': x['name'], 'pic': x['pic'], 'group': x['group'], 'note': x['note'],
                         'base': x['base']})
    names = {x['pic']: x['name'] for x in ph if x['nth'] == nth and x['fp']}   # 2026-12-07: a photo's outfit name (Dirt Bike ...)
    return {'base': base, 'adult': sorted({x['pic'] for x in ph if x['adult']}), 'game': game, 'names': names}


_PICS = {}


def pics():
    """engine/rims/clothes.json, loaded once: {stem: sha256} of the clothes pictures (rims/clothes/<stem>.webp, six.mics.dev's,
    one per style: <type>_<rig>_<style>, e.g. hatbucket_fr1_007). Missing or damaged: no pictures."""
    if not _PICS:
        try:
            base = getattr(sys, '_MEIPASS', None)
            root = os.path.join(base, 'engine') if base else os.path.dirname(os.path.abspath(__file__))
            with open(os.path.join(root, 'rims', 'clothes.json'), encoding='utf-8') as f:
                d = json.load(f)
            _PICS.update({k: v for k, v in (d.get('pics') or {}).items()
                          if isinstance(k, str) and re.fullmatch(r'[a-z0-9_]{1,48}', k) and isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v)})
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        _PICS.setdefault('', '')                      # loaded (even when empty)
    return _PICS


_FAMS = {}


def families():
    """2026-12-10: engine/neon/garment_families.json (tools/sg_families_extract.py, Save Garage 1.56.0 by NotHGM, GPL-3.0),
    loaded once: {'items': {8 hex: (family key, family name or None, colour name or None, '#rrggbb' or None, flags)},
    'missions': names, 'names': {8 hex: name of an outfit piece}}. Display only (the Clothing and Outfits pages): no pick, check or write reads it. An entry of
    another shape is left out; a missing or damaged file: no families."""
    if not _FAMS:
        items, missions, names = {}, frozenset(), {}
        try:
            with open(os.path.join(_neon_dir(), 'garment_families.json'), encoding='utf-8') as f:
                d = json.load(f)
            fams = d['families']
            missions = frozenset(x for x in d.get('missions') or [] if isinstance(x, str))
            names = {h: n for h, n in (d.get('names') or {}).items() if _HEX8.fullmatch(h) and isinstance(n, str)}
            for h, v in d['items'].items():
                if not _HEX8.fullmatch(h) or not isinstance(v, list) or len(v) != 4 or type(v[0]) is not int \
                        or not 0 <= v[0] < len(fams) or type(v[3]) is not int:
                    continue
                key, name = fams[v[0]]
                if isinstance(key, str) and (name is None or isinstance(name, str)) and (v[1] is None or isinstance(v[1], str)) \
                        and (v[2] is None or isinstance(v[2], str) and re.fullmatch(r'#[0-9a-f]{6}', v[2])):
                    items[h] = (key, name, v[1], v[2], v[3])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            items, missions, names = {}, frozenset(), {}
        _FAMS.update(items=items, missions=missions, names=names)
    return _FAMS


def family_fields(item):
    """What the page shows of a garment's family: {} when the table does not hold this item hash."""
    v = families()['items'].get('%08x' % (item & MASK))
    return {'fam': v[0], 'famName': v[1], 'colourName': v[2], 'rgb': v[3], 'est': v[4]} if v else {}


def look_of(nth, kits):
    """Display only: the pieces of an outfit for its card, in the save's order: [[item 8 hex, name or None, our picture's
    stem or None], ...]. The name is the game's, else the one garments.json has; a costume piece has none. The picture is
    found as garment_catalog finds it: by the piece's code, else by its wardrobe item id (_item_pic)."""
    by, out = catalog().get('by_item') or {}, []
    for k in kits:
        h, g = '%08x' % (k[0] & MASK), by.get(k[0] & MASK)
        out.append([h, M.garment_names().get(h) or (g and g.get('name')) or families()['names'].get(h), _pic(g['code']) if g and g.get('code') else _item_pic(k[0] & MASK)])
    return out


def _pic(code):
    """The picture stem of a garment code '<type>_<rig>_<style>_<colour>', or None."""
    m = re.match(r'([a-z0-9]+)_(mr1|fr1)_(\d{3})', code or '')
    k = m and '%s_%s_%s' % m.groups()
    return k if k and pics().get(k) else None


def _item_pic(item):
    """2026-12-10: the picture stem of a garment no list here names a code for, by its wardrobe item id in six.mics.dev's
    ids (clothes_ids.json, as a typed code finds it: <type>_<rig>_<style>), or None. Only the picture; nothing written."""
    k = known_ids().get(item)
    stem = k and '%s_%s_%03d' % (k[0], k[1], k[4])
    if stem and pics().get(stem):
        return stem
    stem = _pic(sg_codes().get(item))        # else by Save Garage's name of it (picture only; 'code' stays empty)
    return stem


_SGC = {}


def sg_codes():
    """2026-12-10: {item: garment code} from Save Garage's item names (sgx/itemcatalog.py, read only): 'garment_s01_<code>'
    or 'garment_<code>' whose joaat is the item id itself, so the name is that item's. Used for pictures only. Missing or
    damaged: empty."""
    if not _SGC:
        try:
            from sgx import itemcatalog
            for x in itemcatalog.ITEMS:
                n, h = x.get('n'), x.get('id')
                if isinstance(n, str) and isinstance(h, str) and _HEX8.fullmatch(h) and n.startswith('garment_') \
                        and M.joaat(n) & MASK == int(h, 16):
                    _SGC[int(h, 16)] = re.sub(r'^garment_(s\d+_)?', '', n)
        except (ImportError, AttributeError, TypeError, ValueError):
            _SGC.clear()
        _SGC.setdefault(-1, None)                     # loaded (even when empty)
    return _SGC


# ---------------------------------------------------------------------------------------------------- added by code
# 2026-12-04 Trial (the owner's ask, as Neon Tide's wardrobe search does it): a clothing code typed into Clothing's search
# can be added even when no list here names it. The page needs its slot: the 23 wardrobe slots of garments.json (the
# only slots offered; a suggestion from six.mics.dev's ids, clothes_ids.json, when it knows the code). Always a trial.
CUSTOM_MAX = 50                 # codes in one change
_IDS = {}


def custom_slots():
    """[{slot: 8 hex, group, label}] the wardrobe slots a code may go into (garments.json's 23, in its order)."""
    try:
        with open(os.path.join(_neon_dir(), 'garments.json'), encoding='utf-8') as f:
            sl = json.load(f)['slots']
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out, seen = [], {}
    for x in sl:
        if not _u32(x.get('hash')) or not isinstance(x.get('group'), str):
            continue
        seen[x['group']] = seen.get(x['group'], 0) + 1
        out.append({'slot': '%08x' % x['hash'], 'group': x['group'], 'n': seen[x['group']], 'id': x.get('slot_id')})
    for x in out:
        x['label'] = x['group'] if seen[x['group']] == 1 else '%s %d' % (x['group'], x.pop('n'))
        x.pop('n', None)
    return out


def known_ids():
    """six.mics.dev's colour-level clothes ids (engine/neon/clothes_ids.json), loaded once: {item: (code, rig, name,
    suggested slot or None, style)}. Missing or damaged: empty."""
    if not _IDS:
        try:
            with open(os.path.join(_neon_dir(), 'clothes_ids.json'), encoding='utf-8') as f:
                d = json.load(f)
            types = d['types']
            for h, (ti, st) in d['ids'].items():
                code, rig, name, slot = types[ti]
                _IDS[int(h, 16)] = (code, rig, name, int(slot, 16) if slot else None, st)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            _IDS.clear()
        _IDS.setdefault(-1, None)                     # loaded (even when empty)
    return _IDS


def _code(q):
    """A clothing code as typed: 8 hex digits, with or without 0x (case ignored), or None."""
    m = re.fullmatch(r'\s*(?:0x)?([0-9a-fA-F]{8})\s*', q or '') if isinstance(q, str) else None
    v = int(m.group(1), 16) if m else 0
    return v or None


def lookup(b, nth, q):
    """What a typed code is for character nth: {'q', 'item', 'state', ...} or None when q is not a code. state:
    'catalog' (a piece of the list: i, so the page picks it as usual), 'owned' (the character has it), 'other' (it is in
    the other character's list), 'known' (six.mics.dev knows it: name, code, who it is made for, a suggested slot, pic),
    'unknown' (nobody here knows it: the page asks for the slot). Every result carries the slots offered."""
    it = _code(q)
    if it is None:
        return None
    out = {'q': '%08x' % it, 'item': '%08x' % it, 'slots': custom_slots()}
    cat = {g['item']: g for g in garment_catalog(nth)}
    ents, secs, *_ = M._load(b)
    inv = M._invs(secs[M._sec(ents, SEC_INV)])[nth]
    cl = _closet(inv, nth)
    if cl is None:
        return dict(out, state='layout')
    if it in cl['owned']:
        return dict(out, state='owned')
    if it in cat:
        return dict(out, state='catalog', i=cat[it]['i'], name=cat[it]['name'])
    if it in {g['item'] for g in garment_catalog(1 - nth)}:
        return dict(out, state='other')
    if it in catalog().get('dropped', ()):       # 0.7.6: the 934 garments a PS5 deletes at the next load (Save Garage's
        return dict(out, state='dropped')        # garmentdrops.py list, by NotHGM): never added by code either
    k = known_ids().get(it)
    if k:
        code, rig, name, slot, st = k
        stem = '%s_%s_%03d' % (code, rig, st)
        return dict(out, state='known', name=name, code=code, made=WHO[0] if rig == 'fr1' else WHO[1],
                    suggest='%08x' % slot if slot else None, pic=stem if pics().get(stem) else None)
    return dict(out, state='unknown')


def custom_pieces(nth, custom):
    """The 'custom' part of a garment change, checked: {item: slot} in the given order. Each [item, slot] is two 8-hex
    texts; the slot one of custom_slots(); the item not 0, not in either character's list (a piece of the list is a
    normal pick), not twice. Owned ones are left to _add_garments (stale_item there). Else not_in_catalog."""
    if custom is None:
        return {}
    if not isinstance(custom, list) or len(custom) > CUSTOM_MAX:
        raise M.SaveError('not_in_catalog')
    slots = {int(x['slot'], 16) for x in custom_slots()}
    listed = {g['item'] for n in (0, 1) for g in garment_catalog(n)}
    out = {}
    for x in custom:
        if not isinstance(x, list) or len(x) != 2 or not all(isinstance(v, str) and re.fullmatch(r'[0-9a-f]{8}', v) for v in x):
            raise M.SaveError('not_in_catalog')
        it, sl = int(x[0], 16), int(x[1], 16)
        if not it or sl not in slots or it in listed or it in out or it in catalog().get('dropped', ()):
            raise M.SaveError('not_in_catalog')
        out[it] = sl
    return out


def _u32(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= MASK


def garment_catalog(nth):
    """Character nth's garments, in the page's pick order: unlocks.json's wardrobe first, at the same indexes as today's
    money.wardrobe_list (so a pick made today means the same piece), always, even when engine/neon is missing or
    damaged (then with no names: today's Clothing list and picks are not taken away, red-team finding 3); then, only
    when catalog() loaded, the garments.json garments of that character that unlocks.json lacks (27 today). Each: {i,
    item, slot, code, name, group, style, colour, cut, trial, src}. trial: one of the 22 Neon Tide garments no save on
    this PC holds (slot taken from Neon Tide, UNPROVEN here)."""
    cat = catalog()
    out, seen = [], set()

    def entry(item, slot, g, src):
        return {'i': len(out), 'item': item, 'slot': slot, 'code': g['code'] if g else None, 'name': g['name'] if g else None,
                'group': cat['groups'].get(slot, 'other'), 'style': g['style'] if g else None,
                'colour': g['colour'] if g else None, 'cut': g['cut'] if g else None,
                'trial': src == 'neon' and (item not in SEEN_EXTRAS or bool(g and g.get('extra'))), 'src': src,
                'pic': _pic(g['code']) if g and g.get('code') else _item_pic(item),
                # 0.6.5: left out of "unlock all" (story: owning it early can stop a mission; watch: a hideout's luxury
                # watch; dropped: the game deletes it at the next load, never written)
                'story': item in cat.get('story', ()) or item in M.STORY_GARMENTS, 'watch': item in cat.get('watch', ()) or item in M.LUXURY_WATCHES,
                'dropped': item in cat.get('dropped', ())}
    for item, slot in M.unlocks().get('wardrobe', {}).get(str(nth)) or []:
        item, slot = item & MASK, slot & MASK                  # every entry, so index i stays money.wardrobe_list's i
        seen.add(item)
        out.append(entry(item, slot, cat['by_item'].get(item), 'save'))
    if cat['ok']:
        for g in cat['garments']:
            if g['character'] == WHO[nth] and g['item'] not in seen:
                seen.add(g['item'])
                out.append(entry(g['item'], g['slot'] & MASK, g, 'neon'))
    return out


def items_for(nth, picks):
    """The garment items of the page's picks (garment_catalog / wardrobe_list indexes i); an unknown index is refused."""
    cat = garment_catalog(nth)
    if any(type(i) is not int or not 0 <= i < len(cat) for i in picks):
        raise M.SaveError('not_in_catalog')
    if any(cat[i]['dropped'] for i in picks):       # 0.6.5: the game deletes it at the next load (Save Garage's PS5 test)
        raise M.SaveError('garment_dropped')
    return [cat[i]['item'] for i in picks]


def preset_offer(nth, body_sets=False):
    """The presets character nth may get: its own (a preset is never put into the other character's outfits), minus the 6
    body sets unless body_sets (the owner's choice)."""
    return [p for p in catalog()['presets'] if p['nth'] == nth and (body_sets or not p['bodySet']) and 0 < len(p['kits']) <= KITS_MAX]


def _kinds(kinds):
    """The safe-slot kinds a caller allows (None: all, the owner build). Anything else in it is ignored (fail closed)."""
    return frozenset(SLOT_KINDS) if kinds is None else frozenset(k for k in kinds if k in SLOT_KINDS)


def _summary(nth, kits):
    """A few words for an outfit: its preset name, 'Full set · N garments' for the big sets, else up to 3 garment names
    (the idea of Neon Tide wardrobe_ui.rs outfit_summary and preset_named)."""
    if not kits:
        return 'Empty'
    p = next((p for p in catalog()['presets'] if p['nth'] == nth and p['kits'] == kits and p['name']), None)
    if p:
        return p['name']
    if len(kits) > 12:
        return 'Full set · %d garments' % len(kits)
    cat = catalog()
    # garments_extra.json's clothes have no group (2026-12-05 fix: an outfit holding one crashed here): they sort last
    named = sorted({(cat['rank'].get(g.get('group'), 99), g['name']) for g in (cat['by_item'].get(i) for i, _ in kits) if g and g.get('name')})
    names = []
    for _, n in named:
        if n not in names:
            names.append(n)
    return ', '.join(names[:3]) if names else '%d garments' % len(kits)


# ---------------------------------------------------------------------------------------------------- garments
def _closet(inv, nth):
    """Character nth's clothing table when it is laid out as in every save here, else None (nothing is offered or written):
    its InventoryId, exactly the 7 columns in the game's order and of one length, Items type-4 entries exactly rows 0..n-1,
    and exactly one wardrobe root (the layout test of Neon Tide closet.rs parse_closet, with the column order added)."""
    iid = inv.get(K_INV_ID)
    if not isinstance(iid, int) or iid & MASK != INVENTORY_ID[nth]:
        return None
    t = inv.get(K_WARD_LIST)
    if not isinstance(t, dict) or list(t) != list(WARD_COLS):
        return None
    cols = [M._data(t[k]) for k in WARD_COLS]
    n = len(cols[0])
    if any(len(c) != n for c in cols) or not all(isinstance(x, int) for c in cols for x in c):
        return None
    reg = M._data(inv.get(K_ITEMS))
    if sorted(v >> 4 for v in reg if v & 15 == LIST_CLOTHING) != list(range(n)):
        return None
    main = M._rows(inv, K_MAIN)
    roots = [r[K_GUID] for r in main if r[K_ITEM] & MASK == WARDROBE_ROOT and r[K_SLOT] & MASK == WARDROBE_SLOT]
    if len(roots) != 1:
        return None
    lockers = {r[K_GUID] for r in main if r[K_ITEM] & MASK == LOCKER and r[K_SLOT] & MASK == LOCKER_SLOT}
    parents = M._data(inv.get(K_PARENTS))
    rows = []
    for r in range(n):
        g, pa, it, sl, q, f, st = (c[r] for c in cols)
        par = parents[pa] if 0 <= pa < len(parents) else None
        rows.append({'row': r, 'guid': g, 'parent': pa, 'item': it & MASK, 'slot': sl & MASK, 'qty': q, 'worn': f is True,
                     'state': st & MASK, 'where': 'wardrobe' if par == roots[0] else 'locker' if par in lockers else 'other'})
    return {'root': roots[0], 'rows': rows, 'n': n, 'items': len(reg), 'parents': parents,
            'owned': {x['item'] for x in rows if x['where'] == 'wardrobe'}}


def _add_garments(txt, nth, items, used, items_max=None, custom=None):
    """Give character nth the garments `items` (its garment_catalog items) that it does not own under its wardrobe root:
    new clothing rows exactly as money._add_wardrobe writes them (the row Neon Tide closet.rs Save::wardrobe_edits writes
    too): a fresh random guid, the root's ParentGuids index, item, slot, quantity 1, not worn, state 0, and Items
    (row << 4) | 4. Rows go in catalog order whatever the pick order. A garment it owns is skipped (never a second row);
    one outside its catalog is refused (not_in_catalog); items_max: refused (items_limit) when Items would pass it.
    Returns (txt, {'rows': [[guid, item, slot], ...], 'first': row, 'parent': root guid when ParentGuids got it, else None})."""
    inv = M._invs(txt)[nth]
    cl = _closet(inv, nth)
    if cl is None:
        raise M.SaveError('layout_changed')
    cat = {g['item']: g for g in garment_catalog(nth)}
    for k, (it, sl) in enumerate((custom or {}).items()):          # 2026-12-04 Trial: added by code (custom_pieces checked them)
        cat.setdefault(it, {'item': it, 'slot': sl, 'i': 1 << 30 | k})
    want = []
    for it in items:
        it = it & MASK if isinstance(it, int) and not isinstance(it, bool) else None
        if it not in cat:
            raise M.SaveError('not_in_catalog')
        if it not in want:
            want.append(it)
    missing = sorted((it for it in want if it not in cl['owned']), key=lambda it: cat[it]['i'])
    if not missing:
        return txt, {'rows': [], 'first': cl['n'], 'parent': None}
    if items_max is not None and cl['items'] + len(missing) > items_max:
        raise M.SaveError('items_limit')
    first, n = cl['n'], len(missing)
    had = cl['root'] in cl['parents']
    txt, pidx = M._parent_index(txt, nth, cl['root'])
    guids = [M._fresh(used, 1, 2 ** 63 - 1) for _ in missing]
    txt = M._append_rows(txt, nth, K_WARD_LIST, {
        K_GUID: [b'%d' % g for g in guids], K_PARENT: [b'%d' % pidx] * n, K_ITEM: [b'%d' % it for it in missing],
        K_SLOT: [b'%d' % cat[it]['slot'] for it in missing], K_QTY: [b'1'] * n, K_FLAG: [b'false'] * n, K_WEAR: [b'0'] * n})
    txt = M._append(txt, nth, K_ITEMS, b','.join(b'%d' % (((first + k) << 4) | LIST_CLOTHING) for k in range(n)))
    return txt, {'rows': [[g, it, cat[it]['slot']] for g, it in zip(guids, missing)], 'first': first,
                 'parent': None if had else cl['root']}


def _array_span(txt, start, end, key):
    """(a, q): the values of the first array after "key": between start and end (a just past '[', q at ']')."""
    k = txt.find(b'"%s":' % key.encode(), start, end)
    q = txt.find(b']', k, end) if k >= 0 else -1
    if q < 0:
        raise M.SaveError('layout_changed')
    return txt.rindex(b'[', k, q) + 1, q


def _tokens(txt, a, q):
    """The values of an array of plain numbers or true/false, exactly as written: the text must be them joined by ','."""
    body = txt[a:q]
    vals = body.split(b',') if body else []
    if any(not re.fullmatch(rb'-?[0-9]+|true|false', v) for v in vals):
        raise M.SaveError('layout_changed')
    return vals


def _remove_garments(txt, nth, rows, parent=None):
    """Take out exactly the clothing rows `rows` [[guid, item, slot]] that _add_garments wrote: each must still be there as
    written (under the wardrobe root, quantity 1, not worn, state 0) and must not be a parent of anything, else
    stale_item and nothing changes. Its Items entry goes, and each later clothing row's entry moves down by one, so the
    entries stay exactly rows 0..n-1. parent: the root guid _add_garments appended to ParentGuids; it goes too when it is
    still the last entry and no row points at it. Every other byte stays. Returns (txt, whether that parent went)."""
    if not rows:
        return txt, False
    inv = M._invs(txt)[nth]
    cl = _closet(inv, nth)
    if cl is None:
        raise M.SaveError('layout_changed')
    at = {x['guid']: x for x in cl['rows']}
    gone = []
    for g, it, sl in rows:
        x = at.get(g)
        if x is None or (x['item'], x['slot'], x['qty'], x['worn'], x['state'], x['where']) != (it & MASK, sl & MASK, 1, False, 0, 'wardrobe') \
                or g in cl['parents']:
            raise M.SaveError('stale_item')
        gone.append(x['row'])
    drop = set(gone)
    gone = sorted(drop)
    if len(drop) != len(rows):
        raise M.SaveError('stale_item')
    for col in reversed(WARD_COLS):               # each column: the values at those rows go (the text after them shifts)
        s, e = M._list_bounds(txt, nth, K_WARD_LIST)
        a, q = _array_span(txt, s, e, col)
        vals = _tokens(txt, a, q)
        if len(vals) != cl['n']:
            raise M.SaveError('layout_changed')
        txt = txt[:a] + b','.join(v for r, v in enumerate(vals) if r not in drop) + txt[q:]
    m = M._main(txt, nth)
    a, q = _array_span(txt, m, len(txt), K_ITEMS)
    vals = _tokens(txt, a, q)
    out = []
    for v in vals:
        x = int(v)
        if x & 15 == LIST_CLOTHING:
            r = x >> 4
            if r in drop:
                continue
            out.append(b'%d' % (((r - bisect.bisect_left(gone, r)) << 4) | LIST_CLOTHING) if r > gone[0] else v)
        else:
            out.append(v)
    txt = txt[:a] + b','.join(out) + txt[q:]
    if parent is not None:
        a, q = _array_span(txt, m, len(txt), K_PARENTS)
        vals = _tokens(txt, a, q)
        idx = len(vals) - 1
        new_inv = M._invs(txt)[nth]
        pointed = any(idx in M._data((new_inv.get(k) or {}).get(K_PARENT)) for k in M.LISTS)
        if vals and int(vals[-1]) == parent and not pointed:
            return txt[:a] + b','.join(vals[:-1]) + txt[q:], True
    return txt, False


def _check_garments(old, new, nth, added=None, removed=None, parent=None):
    """The inventory section `new` must read as `old` with exactly these clothing rows added (or removed) for character
    nth: the other inventory and every other value equal, the clothing table, Items and ParentGuids exactly as expected,
    the layout still sound. On an add, money._verify_unlocks (old values in place, each new row registered once) too."""
    jo, jn = json.loads(old)[CODE][M._sk(SEC_INV)], json.loads(new)[CODE][M._sk(SEC_INV)]
    if list(jo) != list(jn) or any(jo[k] != jn[k] for k in jo if k != '$0x789bdd41'):
        raise M.SaveError('verify_failed')
    a, b = jo['$0x789bdd41'], jn['$0x789bdd41']
    if len(a) != len(b) or any(x != y for k, (x, y) in enumerate(zip(a, b)) if k != nth):
        raise M.SaveError('verify_failed')
    o, n = a[nth], b[nth]
    if list(o) != list(n) or any(o[k] != n[k] for k in o if k not in (K_WARD_LIST, K_ITEMS, K_PARENTS)):
        raise M.SaveError('verify_failed')
    co, cn = _closet(o, nth), _closet(n, nth)
    if co is None or cn is None:
        raise M.SaveError('verify_failed')
    reg, par = M._data(o[K_ITEMS]), M._data(o[K_PARENTS])
    if added is not None:
        M._verify_unlocks(old, new)
        want = co['rows'] + [{'item': it & MASK, 'slot': sl & MASK, 'qty': 1, 'worn': False, 'state': 0, 'where': 'wardrobe', 'guid': g}
                             for g, it, sl in added]
        want_reg = reg + [((co['n'] + k) << 4) | LIST_CLOTHING for k in range(len(added))]
        want_par = par + ([parent] if parent is not None else [])
    else:
        drop = {g for g, _, _ in removed}
        gone = sorted(x['row'] for x in co['rows'] if x['guid'] in drop)
        out = set(gone)
        want = [x for x in co['rows'] if x['guid'] not in drop]
        want_reg = [v if v & 15 != LIST_CLOTHING else (((v >> 4) - bisect.bisect_left(gone, v >> 4)) << 4) | LIST_CLOTHING
                    for v in reg if not (v & 15 == LIST_CLOTHING and v >> 4 in out)]
        if parent is not None and (not par or par[-1] != parent):
            raise M.SaveError('verify_failed')
        want_par = par[:-1] if parent is not None else par
    strip = lambda rows: [(x['guid'], x['item'], x['slot'], x['qty'], x['worn'], x['state'], x['where']) for x in rows]
    if strip(cn['rows']) != strip(want) or M._data(n[K_ITEMS]) != want_reg or M._data(n[K_PARENTS]) != want_par:
        raise M.SaveError('verify_failed')


# ---------------------------------------------------------------------------------------------------- saved outfits
def _hash_at(s, span):
    m = _HASH.fullmatch(s[span[0]:span[1]])
    return int(m.group(1), 16) if m else None


def _hash_text(v):
    return b'{"$data":"0x%08x"}' % (v & MASK)


def _kits_text(kits):
    """An IncludedKits array as the game writes it (Neon Tide closet.rs kits_text writes the same)."""
    return b'[' + b','.join(b'{"%s":%s,"%s":%s}' % (K_KIT.encode(), _hash_text(i), K_STATE.encode(), _hash_text(st))
                            for i, st in kits) + b']'


def _outfit_entries(txt):
    """{character: its saved outfits} for each character whose entry is exactly the shape every save here has, else that
    character is left out (nothing offered, nothing written): the per-character list holds exactly the 2 entries, one
    per $key; 31 slots with SLOT_KEYS in order, each with exactly SLOT_MEMBERS; every kit exactly {KitName, StateName};
    every hash compact lowercase, so a slot written again with the same kits is the same bytes; Active and Preferred
    among the slots. Spans are byte offsets in the section text. (Reading by $key: Neon Tide closet.rs parse_outfits.)"""
    s = txt.decode('latin-1')
    try:
        a, _ = M._at(s, CODE, M._sk(SEC_LOOKS), K_PER_CHAR)
        els = M._elements(s, a)
    except M.SaveError:
        return {}
    out, seen = {}, []
    for pos, (ea, eb) in enumerate(els):
        try:
            mem = {k: (p, q) for k, p, q in M._members(s, ea)}
            m = _KEY.fullmatch(s[slice(*mem['$key'])]) if '$key' in mem else None
            who = PEDS.index(int(m.group(1), 16)) if m and int(m.group(1), 16) in PEDS else None
        except (M.SaveError, KeyError):
            return {}
        if who is None or who in seen:
            return {}
        seen.append(who)
        try:
            e = _entry(s, mem)
        except (M.SaveError, ValueError, IndexError, KeyError):
            e = None
        if e is not None:
            e.update(pos=pos, span=(ea, eb))
            out[who] = e
    return out if len(els) == 2 else {}


def _entry(s, mem):
    if not all(k in mem for k in (K_SAVED, K_ACTIVE, K_PREF)):
        return None
    els = M._elements(s, mem[K_SAVED][0])
    if len(els) != len(SLOT_KEYS):
        return None
    slots = []
    for (oa, _), want in zip(els, SLOT_KEYS):
        sm = M._members(s, oa)
        if tuple(k for k, _, _ in sm) != SLOT_MEMBERS:
            return None
        sm = {k: (p, q) for k, p, q in sm}
        if s[slice(*sm['$key'])] != '"0x%08x"' % want or s[slice(*sm[K_X])] != '[]':
            return None
        label, order = _hash_at(s, sm[K_LABEL]), s[slice(*sm[K_ORDER])]
        if label is None or not re.fullmatch(r'[0-9]+', order):
            return None
        ka, kb = sm[K_KITS]
        kits = []
        for ia, _ in M._elements(s, ka):
            km = M._members(s, ia)
            if tuple(k for k, _, _ in km) != (K_KIT, K_STATE):
                return None
            it, st = _hash_at(s, km[0][1:]), _hash_at(s, km[1][1:])
            if it is None or st is None:
                return None
            kits.append((it, st))
        if s[ka:kb].encode('latin-1') != _kits_text(kits):
            return None
        slots.append({'key': want, 'kits': kits, 'label': label, 'order': int(order), 'span': (ka, kb),
                      'label_span': sm[K_LABEL], 'order_span': sm[K_ORDER]})
    act, pref = _hash_at(s, mem[K_ACTIVE]), _hash_at(s, mem[K_PREF])
    if act not in SLOT_KEYS or pref not in SLOT_KEYS:
        return None
    return {'slots': slots, 'active': act, 'preferred': pref, 'active_span': mem[K_ACTIVE], 'pref_span': mem[K_PREF]}


def _slot_kind(key):
    return 'main' if key == MAIN_SLOT else 'label' if key in LABEL_SLOTS else 'preset' if key in PRESET_SLOTS else 'context'


def _free(e, kinds):
    """The empty safe slots of entry e that `kinds` allows, in the order presets fill them (PRESET_SLOTS: set slots first)."""
    kits = {x['key']: x['kits'] for x in e['slots']}
    return [k for k in PRESET_SLOTS if SLOT_KIND[k] in kinds and not kits[k]]


def _droppable(e, nth, kinds, k, worn_ok=False):
    """True when safe slot k of entry e may be emptied for a new pick (2026-12-05 outfit replace, owner: "as long as it
    shows other outfits owned and i can choose as many as i want"): a safe slot of an allowed kind that holds exactly a
    catalog outfit of this character (one the editor puts; a game-like kit that matches no catalog outfit is never
    touched) and that neither Active nor Preferred points at (the outfit worn now stays), unless worn_ok: the same change
    wears another outfit (owner 2026-12-05: "change the naked to something else"); _put_presets' outfit_worn check still
    refuses anything that would leave Active / Preferred on an empty slot."""
    if k not in PRESET_SLOTS or SLOT_KIND[k] not in kinds or (not worn_ok and k in (e['active'], e['preferred'])):
        return False
    kits = next(x['kits'] for x in e['slots'] if x['key'] == k)
    return bool(kits) and any(p['nth'] == nth and p['kits'] == kits for p in catalog()['presets'])


def _put_presets(txt, nth, picks, wear=None, body_sets=False, kinds=None, drop=()):
    """Put presets `picks` (catalog indexes, in pick order) into character nth's saved outfits: each into the first empty
    slot of PRESET_SLOTS (the 3 whole-set slots first, then the 3 activity slots) whose kind `kinds` allows (None: both),
    as the game writes an outfit (only that slot's IncludedKits changes: not its label, not $0xd690d968, not the worn
    flags or the clothing table, as Neon Tide closet.rs Save::wardrobe_edits does). A preset an allowed safe slot already
    holds is not put again (no second copy). wear: one of the picks (or, 2026-12-05 "Wear it now", a preset an allowed safe
    slot already holds, picks then may be empty), made ActiveOutfitSlot and PreferredActiveOutfitSlot,
    as Neon Tide's "Wear this outfit" writes them (wardrobe_ui.rs; edits.outfit). Neon Tide puts a preset into the first
    empty slot of all 31 (wardrobe_ui.rs empty_outfit); we skip the label and context slots. Refused: layout_changed
    (shape), not_in_catalog (unknown, the other character's, a body set without body_sets, wear not picked, a bool or
    float pick, more than 31 picks), no_outfit_slot (no allowed safe slot left). Returns (txt, record part {'put':
    [...], 'wear': ... or None}).
    drop (2026-12-05 outfit replace): safe slots ('%08x' keys) holding a catalog outfit the user unticked (_droppable);
    they are emptied first, so picks fill them (in PRESET_SLOTS order with the empty ones). A refilled slot's put entry
    keeps its 'old' kits, a slot left empty is in the part's 'drop' [{slot, kits}], so undo brings each one back.
    Refused: stale_item (not droppable, twice, a key that is not one of the 31), outfit_worn (Active or Preferred would
    be left on an emptied slot)."""
    e = _outfit_entries(txt).get(nth)
    if e is None:
        raise M.SaveError('layout_changed')
    kinds = _kinds(kinds)
    offer = {p['i']: p for p in preset_offer(nth, body_sets)}
    if not isinstance(picks, (list, tuple)) or any(type(i) is not int for i in picks) \
            or (wear is not None and type(wear) is not int):
        raise M.SaveError('not_in_catalog')
    picks = list(dict.fromkeys(picks))
    by_key = {x['key']: x for x in e['slots']}
    kits_now = {k: x['kits'] for k, x in by_key.items()}
    if not isinstance(drop, (list, tuple)):
        raise M.SaveError('stale_item')
    dropped = [_key_of(x) for x in drop]
    if len(set(dropped)) != len(dropped) or not all(_droppable(e, nth, kinds, k, wear is not None) for k in dropped):
        raise M.SaveError('stale_item')
    old_kits = {k: kits_now[k] for k in dropped}
    for k in dropped:
        kits_now[k] = []
    held = lambda i: next((k for k in PRESET_SLOTS if SLOT_KIND[k] in kinds and kits_now[k] == offer[i]['kits']), None)
    # 2026-12-05 "Wear it now" (owner): wear may also name a preset an allowed safe slot already holds (picks may then be
    # empty); only Active / Preferred change, to that slot.
    wear_held = wear is not None and wear not in picks and wear in offer and held(wear) is not None
    if (not picks and not wear_held and not dropped) or len(picks) > len(SLOT_KEYS) or any(i not in offer for i in picks) \
            or (wear is not None and wear not in picks and not wear_held):
        raise M.SaveError('not_in_catalog')
    free = [k for k in PRESET_SLOTS if SLOT_KIND[k] in kinds and not kits_now[k]]
    edits, put, where = [], [], {}
    for i in picks:
        kits = offer[i]['kits']
        k = next((k for k in PRESET_SLOTS if SLOT_KIND[k] in kinds and kits_now[k] == kits), None)
        if k is None:
            if not free:
                raise M.SaveError('no_outfit_slot')
            k = free.pop(0)
            kits_now[k] = kits
            edits.append(by_key[k]['span'] + (_kits_text(kits),))
            put.append({'slot': '%08x' % k, 'preset': i, 'kits': [[a, b] for a, b in kits]})
            if k in old_kits:
                put[-1]['old'] = [[a, b] for a, b in old_kits[k]]
        where[i] = k
    gone = [k for k in dropped if not kits_now[k]]            # unticked and not refilled: left empty
    for k in gone:
        edits.append(by_key[k]['span'] + (b'[]',))
    if wear_held:
        where[wear] = held(wear)
    worn = None
    if wear is not None:
        t = where[wear]
        if (e['active'], e['preferred']) != (t, t):
            edits += [e['active_span'] + (_hash_text(t),), e['pref_span'] + (_hash_text(t),)]
            worn = {'slot': '%08x' % t, 'active': '%08x' % e['active'], 'preferred': '%08x' % e['preferred']}
    act, pref = (where[wear], where[wear]) if wear is not None else (e['active'], e['preferred'])
    if not kits_now[act] or not kits_now[pref]:
        raise M.SaveError('outfit_worn')
    gone_part = [{'slot': '%08x' % k, 'kits': [[a, b] for a, b in old_kits[k]]} for k in gone]
    if not edits:
        return txt, {'put': [], 'wear': None, 'drop': []}
    new = M._splice(txt, edits)
    slots = {int(x['slot'], 16): [tuple(k) for k in x['kits']] for x in put}
    slots.update({k: [] for k in gone})
    _check_outfits(txt, new, nth, slots, int(worn['slot'], 16) if worn else None)
    return new, {'put': put, 'wear': worn, 'drop': gone_part}


def _piece_slots(nth, inv_txt=None):
    """{garment item: its body slot} for character nth: garments.json (catalog by_item), and the clothing table of the
    save when `inv_txt` (the inventory section text) is given (the game's own slot column; the two agree on every row
    both know, checked 2026-12-05 on the owner's saves)."""
    out = {i: g['slot'] for i, g in catalog()['by_item'].items() if isinstance(g.get('slot'), int)}
    if inv_txt is not None:
        try:
            invs = M._invs(inv_txt)
            cl = _closet(invs[nth], nth) if nth < len(invs) else None
        except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
            cl = None
        for x in (cl or {}).get('rows', []):
            out.setdefault(x['item'], x['slot'])
    return out


def _wear_pieces(txt, nth, items, kinds=None, slots_of=None):
    """2026-12-05 "Wear it now" for single clothes (owner): character nth wears garments `items` (garment item hashes,
    one per body slot) on top of what it wears now. The worn outfit's kits are copied, each kit whose garment has the
    same body slot as a new piece is replaced by that piece (state 'base'), a piece with a new body slot is added; the
    result goes into an editor safe slot and becomes ActiveOutfitSlot and PreferredActiveOutfitSlot (as a preset worn).
    Never touches the main outfit, a label slot or a context slot: when the worn outfit is already a safe slot of an
    allowed kind it is changed in place (record 'edit': its old kits), else the first empty allowed safe slot gets the
    copy (record 'put'). Refused: layout_changed, not_in_catalog (not a garment of this character, a body slot twice, a
    bool / non-int, more than 20), no_outfit_slot (no safe slot free, or more than KITS_MAX kits). Returns (txt, part
    {'put', 'wear', 'edit'})."""
    e = _outfit_entries(txt).get(nth)
    if e is None:
        raise M.SaveError('layout_changed')
    kinds = _kinds(kinds)
    mine = {g['item'] for g in garment_catalog(nth)}
    slots_of = slots_of if slots_of is not None else _piece_slots(nth)
    if not isinstance(items, (list, tuple)) or not items or len(items) > 20 or any(type(i) is not int for i in items):
        raise M.SaveError('not_in_catalog')
    items = [i & MASK for i in items]
    if any(i not in mine or i not in slots_of for i in items) or len({slots_of[i] for i in items}) != len(items):
        raise M.SaveError('not_in_catalog')
    by_key = {x['key']: x for x in e['slots']}
    base = list(by_key[e['active']]['kits'])
    new = list(base)
    for it in items:
        s = slots_of[it]
        same = [j for j, (k, _) in enumerate(new) if slots_of.get(k) == s]
        if same:
            new[same[0]] = (it, STATE_BASE)
            new = [x for j, x in enumerate(new) if j not in same[1:]]
        else:
            new.append((it, STATE_BASE))
    if new == base:
        return txt, {'put': [], 'wear': None, 'edit': []}
    if len(new) > KITS_MAX:
        raise M.SaveError('no_outfit_slot')
    edits, put, edit = [], [], []
    if e['active'] in PRESET_SLOTS and SLOT_KIND[e['active']] in kinds:
        t = e['active']
        edit.append({'slot': '%08x' % t, 'old': [[a, b] for a, b in base], 'kits': [[a, b] for a, b in new]})
    else:
        free = _free(e, kinds)
        if not free:
            raise M.SaveError('no_outfit_slot')
        t = free[0]
        put.append({'slot': '%08x' % t, 'preset': None, 'kits': [[a, b] for a, b in new]})
    edits.append(by_key[t]['span'] + (_kits_text(new),))
    worn = None
    if (e['active'], e['preferred']) != (t, t):
        edits += [e['active_span'] + (_hash_text(t),), e['pref_span'] + (_hash_text(t),)]
        worn = {'slot': '%08x' % t, 'active': '%08x' % e['active'], 'preferred': '%08x' % e['preferred']}
    out = M._splice(txt, edits)
    _check_outfits(txt, out, nth, {t: new}, t if worn else None)
    return out, {'put': put, 'wear': worn, 'edit': edit}


def _key_of(v):
    """A slot key as a record or a change writes it ('13cbed55'): one of the 31, else stale_item (not this save's record)."""
    if not isinstance(v, str) or not _HEX8.fullmatch(v) or int(v, 16) not in SLOT_KEYS:
        raise M.SaveError('stale_item')
    return int(v, 16)


def _wear_back(txt, nth, restore=None):
    """'Wear the main outfit again' (red-team finding 6): each of character nth's ActiveOutfitSlot and
    PreferredActiveOutfitSlot that points at a safe slot (PRESET_SLOTS: a state only this editor writes, 0 of 298
    game-written entries) goes back to what `restore` (a record's wear part: {'active', 'preferred'} as they were before
    that wear) names for it, when that is not a safe slot itself; else to the main outfit 0x9d26590d. A value the game
    wrote (main, a label slot, a context slot such as swim or shower) is left as it is, so a save nobody edited gets no
    change. Refused (stale_item) when the slot a value would go back to holds no kits: the game never leaves Active or
    Preferred on an empty slot (0/298). Returns (txt, record part {'put': [], 'wear': {'slot': new Active, 'active',
    'preferred' (the old values), 'newPreferred' (only when it is not the new Active)} or None})."""
    e = _outfit_entries(txt).get(nth)
    if e is None:
        raise M.SaveError('layout_changed')
    back = None
    if restore is not None:
        if not isinstance(restore, dict):
            raise M.SaveError('stale_item')
        back = (_key_of(restore.get('active')), _key_of(restore.get('preferred')))
    kits = {x['key']: x['kits'] for x in e['slots']}
    now = (e['active'], e['preferred'])
    to = []
    for k, cur in enumerate(now):
        if cur not in PRESET_SLOTS:
            to.append(cur)
            continue
        t = back[k] if back is not None and back[k] not in PRESET_SLOTS else MAIN_SLOT
        if not kits[t]:
            raise M.SaveError('stale_item')
        to.append(t)
    if tuple(to) == now:
        return txt, {'put': [], 'wear': None}
    edits = [span + (_hash_text(v),) for span, v, was in ((e['active_span'], to[0], now[0]), (e['pref_span'], to[1], now[1])) if v != was]
    new = M._splice(txt, edits)
    _check_outfits(txt, new, nth, {}, None, to[0], to[1])
    wear = {'slot': '%08x' % to[0], 'active': '%08x' % now[0], 'preferred': '%08x' % now[1]}
    if to[1] != to[0]:
        wear['newPreferred'] = '%08x' % to[1]
    return new, {'put': [], 'wear': wear}


# ---------------------------------------------------------------------------------------------------- the game's list
def _vacant(x):
    """A label slot free for an outfit: the game's empty record, or a leftover (LISTED above)."""
    return not x['kits'] and ((x['label'] == 0 and x['order'] == 0) or x['label'] not in (0, OUTFIT_LABEL))


def _rec(x):
    """A slot's whole record as (kits, label, flag): what makes two outfits the same."""
    return (tuple(x['kits']), x['label'], x['order'])


def named_offer(nth):
    """The named outfits of character nth (named_outfits)."""
    return [o for o in catalog().get('named') or [] if o['nth'] == nth]


def _named_at(nth, x):
    """The named outfit a slot holds exactly (kits, label and flag), or None."""
    return next((o for o in named_offer(nth) if (tuple(o['kits']), o['label'], o['flag']) == _rec(x)), None) if x['kits'] else None


def _put_named(txt, nth, picks=(), clear=(), place=()):
    """0.6.5: character nth's Saved Outfits list (the label slots), as Save Garage 1.51.0 writes it (facts only; the code is
    our own). picks: named outfits (named_offer n) to add; clear: label slots ('%08x') to empty (the game's empty record);
    place: [[n, '%08x' slot]] an outfit put into that listed slot (free, or cleared in the same edit: a replace).
    Order: the places first, then the other picks in pick order, each into the first free listed slot in the save's
    order (never HIDDEN_SLOT); no more than LIST_LIMIT slots end up in use, except a replace (the count stays). Each
    written record: kits, label and flag, in place (the rest of the section byte for byte). Nothing else changes: not
    Active / Preferred, not the other 20 slots, not the clothing table.
    Refused: layout_changed (shape); not_in_catalog (unknown pick or one of the other character's, a bool / non-int, a bad
    place); stale_item (a pick twice or already in the list, a clear that is not a slot in use, twice, or a place into a
    slot that is not free); outfit_worn (a clear of the slot Active or Preferred points at); no_outfit_slot (no free
    listed slot, or the list would hold more than LIST_LIMIT). Returns (txt, record part [{slot, named (n or None), old,
    new: {kits, label, flag}}]): undo writes each old record back while the slot still holds its new one."""
    e = _outfit_entries(txt).get(nth)
    if e is None:
        raise M.SaveError('layout_changed')
    if not isinstance(picks, (list, tuple)) or not isinstance(clear, (list, tuple)) or not isinstance(place, (list, tuple)) \
            or any(type(i) is not int for i in picks) or len(picks) > len(LABEL_ORDER):
        raise M.SaveError('not_in_catalog')
    offer = {o['n']: o for o in named_offer(nth)}
    if any(i not in offer for i in picks):
        raise M.SaveError('not_in_catalog')
    if len(set(picks)) != len(picks):
        raise M.SaveError('stale_item')
    by_key = {x['key']: x for x in e['slots']}
    clears = [_key_of(x) for x in clear]
    if len(set(clears)) != len(clears) or any(k not in LABEL_SLOTS or _vacant(by_key[k]) for k in clears):
        raise M.SaveError('stale_item')
    if any(k in (e['active'], e['preferred']) for k in clears):
        raise M.SaveError('outfit_worn')
    places = {}
    for x in place:
        if not isinstance(x, (list, tuple)) or len(x) != 2 or type(x[0]) is not int or x[0] not in picks or x[0] in places:
            raise M.SaveError('not_in_catalog')
        places[x[0]] = _key_of(x[1])
    vacant = [k for k in LABEL_ORDER if k in clears or _vacant(by_key[k])]
    free = [k for k in vacant if k != HIDDEN_SLOT]
    held = {_rec(by_key[k]) for k in LABEL_ORDER if k not in vacant}
    filled = len(LABEL_ORDER) - len(vacant)
    if len(set(places.values())) != len(places) or any(k not in free for k in places.values()):
        raise M.SaveError('stale_item')
    target = {k: None for k in clears}
    for i in [i for i in picks if i in places] + [i for i in picks if i not in places]:
        o = offer[i]
        body = (tuple(o['kits']), o['label'], o['flag'])
        if body in held:
            raise M.SaveError('stale_item')                # already in the list: the page was out of date
        if i in places:
            k = places[i]
            if k not in clears and filled >= LIST_LIMIT:
                raise M.SaveError('no_outfit_slot')
        else:
            avail = [k for k in free if k not in places.values()]
            if not avail or filled >= LIST_LIMIT:
                raise M.SaveError('no_outfit_slot')
            k = avail[0]
        free.remove(k)
        filled += 1
        held.add(body)
        target[k] = o
    edits, part, named = [], [], {}
    for k in LABEL_ORDER:
        if k not in target:
            continue
        x, o = by_key[k], target[k]
        kits, label, flag = (list(o['kits']), o['label'], o['flag']) if o else ([], 0, 0)
        if (x['kits'], x['label'], x['order']) == (kits, label, flag):
            continue
        edits += [x['span'] + (_kits_text(kits),), x['label_span'] + (_hash_text(label),), x['order_span'] + (b'%d' % flag,)]
        part.append({'slot': '%08x' % k, 'named': o['n'] if o else None,
                     'old': {'kits': [[a, b] for a, b in x['kits']], 'label': x['label'], 'flag': x['order']},
                     'new': {'kits': [[a, b] for a, b in kits], 'label': label, 'flag': flag}})
        named[k] = (kits, label, flag)
    if not edits:
        return txt, []
    new = M._splice(txt, edits)
    _check_outfits(txt, new, nth, {}, None, named=named)
    return new, part


def named_state(e, nth):
    """Character nth's Saved Outfits list for the page: {limit, inUse (slots holding an outfit, the hidden one too), room
    (outfits that may still be added), slots: [{slot, pos (1..11, the save's order), hidden, state empty | leftover |
    outfit, name, variant, named (n or None), pieces, worn, clear (may be emptied)}]}."""
    names = dict(catalog().get('labels') or {})
    names.update({o['label']: o['name'] for o in catalog().get('named') or [] if o['name']})
    presets = [p for p in catalog()['presets'] if p['nth'] == nth]
    slots, in_use = [], 0
    for pos, k in enumerate(LABEL_ORDER):
        x = next(s for s in e['slots'] if s['key'] == k)
        o = _named_at(nth, x)
        st = 'outfit' if not _vacant(x) else 'leftover' if x['label'] else 'empty'
        in_use += st == 'outfit'
        p = next((p for p in presets if p['kits'] == x['kits']), None) if x['kits'] and not o else None
        name = o['name'] if o else 'Outfit' if x['label'] == OUTFIT_LABEL else names.get(x['label']) or (p and (NAMES.get(p['i']) or p['name']))
        worn = k in (e['active'], e['preferred'])
        slots.append({'slot': '%08x' % k, 'pos': pos + 1, 'hidden': k == HIDDEN_SLOT, 'state': st, 'name': name or None,
                      'variant': o['variant'] if o else None, 'named': o['n'] if o else None, 'pieces': len(x['kits']),
                      'worn': worn, 'clear': st == 'outfit' and not worn})
    free = sum(1 for s in slots if s['state'] != 'outfit' and not s['hidden'])
    return {'limit': LIST_LIMIT, 'inUse': in_use, 'room': max(0, min(free, LIST_LIMIT - in_use)), 'slots': slots}


def _check_outfits(old, new, nth, slots, wear, active=None, preferred=None, named=None):
    """new must read back as old with exactly: these slots of character nth holding these kits, and Active / Preferred
    set (to wear, or to active / preferred when given), and the named slots holding these (kits, label, flag) records;
    and the entry must still be the known shape (money._check)."""
    named = named or {}

    def change(j):
        ent = next(x for x in j[CODE][M._sk(SEC_LOOKS)][K_PER_CHAR] if int(x['$key'], 16) == PEDS[nth])
        for o in ent[K_SAVED]:
            k = int(o['$key'], 16)
            if k in slots:
                o[K_KITS] = [{K_KIT: {'$data': '0x%08x' % i}, K_STATE: {'$data': '0x%08x' % st}} for i, st in slots[k]]
            if k in named:
                kits, label, flag = named[k]
                o[K_KITS] = [{K_KIT: {'$data': '0x%08x' % i}, K_STATE: {'$data': '0x%08x' % st}} for i, st in kits]
                o[K_LABEL] = {'$data': '0x%08x' % label}
                o[K_ORDER] = flag
        if wear is not None:
            ent[K_ACTIVE] = {'$data': '0x%08x' % wear}
            ent[K_PREF] = {'$data': '0x%08x' % wear}
        if active is not None:
            ent[K_ACTIVE] = {'$data': '0x%08x' % active}
            ent[K_PREF] = {'$data': '0x%08x' % preferred}
    M._check(old, new, change)
    if nth not in _outfit_entries(new):
        raise M.SaveError('verify_failed')


def _undo_outfits(txt, nth, part):
    """The exact reverse of _put_presets / _wear_back (record part {'put', 'wear'}): each slot it filled empties again and
    Active / Preferred get their old values back, but only while they still hold exactly what was written, and never so
    that Active or Preferred is left on an empty slot (one this undo empties, or one that is empty now): else stale_item
    and nothing changes (red-team finding 1). Only a safe slot is ever emptied (a record naming another slot is refused)."""
    if not part['put'] and not part['wear'] and not part.get('edit') and not part.get('drop') and not part.get('named'):
        return txt
    e = _outfit_entries(txt).get(nth)
    if e is None:
        raise M.SaveError('layout_changed')
    by_key = {x['key']: x for x in e['slots']}
    edits, slots = [], {}
    act, pref = e['active'], e['preferred']
    if part['wear']:
        w = part['wear']
        if (act, pref) != (_key_of(w.get('slot')), _key_of(w.get('newPreferred', w.get('slot')))):
            raise M.SaveError('stale_item')
        act, pref = _key_of(w.get('active')), _key_of(w.get('preferred'))
        edits += [e['active_span'] + (_hash_text(act),), e['pref_span'] + (_hash_text(pref),)]
    for x in part['put']:
        k = _key_of(x['slot'])
        if k not in PRESET_SLOTS or k in slots or by_key[k]['kits'] != [tuple(c) for c in x['kits']]:
            raise M.SaveError('stale_item')
        old = [tuple(c) for c in x.get('old') or []]       # outfit replace: the outfit it took the place of comes back
        edits.append(by_key[k]['span'] + (_kits_text(old) if old else b'[]',))
        slots[k] = old
    for x in part.get('drop') or []:                    # outfit replace: an unticked outfit left empty comes back
        k = _key_of(x['slot'])
        old = [tuple(c) for c in x['kits']]
        if k not in PRESET_SLOTS or k in slots or not old or by_key[k]['kits']:
            raise M.SaveError('stale_item')
        edits.append(by_key[k]['span'] + (_kits_text(old),))
        slots[k] = old
    for x in part.get('edit') or []:                    # single pieces worn in place (_wear_pieces): the old kits back
        k = _key_of(x['slot'])
        old = [tuple(c) for c in x['old']]
        if k not in PRESET_SLOTS or k in slots or not old or by_key[k]['kits'] != [tuple(c) for c in x['kits']]:
            raise M.SaveError('stale_item')
        edits.append(by_key[k]['span'] + (_kits_text(old),))
        slots[k] = old
    named = {}
    for x in part.get('named') or []:                   # 0.6.5 the game's list: each slot's old record back
        k = _key_of(x['slot'])
        old, now = x['old'], x['new']
        if k not in LABEL_SLOTS or k in slots or k in named or (by_key[k]['kits'], by_key[k]['label'], by_key[k]['order']) \
                != ([tuple(c) for c in now['kits']], now['label'], now['flag']):
            raise M.SaveError('stale_item')
        kits = [tuple(c) for c in old['kits']]
        edits += [by_key[k]['span'] + (_kits_text(kits),), by_key[k]['label_span'] + (_hash_text(old['label']),),
                  by_key[k]['order_span'] + (b'%d' % old['flag'],)]
        named[k] = (kits, old['label'], old['flag'])
    if any(not slots[k] if k in slots else not named[k][0] if k in named else not by_key[k]['kits'] for k in (act, pref)):
        raise M.SaveError('stale_item')                 # Active / Preferred would be left on an empty outfit
    new = M._splice(txt, edits)
    _check_outfits(txt, new, nth, slots, None, act if part['wear'] else None, pref if part['wear'] else None, named=named)
    return new


# ---------------------------------------------------------------------------------------------------- reading
def garments(b, nth):
    """Character nth's clothes: {'ok', 'rows': [{row, item, slot, qty, worn, state, where, code, name, group}], 'owned' (under
    the wardrobe root: owned = unlocked), 'locker', 'other', 'items' (Items entries), 'catalog', 'catalogOwned'}. ok False
    (no rows) when the clothing table is not the known shape."""
    ents, secs, *_ = M._load(b)
    inv = M._invs(secs[M._sec(ents, SEC_INV)])
    cl = _closet(inv[nth], nth) if nth < len(inv) else None
    if cl is None:
        return {'inv': nth, 'who': WHO[nth], 'ok': False, 'rows': []}
    cat = catalog()
    for x in cl['rows']:
        g = cat['by_item'].get(x['item'])
        x.update(code=g['code'] if g else None, name=g['name'] if g else None, group=cat['groups'].get(x['slot'], 'other'))
    want = garment_catalog(nth)
    return {'inv': nth, 'who': WHO[nth], 'ok': True, 'rows': cl['rows'], 'owned': len(cl['owned']),
            'locker': sum(1 for x in cl['rows'] if x['where'] == 'locker'), 'other': sum(1 for x in cl['rows'] if x['where'] == 'other'),
            'items': cl['items'], 'catalog': len(want), 'catalogOwned': sum(1 for g in want if g['item'] in cl['owned'])}


def outfits(b, nth):
    """Character nth's saved outfits: {'ok', 'active', 'preferred', 'main', 'room' (empty safe slots), 'roomByKind',
    'next' (the empty safe slots in the order presets fill them), 'filled', 'slots': [{key, kind (main | label | preset
    | context), slotKind (set | activity for a safe slot, else None), kits, pieces, label, order, preset (catalog index
    or None), name, active, preferred, free}]}. ok False when the entry is not the known shape."""
    ents, secs, *_ = M._load(b)
    e = _outfit_entries(secs[M._sec(ents, SEC_LOOKS)]).get(nth)
    if e is None:
        return {'inv': nth, 'who': WHO[nth], 'ok': False, 'slots': []}
    presets = [p for p in catalog()['presets'] if p['nth'] == nth]
    slots = []
    for x in e['slots']:
        p = next((p for p in presets if p['kits'] == x['kits']), None) if x['kits'] else None
        slots.append({'key': '%08x' % x['key'], 'kind': _slot_kind(x['key']), 'slotKind': SLOT_KIND.get(x['key']),
                      'kits': x['kits'], 'pieces': len(x['kits']),
                      'label': '%08x' % x['label'], 'order': x['order'], 'preset': p['i'] if p else None,
                      'name': _summary(nth, x['kits']), 'active': x['key'] == e['active'], 'preferred': x['key'] == e['preferred'],
                      'free': x['key'] in PRESET_SLOTS and not x['kits']})
    nxt = _free(e, frozenset(SLOT_KINDS))
    return {'inv': nth, 'who': WHO[nth], 'ok': True, 'active': '%08x' % e['active'], 'preferred': '%08x' % e['preferred'],
            'main': '%08x' % MAIN_SLOT, 'room': sum(1 for x in slots if x['free']),
            'roomByKind': {k: sum(SLOT_KIND[s] == k for s in nxt) for k in SLOT_KINDS}, 'next': ['%08x' % k for k in nxt],
            'filled': sum(1 for x in slots if x['pieces']), 'slots': slots}


def read(b):
    """Both characters' garments and saved outfits."""
    return [{'garments': garments(b, n), 'outfits': outfits(b, n)} for n in (0, 1)]


def wardrobe_list(b, nth):
    """money.wardrobe_list (the page's pieces: i, cat, label, owned), each with name, group, style, colour, cut, code,
    item and trial added from garments.json, then the garments.json garments that unlocks.json lacks, as more pieces in
    the same form (the plan's /api/wardrobe_list). Picks are these i: below len(unlocks wardrobe) they are today's
    'wardrobe' picks, from there on 'garments' picks (unlock_rows). Without engine/neon it is money.wardrobe_list with
    empty names (red-team finding 3)."""
    base = M.wardrobe_list(b, nth)
    cat = garment_catalog(nth)
    ents, secs, *_ = M._load(b)
    inv = M._invs(secs[M._sec(ents, SEC_INV)])[nth]
    root = M._wardrobe_root(inv)
    have = {x & MASK for x in M._wardrobe_owned(inv, root)} if root is not None else set()
    try:                                       # 2026-12-05: the garments of the outfit worn now (the page's "Worn" tag)
        e = _outfit_entries(secs[M._sec(ents, SEC_LOOKS)]).get(nth)
        worn = {k for k, _ in next((x['kits'] for x in e['slots'] if x['key'] == e['active']), [])} if e else set()
    except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        worn = set()
    counts = {}
    for x in base:
        counts[x['cat']] = counts.get(x['cat'], 0) + 1
    out, lock = [], M.stall_lock(ents, secs).get(nth) or frozenset()   # 2026-12-10: as money.wardrobe_list's 'locked'
    for g in cat:
        if g['i'] < len(base):
            x = dict(base[g['i']])
        else:
            c = M.WARD_SLOT_CAT.get(g['slot'], 'Other')
            counts[c] = counts.get(c, 0) + 1
            x = {'i': g['i'], 'cat': c, 'label': '%s %04d' % (M.WARD_LABEL[c], counts[c]), 'owned': g['item'] in have,
                 'game': M.garment_names().get('%08x' % g['item']) or None}
            if g['item'] not in have and g['item'] in lock:
                x['locked'] = 'thrillbillies'
        x.update(name=g['name'], group=g['group'], style=g['style'], colour=g['colour'], cut=g['cut'], code=g['code'],
                 item='%08x' % g['item'], trial=g['trial'], pic=g['pic'], slot='%08x' % g['slot'], worn=g['item'] in worn,
                 story=g['story'], watch=g['watch'], dropped=g['dropped'])
        x.update(family_fields(g['item']))         # 2026-12-10: family, colour name, rgb (display only), where the hash matches
        out.append(x)
    return out


def outfit_list(b, nth, body_sets=False, kinds=None):
    """The presets offered to character nth (the plan's /api/catalog kind 'outfits'): room = empty safe slots of the kinds
    `kinds` allows (None: both; the user build passes the kinds its PS5 tests released); free = those slots in fill order
    [{slot, kind}]; each item {i, name, detail, pieces, bodySet, have (an allowed safe slot holds exactly it: a copy in a
    context slot does not count), slot, trial 'outfit' (Neon Tide tried it in the game, we have not yet), uncensored (a
    naked or underwear-only look, UNCENSORED: shown in its own tab), wearing (the character wears exactly it now)}."""
    ents, secs, *_ = M._load(b)
    e = _outfit_entries(secs[M._sec(ents, SEC_LOOKS)]).get(nth)
    if e is None:
        return {'kind': 'outfits', 'inv': nth, 'ok': False, 'room': 0, 'items': []}
    kinds = _kinds(kinds)
    free = _free(e, kinds)
    held = {x['key']: x['kits'] for x in e['slots'] if x['key'] in PRESET_SLOTS and SLOT_KIND[x['key']] in kinds and x['kits']}
    items = []
    worn = next((x['kits'] for x in e['slots'] if x['key'] == e['active']), None)      # what the character wears now
    listed = [x['kits'] for x in e['slots'] if x['key'] in LABEL_SLOTS and x['kits']]   # the game's own Outfits list
    for p in preset_offer(nth, body_sets):
        k = next((k for k in PRESET_SLOTS if held.get(k) == p['kits']), None)
        items.append({'i': p['i'], 'name': NAMES.get(p['i']) or p['name'] or _summary(nth, p['kits']), 'detail': p['detail'], 'pieces': len(p['kits']),
                      'bodySet': p['bodySet'], 'have': k is not None, 'slot': '%08x' % k if k is not None else None, 'trial': 'outfit',
                      'uncensored': p['i'] in UNCENSORED, 'wearing': bool(worn) and worn == p['kits'], 'pic': p.get('pic'),
                      'own': bool(p.get('own')), 'look': look_of(nth, p['kits']), 'ownTrial': bool(p.get('ownTrial')), 'note': p.get('note'),
                      # 2026-12-05 outfit replace: drop = unticking it frees its spot for another pick; saved = the
                      # game's Outfits list (a label slot) holds it too
                      'drop': k is not None and _droppable(e, nth, kinds, k),
                      'dropWorn': k is not None and _droppable(e, nth, kinds, k, True), 'saved': p['kits'] in listed})
    return {'kind': 'outfits', 'inv': nth, 'ok': True, 'room': len(free), 'drops': sum(1 for x in items if x['drop']),
            'free': [{'slot': '%08x' % k, 'kind': SLOT_KIND[k]} for k in free],
            'active': '%08x' % e['active'], 'preferred': '%08x' % e['preferred'], 'main': '%08x' % MAIN_SLOT,
            'outfitwear': int(e['active'] in PRESET_SLOTS or e['preferred'] in PRESET_SLOTS), 'items': items,
            'named': _named_list(e, nth), 'photos': photo_info(nth)}


def _named_list(e, nth):
    """0.6.5: the Saved Outfits list part of outfit_list: named_state plus the named outfits offered, each {n, name,
    variant, pieces, src, ps5 (listed and worn on a PS5 upstream, Save Garage's owner's), have (the list slot holding it,
    or None), trial 'outfit' (until the owner's own PS5 test)}."""
    st = named_state(e, nth)
    held = {'%08x' % x['key']: x['kits'] for x in e['slots']}
    for s in st['slots']:
        s['look'] = look_of(nth, held.get(s['slot']) or [])
    at = {s['named']: s['slot'] for s in st['slots'] if s['named'] is not None}
    st['items'] = [{'n': o['n'], 'name': o['name'], 'variant': o['variant'], 'pieces': len(o['kits']), 'src': o['src'],
                    'ps5': o['ps5'], 'have': at.get(o['n']), 'trial': 'outfit', 'pic': o.get('pic'),
                    'preset': o.get('preset'), 'look': look_of(nth, o['kits']),
                    # a story look: named after a mission, or built from the game's own outfit data
                    'story': o['src'] == 'game' or o['name'] in families()['missions']} for o in named_offer(nth)]
    return st


# ---------------------------------------------------------------------------------------------------- whole edits
def _vest_cache(look, nth, on):
    """bCachedArmourValues of character nth to `on` when it is armoured (vest x/150): the rule money._apply_character
    keeps when the wardrobe adds the vest garment, applied to this character only. Returns (look, changed)."""
    st = M._armour(look).get(nth)
    if not st or st['max'] != M.VEST_FULL or st['cached'] == on:
        return look, False
    new = M._splice(look, [st['cached_span'] + (b'true' if on else b'false',)])
    M._check(look, new, lambda j: j[CODE][M._sk(SEC_LOOKS)][K_PER_CHAR][st['pos']].__setitem__(M.K_ARMOUR_CACHED, on))
    return new, True


def _record(nth):
    return {'v': 1, 'inv': nth, 'garments': {'rows': [], 'parent': None}, 'outfits': {'put': [], 'wear': None}, 'vest': False, 'log': []}


def _garments_into(secs, i_inv, i_look, nth, items, items_max, rec, custom=None):
    """Add garments `items` for character nth into secs (the inventory section, and the vest flag in the appearance
    section) and fill rec; returns the rows added."""
    old = secs[i_inv]
    used = M._used_guids(M._invs(old))
    new, g = _add_garments(old, nth, items, used, items_max, custom)
    if g['rows']:
        _check_garments(old, new, nth, added=g['rows'], parent=g['parent'])
        secs[i_inv] = new
        rec['garments'] = {'rows': g['rows'], 'parent': g['parent']}
        if any(it == M.VEST[nth] & MASK for _, it, _ in g['rows']):
            secs[i_look], rec['vest'] = _vest_cache(secs[i_look], nth, True)
    return g['rows']


def apply(b, nth, garments=(), presets=(), wear=None, items_max=None, body_sets=False, kinds=None, pieces=(), drop=()):
    """One edit of character nth, written the way the editor writes edits (money._load, the change, money._rebuild):
    garments = items to add (garment_catalog items), presets = catalog indexes to put into safe slots of the kinds
    `kinds` allows (None: both), wear = one of them to wear (or None). Nothing of the other character changes. Returns
    (new bytes, record): the record (plain JSON) is what undo() needs; record['log'] says what was done. Adding what is
    already there adds nothing."""
    ents, secs, gaps, head, tail = M._load(b)
    i_inv, i_look = M._sec(ents, SEC_INV), M._sec(ents, SEC_LOOKS)
    rec = _record(nth)
    if garments:
        rows = _garments_into(secs, i_inv, i_look, nth, garments, items_max, rec)
        if rows:
            rec['log'].append({'what': 'garments', 'inv': nth, 'added': len(rows)})
    if presets or wear is not None or drop:             # wear alone: a preset a safe slot already holds ("Wear it now")
        secs[i_look], part = _put_presets(secs[i_look], nth, presets or [], wear, body_sets, kinds, list(drop))
        rec['outfits'] = part
        if part['put'] or part['wear'] or part.get('drop'):
            rec['log'].append({'what': 'presets', 'inv': nth, 'slots': [x['slot'] for x in part['put']],
                               'presets': [x['preset'] for x in part['put']], 'wear': bool(part['wear'])})
            if part.get('drop'):
                rec['log'][-1]['dropped'] = [x['slot'] for x in part['drop']]
    if pieces:                                          # single clothes worn now (after the presets; a separate record part
        if rec['outfits']['put'] or rec['outfits']['wear'] or rec['outfits'].get('drop'):   # is not kept: refuse mixing
            raise M.SaveError('not_in_catalog')
        secs[i_look], part = _wear_pieces(secs[i_look], nth, list(pieces), kinds, _piece_slots(nth, secs[i_inv]))
        rec['outfits'] = part
        if part['put'] or part['wear'] or part['edit']:
            rec['log'].append({'what': 'pieces', 'inv': nth, 'pieces': ['%08x' % (i & MASK) for i in pieces]})
    return M._rebuild(head, ents, secs, gaps, tail), rec


def wear_main(b, nth, record=None):
    """'Wear the main outfit again' for character nth, the undo of a wear after the game has saved (when undo() is
    refused): Active / Preferred that point at a safe slot go back to the record's old values (record: the one apply()
    returned for that wear, when it is known) or else to the main outfit 0x9d26590d; values the game wrote stay
    (_wear_back). A save with neither on a safe slot does not change. Returns (new bytes, record)."""
    restore = None
    if record is not None:
        if not isinstance(record, dict) or record.get('inv') != nth or not isinstance(record.get('outfits'), dict):
            raise M.SaveError('stale_item')
        restore = record['outfits'].get('wear')
    ents, secs, gaps, head, tail = M._load(b)
    i_look = M._sec(ents, SEC_LOOKS)
    secs[i_look], part = _wear_back(secs[i_look], nth, restore)
    rec = _record(nth)
    rec['outfits'] = part
    if part['wear']:
        rec['log'].append({'what': 'outfitwear', 'inv': nth, 'active': part['wear']['slot'],
                           'preferred': part['wear'].get('newPreferred', part['wear']['slot'])})
    return M._rebuild(head, ents, secs, gaps, tail), rec


def _num(v):
    """A whole number of a record: an int (not a bool), or its decimal text (a page keeping a record must send the
    63-bit guids as text: a JavaScript number rounds them)."""
    if type(v) is int:
        return v
    if isinstance(v, str) and re.fullmatch(r'-?[0-9]{1,20}', v):
        return int(v)
    raise ValueError(v)


def _parse_record(record):
    """The record of apply() / wear_main() / apply_changes() as plain values, or stale_item when it is not such a record."""
    try:
        nth = record['inv']
        if type(nth) is not int or nth not in (0, 1):
            raise ValueError(nth)
        rows = [[_num(g), _num(it), _num(sl)] for g, it, sl in record['garments']['rows']]
        parent = record['garments']['parent']
        parent = None if parent is None else _num(parent)
        o = record['outfits']
        put = [dict({'slot': x['slot'], 'kits': [[_num(i), _num(s)] for i, s in x['kits']]},
                    **({'old': [[_num(i), _num(s)] for i, s in x['old']]} if x.get('old') else {})) for x in o['put']]
        drop = [{'slot': x['slot'], 'kits': [[_num(i), _num(s)] for i, s in x['kits']]} for x in o.get('drop') or []]
        wear = o['wear']
        if wear is not None and not isinstance(wear, dict):
            raise ValueError(wear)
        edit = [{'slot': x['slot'], 'old': [[_num(i), _num(s)] for i, s in x['old']], 'kits': [[_num(i), _num(s)] for i, s in x['kits']]}
                for x in o.get('edit') or []]
        rec3 = lambda r: {'kits': [[_num(i), _num(s)] for i, s in r['kits']], 'label': _num(r['label']), 'flag': _num(r['flag'])}
        named = [{'slot': x['slot'], 'old': rec3(x['old']), 'new': rec3(x['new'])} for x in o.get('named') or []]
        if any(not 0 <= r[w]['label'] <= MASK or not 0 <= r[w]['flag'] < 100 for r in named for w in ('old', 'new')):
            raise ValueError('named')
        return nth, rows, parent, {'put': put, 'wear': wear, 'edit': edit, 'drop': drop, 'named': named}, bool(record.get('vest'))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        raise M.SaveError('stale_item')


def undo(b, record):
    """Take back exactly what apply() / wear_main() / apply_changes() wrote (its record): the garment rows it added (and
    their Items entries), the slots it filled, the Active / Preferred values it set, the vest flag it raised. Refused
    (stale_item, nothing changes) when the save no longer holds what was written, e.g. after the game has saved over
    it, or when the undo would leave Active or Preferred on an empty outfit (undo the later edits first)."""
    nth, rows, parent, part, vest = _parse_record(record)
    ents, secs, gaps, head, tail = M._load(b)
    i_inv, i_look = M._sec(ents, SEC_INV), M._sec(ents, SEC_LOOKS)
    secs[i_look] = _undo_outfits(secs[i_look], nth, part)
    if rows:
        old = secs[i_inv]
        secs[i_inv], went = _remove_garments(old, nth, rows, parent)
        _check_garments(old, secs[i_inv], nth, removed=rows, parent=parent if went else None)
        if vest:
            secs[i_look], _ = _vest_cache(secs[i_look], nth, False)
    return M._rebuild(head, ents, secs, gaps, tail)


# ---------------------------------------------------------------------------------------------------- the plan's rows
def unlock_rows(ents, secs):
    """The scan rows of the plan (data contract 6), per character, each only when its part of the save is the known shape;
    none when the catalog is missing (fail closed):
      kind 'presets'    value = slots holding kits, max = value + empty safe slots, free, freeByKind {set, activity}
      kind 'outfitwear' value 1 while Active or Preferred points at a safe slot (a state only this editor writes: 0 of
                        298 game-written entries; red-team finding 6), else 0
      kind 'garments'   the garments.json garments unlocks.json lacks: value = owned, max = how many, first = the
                        wardrobe_list index they start at (picks from there on), trials = how many of them are trials.
    It never raises (money.scan's try catches KeyError / IndexError / TypeError / ValueError only, and money.SaveError is
    none of them): a section that is missing or not readable leaves out its rows only."""
    if not catalog()['ok']:
        return []
    try:
        ents_ = _outfit_entries(secs[M._sec(ents, SEC_LOOKS)])
    except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        ents_ = {}
    try:
        invs = M._invs(secs[M._sec(ents, SEC_INV)])
        invs = invs if isinstance(invs, list) else []
    except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        invs = []
    out = []
    for n in (0, 1):
        e = ents_.get(n)
        if e is not None:
            filled = sum(1 for x in e['slots'] if x['kits'])
            free = _free(e, frozenset(SLOT_KINDS))
            out.append({'src': 'preset', 'inv': n, 'idx': 0, 'kind': 'presets', 'name': '%s’s saved outfits' % WHO[n],
                        'value': filled, 'max': filled + len(free), 'free': len(free),
                        'freeByKind': {k: sum(SLOT_KIND[s] == k for s in free) for k in SLOT_KINDS},
                        # the kind of safe slot the character wears now (None: main, label or context slot): single
                        # clothes worn now change that slot in place when its kind is allowed, else take a free one
                        'activeKind': SLOT_KIND.get(e['active']) if e['active'] in PRESET_SLOTS else None})
            out.append({'src': 'outfitwear', 'inv': n, 'idx': 0, 'kind': 'outfitwear', 'name': '%s’s outfit worn' % WHO[n],
                        'value': int(e['active'] in PRESET_SLOTS or e['preferred'] in PRESET_SLOTS), 'max': 1})
            if named_offer(n):                         # 0.6.5: the game's Saved Outfits list (value = slots in use)
                st = named_state(e, n)
                out.append({'src': 'named', 'inv': n, 'idx': 0, 'kind': 'named', 'name': '%s’s Saved Outfits list' % WHO[n],
                            'value': st['inUse'], 'max': max(st['inUse'], LIST_LIMIT), 'free': st['room'],
                            'clearable': sum(1 for s in st['slots'] if s['clear'])})
        try:
            cl = _closet(invs[n], n) if n < len(invs) and isinstance(invs[n], dict) else None
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            cl = None
        extras = [g for g in garment_catalog(n) if g['src'] == 'neon' and not g['dropped']]
        if cl is not None and extras:
            out.append({'src': 'garment', 'inv': n, 'idx': 0, 'kind': 'garments', 'name': '%s’s more clothing' % WHO[n],
                        'value': sum(1 for g in extras if g['item'] in cl['owned']), 'max': len(extras),
                        'first': extras[0]['i'], 'trials': sum(1 for g in extras if g['trial'])})
    return out


def _pick_list(ch, extra=0):
    pick = ch.get('pick') or []
    if not isinstance(pick, list) or any(type(i) is not int for i in pick):
        raise M.SaveError('not_in_catalog')
    if len(set(pick)) != len(pick) or ch.get('newValue') != ch.get('value') + len(pick) + extra:
        raise M.SaveError('stale_item')
    return pick


def apply_changes(ents, secs, changes, log, body_sets=False, kinds=None, items_max=None):
    """The plan's change shapes (data contract 7), written into secs for money.patch (hook 2: taken out of its changes
    loop right after the stale_item check, before its newValue cap, and written before _apply_character, which reads
    the appearance section again):
      {'src': 'preset', inv, idx: 0, value, newValue = value + len(pick) - len(drop), pick: [i], wear: i | None,
          drop: ['%08x' safe slots to empty first (outfit replace), optional]}: presets into safe
          slots of the kinds `kinds` allows (None: both); pick may be [] with wear = a preset a safe slot already holds
          ("Wear it now": newValue = value, only Active / Preferred change);
      {'src': 'outfitwear', inv, idx: 0, value: 1, newValue: 0, restore: a record's wear part (optional)}: _wear_back;
      {'src': 'garment', inv, idx: 0, value, newValue = value + len(pick), pick: [wardrobe_list i]}: the garments.json
          garments unlocks.json lacks (i from the row's 'first' on); items_max: refused (items_limit) above it.
      {'src': 'named', inv, idx: 0, value, newValue = value + len(pick) - len(clear), pick: [n], clear: ['%08x'],
          place: [[n, '%08x']]}: 0.6.5 the game's Saved Outfits list (_put_named).
    Every value is checked against unlock_rows of the save as it was (stale_item), a pick that is already there is
    stale_item, nothing is capped. All or nothing: on a refusal secs and log are left as they were. Returns {character:
    [record, ...]}: undo() takes each one (latest first)."""
    rows = {(r['src'], r['inv']): r for r in unlock_rows(ents, secs)}
    i_inv, i_look, done = M._sec(ents, SEC_INV), M._sec(ents, SEC_LOOKS), {}
    work, said = list(secs), []
    for ch in changes:
        r = rows.get((ch.get('src'), ch.get('inv')))
        if r is None or ch.get('idx', 0) != 0 or r['value'] != ch.get('value'):
            raise M.SaveError('stale_item')
        n, rec = ch['inv'], _record(ch['inv'])
        if r['kind'] == 'named':
            pick, clear, place = ch.get('pick') or [], ch.get('clear') or [], ch.get('place') or []
            if not isinstance(pick, list) or not isinstance(clear, list) or not isinstance(place, list) \
                    or any(type(i) is not int for i in pick) or any(not isinstance(x, str) or not _HEX8.fullmatch(x) for x in clear):
                raise M.SaveError('not_in_catalog')
            if (not pick and not clear) or ch.get('newValue') != r['value'] + len(pick) - len(clear):
                raise M.SaveError('stale_item')
            new, part = _put_named(work[i_look], n, pick, clear, place)
            if not part:
                raise M.SaveError('stale_item')            # nothing would change: the page was out of date
            work[i_look], rec['outfits']['named'] = new, part
            names = {o['n']: o['name'] or 'Outfit' for o in named_offer(n)}
            rec['log'].append({'what': 'named', 'inv': n, 'added': [names[x['named']] for x in part if x['named'] is not None],
                               'cleared': [x['slot'] for x in part if x['named'] is None], 'slots': [x['slot'] for x in part],
                               'trial': True})
            said.append(rec['log'][-1])
            done.setdefault(n, []).append(rec)
            continue
        if r['kind'] == 'presets':
            pieces = ch.get('pieces')                      # 2026-12-05 "Wear it now" for single clothes: ['%08x' items]
            drop = ch.get('drop') or []                    # 2026-12-05 outfit replace: unticked outfits ('%08x' slots)
            if not isinstance(drop, list) or any(not isinstance(x, str) or not _HEX8.fullmatch(x) for x in drop) \
                    or (drop and pieces is not None):
                raise M.SaveError('not_in_catalog')
            if pieces is not None:
                if not isinstance(pieces, list) or not pieces or any(not isinstance(x, str) or not _HEX8.fullmatch(x) for x in pieces)                         or ch.get('wear') is not None:
                    raise M.SaveError('not_in_catalog')
                extra = ch.get('newValue', 0) - ch.get('value', 0) - len(ch.get('pick') or [])
                if extra not in (0, 1):
                    raise M.SaveError('stale_item')
            pick = _pick_list(ch, (extra if pieces is not None else 0) - len(drop))
            if pick or ch.get('wear') is not None or drop:
                new, part = _put_presets(work[i_look], n, pick, ch.get('wear'), body_sets, kinds, drop)
                if len(part['put']) != len(pick):
                    raise M.SaveError('stale_item')        # a pick that was already there: the page was out of date
                work[i_look], rec['outfits'] = new, part
                rec['log'].append({'what': 'presets', 'inv': n, 'slots': [x['slot'] for x in part['put']],
                                   'preset': [x['preset'] for x in part['put']], 'wear': bool(part['wear'])})
                if drop:
                    rec['log'][-1]['dropped'] = list(drop)
            if pieces is not None:
                if pick:                                   # picks and pieces: two records, undone latest first
                    said.append(rec['log'][-1])
                    done.setdefault(n, []).append(rec)
                    rec = _record(n)
                M.stall_refuse(ents, work, n, [int(x, 16) for x in pieces])   # 2026-12-10: nor worn ("Wear it now") before Thrillbillies
                new, part = _wear_pieces(work[i_look], n, [int(x, 16) for x in pieces], kinds, _piece_slots(n, work[i_inv]))
                if len(part['put']) != extra or not (part['wear'] or part['edit']):
                    raise M.SaveError('stale_item')        # the page's count was out of date, or nothing would change
                work[i_look], rec['outfits'] = new, part
                rec['log'].append({'what': 'pieces', 'inv': n, 'pieces': list(pieces), 'slot': (part['put'] or part['edit'])[0]['slot']})
        elif r['kind'] == 'outfitwear':
            if (r['value'], ch.get('newValue')) != (1, 0):
                raise M.SaveError('out_of_range')
            work[i_look], part = _wear_back(work[i_look], n, ch.get('restore'))
            rec['outfits'] = part
            rec['log'].append({'what': 'outfitwear', 'inv': n})
        else:
            custom = custom_pieces(n, ch.get('custom'))
            pick = _pick_list(ch, len(custom))
            if not pick and not custom:
                raise M.SaveError('stale_item')
            # 2026-12-10: up to the list's end, not first + max. max leaves out the dropped ones, which sit among the
            # extras, so the last pieces of the list (PS5-kept ones: 9 Lucia, 5 Jason) could not be picked, and the
            # page's "Max everything" / all-clothes list, which holds them, was refused whole (not_in_catalog; a user
            # hit it on 2026-12-09). items_for still refuses a dropped one (garment_dropped).
            end = len(garment_catalog(n))
            if any(not r['first'] <= i < end for i in pick):
                raise M.SaveError('not_in_catalog')        # a 0.3.x piece is a 'wardrobe' pick, not this kind
            M.stall_refuse(ents, work, n, items_for(n, pick) + list(custom))   # 2026-12-10: stall pieces before Thrillbillies
            added = _garments_into(work, i_inv, i_look, n, items_for(n, pick) + list(custom), items_max, rec, custom)
            if len(added) != len(pick) + len(custom):
                raise M.SaveError('stale_item')            # a pick it already owns: the page was out of date
            rec['log'].append({'what': 'garments', 'inv': n, 'added': len(added)})
            if custom:
                rec['log'][-1]['custom'] = ['%08x' % it for it in custom]
        said.append(rec['log'][-1])
        done.setdefault(n, []).append(rec)
    secs[:] = work
    log.extend(said)
    return done


def trial_picks(changes):
    """The picks of `changes` that are trials, for app.job_patch's gate in the user build (the plan: refuse them while
    trials_for_users is false, minus what tested.json lists): [(src, inv, i, why)] with why 'garment' (one of the 22
    Neon Tide garments no save here holds) or 'outfit' (every preset until the owner's PS5 test lists it)."""
    out = []
    for ch in changes:
        n, pick = ch.get('inv'), ch.get('pick') or []
        if n not in (0, 1) or type(n) is not int or not isinstance(pick, list):
            continue
        if ch.get('src') == 'garment':
            cat = garment_catalog(n)
            out += [('garment', n, i, 'garment') for i in pick if type(i) is int and 0 <= i < len(cat) and cat[i]['trial']]
            out += [('garment', n, x[0], 'custom') for x in ch.get('custom') or [] if isinstance(x, list) and x]
        elif ch.get('src') == 'preset':
            out += [('preset', n, i, 'outfit') for i in pick if type(i) is int]
            w = ch.get('wear')
            if type(w) is int and w not in pick:           # wearing one the character already has is a trial too
                out.append(('preset', n, w, 'outfit'))
            for x in ch.get('drop') or []:                 # 2026-12-05 outfit replace: a trial until the PS5 test
                if isinstance(x, str):
                    out.append(('preset', n, 'drop:' + x, 'outfit'))
            for x in ch.get('pieces') or []:               # single clothes worn now: trials until the PS5 test
                if isinstance(x, str):
                    out.append(('preset', n, 'piece:' + x, 'outfit'))
        elif ch.get('src') == 'named':                     # 0.6.5 the game's Saved Outfits list: trials until the PS5 test
            out += [('named', n, i, 'outfit') for i in pick if type(i) is int]
            out += [('named', n, 'clear:' + x, 'outfit') for x in ch.get('clear') or [] if isinstance(x, str)]
    return out

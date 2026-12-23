# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""THE NEW FACE SHOWS (2.2.0; the owner's PS5, 2026-12-23: "all the characters, they're not showing their faces and they're having dark skin ...
always the same face with this bandana"). Astra XO by JazzBuzz, GPL-3.0.

WHAT WAS WRONG, read in the autosaves the game wrote right after its load of our saves (2026-12-23, Viper, Vicki, Bella, Alicia, a demon):
the person's head, eyes, skin and body were there. Two things of the player's OWN look were there too, drawn over them:
  1. HER SHOP MAKE-UP. Make-up of the salon is no kit with the item's id: the look records hold other kits for it (MAKEUP), unnamed in every
     list, so the look writer kept them as "her own skin". "Sultry Grunge" (c016435b, the story's) is four kits, one of them eyebrows
     (dc1fc815, browsround): on any other head it draws the same dark eyes, lips and Lucia's brows. 460 real saves of this PC: all 34 own looks
     with its row on hold all four, none of the 365 that never owned it holds one, 7 that own it switched off hold none. At its load the game
     sees the four, marks the row worn again by itself and gives the look Lucia's own brows back.
  2. THE SECOND PIECE OF HER HAIRSTYLE. Two hairstyles of the barber are more than one kit (SECOND): the Dutch Braids bd0ee48c wear the
     bandana headband fe12bff8 (35 of 36 own looks with those braids, and only two others, whose records still hold the braids), the
     Wavy Side Part & Gold Pin d5dc5561 is four kits and never its own id (all 4 looks that wear it, no other). A new hairstyle took the
     braids out and left the band: two pieces for one place of the head, and the game drew the band and no hair. In the one swap where the
     hair did show (the hostess, 2026-12-19) the game itself had taken the band out.
In the saves of players whose person does show (Mandy, Sexyy Red, Vicki of beac0ec1, Briana, Brittney) neither is there.

WHAT IS DONE
  * another person's face goes on (a card, a code, "NPC face only", a second person over the first): the player's make-up goes out of the
    look records and its row is no longer marked worn (the row stays: she still owns it). Make-up the user picks FOR that person goes on after
    this and stays (cosmetics.py). A make-up on whose kits nobody knows (59 of the 69): the unnamed kits that no own look without make-up
    holds (UNNAMED) go.
  * a hairstyle's second piece goes out of every look record that holds another hairstyle, whoever wrote it (one_hair).
  * "Back to Lucia" with this save's own copy brings all of it back, byte for byte, with the mark of the row (kept, flags_back).
Read only here: nothing in this module opens a save; characters.py, barber_shop.py, look_parts.py and hair_before.py call it."""
from sgx import guns
from sgx import items
from sgx import money
from sgx164 import barber as BB
from sgx164 import charlooks as CL

PLACE = 0xd1845892                                           # the wardrobe place of make-up
STORY = 'c016435b'                                           # Sultry Grunge: it draws Lucia's own brows, so it never goes on another face
# {make-up: the kits the look records hold for it}, every one read in real saves with its row on (how many of them)
MAKEUP = {
    'c016435b': ('3f0760e8', '2b13d4be', 'dc1fc815', 'f0aba826'),      # Sultry Grunge, 34 of 34 (2b13d4be in three states)
    '6f7e211c': ('5a8e7e54', '21bbb052'),                              # Subtle Natural, 6 of 6
    '9361e8e3': ('d2078489', '21bbb052'),                              # Subtle Sunkissed, 5 of 5
    '747a2e80': ('32270447',),                                         # 80s Soft Smoky Glam, 3 of 3
    '8eaeed31': ('2809b9f3', '05058722', 'de1aa885', '21bbb052'),      # Silver Cut, 2 of 2
    'ee5091b3': ('f40ef51f', '21bbb052'),                              # Everyday, 1, and the same game before and after
    '84ac4b78': ('cd318bac', '21bbb052'),                              # Soft Dewy Neutral, 1
    '0b87cc21': ('94291e7c', '21bbb052'),                              # Evening, 1
    'bb78bc7c': ('0c273862', '17401627'),                              # Soft Taupe, 1
    '515a57c5': ('17401627',),                                         # Smoke & Gloss, 1
}
KITS = frozenset(k for v in MAKEUP.values() for k in v)
STORY_KITS = frozenset(MAKEUP[STORY])
# {hairstyle: its further kits}
SECOND = {'bd0ee48c': ('fe12bff8',), 'd5dc5561': ('b6c810bf', '13989680', 'b4b66455', 'ccec8120')}
SECOND_KITS = frozenset(k for v in SECOND.values() for k in v)
# the kits without a name in any list of ours that the base look of 358 own looks WITHOUT make-up holds (skin, tattoos, clothes' marks ...)
UNNAMED = frozenset('''
    00875c50 009af4d0 0159f203 02a95f3b 0366c929 0378e43c 04db3efd 0703e410 075eb3a2 087f0169 094e8ca1 09b5d153 0ed5fde4
    1058a252 11071ba2 151818ed 1681dc8f 19393658 1d164075 1e1dc398 1f3c29c6 2001a770 20eeff4c 213e2d8d 213ff7c6 2179cf81
    226e8a8f 22f3ec5e 24988d7d 27cfca85 28318d32 285ef9cc 2a323994 2b05e43e 2b0c88a7 2d1479a3 2d1e7d52 2de7915b 2ec820b7
    2fdc6715 322d7907 34058d07 343c3d48 34f8bfde 355feea5 36b1c3b5 3a818339 3e7d1109 4024532f 4096ef86 41236719 4185261f
    42d1e071 438b13dd 43ba13e0 443cd0c1 47216470 47f36638 487e402d 49400ca6 4a020d97 4bdca910 4c031fe1 4d17a931 4da591ec
    4e39964c 51043721 5255f792 535f0bed 57581772 5c15b969 5c7532c3 5e9126df 5f9a46c5 601d0426 61ee1141 63d9c43e 66ba7ca5
    66c6c720 67a18b64 6a260e5d 6e086a46 70120709 7090a260 70dae552 71fdcf1b 74470ec5 745aa15b 7535b8e4 756a3f01 75ad0958
    76561be0 7800e9da 78d8abc2 7b5df603 7c015d31 7c3754ae 7cc9849d 7d5eaa53 7d85fb29 7ef9c3a4 7f72b2a2 8191ad9e 86488775
    869c45de 871d1c92 8726645b 876b0142 89963f0c 8b1e5c97 8c19cf91 8ee7147f 8f06dab7 932a3cec 957580f5 95ba96a9 95e2f56a
    95fdd20a 9744fa41 980baafb 9920ad2a 9f14879f a0af7e08 a0f0d879 a28fbbb7 a2f2c0ce a3bf1460 a49ecd22 a4fdef91 a516645a
    a5acb241 a7bdc613 a8397fad a868059d abf688fb af20c631 b03cd2dd b15da55d b208ef1b b316b30f b56b616e b7001402 b796b8cc
    b9d49cb9 bbf59fd3 bda7cd33 bf2b17c7 c2580147 c30edd03 c8f2381a cf57939e d1fc1793 d4d80399 d558e750 d5d5ef33 d5e901f5
    d6997a14 d7d5e850 db0bffb6 dc474397 dd88de40 df3a25bb dfb9b30e e0674b77 e8519fec e9a61f04 ebe77afd ef7bc63e f07a91be
    f3187c1c f420be98 f559ff05 f64192fa f71e3ea2 f79c593b f80a9e94 f82b5bf7 f837bf7b f83fdfcf f9297892 fae3b5ea fb7850e1
    fcefeebf fd639d5a fdb554f1'''.split())


# ---------------------------------------------------------------- the kits
def named(who, kit):
    """Whether any list of ours says what this kit is."""
    import characters as C
    import neon_outfits as NO
    import npcwear as NW
    from sgx164 import npcdress as ND
    h = int(kit, 16)
    return bool(C._role(who, kit) or CL.group_of(who, kit) or items.ITEMS.get(h) or kit in NW.PIECES or BB._kind(who, h)
                or kit in CL.SLIDER_KITS or kit in SECOND_KITS or ND.is_clothes(who, kit) or NO.piece_name(h))


def unknown(who, base, flagged):
    """Where a make-up nobody knows the kits of is marked worn (flagged: items): the unnamed kits of the BASE look (base) that no own look
    without make-up holds there. Only the base look tells: UNNAMED was made from base looks, and the records of the worn outfit hold unnamed
    pieces of clothes too (review 2026-12-23: Lucia's briefs were taken for make-up)."""
    if who != 'lucia' or all(i in MAKEUP for i in flagged):
        return frozenset()
    return frozenset(k for k, _ in base if k not in UNNAMED and k not in KITS and not named(who, k))


def makeup_in(who, kits, more=(), keep=()):
    """The kits of the player's shop make-up in a list of (kit, state): those of MAKEUP, and those of more (unknown()). keep: the kits the
    person brings itself."""
    if who != 'lucia':
        return set()
    return {k for k, _ in kits if k in KITS or k in more} - set(keep)


def one_hair(who, kits, keep=()):
    """The list without the second pieces of a hairstyle that is not the one worn there (a list without any hairstyle stays as it is)."""
    if who != 'lucia' or not any(k in SECOND_KITS for k, _ in kits):
        return list(kits)
    styles = {k for k, _ in kits if CL.is_style_kit(who, k)}
    gone = {x for main, more in SECOND.items() if styles and main not in styles for x in more} - set(keep)
    return [x for x in kits if x[0] not in gone]


def hair_off(b, who='lucia'):
    """The save with one_hair in every look record that holds a head or a hairstyle (after the Barber or a part of another character wrote a
    hairstyle); b itself when nothing is to be done, also where the looks are laid out another way (then it stays as before 2.2.0: a hairstyle
    must not be refused for it). Read back: only those kits are gone."""
    if who != 'lucia' or not any(k.encode() in b for k in SECOND_KITS):
        return b
    import cosmetics as CO
    try:
        s, t, _ = CO._texts(b)
        recs = CL._slots(t, who)
    except (CO.CosmeticsError, ValueError):
        return b
    todo = {}
    for sl, (_, kits) in recs.items():
        if kits and sl not in CL.OUTFIT_SLOTS and one_hair(who, kits) != list(kits):
            todo[sl] = one_hair(who, kits)
    if not todo:
        return b
    import json
    try:
        t2 = CO._write_looks(t, who, todo)
    except CO.CosmeticsError:
        return b
    if json.loads(t2) != CO._expect_looks(t, {who: todo}):
        raise guns.fl.FeatureError('verify_failed', 'second hair piece')
    s.set_text(CO.LOOKS, t2)
    return s.build()


# ---------------------------------------------------------------- the rows
def rows(t, who):
    """[{'pos', 'item', 'guid', 'on'}] of the character's make-up rows in the inventory's text, in their order; [] when there is none or the
    inventory is laid out another way."""
    if who != 'lucia' or not t or b'%d' % PLACE not in t and b'%d' % (PLACE - (1 << 32)) not in t:
        return []
    try:
        cols = {k: vs for k, vs, _ in BB._inv_spans(t, who)[1]}
        slot, item, guid, on = (items._array_tokens(t, cols[k]) for k in (money.K_SLOT, items.I, items.G, items.F))
        if not len(slot) == len(item) == len(guid) == len(on):
            return []
        return [{'pos': n, 'item': '%08x' % (int(item[n]) & 0xffffffff), 'guid': guid[n].decode(), 'on': on[n] == b'true'}
                for n, x in enumerate(slot) if x.lstrip(b'-').isdigit() and int(x) & 0xffffffff == PLACE]
    except (KeyError, ValueError, IndexError, TypeError, StopIteration, guns.fl.FeatureError):
        return []


def put(t, who, flags):
    """The inventory's text with the marks {pos: bool} of make-up rows, every other byte as it was."""
    have = {r['pos']: r['on'] for r in rows(t, who)}
    todo = {n: v for n, v in flags.items() if n in have and have[n] != v}
    if not todo:
        return t
    vs = {k: v for k, v, _ in BB._inv_spans(t, who)[1]}[items.F]
    toks = list(items._array_tokens(t, vs))
    for n, v in todo.items():
        toks[n] = b'true' if v else b'false'
    return items._rewrite_array(t, vs, toks)


def off(t, who):
    """The inventory's text with no make-up marked worn."""
    return put(t, who, {r['pos']: False for r in rows(t, who) if r['on']}) if t else t


def kept(t, who):
    """What the copy of the own look keeps of the marks: [[item, guid]] of the make-up rows on ([] for none)."""
    return [[r['item'], r['guid']] for r in rows(t, who) if r['on']]


def kept_ok(x):
    return isinstance(x, list) and len(x) <= 8 and all(isinstance(r, list) and len(r) == 2 and all(isinstance(v, str) for v in r)
                                                       and len(r[0]) == 8 and set(r[0]) <= set('0123456789abcdef') and r[1].lstrip('-').isdigit() for r in x)


def flags_back(t, who, base, mine=None):
    """The inventory's text after the own look came back: the kept marks (mine: kept()), else the make-up whose kits are all in the base look
    (base: its kits) marked worn, as the game marks it at its load. A make-up nobody knows the kits of keeps the mark it has."""
    rs = rows(t, who)
    if mine is not None:
        want = {r['pos']: [r['item'], r['guid']] in mine for r in rs}
    else:
        have = {k for k, _ in base}
        on = [i for i, ks in MAKEUP.items() if set(ks) <= have]
        on = [i for i in on if not any(set(MAKEUP[i]) < set(MAKEUP[j]) for j in on)]        # (Smoke & Gloss is a piece of Soft Taupe)
        want, first = {r['pos']: False for r in rs if r['item'] in MAKEUP}, next((r for r in rs if r['item'] in on), None)
        if first:
            want = {r['pos']: r is first for r in rs}
    return put(t, who, want)

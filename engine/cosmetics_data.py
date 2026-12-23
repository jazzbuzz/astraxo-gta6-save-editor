# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""The shop cosmetics' facts (cosmetics.py): what each piece writes, and what proves it. Astra XO by JazzBuzz, GPL-3.0.

Measured 2026-12-22 on the 559 different real saves of this PC (read only; scratchpad helpers/cosmetics/cos4.py and an*.py; the
counts below are character states, one save holds two). The item ids, kinds and wardrobe places come from Save Garage's
catalogue (sgx/itemcatalog.py), the names from the game's own item names (sgx/gamenames.py), the bodies of the piercings from
the game's garment model names (hashdb_save.py: _fr1_ Lucia, _mr1_ Jason). Nothing here is a guess: a piece without proof has
its reason ('why') and is never written."""

BASE = '44e21c90'

# THE SHOP'S GRILLZ (place 6c67c3c3): the item id is the kit in the look records, each with its own state (the variant of its model:
# _001/_005 are BASE, _003 is not, so a state is never carried over to another piece). Seen worn (flagged row and kit) in 223 states.
TEETH_STATE = {
    '2d949f89': BASE,         # Lucia, Full Grill Set (Gold & Pink Bejeweled): 29 states worn
    '492b56b6': '773228e0',   # Lucia, Partial Grill Set (Gold Canine Panels): 6
    'e267091f': BASE,         # Lucia, Full Grill Set (Gold & Diamond Bejeweled): 2 (and 7 records the game kept from before)
    '3fc7a60f': BASE,         # Jason, Full Grill Set (Gold & Diamond Bejeweled): 192
    'b29f0bb8': 'e9bbfc85',   # Jason: 8
    'ad01c06a': '6607f513',   # Jason: 2
    '27daf62e': '6bf800f3',   # Jason, Full Grill Set (Gold Panels): 2
}
# never worn in any save, and no table of ours holds their state: listed, never written
TEETH_UNKNOWN = {'14a3ed98': 'lucia', 'f33aaac6': 'lucia', '052bb0d0': 'jason'}

# NAIL POLISH (place 908ce235, Lucia): kit = the item id, state BASE. 19 different polishes seen worn (240 look records, both nail
# lengths, variants 1 to 9 of their models): every one BASE, none other. Never in the worn outfit record, never a drawing record.

# MAKE-UP (place d1845892, Lucia): the flagged row's item is never in a look record; the game wears other kits for it, state BASE. Only the
# pairs proven by the game's own saves (the same game before and after, scratchpad helpers/cosmetics/mk1.py, mk2.py; the evidence of the
# others is in the report): {item: (kit, ...)} in the order the game writes them.
MAKEUP_WORN = {
    # 80s Soft Smoky Glam: in all 3 states that wear it (2 different games), never anywhere else (548 states); in game 23aa5387 the row
    # (owned, not flagged) became flagged and 32270447 was the only kit added, nothing else changed
    '747a2e80': ('32270447',),
    # Everyday: game bb5b54a6, the same row: flagged -> f40ef51f and 21bbb052 added; not flagged again -> exactly those two gone
    'ee5091b3': ('f40ef51f', '21bbb052'),
    # Sultry Grunge (the story's): four kits, one of them eyebrows (dc1fc815). 2026-12-23, 413 own looks: all 34 with the row on hold the four
    # in the base look, none of the 365 that never owned it; 7 that own it switched off hold none (in 7 others the row is off and the four are
    # there: the game marks such a row again at its next load, by itself, so "no kit tells them apart" was wrong). 2b13d4be stands there in
    # three states (ANY_STATE)
    'c016435b': ('3f0760e8', '2b13d4be', 'dc1fc815', 'f0aba826'),
    # 2026-12-23, the same way: in every own look with the row on, in none without make-up: Subtle Natural (6 looks), Subtle Sunkissed (5),
    # Silver Cut (2)
    '6f7e211c': ('5a8e7e54', '21bbb052'),
    '9361e8e3': ('d2078489', '21bbb052'),
    '8eaeed31': ('2809b9f3', '05058722', 'de1aa885', '21bbb052'),
}
ANY_STATE = frozenset(('2b13d4be',))                         # worn in whatever state the game gave it
OWN_FACE = frozenset(('c016435b',))                          # make-up only for the own face: Sultry Grunge draws Lucia's own brows
# PIERCINGS (place 5f8d7725): the 28 face piercings of the main list (Save Garage's catalogue 'l' 1; the earrings of list 4 are worn
# with the clothes). Kit = the item id, state BASE (30 different ones seen worn, all BASE). At most one per part of the face in any
# save (293 states with one or more): nose, left brow, right brow, lips, left ear, right ear; up to five worn together.
PIERCING_ZONE = (('nose', 'nose'), ('browlt', 'browL'), ('browrt', 'browR'), ('lip', 'lips'), ('upearlt', 'earL'), ('upearrt', 'earR'))

# a dot for the nail colours, from the colour words of the game's own name (display only)
COLOUR_WORDS = (
    ('ruby red', '#9b111e'), ('cherry red', '#b0102a'), ('merlot', '#5e1224'), ('oxblood', '#4a0e12'), ('red', '#b3121f'),
    ('pale brown', '#a1785c'), ('mocha', '#6f4e37'), ('brown', '#6b4a33'), ('tortoiseshell', '#6b4226'), ('fawn', '#c8a27a'),
    ('peach', '#f2c1a0'), ('pink', '#e79ab7'), ('blue', '#8fb8e6'), ('sky', '#9cc8ee'), ('gold', '#c9a43a'), ('silver', '#bfc3c7'),
    ('chrome', '#c9ced3'), ('black', '#151515'), ('white', '#f4f2ee'), ('milk', '#f1ece1'), ('clear', '#efe9e4'), ('iridescent', '#e6e0f0'),
)

# seen in the 559 real saves (scratchpad helpers/cosmetics/cos4.json): worn (in the base look; make-up: its row flagged), owned (a row)
SEEN_WORN = frozenset('''
    01c26b79 0b87cc21 0e31cc9f 11cf6789 1a212810 1a6c4856 1ca9b704 1cfb2342 22cc56f4 27297d1b 27daf62e 2bed3f5a
    2d949f89 2fed94f6 3e4fe578 3fc7a60f 40117c3e 492b56b6 514d4b1a 515a57c5 51b40fb6 5ab17b54 66dfcb73 6f7e211c
    747a2e80 76b9075c 81a63180 84ac4b78 86c2d59b 8875e24c 896f9092 8eaeed31 8ffbf352 906a3109 918168f3 9361e8e3
    a36afd77 ad01c06a ae0d59cd afa5cfda b29f0bb8 bb78bc7c c016435b c0572a5d c92ff404 cb615d5f d3aefc5e d9a99157
    e0c9b9a5 e232732e e267091f e2c5d158 eb6789e5 ee5091b3 ee626e1d f710e223 f7eb8cb6'''.split())
SEEN_OWNED = frozenset('''
    007d4c62 01c26b79 0236445b 02cdb464 02d135cb 034eba97 0356053f 0645ce9d 08ce2fd9 0b41d9a5 0b87cc21 0c4ce88b
    0dcfc490 0df15204 0dfb4885 0e31cc9f 0f85e4fe 1016725b 1106ef81 116ed6bf 11cf6789 131916e3 14a3ed98 158ed9e6
    15e3eef5 163987c2 166a4846 1873f409 199d5509 1a212810 1a6c4856 1b3fcbdd 1c69e1d1 1ca9b704 1cfb2342 1d5192cc
    1eb5808c 1f6e891f 206ea7cb 21738868 21adcfe8 21d27af6 22cc56f4 23a9fb35 27297d1b 27daf62e 2803c610 28b99765
    299e5342 2a139638 2afbb0eb 2b393269 2bed3f5a 2d949f89 2da2116d 2fed94f6 306023e1 3096bc7c 30a99802 32412a03
    35abc64b 36960289 36f433da 388b7cbb 39fe6c0d 3ae6f9cf 3ccf2fc7 3e4fe578 3f900803 3fb391e1 3fc7a60f 40117c3e
    427802a4 45b9173d 482aeb49 492b56b6 493604d5 496e4905 4cd5987f 4f4a1246 5010e587 514d4b1a 515a57c5 51b40fb6
    51eb66f7 54b7bace 5549e0bc 583ef5fe 5a71fa8b 5ab17b54 5c00fa12 5dabfb45 5ea43c1c 5fffb2a2 622e5027 6692140d
    66dfcb73 6732e94c 6847e5ec 6851e279 695465d5 69cf5230 6b2b262a 6b9e2714 6c4b9d76 6e641428 6f409e6e 6f6b8d20
    6f7e211c 70c2d513 73bff34a 747a2e80 753596b6 76730b25 76b9075c 78a136a7 7abe50ca 7cacd44c 7da64b20 7dfbc187
    7f418a51 81a63180 827f3c8c 83d2bdd1 83dbcda8 84529dc9 84ac4b78 855365a0 85f70ac1 85fd4e0e 86a9a277 86c2d59b
    87dc3486 87fd07bb 8875e24c 896f9092 8c3d4fda 8d04f557 8d8ecee5 8eaeed31 8fd3fcc7 8fee824d 8ffbf352 906a3109
    912b5882 918168f3 91902eee 91dbf383 91efc21e 92786ae5 9361e8e3 946eeaf1 97332679 9b2e340f 9bb0432e 9d672b5d
    9f50f269 a0e11195 a15760ed a1ab2e28 a2cd9566 a36afd77 a833842e a99a1547 a99b18c1 ad01c06a ae0d59cd ae13e7f5
    ae72dc3b afa5cfda b29f0bb8 b2df1d1d b31ef9e1 b372101e b48eb8e8 b8198556 b8cbe226 b994f1fc bb78bc7c bbb2ab2c
    bca130a1 bfac0afe bfdefd70 c016435b c0572a5d c276c8e2 c45dd88e c5853363 c61beea7 c6aac15f c92ff404 c9723bd6
    ca518555 cb2c952b cb615d5f cd71cb0d cef8bc2f d2e45d27 d3aefc5e d50d44ff d5553650 d624853a d7286217 d78bf30c
    d83c8de7 d9a99157 dbf362ab dcae70bb dcbe7cab e0c9b9a5 e0d55fe8 e1128b45 e232732e e267091f e2c5d158 e3910a50
    e6584a62 e698835b e73f6963 ea0ce93c ea4e1a1e eb6789e5 eb888e63 ee5091b3 ee626e1d ee9bfb75 eef723e1 f0a15fd6
    f0c2acd9 f10f3f43 f11810f9 f230278e f28f5d30 f33aaac6 f3452faa f3dea7ac f427741b f710e223 f7eb8cb6 fa151267
    fd90907f fd9d0c96 fe41a91e fe6bfb6b ffb0b583'''.split())

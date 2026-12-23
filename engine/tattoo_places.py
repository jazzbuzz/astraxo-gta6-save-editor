# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 (Trial) what a skin piece of another character is and where on the body it sits, from the game itself. Reads only our own tables,
writes nothing.

The drawing record of a piece names the place it belongs to ($0xb53667be), as a hash. 2026-12-23: the names behind the hashes are plain
words ('hair', 'eyes', 'bodyuppers' ...); a tattoo's place is 'tattoo' + part + side (tattoofacefull, tattoohandrt, tattooarmsleevelt), a
make-up's 'makeup' + what it is (makeuplipstick, makeupeyeshadow). NAMES holds those words; the hash is made from them here, so a wrong
word can't match (test_tattoo_places). They agree with every body part players gave for the tattoos of Bones, Raymond and Tyrone (14 of 14).

What it put right: Save Garage's role 'tattoo' is Jason's and Lucia's body decals, but for the women every one of those 59 pieces that has
a known place is MAKE-UP (lipstick, eye shadow, eyeliner, blush), and the women's real tattoos have the role 'decal' (51 of 53), which this
tool called "skin details". look_parts.offer() names its pieces by this module now.

place(kit) -> the game's word or '' (no record, no place, or a place whose word is not known)
part(kit)  -> our word for it (PARTS: what the page has a text for) or ''
zone(kit)  -> the body part the Tattoo editor sorts by (app.TATTOO_ZONES) or ''
what(kit)  -> 'tattoo' | 'makeup' | 'armour' (body armour: one piece of a look's tattoo group) | '' (not known: a scar, a mark, ...)
sort(kits) -> what a whole set is: the one thing all its known pieces are, 'mixed' (tattoos and make-up), '' (nothing known)
word(kit)  -> the game's word for the place of ANY piece (WORDS too: 'hair', 'beard', 'brows', 'chops' ...) or ''. Save Garage's role 'brows'
              holds a man's beards as well as his eyebrows; the game keeps them apart (of the 176 of our men's looks: 145 beards, 27 brows,
              one pair of sideburns, 3 without a record), so look_parts.py and part_code.py ask here, nothing is guessed any more"""
import re

from sgx164 import charlooks as CL

SIDE = {'lt': 'l', 'rt': 'r'}
# word -> (part, zone). {s}: the side, lt or rt
NAMES = {
    'tattoofacefull': ('face', 'head'), 'tattoofaceearltfrt': ('face', 'head'), 'tattooheadfull': ('head', 'head'),
    'tattooheadbck': ('headback', 'head'),
    'tattooneckfull': ('neck', 'head'), 'tattooneckctr': ('neck', 'head'), 'tattoonecklt': ('neck', 'head'), 'tattooneckrt': ('neck', 'head'),
    'tattooneckbck': ('neckback', 'head'),
    'tattoobodyfull': ('body', 'torso'), 'tattoobodyupr': ('upper', 'torso'), 'tattoobodylwr': ('lower', 'legs'),
    'tattootorsofrt': ('front', 'torso'), 'tattoochestfull': ('chest', 'torso'), 'tattoochestlt': ('chest', 'torso'), 'tattoochestrt': ('chest', 'torso'),
    'tattoostomach': ('stomach', 'torso'), 'tattoostomachctr': ('stomach', 'torso'), 'tattoostomachlt': ('stomach', 'torso'), 'tattoostomachrt': ('stomach', 'torso'),
    'tattooribslt': ('ribs', 'torso'), 'tattooribsrt': ('ribs', 'torso'), 'armortorso': ('armour', 'torso'),
    'tattoobackfull': ('back', 'back'), 'tattoobacklwr': ('back', 'back'), 'tattoobackrt': ('back', 'back'), 'tattoobackuprctr': ('back', 'back'),
    'tattoobackuprlt': ('back', 'back'), 'tattoobackuprrt': ('back', 'back'),
    'tattoohandrtlt': ('hands', 'larm'), 'tattoowristlt': ('lwrist', 'larm'),
    'tattooleguprltfrt': ('lleg', 'lleg'),
    # no tattoos: the make-up of a look, and one body armour
    'makeuplipstick': ('lipstick', 'head'), 'makeupeyeshadow': ('eyeshadow', 'head'), 'makeupeyeliner': ('eyeliner', 'head'),
    'makeupblush': ('blush', 'head'), 'makeupfacefull': ('facepaint', 'head'),
}
for _s, _o in SIDE.items():
    NAMES.update({'tattoohand' + _s: (_o + 'hand', _o + 'arm'), 'tattooarmsleeve' + _s: (_o + 'arm', _o + 'arm'),
                  'tattooarmshoulder' + _s: (_o + 'shoulder', _o + 'arm'), 'tattooarmupr' + _s: (_o + 'upperarm', _o + 'arm'),
                  'tattooarmlwr' + _s: (_o + 'forearm', _o + 'arm'), 'tattoolegupr' + _s: (_o + 'leg', _o + 'leg'),
                  'tattooleglwr' + _s: (_o + 'leg', _o + 'leg')})
# the places of every other piece, 2026-12-23 read from all 3,454 drawing records of our tables: the head, the hair, the clothes
WORDS = ('heads', 'eyes', 'hair', 'beard', 'brows', 'chops', 'lashes', 'fingernails', 'bodyuppers', 'bodylowers')
CLOTHES = ('shoes', 'tanktops', 'necklaces', 'shorts', 'watches', 'piercings', 'rings', 'shirts', 'pants', 'dress', 'tshirts', 'jackets', 'bracelets', 'shades')
PARTS = tuple(sorted({p for p, _ in NAMES.values()} - {'armour'}))         # (the armour is clothes: look_parts leaves it out)
_RX = re.compile(rb'"\$0xb53667be":\{"\$data":"0x([0-9a-f]{8})"\}')


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


BY_HASH = {'%08x' % joaat(n): n for n in NAMES}
_WORD = {'%08x' % joaat(n): n for n in (*WORDS, *CLOTHES, *NAMES)}


def hashed(kit):
    """The place as the record has it (8 hex digits), or ''."""
    m = _RX.search(CL.ALL_CACHE.get(kit) or b'')
    return m.group(1).decode() if m else ''


def place(kit):
    return BY_HASH.get(hashed(kit), '')


def part(kit):
    return NAMES.get(place(kit), ('', ''))[0]


def zone(kit):
    return NAMES.get(place(kit), ('', ''))[1]


def what(kit):
    w = place(kit)
    return next((v for k, v in (('tattoo', 'tattoo'), ('makeup', 'makeup'), ('armor', 'armour')) if w.startswith(k)), '')


def word(kit):
    return _WORD.get(hashed(kit), '')


def sort(kits):
    got = {what(k) for k in kits} - {''}
    return '' if not got else got.pop() if len(got) == 1 else 'mixed'

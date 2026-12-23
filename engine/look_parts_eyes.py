# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# Astra XO by JazzBuzz, GPL-3.0
"""2.2.0 (Trial) the iris colour of each eye part of look_parts (kind 'eyes'), for the small dot on its card: {eye kit: '#rrggbb' or None}.
Nothing is written into a save from this file.

How it was read (2026-12-22): each eye kit's drawing record names its drawing ($0x41acf8eb) and its picture (the Albedo of its base state,
npc_ids._albedo). Our 3D view (ui/stage3d.js) draws other people from whole looks hosted by Save Garage (npc/index.json); in a look's base
file the eyes are their own part, a material named after that drawing, with the eye picture as its colour map. Of each picture the median
colour of the iris ring (around the pupil) was taken, and every picture was looked at by eye. Lucia's looks there carry 12 different eye
pictures, one for each Albedo; Jason's looks there all carry ONE plain grey eye picture (the site's stand-in), so a Jason eye kit gets the
colour of the Lucia look whose eye kit names the very same Albedo (the same picture of the game), and None where no Lucia look has it. None:
no picture to read (both demons, Raina, Cal, Airplane Pilot)."""

EYE_COLOUR = {
    '56fa904d': '#61727c',   # Lucia Sam Billysgang: its own look
    '9342c964': '#634d33',   # Lucia Mandy: its own look
    'bca6960d': '#57422e',   # Lucia Roxy: its own look
    'e0c58c19': '#492b10',   # Lucia Ali: its own look
    '03464a78': '#7d6144',   # Lucia Brittney Billysgang: its own look
    'fd4988a1': '#634d33',   # Lucia Andy: its own look
    'd8e95667': '#5a6967',   # Lucia Vicki: its own look
    '13d3d1c8': '#3d2e1e',   # Lucia Andrea: its own look
    'c1d7c1c9': '#5b7062',   # Lucia Mam Matthews: its own look
    '58be41ae': '#5b635f',   # Lucia Valentina: its own look
    '11daaabb': '#4f351f',   # Lucia Deli Staff Ethnic: its own look
    '5ef19adc': None,        # Lucia Demon: no picture of its own in the 3D data
    'fc6a578e': None,        # Lucia Raina: no picture of its own in the 3D data
    '6bfab62b': '#575c56',   # Lucia Shirley Baker: its own look
    'c6d81bce': '#61727c',   # Jason Ian Billysgang: the same picture as Sam Billysgang's eyes
    'f8185625': '#57422e',   # Jason Billy: the same picture as Roxy's eyes
    '4489cea8': '#634d33',   # Jason Lord Demon: the same picture as Mandy's eyes
    '6ab468fc': '#7d6144',   # Jason Halifax: the same picture as Brittney Billysgang's eyes
    'b40b7730': '#492b10',   # Jason Dre’Quan: the same picture as Ali's eyes
    'bb60b18e': '#5a6967',   # Jason Chester: the same picture as Vicki's eyes
    '2e08fee1': '#5b635f',   # Jason Dr. Bill: the same picture as Valentina's eyes
    'ead1ed64': None,        # Jason Cal: no picture of its own in the 3D data
    'fab99d62': '#634d33',   # Jason Donnie: the same picture as Andy's eyes
    '3dd313ab': '#3d2e1e',   # Jason Raul: the same picture as Andrea's eyes
    'af58b808': None,        # Jason Airplane Pilot: no picture of its own in the 3D data
    '8441b308': None,        # Jason Demon Boss: no picture of its own in the 3D data
    '75cdc97b': '#5b7062',   # Jason Nate: the same picture as Mam Matthews's eyes
    '5301e25f': '#4f351f',   # Jason Sam the Bookie: the same picture as Deli Staff Ethnic's eyes
}

# for the 3D view (ui/stage3d.js, helper BODY): {eye kit: (a Lucia look id of npc/index.json whose base file draws that eye picture, the
# drawing number of its eye material, whose name starts with it)}. The same picture fits Jason's eye kit of the same Albedo.
EYE_3D = {
    '56fa904d': ('sam_billysgang', 'de2dca1bdbc6ac2d'),
    '9342c964': ('mandy', '7c7874c4c84d6015'),
    'bca6960d': ('nastydimez_roxyrashad', 'ff897ec7fdfa53d9'),
    'e0c58c19': ('ali', 'd9c655e5cfda9b0f'),
    '03464a78': ('brittney_billysgang', '8fb41976e1e9f02f'),
    'fd4988a1': ('andy', '3888c673c0216705'),
    'd8e95667': ('vicki', 'd7dd122a1c5336c9'),
    '13d3d1c8': ('andrea', '13f953d950874b1b'),
    'c1d7c1c9': ('mam_matthews', 'bb7ee8573b489e15'),
    '58be41ae': ('valentina', '327de7c5ae98f80e'),
    '11daaabb': ('ped_f6283db0', 'b4dacb4c2ee33a2f'),
    '6bfab62b': ('shirley_baker', '79a62b339c9cb19c'),
    'c6d81bce': ('sam_billysgang', 'de2dca1bdbc6ac2d'),
    'f8185625': ('nastydimez_roxyrashad', 'ff897ec7fdfa53d9'),
    '4489cea8': ('mandy', '7c7874c4c84d6015'),
    '6ab468fc': ('brittney_billysgang', '8fb41976e1e9f02f'),
    'b40b7730': ('ali', 'd9c655e5cfda9b0f'),
    'bb60b18e': ('vicki', 'd7dd122a1c5336c9'),
    '2e08fee1': ('valentina', '327de7c5ae98f80e'),
    'fab99d62': ('andy', '3888c673c0216705'),
    '3dd313ab': ('andrea', '13f953d950874b1b'),
    '75cdc97b': ('mam_matthews', 'bb7ee8573b489e15'),
    '5301e25f': ('ped_f6283db0', 'b4dacb4c2ee33a2f'),
}

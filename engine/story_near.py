# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-24 (Trial; the owner: "everything have to work ... same look"): 35 pieces of the shops that people and outfits of the big list wear are the story's own
(wear_now: story_garment; owned before their mission they can stop it), so nobody gets them from us. Without one of them somebody stood there without trousers, or in
Lucia's jacket. STAND names the closest piece that goes on in its place, chosen by hand from the pieces of the same kind: first the colour, then the cut.
{(character, item, state): (item, state)}; engine/allparts.py exact() reads it and tells the page that it is the closest one ('near')."""

STAND = {
    # Lucia
    ('lucia', '5071bd4a', '44e21c90'): ('c87c7d4c', '44e21c90'),   # Tactical Cargos (Muted Green): Baggy Cargos (Muted Green)
    ('lucia', '86094201', '44e21c90'): ('eb28698f', '44e21c90'),   # Long Sleeve Top (Black): Long Sleeve Crop Top (Black)
    ('lucia', '8126e940', '44e21c90'): ('678b6d9a', '44e21c90'),   # Short Cargo Shorts (Leafy Camo): hot pants 2
    ('lucia', '7ed8f429', '9ed83011'): ('2f617c6d', '9ed83011'),   # Baddie Cropped Hoodie: Key Lento Sunset Hoodie (both Light Gray Heather Melange)
    ('lucia', 'b49856c4', '44e21c90'): ('8b2803e4', '44e21c90'),   # Seersucker & Lace Strip Cami (Icy Blue): Satin & Lace Strip Cami (Coral)
    ('lucia', 'a0eac6b2', '44e21c90'): ('28bddd03', '44e21c90'),   # Ripped Stretch Skinny Jeans (Indigo): Nearly New Frayed Jeans (Medium Faded Indigo)
    ('lucia', 'ce38ac7f', '44e21c90'): ('e07ed10b', '44e21c90'),   # Cropped Denim Jacket (Dark Faded Black): the same (Two-Tone Indigo)
    ('lucia', '840f48ac', '44e21c90'): ('39293480', '44e21c90'),   # Cutoff Mini Skirt (Dark Faded Black): the same (Black Rhinestone)
    ('lucia', '6ab504ea', '44e21c90'): ('3d35a9e8', '44e21c90'),   # Drawstring Pants (Light Pink Ombre): the same (Sandstone)
    ('lucia', 'a1e59519', '44e21c90'): ('7c834a49', '44e21c90'),   # Sleeveless Mini Dress (Black-Gray Slanted Checkered): Side Stripe Mini Dress (Cinnamon)
    ('lucia', '0c6e1c09', '44e21c90'): ('e9fc5726', '44e21c90'),   # Peep Hole Halter Mini Dress (Magenta Satin): the same (Burgundy)
    ('lucia', '3421f55b', '44e21c90'): ('b614f943', '44e21c90'),   # Cargo Mini Skirt (Muted Green): the same (Black)
    ('lucia', '84807af7', '44e21c90'): ('f4591690', '44e21c90'),   # Backless Halterneck Top (Black): Halterneck Crop Top (Black)
    # Jason
    ('jason', 'c609ab01', '44e21c90'): ('913e416b', '44e21c90'),   # Classic Swim Shorts (Cinnamon Paisley Print): the same (Orange Gator Print)
    ('jason', '31747345', '44e21c90'): ('53d7380e', '44e21c90'),   # Regular Ringer Tank (White): the same (Off-White)
    ('jason', '91e0d92f', '44e21c90'): ('7c194572', '44e21c90'),   # Denim Utility Cutoffs (Medium Faded Indigo): Old Denim Cutoffs (Faded Light Indigo)
    ('jason', 'c019b5a0', '44e21c90'): ('7c194572', '44e21c90'),   # Denim Utility Cutoffs (Medium Bleach Wash): the same
    ('jason', 'd9dae922', '44e21c90'): ('aa5321e5', '44e21c90'),   # Denim Utility Cutoffs (Medium Faded Black): Old Denim Cutoffs (Medium Faded Black)
    ('jason', '4cde554c', '44e21c90'): ('91bd66d1', '44e21c90'),   # Carcer City Football Jersey (Taupe): Pre-Loved Topolski 15 Jersey (Black & Gray)
    ('jason', '87ddef72', '44e21c90'): ('26c92478', '44e21c90'),   # Mud Club Swim Shorts (Black): THIS/THAT Swim Shorts (Black Nylon)
    ('jason', '70bbc12e', '44e21c90'): ('913e416b', '44e21c90'),   # Mud Club Swim Shorts (Bright Orange): Classic Swim Shorts (Orange Gator Print)
    ('jason', '635f2675', '44e21c90'): ('59cc8dd2', '44e21c90'),   # Eris Swim Shorts (Steel Gray): Mid Thigh Swim Shorts (Blue Ombre)
    ('jason', '6ec63d37', '44e21c90'): ('a5eaa271', '44e21c90'),   # Mid Thigh Swim Shorts (White US Flag): THIS/THAT Swim Shorts (White Nylon)
    ('jason', '2be6afc3', '44e21c90'): ('bc66cfb1', '44e21c90'),   # Mid Thigh Swim Shorts (Navy Floral): the same (Blue Floral Line)
    ('jason', 'f3922468', '44e21c90'): ('26c92478', '44e21c90'),   # Santo Capra Swim Shorts (Black & Gold Tiger Print): THIS/THAT Swim Shorts (Black Nylon)
    ('jason', '2c4957b3', '9ed83011'): ('9e44bbc8', '9ed83011'),   # Pullover Hoodie (Light Gray Heather Melange): MID Logo Pullover Hoodie (Gray Hunting Camo)
    ('jason', '2c4957b3', 'a03cdd16'): ('9e44bbc8', 'a03cdd16'),
    ('jason', '3b8e026d', 'd0e9dcbf'): ('ae266ad3', 'd0e9dcbf'),   # Cuban Shirt (Satin Nola Speedboat Print): Rib Knit Buttoned Shirt (Warm Taupe), worn the same way
    ('jason', '3b8e026d', 'f656c40f'): ('ae266ad3', 'f656c40f'),
    ('jason', '3b8e026d', '2b21d9eb'): ('ae266ad3', 'f656c40f'),
    ('jason', '3b8e026d', 'c13d5833'): ('ae266ad3', 'f656c40f'),
    ('jason', '3b8e026d', '28884e99'): ('ae266ad3', 'd0e9dcbf'),
    # pieces with a record of their own that a save without them refuses all the same (story, hides the outfit, not shown)
    ('jason', '00663c84', '44e21c90'): ('5aa59e75', '44e21c90'),   # Plain Sports Socks (Black): the same socks, black, as street people wear them
    ('jason', '6a4fcd11', '44e21c90'): ('0ed29618', '44e21c90'),   # Cutout Thick Strap Sandals (Beige Suede): the same (Gray Suede)
    ('jason', '408405aa', '44e21c90'): ('6515cecd', '44e21c90'),   # Animal suit (Mascot costume, orange): the same (pink)
    ('jason', '7fe398da', '44e21c90'): ('5e478c3c', '44e21c90'),   # Tail (Mascot costume, colour 7): the same in its first colour
    ('lucia', 'aa9decef', '44e21c90'): ('087faa9f', '44e21c90'),   # Body Armor (Black), the gun shop's: SWAT vest (black)
}

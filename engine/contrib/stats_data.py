# Names and numbers from GTA-VI-Editor-for-DEVS by Whiteshark (https://github.com/whiteshark-1975/GTA-VI-Editor-for-DEVS),
# GPL-3.0. Put together for Astra XO on 2026-12-23 from their tables (docs/Astra-Index.md, save-library/sections, app/): only
# the names, map keys and example times below, no code of theirs. Astra XO checked every name against its own hash (joaat).
"""What Whiteshark found out about the races, drone routes, stunts and base jumps in a GTA VI story save, as plain tables.
engine/stats_page.py (the Stats tab) reads them.

  TRIALS      the 13 race challenges: (stat key, name, 'time' or 'score', example, key of the map's copy of the best)
              The game keeps the best time or score twice: in the stats and as an int in ScriptContentPersistent, which
              the map reads. Their find; Astra XO's complete_more.py had found the medal that sits right after it.
  RACES       the 41 races: (stat key, series, short code). The game files name a race only by such a code.
  BASE_JUMPS  the 25 base jumps: (stat key, place, par time in ms)
  JUMP_PLACES the 130 stunt jumps: stat key -> place
  KNIFE       the 40 knife flights among the 242 flights completiondata.BRIDGES_AND_KNIFE_FLIGHTS lists
  DRONES      the 14 drone time trial places: (owner name, place, example times of routes A, B and C in ms)

The examples are runs a player really could have (some are real runs, some made up); they are not the game's targets."""

TRIALS = (
    (0x5f1c728d, 'Mud Club Oval', 'time', 18000, 0xa3ca2e98),               # mudclubmudovalambienttimetrial
    (0x9caae678, 'Mud Club Dirt Track', 'time', 62643, 0xaad39990),         # mudclubmxambienttimetrial
    (0xdb9cc39d, 'Mud Club Hill Climb', 'time', 25000, 0xfbf1d0c7),         # mudclubhillclimb
    (0x51fbd5e3, 'Mud Club Swamp Run', 'time', 28000, 0x588d7b11),          # mudclubswamprun
    (0x90bfb16a, 'Mud Club Drag Strip', 'time', 8500, 0x20d51907),          # mudclubdragstrip
    (0x1dcf1743, 'Mud Club Air Time', 'score', 120, 0x889230e4),            # mudclubairtime
    (0x751cc590, 'Boone Speedway', 'time', 20600, 0x6366ba65),              # hamletambienttimetrial
    (0x83bc934e, 'Ambrosia Raceway', 'time', 14600, 0xa12fb8e9),            # ambrosiaambienttimetrial
    (0xf1ce4060, 'Gellhorn Raceway', 'time', 192400, 0x3740a1c1),           # gellhornracewayambienttimetrial
    (0xac802adf, 'Gellhorn Dragway', 'time', 10700, 0x88bf5d7b),            # gellhornracewaydragstrip
    (0xe656ded1, 'Mount Kalaga Cycling', 'time', 63900, 0x64b79a65),        # mountkalagadownhillmtb
    (0x4f1f599e, 'Hamlet BMX', 'score', 1500, 0xc3de0511),                  # hamletbackyardbmx
    (0x5d16f293, 'Waning Sands MX', 'score', 3935, 0x0cd2f333),             # waningsandsmx
)

# series: vc = Hit 'n' Run VC, mud = Thrillbilly Mud Club, gellhorn, boone, ambrosia, lc = Animal Crackers
RACES = (
    (0xba1e9b50, 'vc', 'VC-A'), (0xc84cb7ac, 'vc', 'VC-B'), (0x1cd960c4, 'vc', 'VC-D'), (0x45ed32eb, 'vc', 'VC-G'),
    (0x62fc6d09, 'vc', 'VC-H'), (0x3cb1207f, 'vc', 'VC-I'), (0x35dfe3cc, 'vc', 'VB-C'), (0xd88ca927, 'vc', 'VB-E'),
    (0xc85c8052, 'vc', 'MEET'),
    (0x138ed13e, 'mud', 'MO-A'), (0xe9bf7da0, 'mud', 'MO-B'), (0x3bc1fa0e, 'mud', 'MX-A'), (0xff7f818a, 'mud', 'MX-B'),
    (0x3998e6ec, 'mud', 'MX-BB'), (0x1545ad16, 'mud', 'MX-C'), (0x933828f9, 'mud', 'MX-D'), (0x7a88f79b, 'mud', 'MX-E'),
    (0x4849131c, 'mud', 'MX-F'),
    (0xe2b74c00, 'gellhorn', 'GR-A'), (0xcd8a21a6, 'gellhorn', 'GR-B'), (0xbf54853b, 'gellhorn', 'GR-C'),
    (0x40500734, 'gellhorn', 'GR-D'), (0xb9dffa52, 'gellhorn', 'GR-E'), (0xaad55c3d, 'gellhorn', 'GR-F'),
    (0x968b33a9, 'gellhorn', 'GR-G'), (0x39ef7a77, 'gellhorn', 'GR-H'), (0x2c40df1a, 'gellhorn', 'GR-I'),
    (0x1759b54c, 'gellhorn', 'GR-J'), (0x8a528867, 'gellhorn', 'GR-RC'),
    (0xf600aec8, 'boone', 'HS-A'), (0xbc6ebba5, 'boone', 'HS-B'),
    (0xecd5c9f9, 'ambrosia', 'OVAL'), (0xfc237a04, 'ambrosia', 'LAST'),
    (0x959544ac, 'lc', 'RC-A'), (0x520f3da1, 'lc', 'RC-C'), (0xa9710164, 'lc', 'KC-F'), (0xdc4de70d, 'lc', 'KC-J'),
    (0x063f3aef, 'lc', 'KC-K'), (0x3a97b294, 'lc', 'LC-F'), (0xf2f6f630, 'lc', 'LC-CS'), (0x2df90ee6, 'lc', 'LC-OR3'),
)

BASE_JUMPS = (
    (0x74ca74bc, 'Vice Civic Center', 42000), (0xa5b8dcbf, 'Valdemar on the River', 32000),
    (0x33660bdf, 'Arcadia Towers South', 34000), (0x5fbc2528, 'Maven Residences', 41000),
    (0xf8008cf3, 'Arcadia Towers East', 37000), (0xfec8e89f, 'Archipelago Apartments North', 42000),
    (0xcd240fa5, 'Heath Bank', 42000), (0x9edfcc01, 'One Stracathro Tower', 36000), (0x4b1f92f9, 'The Sumerian', 36000),
    (0xc68b69bd, 'Rico Huxley Hotels', 37000), (0xed5a8256, 'Piker Financial Center', 56000),
    (0x82a9d80c, 'Tequesta Tides Hotel & Spa West', 47000), (0x00d37f7e, 'Fenestra Plaza', 41000),
    (0x9fcfcdb7, 'Tequesta Tides Hotel & Spa North', 44000), (0xc3e3f933, 'Tequesta Tides Hotel & Spa South', 45000),
    (0x787ad1e0, 'Sahara Tower', 34000), (0x678823fa, 'Eternity Apartments', 40000),
    (0x83b4e4c6, 'The Borough Condominiums', 30000), (0xd2cade3c, 'Bluegrass Antenna Mast', 70000),
    (0xf5f2dfe7, 'High Life Hotel', 41000), (0xf07b85e8, 'La Villette', 35000), (0x2e659782, 'Crimson Palms', 46000),
    (0x6529959d, 'Providence Canyon Antenna Mast', 59000), (0x80bedf2f, 'Mount Kalaga', 67000),
    (0x9dd99902, 'Kalaga Outcrop', 33000),
)

JUMP_PLACES = {
    0x3f8f1b57: '7777 Ocean Beach Parking', 0xbe559d13: 'Abandoned Radio Station', 0xb0196546: 'Anderson Murphy Construction',
    0x9d4d1a7f: 'Apollo Aggregates Quarry', 0x8ed57340: 'Apollo Aggregates South', 0x3c75f6cc: 'Axiom House',
    0x7467d053: 'Banner Hotel & Spa Parking', 0xd4124e89: 'Blackwell Sandrock', 0xb85fd62e: 'Bonanza Harbor',
    0xd5cf9d99: 'Cargo Road Construction', 0x88330501: 'County Route 62 Roadworks', 0xef6c7c1e: 'Cruda Y Asi',
    0xa5aef8d8: 'DTH Depot Parking', 0xb60120ef: 'Dalton Island Sculpture Park', 0x78dd4c11: 'Dock Coal Company Freeway',
    0x75b418f5: 'Dolly and Darrel Zimmermann Parking', 0xee50908e: 'Downtown MVP Park', 0x9040ae2e: 'Draper Island',
    0xb3b0bab3: 'Gator Plaza Parking', 0xc4faeec7: 'Gellhorn Campsite', 0x4d933cb0: 'Gellhorn Drive-In Theatre',
    0x4a80ce4d: 'Gellhorn Hilltop', 0x539f8131: 'Gellhorn International Raceway', 0x41ed8b56: 'Gellhorn Pylons',
    0x5e763118: 'Gellhorn Roadworks East', 0x13c25f39: 'Gellhorn Roadworks West', 0xd6b6df87: 'Go Postal',
    0x58a4c853: 'Goliath Global Quarry Conveyor', 0xd935cb32: 'Goliath Global Quarry Heap',
    0x55d2c2b4: 'Goliath Global Quarry Lakeside', 0x6d387e11: 'Goliath Global Quarry Railroad',
    0x92ec799f: 'Goliath Global Quarry Storage', 0x32417154: 'Grayson Rail Tunnel', 0x752a6268: 'Hamlet Backyard',
    0x8e053b2a: 'Harrison Harbor Parking', 0x5e98869c: 'Hoopla Construction', 0x657ebfd1: 'Howe Dairy',
    0xcf5fc9c5: 'Interstate 404', 0x559c7f38: 'Interstate 97 East', 0x4b79e561: 'Interstate 97 West',
    0x105e920c: 'Kalaga Pond', 0x16e21f8c: 'Kalaga Ramp', 0x25e2d344: 'Kalaga Ridge', 0x3504d25d: 'Kalaga River',
    0x958ea035: 'Kalaga Roadside', 0x9c63a76d: 'Kelly River', 0x4166c660: 'Key Lento Bridge East',
    0xba78a15f: 'Key Lento Bridge West', 0x5b7a79e4: 'La Perle Parking Lot', 0xa17a84c9: 'Lake Bonner Construction East',
    0x46f27850: 'Lake Bonner Construction West', 0xf9f87031: 'Lake Leonida Lock East', 0x7f0ba314: 'Lake Leonida Lock Northwest',
    0x7118f4a5: 'Lake Leonida Lock South', 0xd1f3fab5: 'Lake Leonida Lock Southwest', 0x691b8672: 'Lake Leonida Lock West',
    0x3f2ba53a: 'Leone Street', 0xbf96c584: 'Longneck Trail', 0x377e2232: 'Macalister Gold Mine', 0x08c932bb: 'Manifest Canyon',
    0x30f0e1b9: 'Manifest Canyon Trail East', 0x7c7d34c6: 'Manifest Canyon Trail West', 0x593d7116: "Mariner's Highway",
    0xa91d7c20: 'Mastodon U.S.A', 0xccac12a8: 'Mile Zero Air Station South', 0x60b335d5: 'Mile Zero Air Station Southeast',
    0xdcc2b4ef: 'Millport Harbor', 0x373d542f: 'Moreau Broken Bridge', 0x54aa62be: 'Moreau Coal Mound',
    0x0c502675: 'Mount Kalaga Lookout Point', 0xe98e410c: 'Mount Kalaga Visitor Center', 0xa1d16713: 'Mud Club Pond',
    0x7d8b886b: 'Nehrling River', 0xd093870d: 'Nolan Center Parking', 0xadfa3106: 'North Kelly County Ledge',
    0xd4f5105d: 'North Kelly County Railroad', 0x01a33da4: 'North Moreau Broken Bridge',
    0x79bbbacb: 'Ocean Beach MVP Park North', 0x0e21e0eb: 'Ocean Beach MVP Park South', 0xbe61ac82: 'Ocean Beach Marina',
    0xb5435cae: 'Ocean Beach Plus Parking', 0x62850abd: 'Ocean Sound Road', 0x1fcc27aa: 'Opulence Construction',
    0x011ee08f: 'Peacock Estate', 0x59595ae4: 'Peregrine Bay Coastal', 0x0c900c07: 'Port Gellhorn Center of Praise & Purpose',
    0xe24ba0d2: 'Port Vice City Plus Parking', 0x44dd4183: 'Prairie Court', 0xebc5ec72: 'Richard Barebone Overpass North',
    0xbd923a5b: 'Richard Barebone Overpass South', 0xb31668b1: 'SW 4th Avenue Construction', 0x7e56e367: 'Saltrock Bridge East',
    0xdc573b3e: 'Saltrock Bridge West', 0xb7a66c81: 'Saputka River', 0x976ea50d: 'Schlott Construction Key Lento',
    0x52eb6f34: 'Schlott Construction West Vice-Dale County', 0x5a422dd7: 'Shoreline Park Amphitheater',
    0x601d27c0: 'Sixth & Harper Parking', 0xf97f47ca: 'Skorpen Brothers Recycling', 0x1b88834a: 'South Ambrosia Broken Bridge',
    0x2fbc25bc: 'South Ambrosia Water Treatment', 0x2ff538ab: 'Southpoint Airfield', 0x48c74474: 'Starlet Motel Construction',
    0xab20f637: 'Tequesta MVP Park', 0x85d18b51: 'Tequesta Park In', 0xe2244e3d: 'The Free State of Henry Perculay',
    0x96ceebce: 'The Hog House', 0x17ceb165: 'Thundergolf', 0xe16e9528: 'US Route 628', 0xb626d016: 'US Route 82 Construction',
    0xd14b81ab: 'VCIA Concourse', 0xb0b9812d: 'VCIA Gator Parking', 0x6290d1bc: 'VCIA North Central Gate',
    0x9091783d: 'VCIA Storage Facility', 0xaec7c278: 'Valdemar on the River Parking North',
    0x125302be: 'Valdemar on the River Parking South', 0xd1f68892: 'Vice Beach Park In',
    0x18823e2f: 'Vice Beach Police Headquarters', 0xd9864cce: 'Vice City Parking Department Downtown',
    0x944b917c: 'Vice City Parking Department Ocean Beach', 0xfa0ede68: 'Vice City Parking Department Salton',
    0xc670813c: 'Vice City Parking Department Tequesta', 0xdf13d6ac: 'Vice-Dale Police Parking',
    0xc66fc8a4: 'Waste Transfer Services Lake', 0xc6db2963: 'Waste Transfer Services North',
    0xfa94d6c5: 'Waste Transfer Services Pond', 0xcb262fb4: 'Waste Transfer Services South', 0x788cb89d: 'West Kalaga Logging',
    0x24f5ae57: 'West Vice-Dale County Broken Bridge', 0xd192446b: 'West Vice-Dale County Landfill',
}

KNIFE = frozenset((
    0x00f581fb, 0x0344bfeb, 0x0357a8e5, 0x08d436c0, 0x0a47b971, 0x2665216d, 0x2bd33b2f, 0x39221922, 0x41e70b9b, 0x4b9c7fd5,
    0x4f1173e1, 0x5116b582, 0x551d3097, 0x59d4ddb1, 0x5f9821b1, 0x69cfd0d0, 0x7320d769, 0x7495d600, 0x7ac3dff0, 0x7aef4d19,
    0x7b0242d6, 0x7bdc57ca, 0x7e808a37, 0x81e91db5, 0x82ba768a, 0x83f4ec0b, 0x8d977ebb, 0x973cc978, 0xa90176a3, 0xaefb8ba2,
    0xb0bf6723, 0xb4636c65, 0xbce8b8d8, 0xbec111cb, 0xcd300831, 0xcd74a2d4, 0xd70a17ed, 0xe7b926b1, 0xfccf9242, 0xfe2bd295,
))

DRONES = (
    ('ambrosia', 'Ambrosia', (113721, 117647, 107427)), ('balsero', 'Balsero', (86000, 85289, 65375)),
    ('buckskinswamp', 'Buckskin Swamp', (50794, 62632, 88071)), ('capri', 'Capri', (99922, 68025, 75945)),
    ('daltonisland', 'Dalton Island', (107551, 73509, 99189)), ('downtown', 'Downtown', (94209, 86479, 73976)),
    ('draperisland', 'Draper Island', (106835, 44267, 109578)), ('hamlet', 'Hamlet', (55031, 82465, 112427)),
    ('millport', 'Millport', (88354, 123579, 63567)), ('moreausawmill', 'Moreau Sawmill', (59468, 69196, 54890)),
    ('portgellhorn', 'Port Gellhorn', (59952, 69432, 96708)), ('vicebeach', 'Vice Beach', (88171, 46990, 79142)),
    ('waningsands', 'Waning Sands', (96898, 115065, 107063)), ('watsonbay', 'Watson Bay', (84807, 59170, 53395)),
)

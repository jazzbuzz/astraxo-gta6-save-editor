# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Mock data for the 0.4.0 catalog page prototype (ui-040), made from engine\\neon, and the few pictures it shows.

  python engine/page040_mock.py

Writes only inside ui-040: mock-040.json (the data), mock-040.js (the same data for a page opened as a local file, where
fetch() of a file is blocked), pic\\v\\<stem>.webp and pic\\w\\<stem>.webp (byte-for-byte copies, never resized) and
pic\\CREDITS.txt (the credit rows of exactly those pictures). Reads engine\\neon\\*.json, engine\\neon\\pictures,
engine\\unlocks.json (through money.unlocks()) and, for the phone scenes only, the save copies in testdata\\page (read,
never written, through engine\\neon_vehicles.phone_state). Nothing is fetched, money.py is not changed (only its
read-only helpers unlocks, joaat and _weapon_catalog are called). Not part of the build.

The shapes are the draft plan's data_contract (synthesize.json), with the fields the other 0.4.0 topics' modules add:
- vehicles: /api/catalog kind 'vehicles': phone {rows, cars, pending, orphans, limit, rule, room, why, itemsNow,
  itemsMax, itemsTested, itemsOver, street, placement, placementTrial} exactly as engine\\neon_vehicles.phone_state gives
  it, items [{id, name, maker, cls, clsData, group, pic (file stem or None), credit, trial, owned, garage}]. Plus
  phoneScenes: the phone object of real saves under the user build's and the owner build's rules (test_page040 derives
  each one again from the copies in testdata\\page) and a few MADE UP ones (a real one with named fields changed).
- weapons: one /api/catalog kind 'weapons' answer per character: items [{id, name, variant, kind, kindData, pic,
  credit, owned, gun, kit, kitOk, parts, finishes [{id, name, owned, worn, trial}]}].
- outfits: one /api/catalog kind 'outfits' answer per character: {room, active, preferred, main, outfitwear, items
  [{i, name, detail, pieces, bodySet, have, trial}]}.
- clothing: /api/wardrobe_list per character, folded into rows of one (group, name): every piece is keyed by its
  wardrobe_list index i (unlocks.json wardrobe order, then the garments.json garments unlocks.json lacks, as
  engine\\neon_outfits.garment_catalog lists them), with its item hash and its trial flag. Indexes below first[who]
  are today's 'wardrobe' picks (money._add_wardrobe takes unlocks.json indexes); from first[who] on they are the
  outfits topic's 'garments' picks.

MOCK, not data (each marked where it is set): the default phone numbers, every owned / have / worn flag, kitOk false
on one owned gun, the free saved-outfit slots and which outfit is worn, and one car (buffalo) sent with its picture
but without its credit, to show that the page then draws no picture.

Ideas taken from Neon Tide 0.5.18 (GPL-3.0-or-later), neon-save-editor\\src, for NOTICE.md (no code copied):
- ui.rs CATALOG_GROUPS and fn catalog: kinds of vehicle as chips; search over name, id and class; sorted by name without
  its leading non-letters; OWNED / TRIAL / AIRCRAFT / SHARED badges, no trial badge on an owned car; the trial rule
  "special build, or builds::find(hash) is not sure"; 'Room for N more.' / 'The vehicle list is full.'
- ui.rs fn weapon_catalog: a weapon is a TRIAL when its stock kit was not seen in a save the game wrote (STOCK .4).
- ui.rs fn weapon_picture: the picture's source in a small label on the picture. Neon Tide leaves it off thumbnails;
  we show it on every picture, as CREDITS.txt promises.
- save.rs VEHICLE_LIMIT (40) and garage_room; save.rs owns_model (one of each model).
- save.rs catalog_kit / weapons.rs: a mod replaces the stock part of its slot; a finish is a named kit; paid-edition
  finishes are not offered.
- closet.rs and wardrobe_ui.rs '+ Outfit': a saved outfit goes into a free outfit slot.
"""
import hashlib, json, re, shutil, sys
from collections import Counter, OrderedDict
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
NEON = ENGINE / 'neon'
UI040 = ENGINE.parent / 'ui-040'
sys.path.insert(0, str(ENGINE))
import money     # noqa: E402  (read-only helpers only: unlocks(), joaat(), _weapon_catalog())

MASK = 0xffffffff
WHO = ('Lucia', 'Jason')

# The cars the prototype shows: one or more of every class Neon Tide can build, both picture sources, every trial
# reason, an owned car and the one buildable car without a picture (pulsebike); buffalo is the MOCK defect below. Each is
# one the engine offers (neon_vehicles.catalog). The zorrusso stands in for a shared car: this list was made before
# 0.4.0-police offered the tempesta and the 2 police versions, and it leaves them out.
VEHICLES = ('akane', 'avarus', 'alvinov1', 'pulsebike', 'buccaneer', 'chino', 'montagne_police', 'riot', 'ambulance',
            'cheetah2', 'coquette2', 'zorrusso', 'thrax', 'emerus', 'italirsx', 'toros', 'baller8', 'dodo', 'polmav',
            'banshee', 'carbonizzare', 'sugoi', 'stanierg2', 'impaler5', 'outlaw', 'bison3800', 'speedo', 'bmx', 'rhino',
            'trotter', '216cstreamer', 'buffalo')
OWNED_VEHICLES = {'emerus'}        # MOCK: in this save already (it keeps its 'shared' trial flag, as the engine sends it)
MOCK_NO_CREDIT = 'buffalo'         # MOCK defect: its picture stem is sent without a credit; the page must draw no picture
ITEMS_MAX = 5832                   # the plan's itemsMax: the most Items a game-written save is seen loading (Lucia, donor)
SAVES = ENGINE.parent / 'testdata' / 'page'
# MOCK: the default phone list (35 rows, 1 of them pending, counted as rows, as the user build does): room 5. The same
# fields as engine\\neon_vehicles.phone_state gives.
PHONE = OrderedDict(rows=35, cars=34, pending=1, orphans=0, limit=40, rule='rows', room=5, why=None, itemsNow=5786,
                    itemsMax=ITEMS_MAX, itemsTested=ITEMS_MAX, itemsOver=False, street=True, placement='personal',
                    placementTrial=False)
# The phone list of real saves: engine\\neon_vehicles.phone_state(save, rule, items_max, allow_trials) on the copies in
# testdata\\page, as the user build (rows, items_max 5832, no trials) or the owner build (cars, no items_max, trials) asks
# for it. A MADE UP scene is a real one with the fields given changed, still following the engine's room rule.
PHONE_SCENES = (
    ('donor', 'save01.dat', 'rows', ITEMS_MAX, False, "user build, the owner's donor memory.dat: Lucia's Items already at the most seen loading", None),
    ('donorOwner', 'save01.dat', 'cars', None, True, 'owner build, the same save: no Items ceiling, a warning instead', None),
    ('sarc5', 'save02.dat', 'rows', ITEMS_MAX, False, "user build, the owner's SARC0005: 20 rows, 1 of them pending", None),
    ('memoryRows', 'save03.dat', 'rows', ITEMS_MAX, False, "user build, the owner's memory.dat: 40 rows, 21 of them pending", None),
    ('memoryCars', 'save03.dat', 'cars', None, True, 'owner build, the same save: 19 cars', None),
    ('over41', 'save04.dat', 'rows', ITEMS_MAX, False, "user build, the owner's SARC0004: 41 rows, more than the 40", None),
    ('over41Cars', 'save04.dat', 'cars', None, True, 'owner build, the same save: 19 cars; new vehicles go under the unnamed pool (a trial)', None),
    ('pool', 'save06.dat', 'rows', ITEMS_MAX, False, "user build, the owner's baseline save: its street car is in the unnamed pool, not tested yet", None),
    ('noStreet', 'save05.dat', 'rows', ITEMS_MAX, False, 'user build, an early autosave with no vehicle out of a garage', None),
    ('itemsNear', 'save02.dat', 'rows', ITEMS_MAX, False, 'MADE UP: SARC0005 with 3 Items left below the most seen loading',
     {'itemsNow': 5829, 'room': 3}),
    ('layout', 'save02.dat', 'rows', ITEMS_MAX, False, 'MADE UP: a vehicle table not laid out the way the editor knows',
     {'why': 'layout', 'room': 0, 'itemsOver': False}),
    ('catalog', 'save02.dat', 'rows', ITEMS_MAX, False, "MADE UP: the editor's vehicle list (engine/neon/vehicles.json) is missing",
     {'why': 'catalog', 'room': 0}),
    ('roomCut', 'save02.dat', 'rows', ITEMS_MAX, False, 'MADE UP: the engine gives less room than the list and the Items leave, '
     'for a reason it does not name', {'room': 2}),
    ('unknownWhy', 'save02.dat', 'rows', ITEMS_MAX, False, 'MADE UP: a why this page does not know yet', {'why': 'future_reason', 'room': 0}),
)


def phone_scenes():
    """{name: {save, rule, itemsMax, trials, note, phone}}: each phone object exactly as neon_vehicles.phone_state gives it
    for that save copy (a MADE UP one with its listed changes)."""
    import neon_vehicles
    out = OrderedDict()
    for name, save, rule, items_max, trials, note, change in PHONE_SCENES:
        ph = OrderedDict(neon_vehicles.phone_state((SAVES / save).read_bytes(), rule, items_max, trials))
        ph.update(change or {})
        out[name] = OrderedDict(save=save, rule=rule, itemsMax=items_max, trials=trials, note=note, phone=ph)
    return out


# Weapons: 6 with a GTABase picture, 3 without; same name twice (Golf Club); one nothing can add (the melee golf club).
WEAPONS = ('autorifle_assault_default', 'autorifle_carbine_default', 'pistol_tactical_default', 'sniper_hunter_default',
           'thrown_grenade_default', 'melee_bat_default', 'melee_golfclub_default', 'melee_machete_default',
           'sports_golf_putter_default')
OWNED_WEAPONS = ({'pistol_tactical_default', 'melee_machete_default'},      # MOCK: Lucia
                 {'autorifle_assault_default', 'melee_bat_default'})        # MOCK: Jason
KIT_BAD = ({'pistol_tactical_default'}, set())       # MOCK: an owned gun whose kit is not laid out as the game writes it
# MOCK: finishes the character already has on an owned gun, by position in the gun's finish list: 'worn' = in use
OWNED_FINISHES = ({}, {'autorifle_assault_default': {1: 'worn', 3: 'owned'}})
WEAPON_CREDIT = '(c) GTABase.com'  # the label pictures\weapons\CREDITS.txt promises on every weapon picture

OUTFIT_ROOM = (3, 1)              # MOCK: free safe saved-outfit slots (the plan's count for the owner's memory.dat)
OUTFIT_HAVE = ({6}, set())        # MOCK: preset 6 (Lucia's Beach) is in one of her safe slots already
MAIN_SLOT = '9d26590d'            # the main outfit slot (neon_outfits.MAIN_SLOT)
OUTFIT_WORN = (None, '13cbed55')  # MOCK: Jason wears what an editor put in safe slot 13cbed55, so outfitwear = 1

# The Neon Tide garments that unlocks.json lacks but a game-written save on this PC holds (neon_outfits.SEEN_EXTRAS,
# outfits topic survey of 149 saves): the other extras were never seen in a save, so they are trials.
SEEN_EXTRAS = frozenset((0x37327447, 0x1bf9d808, 0x33b8ad09, 0x7beb37b4, 0x48f189d4))

# Neon Tide class -> the page's chip key (draft plan vehClass; the same map as neon_vehicles.CLASS_MAP). Emergency and
# Police share one chip; the four work classes share one; anything new falls into 'other'.
CLASS_KEY = {'Super': 'super', 'Sports': 'sports', 'Sports classic': 'sportsclassic', 'Muscle': 'muscle', 'Coupe': 'coupe',
             'Sedan': 'sedan', 'Compact': 'compact', 'SUV': 'suv', 'Off-road': 'offroad', 'Pickup': 'pickup', 'Van': 'van',
             'Motorcycle': 'motorcycle', 'Bicycle': 'bicycle', 'Plane': 'plane', 'Helicopter': 'helicopter', 'Boat': 'boat',
             'Emergency': 'emergency', 'Police': 'emergency', 'Military': 'military', 'Industrial': 'work',
             'Utility': 'work', 'Commercial': 'work', 'Service': 'work'}
# Neon Tide weapon kind (weapons.rs kind()) -> the page's chip key (draft plan gunKind).
KIND_KEY = {'Pistol': 'pistol', 'Revolver': 'revolver', 'SMG': 'smg', 'Assault rifle': 'assault',
            'Tactical rifle': 'tactical', 'Sporting rifle': 'sporting', 'Shotgun': 'shotgun', 'Sniper rifle': 'sniper',
            'Machine gun': 'mg', 'Launcher': 'launcher', 'Thrown': 'thrown', 'Melee': 'melee', 'Tool': 'tool',
            'Sports': 'sports'}
# Neon Tide garment group (garments.json groups) -> the page's chip key (draft plan wardGroup); 'other' for a slot that
# is in no group.
GROUP_KEY = {'Headwear': 'headwear', 'Glasses': 'glasses', 'Headphones': 'headphones', 'One-pieces': 'onepiece',
             'Tops': 'tops', 'Outerwear': 'outerwear', 'Bottoms': 'bottoms', 'Socks': 'socks', 'Shoes': 'shoes',
             'Underwear': 'underwear', 'Jewellery': 'jewellery', 'Gloves': 'gloves', 'Armour': 'armour'}


def hex8(n):
    return '%08x' % (n & MASK)


def load(name):
    return json.loads((NEON / name).read_text(encoding='utf-8'))


def is_webp(path):
    head = path.read_bytes()[:12]
    return head[:4] == b'RIFF' and head[8:12] == b'WEBP'


def stem(path):
    return Path(path).stem if path else None


def trial_of(model, tested=()):
    """Why a car is a trial, or None, whether or not the save owns it (neon_vehicles.catalog sends it for owned cars too;
    the page shows no badge on an owned car). Neon Tide's rule (ui.rs fn catalog): the build is not 'sure'; the badge
    says AIRCRAFT or SHARED when that is why. The owner also wants police cars marked until tested (neon-tide-port.md),
    so a police build is a trial here even when its source calls it sure (montagne_police): neon_vehicles.trial_flags.
    A model the owner has tested in the game (engine\\tested.json) carries no badge."""
    b = model.get('build') or {}
    if model['id'] in tested:
        return None
    if b.get('air'):
        return 'aircraft'
    if model.get('police_built') or model.get('class') == 'Police':
        return 'police'
    if b.get('donor'):
        return 'shared'
    if not b.get('sure'):
        return 'untried'
    return None


def garage_index():
    """{build item: index in the Garage copies catalog (unlocks.json 'cars')}, as neon_vehicles._garage_index makes it."""
    out = {}
    for k, c in enumerate(money.unlocks().get('cars') or []):
        out.setdefault(c.get('item') or money.joaat('vehiclespec_%s_base_spec_item' % c.get('model', '')), k)
    return out


def vehicle_item(model, owned=False, tested=(), garage=None):
    """One phone-list card. pic: the picture's file stem, only when its credit label is known (no credit, no picture);
    the MOCK defect car keeps its stem without the credit."""
    pic, credit = stem(model.get('picture')), model.get('picture_credit')
    if model['id'] == MOCK_NO_CREDIT:
        credit = None
    elif not credit:
        pic = None
    if not pic:
        credit = None
    g = (garage or {})
    build = model.get('build') or {}
    gar = g.get(build.get('item'), g.get(money.joaat('vehiclespec_%s_base_spec_item' % model['id'])))
    return OrderedDict(id=model['id'], name=model['name'], maker=model.get('maker'), cls=CLASS_KEY.get(model['class'], 'other'),
                       clsData=model['class'], group=model['group'], pic=pic, credit=credit,
                       trial=trial_of(model, tested), owned=bool(owned), garage=gar)


def variants(weapons):
    """Text that tells same-name weapons of the same kind apart (Claw Hammer x3, Shovel x2...): the end of the id after
    the part they share, cut at an underscore. Same-name weapons of different kinds (Golf Club: Melee, Sports) are
    already told apart by their kind, so they get none."""
    out, by = {}, {}
    for w in weapons:
        by.setdefault((w['name'], w['kind']), []).append(w['id'][len('weaponspec_'):])
    for ids in by.values():
        if len(ids) < 2:
            continue
        common = ids[0]
        for i in ids[1:]:
            while not i.startswith(common):
                common = common[:-1]
        cut = common.rfind('_') + 1
        for i in ids:
            tail = i[cut:].replace('_', ' ').strip() or i
            out[i] = 'standard' if tail == 'default' else tail
    return out


def parts_of(w):
    """Part slots a weapon can change: the stock part of the slot (None when the stock kit has no part there) and the
    other parts Neon Tide knows for it. A part not seen on this weapon in a game-written save is a trial. Two parts with
    the same name in one slot (KZ-59 Magazine 'Long') are numbered so the list tells them apart."""
    stock = {p['slot']: p for p in (w.get('stock') or {}).get('parts') or []}
    slots = OrderedDict()
    for m in w.get('mods') or []:
        slots.setdefault(m['slot'], {'name': m['slot_name'], 'mods': []})['mods'].append(m)
    order = [s for s in stock if s in slots] + [s for s in slots if s not in stock]
    out = []
    for s in order:
        mods = slots[s]['mods']
        seen = Counter(m['name'] for m in mods)
        n = Counter()
        options = []
        for m in mods:
            name = m['name']
            if seen[name] > 1:
                n[name] += 1
                name = '%s (%d)' % (name, n[name])
            options.append(OrderedDict(id=hex8(m['part']), name=name, trial=not m.get('seen')))
        out.append(OrderedDict(slot=hex8(s), name=slots[s]['name'], stock=hex8(stock[s]['part']) if s in stock else None,
                               options=options))
    return out


def kit_of(w):
    """How a new gun is built (the plan's kit): 'seen' / 'trial' = Neon Tide's stock kit, seen or not in a game-written
    save; None = no kit. This is neon_weapons.kit_for without game kits (engine\\gun_kits.json is not in W yet); with
    them the engine may also send 'game' or 'game_other'."""
    st = w.get('stock')
    return ('seen' if st.get('seen') else 'trial') if st else None


def weapon_item(w, n, gunrow, variant=None, pic=False):
    """One weapon card for character n (the plan's /api/catalog kind 'weapons' item). gun: the itemKey of today's 'gun'
    row ('gun:n:idx', money._weapon_catalog order) or None. A gun the character lacks can be added through that row or
    its kit; parts are offered only for such a gun (M2); finishes for a gun with a kit or an owned one."""
    short = w['id'][len('weaponspec_'):]
    owned, kit = short in OWNED_WEAPONS[n], kit_of(w)
    have = OWNED_FINISHES[n].get(short, {})
    fins = [OrderedDict(id=hex8(f['kit']), name=f['name'], owned=k in have, worn=have.get(k) == 'worn', trial=True)
            for k, f in enumerate(x for x in w.get('finishes') or [] if not x.get('paid_edition'))]
    return OrderedDict(
        id=short, name=w['name'], variant=variant, kind=KIND_KEY.get(w['kind'], 'other'), kindData=w['kind'],
        pic=short if pic else None, credit=WEAPON_CREDIT if pic else None, owned=owned,
        gun='gun:%d:%d' % (n, gunrow) if gunrow is not None else None, kit=kit,
        kitOk=(short not in KIT_BAD[n]) if owned else bool(kit),
        parts=parts_of(w) if not owned and kit else [],
        finishes=fins if owned or kit else [])


def outfit_answer(pj, n):
    """The plan's /api/catalog kind 'outfits' answer for character n. The six whole-body sets (Naked, Full set ...) hold
    more than 40 kits, the body itself among them; the plan leaves them out unless the owner says yes, so they show but
    cannot be picked (bodySet). have: a safe slot holds exactly this preset already (MOCK)."""
    worn = OUTFIT_WORN[n]
    items = [OrderedDict(i=p['index'], name=p.get('name'), detail=p.get('detail'), pieces=len(p['kits']),
                         bodySet=len(p['kits']) > 40, have=p['index'] in OUTFIT_HAVE[n], trial='outfit')
             for p in pj['presets'] if p['character_index'] == n]
    return OrderedDict(inv=n, room=OUTFIT_ROOM[n], active=worn or MAIN_SLOT, preferred=worn or MAIN_SLOT, main=MAIN_SLOT,
                       outfitwear=1 if worn else 0, items=items)


def _u32(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= MASK


def wardrobe_catalog(n, unlocks, gj):
    """Character n's pieces in wardrobe_list order (as engine\\neon_outfits.garment_catalog lists them): unlocks.json
    wardrobe[n] at the same indexes as money.wardrobe_list (so i is what money._add_wardrobe takes), then the
    garments.json garments of that character that unlocks.json lacks. Each: (i, item, group name, garment or None, trial)."""
    garments = [x for x in gj['garments'] if _u32(x.get('item')) and _u32(x.get('slot')) and x.get('character') in WHO]
    by_item = {x['item']: x for x in garments}
    groups = {s['hash'] & MASK: s['group'] for s in gj['slots']}
    out, seen = [], set()
    for item, slot in unlocks['wardrobe'].get(str(n)) or []:
        item, slot = item & MASK, slot & MASK
        seen.add(item)
        out.append((len(out), item, groups.get(slot, 'other'), by_item.get(item), False))
    for g in garments:
        if g['character'] == WHO[n] and g['item'] not in seen:
            seen.add(g['item'])
            out.append((len(out), g['item'], groups.get(g['slot'] & MASK, 'other'), g, g['item'] not in SEEN_EXTRAS))
    return out


def clothing(unlocks, gj):
    """One row per (character, group, type name); the pieces without a name form one 'Unnamed pieces' row per group
    (name None). Each piece is [i (wardrobe_list index), item (8 hex), style, colour, cut index or -1, owned, trial].
    owned is MOCK (every 7th item hash)."""
    cuts, rows, first = [], OrderedDict(), []
    for n in (0, 1):
        first.append(len(unlocks['wardrobe'].get(str(n)) or []))
        for i, item, group, g, trial in wardrobe_catalog(n, unlocks, gj):
            cut = g['cut'] if g else None
            if cut and cut not in cuts:
                cuts.append(cut)
            key = (n, GROUP_KEY.get(group, 'other'), g['name'] if g else None)
            rows.setdefault(key, []).append([i, hex8(item), g['style'] if g else None, g['colour'] if g else None,
                                             cuts.index(cut) if cut else -1, 1 if item % 7 == 0 else 0, 1 if trial else 0])
    order = {GROUP_KEY[name]: k for k, name in enumerate(gj['groups'])}
    keys = sorted(rows, key=lambda k: (k[0], order.get(k[1], 99), k[2] is None, (k[2] or '').lower()))
    groups = [GROUP_KEY[g] for g in gj['groups']] + (['other'] if any(k[1] == 'other' for k in keys) else [])
    return OrderedDict(who=list(WHO), groups=groups, cuts=cuts, first=first,
                       rows=[OrderedDict(who=k[0], group=k[1], name=k[2], pieces=rows[k]) for k in keys])


def build():
    vj, wj, gj, pj = (load(n) for n in ('vehicles.json', 'weapons.json', 'garments.json', 'outfit_presets.json'))
    unlocks = money.unlocks()
    version = hashlib.sha256(b''.join((NEON / n).read_bytes() for n in
                                      ('vehicles.json', 'weapons.json', 'garments.json', 'outfit_presets.json'))).hexdigest()[:8]
    models = {m['id']: m for m in vj['models']}
    garage = garage_index()
    cars = []
    for vid in VEHICLES:
        m = models[vid]
        assert m['buildable'], vid
        cars.append(vehicle_item(m, owned=vid in OWNED_VEHICLES, garage=garage))
    wmap = {w['id'][len('weaponspec_'):]: w for w in wj['weapons']}
    var = variants(wj['weapons'])
    pics = json.loads((NEON / 'pictures' / 'weapons' / 'index.json').read_text(encoding='utf-8'))
    lists = []
    for n in (0, 1):
        rows = {w['item']: k for k, w in enumerate(money._weapon_catalog(n))}
        lists.append(OrderedDict(inv=n, items=[weapon_item(wmap[i], n, rows.get(wmap[i]['hash']), var.get(i), pic=i in pics)
                                               for i in WEAPONS]))
    return OrderedDict(
        about=['Mock data for the 0.4.0 catalog page prototype (ui-040). Made by engine/page040_mock.py from engine/neon '
               '(Neon Tide 0.5.18 data, GPL-3.0-or-later) and engine/unlocks.json; no save was read.',
               'Names, makers, classes, kinds, parts, finishes, presets, garments, wardrobe indexes and credit labels are '
               'the data; phoneScenes marked with a save are neon_vehicles.phone_state of that copy in testdata/page. MOCK, '
               'not data: vehicles.phone, every owned / have / worn flag, kitOk false on Lucia\'s Schlamm DRX, '
               'outfits room and worn slot, and buffalo\'s missing credit.',
               'Pictures: pic/v and pic/w hold byte-for-byte copies of the ones shown here; pic/CREDITS.txt lists them. '
               'Each is used with its source\'s permission in this editor only, with its label shown on it.'],
        version=version,
        vehicles=OrderedDict(phone=PHONE, phoneScenes=phone_scenes(), items=cars),
        weapons=OrderedDict(who=list(WHO), lists=lists),
        outfits=OrderedDict(who=list(WHO), lists=[outfit_answer(pj, n) for n in (0, 1)]),
        clothing=clothing(unlocks, gj))


def credit_rows():
    """The CREDITS.txt rows of every picture in the prototype: vehicles from pictures\\CREDITS.txt (both tables),
    weapons from pictures\\weapons\\CREDITS.txt."""
    rows = {}
    for line in (NEON / 'pictures' / 'CREDITS.txt').read_text(encoding='utf-8').splitlines():
        cols = line.split('\t')
        if len(cols) >= 4 and cols[0].endswith('.webp'):
            rows.setdefault(('v', cols[0][:-5]), line)
    for line in (NEON / 'pictures' / 'weapons' / 'CREDITS.txt').read_text(encoding='utf-8').splitlines():
        cols = line.split('\t')
        if len(cols) >= 3 and cols[0].endswith('.webp'):
            rows.setdefault(('w', cols[0][:-5]), line)
    return rows


def pictures(mock):
    """[(kind, stem, source file)] of every picture the page draws: an item with a picture stem AND its credit."""
    vj = load('vehicles.json')
    models = {m['id']: m for m in vj['models']}
    out = [('v', c['pic'], NEON / models[c['id']]['picture']) for c in mock['vehicles']['items'] if c['pic'] and c['credit']]
    seen = set()
    for lst in mock['weapons']['lists']:
        for g in lst['items']:
            if g['pic'] and g['credit'] and g['pic'] not in seen:
                seen.add(g['pic'])
                out.append(('w', g['pic'], NEON / 'pictures' / 'weapons' / (g['pic'] + '.webp')))
    return out


def write(mock, out=UI040):
    wanted = pictures(mock)
    rows = credit_rows()
    pic = out / 'pic'
    for sub in ('v', 'w'):
        d = pic / sub
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob('*.webp'):                   # only the pictures the mock shows, nothing unlabelled
            if (sub, old.stem) not in {(k, i) for k, i, _ in wanted}:
                old.unlink()
    lines = ['Pictures in this prototype (ui-040/pic), copied byte for byte from engine/neon/pictures by',
             'engine/page040_mock.py. They are NOT under the GPL. Each is used with its source\'s permission, in this editor',
             'only, on the condition that its label shows on it: "via GTA Wiki" and "via XenoKing" (vehicles, given to the',
             'owner on 2026-12-01) and "(c) GTABase.com" (weapons, given on 2026-12-01). The full terms are in',
             'engine/neon/pictures/CREDITS.txt and engine/neon/pictures/weapons/CREDITS.txt. The pictures show Grand Theft',
             'Auto VI, (c) Rockstar Games. Never copy ui-040 into the real tree or any public copy of the source.',
             'The rows below are those files\' own rows for these pictures.', '']
    for kind, ident, src in wanted:
        assert src.is_file() and is_webp(src), src
        shutil.copyfile(src, pic / kind / (ident + '.webp'))
        lines.append(('vehicle\t' if kind == 'v' else 'weapon\t') + rows[(kind, ident)])
    (pic / 'CREDITS.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    text = json.dumps(mock, ensure_ascii=False, indent=1)
    flat = lambda m: re.sub(r'\s+', '', m.group(0))
    piece = r'\[\s*\d+,\s*"[0-9a-f]{8}",\s*(?:\d+|null),\s*(?:\d+|null),\s*-?\d+,\s*[01],\s*[01]\s*\]'
    text = re.sub(r'\[[\s\d,\-]*\]', flat, text)                           # number lists on one line ([3, 1] ...)
    text = re.sub(piece, flat, text)                                       # a piece [i, "item", style ...] on one line
    tight = r'\[\d+,"[0-9a-f]{8}",(?:\d+|null),(?:\d+|null),-?\d+,[01],[01]\]'
    text = re.sub(r'\[(?:\s*%s,?)+\s*\]' % tight, flat, text)              # and a row's pieces too
    (out / 'mock-040.json').write_text(text + '\n', encoding='utf-8')
    (out / 'mock-040.js').write_text('// Made by engine/page040_mock.py from mock-040.json: the same data, for a page opened as a '
                                     'local file (no fetch).\nwindow.MOCK_040 = ' + json.dumps(mock, ensure_ascii=False,
                                     separators=(',', ':')) + ';\n', encoding='utf-8')
    return wanted


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    m = build()
    w = write(m)
    print('mock-040: %d vehicles, %d weapons, %d presets, %d clothing rows (%d pieces); %d phone scenes; %d pictures copied; '
          'version %s' % (len(m['vehicles']['items']), len(m['weapons']['lists'][0]['items']),
                          sum(len(x['items']) for x in m['outfits']['lists']), len(m['clothing']['rows']),
                          sum(len(r['pieces']) for r in m['clothing']['rows']), len(m['vehicles']['phoneScenes']), len(w),
                          m['version']))

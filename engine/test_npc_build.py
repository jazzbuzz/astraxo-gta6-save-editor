# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Bella and Build from IDs (Characters and the Look builder, Trial, editor 2.1.3: engine/npc_ids.py, the look 'npc' of
characters.py, Bella in new_looks_data.py from tools/gen_new_looks.py MIC). Uses about 20 real saves of this PC, newest first (the
editor's decrypted downloads under ~/GTA6SaveEditor/consoles and the copies in ~/Documents/GTA VI Saves; a .secrets folder and
config.json are never opened), READ ONLY: every edit is made in memory, nothing is written back or sent, no PS5 is contacted.

  A  Bella's card, put in the editor's own way (Prepare's money.patch with the Characters row, the own look kept first as app.py
     keeps it): it reads as Bella, her clothes as asked, nothing to put on again; every record with a face holds her face, hair
     and body as the data names them (2.1.9 BARBER HAIR, characters.py: the owner's PS5, 2026-12-19, drew her own hair kit as a
     bald head with a bandana, so her hair is the barber's now: its hairstyle in every record with a face and in the row, its
     colour in the colour row the save has, none of her own hair kits; 2.1.8 wanted her own hair and the colour row out); the outfit worn holds her clothes; the other character and the other sections are as the
     look writer allows (characters._check ran); the save still reads everywhere (money.scan, the outfits, the wardrobe) and
     Save Doctor finds the same as before; the same again changes nothing; "back" with the kept copy gives the save back byte
     for byte, "back" without one gives the own look and no piece of hers in a record with a face.
  B  Build from IDs: Bella's list as it was posted on the Mic Scripts Discord (scratchpad notes, pasted whole) reads into the
     same pieces as her card (the match is her card, 'same'), with the ids no table places named and kept out. Written as a
     look of its own (look 'npc', the same writer): it holds every piece asked, the same again changes nothing, back with the
     copy gives the save back byte for byte, Save Doctor finds nothing new. A look of pieces of two cards (a face of one, the
     hair of another) for Lucia and for Jason the same way.
  C  The writer for a look not in Save Garage's table (characters._write_look) gives exactly what his own apply() gives for
     looks of his table (Bella and five more), on the section of each save.
  D  Refusals, nothing written: no face, her own face, two heads, a weapon, an unknown id, a piece of the other character, a
     state no look writes, too many pieces, broken shapes, an npc list with sliders or with a card's id, clothes for the other
     body, a stale change.
  E  Reading texts: the states after a piece ('· base', '· 0x', '.0x', 'state'), decorations and prints after '->' and 'print',
     each id once, the cap on ids.
  2.1.17 LOOK CLOTHES THAT SHOW (characters.py): a look whose clothes nobody saw work brings only those with a drawing record.
     None of Bella's 8 has one: with her clothes she is written and read as without them (A, B: the outfit worn holds none of
     them); engine/test_lookfit.py checks looks and lists whose clothes can show.
  F  2.1.17 Eyes (Trial; npc_ids EYES: players saw PG Tattoo Artist's eyes blue on a PS5 with Sam Billysgang's eye kit 56fa904d in the
     place of her own 854153b3). The choices of each character: each has its drawing record, can go in and is made for that body (no
     look of the other body wears it), no two share a texture, every eye kit of that body has its texture among them, Blue is the
     texture of 56fa904d (on Lucia 56fa904d itself, seen on a PS5; on Jason a kit of that texture, not tried); no choice is a kit of a
     look written whole (Niko Bellic's 8ef98587: its texture is offered with another wearer's kit). read(eyes=): the pick in the place
     of the list's eye kit and nothing else changed; a second eye kit stays out (a never-seen one put in with Use anyway too, with no
     Use anyway left); a list without one gets it after its head; no face, no Eyes; anything but a choice of that character refused.
     On every save: Bella's list with 854153b3, then with Blue (Prepare's money.patch): every record with a face and the worn record
     hold 56fa904d, the render cache its record (its bytes), 854153b3 and its entry gone (with her own eyes: 854153b3 and its entry
     there); on a few saves: in the render cache only the eye entry differs, in the same place, the same length; Blue picked on the
     save that holds the list with her own eyes gives the very bytes of Blue at once, and her own eyes again the very bytes of those;
     the readers read it; the same again changes nothing; back with the kept copy gives the save back byte for byte.
  G  2.1.17 CLEAN REFUSAL (characters.py _INV_CODES): on the saves among these whose Lucia inventory sgx's reader refuses (the
     owner's SARC0001 downloads of 2026-12-20: a car Replace/Remove left an entry in her ParentGuids with nothing under it) and on
     the first other save with such an entry put in (in memory): Bella's list with a shirt that can show (its rows make the look's
     check read her inventory) is refused, money.patch playas_inventory and characters.apply 'inventory', and so is Bella's card
     (the Barber's part, until then 'layout'); no error gets out (until then FeatureError items_layout, 2.1.16 too); nothing is
     written, the save on disk as it was; on the save before the damage the same look goes in. Bella's card in A stays refused
     on those saves (their inventory can't be read: now 'playas_inventory', in 2.1.16 'playas_layout').
  An error a writer raises where it should refuse (no refusal: an exception) is a FAIL of that save, and the other saves still run.
Run: python -B engine/test_npc_build.py     (some minutes)"""
import glob
import hashlib
import os
import re
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import look_hair as LH  # noqa: E402
import money  # noqa: E402
import new_looks_data as D  # noqa: E402
import npc_ids as N  # noqa: E402
import play_as as PA  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

OK, BAD = [], []
T0 = time.time()
ROWS = {'characters': True}                                  # the policy with the Characters rows (the owner's build)
BELLA_TEXT = '''Bella = look 10 of the Jack of Hearts dancers' model, street ped b26357cb (64-bit model key 0x4280DAAFAEE27BD2).
Face: NOT one of the hc_stripper_joh_head heads; the base female head with the head_fr1_lat_009 face shape.
Clothes & accessories
- Fishnet top, pink (basetopstights_fr1_001): 0x7ED2FC44 · base
- Bikini top, pink (brabikini_fr1_002): 0x1B02918E · base   (print 0xB0CB92CA)
- G-string, pink (undiesgstring_fr1_004): 0xD6744D94 · base  (print 0xE9A4A230)
- Slides, pink (shoescourts_fr1_021): 0x57A36742 · base
- Necklace / choker (necklacemulti_fr1_003): 0x932B8C0A · 0xED8CF9C6
- Piercings (piercingsmulti_fr1_019): 0x2E08E739 · 0xC259C4D2
- Nails, pink: 0xFD95910D · base ; Toenails, pink: 0x59CCBEC6 · base
Hair
- Hair (hairlob_fr1_041_straight, long straight): 0x9E2DD625
- Brows 0x59BA7F9E ; Lashes 0x6FC9C623
- Colours of hair / brows / lashes (their reading): 0x45225F28, 0x103632D5, 0x72C83830
Face & body
- Head 0xA392AAD2 ; Eyes 0x9489247F ; Teeth 0x9A20772D ; Eye caps 0xADB206B7
- Hands 0x6675A3A8 ; Feet 0x06BED6F8 (both already in Lucia's wardrobe)
- Body/face shape (14 pieces): 0x3FB179C9 0x62EDB869 0x0A4780C5 0xBC186131 0x55BC168D 0x53F9A174
  0x8418F394 0x4F49AC80 0x01F83D44 0x78DBDD55 0xE2CF81E3 0x3C70EF3C 0xA5AE809C 0xE98904DF
- Skin 0xF9B17643 ; skin detail 0xE77A427D (category 0x86397E66, preset 0x877BEF8B)
- Makeup / skin details: 0xA5C67ADC (full makeup 0x76AB74A5, 7 layers), 0x39EA9A83 (lip colour 0xB80D61EB)
Tattoos (kit -> decoration preset, tag d9f1087b)
- 0x83129B21 -> 0x47F9A760 floral feather (tintable)
- 0x2F1B9CE7 -> 0xBCFB1049 heart, dagger and roses with a banner (tintable)
- 0xCBC16C0C -> 0x7361AAAA full-colour snake'''
LEFT_OUT = {'83129b21', '2f1b9ce7', 'cbc16c0c', 'a5c67adc'}  # 2.1.3 to 2.1.7 left these out (MIC_LEFT_OUT); 2.1.8 places them by role (MIC_ROLES)
OLD_EYES = '854153b3'                                        # 2.1.17 F: PG Tattoo Artist's own eye kit (players: blue with 56fa904d instead)
EYES_TEXT = BELLA_TEXT.replace('0x9489247F', '0x854153B3')   # Bella's list with her eye kit
NIKO_EYES = '8ef98587'                                       # 2.1.17 F: Niko Bellic's eye kit, a kit of his recipe (a look written whole)


def check(ok, name, detail=''):
    (OK if ok else BAD).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:400], flush=True)


def raised(fn, *a, **k):
    try:
        fn(*a, **k)
    except (C.PlayAsError, money.SaveError, N.NpcError) as e:
        return getattr(e, 'code', None) or str(e) or type(e).__name__
    except Exception as e:                                   # noqa: BLE001
        return type(e).__name__
    return 'none'


def saves(most=20):
    """The newest real saves of this PC, each once, whose Lucia and Jason can take a look (characters.read: no problem)."""
    home = Path.home()
    found = glob.glob(str(home / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*'))
    found += glob.glob(str(home / 'Documents' / 'GTA VI Saves' / '*' / '*' / 'SARC*'))
    found = [f for f in found if '.secrets' not in f and os.path.basename(f).lower() != 'config.json' and os.path.isfile(f)]
    seen, out = set(), []
    for f in sorted(found, key=os.path.getmtime, reverse=True):
        b = Path(f).read_bytes()
        h = hashlib.sha256(b).digest()
        if h in seen:
            continue
        seen.add(h)
        try:
            r = C.read(b)
        except Exception:                                    # noqa: BLE001 - not a save the editor reads
            continue
        if len(r) == 2 and not any(x['problem'] for x in r) and r[0]['now'] == 'own':
            out.append(f)
        if len(out) >= most:
            break
    return out


def same_file(x, b):
    """x is the save b, byte for byte: as it was, or as the editor writes it back unchanged (the same sections, the editor's zero
    padding at the end, money._rebuild: a few saves were padded otherwise by the game), as test_body_sliders_126.py compares."""
    if x == b:
        return True
    ents, secs, gaps, head, tail = money._load(b)
    return x == money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def card_kits(inv, look):
    p = C._preset(inv, look)
    return {g: [tuple(x) for x in p[g]] for g in CL.GROUPS}, [tuple(x) for x in p['outfit']]


def state(b, inv):
    return C._state(C._section(b), inv)


def holds(b, inv, groups, outfit, dressed):
    """Every record with a face holds each piece of the groups (with its state); with the clothes, the outfit worn holds them
    (at the state the look writer gives clothes) and is worn. 2.1.17: outfit is the look's clothes that can show (characters._fit)."""
    s = state(b, inv)
    want = {x for g in CL.GROUPS for x in groups[g]}
    bad = [('%08x' % k) for k in s['faces'] if not want <= set(map(tuple, s['kits'][k]))]
    if dressed:
        worn = {x for x, _ in s['kits'].get(PA.MAIN, [])}
        if not {x for x, _ in outfit} <= worn or PA._hash(s['ent'][PA.K_ACTIVE]) != PA.MAIN:
            bad.append('outfit worn')
    return not bad and bool(s['faces']), bad


def eyes_held(b, inv, kit, gone):
    """2.1.17 F: every record with a face holds the eye kit `kit` (base state) and none `gone`; the worn record wears `kit`, not `gone`;
    the render cache holds `kit`'s drawing record (CL.ALL_CACHE, its very bytes) and no entry of `gone`. (ok, what is wrong)"""
    s = state(b, inv)
    bad = ['%08x' % f for f in s['faces'] if (kit, CL.BASE) not in set(map(tuple, s['kits'][f])) or any(x == gone for x, _ in s['kits'][f])]
    worn = set(map(tuple, s['kits'].get(PA.MAIN, [])))
    if (kit, CL.BASE) not in worn or any(x == gone for x, _ in worn):
        bad.append('worn record')
    cache = (CL.worn_state(C._section(b), C.WHO[inv])['cache'] or (None, []))[1]
    if CL.ALL_CACHE[kit] not in cache or any(CL._kitid(e) == gone for e in cache):
        bad.append('render cache')
    return not bad and bool(s['faces']), bad


def eye_entry(b, inv, kit):
    """2.1.17 F: (the place of `kit`'s entry in the render cache of the outfit worn or None, the cache's entries)."""
    cache = list((CL.worn_state(C._section(b), C.WHO[inv])['cache'] or (None, []))[1])
    at = [CL._kitid(e) for e in cache]
    return (at.index(kit) if kit in at else None), cache


def written(b, inv, npc, own):
    """2.1.17 F: the save with the look of ids npc written (characters.apply, with her clothes), or why it was refused."""
    try:
        return C.apply(b, [{'inv': inv, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}])[0]
    except (C.PlayAsError, money.SaveError, N.NpcError) as e:
        return 'refused %s' % e


def doctor(b):
    import save_doctor as SD
    d = SD.scan(b)
    return d['ok'], d['score'], [f.get('id') for f in d['problems']]


def readers(b0, b1, inv, name):
    """The editor's readers read the edited save as they read the one before (the other character as it was), and Save Doctor
    finds the same."""
    import neon_outfits as NO
    for what, fn, more in (('money.scan', money.scan, (ROWS,)), ('outfits', NO.outfits, (inv,)), ('outfit list', NO.outfit_list, (inv,)),
                           ('wardrobe', NO.wardrobe_list, (inv,)), ('characters', C.read, ())):
        check(raised(fn, b1, *more) == 'none', '%s: %s reads it' % (name, what))
    check(NO.outfits(b1, 1 - inv) == NO.outfits(b0, 1 - inv), '%s: the other character’s outfits are as they were' % name)
    check(C.read(b1)[1 - inv] == C.read(b0)[1 - inv], '%s: the other character reads as before' % name)
    check(doctor(b1) == doctor(b0), '%s: Save Doctor finds the same as before' % name, (doctor(b0), doctor(b1)))


def change(inv, look, now='own', **kw):
    return dict({'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'now': now, 'look': look, 'clothes': True}, **kw)


# ---- A, B, C on each save ----

def per_save(path, k):
    b = Path(path).read_bytes()
    name = '%s/%s' % (Path(path).parent.name[-14:], Path(path).name)
    own = C.own(b, 0)
    check(own is not None, '%s: Lucia’s own look can be kept' % name)
    if own is None:
        return
    clean = C._homes(b)                                      # 2.2.0 SWAP AGAIN: what an old car change left in her inventory goes out
    if clean is not None:                                    # with the look: the same save as the look on the save without it
        want = [{'inv': 0, 'look': 'bella', 'clothes': True, 'own': own}]
        got, glog = C.apply(b, want)
        check(lucia_bad(b) and [x.get('homes') for x in glog] == [True] and not lucia_bad(got) and got == C.apply(clean, want)[0]
              and money.patch(b, [change(0, 'bella', own=own, here=True)], ROWS)[0] == got,
              '%s: the empty garage of an old car change goes out with the look, the rest is the look on the save without it (2.2.0)' % name, glog)
        b = clean
    groups, outfit = card_kits(0, 'bella')
    bh = C._barber_of(0, 'bella')                            # 2.1.9 BARBER HAIR (module text, A): the barber's hair, not her own
    hers = {x for x, _ in groups['hair']} - set(C.CD.OWN['lucia']) - LH.kits(0, 'bella') if bh else set()
    had = C.CR.rows(C._text_of(b, C.INV) or b'', 'lucia')
    # A. Bella, the editor's own way: Prepare's money.patch, the kept copy beside the change (own_looks.with_copies)
    for dressed in ((True, False) if k < 6 else (True,)):
        try:
            out, log = money.patch(b, [change(0, 'bella', clothes=dressed, own=own, here=True)], ROWS)
        except money.SaveError as e:
            check(False, '%s: Bella goes in (clothes %s)' % (name, dressed), e)
            continue
        r = C.read(out)[0]
        # 2.1.17 LOOK CLOTHES THAT SHOW (characters.py): a look whose clothes nobody saw work brings only those with a drawing record;
        # none of Bella's 8 has one, so "with her clothes" is no choice for her: she reads (and is written) as without them (until
        # 2.1.16 her clothes went into the outfit worn without drawing data); the outfit worn holds those that can show: none
        on = C._fit(0, 'bella')[0]
        shows = dressed and bool(on)
        check(not on and (r['now'], r['clothes'], r['again'], r['fell']) == ('bella', shows, False, None),
              '%s: reads as Bella, %s her clothes (2.1.17: none of hers can show, so never with them)' % (name, 'with' if shows else 'without'), r)
        ok, bad = holds(out, 0, dict(groups, hair=[]) if bh else groups, on, shows)          # (2.1.9: her hair below)
        check(ok, '%s: every record with a face holds Bella’s pieces%s' % (name, ', the outfit worn her clothes that can show' if shows else ''), bad)
        if dressed and k < 6:
            check(out == money.patch(b, [change(0, 'bella', clothes=False, own=own, here=True)], ROWS)[0],
                  '%s: Bella with her clothes is byte for byte without them (2.1.17: none of hers can show)' % name)
        if bh:
            s1 = state(out, 0)
            check(all([x for x, _ in s1['kits'][f] if CL.is_style_kit('lucia', x)] == [bh['style']] for f in s1['faces'])
                  and not {x for f in tuple(s1['faces']) + (PA.MAIN,) for x, _ in s1['kits'].get(f, [])} & hers and (C._style(C._text_of(out, C.INV), 'lucia') or {}).get('item') == bh['style'],
                  '%s: her hair is the barber’s %s in every record with a face and in the row, none of her own hair kits (2.1.9)' % (name, bh['style']), sorted(hers))
        check(any(x.get('what') == 'characters' and x.get('look') == 'bella' for x in log), '%s: the log names Bella' % name, log)
        check(C.apply(out, [{'inv': 0, 'look': 'bella', 'clothes': dressed, 'own': own}]) == (out, []), '%s: the same again changes nothing' % name)
        if dressed:
            readers(b, out, 0, name + ' Bella')
            rows = {kk: v['item'] for kk, v in C.CR.rows(C._text_of(out, C.INV), 'lucia').items()}
            want = (bh['colour'] if 'colour' in had else None) if bh else None
            check(rows.get('colour') == want, '%s: the barber’s hair colour row holds the barber’s colour of her hair where the save has that row (2.1.9 BARBER HAIR; '
                  '2.1.8 took it out with her own colour 45225f28)' % name, rows)
        back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
        check(same_file(back, b) and blog and blog[0].get('back') == 'copy', '%s: back with the kept copy: the save byte for byte' % name)
        if k < 6:
            back2, _ = C.apply(out, [{'inv': 0, 'look': 'own', 'own': None}])
            s2 = state(back2, 0)
            left = {x for f in s2['faces'] for x, _ in s2['kits'][f]} & {x for g in CL.GROUPS for x, _ in groups[g] if x not in C.CD.OWN['lucia']}
            check(C.read(back2)[0]['now'] == 'own' and not left, '%s: back without a copy: the own look, no piece of Bella’s face, hair or body' % name, left)
    # B. Build from IDs: the posted list reads into the card's pieces; written as a look of its own, the same writer
    rd = N.read('lucia', BELLA_TEXT)
    m = rd['match'] or {}
    check(m.get('id') == 'bella' and m.get('same') and m.get('clothes') and not rd['problems'], '%s: the posted list is Bella’s card' % name, m)
    npc = dict(rd['npc'], name='Bella from IDs')
    try:
        out, log = money.patch(b, [change(0, 'npc', npc=npc, own=own, here=True)], ROWS)
    except money.SaveError as e:
        check(False, '%s: the list goes in as a look of its own' % name, e)
        return
    p = N.custom('lucia', npc)
    on = C._fit(0, p=p)[0]                                   # 2.1.17: only its clothes that can show go on (none of Bella's list)
    ok, bad = holds(out, 0, {g: [tuple(x) for x in p[g]] for g in CL.GROUPS}, on, bool(on))
    check(ok and log and log[0].get('npc') == p['id'], '%s: the look from ids: every record with a face holds each piece, the outfit worn its clothes' % name, (bad, log))
    check(C.apply(out, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}]) == (out, []), '%s: the look from ids again changes nothing' % name)
    if k < 8:
        readers(b, out, 0, name + ' look from ids')
    back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
    check(same_file(back, b), '%s: back from the look from ids with the kept copy: byte for byte' % name)
    # two cards in one look (a face of one, the hair of another): for Lucia on every save, for Jason on a few
    for inv, face, hair in ((0, 'bella', 'vicki'),) + (((1, 'cal_2', 'raul_2'),) if k < 5 else ()):
        fg, hg = card_kits(inv, face)[0], card_kits(inv, hair)[0]
        mix = {'face': [list(x) for x in fg['face']], 'hair': [list(x) for x in hg['hair']], 'body': [list(x) for x in fg['body']], 'outfit': [], 'name': 'Mix'}
        own_i = C.own(b, inv) if C.read(b)[inv]['now'] == 'own' else None
        try:
            out, log = C.apply(b, [{'inv': inv, 'look': 'npc', 'npc': mix, 'clothes': False, 'own': own_i}])
        except C.PlayAsError as e:
            check(False, '%s: %s with %s’s hair goes in' % (name, face, hair), e)
            continue
        q = N.custom(C.WHO[inv], mix)
        ok, bad = holds(out, inv, {g: [tuple(x) for x in q[g]] for g in CL.GROUPS}, [], False)
        check(ok and C.apply(out, [{'inv': inv, 'look': 'npc', 'npc': mix, 'clothes': False, 'own': own_i}]) == (out, []),
              '%s: %s with %s’s hair holds both, and again changes nothing' % (name, face, hair), bad)
        if own_i:
            check(same_file(C.apply(out, [{'inv': inv, 'look': 'own', 'own': own_i}])[0], b), '%s: and back byte for byte' % name)
    # the head Bella shares with a look of Save Garage's our page leaves out (tools/gen_new_looks.py SHARED): his look written by his
    # own writer still reads as another look here, never as Bella
    if k < 3:
        his = CL.apply(b, {'experimental': True, 'lucia': {'preset': 'ped_73a079d7'}})[0]
        check(C.read(his)[0]['now'] == 'mixed' and C._state(C._section(his), 0)['faces'], '%s: his look with Bella’s head reads as another look, not Bella' % name, C.read(his)[0]['now'])
    # C. the writer for a look not in his table gives what his apply() gives for the looks of his table
    if k < 6:
        t = C._section(b)
        for inv, look in ((0, 'bella'), (0, 'vicki'), (0, 'andrea'), (1, 'cal'), (1, 'alien'), (1, 'kai')):
            p2 = C._preset(inv, look)
            try:
                mine = C._write_look(t, inv, p2)
                his = C._charlooks(b, t, inv, p2['id'], list(CL.GROUPS))
            except C.PlayAsError as e:
                mine, his = 'refused %s' % e, 'x'
            check(mine == his, '%s: the writer for a look of ids = his apply() (%s)' % (name, look))
    # F. 2.1.17 EYES: Bella's list with PG Tattoo Artist's eye kit 854153b3, and the same list with Blue (56fa904d) picked under Eyes,
    # put in the editor's own way (Prepare's money.patch, the own look kept first)
    r0, r1 = N.read('lucia', EYES_TEXT), N.read('lucia', EYES_TEXT, eyes=N.EYES_BLUE)
    npc1 = dict(r1['npc'], name='Blue eyes')
    try:
        out1, log1 = money.patch(b, [change(0, 'npc', npc=npc1, own=own, here=True)], ROWS)
    except money.SaveError as e:
        check(False, '%s: the list with Blue goes in (2.1.17)' % name, e)
        return
    ok, bad = eyes_held(out1, 0, N.EYES_BLUE, OLD_EYES)
    check(ok and log1 and log1[0].get('npc') == N.custom('lucia', npc1)['id'],
          '%s: Blue: every record with a face and the worn record hold 56fa904d, the render cache its record; 854153b3 and its entry gone (2.1.17)' % name, (bad, log1))
    if k < 6:
        npc0 = dict(r0['npc'], name='Blue eyes')
        try:
            out0, _ = money.patch(b, [change(0, 'npc', npc=npc0, own=own, here=True)], ROWS)
            ok0, bad0 = eyes_held(out0, 0, OLD_EYES, N.EYES_BLUE)
        except money.SaveError as e:
            out0, ok0, bad0 = None, False, e
        check(ok0, '%s: the same list with her own eyes: 854153b3 and its record there, 56fa904d nowhere (the writer wears the list’s eye kit)' % name, bad0)
        if out0 is not None:
            # (the review of 2.1.17) the pick made on a save that holds the list with her own eyes (the page's usual way: their eyes
            # first, then Blue), and back: the very bytes of each written at once; in the render cache only the eye entry differs
            i0, c0 = eye_entry(out0, 0, OLD_EYES)
            i1, c1 = eye_entry(out1, 0, N.EYES_BLUE)
            check(i0 is not None and i0 == i1 and len(c0) == len(c1) and c0[:i0] + c0[i0 + 1:] == c1[:i1] + c1[i1 + 1:],
                  '%s: the render cache with Blue and with her own eyes: only the eye entry differs, in the same place, the same length (2.1.17)' % name,
                  (i0, i1, len(c0), len(c1)))
            check(written(out0, 0, npc1, own) == out1, '%s: Blue picked on the save that holds the list with her own eyes: the very bytes of Blue written at once (2.1.17)' % name)
            check(written(out1, 0, npc0, own) == out0, '%s: and her own eyes picked again: the very bytes of her own eyes written at once (2.1.17)' % name)
        readers(b, out1, 0, name + ' Blue eyes')
    check(C.apply(out1, [{'inv': 0, 'look': 'npc', 'npc': npc1, 'clothes': True, 'own': own}]) == (out1, []), '%s: Blue again changes nothing' % name)
    back, _ = C.apply(out1, [{'inv': 0, 'look': 'own', 'own': own}])
    check(same_file(back, b), '%s: back from Blue with the kept copy: the save byte for byte' % name)


# ---- D ----

def refusals(b):
    own = C.own(b, 0)
    rd = N.read('lucia', BELLA_TEXT)
    good = dict(rd['npc'], name='x')
    head = next(x for x in good['face'] if x[0] == 'a392aad2')
    vicki = card_kits(0, 'vicki')[0]
    jason_head = next(k for k, _ in card_kits(1, 'cal')[0]['face'] if C._role('jason', k) == 'head')
    weapon = next('%08x' % h for h, e in __import__('sgx.items', fromlist=['ITEMS']).ITEMS.items() if e.get('k') == 'weapon')
    own_head = next(k for k, r in sorted(C.CD.OWN['lucia'].items()) if r == 'head' and k not in N.CHILD)   # (her start head is in CHILD too)
    mr1 = next(k for k, v in __import__('neon_outfits').known_ids().items() if k != -1 and v and v[1] == 'mr1')
    cases = {
        'no face': dict(good, face=[x for x in good['face'] if x != head]),
        'her own face': dict(good, face=[x for x in good['face'] if x != head] + [[own_head, CL.BASE]]),
        'two heads': dict(good, face=good['face'] + [[k, CL.BASE] for k, _ in vicki['face'] if C._role('lucia', k) == 'head']),
        'a weapon': dict(good, outfit=good['outfit'] + [[weapon, CL.BASE]]),
        'an unknown id': dict(good, face=good['face'] + [['83129b21', CL.BASE]]),
        'a piece of Jason': dict(good, face=[x for x in good['face'] if x != head] + [[jason_head, CL.BASE]]),
        'a state no look writes': dict(good, body=[[good['body'][0][0], '1e2f0834']] + good['body'][1:]),
        'a piece in the wrong group': dict(good, hair=good['hair'] + [good['body'][0]], body=good['body'][1:]),
        'a piece twice': dict(good, body=good['body'] + [good['body'][-1]]),
        'too many pieces': dict(good, body=good['body'] * 5),
        'clothes for Jason’s body': dict(good, outfit=good['outfit'] + [['%08x' % mr1, CL.BASE]]),
        'not a list': dict(good, face='a392aad2'),
        'a broken id': dict(good, face=good['face'] + [['A392AAD2', CL.BASE]]),
        'something more': dict(good, more=1),
        'no list': None,
        'a head only looks the page leaves out have': dict(good, face=[x for x in good['face'] if x != head] + [[sorted(N._known('lucia')['left'])[0], CL.BASE]]),
    }
    for why, npc in cases.items():
        got = raised(C.apply, b, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}])
        check(got == 'unknown', 'refused, nothing written: %s' % why, got)
    check(raised(C.apply, b, [{'inv': 0, 'look': 'npc', 'npc': good, 'shape': {}, 'own': own}]) == 'unknown', 'refused: a look from ids with sliders')
    check(raised(C.apply, b, [{'inv': 0, 'look': 'bella', 'npc': good, 'own': own}]) == 'unknown', 'refused: a card with a list of ids')
    check(raised(C.apply, b, [{'inv': 1, 'look': 'npc', 'npc': good, 'own': None}]) == 'unknown', 'refused: Lucia’s pieces on Jason')
    niko = card_kits(1, 'hitman')[0]
    check(raised(C.apply, b, [{'inv': 1, 'look': 'npc', 'npc': {'face': [list(x) for x in niko['face']], 'hair': [], 'body': [], 'outfit': []}, 'own': None}]) == 'unknown',
          'refused: Niko Bellic’s head in a look from ids (his recipe goes in whole, as its card)')
    check(raised(money.patch, b, [change(0, 'npc', now='bella', npc=good, own=own)], ROWS) == 'stale_item', 'refused: a change made on another look (stale)')
    check(raised(N.custom, 'lucia', dict(good, face=good['face'] + [['83129b21', CL.BASE]])) == 'refused', 'npc_ids refuses by name')
    check(raised(N.read, 'mandy', 'x') == 'bad_request' and raised(N.parse, None) == 'bad_request', 'npc_ids: a character or a text that is none')


# ---- E ----

def texts():
    got = N.parse('a: 0x0000AAAA · base, b 0x0000BBBB · 0xED8CF9C6 c 0x0000CCCC.0x1E2F0834 d 0x0000DDDD state 0x12345678 '
                  'e 0x0000EEEE -> 0x0000FFFF; print 0x00001111 again 0x0000aaaa, 0x00002222 | 0x00003333 0X00004444 deadbeef1 x00005555')
    check(got == [('0000aaaa', CL.BASE, None), ('0000bbbb', 'ed8cf9c6', None), ('0000cccc', '1e2f0834', None), ('0000dddd', '12345678', None),
                  ('0000eeee', None, None), ('0000ffff', None, 'deco'), ('00001111', None, 'deco'), ('00002222', None, None), ('00003333', None, None),
                  ('00004444', None, None)], 'parse: states, decorations and prints, each id once, nothing from longer words', got)
    many = ' '.join('0x%08x' % (0x10000000 + n) for n in range(N.MAX_IDS + 40))
    check(len(N.parse(many)) == N.MAX_IDS, 'parse: at most MAX_IDS ids from one text')
    rd = N.read('lucia', BELLA_TEXT)
    by = {x['id']: x for x in rd['pieces']}
    check(all(by[k]['ok'] for k in LEFT_OUT), 'Bella’s tattoos and make-up are known now (2.1.8, gen_new_looks MIC_ROLES: the role Save Garage gives their category)', {k: (by[k].get('ok'), by[k].get('why'), by[k].get('cat')) for k in LEFT_OUT})
    check(all(by[k]['why'] == 'deco' for k in ('47f9a760', 'bcfb1049', '7361aaaa', 'b0cb92ca', 'e9a4a230')), 'decorations and prints are no pieces')
    check(rd['counts']['clothes'] == 8 and all(by[k]['ok'] and by[k]['cat'] == 'clothes' for k in ('7ed2fc44', '1b02918e', 'd6744d94', '57a36742', '932b8c0a', '2e08e739', 'fd95910d', '59ccbec6')),
          'her 8 clothes are clothes for Lucia', rd['counts'])
    check(by['932b8c0a']['state'] == 'ed8cf9c6' and by['2e08e739']['state'] == 'c259c4d2', 'the choker and the piercings keep their states')
    check(by['a392aad2']['cat'] == 'face' and by['9e2dd625']['cat'] == 'hair' and by['3fb179c9']['cat'] == 'body' and by['f9b17643']['cat'] == 'skin'
          and by['39ea9a83']['cat'] == 'skin', 'each piece in its part of the page')     # (2026-12-23: 39ea9a83, role 'tattoo', is make-up by its place in the game: tattoo_places)
    # 2026-12-23: tattoos and make-up by their place in the game (tattoo_places.what): the women's role 'tattoo' is make-up, 'decal' tattoos;
    # only the category shown changes, not where the piece goes in the look
    import tattoo_places as TP
    from sgx164 import charlooks as CLX
    kinds = [(w, k) for w in ('lucia', 'jason') for k in sorted(CLX.ALL_CACHE) if N._role(w, k) in ('tattoo', 'decal') and TP.what(k) in ('tattoo', 'makeup')]
    check(len(kinds) > 400 and all(N.piece(w, k)['cat'] == {'tattoo': 'tattoos', 'makeup': 'skin'}[TP.what(k)] for w, k in kinds),
          'a tattoo shows under tattoos, make-up under skin, by its place in the game', [(w, k, N.piece(w, k)['cat'], TP.what(k)) for w, k in kinds if N.piece(w, k)['cat'] != {'tattoo': 'tattoos', 'makeup': 'skin'}[TP.what(k)]][:4])
    mk = [k for w, k in kinds if w == 'lucia' and N._role(w, k) == 'tattoo' and TP.what(k) == 'makeup'][:3]
    nm = N.read('lucia', '\n'.join('0x' + k for k in ['a392aad2'] + mk))['npc']
    check(mk and all(any(k == x for x, _ in nm[CLX.group_of('lucia', k)]) for k in mk), 'make-up goes into the look where its group says, as before', {g: nm[g] for g in CLX.GROUPS})
    card = C._preset(0, 'bella')
    got = {g: {k for k, _ in rd['npc'][g]} for g in CL.GROUPS}
    want = {g: {k for k, _ in card[g]} for g in CL.GROUPS}
    check(got == want and {k for k, _ in rd['npc']['outfit']} == {k for k, _ in card['outfit']}, 'the posted list gives exactly the pieces of the card, her colours too (2.1.8: no barber colour in the card)', (got, want))
    sys.path.insert(0, str(HERE.parent / 'tools'))
    try:
        import gen_new_looks as G
    finally:
        sys.path.remove(str(HERE.parent / 'tools'))
    check(G.NOT.pattern == C._NOT.pattern and not G.MIC_LEFT_OUT and set(G.MIC_ROLES) == LEFT_OUT and C._SHARED[0].get('a392aad2', [(0, '')])[0][1] == 'bella'
          and (0, 'ped_73a079d7') not in C._OURS, 'the generator leaves out what characters.py leaves out; Bella’s head is shared with a look the page leaves out')
    check(D.NEW[-1][1] == 'bella' and 'six.mics.dev' in D.MIC_SOURCE and LEFT_OUT <= {k for g in CL.GROUPS for k, _ in card[g]},
          'the data: Bella last, Mic Scripts named, her tattoos and make-up in her look (2.1.8)')
    j = N.read('jason', BELLA_TEXT)
    jb = {x['id']: x for x in j['pieces']}
    check('no_head' in j['problems'] and all(jb[k]['why'] == 'other' for k in ('a392aad2', '9489247f', '9e2dd625', '7ed2fc44', '1b02918e')),
          'for Jason the list is Lucia’s: her face, hair and clothes are refused as hers, and no look goes in', (j['problems'], {k: jb[k].get('why') for k in ('a392aad2', '9e2dd625', '7ed2fc44')}))


# ---- F (the reading; the saves are in per_save) ----

def eyes():
    bodies = {}
    for (w, sg), p in CL.PRESETS.items():
        for kit, _ in p.get('face') or ():
            if CL.ROLES.get(kit) == 'eyes' and sg != 'own':
                bodies.setdefault(kit, set()).add(w)
    blue_tex = N._albedo(N.EYES_BLUE)
    check(blue_tex and N._albedo(OLD_EYES) and N._albedo(OLD_EYES) != blue_tex and N._albedo('00000000') is None,
          'F eyes: 56fa904d and 854153b3 have a texture of their own (the Albedo of their base state), no record no texture', blue_tex)
    recipe = {k for r in CL.RECIPE.values() for k in getattr(r, 'CACHE_KITS', ())}       # the kits of looks written whole (Niko Bellic)
    check(N.RECIPE_KITS == recipe and NIKO_EYES in recipe and CL.ROLES.get(NIKO_EYES) == 'eyes',
          'F eyes: the kits of looks written whole are known (Niko Bellic’s eye kit 8ef98587 among them)', sorted(N.RECIPE_KITS))
    for who in C.WHO:
        got = N.eye_choices(who)['choices']
        kits = [c['kit'] for c in got]
        tex = [N._albedo(c['kit']) for c in got]
        wrong = [c['kit'] for c in got if c['kit'] not in CL.ALL_CACHE or not N.piece(who, c['kit'])['ok'] or N.piece(who, c['kit'])['role'] != 'eyes'
                 or bodies.get(c['kit']) != {who} or c['kit'] in C.CD.OWN[who]]
        check(len(got) >= 5 and not wrong and all(tex) and len(set(tex)) == len(tex) and len(set(kits)) == len(kits),
              'F eyes %s: %d choices; each has its drawing record, can go in as eyes and is made for this body (only looks of %s wear it); no two share a texture'
              % (who, len(got), who), wrong)
        # every eye kit of this body that could go in has its texture among the choices, and each choice counts the kits of its texture
        mine = [kit for kit, w in bodies.items() if w == {who} and kit in CL.ALL_CACHE and kit not in C.CD.OWN[who] and N.piece(who, kit)['ok']
                and any(named_ok(who, kit, sg) for (w2, sg), p in CL.PRESETS.items() if w2 == who and any(x == kit for x, _ in p['face']))]
        per = {}
        for kit in mine:
            per.setdefault(N._albedo(kit), []).append(kit)
        # (the review of 2.1.17: a kit of a look written whole never stands for its texture, so a texture of such kits only is no choice;
        # this check said set(per) == set(tex) and now says exactly that; no texture of this data is of such kits only)
        offered = {t for t, ks in per.items() if set(ks) - recipe}
        check(set(tex) == offered and all(c['n'] == len(per[t]) for c, t in zip(got, tex)) and not any(k in kits for k, w in bodies.items() if w != {who}),
              'F eyes %s: every eye kit of this body has its texture among the choices (%d kits, %d textures), n is the kits of each texture; no kit of the other body' % (who, len(mine), len(per)))
        check(not recipe & set(kits), 'F eyes %s: no choice is a kit of a look written whole (its confirmed record is not the one the writer has)' % who, sorted(recipe & set(kits)))
        if who == 'jason':
            nt = N._albedo(NIKO_EYES)
            nc = [c for c, t in zip(got, tex) if t == nt]
            check(NIKO_EYES in per.get(nt, ()) and len(nc) == 1 and nc[0]['kit'] != NIKO_EYES and nc[0]['name'] != 'Niko Bellic' and nc[0]['n'] == len(per[nt]),
                  'F eyes jason: the texture of Niko Bellic’s eye kit is offered with another wearer’s kit, named after that wearer (n counts his kit too)', nc)
        blue = [c for c in got if c['blue']]
        names = [c['name'] for c in got]
        check(all(n and not re.search(r'[()<>]', n) for n in names) and got[1:] == sorted(got[1:], key=lambda c: (-c['n'], c['name'].lower(), c['kit'])) if blue else True,
              'F eyes %s: blue first, then the most kits first; every choice named after a character (no brackets)' % who, names)
        if who == 'lucia':
            check(got[0] == {'kit': N.EYES_BLUE, 'name': 'Sam Billysgang', 'blue': True, 'ps5': True, 'n': len(per[blue_tex])} and len(blue) == 1
                  and all(not c['ps5'] for c in got[1:]) and {'Mandy', 'Vicki', 'Valentina', 'Andrea'} <= set(names),
                  'F eyes lucia: Blue first is 56fa904d itself, Sam Billysgang’s, seen on a PS5; the other choices are named after the best-known characters (Mandy, Vicki, ...)', got[:3])
        else:
            check(len(blue) == 1 and blue[0] is got[0] and not blue[0]['ps5'] and N._albedo(blue[0]['kit']) == blue_tex and blue[0]['kit'] != N.EYES_BLUE
                  and not any(c['ps5'] for c in got), 'F eyes jason: his Blue is a kit of his body with the texture of 56fa904d, not tried on a PS5 (ps5 False)', blue)
    # read(eyes=): the pick in the place of the list's eye kit
    r0, r1 = N.read('lucia', EYES_TEXT), N.read('lucia', EYES_TEXT, eyes=N.EYES_BLUE)
    at = [x['id'] for x in r0['pieces']].index(OLD_EYES)
    p1 = r1['pieces'][at]
    same = [x for i, x in enumerate(r0['pieces']) if i != at] == [x for i, x in enumerate(r1['pieces']) if i != at]
    check(r0['eyes'] == {'now': OLD_EYES, 'own': OLD_EYES, 'choices': N.eye_choices('lucia')['choices']} and r1['eyes']['now'] == N.EYES_BLUE and r1['eyes']['own'] == OLD_EYES
          and p1['id'] == N.EYES_BLUE and p1['ok'] and p1['picked'] and p1['was'] == OLD_EYES and p1['role'] == 'eyes' and p1['state'] == CL.BASE and same and not r0['problems'] and not r1['problems'],
          'F eyes read: Blue in the place of the list’s eye kit 854153b3 ("picked", "was"), every other piece as it was; no problem', (r0.get('eyes', {}).get('now'), p1))
    fa0, fa1 = r0['npc']['face'], r1['npc']['face']
    check(len(fa0) == len(fa1) and fa1[fa0.index([OLD_EYES, CL.BASE])] == [N.EYES_BLUE, CL.BASE] and not any(x[0] == OLD_EYES for x in fa1)
          and all(r0['npc'][g] == r1['npc'][g] for g in ('hair', 'body', 'outfit')) and r1['counts'] == r0['counts'],
          'F eyes read: the look has 56fa904d at the place of 854153b3 and nothing else changes', fa1)
    p = N.custom('lucia', dict(r1['npc'], name='Blue eyes'))
    check([N.EYES_BLUE, CL.BASE] in p['face'] and [N.EYES_BLUE, CL.BASE] in p['worn'] and not any(x[0] == OLD_EYES for g in ('face', 'worn') for x in p[g]),
          'F eyes: the writer’s look (npc_ids.custom) holds 56fa904d in its face and in what the outfit worn wears, 854153b3 nowhere', p['worn'])
    check(N.read('lucia', EYES_TEXT, eyes=N.EYES_BLUE) == r1 and N.read('lucia', EYES_TEXT, None, None, None) == r0, 'F eyes read: the same list and pick read the same; no pick is the list as it is')
    # a second eye kit stays out; a list without one gets the pick after its head
    two = N.read('lucia', EYES_TEXT + '\nmore eyes 0x9489247F')
    two1 = N.read('lucia', EYES_TEXT + '\nmore eyes 0x9489247F', eyes=N.EYES_BLUE)
    x2 = next(x for x in two1['pieces'] if x['id'] == '9489247f')
    check('two_eyes' in two['problems'] and not two1['problems'] and not x2['ok'] and x2['why'] == 'eyes' and [x[0] for x in two1['npc']['face'] if C._role('lucia', x[0]) == 'eyes'] == [N.EYES_BLUE],
          'F eyes read: a list with two eye kits: the pick in the place of the first, the second stays out (why eyes), one pair of eyes', (two['problems'], two1['problems'], x2.get('why')))
    # (the review of 2.1.17) a never-seen ID put in as eyes with Use anyway beside the pick: it stays out as the second eye kit, and offers
    # no Use anyway any more (it would only stay out again); it is not in the look, nor in its 'anyway'
    nv, tx = N.piece('lucia', 'deadbeef'), EYES_TEXT + '\nnever seen 0xDEADBEEF'
    u0, u1 = N.read('lucia', tx, {'deadbeef': 'eyes'}), N.read('lucia', tx, {'deadbeef': 'eyes'}, None, N.EYES_BLUE)
    xu = next(x for x in u1['pieces'] if x['id'] == 'deadbeef')
    check(nv.get('never') and 'eyes' in (nv.get('anyway') or ()) and 'two_eyes' in u0['problems'] and not u1['problems'] and not xu['ok'] and xu['why'] == 'eyes'
          and xu.get('never') and 'anyway' not in xu and 'used' not in xu and 'deadbeef' not in (u1['npc'].get('anyway') or {}) and not any(x[0] == 'deadbeef' for x in u1['npc']['face']),
          'F eyes read: a never-seen ID put in as eyes (Use anyway) beside the pick stays out (why eyes), with no Use anyway left; not in the look', xu)
    none = BELLA_TEXT.replace('Eyes 0x9489247F ;', '')
    n0, n1 = N.read('lucia', none), N.read('lucia', none, eyes=N.EYES_BLUE)
    ids1 = [x['id'] for x in n1['pieces']]
    check(n0['eyes']['own'] is None and n0['eyes']['now'] is None and n1['eyes']['now'] == N.EYES_BLUE and ids1[ids1.index('a392aad2') + 1] == N.EYES_BLUE
          and len(n1['pieces']) == len(n0['pieces']) + 1 and [N.EYES_BLUE, CL.BASE] in n1['npc']['face'],
          'F eyes read: a list without an eye kit gets the pick right after its head', ids1[:6])
    # no face (another character's list, or a list of hair only): no Eyes, the pick changes nothing
    j0, j1 = N.read('jason', BELLA_TEXT), N.read('jason', BELLA_TEXT, eyes=N.eye_choices('jason')['choices'][0]['kit'])
    h0 = N.read('lucia', '0x9E2DD625', eyes=N.EYES_BLUE)
    check('eyes' not in j0 and j0 == j1 and 'eyes' not in h0 and not any(x.get('picked') for x in h0['pieces']), 'F eyes read: a list without a face of this character has no Eyes and a pick changes nothing')
    own_head = next(k for k, r in sorted(C.CD.OWN['lucia'].items()) if r == 'head' and k not in N.CHILD)
    oh = N.read('lucia', EYES_TEXT.replace('0xA392AAD2', '0x' + own_head.upper()), eyes=N.EYES_BLUE)
    check('own_head' in oh['problems'] and 'eyes' not in oh and not any(x.get('picked') for x in oh['pieces']), 'F eyes read: her own face: no Eyes ("not yet"), the pick changes nothing')
    # refused: anything but a choice of this character
    jb = N.eye_choices('jason')['choices'][0]['kit']
    for bad, why in ((jb, 'Jason’s Blue for Lucia'), (OLD_EYES, 'an eye kit that is no choice'), ('56FA904D', 'upper case'), ('0x56fa904d', 'with 0x'), (5, 'a number'),
                     (True, 'a bool'), ('', 'empty'), (['56fa904d'], 'a list'), ('9e2dd625', 'a hairstyle')):
        check(raised(N.read, 'lucia', EYES_TEXT, None, None, bad) == 'bad_request', 'F eyes refused: %s (bad_request)' % why)
    check(raised(N.read, 'jason', BELLA_TEXT, None, None, N.EYES_BLUE) == 'bad_request', 'F eyes refused: Lucia’s Blue for Jason (bad_request)')
    check(raised(N.read, 'jason', BELLA_TEXT, None, None, NIKO_EYES) == 'bad_request', 'F eyes refused: Niko Bellic’s eye kit for Jason, no choice (bad_request)')


def failed(fn, path, k):
    """fn(path, k), the checks of one save. (The review of 2.1.17) an error a writer raises where it should refuse (no refusal: an
    exception, as FeatureError items_layout on two saves of 2026-12-20) is a FAIL of that save, with where it was raised, and the
    other saves still run (the run fails all the same)."""
    try:
        fn(path, k)
    except Exception as e:                                   # noqa: BLE001 - every error is a FAIL here, none is passed over
        check(False, '%s/%s: an error, no refusal: %s %s' % (Path(path).parent.name[-14:], Path(path).name, type(e).__name__, e),
              ' | '.join(x.strip() for x in traceback.format_exc().replace(str(HERE) + os.sep, '').strip().splitlines()[-7:-1]))


def named_ok(who, kit, sg):
    """F: a look the choices may be named after (our Characters page's, or one not left out by name)."""
    return (C.WHO.index(who), sg) in C._OURS or not C._NOT.search(CL.PRESETS[(who, sg)].get('name') or '')


# ---- G: 2.1.17 CLEAN REFUSAL ----

def lucia_bad(b):
    """What sgx's inventory reader says of Lucia's inventory: its FeatureError code (guns._view refuses it), or None."""
    from sgx import featurelib as fl, guns
    try:
        ents, secs, *_ = money._load(b)
        guns._view(guns._inventories(secs[money._sec(ents, money.SEC_INV)])[1][0], 'lucia')
    except fl.FeatureError as e:
        return str(e)
    return None


def damaged(b):
    """b with one entry at the end of Lucia's ParentGuids that no row is under (the GUID of a row of hers that is no parent), as a
    car Replace/Remove left the owner's SARC0001 downloads of 2026-12-20 (guns._view: inventory_damaged). Made in memory only."""
    ents, secs, gaps, head, tail = money._load(b)
    ii = money._sec(ents, money.SEC_INV)
    v = money._inventory(secs[ii], 0)
    g = next(x for x in v['guid'] if x not in v['parents'])
    s2 = list(secs)
    s2[ii] = money._parent_index(secs[ii], 0, g)[0]
    return money._rebuild(head, [list(e) for e in ents], s2, gaps, tail)


def clean_refusal(paths):
    """G (2.1.17 CLEAN REFUSAL, engine/characters.py _INV_CODES): on a save whose Lucia inventory sgx's reader refuses (the owner's
    SARC0001 downloads of 2026-12-20 among these saves, and the first other save with such an entry put in, in memory), a look for
    Lucia whose clothes can show (Bella's list from IDs with a shirt that has a drawing record: its rows make characters._check_side
    read her inventory) is refused with 'inventory' (money.patch: playas_inventory, words in 10 languages on the page), and so is
    Bella's card (the Barber's part: until then 'layout'); nothing is written; until then a FeatureError items_layout got out of
    characters.apply and money.patch (2.1.16 too). The same look goes in on the save before the damage.
    2.2.0 SWAP AGAIN: where the only thing wrong is the empty garage an old car change left (characters._homes: those SARC0001), it goes
    out first and all three go in; the entry put in here is another row of hers, so there the refusal stays."""
    import npcwear as NW
    shirt = '60fe8202'                                      # Casual shirt, style 7 (Lucia's): a piece with a drawing record
    rd = N.read('lucia', BELLA_TEXT)
    npc = dict(rd['npc'], name='Bella with a shirt', outfit=[[shirt, CL.BASE]])
    real = [(p, Path(p).read_bytes()) for p in paths]
    bad = [(p, b) for p, b in real if lucia_bad(b)]
    good = next(((p, b) for p, b in real if not lucia_bad(b)), None)
    check(NW.PIECES.get(shirt, {}).get('body') == 'lucia' and [tuple(x) for x in C._fit(0, p=N.custom('lucia', npc))[0]] == [(shirt, CL.BASE)] and good is not None,
          'G: a look for Lucia whose one piece of clothing can show (the shirt), and a save to damage in memory')
    cases = [('%s/%s' % (Path(p).parent.name[-14:], Path(p).name), b, None, p) for p, b in bad]
    if good:
        cases.append(('%s/%s with an empty ParentGuids entry put in' % (Path(good[0]).parent.name[-14:], Path(good[0]).name), damaged(good[1]), good[1], None))
    if not bad:
        print('G: no save of this PC among these has an inventory sgx refuses (the owner\'s SARC0001 of 2026-12-20): only the one made here')
    for name, b, before, path in cases:
        own = C.own(b, 0)
        why = lucia_bad(b)
        got = [raised(money.patch, b, [change(0, 'npc', npc=npc, own=own, here=True)], ROWS),
               raised(C.apply, b, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}], items_max=None),
               raised(C.apply, b, [{'inv': 0, 'look': 'bella', 'clothes': True, 'own': own}])]
        if C._homes(b) is not None:                          # 2.2.0
            out = C.apply(b, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}], items_max=None)[0]
            check(path and why == 'inventory_damaged' and got == ['none'] * 3 and lucia_bad(out) is None and C.read(out)[0]['now'] != 'own'
                  and Path(path).read_bytes() == b,
                  '%s: Lucia\'s inventory can\'t be read (%s) for what an old car change left: it goes out, the looks go on (2.2.0)' % (name, why), got)
            continue
        check(why in ('inventory_damaged', 'guns_layout') and got == ['playas_inventory', 'inventory', 'inventory']
              and (path is None or Path(path).read_bytes() == b),
              '%s: Lucia\'s inventory can\'t be read (%s): a look whose clothes can show and Bella\'s card are refused cleanly (money.patch '
              'playas_inventory, characters.apply inventory), no error gets out, nothing written (the save on disk as it was; 2.1.17)'
              % (name, why), got)
        if before is not None:
            check(raised(money.patch, before, [change(0, 'npc', npc=npc, own=C.own(before, 0), here=True)], ROWS) == 'none',
                  '%s: on the save before the damage the same look goes in' % name)


def main():
    texts()
    eyes()
    paths = saves(int(sys.argv[sys.argv.index('--most') + 1]) if '--most' in sys.argv else 20)
    print('saves: %d (%.0f s)' % (len(paths), time.time() - T0), flush=True)
    check(len(paths) >= (15 if '--most' not in sys.argv else 1), 'about 20 real saves of this PC were found', len(paths))
    for k, p in enumerate(paths):
        t = time.time()
        sha = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        failed(per_save, p, k)
        check(hashlib.sha256(Path(p).read_bytes()).hexdigest() == sha, 'the save on disk is as it was')
        print('  %2d %s  %.1f s' % (k + 1, Path(p).name, time.time() - t), flush=True)
    if paths:
        refusals(Path(paths[0]).read_bytes())
    try:                                                     # 2.1.17 CLEAN REFUSAL
        clean_refusal(paths)
    except Exception as e:                                   # noqa: BLE001 - every error is a FAIL here
        check(False, 'G: the clean refusal could not be checked: %s %s' % (type(e).__name__, e),
              ' | '.join(x.strip() for x in traceback.format_exc().replace(str(HERE) + os.sep, '').strip().splitlines()[-7:-1]))
    print('%d passed, %d failed (%.0f s)' % (len(OK), len(BAD), time.time() - T0))
    sys.exit(1 if BAD else 0)


if __name__ == '__main__':
    main()

# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Two fixes of Save Garage 1.65.0 by NotHGM, ported by hand into engine/sgx164/charlooks.py for editor 2.1.8 (each marked
'1.65.0' where it is; engine/sgx164/SOURCE.txt), and what they change on the Character Swap page (engine/characters.py).
Real saves of this PC (testdata/learn), read only; every edit is in memory.

9c6b410 (npcskin-165, his GitHub #539): a face-and-hair swap keeps the player's own complexion unless the look brings its own
  (before, the own one went out and nothing came in: a wrong default skin tone under the new head). Checked on real saves with
  Jason's own complexion 55a08b23: a look of the people of the streets keeps it in every look record with a face, reads as itself,
  the same again changes nothing, "Back" with the copy gives the whole save back; a look with a complexion of its own still takes
  the own one out. His look_note gives such a look FACE_LOOK_NOTE (the page does not show his look notes: nothing more there).
7f67a85 (nowshare-160): now() names the look that accounts for the most of the records' kits, the share only where that ties. His
  own cases (a part of a big look is not read as a small one with the same head and eyes; a whole small look stays itself; Niko
  over Kodak), on his table here (1.64.0's data: Redneck Pool (F) is face and hair there, so his partial-save case is the whole
  look here), and the case this editor has: the save the owner's TEST 5 started from (Save Garage's bella_npc15 with his hair,
  the brows dropped by the game) holds three of the JOH Hostess card's pieces and two of the Tourist's, and is read as the card
  (the share alone read it as the Tourist). The page's own reader (characters._theirs) decides the same way.
56436e8 (Redneck Pool (F) as a whole look) is not ported: the page does not offer that look (its head is the one of the card
  Yacht Crew Mid (F): one look a head, characters._more); test_characters.py checks that it is not a card.

Run: python -B engine/test_sg165_fixes.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import hostess as HO  # noqa: E402
from sgx import charlooksdata as CD  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402
from sgx import outfitshare as OSH  # noqa: E402
import json  # noqa: E402

PASS, FAIL = [], []


def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    print('PASS' if ok else 'FAIL', name, '' if ok else str(detail)[:400], flush=True)


def recs(kits):
    """One look record holding these kits (now() reads the kits only)."""
    return [(0x3db5f65a, (0, 0), [(k, CL.BASE) for k in kits])]


def kits_of(who, pid):
    p = CL.PRESETS[(who, pid)]
    return [k for g in CL.GROUPS for k, _ in p[g]]


def saves():
    for d in (HERE / 'testdata' / 'learn', Path.home() / 'Desktop' / 'gta6-save-editor-main' / 'engine' / 'testdata' / 'learn'):
        got = sorted(d.glob('save0[1-8].dat')) if d.is_dir() else []
        if len(got) == 8:
            return got
    return []


def complexion():
    own_cx = {k for k, r in CD.OWN['jason'].items() if r == 'complexion'}
    people = next(x['id'] for x in C.looks() if x['inv'] == 1 and x['kind'] == 'people'
                  and not any(CL._role('jason', k) == 'complexion' for g in CL.GROUPS for k, _ in C._preset(1, x['id'])[g]))
    cast = next(x['id'] for x in C.looks() if x['inv'] == 1 and x['kind'] != 'people'
                and any(CL._role('jason', k) == 'complexion' and k not in CD.OWN['jason'] for k, _ in C._preset(1, x['id'])['face']))
    check(CL.keeps_own('jason', '55a08b23', CL.PRESETS[('jason', people)]) and not CL.keeps_own('jason', '55a08b23', CL.PRESETS[('jason', cast)]),
          '9c6b410 keeps_own: the own complexion stays under a look without one (%s), not under a look with its own (%s)' % (people, cast))
    check(CL.look_note(CL.PRESETS[('jason', people)]) == {'lookNote': CL.FACE_LOOK_NOTE}
          and CL.look_note(CL.PRESETS[('lucia', 'redneck17b')])['lookNote'] == CL.LOOK_NOTES[('lucia', 'redneck17b')]['note'],
          '9c6b410 look_note: a face-and-hair look gets FACE_LOOK_NOTE, a look with its own note keeps it')
    n = 0
    for path in saves():
        b = path.read_bytes()
        if C.read(b)[1]['now'] != 'own':
            continue
        s = C._state(C._section(b), 1)
        mine = {k: [x for x, _ in s['kits'][k] if x in own_cx] for k in s['faces']}
        if not all(mine.values()):
            continue
        own = C.own(b, 1)
        out, _ = C.apply(b, [{'inv': 1, 'look': people, 'own': own}])
        so = C._state(C._section(out), 1)
        r = C.read(out)[1]
        check(all(set(mine[k]) <= {x for x, _ in so['kits'][k]} for k in so['faces']) and r['now'] == people and not r['again']
              and C.apply(out, [{'inv': 1, 'look': people, 'own': own}]) == (out, []), '%s: %s keeps Jason’s own complexion in every look record with a face, reads as itself, again nothing' % (path.name, people))
        back, _ = C.apply(out, [{'inv': 1, 'look': 'own', 'own': own}])
        ents, secs, gaps, head, tail = C.money._load(b)
        check(back == C.money._rebuild(head, [list(e) for e in ents], secs, gaps, tail), '%s: back with the copy: the whole save' % path.name)
        out2, _ = C.apply(b, [{'inv': 1, 'look': cast, 'own': own}])
        s2 = C._state(C._section(out2), 1)
        check(not any(x in own_cx for k in s2['faces'] for x, _ in s2['kits'][k]), '%s: %s brings its own complexion: Jason’s goes' % (path.name, cast))
        n += 1
        if n == 3:
            break
    check(n == 3, '9c6b410 ran on 3 real saves with Jason’s own complexion', n)


def nowshare():
    face_hair = ['9aafe86d', '9a20772d', 'adb206b7', '85b3e49b', 'da4d2c04', 'ed030e9a', 'd0ca3df5', '2610cc2d', 'b729b424']
    check(CL.now('lucia', recs(face_hair)) == 'redneck17b' and CL.now('lucia', recs(kits_of('lucia', 'redneck17b'))) == 'redneck17b',
          '7f67a85 his case: Redneck Pool (F)’s face and hair read as her, not as Yacht Crew Mid (F)')
    check(CL.now('lucia', recs(kits_of('lucia', 's_f_x_aa_yachtcrewmid_00'))) == 's_f_x_aa_yachtcrewmid_00', '7f67a85 his case: a whole Yacht Crew Mid (F) stays Yacht')
    check(CL.now('jason', recs(sorted(CL.LEGACY[('jason', 'hitman')]))) == 'hitman', '7f67a85 his case: Niko Bellic over Kodak, unchanged')
    g = ['3cd8ba84', '9a20772d', 'adb206b7', '0729c39e', '2c95832e', '9b192bf8', '076fa456', '103632d5']    # G: his bella_npc15, brows dropped
    tourist = kits_of('lucia', 'ped_faca9bc2')
    have, card = set(g), {k for k in kits_of('lucia', HO.ID) if k not in CD.OWN['lucia']}
    his = {k for k in tourist if k not in CD.OWN['lucia']}
    check(len(have & card) / len(card) < len(have & his) / len(his) and len(have & card) > len(have & his),
          '7f67a85 our case: G holds more of the card than of the Tourist, a smaller share of it (the share alone read the Tourist)')
    check(CL.now('lucia', recs(g)) == HO.ID and CL.now('lucia', recs(tourist)) == 'ped_faca9bc2',
          '7f67a85 our case: now() reads G as the card, a whole Tourist as the Tourist')
    check(C._faces(0, have) == ({HO.ID}, False, False) and C._faces(0, set(tourist)) == (set(), False, True),
          '... and the page’s reader the same: G is the card, a Tourist save a look the page does not offer (mixed)')


def sharefile():
    """2.1.10: e09d116 (his 1.65.0): an outfit file whose character is a list or an object is share_bad_file, not an
    internal error (before: 'who not in LETTER' raised TypeError on a list or a dict)."""
    good = OSH.build_file([{'character': 'lucia', 'label': 'cbe62f7c', 'kits': [['1a2b3c4d', '44e21c90']]}])
    check(len(OSH.parse_file(good)) >= 1, 'e09d116: a good outfit file still reads')
    for bad in (['lucia'], {'lucia': 1}, 7, None):
        obj = json.loads(good)
        obj['outfits'][0]['character'] = bad
        try:
            OSH.parse_file(json.dumps(obj))
            got = 'read'
        except Exception as e:                            # noqa: BLE001 - the code is what this checks
            got = getattr(e, 'code', None) or str(e) or type(e).__name__
            got = got if isinstance(got, str) else type(e).__name__
        check(got == 'share_bad_file', 'e09d116: character %r -> share_bad_file' % (bad,), got)


def main():
    complexion()
    nowshare()
    sharefile()
    print('test_sg165_fixes: %d/%d passed' % (len(PASS), len(PASS) + len(FAIL)))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())

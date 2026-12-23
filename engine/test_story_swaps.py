# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2.2.0 CHARACTER SWAP, EVERY STORY LOOK: the whole way a user goes, for every story person and monster of both characters. Astra XO by
JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor), Discord https://discord.gg/vmpcVMerAN, GPL-3.0.

The owner, 2026-12-22: "for the character swap, they have all to work ... the storyline NPCs, Mandy, and all of this ... these have to work
100%". Each look goes this way on one of 20 real saves (testdata/learn and the copies the development machine read, read only, in memory),
through the app's own Prepare on a temp folder of its own (test_stay_on.App: no PS5, no network, nothing of the user's):
  on       the look with its clothes (where it has some): it goes through, the save reads as that look with nothing to put on again, the
           face (head, eyes, hair, brows, hands) has its places in the 23 the game keeps, the other character is as before, the file ends
           as the game ends it
  game     a save in the game (test_stay_on.game_saves: 23 places kept): the look still reads as itself, its head and hair still drawn; what
           comes off is only what late() named before
  top      a shop hat (wear_now) and a hairstyle of the barber's over it, in one Prepare: both on, the look still that look; where it asks to
           be put on again (after the save in the game), doing so keeps the hairstyle (and the hat, for a look without clothes)
  second   a second swap on that same save, to another look of the same character: it reads as that one; and a save in the game
  back     "Back" to the own look: own, nothing to put on again, the own beard rows as before
  again    the first look once more, now without its clothes: it reads as that look, and none of its NPC clothes is on
Run: python -B engine/test_story_swaps.py [k/N] [lucia|jason|monster|story|<look id> ...]
     k/N: only every N-th look, from the k-th (0-based): parts that run at the same time; 355 looks in 40 parts: 9 looks, 3 to 5
     minutes each on a busy PC (about 20 s a look).
     STORY_SWAPS_OUT=<file.json>: what each look did, for the counts (by look: steps passed, the late pieces, the words of a failure)."""
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import characters as C            # noqa: E402
import npcwear as NW              # noqa: E402
import stay_on as SO              # noqa: E402
import test_stay_on as TS         # noqa: E402
import test_swap_faults as SF     # noqa: E402
import wear_now as W              # noqa: E402
from sgx164 import barber as BB   # noqa: E402

T0 = time.time()
WHO = NW.WHO
FACE = ('head', 'eyes', 'hair', 'brows', 'hands')
# the real saves besides testdata/learn: copies the development machine read (2026-12-22), the first one that is there of each; nine with
# both own looks (small to big), one with Mandy on, one with a mixed look, one with Vicki and Andrés on. A PC without them uses learn only.
MORE = ['20261210-193344/dec/sdimg_SAVEDATASARC0000/SARC0000', '20261125-111950/dec/sdimg_SAVEDATASARC0003/SARC0003',
        '20261208-154715/dec/sdimg_SAVEDATASARC0006/SARC0006', '20261126-163925/dec/sdimg_SAVEDATASARC0009/SARC0009',
        '20261203-173334/dec/sdimg_SAVEDATASARC0004/SARC0004', '20261206-155607/dec/sdimg_SAVEDATASARC0000/SARC0000',
        '20261201-182915/dec/sdimg_SAVEDATASARC0004/SARC0004', '20261202-201213/dec/sdimg_SAVEDATASARC0008/SARC0008',
        '20261207-210431/dec/sdimg_SAVEDATASARC0004/SARC0004', '20261211-105543/dec/sdimg_SAVEDATASARC0005/SARC0005',
        '20261212-221935/dec/sdimg_SAVEDATASARC0001/SARC0001', '20261212-111838/dec/sdimg_SAVEDATASARC0005/SARC0005']
SESSIONS = next(iter((Path.home() / 'GTA6SaveEditor' / 'consoles').glob('*')), Path('none')) / 'sessions'


def saves():
    """[(name, path)] of the saves there are: learn 1..8, then the others."""
    out = [('learn%02d' % n, next(p for p in (r / 'learn' / ('save%02d.dat' % n) for r in TS.ROOTS) if p.is_file())) for n in range(1, 9)]
    return out + [('real%02d' % i, SESSIONS / x) for i, x in enumerate(MORE, 1) if (SESSIONS / x).is_file()]


def story():
    """Every look the page shows as a story person or a monster: [(inv, id, name, kind, seen, has clothes that can show, own body: a body of its own or clothes that always come with it)].
    (A look none of whose clothes can show, its card's 'fit' {'show': 0}, goes on with face and hair only: characters.py, LOOK CLOTHES
    THAT SHOW.)"""
    return [(x['inv'], x['id'], x['name'], x['kind'], x['seen'], bool(x['clothes']) and x.get('fit', {}).get('show') != 0, bool(x.get('ownBody') or x.get('whole')))
            for x in C.looks() if x['kind'] in ('story', 'monster')]


def face_kits(b, nth):
    """The kits of the face that are worn now ({kit: role})."""
    s = C._state(C._section(b), nth)
    return {k: C._role(WHO[nth], k) for k, _ in s['kits'][C.PA.BASE] if C._role(WHO[nth], k) in FACE}


def first_style(who):
    return next(iter(BB.OFFER[who]['style']))['id']


def walk(job):
    """One look the whole way. -> (look, checks, failures, notes)"""
    i, (inv, look, name, kind, seen, has, own_body), (sname, path), (other, oname) = job
    tell, notes = TS.Tell(), {'save': sname, 'seen': seen, 'kind': kind, 'name': name, 'steps': {}}
    b0 = Path(path).read_bytes()
    w = SF.Way(tell, b0, inv, '%s %s (%s) on %s' % (WHO[inv], look, name, sname))
    step = lambda k, ok: notes['steps'].__setitem__(k, bool(ok)) or ok                       # noqa: E731
    try:
        had, grm = C._state(C._section(b0), 1 - inv), SF.groom(b0, inv)
        start = w.row['now']
        # -- on
        n0 = len(tell.bad)
        if not w.look(look, clothes=has, what='the look%s' % (' with its clothes' if has else '')):
            notes['why'] = w.no[:2]
            step('on', False)
            return look, tell.n, tell.bad, notes
        r = w.row
        tell(r['now'] == look and not r['again'] and r['problem'] is None, w.tag + ': it reads as that look, nothing to put on again', (r['now'], r['again'], r['problem']))
        tell(not has or own_body or r['clothes'], w.tag + ': its clothes are on', r['clothes'])
        late = [x for y in SO.late(w.b, (inv,)) for x in y['late']]
        notes['late'] = sorted({x['role'] or x['name'] or x['kit'] for x in late})
        tell(not [x for x in late if x['role'] in FACE], w.tag + ': the face has its places in the 23 the game keeps', late)
        tell(TS.entries(w.b, 1 - inv) == TS.entries(b0, 1 - inv) and C._state(C._section(w.b), 1 - inv)['kits'] == had['kits'],
             w.tag + ': the other character is as before')
        face, dressed = face_kits(w.b, inv), set(w.clothes) - {k for k, _, s in W.read(b0)[inv]['on'] if s}
        tell(any(v == 'head' for v in face.values()), w.tag + ': a head is worn', face)
        step('on', len(tell.bad) == n0)
        # -- game
        n0 = len(tell.bad)
        g = TS.game_saves(w.b, inv)
        r = next(x for x in C.read(g) if x['inv'] == inv)
        tell(r['now'] == look, w.tag + ': after a save in the game it still reads as that look', r['now'])
        lost = set(TS.worn(w.b, inv)) - set(TS.worn(g, inv))
        tell(lost <= {x['kit'] for x in late}, w.tag + ': after a save in the game only what late() named comes off', sorted(lost - {x['kit'] for x in late}))
        tell(not lost & set(face) and face_kits(g, inv) == face, w.tag + ': the face stays after a save in the game', sorted(lost & set(face)))
        notes['lost'] = len(lost)
        notes['againAfterGame'] = bool(r['again'])
        step('game', len(tell.bad) == n0)
        w.b = g
        # -- top
        n0 = len(tell.bad)
        hat, style = SF.shop(inv, SF.HAT), first_style(WHO[inv])
        if own_body:                                         # nothing goes on over a monster with its own body (stay_on), Niko's recipe keeps
            #                                                  his hair (look_hair LEFT 'recipe'): it may say no
            made = w.go('a hat and a hairstyle over it', want=None, wearNow=[{'inv': inv, 'on': [list(hat)], 'off': []}], barber={WHO[inv]: {'style': style}})
            notes['topOwnBody'] = made or w.no[:2]
        elif w.go('a hat and a hairstyle over it', wearNow=[{'inv': inv, 'on': [list(hat)], 'off': []}], barber={WHO[inv]: {'style': style}}):
            r = w.row
            tell(hat[0] in w.clothes, w.tag + ': the hat is on', w.clothes)
            tell(style in SF.groom(w.b, inv)['style'] or style in {k for k, _ in w.state['kits'][C.PA.BASE]}, w.tag + ': the hairstyle is on', SF.groom(w.b, inv)['style'])
            tell(r['now'] == look and (not r['again'] or notes['againAfterGame']), w.tag + ': still that look, nothing new to put on again', (r['now'], r['again']))
            notes['againAfterTop'] = bool(r['again'])
            if r['again']:                                   # 2026-12-23: what "Put it on again" writes now keeps the user's own hairstyle
                keep = w.b                                   # (the Demon, Lord Demon, Donnie 2 after a save in the game lost it so)
                if w.look(look, clothes=has, what='put it on again over the hat and hairstyle'):
                    tell(style in SF.groom(w.b, inv)['style'] or style in {k for k, _ in w.state['kits'][C.PA.BASE]}, w.tag + ': "put it on again" keeps the hairstyle', SF.groom(w.b, inv)['style'])
                    tell(has or hat[0] in w.clothes, w.tag + ': "put it on again" keeps the hat', w.clothes)
                w.b = keep
        else:
            notes['why'] = w.no[:2]
        step('top', len(tell.bad) == n0)
        # -- second
        n0 = len(tell.bad)
        if w.look(other, what='a second swap, to %s' % other):
            r = w.row
            tell(r['now'] == other and not r['again'], w.tag + ': it reads as %s, nothing to put on again' % other, (r['now'], r['again']))
            w.b = TS.game_saves(w.b, inv)
            tell(w.row['now'] == other, w.tag + ': and after a save in the game', w.row['now'])
        else:
            notes['why'] = w.no[:2]
        step('second', len(tell.bad) == n0)
        # -- back
        n0 = len(tell.bad)
        if w.look('own', what='back to the own look'):
            r, got = w.row, SF.groom(w.b, inv)
            tell(r['now'] == 'own' and not r['again'], w.tag + ': it reads as the own look, nothing to put on again', (r['now'], r['again']))
            tell(start != 'own' or (got['beard'] == grm['beard'] and got['beardColour'] == grm['beardColour']), w.tag + ': the own beard rows as before', (grm, got))
            tell(not {k for k in TS.worn(w.b, inv) if C._role(WHO[inv], k) == 'head'} - set(face_kits(b0, inv)) or start != 'own',
                 w.tag + ': the own head is back', face_kits(w.b, inv))
        else:
            notes['why'] = w.no[:2]
        step('back', len(tell.bad) == n0)
        # -- again
        n0 = len(tell.bad)
        if w.look(look, what='the look once more, without its clothes'):
            r = w.row
            tell(r['now'] == look and not r['again'], w.tag + ': it reads as that look again', (r['now'], r['again']))
            tell(own_body or start != 'own' or not dressed & set(w.clothes), w.tag + ': none of its clothes is on now', sorted(dressed & set(w.clothes)))
            #  (a save that came with another look on has no own look to go back to: "Back" keeps the clothes worn then, characters.backStart)
        else:
            notes['why'] = w.no[:2]
        step('again', len(tell.bad) == n0)
        return look, tell.n, tell.bad, notes
    finally:
        shutil.rmtree(w.A.tmp, ignore_errors=True)


def jobs(argv):
    part = next((x for x in argv if '/' in x), None)
    words = [x for x in argv if '/' not in x]
    looks, places = story(), saves()
    out = []
    for i, x in enumerate(looks):
        inv, look, name, kind = x[:4]
        if words and not ({look, kind, WHO[inv]} & set(words)):
            continue
        mine = [y for y in looks if y[0] == inv]
        nxt = mine[(mine.index(x) + 7) % len(mine)]              # the second swap goes to a look a few cards on
        out.append((i, x, places[i % len(places)], nxt[1:3]))
    if part:
        k, n = (int(v) for v in part.split('/'))
        out = [j for j in out if j[0] % n == k]
    return out


def main():
    todo, n, bad, rows = jobs(sys.argv[1:]), 0, [], {}
    for j in todo:
        try:
            look, m, b, note = walk(j)
        except Exception:  # noqa: BLE001 (a look that breaks is one FAIL; the others run)
            import traceback
            look, m, b, note = j[1][1], 1, ['%s broke: %s' % (j[1][1], traceback.format_exc()[-900:])], {'steps': {}}
        n += m
        bad += b
        rows['%d:%s' % (j[1][0], look)] = dict(note, fails=b)
        print('  %-5s %-34s %-8s %s' % (WHO[j[1][0]], look, note.get('save', ''), ' '.join(k + ('' if v else '!') for k, v in note['steps'].items())), flush=True)
    for x in bad:
        print('    FAIL', x)
    if os.environ.get('STORY_SWAPS_OUT'):
        Path(os.environ['STORY_SWAPS_OUT']).write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding='utf-8')
    print('test_story_swaps: %d/%d passed   (%d looks, %.0f s)' % (n - len(bad), n, len(todo), time.time() - T0))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

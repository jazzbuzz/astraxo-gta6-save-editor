# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Saved NPCs in Build from IDs (editor 2.1.10, Trial: engine/npc_ids.py people() and read(pick)): a Kerosene saved_npcs.ini (or
some of its lines) and a PS5 menu's NPC dump read as one person's kits. Uses the real saves of this PC that test_npc_build.py uses
(newest first; a .secrets folder and config.json are never opened), READ ONLY: every edit is made in memory, nothing is written back
or sent, no PS5 is contacted.

  K1 A Kerosene file (two people, notes and blank lines around): each line one person, named by our Characters page where it knows
     the model (cs_vicki -> Vicki), its look number kept; each kit at the base state; the category after each kit is never a piece;
     a person reads exactly as the plain list of its kits reads; the first person when none is picked.
  K2 An NPC dump (JSON): its kits with their states ("var"), its hair colours, its name and model; the same as the plain list.
  K3 Untrusted text: a pick past the last, a bool or a text is refused; at most MAX_PEOPLE people and MAX_IDS kits a person; nothing
     past MAX_PASTE is read; malformed kits, zero kits and odd models are dropped, never fixed; broken or deep JSON and a text with
     no line read as a plain list (as before); a plain list reads as before (no 'people').
  K4 On real saves: Bella's card as a Kerosene line goes in as a look of its own (the Characters writer): every record with a face
     holds each piece, the outfit worn her clothes that can show (2.1.17 LOOK CLOTHES THAT SHOW: only those with a drawing record;
     none of hers, so the log and the Characters page say no clothes); the same again changes nothing; back with the kept copy gives the save back byte
     for byte. A man's card for Jason the same way on a few saves. 2.1.17 Eyes: the same line with Blue (56fa904d) picked under Eyes:
     every record with a face and the worn record hold 56fa904d, the render cache its record, her own eye kit and its entry gone, back
     byte for byte; on a few saves the man's line for Jason with his Blue the same way (the first 3 saves where his own look is on and
     the dancer went in: counted, not by place, so a save that fails before does not take one; at least one).
     An error a writer raises where it should refuse is a FAIL of that save, and the other saves still run (test_npc_build.failed).
  K5 2.1.17 Eyes (Trial) on a saved NPC: the person picked with Blue reads exactly as the plain list of its kits with Blue (the people
     and the pick stay); a person without a face has no Eyes and a pick changes nothing; Jason's Blue for Lucia is refused.
Run: python -B engine/test_npc_kerosene.py [--most N]"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import money  # noqa: E402
import npc_ids as N  # noqa: E402
import test_npc_build as TB  # noqa: E402  (its helpers: saves, holds, change, same_file, card_kits, check)
from sgx164 import charlooks as CL  # noqa: E402

check, T0 = TB.check, time.time()
JASON = []                                                   # K4: the saves Jason's lines were tried on (at most 3)


def kits_of(inv, look):
    groups, outfit = TB.card_kits(inv, look)
    return [k for g in CL.GROUPS for k, _ in groups[g]] + [k for k, _ in outfit]


def line(n, model, kits, cat='e42fa6f7', look=3):
    return 'npc.%d=%s|look:%d,' % (n, model, look) + ','.join('=%s:%s' % (k, cat) for k in kits)


def plain(kits, states=None):
    return '\n'.join('0x%s · %s' % (k, (states or {}).get(k, 'base')) for k in kits)


def same_read(a, b):
    keep = ('pieces', 'counts', 'npc', 'problems', 'match')
    return {k: a[k] for k in keep} == {k: b[k] for k in keep}


def k1():
    bella, vicki = kits_of(0, 'bella'), kits_of(0, 'vicki')
    cat = next(c for c in ('e42fa6f7', 'd7c6badd', '86397e66') if c not in set(bella) | set(vicki))
    text = '[Saved NPCs]\n; saved by Kerosene\n\n' + line(1, 'cs_vicki', vicki, cat, 2) + '\n' + line(2, 'a_f_y_joh_dancer_00', bella, cat, 10) + '\nname.1=Vicki\n'
    folks = N.people(text)
    check([(f['n'], f['model'], f['label'], f['look'], len(f['kits']), f['src']) for f in folks]
          == [(1, 'cs_vicki', 'Vicki', 2, len(vicki), 'kerosene'), (2, 'a_f_y_joh_dancer_00', '', 10, len(bella), 'kerosene')],
          'K1 a Kerosene file: two people, in order, Vicki named by our page, the look numbers kept', [(f['n'], f['label'], f['look']) for f in folks])
    check(all(s == N.BASE for f in folks for _, s in f['kits']), 'K1 every kit of a line at the base state')
    r0, r1 = N.read('lucia', text), N.read('lucia', text, pick=1)
    check(r0['pick'] == 0 and r0['src'] == 'kerosene' and [p['label'] for p in r0['people']] == ['Vicki', ''] and [p['count'] for p in r0['people']] == [len(vicki), len(bella)],
          'K1 read: the first person when none is picked, all people listed with their counts', (r0['pick'], r0['people']))
    check(not any(p['id'] == cat for r in (r0, r1) for p in r['pieces']), 'K1 the category after each kit is never read as a piece')
    check(same_read(r0, N.read('lucia', plain(vicki))) and same_read(r1, N.read('lucia', plain(bella))),
          'K1 each person reads exactly as the plain list of its kits')
    check(r1['match'] and r1['match']['id'] == 'bella' and r1['match']['share'] >= 0.9 and r0['match'] and r0['match']['id'] == 'vicki',
          'K1 the cards are found: Bella for the dancer, Vicki for cs_vicki', (r0['match'], r1['match']))
    one = N.read('lucia', line(7, 'cs_vicki', vicki[:3], cat))
    check(len(one['people']) == 1 and one['people'][0]['n'] == 7 and one['pick'] == 0, 'K1 one line pasted alone is read the same way', one['people'])


def k2():
    bella = kits_of(0, 'bella')
    groups, outfit = TB.card_kits(0, 'bella')
    states = {k: s for g in CL.GROUPS for k, s in groups[g]}
    states.update({k: s for k, s in outfit})
    items = [{'item': '0x' + k.upper(), 'var': '0x' + states[k]} for k in bella]
    dump = json.dumps({'model_hash64': '0x4280DAAFAEE27BD2', 'name': 'Bella <dump>\u0007', 'items': items + [{'item': 'nothex'}, 5, {'item': '0x00000000'}],
                       'hair_color_primary': '0x45225f28', 'body_fat': 0.4}, indent=1)
    f = N.people(dump)
    check(len(f) == 1 and f[0]['src'] == 'dump' and f[0]['model'] == '0x4280daafaee27bd2' and f[0]['name'] == 'Bella dump',
          'K2 an NPC dump: one person, its model, its name cleaned', f and {k: f[0][k] for k in ('model', 'name', 'src')})
    got = dict(f[0]['kits'])
    check(all(got.get(k) == states[k] for k in bella) and '45225f28' in got and '00000000' not in got and len(got) == len(set(bella) | {'45225f28'}),
          'K2 its kits with their states ("var"), its hair colour, junk and zero kits dropped', len(got))
    r = N.read('lucia', dump)
    check(r['src'] == 'dump' and same_read(r, N.read('lucia', plain(list(got), got))), 'K2 it reads exactly as the plain list of its kits with their states')


def k3():
    vicki = kits_of(0, 'vicki')
    text = line(1, 'cs_vicki', vicki) + '\n' + line(2, 'cs_vicki', vicki)
    for bad in (2, -1, True, '1', 1.0):
        check(TB.raised(N.read, 'lucia', text, None, bad) == 'bad_request', 'K3 a pick of %r is refused' % (bad,))
    many = '\n'.join(line(i, 'cs_vicki', vicki[:2]) for i in range(1, N.MAX_PEOPLE + 6))
    check(len(N.people(many)) == N.MAX_PEOPLE, 'K3 at most MAX_PEOPLE people', len(N.people(many)))
    big = line(1, 'cs_vicki', ['%08x' % (0x10000000 + i) for i in range(N.MAX_IDS + 40)])
    check(len(N.people(big)[0]['kits']) == N.MAX_IDS, 'K3 at most MAX_IDS kits a person')
    late = ' ' * N.MAX_PASTE + '\n' + line(1, 'cs_vicki', vicki[:2])
    check(N.people(late) == [], 'K3 nothing past MAX_PASTE is read')
    junk = 'npc.1=cs_vicki|look:2,=zzzzzzzz:12345678,=1234567:12345678,=123456789:12345678,=00000000:12345678,=%s:1234567,=%s:12345678' % (vicki[0], vicki[1])
    f = N.people(junk)
    check(f and [k for k, _ in f[0]['kits']] == [vicki[1]], 'K3 malformed and zero kits dropped, never fixed', f and f[0]['kits'])
    for model, want in (('CS_Vicki', 'cs_vicki'), ('a b', ''), ('<script>', ''), ('0x0', ''), ('0x' + 'f' * 17, ''), ('', '')):
        f = N.people('npc.1=%s|look:1,=%s:12345678' % (model, vicki[0]))
        check(f and f[0]['model'] == want, 'K3 the model %r reads as %r' % (model, want), f and f[0]['model'])
    deep = '[' * 100000 + ']' * 100000
    check(TB.raised(N.read, 'lucia', deep) == 'none' and N.people('{' + deep) == [] and N.people('{"items": "x"}') == [],
          'K3 broken or deep JSON is no dump (read as a plain list, no error)')
    plain_r = N.read('lucia', plain(vicki))
    check('people' not in plain_r and 'pick' not in plain_r, 'K3 a plain list reads as before (no people)')
    check('people' not in N.read('lucia', 'npc.1=cs_vicki ' + plain(vicki[:2])), 'K3 a text with no saved-NPC line (no bar) reads as a plain list')


def k4(path, k):
    b = Path(path).read_bytes()
    name = '%s/%s' % (Path(path).parent.name[-14:], Path(path).name)
    own = C.own(b, 0)
    if own is None:
        check(False, '%s: Lucia’s own look can be kept' % name)
        return
    text = line(1, 'cs_vicki', kits_of(0, 'vicki')[:4]) + '\n' + line(2, 'a_f_y_joh_dancer_00', kits_of(0, 'bella'))
    rd = N.read('lucia', text, pick=1)
    npc = dict(rd['npc'], name='Dancer from Kerosene')
    if rd['problems']:
        check(False, '%s: the dancer from Kerosene can go in' % name, rd['problems'])
        return
    try:
        out, log = money.patch(b, [TB.change(0, 'npc', npc=npc, own=own, here=True)], TB.ROWS)
    except money.SaveError as e:
        check(False, '%s: the dancer from Kerosene goes in' % name, e)
        return
    p = N.custom('lucia', npc)
    # 2.1.17 LOOK CLOTHES THAT SHOW (engine/characters.py; this branch has both it and 2.1.17 Eyes): a look whose clothes nobody saw
    # work brings only those with a drawing record (characters._fit), as test_npc_build A and B check it: none of the dancer's (Bella's
    # 8) has one, so the outfit worn holds those that can show (none), the log and the Characters page say no clothes (until 2.1.16
    # the outfit worn held all of them, without drawing data)
    on = C._fit(0, p=p)[0]
    ok, bad = TB.holds(out, 0, {g: [tuple(x) for x in p[g]] for g in CL.GROUPS}, on, bool(on))
    check(ok and log and log[0].get('npc') == p['id'] and log[0].get('clothes') is bool(on) and C.read(out)[0]['clothes'] is bool(on),
          '%s: every record with a face holds each piece of the line, the outfit worn its clothes that can show (2.1.17: %d of %d)'
          % (name, len(on), len(p['outfit'])), (bad, log))
    check(C.apply(out, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}]) == (out, []), '%s: the same again changes nothing' % name)
    back, _ = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
    check(TB.same_file(back, b), '%s: back with the kept copy: the save byte for byte' % name)
    # 2.1.17 Eyes: the dancer's line with Blue picked under Eyes, in the place of her own eye kit
    rb = N.read('lucia', text, pick=1, eyes=N.EYES_BLUE)
    own_eye = rb.get('eyes', {}).get('own')
    try:
        outb, _ = money.patch(b, [TB.change(0, 'npc', npc=dict(rb['npc'], name='Dancer with Blue eyes'), own=own, here=True)], TB.ROWS)
        okb, badb = TB.eyes_held(outb, 0, N.EYES_BLUE, own_eye)
        backb, _ = C.apply(outb, [{'inv': 0, 'look': 'own', 'own': own}])
    except money.SaveError as e:
        okb, badb, backb = False, e, None
    check(okb and own_eye and own_eye != N.EYES_BLUE and backb is not None and TB.same_file(backb, b),
          '%s: the dancer from Kerosene with Blue: 56fa904d in every record with a face, the worn record and the render cache, her eye kit %s and its entry gone; back byte for byte (2.1.17)' % (name, own_eye), badb)
    if len(JASON) < 3 and C.read(b)[1]['now'] == 'own':       # (the review of 2.1.17: counted; was k < 3, and the first saves failed)
        JASON.append(name)
        groups = TB.card_kits(1, 'cal_2')[0]
        jl = line(4, 'cs_cal', [kk for g in CL.GROUPS for kk, _ in groups[g]])
        rj = N.read('jason', jl)
        own1 = C.own(b, 1)
        try:
            outj, _ = C.apply(b, [{'inv': 1, 'look': 'npc', 'npc': dict(rj['npc'], name='Cal from Kerosene'), 'clothes': False, 'own': own1}])
            q = N.custom('jason', dict(rj['npc'], name='Cal from Kerosene'))
            okj, badj = TB.holds(outj, 1, {g: [tuple(x) for x in q[g]] for g in CL.GROUPS}, [], False)
            check(okj and TB.same_file(C.apply(outj, [{'inv': 1, 'look': 'own', 'own': own1}])[0], b), '%s: a man’s line for Jason holds its pieces, and back byte for byte' % name, badj)
        except (C.PlayAsError, N.NpcError) as e:
            check(False, '%s: a man’s line for Jason goes in' % name, e)
        # 2.1.17 Eyes: the same line with his Blue (a kit of his body with 56fa904d's texture, not tried on a PS5 yet)
        jb = N.eye_choices('jason')['choices'][0]
        rjb = N.read('jason', jl, eyes=jb['kit'])
        own_j = rjb.get('eyes', {}).get('own')
        try:
            outjb, _ = C.apply(b, [{'inv': 1, 'look': 'npc', 'npc': dict(rjb['npc'], name='Cal with blue eyes'), 'clothes': False, 'own': own1}])
            okjb, badjb = TB.eyes_held(outjb, 1, jb['kit'], own_j)
            backjb = C.apply(outjb, [{'inv': 1, 'look': 'own', 'own': own1}])[0]
        except (C.PlayAsError, N.NpcError) as e:
            okjb, badjb, backjb = False, e, None
        check(jb['blue'] and okjb and own_j and own_j != jb['kit'] and backjb is not None and TB.same_file(backjb, b),
              '%s: a man’s line for Jason with his Blue %s: in every record with a face, the worn record and the render cache, his eye kit %s and its entry gone; back byte for byte (2.1.17)'
              % (name, jb['kit'], own_j), badjb)


def k5():
    """2.1.17 Eyes on a saved NPC (module text, K5)."""
    bella = kits_of(0, 'bella')
    text = line(1, 'cs_vicki', ['9e2dd625']) + '\n' + line(2, 'a_f_y_joh_dancer_00', bella)
    r, rb = N.read('lucia', text, pick=1), N.read('lucia', text, pick=1, eyes=N.EYES_BLUE)
    pl = N.read('lucia', plain(bella), eyes=N.EYES_BLUE)
    check(r['eyes']['own'] == '9489247f' and rb['eyes'] == pl['eyes'] and rb['eyes']['now'] == N.EYES_BLUE and same_read(rb, pl)
          and (rb['people'], rb['pick'], rb['src']) == (r['people'], 1, 'kerosene'),
          'K5 a saved NPC with Blue reads exactly as the plain list of its kits with Blue; the people and the pick stay', rb.get('eyes', {}).get('now'))
    check(any(x[0] == N.EYES_BLUE for x in rb['npc']['face']) and not any(x[0] == '9489247f' for x in rb['npc']['face']), 'K5 its look has 56fa904d in the place of 9489247f')
    r0, r0b = N.read('lucia', text), N.read('lucia', text, pick=0, eyes=N.EYES_BLUE)
    check('eyes' not in r0 and r0b == r0, 'K5 a person without a face has no Eyes, and a pick changes nothing')
    check(TB.raised(N.read, 'lucia', text, None, 1, N.eye_choices('jason')['choices'][0]['kit']) == 'bad_request' and TB.raised(N.read, 'lucia', text, None, 1, 'nothex') == 'bad_request',
          'K5 refused: Jason’s Blue for Lucia, a text that is no kit')


def main():
    k1()
    k2()
    k3()
    k5()
    paths = TB.saves(int(sys.argv[sys.argv.index('--most') + 1]) if '--most' in sys.argv else 8)
    print('saves: %d (%.0f s)' % (len(paths), time.time() - T0), flush=True)
    check(len(paths) >= (6 if '--most' not in sys.argv else 1), 'real saves of this PC were found', len(paths))
    for k, p in enumerate(paths):
        sha = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        TB.failed(k4, p, k)
        check(hashlib.sha256(Path(p).read_bytes()).hexdigest() == sha, 'the save on disk is as it was')
    print('Jason’s lines tried on: %s' % (', '.join(JASON) or 'none'), flush=True)
    check(JASON or '--most' in sys.argv, 'K4 Jason’s lines (and his Blue) were tried on at least one save')
    print('%d passed, %d failed (%.0f s)' % (len(TB.OK), len(TB.BAD), time.time() - T0))
    sys.exit(1 if TB.BAD else 0)


if __name__ == '__main__':
    main()

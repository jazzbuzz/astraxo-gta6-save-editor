# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""2026-12-23: the row of Lucia's and Jason's look as the PAGE gets it (money.npc_look_items) tells everything characters.read() tells.
Found by playing whole rounds through the page: 'took', 'crowd', 'clothesAlone' and 'skin' were read by the page and tested in its demo, but
the engine's row left them out, so a dark face that was on in the save came with a pale body on the figure and no button. The looks go on
by the app's own Prepare here: a street face, the same with Match body to face, only the face of a story person, only a body, an exact
street person.   python -B -X utf8 engine/test_look_rows.py [save numbers, e.g. 2 5]"""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C            # noqa: E402
import crowd                      # noqa: E402
import look_skin                  # noqa: E402
import money                      # noqa: E402
import test_stay_on as TS         # noqa: E402

PASS, FAIL = [], []
T0 = time.time()


def check(ok, what, more=''):
    (PASS if ok else FAIL).append(what)
    if not ok:
        print('FAIL', what, str(more)[:400], flush=True)
    return ok


OUT = {'who', 'inv'}                     # (read()'s own words for the character: the row says 'inv' and 'name')


def same(b, tag):
    """The page's rows of save b against read()'s: every field, the same value; -> the rows."""
    rows = money.npc_look_items(b)
    for r, x in zip(C.read(b), rows):
        lost = sorted(set(r) - set(x) - OUT)
        check(not lost, '%s %s: nothing read() tells is left out' % (tag, r['who']), lost)
        bad = [k for k in set(r) & set(x) if k not in OUT and r[k] != x[k]]
        check(not bad, '%s %s: and it is the same' % (tag, r['who']), [(k, r[k], x[k]) for k in bad][:3])
    json.dumps(rows)                     # (the page gets it as JSON)
    return {x['inv']: x for x in rows}


def put(A, b, ch, tag):
    got, _ = A.prepare(b, {'changes': [ch]})
    ok = check(isinstance(got, bytes), tag + ': Prepare makes it', got if not isinstance(got, bytes) else '')
    return got if ok else None


def one(b, n, tag):
    A = TS.App()
    who = C.WHO[n]
    street = next(i for i in (('ped_5f92f28a', 's_f_x_ca_policeboat_00') if n == 0 else ('ped_31402f63', 'ped_52b8f360')) if look_skin.pieces(n, i)['ok'])
    story = 'mandy' if n == 0 else 'drequan'
    got = put(A, b, A.look(b, n, street, False), tag + ' a street face')
    if got:
        r = same(got, tag + ' street')[n]
        check(r['now'] == street and r['skin']['can'] and not r['skin']['on'], tag + ' a street face: the row knows its body colour is not on', r.get('skin'))
        got2 = put(A, got, {**A.look(got, n, street, False), 'look': None, 'skinMatch': True}, tag + ' then Match body to face alone')
        if got2:
            r = same(got2, tag + ' matched')[n]
            check(r['now'] == street and r['skin']['on'] and r['skin']['worn'] == r['skin']['tone'], tag + ' matched: the row says so, with the colour', r.get('skin'))
            got3 = put(A, got2, {**A.look(got2, n, street, False), 'look': None, 'skinMatch': False}, tag + ' and off again')
            if got3:
                r = same(got3, tag + ' off')[n]
                check(r['now'] == street and not r['skin']['on'] and not r['skin']['worn'], tag + ' off again: the own body colour', r.get('skin'))
    got = put(A, b, dict(A.look(b, n, story, False), take=['face']), tag + ' only the face of %s' % story)
    if got:
        r = same(got, tag + ' face')[n]
        check((r['took'] or {}).get('look') == story and 'face' in r['took']['parts'] and 'body' not in r['took']['parts'], tag + ' only the face: the row says whose and what', r.get('took'))
    got = put(A, b, dict(A.look(b, n, story, False), take=['body']), tag + ' only the body of %s' % story)
    if got:
        r = same(got, tag + ' body')[n]
        check('body' in (r['took'] or {}).get('parts', ()) and 'face' not in r['took']['parts'], tag + ' only the body: the row says so', r.get('took'))
    pid = next((x['id'] for x in crowd.looks() if x['inv'] == n), None)
    ch = crowd.change(pid, C.read(b)[n]['now'], n) if pid else None
    if ch:
        got = put(A, b, ch, tag + ' an exact street person')
        if got:
            r = same(got, tag + ' crowd')[n]
            check(r['crowd'] == pid, tag + ' an exact street person: the row names them', r.get('crowd'))
    return who


def page_fields():
    """Every field the page reads of a row (ui/characters.js: r.xxx of ctx.row) is one the row has."""
    src = (HERE.parent / 'ui' / 'characters.js').read_text('utf-8')
    used = set(re.findall(r'\br\??\.(took|crowd|clothesAlone|skin|again|fell|shape|wornShape|lookShape|shapeSame|build|hairRows|now|clothes|problem)\b', src))
    row = set(money.npc_look_items(TS.save(2))[0])
    check({'took', 'crowd', 'skin'} <= used and used <= row, 'every field the page reads is in the row', sorted(used - row))


def main():
    ns = [int(x) for x in sys.argv[1:]] or [2, 5]
    page_fields()
    for i in ns:
        b = TS.save(i)
        same(b, 'save%02d as it is' % i)
        for n in (0, 1):
            one(b, n, 'save%02d %s' % (i, C.WHO[n]))
    print('test_look_rows: %d/%d passed   (%.0f s)' % (len(PASS), len(PASS) + len(FAIL), time.time() - T0))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())

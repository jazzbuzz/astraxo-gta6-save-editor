# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""Offline test of 0.6.4's account twins (the owner, 2026-12-06: "why am I getting double account like that on same user").
One PSN account with saves of both GTA VI versions (NA / EU PPSA01547, AU / NZ PPSA38500) has one entry per version.

  python -I engine/test_account_twins.py

  C  ask_account (Choose a console user; the PS5 sends every save of the account chosen): each account once, in
     build_accounts' order (newest save first), with the versions it has (regions, newest first); the owner id as the PS5
     gave it (answer_account takes it); an account with one version as before plus regions of one
  A  answer_account takes the merged account and writes its owner to the helper once
  P  public_state: every account entry carries its version (region), None for an account without a GTA VI save; the
     entries themselves (accounts.json, STATE) stay as they were

No PS5, no LAN, no GarlicSaves: the helper is a stand-in; nothing is written outside a temp folder.
Not part of the build (build_editor.ps1 leaves engine/test_*.py out of its snapshot).
"""
import io, json, os, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(errors='replace')
HERE = Path(__file__).resolve().parent
for _k in [k for k in os.environ if k.upper().startswith(('DT_', 'AXO_', 'GSE_'))]:
    del os.environ[_k]
sys.path.insert(0, str(HERE))
import app

TMP = Path(tempfile.mkdtemp(prefix='gse-twins-'))
app.DATA = TMP / 'data'
app.DATA.mkdir(parents=True)
app.G.server = 'http://127.0.0.1:9'
PASSED, FAILED = [], []
T0 = time.monotonic()


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL ' + name + ('' if detail == '' else '  --  ' + str(detail)[:500]), flush=True)
    return ok


class Helper:
    """The download helper's stand-in: running, takes the answer on stdin."""
    def __init__(self):
        self.stdin = io.StringIO()

    def poll(self):
        return None


ACCOUNTS = [   # as build_accounts gives them: newest save first
    {'entryId': 86, 'owner': 'A1B2C3D4', 'title': 'PPSA01547', 'name': 'Player', 'saved': 1796514628, 'downloaded': False, 'new': True},
    {'entryId': 87, 'owner': 'a1b2c3d4', 'title': 'PPSA38500', 'name': 'Player', 'saved': 1796514605, 'downloaded': False, 'new': True},
    {'entryId': 46, 'owner': '0badf00d', 'title': 'PPSA38500', 'name': 'Friend', 'saved': 1796508779, 'downloaded': False, 'new': False},
    {'entryId': 70, 'owner': '0BADF00D', 'title': 'PPSA38500', 'name': 'Friend', 'saved': 1796507046, 'downloaded': False, 'new': False},
    {'entryId': 42, 'owner': 'cafe0001', 'title': 'PPSA01547', 'name': 'Third', 'saved': 1796421394, 'downloaded': False, 'new': False},
    {'entryId': 43, 'owner': 'cafe0002', 'title': 'PPSA99999', 'name': 'Fourth', 'saved': 1796421000, 'downloaded': False, 'new': False},
]


def t_choice():
    app.JOB.update(status='done', stage=None, log=[], choice=None)      # the timer thread ends at once (not running)
    app.ask_account(Helper(), [dict(a) for a in ACCOUNTS], 'A1B2C3D4', [{'id': 'beef0001', 'name': 'NoSave', 'new': True}])
    ch = app.JOB['choice']
    want = [{'owner': 'A1B2C3D4', 'name': 'Player', 'saved': 1796514628, 'new': True, 'regions': ['NA / EU', 'AU / NZ']},
            {'owner': '0badf00d', 'name': 'Friend', 'saved': 1796508779, 'new': False, 'regions': ['AU / NZ']},
            {'owner': 'cafe0001', 'name': 'Third', 'saved': 1796421394, 'new': False, 'regions': ['NA / EU']},
            {'owner': 'cafe0002', 'name': 'Fourth', 'saved': 1796421000, 'new': False, 'regions': ['PPSA99999']}]
    check(ch['accounts'] == want, 'C each account once, newest first, with its versions (two versions: both; one: as before)', ch['accounts'])
    check(ch['default'] == 'A1B2C3D4' and ch['others'] == [{'owner': 'beef0001', 'name': 'NoSave', 'new': True}]
          and ch['deadline'] > time.time() + 100, 'C default, others and the deadline as before')
    app.JOB.update(choice=None)
    app.ask_account(Helper(), [], '', [])
    check(app.JOB['choice']['accounts'] == [] and app.JOB['choice']['default'] == '', 'C no account: an empty list, as before')


def t_answer():
    app.JOB.update(status='done', stage=None, log=[], choice=None)
    h = Helper()
    app.ask_account(h, [dict(a) for a in ACCOUNTS], 'A1B2C3D4', [])
    app.PROC['p'] = h
    app.answer_account('A1B2C3D4')
    sent = [json.loads(x) for x in h.stdin.getvalue().splitlines()]
    check(sent == [{'owner': 'A1B2C3D4'}] and app.JOB['choice'] is None, 'A the merged account is taken: its owner to the helper once', sent)
    app.ask_account(h, [dict(a) for a in ACCOUNTS], 'A1B2C3D4', [])
    try:
        app.answer_account('a1b2c3d4')       # the second entry's spelling is not in the list: the PS5 gets the first one's
        got = 'ok'
    except app.Fail as e:
        got = e.code
    check(got == 'bad_account', 'A an owner id not in the list is refused as before (bad_account)', got)
    app.PROC['p'] = None
    app.JOB.update(choice=None)


def t_public():
    accs = [dict(a) for a in ACCOUNTS[:3]] + [{'entryId': None, 'owner': 'beef0001', 'title': None, 'name': 'NoSave', 'saved': 0,
                                               'downloaded': False, 'noSave': True, 'new': True}]
    before = json.dumps(accs)
    with app.LOCK:
        app.STATE.update(accounts=accs, slots=[])
    s = app.public_state()
    check([a.get('region') for a in s['accounts']] == ['NA / EU', 'AU / NZ', 'AU / NZ', None],
          'P each entry carries its version; None without a save', [a.get('region') for a in s['accounts']])
    check([{k: v for k, v in a.items() if k != 'region'} for a in s['accounts']] == json.loads(before) and json.dumps(app.STATE['accounts']) == before,
          'P otherwise the entries as they were; STATE (and so accounts.json) unchanged')


def main():
    for name, fn in (('C choice', t_choice), ('A answer', t_answer), ('P public_state', t_public)):
        print('---- ' + name, flush=True)
        try:
            fn()
        except Exception:
            import traceback
            check(False, name + ' raised', traceback.format_exc()[-800:])
    print('%d/%d passed (%.0f s)' % (len(PASSED), len(PASSED) + len(FAILED), time.monotonic() - T0))
    sys.exit(1 if FAILED else 0)


if __name__ == '__main__':
    main()

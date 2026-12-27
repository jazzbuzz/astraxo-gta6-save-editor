# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Save to PC with an Xbox save (Trial, 2026-12-27; the owner: "when people edit and finish, then they have an option to save it,
so it will convert to PC"), end to end in the engine through POST /api/pccopy, as the page uses it:
  X1 the Xbox saves open in the editor are read, X2 an unedited one goes into the PC game byte for byte, as a new version, a copy
  first, X3 an edited one with its edit, dated now, X4 Put back, X5 refusals: no Xbox save open, the game open, a damaged save;
  X6 the Xbox download and the real PC folders untouched.
The Xbox cloud is only in memory (test_xbox_flow). Its saves are copies of the owner's VODKA saves, dated later and sealed again: an
Xbox and the PC game keep a save in the same form. The game folder is a copy of those saves in a temporary folder. No network, no
console, no PS5.   Run:  python -I -X utf8 engine/test_xbox_to_pc.py"""
import copy, os, shutil, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, money, pccopy, pcplaces, pcsave as S, xboxsave as X
import test_pcps5_flow as F
import test_xbox_flow as XF
from xbox_cloud.controller import Controller

check, pc, post, err, tree, REL = F.check, F.pc, F.post, F.err, F.tree, F.REL


def main():
    if not F.VODKA_COPY.is_dir() or not F.KEYS.is_file():
        print('SKIP: needs %s and %s' % (F.VODKA_COPY, F.KEYS))
        return
    keys = X.parse_keys(F.KEYS.read_bytes())
    real_before = [tree(r) for r in F.REAL]
    tmp = Path(tempfile.mkdtemp(prefix='xbox-pc-'))
    (tmp / 'xbox').mkdir()
    shutil.copyfile(F.KEYS, tmp / 'xbox' / 'keys.json')
    root = tmp / 'vodka' / 'data'
    shutil.copytree(F.VODKA_COPY, root / S.TITLE_ID / 'saves')
    raws = []                                         # three "Xbox" saves: this folder's own, a week later
    for s in ('SARC0000', 'SARC0001', 'SARC0002', 'SARC0003', 'SARC0004', 'SARC0015'):
        try:
            asav, h, _ = S.read_slot(root, REL, s)
        except S.PcError:
            continue
        raws.append(S.newest(asav, X.decode(asav, keys)[0], keys, h.time + 7 * 86400))
    raws = raws[:2] + raws[-1:] if len(raws) > 3 else raws
    old_state, old_job = copy.deepcopy(app.STATE), copy.deepcopy(app.JOB)
    game_open = {'v': False}
    try:
        with patch.object(app, 'DATA', tmp), \
                patch.object(pcplaces, 'found', lambda env=None, system=None: [{'path': str(root), 'runners': ['vodka'], 'how': 'launcher'}]), \
                patch.object(pcplaces, 'running', lambda names=None, system=None: (game_open['v'], ['vodka.exe'] if game_open['v'] else [])), \
                patch.object(pcplaces, 'running_state', lambda: game_open['v']), \
                patch.object(pcplaces, 'in_package', lambda: False):
            app.STATE.update({'session': str(tmp / 'previous-ps5-session'), 'slots': [], 'user': {'id': 'ps5-user', 'name': 'PS5 user'}, 'entryId': 7,
                              'title': 'PPSA01234', 'readyToUpload': False, 'exportDir': None, 'localEdit': False})
            for k in ('xboxCloudSession', 'pcCopySession'):
                app.STATE.pop(k, None)
            app.JOB.update(status='idle')
            app.LOCAL_PREVIOUS.clear()
            pccopy.MEM.update(session=None, ps5=None, plan=None)
            c = Controller(app)
            app.XBOX_CTRL['c'] = c
            c.storage = XF.MemoryStorage(raws)
            c.download()

            code, out, job = pc('ps5source', **{'from': 'xbox'})
            check(err(job) == 'pc_ps5_no_editor', 'X5 no Xbox save open in the editor: refused', (code, out, err(job)))
            c.open_editor()
            batch = tree(c.batch)
            of = {X.parse_header(r).slot: r for r in raws}
            code, out, job = pc('ps5source', **{'from': 'xbox'})
            st = app.public_state()['pcCopy']
            got = {r['slot']: r for r in st['ps5']['saves']}
            check(job['status'] == 'done' and st['ps5']['from'] == 'xbox' and set(got) == set(of) and not any(r['edited'] for r in got.values())
                  and all(got[s]['title'] == X.parse_header(r).title for s, r in of.items()) and app.STATE.get('xboxCloudSession'),
                  'X1 the Xbox saves open in the editor are read, none edited, and stay open there', (err(job), sorted(got), sorted(of)))

            slot = sorted(s for s in of if S.is_story(s))[0]
            def plan():
                pc('ps5source', **{'from': 'xbox'})
                st = app.public_state()['pcCopy']
                code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': st['ps5']['token'], 'folder': st['targets'][0]['path'], 'slots': [slot]})
                return out['plan'] if code == 200 else {'token': '', 'rows': [], 'why': out}
            def there():
                try:
                    return S.read_slot(root, REL, slot)
                except S.PcError:
                    return None, None, {'number': 0}
            before = there()
            p = plan()
            game_open['v'] = True
            whole = tree(root)
            code, out, job = pc('ps5put', token=p['token'], confirmed=True)
            check(err(job) == 'pc_running' and tree(root) == whole, 'X5 the game open: pc_running, nothing written', err(job))
            game_open['v'] = False
            p = plan()
            code, out, job = pc('ps5put', token=p['token'], confirmed=True)
            a, h, v = there()
            last = (app.public_state()['pcCopy']['lastWrite'] or {}).get('results') or [{}]
            check(job['status'] == 'done' and a == of[slot] and v['number'] == before[2]['number'] + 1 and bool(p['rows'][0]['replaces']) == (before[0] is not None)
                  and Path(last[0]['backup']).is_dir() and last[0]['edited'] is False,
                  'X2 an unedited Xbox save goes into the PC game byte for byte, as a new version, a copy of all saves first', (err(job), slot, v['number'], p))

            row = next(r for r in app.STATE['slots'] if r['xboxContainer'] == next(s['container'] for s in c.saves if s['slot'] == slot))
            edited, _ = money.stamp_saved(X.decode(of[slot], keys)[0], X.parse_header(of[slot]).time + 5000)
            (Path(app.STATE['session']) / 'edited').mkdir(parents=True, exist_ok=True)
            (Path(app.STATE['session']) / 'edited' / row['inner']).write_bytes(edited)
            row['modified'] = True
            p = plan()
            said = {r['slot']: r['edited'] for r in app.public_state()['pcCopy']['ps5']['saves']}
            code, out, job = pc('ps5put', token=p['token'], confirmed=True)
            a3, h3, v3 = there()
            check(job['status'] == 'done' and said[slot] is True and sum(said.values()) == 1 and X.decode(a3, keys)[0] == edited and h3.time > X.parse_header(of[slot]).time
                  and h3.title == X.parse_header(of[slot]).title and v3['number'] == v['number'] + 1,
                  'X3 a changed Xbox save goes in with its change, dated now, its title kept', (err(job), said, v3['number']))
            check(app.STATE.get('xboxCloudSession') and row['modified'] and tree(c.batch) == batch,
                  'X3 the Xbox saves stay open with the change still there for Send to Xbox; the Xbox download is as it was')

            code, out, job = pc('putback', slot=slot, confirmed=True)
            a4, h4, v4 = there()
            check(job['status'] == 'done' and a4 == of[slot] and v4['number'] == v3['number'] + 1, 'X4 Put back: the save from before comes back as a new version', (err(job), v4['number']))

            s = next(s for s in c.saves if s['slot'] == slot)
            f = Path(c.batch) / s['original']
            good = f.read_bytes()
            f.write_bytes(good[:900] + bytes([good[900] ^ 1]) + good[901:])
            row['modified'] = False
            whole = tree(root)
            p = plan()
            code, out, job = pc('ps5put', token=p['token'], confirmed=True)
            f.write_bytes(good)
            check(job['status'] == 'error' and str(err(job)).startswith('xbox_') and tree(root) == whole, 'X5 a damaged Xbox save is refused, nothing written', err(job))
            c.leave_editor()
    finally:
        app.XBOX_CTRL['c'] = None
        app.STATE.clear(); app.STATE.update(old_state)
        app.JOB.clear(); app.JOB.update(old_job)
        app.LOCAL_PREVIOUS.clear()
        pccopy.MEM.update(session=None, ps5=None, plan=None)
        shutil.rmtree(tmp, ignore_errors=True)
    if pcplaces.running()[0] is not False:
        print('SKIP X6: a PC copy\'s game is open on this PC (or it can\'t be told), so its save folders may change by themselves')
    else:
        check([tree(r) for r in F.REAL] == real_before, 'X6 the real save folders of this PC are exactly as before (never written here)')
    print('\ntest_xbox_to_pc: %d checks, %d failed' % (F.N[0], len(F.FAILS)))
    if F.FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()

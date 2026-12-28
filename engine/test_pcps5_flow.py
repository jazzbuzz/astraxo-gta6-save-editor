# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""PS5 <-> PC (Trial, 2026-12-27), end to end in the engine through POST /api/pccopy, as the page uses it:
  G1-G9   PS5 -> PC: the PS5 save open in the editor read, the plan (which slot has a save, what it replaces), the game open,
          Put into the PC game (a new version, the old one kept, a copy first, read back as the very PS5 save), a slot the
          game saved meanwhile, a Prepare made on the PS5 save (the edit goes in, dated now), Put back
  G10-G13 PC -> PS5: the PC saves open in the editor (an edit too) and the ticked ones, as files for a PS5, with and without
          the user's own PS5 save; the editor and this module open them again; Use in Save Swap takes them (the way to Send to PS5)
  G14-G16 a PS5 save tool's zip, unsafe and wrong paths, the phone; the real folders of this PC untouched
  I1-I8   Save to PC into any folder (2026-12-28): the save as the PC game keeps it in a new folder, laid over the game's folder by hand, opened again, refusals
The game folder is a copy of the owner's VODKA saves (Desktop\\Astra XO\\PC-SAVES), the PS5 save a copy of one of this
PC's downloads, both in a temporary folder; the real ones are never found, read or written (pcplaces.found is replaced).
No server, no PS5, no network.   Run:  python -I -X utf8 engine/test_pcps5_flow.py"""
import copy, hashlib, io, json, os, shutil, struct, sys, tempfile, time, zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, money, pccopy, pcplaces, pcps5 as Q, pcsave as S, xboxsave as X

HOME = Path.home()
VODKA_COPY = HOME / 'Desktop' / 'Astra XO' / 'PC-SAVES' / 'vodka-2026-12-21' / 'saves'
KEYS = HOME / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
SESSIONS = HOME / 'GTA6SaveEditor' / 'consoles'
REAL = [Path(os.environ.get('APPDATA', '')) / 'app.skuza.vodka' / 'data' / S.TITLE_ID / 'saves',
        Path(os.environ.get('LOCALAPPDATA', '')) / 'VehicleForge' / 'Runners']
REL = S.USER + '/' + S.SCID
FAILS, N = [], [0]


def check(ok, what, detail=''):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


class FakeH(app.H):
    def __init__(self, path, body, phone=False):
        raw = json.dumps(body).encode()
        self.path, self.headers, self.rfile, self.sent, self.phone = path, {'Content-Length': str(len(raw))}, io.BytesIO(raw), None, phone

    def _local_only(self):
        return not self.phone

    def _authorized(self):
        return True

    def _send(self, code, obj=None, **kw):
        self.sent = (code, obj)


def post(path, body=None, phone=False):
    h = FakeH(path, body or {}, phone)
    h.do_POST()
    return h.sent


def wait_job(seconds=240):
    end = time.time() + seconds
    while app.JOB['status'] == 'running' and time.time() < end:
        time.sleep(0.05)
    return dict(app.JOB)


def pc(action, **body):
    code, out = post('/api/pccopy', dict(body, action=action))
    if code == 200 and isinstance(out, dict) and 'job' in out:
        return code, out, wait_job()
    return code, out, None


def err(job):
    return (job or {}).get('error', {}).get('code') if isinstance((job or {}).get('error'), dict) else (job or {}).get('error')


def tree(root):
    out = {}
    if not Path(root).is_dir():
        return out
    for d, _, fs in os.walk(root):
        if Path(root).name == 'Runners' and '%s%s%s' % (os.sep, S.TITLE_ID, os.sep) not in d + os.sep:
            continue                                  # VehicleForge: its sessions' save folders only
        for f in fs:
            p = Path(d) / f
            try:
                out[str(p.relative_to(root))] = (p.stat().st_size, p.stat().st_mtime_ns)
            except OSError:
                pass
    return out


def a_session(keys):
    """A download of this PC with SARC0000, another manual save and the Autosave, each decrypted copy the very save in its
    chives.dat: its dec folder (newest first)."""
    for s in sorted(SESSIONS.glob('*/sessions/2026*'), key=lambda p: p.name, reverse=True):
        dec = s / 'dec'
        names = {d.name for d in dec.glob('sdimg_*')} if dec.is_dir() else set()
        if not {'sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001', 'sdimg_sce_sdmemory'} <= names:
            continue
        ok = True
        for n in ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001', 'sdimg_sce_sdmemory'):
            d = dec / n
            inner = 'memory.dat' if n == 'sdimg_sce_sdmemory' else n[len('sdimg_SAVEDATA'):]
            try:
                c = X.unwrap_slayer((d / 'chives.dat').read_bytes())
                ok = ok and c is not None and (d / 'sce_sys' / 'param.sfo').is_file() and X.decode(c, keys)[0] == (d / inner).read_bytes()
            except (OSError, X.XboxSaveError):
                ok = False
            if not ok:
                break
        if ok:
            return dec
    return None


def main():
    if not VODKA_COPY.is_dir() or not KEYS.is_file():
        print('SKIP: needs %s and %s' % (VODKA_COPY, KEYS))
        return
    keys = X.parse_keys(KEYS.read_bytes())
    dec = a_session(keys)
    if dec is None:
        print('SKIP: no download of this PC with SARC0000, SARC0001 and the Autosave')
        return
    real_before = [tree(r) for r in REAL]           # (the VehicleForge part: only its sessions' save folders, not its caches)
    tmp = Path(tempfile.mkdtemp(prefix='pcps5-flow-'))
    (tmp / 'xbox').mkdir()
    shutil.copyfile(KEYS, tmp / 'xbox' / 'keys.json')
    root = tmp / 'vodka' / 'data'
    shutil.copytree(VODKA_COPY, root / S.TITLE_ID / 'saves')
    sess = tmp / 'ps5-session'
    for n in ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001', 'sdimg_sce_sdmemory'):
        shutil.copytree(dec / n, sess / 'dec' / n, ignore=shutil.ignore_patterns('.velocity'))
    prov = root / S.TITLE_ID / 'saves' / S.USER / S.SCID
    out_dir = tmp / 'for-ps5'
    out_dir.mkdir()
    old_state, old_job = copy.deepcopy(app.STATE), copy.deepcopy(app.JOB)
    game_open = {'v': False}
    try:
        with patch.object(app, 'DATA', tmp), \
                patch.object(pcplaces, 'found', lambda env=None, system=None: [{'path': str(root), 'runners': ['vodka'], 'how': 'launcher'}]), \
                patch.object(pcplaces, 'running', lambda names=None, system=None: (game_open['v'], ['vodka.exe'] if game_open['v'] else [])), \
                patch.object(pcplaces, 'running_state', lambda: game_open['v']), \
                patch.object(pcplaces, 'in_package', lambda: False), \
                patch.object(app, 'SWAP_LIB', tmp / 'swaplib'):
            rows = [app.read_slot(d.name, d) for d in sorted((sess / 'dec').iterdir())]
            app.STATE.update({'session': str(sess), 'slots': rows, 'user': {'id': 'ps5-user', 'name': 'PS5 user'}, 'entryId': 7,
                              'title': 'PPSA01547', 'readyToUpload': False, 'exportDir': None, 'localEdit': False})
            for k in ('xboxCloudSession', 'pcCopySession'):
                app.STATE.pop(k, None)
            app.JOB.update(status='idle')
            app.LOCAL_PREVIOUS.clear()
            pccopy.MEM.update(session=None, ps5=None, plan=None)
            pccopy._forget_cache()
            ps5 = {n: (X.unwrap_slayer((sess / 'dec' / d / 'chives.dat').read_bytes()), (sess / 'dec' / d / n).read_bytes())
                   for d, n in (('sdimg_SAVEDATASARC0000', 'SARC0000'), ('sdimg_SAVEDATASARC0001', 'SARC0001'), ('sdimg_sce_sdmemory', 'memory.dat'))}
            pc_before = {s: S.read_slot(root, REL, s) for s in ('SARC0000', 'SARC0015')}

            # G1 the state: the PS5 save in the editor can be read, the VODKA folder is the place to put it
            st = app.public_state()['pcCopy']
            check(st['ps5Editor'] is True and st['ps5'] is None and st['plan'] is None and [t['path'] for t in st['targets']] == [str(root)]
                  and st['targets'][0]['writable'] and st['targets'][0]['lastSaved'] > 0,
                  'G1 state.pcCopy: the PS5 save in the editor is there, the one PC game folder is the place, writable', st.get('targets'))

            # G2 read the PS5 save of the editor
            code, out, job = pc('ps5source', **{'from': 'editor'})
            st = app.public_state()['pcCopy']
            got = {r['slot']: r for r in (st['ps5'] or {}).get('saves', [])}
            hh = {s: X.parse_header(c) for s, (c, _) in ps5.items()}
            check(code == 200 and job['kind'] == 'pccopy-ps5source' and job['status'] == 'done' and st['ps5']['from'] == 'editor'
                  and st['ps5']['label'] == 'PS5 user' and set(got) == {'SARC0000', 'SARC0001', 'SARC0015'}
                  and all(got[s]['title'] == hh[n].title and got[s]['time'] == hh[n].time and got[s]['edited'] is False
                          for s, n in (('SARC0000', 'SARC0000'), ('SARC0001', 'SARC0001'), ('SARC0015', 'memory.dat'))),
                  'G2 the PS5 save of the editor: its three story saves with the title and time the PS5 shows, none edited', (code, out, err(job), got))
            token = st['ps5']['token']

            # G3 no plan, no yes, an old token, a slot that is not there, a folder that is not a game folder: refused, nothing written
            before = tree(root)
            code, out, job = pc('ps5put', token='x', confirmed=True)
            check(err(job) == 'pc_ps5_no_plan', 'G3 Put into the PC game with no plan: pc_ps5_no_plan', (code, out, err(job)))
            code, out, _ = pc('ps5put', token='x')
            check(code == 409 and out['error'] == 'pc_confirm_needed', 'G3 Put into the PC game without the page\'s yes: pc_confirm_needed', (code, out))
            code, out, _ = pc('ps5plan', token='old', folder=str(root), slots=['SARC0000'])
            check(code == 409 and out['error'] == 'pc_ps5_none', 'G3 a plan for PS5 saves read before: pc_ps5_none (read them again)', (code, out))
            code, out, _ = pc('ps5plan', token=token, folder=str(root), slots=['SARC0009'])
            check(code == 409 and out['error'] == 'pc_bad_slot', 'G3 a plan for a slot the PS5 save does not have: pc_bad_slot', (code, out))
            code, out, _ = pc('ps5plan', token=token, folder=str(tmp), slots=['SARC0000'])
            check(code == 409 and out['error'] == 'pc_no_folder', 'G3 a plan for a folder that is not one of the PC game folders: pc_no_folder', (code, out))
            check(tree(root) == before and not (tmp / 'pc-copy' / 'backups').exists(), 'G3 nothing written, no copy made')

            # G4 the plan: SARC0000 has a save (named), SARC0001 is a new slot
            code, out, _ = pc('ps5plan', token=token, folder=str(root), slots=['SARC0000', 'SARC0001'])
            plan = (out or {}).get('plan') or {}
            pr = {r['slot']: r for r in plan.get('rows', [])}
            h0, v0 = pc_before['SARC0000'][1], pc_before['SARC0000'][2]
            check(code == 200 and plan.get('folder') == str(root) and set(pr) == {'SARC0000', 'SARC0001'}
                  and pr['SARC0000']['replaces'] == {'title': h0.title, 'time': h0.time, 'version': v0['number']} and pr['SARC0001']['replaces'] is None
                  and pr['SARC0000']['title'] == hh['SARC0000'].title, 'G4 the plan says what each slot holds now: SARC0000 replaces "%s" (v%d), SARC0001 is new'
                  % (h0.title, v0['number']), (code, out))

            # G5 the game open: refused, nothing changed
            game_open['v'] = True
            code, out, job = pc('ps5put', token=plan['token'], confirmed=True)
            game_open['v'] = False
            check(err(job) == 'pc_running' and tree(root) == before, 'G5 the game open: pc_running, the folder exactly as it was', err(job))

            # G6 Put into the PC game: a new version of SARC0000 (the old one kept), SARC0001 made, each the very PS5 save
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': token, 'folder': str(root), 'slots': ['SARC0000', 'SARC0001']})
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            ok6, why6 = job['status'] == 'done', []
            for s in ('SARC0000', 'SARC0001'):
                asav, h, v = S.read_slot(root, REL, s)
                c, jsav = ps5[s]
                ch = hh[s]
                same = (X.decode(asav, keys)[0] == jsav and h.version == X.XBOX and (h.title, h.time, h.slot, h.list_param, h.index, h.autosave)
                        == (ch.title, ch.time, ch.slot, ch.list_param, ch.index, ch.autosave) and struct.pack('<f', h.percent) == struct.pack('<f', ch.percent)
                        and asav[X.HDR:h.end - X.TAG] == c[X.HDR:ch.end - X.TAG] and (v['dir'] / '1').read_bytes() == X.save_game_header(asav))
                if not same:
                    why6.append(s)
            cdir0 = S.container_dir(prov, 'SARC0000')
            kept = (cdir0 / ('v%d' % v0['number'])).is_dir() and S.read_current(cdir0)[2]['number'] == v0['number'] + 1
            last = app.public_state()['pcCopy']['lastWrite']
            res = {r['slot']: r for r in (last or {}).get('results', [])}
            backups = [p for p in (tmp / 'pc-copy' / 'backups').iterdir() if p.is_dir()] if (tmp / 'pc-copy' / 'backups').is_dir() else []
            check(ok6 and not why6 and kept and set(res) == {'SARC0000', 'SARC0001'} and res['SARC0000']['previous'] == v0['number']
                  and res['SARC0001']['previous'] is None and all(r['fromPs5'] and r['root'] == str(root) and not r['edited'] for r in res.values()) and len(backups) == 2,
                  'G6 Put into the PC game: SARC0000 v%d -> v%d (the old one kept), SARC0001 made; each decodes to the very PS5 save, with its title, '
                  'time, slot and progress and the game\'s own encrypted bytes; a copy of all saves before each; recorded for Put back' % (v0['number'], v0['number'] + 1),
                  (job.get('error'), why6, kept, res))
            check(S.read_slot(root, REL, 'SARC0015')[0] == pc_before['SARC0015'][0] and app.public_state()['pcCopy']['plan'] is None,
                  'G6 the Autosave not chosen stays as it was; the plan is used up')

            # G6b Put back of SARC0001, which had no save: the slot is empty again (its folder moved into the backup), then in again
            code, out, job = pc('putback', slot='SARC0001', confirmed=True)
            gone6 = S.container_dir(prov, 'SARC0001') is None
            res6 = {r['slot'] for r in (app.public_state()['pcCopy']['lastWrite'] or {}).get('results', [])}
            check(job['status'] == 'done' and job.get('stage') == 'pc_emptied' and gone6 and res6 == {'SARC0000'},
                  'G6b Put back of a slot that had no save: empty again as before, its row gone from the last write', (err(job), gone6, res6))
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': token, 'folder': str(root), 'slots': ['SARC0001']})
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            check(job['status'] == 'done' and S.read_slot(root, REL, 'SARC0001')[2]['number'] == 1, 'G6b ... and the PS5 save goes in again as v1', err(job))

            # G7 the game saved the slot after the plan: pc_changed, nothing more written
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': token, 'folder': str(root), 'slots': ['SARC0000']})
            tok7 = out['plan']['token']
            a7, _, v7 = S.read_slot(root, REL, 'SARC0000')
            S.write_slot(root, REL, 'SARC0000', a7, tmp / 'other-backups', running=False, expect=(v7['number'], hashlib.sha256(a7).hexdigest()))
            before = tree(root)
            code, out, job = pc('ps5put', token=tok7, confirmed=True)
            check(err(job) == 'pc_changed' and tree(root) == before, 'G7 the game saved that slot after the plan: pc_changed, nothing written', err(job))

            # G8 an edit prepared on the PS5 save goes in, dated now
            row = next(r for r in app.STATE['slots'] if r['file'] == 'sdimg_SAVEDATASARC0001')
            edited, _ = money.stamp_saved(ps5['SARC0001'][1], hh['SARC0001'].time + 5000)
            (sess / 'mod').mkdir(exist_ok=True)
            (sess / 'mod' / 'sdimg_SAVEDATASARC0001.dat').write_bytes(edited)
            row['modified'] = True
            pc('ps5source', **{'from': 'editor'})
            st = app.public_state()['pcCopy']
            t8 = st['ps5']['token']
            e8 = {r['slot']: r['edited'] for r in st['ps5']['saves']}
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': t8, 'folder': str(root), 'slots': ['SARC0001']})
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            a8, h8, v8 = S.read_slot(root, REL, 'SARC0001')
            check(e8.get('SARC0001') is True and e8.get('SARC0000') is False and job['status'] == 'done' and X.decode(a8, keys)[0] == edited
                  and h8.time > hh['SARC0001'].time and h8.title == hh['SARC0001'].title and v8['number'] == 2,
                  'G8 a Prepare made on the PS5 save: the edited save goes in (v2), dated after the PS5 save, its title kept', (e8, err(job), h8.time - hh['SARC0001'].time))
            row['modified'] = False
            (sess / 'mod' / 'sdimg_SAVEDATASARC0001.dat').unlink()

            # G9 Put back SARC0001: the save before the last write (the PS5 save of G6) comes back as v3
            code, out, job = pc('putback', slot='SARC0001', confirmed=True)
            a9, h9, v9 = S.read_slot(root, REL, 'SARC0001')
            check(job['status'] == 'done' and v9['number'] == 3 and X.decode(a9, keys)[0] == ps5['SARC0001'][1],
                  'G9 Put back: the save from before the last write comes back as a new version (v3)', (err(job), v9['number']))

            # G10 PC -> PS5 files: the PC saves open in the editor, one edited, with the PS5 save in the editor for its account files
            code, out, job = pc('open', provider=REL, slots=['SARC0000', 'SARC0015'], fetchKeys=False)
            pcs = {s: S.read_slot(root, REL, s) for s in ('SARC0000', 'SARC0015')}
            ed_row = next(r for r in app.STATE['slots'] if r['inner'] == 'SARC0000')
            j0 = X.decode(pcs['SARC0000'][0], keys)[0]
            e10, _ = money.stamp_saved(j0, pcs['SARC0000'][1].time + 9000)
            (Path(app.STATE['session']) / 'edited').mkdir(exist_ok=True)
            (Path(app.STATE['session']) / 'edited' / 'SARC0000').write_bytes(e10)
            ed_row['modified'] = True
            st = app.public_state()['pcCopy']
            code, out, job = pc('ps5files', source='open', dest=str(out_dir), template='editor')
            lf = app.public_state()['pcCopy']['lastFiles'] or {}
            folder = Path(lf.get('folder') or tmp / 'none')
            ok10 = job['status'] == 'done' and folder.parent == out_dir and lf.get('title') == 'PPSA01547' and Path(lf.get('import') or '').name == 'PPSA01547'
            got10, why10 = {}, []
            if ok10:
                got10 = {s['slot']: s for s in Q.read_source(lf['decrypted'])['saves']}
                imp = {s['slot']: s for s in Q.read_source(lf['import'])['saves']}
                for slot, want in (('SARC0000', e10), ('SARC0015', X.decode(pcs['SARC0015'][0], keys)[0])):
                    d, i = got10.get(slot), imp.get(slot)
                    folder_name = Q.slot_dir(slot)
                    sfo = (folder / 'PPSA01547' / folder_name / 'sce_sys' / 'param.sfo').read_bytes()
                    src_sfo = (sess / 'dec' / folder_name / 'sce_sys' / 'param.sfo').read_bytes()
                    hd = X.parse_header(i['container']) if i else None
                    good = (d and i and d['jsav'] == want and i['jsav'] is None and X.decode(i['container'], keys)[0] == want and d['container'] == i['container']
                            and hd.version == X.PS5 and Q.sfo_text(sfo, 'SUBTITLE') == hd.title and Q.sfo_text(sfo, 'TITLE_ID') == Q.sfo_text(src_sfo, 'TITLE_ID')
                            and app.sfo_fields(folder / 'PPSA01547' / folder_name / 'sce_sys' / 'param.sfo')['SAVEDATA_LIST_PARAM'] == struct.pack('<I', hd.list_param)
                            and len(sfo) == len(src_sfo) and app.sfo_fields(folder / 'PPSA01547' / folder_name / 'sce_sys' / 'param.sfo')['_account']
                            == app.sfo_fields(sess / 'dec' / folder_name / 'sce_sys' / 'param.sfo')['_account']
                            and (folder / 'PPSA01547' / folder_name / 'sce_sys' / 'keystone').read_bytes() == (sess / 'dec' / folder_name / 'sce_sys' / 'keystone').read_bytes()
                            and not (folder / 'PPSA01547' / folder_name / 'chives.dat').exists())
                    if slot == 'SARC0015':
                        good = good and len((folder / 'PPSA01547' / 'sdimg_sce_sdmemory' / 'memory.dat').read_bytes()) == X.PS5_AUTOSAVE_SIZE
                    if slot == 'SARC0000':
                        good = good and hd.time > pcs['SARC0000'][1].time
                    else:
                        good = good and i['container'][X.HDR:] == X.convert(pcs['SARC0015'][0], keys, X.PS5)[X.HDR:]
                    if not good:
                        why10.append(slot)
            check(ok10 and not why10 and set(got10) == {'SARC0000', 'SARC0015'},
                  'G10 For a PS5, as files: the open PC saves (the edit too, dated now) in a new folder: Decrypted (the save, the original game file, the PS5\'s '
                  'own sce_sys) and the PS5 import form (the game file as the PS5 writes it, the Autosave at 2 MiB, the Load menu name set, the account files kept)',
                  (err(job), lf, why10))
            check(sorted(p.name for p in folder.iterdir()) == ['Decrypted', 'PPSA01547'] and pcs['SARC0000'][0] == S.read_slot(root, REL, 'SARC0000')[0],
                  'G10 only those two folders; the PC game\'s own save not changed by it', sorted(p.name for p in folder.iterdir()))

            # G11 the editor opens the Decrypted form again (My saves' Open a save file: decrypted saves known by what they hold)
            imgs, plain, zips = app._find_saves(Path(lf['decrypted']))
            check(not imgs and sorted(p.name for p in plain) == ['SARC0000', 'memory.dat'] and all(money.scan(p.read_bytes()) for p in plain),
                  'G11 the editor\'s own Open a save file finds both decrypted saves in it, and reads them', [p.name for p in plain])

            # G11b Use in Save Swap: the existing way to a PS5 (My saves' Open a save file) takes the Decrypted folder into the Save Swap list
            code0, out0 = post('/api/mysaves_file', {'path': lf['decrypted']})
            check(code0 == 409 and out0['error'] == 'xbox_ps5_only', 'G11b while the PC saves are open, My saves is refused (the page closes them first, asking)', (code0, out0))
            app.STATE['slots'] = [dict(r, modified=False) for r in app.STATE['slots']]
            pc('leave')
            code, out = post('/api/mysaves_file', {'path': lf['decrypted']})
            job = wait_job()
            lib = [d for d in (tmp / 'swaplib').iterdir() if d.is_dir() and not d.name.startswith('.')] if (tmp / 'swaplib').is_dir() else []
            got11 = sorted(f.name for d in lib for f in d.rglob('*') if f.is_file() and f.name in ('SARC0000', 'memory.dat'))
            check(code == 200 and job['kind'] == 'mysaves_file' and job['status'] == 'done' and got11 == ['SARC0000', 'memory.dat'],
                  'G11b Use in Save Swap (/api/mysaves_file, the PC saves closed): both saves join the Save Swap list, nothing sent anywhere', (code, out, err(job), got11))

            # G12 the ticked saves of the folder, with no PS5 save of the user: the Decrypted form only
            app.STATE['slots'] = [dict(r, modified=False) for r in app.STATE['slots']]
            pc('leave')
            code, out, job = pc('ps5files', source='saves', provider=REL, slots=['SARC0001'], dest=str(out_dir), template='none')
            lf2 = app.public_state()['pcCopy']['lastFiles'] or {}
            g12 = Q.read_source(lf2.get('decrypted') or tmp / 'none')['saves'] if job['status'] == 'done' else []
            check(job['status'] == 'done' and lf2['import'] is None and lf2['folder'] != lf['folder'] and len(g12) == 1
                  and g12[0]['jsav'] == X.decode(S.read_slot(root, REL, 'SARC0001')[0], keys)[0] and not g12[0]['files'],
                  'G12 a ticked save with no PS5 save of the user: a new folder, the Decrypted form only (nothing to import without the account files)', (err(job), lf2))
            code, out, job = pc('ps5files', source='saves', provider=REL, slots=['SARC0001'], dest='relative', template='none')
            check(err(job) == 'pc_files_failed', 'G12 a folder that is not a full path: pc_files_failed', err(job))

            # G13 the import form back into the PC game: read as a PS5 save tool exports it, put in: the same save again
            pc('ps5source', path=str(Path(lf['import'])))
            st = app.public_state()['pcCopy']
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': st['ps5']['token'], 'folder': str(root), 'slots': ['SARC0015']})
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            a13 = S.read_slot(root, REL, 'SARC0015')[0]
            check(st['ps5']['from'] == 'file' and job['status'] == 'done' and a13 == pcs['SARC0015'][0],
                  'G13 the PS5 files made from the Autosave, read back as a PS5 save tool gives them and put into the PC game: byte for byte the PC save they came from',
                  (err(job), len(a13), len(pcs['SARC0015'][0])))

            # G14 a PS5 save tool's zip (the folders inside one top folder, a zip inside a zip too); unsafe names are never read
            z = tmp / 'PPSA01547_saves_dec.zip'
            with zipfile.ZipFile(z, 'w') as zf:
                for p in Path(lf['import']).rglob('*'):
                    if p.is_file():
                        zf.write(p, 'PPSA01547/' + p.relative_to(lf['import']).as_posix())
                zf.writestr('../sdimg_SAVEDATASARC0003/SARC0003', b'ASAV' + bytes(400))
                zf.writestr('PPSA01547/sdimg_sce_bu_SARC0000/SARC0000', ps5['SARC0000'][0])
            outer = tmp / 'outer.zip'
            with zipfile.ZipFile(outer, 'w') as zf:
                zf.write(z, 'PPSA01547_saves_dec.zip')
            for what, p in (('the zip', z), ('a zip inside a zip', outer)):
                g = Q.read_source(p)
                check(sorted(s['slot'] for s in g['saves']) == ['SARC0000', 'SARC0015'] and g['title'] == 'PPSA01547',
                      'G14 %s of a PS5 save tool: its two saves, the backup copy and a name outside the zip never read' % what, [s['slot'] for s in g['saves']])
            code, out, job = pc('ps5source', path='relative\\x.zip')
            bad = tmp / 'bad.zip'
            bad.write_bytes(b'PK\x03\x04 not a zip')
            code2, out2, job2 = pc('ps5source', path=str(bad))
            empty = tmp / 'empty'
            empty.mkdir()
            code3, out3, job3 = pc('ps5source', path=str(empty))
            check(err(job) == 'pc_ps5_none' and err(job2) == 'pc_ps5_zip' and err(job3) == 'pc_ps5_none',
                  'G14 a path that is not a full path, a damaged zip, a folder with no PS5 save: pc_ps5_none, pc_ps5_zip, pc_ps5_none', (err(job), err(job2), err(job3)))
            only_jsav = tmp / 'only-jsav' / 'sdimg_SAVEDATASARC0004'
            only_jsav.mkdir(parents=True)
            (only_jsav / 'SARC0004').write_bytes(ps5['SARC0000'][1])
            try:
                Q.read_source(only_jsav.parent)
                got14 = None
            except S.PcError as e:
                got14 = (e.code, e.info.get('why'))
            check(got14 == ('pc_ps5_none', 'no_container'), 'G14 a decrypted save without its original game file: refused (its title and time are not known)', got14)

            # G15a a put that stops right after write_slot: the slot written is recorded (Put back finds it)
            pc('ps5source', **{'from': 'editor'})
            ta = app.public_state()['pcCopy']['ps5']['token']
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': ta, 'folder': str(root), 'slots': ['SARC0000']})
            def broke(*a, **k):
                raise OSError('read back cut')
            with patch.object(S, 'read_slot', broke):
                code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            lw = app.public_state()['pcCopy']['lastWrite'] or {}
            rec = [r for r in lw.get('results', []) if r['slot'] == 'SARC0000']
            now0 = S.read_current(S.container_dir(prov, 'SARC0000'))[2]['number']
            check(job['status'] == 'error' and rec and rec[0]['version'] == now0 and rec[0]['sha256'] and rec[0]['job'],
                  'G15a a put stopped right after the write: the slot written is recorded at once (version, sha256, the job)', (err(job), rec, now0))

            # G15b a decrypted copy tampered with (cut short) beside its container: refused, nothing written
            sess_rows = pccopy.ps5_session(app)[1] or []
            r0 = next(r for r in sess_rows if r.get('file') == 'sdimg_SAVEDATASARC0000')
            (sess / 'mod' / 'sdimg_SAVEDATASARC0000.dat').write_bytes(ps5['SARC0000'][1][:-100])
            r0['modified'] = True
            pc('ps5source', **{'from': 'editor'})
            tb = app.public_state()['pcCopy']['ps5']['token']
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': tb, 'folder': str(root), 'slots': ['SARC0000']})
            before = tree(root)
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            r0['modified'] = False
            (sess / 'mod' / 'sdimg_SAVEDATASARC0000.dat').unlink()
            check(job['status'] == 'error' and str(err(job)).startswith(('xbox_', 'invalid_recovery')) and tree(root) == before,
                  'G15b a decrypted copy cut short beside its container: refused (%s), the folder as it was' % err(job), err(job))

            # G15c a folder without Player and settings whose story saves disagree about the blobs file: a new slot refused at the plan
            for c in ('Player', 'SettingsProfileSettings'):
                shutil.move(str(prov / S.container_folder(c)), str(tmp / ('moved-' + c)))
            v15 = S.current(S.container_dir(prov, 'SARC0015'))['dir']
            (v15 / 'blobs').unlink()
            shutil.move(str(S.container_dir(prov, 'SARC0001')), str(tmp / 'moved-SARC0001'))     # SARC0001 empty again in this copy
            pc('ps5source', path=str(sess / 'dec'))
            tc = app.public_state()['pcCopy']['ps5']['token']
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': tc, 'folder': str(root), 'slots': ['SARC0001']})
            check(code == 409 and out['error'] == 'pc_blobs_unknown' and app.public_state()['pcCopy']['plan'] is None,
                  'G15c a mixed folder that nothing decides: pc_blobs_unknown already at the plan, before the question', (code, out))

            # G15d write_files with a container that is no PS5 save: no folder left behind, the hidden one either
            dest = tmp / 'bad-files'
            dest.mkdir()
            for bad_c in (S.read_slot(root, REL, 'SARC0000')[0], b'not a save at all'):
                try:
                    Q.write_files([{'slot': 'SARC0000', 'ps5': bad_c, 'jsav': b'x', 'title': 't'}], dest, keys)
                    got = None
                except (S.PcError, X.XboxSaveError) as e:
                    got = e.code
                check(got and os.listdir(dest) == [], 'G15d write_files with a bad container (%s): refused, nothing left in the folder' % got, os.listdir(dest))

            # G17 the folder taken by itself: only VODKA's or VehicleForge's, the one saved in last first; the list kept a minute
            def gf(name, when):
                d = tmp / 'auto' / name / 'data'
                v = d / S.TITLE_ID / 'saves' / S.USER / S.SCID / S.container_folder('SARC0000') / 'v1'
                v.mkdir(parents=True)
                os.utime(v, (when, when))
                return str(d)
            vic, vod, vf = gf('victory', 3000), gf('vodka', 1000), gf('vf', 2000)
            calls = []
            def three(env=None, system=None):
                calls.append(1)
                return [{'path': vic, 'runners': ['victory'], 'how': 'default'}, {'path': vod, 'runners': ['vodka'], 'how': 'default'},
                        {'path': vf, 'runners': ['vehicleforge'], 'how': 'runtime'}]
            with patch.object(pcplaces, 'found', three):
                pc('scan')
                st1 = app.public_state()['pcCopy']
                pccopy.MEM['cacheAt'] = 0.0                      # the 3-second state is old: made again, the folder list not
                st2 = app.public_state()['pcCopy']
                n_poll = len(calls)
                pc('scan')
                n_scan = len(calls)
            check(st1['chosen'] == vf and st2['chosen'] == vf and len(st1['folders']) == 3 and [x['path'] for x in st1['targets']][:2] == [vf, vod]
                  and n_poll == 1 and n_scan == 2, 'G17 by itself only VODKA or VehicleForge, the one saved in last (VehicleForge, not the newer VIctory); '
                  'VIctory stays in the list; the poll does not look for the folders again, Look again does', (st1['chosen'], n_poll, n_scan))
            with patch.object(pcplaces, 'found', lambda env=None, system=None: [{'path': vic, 'runners': ['victory'], 'how': 'default'}]):
                pc('scan')
                st3 = app.public_state()['pcCopy']
            check(st3['chosen'] is None and len(st3['folders']) == 1, 'G17 only another PC copy found: none taken by itself, it is there to choose', st3['chosen'])
            pc('scan')

            # H1 Send to PC from Edit save (the PS5 download in the editor, the save shown there): the folder saved in last, one put
            for c in ('Player', 'SettingsProfileSettings'):           # (G15c moved them out of this copy: back, the folder as the game keeps it)
                if (tmp / ('moved-' + c)).is_dir():
                    shutil.move(str(tmp / ('moved-' + c)), str(prov / S.container_folder(c)))
            before15 = S.read_slot(root, REL, 'SARC0015')[2]['number']
            pc('ps5source', **{'from': 'editor'})
            st = app.public_state()['pcCopy']
            code, out = post('/api/pccopy', {'action': 'ps5plan', 'token': st['ps5']['token'], 'folder': st['targets'][0]['path'], 'slots': ['SARC0015']})
            rows_h1 = out['plan']['rows'] if code == 200 else []
            code, out, job = pc('ps5put', token=out['plan']['token'], confirmed=True)
            a15, h15, v15b = S.read_slot(root, REL, 'SARC0015')
            check(job['status'] == 'done' and len(rows_h1) == 1 and rows_h1[0]['replaces'] and v15b['number'] == before15 + 1
                  and X.decode(a15, keys)[0] == ps5['memory.dat'][1] and h15.title == hh['memory.dat'].title,
                  'H1 Send to PC from Edit save: the PS5 Autosave into the folder saved in last, as a new version, the very save', (err(job), rows_h1))

            # H2 Send to PS5 from an open PC save: plan (cars only on the PC), its PS5 form in our own place, the PC saves given back,
            # added to Save Swap and named for it; nothing goes to a console here
            code, out, job = pc('open', provider=REL, slots=['SARC0000'], fetchKeys=False)
            row = next(r for r in app.STATE['slots'] if r['inner'] == 'SARC0000')
            j0 = X.decode(S.read_slot(root, REL, 'SARC0000')[0], keys)[0]
            e2, _ = money.stamp_saved(j0, int(time.time()))
            (Path(app.STATE['session']) / 'edited').mkdir(parents=True, exist_ok=True)
            (Path(app.STATE['session']) / 'edited' / 'SARC0000').write_bytes(e2)
            row['modified'] = True
            code, out = post('/api/pccopy', {'action': 'ps5swapplan', 'slot': 'SARC0000'})
            sp = (out or {}).get('swapPlan') or {}
            check(code == 200 and sp.get('slot') == 'SARC0000' and sp.get('mods') == [] and sp.get('unknown') is False and sp.get('ps5') is True,
                  'H2 the plan of Send to PS5: no car that exists only on the PC in this save, a PS5 download is here', (code, out if code != 200 else sp))
            code, out, job = pc('ps5swap', token=sp.get('token'), confirmed=True)
            lf = app.public_state()['pcCopy']['lastFiles'] or {}
            src = next((s for s in app.swap_sources() if s['id'] == lf.get('swapId')), None)
            check(job['status'] == 'done' and not pccopy.is_open(app) and app.STATE.get('session') == str(sess) and src is not None
                  and Path(src['path']).read_bytes() == e2 and Path(lf['folder']).parent == tmp / 'pc-copy' / 'to-ps5' and lf.get('swapSlot') == 'SARC0000',
                  'H2 Send to PS5: the PS5 form in our own place, the PC saves given back (the PS5 download is the editor\'s again), '
                  'in the Save Swap list with the edit, its id given for the page', (err(job), lf.get('swapId'), src and src['path']))
            check(pccopy.mod_cars(e2) == [] and pccopy.mod_cars(b'JSAV not a save') is None, 'H2 mod_cars: none in this save; a save it can\'t read: not told (None)')

            # I1 Save to PC into a folder of the user's own (a player: "save it to any folder we choose, and then we can transfer it across ourselves"), also while the game is open
            mine = tmp / 'Meine Backups \u00fc'
            mine.mkdir()
            pc('ps5source', **{'from': 'editor'})
            token, before = app.public_state()['pcCopy']['ps5']['token'], tree(root)
            code, out = post('/api/pccopy', {'action': 'place', 'path': str(mine)})
            code2, out2 = post('/api/pccopy', {'action': 'place', 'path': str(root)})
            check(code == 200 and out == {'folder': '', 'slot': '', 'game': False} and out2['game'] is True and out2['folder'] == str(root), 'I1 place tells a folder of the game from any other', (out, out2))
            game_open['v'] = True
            code, out, job = pc('pcfiles', source='ps5', token=token, slots=['SARC0001', 'SARC0015'], dest=str(mine))
            game_open['v'] = False
            lp = app.public_state()['pcCopy']['lastPcFiles'] or {}
            top = Path(lp.get('folder') or tmp / 'none')
            inside = top / S.TITLE_ID / 'saves' / S.USER / S.SCID
            have = sorted(str(p.relative_to(top)).replace(os.sep, '/') for p in top.rglob('*') if p.is_file()) if top.is_dir() else []
            n1 = S.current(S.container_dir(inside, 'SARC0001'))['number'] if top.is_dir() else 0
            base = '%s/saves/%s/%s/' % (S.TITLE_ID, S.USER, S.SCID)
            check(job['status'] == 'done' and top.parent == mine and Path(lp['containers']) == inside and [s['slot'] for s in lp['slots']] == ['SARC0001', 'SARC0015']
                  and have == sorted([base + S.container_folder(s) + '/v%d/%s' % (n1, x) for s in ('SARC0001', 'SARC0015') for x in ('0', '1', 'manifest')] + ['HOW TO USE.txt'])
                  and [p.name for p in mine.iterdir()] == [top.name], 'I1 the save in a new folder there, as the PC game keeps it, and how to use it; nothing else, also while the game is open', (err(job), have))
            for s, n in (('SARC0001', 'SARC0001'), ('SARC0015', 'memory.dat')):
                a, h, v = S.read_current(S.container_dir(inside, s))
                check(X.decode(a, keys)[0] == ps5[n][1] and h.version == X.XBOX and h.slot == s and h.title == hh[n].title, 'I1 %s in it is the very PS5 save' % s, h.title)
            note = (top / 'HOW TO USE.txt').read_text(encoding='utf-8')
            check('Manual save 2, Autosave' in note and '%APPDATA%\\app.skuza.vodka\\data' in note and S.TITLE_ID in note, 'I1 the text beside it names the folder to copy and the saves', note[-300:])
            check(tree(root) == before, 'I1 the folder of the game is not touched')

            # I2 the folder 7952987A laid over the game's by hand (as Windows does it): the save is the newest of its slot, the older ones stay
            laid = tmp / 'laid' / 'data'
            shutil.copytree(root, laid)
            old = {s: S.versions(S.container_dir(S.provider_at(laid, REL), s))[0] for s in ('SARC0001', 'SARC0015')}
            shutil.copytree(top / S.TITLE_ID, laid / S.TITLE_ID, dirs_exist_ok=True)
            for s, n in (('SARC0001', 'SARC0001'), ('SARC0015', 'memory.dat')):
                a, h, v = S.read_slot(laid, REL, s)
                check(X.decode(a, keys)[0] == ps5[n][1] and v['number'] > max(old[s], default=0) and set(old[s]) < set(S.versions(S.container_dir(S.provider_at(laid, REL), s))[0]),
                      'I2 laid over the game\'s folder: %s is the save the game loads (v%d after v%d), the older ones are still there' % (s, v['number'], max(old[s], default=0)), v['number'])
            check({r['slot'] for r in S.list_saves(laid)['saves'] if r['editable']} >= {'SARC0000', 'SARC0001', 'SARC0015'}, 'I2 the whole folder still reads')

            # I3 the folder opens again in the editor as a PC game's folder (a backup), and its save goes on from there with an edit
            code, out, _ = pc('choose', folder=str(top))
            st = app.public_state()['pcCopy']
            check(code == 200 and st['chosen'] == str(top) and st['game'] is True and {r['slot'] for r in st['saves']} == {'SARC0001', 'SARC0015'}, 'I3 chosen as the folder of the PC game: its two saves are listed', st.get('chosen'))
            code, out, job = pc('open', provider=REL, slots=['SARC0001'], fetchKeys=False)
            row = next(r for r in app.STATE['slots'] if r['inner'] == 'SARC0001')
            e3, _ = money.stamp_saved(ps5['SARC0001'][1], hh['SARC0001'].time + 7000)
            (Path(app.STATE['session']) / 'edited').mkdir(exist_ok=True)
            (Path(app.STATE['session']) / 'edited' / 'SARC0001').write_bytes(e3)
            row['modified'] = True
            code, out, job = pc('pcfiles', source='open', dest=str(mine))
            lp3 = app.public_state()['pcCopy']['lastPcFiles'] or {}
            a, h, v = S.read_current(S.container_dir(Path(lp3['containers']), 'SARC0001')) if job['status'] == 'done' else (b'', hh['SARC0001'], {})
            check(job['status'] == 'done' and lp3['folder'] != lp['folder'] and X.decode(a, keys)[0] == e3 and h.time > hh['SARC0001'].time and lp3['slots'] == [{'slot': 'SARC0001', 'title': h.title, 'edited': True}]
                  and row['modified'] is True, 'I3 an open PC save with an edit into a folder: the edit is in it, dated now; the save stays open as it was', (err(job), lp3))
            app.STATE['slots'] = [dict(r, modified=False) for r in app.STATE['slots']]
            pc('leave')
            code, out, job = pc('pcfiles', source='open', dest=str(mine))
            check(err(job) == 'pc_not_open', 'I3 no PC save open: pc_not_open', err(job))
            pc('forget')

            # I4 a PS5 save edited in the editor: the edit goes in
            pc('ps5source', **{'from': 'editor'})
            src4 = pccopy.MEM['ps5']['got']['saves']
            one = next(s for s in src4 if s['slot'] == 'SARC0001')
            one['jsav'], one['edited'] = e3, True
            token = app.public_state()['pcCopy']['ps5']['token']
            code, out, job = pc('pcfiles', source='ps5', token=token, slots=['SARC0001'], dest=str(mine))
            lp4 = app.public_state()['pcCopy']['lastPcFiles'] or {}
            a, h, v = S.read_current(S.container_dir(Path(lp4['containers']), 'SARC0001'))
            check(job['status'] == 'done' and X.decode(a, keys)[0] == e3 and len({lp['folder'], lp3['folder'], lp4['folder']}) == 3, 'I4 an edited PS5 save: the edit is in it, in a folder of its own again', err(job))

            # I5 refusals: nothing is written, nothing of ours stays
            names = sorted(p.name for p in mine.iterdir())
            (mine / 'a file').write_text('x')
            deep = tmp / ('d' * 100) / ('e' * 60)
            deep.mkdir(parents=True)
            for body, want in (({'dest': 'relative'}, 'pc_folder_failed'), ({'dest': str(tmp / 'not there')}, 'pc_folder_failed'), ({'dest': str(mine / 'a file')}, 'pc_folder_failed'), ({'dest': ''}, 'pc_folder_failed'),
                               ({'dest': str(deep)}, 'pc_path_long'), ({'token': 'old'}, 'pc_ps5_none'), ({'slots': ['SARC0009']}, 'pc_bad_slot'), ({'slots': []}, 'pc_bad_slot')):
                code, out, job = pc('pcfiles', **dict({'source': 'ps5', 'token': token, 'slots': ['SARC0001'], 'dest': str(mine)}, **body))
                check(err(job) == want, 'I5 %s: %s' % (next(iter(body)), want), (code, err(job)))
            check(sorted(p.name for p in mine.iterdir()) == sorted(names + ['a file']) and not list(deep.iterdir()), 'I5 nothing written, nothing left behind', sorted(p.name for p in mine.iterdir()))

            # I6 the disk full, a folder Windows keeps shut, a file that does not read back: said, nothing stays
            real_write = S.write_flushed
            for e, want in ((OSError(28, 'full'), 'pc_disk_full'), (PermissionError(13, 'no'), 'pc_folder_failed')):
                def bad(p, data, e=e):
                    if Path(p).name == '1':
                        raise e
                    real_write(p, data)
                with patch.object(S, 'write_flushed', bad):
                    code, out, job = pc('pcfiles', source='ps5', token=token, slots=['SARC0001'], dest=str(mine))
                check(err(job) == want, 'I6 %s while writing: %s' % (type(e).__name__, want), err(job))
            with patch.object(S, 'write_flushed', lambda p, data: real_write(p, data[:-1] if Path(p).name == '0' else data)):
                code, out, job = pc('pcfiles', source='ps5', token=token, slots=['SARC0001'], dest=str(mine))
            check(err(job) == 'pc_verify_failed', 'I6 a file cut short on its way to the disk: pc_verify_failed', err(job))
            check(sorted(p.name for p in mine.iterdir()) == sorted(names + ['a file']), 'I6 nothing left behind', sorted(p.name for p in mine.iterdir()))

            # I7 the folder window's own button: the last folder made opens; gone: said
            opened = []
            with patch.object(os, 'startfile', opened.append, create=True):
                code, out = post('/api/pccopy', {'action': 'folder', 'which': 'pcfiles'})
                shutil.rmtree(lp4['folder'])
                code2, out2 = post('/api/pccopy', {'action': 'folder', 'which': 'pcfiles'})
            check(code == 200 and opened == [lp4['folder']] and code2 == 409 and out2['error'] == 'pc_files_gone', 'I7 Open folder: the one made last; gone: pc_files_gone', (opened, out2))

            # G15 the phone never reaches it
            check('/api/pccopy' in app.PHONE_ONLY_PC and '/api/pick_folder' in app.PHONE_ONLY_PC,
                  'G15 the phone never gets these (the route and the folder window are for this PC only)')
            code, out, _ = pc('ps5forget')
            check(code == 200 and out['ps5'] is None and out['plan'] is None, 'G15 Forget the PS5 save: nothing waits')
    finally:
        app.STATE.clear(); app.STATE.update(old_state)
        app.JOB.clear(); app.JOB.update(old_job)
        app.LOCAL_PREVIOUS.clear()
        pccopy.MEM.update(session=None, ps5=None, plan=None)
        shutil.rmtree(tmp, ignore_errors=True)
    game_on = pcplaces.running()[0]
    if game_on is not False:                          # the owner's game writes its own saves meanwhile: nothing to compare
        print('SKIP G16: a PC copy\'s game is open on this PC (or it can\'t be told), so its save folders may change by themselves')
    else:
        check([tree(r) for r in REAL] == real_before, 'G16 the real VODKA and VehicleForge save folders of this PC are exactly as before (never written here)')
    print('\ntest_pcps5_flow: %d checks, %d failed' % (N[0], len(FAILS)))
    if FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()

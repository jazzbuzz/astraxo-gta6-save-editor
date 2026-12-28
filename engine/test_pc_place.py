# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""A save of the PC game chosen under My saves, "Open a save file" (2026-12-27, a player: "it doesn't seem to recognize saves"
that VODKA made): the place is recognized wherever the player points, the right save is meant, its list takes the folder, and what
is no PC save goes the PS5's way as before. The files are a copy of the owner's VODKA saves (Desktop\\Astra XO\\PC-SAVES) in a
temporary folder; without that copy, pretend ones in the same folders. Nothing of the real game is read or written, no network.

Run:  python -I -X utf8 engine/test_pc_place.py"""
import os, shutil, sys, tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, mysaves, pccopy, pcplaces, pcsave as S, xboxsave as X
from test_pccopy_flow import FakeH, VODKA_COPY

FAILS, N = [], [0]


def check(ok, what, detail=''):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


def post(path, body):
    h = FakeH(path, body)
    h.do_POST()
    return h.sent


def pretend(saves):
    """Two saves in VODKA's folders with nothing real in them."""
    for slot, n in (('SARC0003', 7), ('SARC0015', 12)):
        d = saves / S.USER / S.SCID / S.container_folder(slot) / ('v%d' % n)
        d.mkdir(parents=True)
        (d / '0').write_bytes(b'ASAV' + (2).to_bytes(4, 'little') + bytes(400))
        (d / '1').write_bytes(bytes(296))
        (d / 'manifest').write_bytes(b'pretend')


def main():
    tmp = Path(tempfile.mkdtemp(prefix='axo-place-')).resolve()
    real = VODKA_COPY.is_dir()
    try:
        data = tmp / 'app.skuza.vodka' / 'data'
        saves = data / S.TITLE_ID / 'saves'
        if real:
            shutil.copytree(VODKA_COPY, saves)
        else:
            pretend(saves)
        (tmp / 'app.skuza.vodka' / 'launcher-config.json').write_text('{}')
        config = saves / S.USER / S.SCID
        auto = config / S.container_folder('SARC0015')
        version = sorted(d for d in auto.iterdir() if d.is_dir())[-1]
        check(auto.is_dir() and (version / '0').is_file(), 'P0 the copy has an Autosave (%s saves)' % ('real' if real else 'pretend'))
        place = pccopy.place_of
        whole = {'folder': str(data), 'slot': ''}
        for p, what in ((tmp / 'app.skuza.vodka', 'VODKA\'s own folder'), (data, 'its data folder'), (data / S.TITLE_ID, 'the title folder'), (saves, 'saves'), (config, 'the folder of the saves')):
            check(place(p) == whole, 'P1 %s: the whole list' % what, place(p))
        for p, what in ((auto, 'one save\'s folder'), (version, 'its version folder'), (version / '0', 'the save file itself'), (version / 'manifest', 'a file beside it')):
            check(place(p) == {'folder': str(data), 'slot': 'SARC0015'}, 'P2 %s: that save' % what, place(p))
        player = next((d for d in config.iterdir() if S.folder_container(d.name) in S.GAME_OWN), None)
        if player:
            check(place(player) == whole, 'P2 the game\'s own container is no story save: the whole list', place(player))
        # a copy somewhere else
        desk = tmp / 'Desktop'
        shutil.copytree(auto, desk / 'my copy' / auto.name)
        got = place(desk / 'my copy' / auto.name)
        check(got == {'folder': str(desk / 'my copy'), 'slot': 'SARC0015'}, 'P3 a copied save folder: a copy to read, that save', got)
        check(place(desk / 'my copy') == {'folder': str(desk / 'my copy'), 'slot': ''}, 'P3 the folder it lies in')
        alone = desk / 'one'
        shutil.copytree(version, alone)
        for p in (alone, alone / '0'):
            check(place(p) == {'folder': '', 'slot': '', 'alone': True}, 'P4 the files of one save without their folders (%s)' % p.name, place(p))
        # what is none of the PC's
        other = desk / 'PS5'
        other.mkdir()
        (other / 'memory.dat').write_bytes(b'ASAV' + (1).to_bytes(4, 'little') + bytes(600))
        (desk / 'notes.txt').write_text('hello')
        shutil.copytree(auto, desk / auto.name)          # a stray copy right on the desktop, beside the PS5 folder
        for p, what in ((other, 'a PS5 folder beside a stray PC copy'), (other / 'memory.dat', 'a PS5 save'), (desk / 'notes.txt', 'a file beside a stray PC copy'),
                        (tmp / 'gone', 'nothing there'), (tmp / 'app.skuza.vodka' / 'launcher-config.json', 'a file beside VODKA\'s data')):
            check(place(p) is None, 'P5 %s' % what, place(p))
        for bad in ('', 'relative/data', '\0', 'C:\\' + 'x' * 400):
            check(place(bad) is None, 'P5 %r' % bad[:12], place(bad))
        # through the routes, as the page asks
        with patch.object(app, 'DATA', tmp / 'editor'), patch.object(app, 'SWAP_LIB', tmp / 'editor' / 'swap'), patch.object(pcplaces, 'found', lambda: []), patch.object(pcplaces, 'running', lambda *a, **k: (False, [])):
            (tmp / 'editor' / 'swap').mkdir(parents=True)
            pccopy._forget_cache()
            if pccopy.supported(app):
                code, out = post('/api/pccopy', {'action': 'place', 'path': str(version / '0')})
                check(code == 200 and out == {'folder': str(data), 'slot': 'SARC0015', 'game': True}, 'P6 the page asks for the place (2.9.0: and hears that it is the game\'s own folder)', (code, out))
                check(not (tmp / 'editor' / 'pc-copy' / 'folder.json').exists(), 'P6 asking chooses nothing')
                code, out = post('/api/pccopy', {'action': 'place', 'path': str(other)})
                check(code == 200 and out == {'folder': '', 'slot': '', 'game': False}, 'P6 a PS5 folder is not one', (code, out))
                code, out = post('/api/pccopy', {'action': 'choose', 'folder': str(data)})
                rows = {r['slot'] for r in out.get('saves') or []} | {str(x.get('slot') if isinstance(x, dict) else x) for x in out.get('damaged') or []}
                check(code == 200 and out['chosen'] == str(data) and 'SARC0015' in rows, 'P6 the list takes that folder and has the save', (code, out.get('chosen'), sorted(rows)))
                for p, code_ in ((version / '0', 'pc_save_here'), (data, 'pc_save_here'), (alone / '0', 'pc_save_here'), (desk / 'notes.txt', 'no_story_slot')):
                    try:
                        app.job_swap_folder(str(p))
                        check(False, 'P7 %s was taken' % p.name)
                    except app.Fail as e:
                        check(e.code == code_, 'P7 the PS5\'s way says %s for %s' % (code_, p.name), (e.code, str(e)))
        check(app.not_a_save(version / '0') == 'It is a save of the PC or Xbox game, not of the PS5.', 'P8 its words', app.not_a_save(version / '0'))
        check('sdimg_' in app.not_a_save(other / 'memory.dat'), 'P8 a locked PS5 save keeps its own')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d checks, %d failed' % (N[0], len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())

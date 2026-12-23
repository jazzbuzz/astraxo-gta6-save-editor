# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Test the Xbox ASAV codec (xboxsave.py) on the owner's real Xbox saves.

Checks:
  T1  parse every ASAV header: version 2, checksum OK, story save
  T2  Save Game Header matches the file on disk
  T3  decrypt to JSAV (needs keys)
  T4  round-trip: re-encrypt and decrypt again gives the same JSAV
  T5  the editor's money.scan reads every decrypted JSAV
  T6  read_slot(standalone=True) works on every decrypted JSAV

Run:  python engine/test_xbox_codec.py  (from the repo root)
"""
import glob, os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import xboxsave, money

SAVES = os.path.join(os.path.expanduser('~'), 'Desktop', 'GTA VI Chapters 1-3 - Save Data')
KEYS_PATH = os.path.join(os.path.expanduser('~'), 'GTA6SaveEditor', 'xbox', 'keys.json')

def find_asav():
    return sorted(glob.glob(os.path.join(SAVES, '**', '*.asav'), recursive=True))

def check(cond, msg, detail=''):
    if not cond:
        print('FAIL %s %s' % (msg, detail))
        sys.exit(1)

def run():
    files = find_asav()
    if not files:
        print('SKIP: no Xbox saves found in %s' % SAVES)
        return
    print('Found %d Xbox save files' % len(files))

    # T1 + T2: parse headers and check Save Game Header
    for f in files:
        name = os.path.basename(os.path.dirname(f))
        data = open(f, 'rb').read()
        h = xboxsave.parse_header(data)
        xboxsave.check_story_header(h, len(data))
        check(h.version == 2, 'T1 version', '%s: got %d' % (name, h.version))
        check(h.checksum_ok, 'T1 checksum', name)
        hdr_path = os.path.join(os.path.dirname(f), 'xbox-header.bin')
        if os.path.exists(hdr_path):
            expected = xboxsave.save_game_header(data)
            actual = open(hdr_path, 'rb').read()
            check(expected == actual, 'T2 header mismatch', name)
    print('T1 OK: %d headers parsed (all v2, checksum OK)' % len(files))
    print('T2 OK: Save Game Headers match')

    # T3-T6 need keys
    if not os.path.exists(KEYS_PATH):
        print('SKIP T3-T6: no keys at %s' % KEYS_PATH)
        return
    keys = xboxsave.parse_keys(open(KEYS_PATH, 'rb').read())

    for f in files:
        name = os.path.basename(os.path.dirname(f))
        data = open(f, 'rb').read()

        # T3: decrypt
        jsav, h = xboxsave.decode(data, keys)
        check(jsav[:4] == b'JSAV', 'T3 not JSAV', name)
        check(len(jsav) > 100, 'T3 too small', name)

        # T4: round-trip
        reenc = xboxsave.encode(jsav, data, keys, version=xboxsave.XBOX)
        h2 = xboxsave.parse_header(reenc)
        check(h2.checksum_ok, 'T4 checksum', name)
        jsav2, _ = xboxsave.decode(reenc, keys)
        check(jsav == jsav2, 'T4 mismatch', name)

        # T5: money.scan
        info = money.scan(jsav)
        check(len(info['items']) > 0, 'T5 no items', name)

        # T6: read_slot standalone
        import app
        td = tempfile.mkdtemp()
        try:
            sname = 'sdimg_SAVEDATA' + h.slot
            folder = os.path.join(td, 'dec', sname)
            os.makedirs(folder)
            open(os.path.join(folder, h.slot), 'wb').write(jsav)
            from pathlib import Path
            slot = app.read_slot(sname, Path(folder), standalone=True)
            check(slot['file'] == sname, 'T6 file', name)
            check(not slot['locked'], 'T6 locked', name)
            check(len(slot['items']) > 0, 'T6 no items', name)
        finally:
            shutil.rmtree(td)

    print('T3 OK: %d saves decrypted' % len(files))
    print('T4 OK: %d saves round-tripped' % len(files))
    print('T5 OK: %d saves parsed by money.scan' % len(files))
    print('T6 OK: %d saves read by read_slot(standalone)' % len(files))
    print('\nAll tests passed on %d Xbox saves.' % len(files))

if __name__ == '__main__':
    run()

# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""PS5 <-> PC (Trial, pcps5.py) on the real saves of this PC, always in copies in a temporary folder:
  Q1  PS5 -> PC -> read back: 20 different PS5 saves of this PC's downloads (the Autosave among them when there is one):
      put into a PC game folder (pcsave.write_slot), read back strictly; the decoded game data byte for byte, the header
      (title, percent, slot, time, the Load menu's value) the same, the game's own encrypted bytes kept; then back to PS5:
      the PS5 game file again, byte for byte up to its end
  Q2  PC -> PS5 -> read back: every different PC save of this PC (each version of each slot in the owner's VODKA copies,
      the test save, the VODKA and VehicleForge folders, each copied into the temporary folder first): as PS5 files (pcps5.write_files, with a PS5 save
      of this PC for the account files), read back as a PS5 save tool gives them (pcps5.read_source) and decoded: the same
      game data, header and encrypted bytes; the Decrypted form the same save; then back to the PC: byte for byte the save
      it came from
  Q3  one edited save each way: packed, dated after its own time, the same title, read back as the edit
Run the whole:  python -I -X utf8 engine/test_pcps5_real.py
Or in parts at once (each ends in about a minute):  ... q1 0 3, q1 1 3, q1 2 3, q2 0 2, q2 1 2, q3
Skips what is missing on this PC. Never writes outside its temporary folder."""
import hashlib, os, shutil, struct, sys, tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import money, pcps5 as Q, pcsave as S, xboxsave as X
import test_pccopy_real as R

HOME = Path.home()
KEYS = HOME / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
PC_PLACES = [HOME / 'Desktop' / 'Astra XO' / 'PC-SAVES', HOME / 'Desktop' / 'Astra XO' / 'PC-TEST-SAVE',
             Path(os.environ.get('APPDATA', '')) / 'app.skuza.vodka' / 'data' / S.TITLE_ID / 'saves',
             Path(os.environ.get('LOCALAPPDATA', '')) / 'VehicleForge' / 'Runners']
REL = S.USER + '/' + S.SCID
FAILS, N = [], [0]


def check(ok, what, detail=''):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


def same_header(a, b):
    """The fields the game shows and sorts by: title, slot, time, Autosave mark, slot number, Load menu value, percent."""
    return ((a.title, a.slot, a.time, a.autosave, a.index, a.list_param) == (b.title, b.slot, b.time, b.autosave, b.index, b.list_param)
            and struct.pack('<f', a.percent) == struct.pack('<f', b.percent))


def ps5_candidates(cap=80):
    """Different PS5 saves of this PC's downloads (pcps5.read_source of each, newest first; one per container), the first
    Autosave first."""
    out, seen = [], set()
    for s in sorted(R.SESSIONS.glob('*/sessions/2026*'), key=lambda p: p.name, reverse=True) if R.SESSIONS.is_dir() else []:
        if not (s / 'dec').is_dir():
            continue
        try:
            got = Q.read_source(s / 'dec')['saves']
        except S.PcError:
            continue
        for g in got:
            key = hashlib.sha256(g['container']).hexdigest()
            if key not in seen:
                seen.add(key)
                out.append((g, s.name))
        if len(out) >= cap:
            break
    auto = next((x for x in out if x[0]['slot'] == S.AUTOSAVE), None)
    return ([auto] if auto else []) + [x for x in out if x is not auto]


def ps5_saves(keys, i=0, n=1, total=20):
    """This part's share of `total` different PS5 saves whose decrypted copy is the very save in their container (an edit
    session's are left to Q3): candidates i, i+n, ... are checked until the share is full, so the parts never overlap."""
    want = total // n + (1 if i < total % n else 0)
    out = []
    for k, (g, where) in enumerate(ps5_candidates()):
        if k % n != i or len(out) >= want:
            continue
        try:
            if g['jsav'] is not None and X.decode(g['container'], keys)[0] != g['jsav']:
                continue
        except X.XboxSaveError:
            continue
        out.append((g, where))
    return out


def template(keys):
    """A PS5 save of this PC that has every story slot it can, for its account files (the newest download that has
    SARC0000 and the Autosave)."""
    for s in sorted(R.SESSIONS.glob('*/sessions/2026*'), key=lambda p: p.name, reverse=True) if R.SESSIONS.is_dir() else []:
        try:
            got = Q.read_source(s / 'dec')
        except S.PcError:
            continue
        slots = {g['slot'] for g in got['saves']}
        if {'SARC0000', S.AUTOSAVE} <= slots:
            return got
    return None


def pc_saves(tmp):
    """Every different PC story save of this PC: each complete version of each slot, read from copies made first in the
    temporary folder (only the save folders of the VODKA and VehicleForge folders are copied)."""
    out, seen, tmp = [], set(), Path(tempfile.mkdtemp(prefix='pc-', dir=tmp))      # (2026-12-28: a folder of its own each time: Q2 and Q3 both ask, and the second one stumbled over the first one's copy)
    for k, place in enumerate(PC_PLACES):
        if not place.is_dir():
            continue
        copy = tmp / ('pc-copy-%d' % k)
        if place.name == 'Runners':
            for sv in sorted(place.glob('*/session/data/%s/saves' % S.TITLE_ID)):
                shutil.copytree(sv, copy / sv.parents[3].name, dirs_exist_ok=False)
        else:
            shutil.copytree(place, copy)
        for d, dirs, files in os.walk(copy):
            dirs.sort()
            if '0' not in files or not S.VERSION_RE.fullmatch(Path(d).name):
                continue
            cdir = Path(d).parent
            name = S.folder_container(cdir.name)
            if not name or not S.is_story(name):
                continue
            m = S.complete(Path(d), cdir.name)
            if not m:
                continue
            try:
                files_ = {str(i): (Path(d) / str(i)).read_bytes() for i, n in enumerate(m['blobs']) if n in (X.BLOB_DATA, X.BLOB_HEADER)}
                asav, h = S.check_version(files_, cdir.name, m['names'])
            except (S.PcError, X.XboxSaveError, OSError):
                continue
            key = hashlib.sha256(asav).hexdigest()
            if key not in seen:
                seen.add(key)
                out.append((asav, '%s/%s/%s' % (place.name, cdir.name, Path(d).name)))
    return out


def part(items, i, n):
    return [x for k, x in enumerate(items) if k % n == i]


def q1(tmp, keys, i, n):
    mine, bad = ps5_saves(keys, i, n), []
    if not mine:
        print('SKIP Q1: no PS5 saves on this PC')
        return
    for k, (g, where) in enumerate(mine):
        root = R.vodka_like(tmp, 'q1-%d-%d' % (i, k))
        try:
            pc, jsav, edited = Q.to_pc(g, keys)
            res = S.write_slot(root, REL, g['slot'], pc, tmp / 'backups-q1', running=False, expect=None)
            back, bh, bv = S.read_slot(root, REL, g['slot'])          # strict, as the game reads it
            ch = X.parse_header(g['container'])
            ps5, _ = Q.to_ps5(back, X.decode(back, keys)[0], keys, False)
            ok = (not edited and res['verified'] and back == pc and X.decode(back, keys)[0] == jsav == X.decode(g['container'], keys)[0]
                  and same_header(bh, ch) and bh.version == X.XBOX and back[X.HDR:bh.end - X.TAG] == g['container'][X.HDR:ch.end - X.TAG]
                  and (bv['dir'] / '1').read_bytes() == X.save_game_header(back) and ps5 == g['container'])
            if not ok:
                bad.append(where + '/' + g['slot'])
        except (X.XboxSaveError, OSError) as e:
            bad.append((where, g['slot'], getattr(e, 'code', repr(e))))
    slots = sorted({g['slot'] for g, _ in mine})
    check(not bad and mine, 'Q1 part %d of %d: %d real PS5 saves (%s) -> PC game folder -> read back strictly: the same game data byte for byte, the same title, '
          'percent, slot, time and Load menu value, the game\'s own encrypted bytes; back to PS5: the very PS5 game file' % (i + 1, n, len(mine), ', '.join(slots)), bad)
    print('Q1 part %d: %s' % (i + 1, ', '.join('%s %s' % (w, g['slot']) for g, w in mine)))


def q2(tmp, keys, i, n):
    saves = pc_saves(tmp)
    if not saves:
        print('SKIP Q2: no PC saves on this PC')
        return
    tpl = template(keys)
    mine, bad = part(saves, i, n), []
    for k, (asav, where) in enumerate(mine):
        try:
            h = X.parse_header(asav)
            jsav = X.decode(asav, keys)[0]
            ps5, _ = Q.to_ps5(asav, jsav, keys, False)
            dest = tmp / ('q2-%d-%d' % (i, k))
            dest.mkdir()
            out = Q.write_files([{'slot': h.slot, 'ps5': ps5, 'jsav': jsav, 'title': h.title}], dest, keys, template=tpl)
            dec = Q.read_source(out['decrypted'])['saves'][0]
            has_tpl = any(s['slot'] == h.slot for s in (tpl or {}).get('saves', []))
            imp = Q.read_source(out['import'])['saves'][0] if out['import'] else None
            ph = X.parse_header(dec['container'])
            back, jb, ed = Q.to_pc(imp or dec, keys)
            ok = (dec['jsav'] == jsav and X.decode(dec['container'], keys)[0] == jsav and same_header(ph, h) and ph.version == X.PS5
                  and dec['container'][X.HDR:ph.end - X.TAG] == asav[X.HDR:h.end - X.TAG] and back == asav and not ed and jb == jsav
                  and bool(out['import']) == has_tpl and (imp is None or (imp['container'] == dec['container'] and imp['jsav'] is None
                  and Q.sfo_text(imp['files'][Q.SFO], 'SUBTITLE') == h.title[:127])))
            if h.slot == S.AUTOSAVE and imp is not None:
                ok = ok and len(imp['raw']) == X.PS5_AUTOSAVE_SIZE
            if not ok:
                bad.append(where)
        except (X.XboxSaveError, OSError) as e:
            bad.append((where, getattr(e, 'code', repr(e))))
    check(not bad and mine, 'Q2 part %d of %d: %d real PC saves -> PS5 files (Decrypted and the PS5 import form) -> read back as a PS5 save tool gives them: '
          'the same game data, title, percent, slot, time and encrypted bytes; back to the PC: byte for byte the save it came from' % (i + 1, n, len(mine)), bad)
    if i == 0:
        print('Q2 has %d different PC saves in all (this PC has no more); the PS5 save for the account files: %s'
              % (len(saves), ', '.join(sorted(s['slot'] for s in tpl['saves'])) if tpl else 'none'))


def q3(tmp, keys):
    saves, pcs = ps5_saves(keys, 0, 1, 1), pc_saves(tmp)
    if not saves or not pcs:
        print('SKIP Q3: needs a PS5 save and a PC save')
        return
    g = dict(saves[0][0])
    ch = X.parse_header(g['container'])
    g['jsav'], _ = money.stamp_saved(X.decode(g['container'], keys)[0], ch.time + 3600)
    root = R.vodka_like(tmp, 'q3')
    pc, jsav, edited = Q.to_pc(g, keys, now=ch.time - 50)
    S.write_slot(root, REL, g['slot'], pc, tmp / 'backups-q3', running=False, expect=None)
    back, bh, _ = S.read_slot(root, REL, g['slot'])
    check(edited and X.decode(back, keys)[0] == g['jsav'] and bh.time == ch.time + 1 and bh.title == ch.title and bh.slot == ch.slot,
          'Q3 an edited PS5 save into the PC game: packed around the edit, dated after its own time (never earlier), title and slot kept, read back as the edit',
          (edited, bh.time - ch.time))
    asav = pcs[0][0]
    h = X.parse_header(asav)
    e2, _ = money.stamp_saved(X.decode(asav, keys)[0], h.time + 3600)
    ps5, newer = Q.to_ps5(asav, e2, keys, True, now=h.time + 7200)
    dest = tmp / 'q3-files'
    dest.mkdir()
    out = Q.write_files([{'slot': h.slot, 'ps5': ps5, 'jsav': e2, 'title': h.title}], dest, keys, template=None)
    dec = Q.read_source(out['decrypted'])['saves'][0]
    ph = X.parse_header(dec['container'])
    check(dec['jsav'] == e2 and X.decode(dec['container'], keys)[0] == e2 and ph.time == h.time + 7200 and ph.title == h.title and ph.version == X.PS5
          and out['import'] is None, 'Q3 an edited PC save as PS5 files: the edit, dated now, title kept; with no PS5 save of the user only the Decrypted form',
          (ph.time - h.time,))


def main():
    if not KEYS.is_file():
        print('SKIP: no keys on this PC')
        return
    keys = X.parse_keys(KEYS.read_bytes())
    args = sys.argv[1:]
    tmp = Path(tempfile.mkdtemp(prefix='pcps5-real-'))
    try:
        if not args or args[0] == 'q1':
            q1(tmp, keys, *(map(int, args[1:3]) if len(args) >= 3 else (0, 1)))
        if not args or args[0] == 'q2':
            q2(tmp, keys, *(map(int, args[1:3]) if len(args) >= 3 else (0, 1)))
        if not args or args[0] == 'q3':
            q3(tmp, keys)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\ntest_pcps5_real%s: %d checks, %d failed' % (' ' + ' '.join(args) if args else '', N[0], len(FAILS)))
    if FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()

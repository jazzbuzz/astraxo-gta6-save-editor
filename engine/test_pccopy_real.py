# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""PC copy (Trial) on real saves of this PC, always in copies in a temporary folder (pcsave.py):
  R1-R3  the Xbox saves of "GTA VI Chapters 1-3 - Save Data" (runner layout): every slot lists, reads and decodes; each
         written back unchanged becomes the next version with the same bytes, the old version kept
  R4     about 20 of the owner's PS5 saves (the sessions of this PC): PS5 -> PC copy -> written into a VODKA-like folder ->
         read back -> the same game data; back to PS5 1 to 1 (the game's own encrypted bytes)
  R5     the owner's own VODKA saves (the copy in Desktop\\Astra XO\\PC-SAVES): folder hashes, manifest, blobs count and
         Save Game Header exactly as VODKA wrote them
  R6     an edited save: packed, dated now, written, read back
Skips what is missing on this PC. Never reads or writes a game's own folder.  Run: python -I -X utf8 engine/test_pccopy_real.py"""
import hashlib, os, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcsave as S, xboxsave as X

HOME = Path.home()
CHAPTERS = HOME / 'Desktop' / 'GTA VI Chapters 1-3 - Save Data'
VODKA_COPY = HOME / 'Desktop' / 'Astra XO' / 'PC-SAVES' / 'vodka-2026-12-21' / 'saves'
KEYS = HOME / 'GTA6SaveEditor' / 'xbox' / 'keys.json'
SESSIONS = HOME / 'GTA6SaveEditor' / 'consoles'
REL = S.USER + '/' + S.SCID
FAILS, N = [], [0]


def check(ok, what, detail=''):
    N[0] += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok or detail == '' else '  -> %r' % (detail,)), flush=True)
    if not ok:
        FAILS.append(what)


def tree(root):
    """{relative path: sha256} of every file under root (to prove a folder unchanged)."""
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = Path(d) / f
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def game_root(tmp, saves_folder, name):
    """A game folder (<tmp>/<name>/data/7952987A/saves/...) made from a folder holding <user>/<config>/..."""
    root = tmp / name / 'data'
    shutil.copytree(saves_folder, root / S.TITLE_ID / 'saves')
    return root


def r1_to_r3(tmp, keys):
    ch1 = CHAPTERS / 'Ch01 - Xbox story slots' / 'saves'
    ch3 = CHAPTERS / 'Ch03 - Xbox story slots' / S.SCID
    if not ch1.is_dir() or not ch3.is_dir():
        print('SKIP R1-R3: no %s' % CHAPTERS)
        return
    root = game_root(tmp, ch1, 'ch01')
    ls = S.list_saves(root)
    got = {r['slot']: r['version'] for r in ls['saves']}
    check(len(got) == 14 and got.get('SARC0000') == 4 and got.get('SARC0015') == 580 and all(r['editable'] for r in ls['saves'])
          and not ls['damaged'] and not ls['legacy'], 'R1 Ch01: 14 story slots at their versions (SARC0000 v4 ... SARC0015 v580), all editable', got)
    if keys is not None:
        bad = []
        for r in ls['saves']:
            asav, h, v = S.read_slot(root, REL, r['slot'])
            try:
                X.check_jsav(X.decode(asav, keys)[0])
            except X.XboxSaveError as e:
                bad.append((r['slot'], e.code))
        check(not bad, 'R1 Ch01: every slot decodes to a good JSAV', bad)
    before = tree(root)
    wrote, bad = 0, []
    for r in ls['saves']:
        asav, h, v = S.read_slot(root, REL, r['slot'])
        cdir = S.container_dir(S.provider_at(root, REL), r['slot'])
        old_files = {f.name: f.read_bytes() for f in v['dir'].iterdir()}
        res = S.write_slot(root, REL, r['slot'], asav, tmp / 'backups-ch01', running=False,
                           expect=(v['number'], hashlib.sha256(asav).hexdigest()))
        a2, h2, v2 = S.read_slot(root, REL, r['slot'])
        kept = {f.name: f.read_bytes() for f in (cdir / ('v%d' % v['number'])).iterdir()}
        if not (res['verified'] and v2['number'] == v['number'] + 1 and a2 == asav and kept == old_files and res['blobsFile'] is False):
            bad.append(r['slot'])
        wrote += 1
    check(wrote == 14 and not bad, 'R2 Ch01: each slot written back unchanged is v<N+1> with the same bytes, the old version kept, no blobs file (VIctory layout)', bad)
    after = tree(root)
    changed = [k for k in before if after.get(k) != before[k]]
    check(not changed and len(after) == len(before) + 14 * 3, 'R2 Ch01: nothing of the player\'s changed; only 14 new versions of 3 files each', changed[:3])
    backups = sorted(p for p in (tmp / 'backups-ch01').iterdir() if p.is_dir())
    check(len(backups) == 14 and all((b / 'info.json').is_file() for b in backups), 'R2 a checked copy of the whole folder before each write', len(backups))
    root3 = tmp / 'ch03' / 'data'
    shutil.copytree(ch3, root3 / S.TITLE_ID / 'saves' / S.USER / S.SCID)
    ls3 = {r['slot']: r for r in S.list_saves(root3)['saves']}
    check(ls3.get('SARC0002', {}).get('version') == 86 and ls3.get('SARC0015', {}).get('version') == 650,
          'R3 Ch03: the highest version is the save (SARC0002 v86 of v68...v86, SARC0015 v650)', {k: v['version'] for k, v in ls3.items()})
    asav, h, v = S.read_slot(root3, REL, 'SARC0002')
    res = S.write_slot(root3, REL, 'SARC0002', asav, tmp / 'backups-ch03', running=False, expect=(86, hashlib.sha256(asav).hexdigest()))
    check(res['version'] == 87 and all((S.container_dir(S.provider_at(root3, REL), 'SARC0002') / ('v%d' % n)).is_dir() for n in (68, 71, 76, 82, 86)),
          'R3 Ch03: the next write is v87 and every older version stays', res['version'])


def ps5_saves(keys, limit=20):
    """(pairs, others): up to `limit` different PS5 saves of this PC's sessions, newest first, as (chives.dat container,
    the decrypted JSAV beside it, name) where the container holds exactly that JSAV; and up to two where it doesn't (an
    edit session's JSAV next to the container it was opened from), which must be refused."""
    out, others, seen = [], [], set()
    if not SESSIONS.is_dir():
        return out, others
    sessions = sorted(SESSIONS.glob('*/sessions/2026*'), key=lambda p: p.name, reverse=True)
    for s in sessions:
        for d in sorted((s / 'dec').glob('sdimg_*')):
            ch = d / 'chives.dat'
            inner = 'memory.dat' if d.name == 'sdimg_sce_sdmemory' else d.name.replace('sdimg_SAVEDATA', '')
            js = d / inner
            if not ch.is_file() or not js.is_file():
                continue
            raw, jsav = ch.read_bytes(), js.read_bytes()
            key = hashlib.sha256(raw + jsav).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            ps5 = X.unwrap_slayer(raw) if raw.startswith(b'SLAYER1\0') else raw
            try:
                holds = X.decode(ps5, keys)[0] == jsav
            except X.XboxSaveError:
                continue
            if holds and len(out) < limit:
                out.append((ps5, jsav, '%s/%s' % (s.name, d.name)))
            elif not holds and len(others) < 2:
                others.append((ps5, jsav, '%s/%s' % (s.name, d.name)))
            if len(out) >= limit and len(others) >= 2:
                return out, others
    return out, others


def vodka_like(tmp, name):
    """A game folder laid out as VODKA keeps one, with a Player container that has the blobs file (as VODKA writes)."""
    root = tmp / name / 'data'
    prov = root / S.TITLE_ID / 'saves' / S.USER / S.SCID
    v = prov / S.container_folder('Player') / 'v1'
    v.mkdir(parents=True)
    (v / '0').write_bytes(b'player')
    (v / '1').write_bytes(b'header')
    (v / 'blobs').write_bytes((2).to_bytes(4, 'little'))
    (v / 'manifest').write_bytes(S.manifest('Player', 'Player', [X.BLOB_DATA, X.BLOB_HEADER]))
    return root


def r4(tmp, keys):
    if keys is None:
        print('SKIP R4: no keys on this PC')
        return
    saves, others = ps5_saves(keys)
    if not saves:
        print('SKIP R4: no PS5 saves on this PC')
        return
    refused = []
    for ps5, jsav, name in others:
        try:
            S.from_ps5(ps5, keys, expect=jsav)
        except X.XboxSaveError as e:
            refused.append(e.code)
    check(refused == ['xbox_container_mismatch'] * len(others), 'R4 a PS5 container next to a JSAV it does not hold is refused (%d tried)' % len(others), refused)
    bad, n = [], 0
    for i, (ps5, jsav, name) in enumerate(saves):
        try:
            h = X.parse_header(ps5)
            root = vodka_like(tmp, 'r4-%d' % i)
            pc = S.from_ps5(ps5, keys, expect=jsav)
            res = S.write_slot(root, REL, h.slot, pc, tmp / 'backups-r4', running=False, expect=None)
            back, bh, bv = S.read_slot(root, REL, h.slot)
            vdir = bv['dir']
            again = X.convert(back, keys, X.PS5, expect=jsav)
            ok = (res['verified'] and res['blobsFile'] and back == pc and X.decode(back, keys)[0] == jsav
                  and (vdir / '1').read_bytes() == X.save_game_header(back)
                  and (vdir / 'manifest').read_bytes() == S.manifest(h.slot, h.slot, [X.BLOB_DATA, X.BLOB_HEADER])
                  and (vdir / 'blobs').read_bytes() == b'\x02\0\0\0'
                  and back[X.HDR:bh.end - X.TAG] == ps5[X.HDR:h.end - X.TAG]
                  and again[X.HDR:] [:h.end - X.HDR - X.TAG] == ps5[X.HDR:h.end - X.TAG] and X.decode(again, keys)[0] == jsav)
            if h.slot == S.AUTOSAVE:
                ok = ok and len(X.to_ps5_autosave_file(again)) == X.PS5_AUTOSAVE_SIZE
            n += 1
            if not ok:
                bad.append(name)
        except (X.XboxSaveError, OSError) as e:
            bad.append((name, getattr(e, 'code', repr(e))))
    check(n == len(saves) and not bad, 'R4 %d real PS5 saves: to the PC copy 1 to 1, written into a VODKA folder, read back as the same game data, back to PS5 with the game\'s own bytes' % len(saves), bad)


def r5(tmp):
    if not VODKA_COPY.is_dir():
        print('SKIP R5: no copy of the owner\'s VODKA saves')
        return
    prov = VODKA_COPY / S.USER / S.SCID
    rows = {}
    for d in sorted(prov.iterdir()):
        name = S.folder_container(d.name)
        v = S.current(d)
        rows[name] = (d.name == S.container_folder(name), v['count'],
                      (v['dir'] / 'manifest').read_bytes() == S.manifest(name, name, [X.BLOB_DATA, X.BLOB_HEADER]))
    check(set(rows) == {'SARC0000', 'SARC0015', 'Player', 'SettingsProfileSettings'} and all(all(r) for r in rows.values()),
          'R5 the owner\'s VODKA saves: every folder hash, blobs count and manifest is the one VODKA wrote', rows)
    root = game_root(tmp, VODKA_COPY, 'vodka')
    ls = {r['slot']: r for r in S.list_saves(root)['saves']}
    ok = ls.get('SARC0000', {}).get('title') == 'Gone Fishing' and ls.get('SARC0015', {}).get('version') == 13 and all(r['editable'] for r in ls.values())
    for slot in ('SARC0000', 'SARC0015'):
        asav, h, v = S.read_slot(root, REL, slot)
        ok = ok and (v['dir'] / '1').read_bytes() == X.save_game_header(asav)
    check(ok, 'R5 the owner\'s VODKA saves list (Gone Fishing, the Autosave at v13) and each Save Game Header is the one made from its save', ls)


def r6(tmp, keys):
    if keys is None or not VODKA_COPY.is_dir():
        print('SKIP R6: no keys or no VODKA copy')
        return
    root = game_root(tmp, VODKA_COPY, 'vodka-r6')
    asav, h, v = S.read_slot(root, REL, 'SARC0000')
    jsav, _ = X.decode(asav, keys)
    edited = X.encode(jsav, asav, keys, version=X.XBOX)
    dated = S.newest(edited, jsav, keys, now=h.time - 100)
    res = S.write_slot(root, REL, 'SARC0000', dated, tmp / 'backups-r6', running=False, expect=(v['number'], hashlib.sha256(asav).hexdigest()))
    back, bh, bv = S.read_slot(root, REL, 'SARC0000')
    check(res['version'] == 2 and X.decode(back, keys)[0] == jsav and bh.time == h.time + 1 and bh.title == h.title and bv['count'],
          'R6 an edited save is packed, dated after its own time (never earlier), written as v2 with the blobs file, and reads back', (res['version'], bh.time - h.time))


def main():
    keys = None
    if KEYS.is_file():
        try:
            keys = X.parse_keys(KEYS.read_bytes())
        except X.XboxSaveError:
            keys = None
    tmp = Path(tempfile.mkdtemp(prefix='pccopy-real-'))
    try:
        r1_to_r3(tmp, keys)
        r4(tmp, keys)
        r5(tmp)
        r6(tmp, keys)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\ntest_pccopy_real: %d checks, %d failed' % (N[0], len(FAILS)))
    if FAILS:
        sys.exit(1)


if __name__ == '__main__':
    main()

"""Checks that a GTA app release holds exactly the editor built from its source. GitHub's "Release matches source"
check runs this on every published release, and anyone can run it:

    python tools/check_release.py AstraXoGta6Editor-1.6.72.zip --tag v1.6.72

    zip                the zip from the release's page on GitHub
    --tag <tag>        take the source from that tag of this Git repository (git fetch --tags first, if it is missing)
    --source <folder>  or compare with the source in a folder (default: this folder as it is)
    --keep             keep the temporary folder (the extracted editor and the copy of the source)

How: the editor folder of the zip (AstraXoGta6Editor/editor) is extracted to a temporary folder. The source is copied
there the way tools/build_editor.ps1 snapshots it for the free kind: tests are left out, engine/build_kind.py becomes
the free kind file it writes, and NOTICE.md gets the same cut. Then the source's own tools/compare_build.py --kind free
compares the two: the code of every engine module, every data file byte for byte, the build kind and the neon data.
Two differences are expected and named in the output: text files whose line endings differ (the release is built on
Windows, where some files have CRLF; git keeps LF; the text is the same) and README.md (the editor carries its own;
GitHub's is the repository's front page). It also checks that the exe holds none of the modules the free edition
leaves out. The zip, the source and this repository are not changed (only the temporary copies are), and nothing of
the release is run. Needs PyInstaller (python -m pip install -r requirements-dev.txt): it reads the exe's archive.
Exit code: 0 the release holds exactly this source, 1 it does not, 2 the check could not run."""
import argparse, importlib.util, io, re, shutil, subprocess, sys, tarfile, tempfile, zipfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent.parent
EDITOR = 'AstraXoGta6Editor/editor/'
# The snapshot rules of tools/build_editor.ps1 -Kind free (keep them the same): the folders and files it copies,
# what it leaves out of them, and the free kind file it writes ($kindBytes.free).
FOLDERS = ('engine', 'ui', 'vendor', 'assets', 'docs')
ROOT_FILES = ('LICENSE', 'README.md', 'NOTICE.md', 'NOTICE-SaveGarage', 'astraxo_only.flag', 'update_app.ps1',
              'build.bat', 'requirements.txt')
SKIP = shutil.ignore_patterns('__pycache__', 'test_data', 'testdata')
NOT_BUILT = re.compile(r'^(test_.*|page040_.*|build_gun_kits\.py|.*\.py\.[^.\\/]+)$')   # in engine/: tests and helpers
LEFT_OUT = ('engine/axo_limits.py', 'engine/members.py', 'engine/claude_lab.py',          # $freeLeftOut
            'engine/play_as.py', 'engine/play_as_looks.py', 'engine/characters.py', 'engine/own_looks.py',  # $ownerOnly
            'engine/sgx/charlooks.py', 'engine/sgx/charlooksdata.py', 'engine/sgx/charlooksworn.py',
            'ui/playas-mandy.webp', 'ui/characters.js', 'ui/cats/characters.webp')         # $ownerOnlyUi
FREE_KIND = b'OWNER_BUILD = False\nFREE_BUILD = True\nASTRAXO_ONLY = True\n'
LEFT_OUT_MODULES = sorted(p[len('engine/'):-3].replace('/', '.') for p in LEFT_OUT if p.endswith('.py'))


def cannot(why):
    print('RESULT  : could not check: %s' % why)
    return 2


def stop(why):
    sys.exit(cannot(why))


def left_out_in_exe(exe):
    """The left-out modules that are in the exe's archive (there must be none); None when it cannot be read."""
    try:
        from PyInstaller.archive.readers import CArchiveReader
        car = CArchiveReader(str(exe))
        pyz = car.open_embedded_archive([n for n, e in car.toc.items() if e[-1] == 'z'][0])
        return [m for m in LEFT_OUT_MODULES if m in pyz.toc]
    except Exception as e:
        print('left out: cannot read %s: %s' % (exe, e))
        return None


def safe(name):
    p = PurePosixPath(name)
    return not (p.is_absolute() or '..' in p.parts or ':' in name or '\\' in name)


def source_of_tag(tag, dest):
    """The files of <tag> from this repository, into dest (core.autocrlf off; a tag's .gitattributes still applies,
    so .bat files come with CRLF: line endings are forgiven anyway)."""
    if not re.fullmatch(r'[A-Za-z0-9._/-]+', tag) or tag.startswith('-'):
        stop('not a tag name: %r' % tag)
    r = subprocess.run(['git', '-C', str(HERE), '-c', 'core.autocrlf=false', 'archive', '--format=tar', tag + '^{commit}'],
                       capture_output=True)
    if r.returncode != 0:
        stop('git archive %s failed: %s\n(run "git fetch --tags" to get the tags, or "git fetch upstream --tags" in a fork)'
                 % (tag, r.stderr.decode('utf-8', 'replace').strip()))
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        members = [m for m in t.getmembers() if (m.isfile() or m.isdir()) and safe(m.name)]
        t.extractall(dest, members, filter='data')


def main():
    ap = argparse.ArgumentParser(description='Does a GTA app release hold exactly the editor built from its source?')
    ap.add_argument('zip', help='AstraXoGta6Editor-<version>.zip from the release page')
    ap.add_argument('--tag', default=None, help='take the source from this tag of this Git repository, e.g. v1.6.72')
    ap.add_argument('--source', default=None, help='or the source folder (default: this folder)')
    ap.add_argument('--keep', action='store_true', help='keep the temporary folder')
    a = ap.parse_args()
    if a.tag and a.source:
        ap.error('give --tag or --source, not both')
    if importlib.util.find_spec('PyInstaller') is None:
        return cannot('PyInstaller is missing here (python -m pip install -r requirements-dev.txt)')
    tmp = Path(tempfile.mkdtemp(prefix='gse-release-'))
    try:
        if a.tag:
            src = tmp / 'tag'
            source_of_tag(a.tag, src)
        else:
            src = Path(a.source or HERE).resolve()
        if not (src / 'engine' / 'app.py').is_file() or not (src / 'tools' / 'compare_build.py').is_file():
            stop('not a source folder of the editor: %s' % src)
        version = re.search(r"(?m)^VERSION = '([^']+)'", (src / 'engine' / 'app.py').read_text('utf-8'))

        with zipfile.ZipFile(a.zip) as z:
            names = [n for n in z.namelist() if n.startswith(EDITOR)]
            bad = [n for n in names if not safe(n)]
            if bad:
                stop('the zip has unsafe paths, not extracting: %s' % bad[:3])
            if EDITOR + 'GTA6SaveEditor.exe' not in names:
                stop('no %sGTA6SaveEditor.exe in %s: not a GTA app release with the editor' % (EDITOR, a.zip))
            z.extractall(tmp / 'release', names)
        build = tmp / 'release' / 'AstraXoGta6Editor' / 'editor'

        snap = tmp / 'source'
        for d in FOLDERS:
            if (src / d).is_dir():
                shutil.copytree(src / d, snap / d, ignore=SKIP)
        for f in ROOT_FILES:
            if (src / f).is_file():
                shutil.copyfile(src / f, snap / f)
        for p in (snap / 'engine').iterdir():
            if p.is_file() and NOT_BUILT.match(p.name):
                p.unlink()
        for rel in LEFT_OUT:
            (snap / rel).unlink(missing_ok=True)
        (snap / 'engine' / 'build_kind.py').write_bytes(FREE_KIND)
        # build_editor.ps1 rewrites NOTICE.md for every build but the owner's: the owner-only section cut, no BOM
        notice = snap / 'NOTICE.md'
        if notice.is_file():
            text = notice.read_bytes().decode('utf-8-sig')
            notice.write_bytes(re.sub(r'(?ms)^## Play as Mandy.*?(?=^## )', '', text).encode('utf-8'))

        # The two known differences, both named below; nothing else is forgiven.
        # 1. Line endings: a text file (no zero byte) whose only difference is CRLF against LF has the same text.
        data = build / '_internal'
        eol = []
        for p in sorted(snap.rglob('*')):
            b = data / p.relative_to(snap)
            if p.is_file() and b.is_file():
                rb, sb = b.read_bytes(), p.read_bytes()
                if rb != sb and b'\0' not in rb + sb and rb.replace(b'\r\n', b'\n') == sb.replace(b'\r\n', b'\n'):
                    b.write_bytes(sb)
                    eol.append(p.relative_to(snap).as_posix())
        # 2. README.md: the editor carries its own README.md; on GitHub, README.md is this repository's front page.
        readme = (data / 'README.md').is_file() and (snap / 'README.md').is_file() and \
            (data / 'README.md').read_bytes() != (snap / 'README.md').read_bytes()
        if readme:
            shutil.copyfile(data / 'README.md', snap / 'README.md')

        print('release : %s (%d files of the editor)' % (a.zip, len(names)))
        print('source  : %s (editor %s), copied as tools/build_editor.ps1 -Kind free snapshots it'
              % ('tag ' + a.tag if a.tag else src, version.group(1) if version else '?'))
        print('note    : %d text file(s) differ only in line endings (CRLF against LF): same text%s'
              % (len(eol), (': ' + ', '.join(eol[:8]) + (', ...' if len(eol) > 8 else '')) if eol else ''))
        print('note    : README.md %s' % ("not compared: the release carries the editor's own README.md; GitHub's is the "
                                          "repository's front page" if readme else 'is the same'))
        sys.stdout.flush()
        p = subprocess.Popen([sys.executable, '-I', str(src / 'tools' / 'compare_build.py'), '--build', str(build),
                              '--copy', str(snap), '--kind', 'free'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        checks = 0
        for raw in p.stdout:
            line = raw.decode('utf-8', 'replace').rstrip('\r\n')
            checks += line.startswith('CHECK ')
            print(line)
        code = p.wait()
        if checks == 0:
            return cannot('tools/compare_build.py stopped before its checks (exit %s; see above)' % code)
        found = left_out_in_exe(build / 'GTA6SaveEditor.exe')
        if found is None:
            return cannot('the exe\'s archive could not be read')
        print('CHECK %-14s: %s' % ('left out', 'ok (none of the %d left-out modules is in the exe)' % len(LEFT_OUT_MODULES)
                                    if not found else 'FAIL (in the exe: %s)' % ', '.join(found)))
        if code == 0 and not found:
            print('RESULT  : the release holds exactly this source')
            return 0
        print('RESULT  : the release does NOT match this source (see the FAIL lines above)')
        return 1
    finally:
        if a.keep:
            print('kept    : %s' % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())

# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""The pictures of the editor, for a build or a start from the public source.

Since 2.1.26 the public source is code only: the pictures belong to the people NOTICE.md names, they are not under the GPL
and not part of the source. The released program has them. This takes them out of the newest release's own zip and puts
them where the editor looks for them. Without them the editor works too, it shows no pictures then.

  python -I tools/get_pictures.py                gets what is missing (one download, about 230 MB)
  python -I tools/get_pictures.py --zip <file>   takes them from a release zip that is on this computer
  python -I tools/get_pictures.py --tag v2.1.26  takes them out of that release, not the newest one
  python -I tools/get_pictures.py --all          exit code 1 when one of them is still missing at the end (for a build that is published)
  python -I tools/get_pictures.py --check        changes nothing; exit code 1 when a picture is missing

tools/pictures.json lists each picture with its sha256: only a file on the list with exactly that content is written.
2026-12-23 (2.2.0): the same way it brings the other files the source leaves out (tools/export_source.py): the lists of others
(engine/others/*.json and *.bin, credited in NOTICE.md), AI Detection's face models (ui/detect/*.bin) and the 3D figure's body (ui/body3d/*.bin)."""
import hashlib, json, os, re, ssl, sys, tempfile, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, 'tools', 'pictures.json')
SITE = 'https://github.com/jazzbuzz/astraxo-gta6-save-editor/releases/'
INSIDE = 'AstraXoGta6Editor/editor/_internal/'
NAME = re.compile(r'(?:engine|ui)/(?:[A-Za-z0-9_-][A-Za-z0-9_. -]*/)*[A-Za-z0-9_-][A-Za-z0-9_. -]*\.(?:webp|png|jpg)'
                  r'|engine/others/[A-Za-z0-9_-]+\.(?:json|bin)|ui/(?:detect|body3d)/[A-Za-z0-9_-]+\.bin')   # 2.2.0: see above


def wanted():
    with open(LIST, encoding='utf-8') as f: rows = json.load(f)
    for name in rows:
        if not NAME.fullmatch(name) or '..' in name: raise SystemExit('not a picture of the editor: %r' % name)
    return rows


def missing(rows):
    return {n: h for n, h in rows.items() if not os.path.isfile(os.path.join(ROOT, *n.split('/')))}


def ask(url):
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'astraxo-source'}), timeout=60, context=ctx)


def download(to, want=''):
    if want: tag = re.fullmatch(r'v(\d+(?:\.\d+)+)', want)
    else:
        with ask(SITE + 'latest') as r: tag = re.search(r'/releases/tag/v(\d+(?:\.\d+)+)$', r.geturl())  # GitHub leads "latest" to the newest one
    if not tag: raise OSError('the release %s was not found' % (want or '(the newest one)'))
    name = 'AstraXoGta6Editor-%s.zip' % tag[1]
    with ask(SITE + 'download/v%s/%s' % (tag[1], name)) as r:
        print('Getting the pictures from %s (%d MB, once)...' % (name, int(r.headers.get('Content-Length') or 0) // 1000000), flush=True)
        while True:
            b = r.read(1 << 20)
            if not b: return
            to.write(b)


def unpack(path, need):
    got = 0
    with zipfile.ZipFile(path) as z:
        there = set(z.namelist())
        for name, sha in need.items():
            if INSIDE + name not in there: continue
            data = z.read(INSIDE + name)
            if hashlib.sha256(data).hexdigest() != sha: continue
            out = os.path.join(ROOT, *name.split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out + '.part', 'wb') as f: f.write(data)
            os.replace(out + '.part', out); got += 1
    return got


def main(argv):
    rows = wanted(); need = missing(rows)
    if '--check' in argv or not need:
        print('%d of %d pictures are here' % (len(rows) - len(need), len(rows))); return 1 if need else 0
    try:
        if '--zip' in argv: got = unpack(argv[argv.index('--zip') + 1], need)
        else:
            with tempfile.TemporaryDirectory(prefix='gse-pictures-') as tmp:
                p = os.path.join(tmp, 'release.zip')
                with open(p, 'wb') as f: download(f, argv[argv.index('--tag') + 1] if '--tag' in argv else '')
                got = unpack(p, need)
    except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile) as e:
        print('The pictures could not be loaded (%s). The editor works without them.' % e); return 1
    left = len(need) - got
    print('%d pictures are in place%s' % (got, ', %d newer than that release (they come with the next one)' % left if left else '')); return 0 if got and not (left and '--all' in argv) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""Claude Lab (owner build only, 0.6.0, 2026-12-05; the owner: "a section between me and you, admin and Claude, no one
can see it except me ... I upload my save there and you can check what's wrong ... or change my outfit").

Everything stays on this PC; nothing is sent anywhere. The owner picks a save the editor already has decrypted (a Save
Swap source: PS5 downloads, Documents\\GTA VI Saves copies, folders, community saves) and writes what he wants. Send
copies it into the lab inbox:

    Documents\\Astra XO Lab\\inbox\\<YYYY-MM-DD HH-MM-SS> <save>\\
        <memory.dat | SARCnnnn>     the decrypted save, byte for byte (the source file is never changed)
        sce_sys\\                    the source's sce_sys when it has one (Save Swap keeps the target's own anyway)
        request.json                {note, sent, source: {user, subtitle, file, where, progress, gameSaved, path}}
        note.txt                    the note, for reading by eye
        reply.txt                   Claude's answer (written by Claude with tools\\claude_lab.py; the page shows it)

Claude's saves go back as Save Swap sources: Documents\\GTA VI Saves\\<YYYY-MM-DD HH-MM> - Claude\\<name>\\<file>, so they
show in Save Swap as "Claude" and get swapped into a slot and uploaded like any other save (put_result)."""
import json
import re
import shutil
import time
from pathlib import Path

INBOX = 'inbox'
NOTE_MAX = 4000
REPLY_MAX = 20000
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_ID = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}-\d{2}-\d{2}[^\\/]{0,70}\Z')


class LabError(Exception):
    pass


def _name(text, fallback):
    t = _BAD.sub('', str(text or '')).strip().rstrip('. ')
    return t[:50] or fallback


def lab_dir(docs):
    return Path(docs) / 'Astra XO Lab'


def _req_dir(docs, rid):
    rid = str(rid or '')
    if not _ID.match(rid) or _BAD.search(rid) or rid != rid.strip().rstrip('.'):
        raise LabError('bad_id')
    d = lab_dir(docs) / INBOX / rid
    if not (d / 'request.json').is_file():
        raise LabError('stale_item')
    return d


def send(docs, src, note):
    """Copy the Save Swap source `src` (a swap_sources entry) and the owner's note into a new inbox folder -> its id."""
    note = str(note or '').strip()
    if not note:
        raise LabError('no_note')
    note = note[:NOTE_MAX]
    f = Path(src['path'])
    with open(f, 'rb') as fh:
        if fh.read(4) != b'JSAV':
            raise LabError('not_a_save')
    when = time.strftime('%Y-%m-%d %H-%M-%S')
    base = '%s %s' % (when, _name(src.get('subtitle') or src.get('file'), 'save'))
    rid, n = base, 2
    while (lab_dir(docs) / INBOX / rid).exists():
        rid, n = '%s (%d)' % (base, n), n + 1
    d = lab_dir(docs) / INBOX / rid
    tmp = d.with_name(d.name + '.part')
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    shutil.copy2(f, tmp / f.name)
    if (f.parent / 'sce_sys').is_dir():
        shutil.copytree(f.parent / 'sce_sys', tmp / 'sce_sys')
    keep = {k: src.get(k) for k in ('user', 'subtitle', 'file', 'where', 'progress', 'gameSaved', 'path', 'title', 'region')}
    (tmp / 'request.json').write_text(json.dumps({'note': note, 'sent': int(time.time()), 'source': keep}, indent=1,
                                                 ensure_ascii=False), 'utf-8')
    (tmp / 'note.txt').write_text(note + '\n', 'utf-8')
    if (tmp / f.name).read_bytes() != f.read_bytes():
        shutil.rmtree(tmp)
        raise LabError('copy_failed')
    tmp.rename(d)
    return rid


def requests(docs):
    """Every inbox request, newest first: [{id, note, sent, source, file, reply, replied}]."""
    root = lab_dir(docs) / INBOX
    out = []
    for d in sorted(root.glob('*'), reverse=True) if root.is_dir() else []:
        if d.name.endswith('.part') or not _ID.match(d.name):
            continue
        try:
            r = json.loads((d / 'request.json').read_text('utf-8'))
        except (OSError, ValueError):
            continue
        reply = None
        try:
            reply = (d / 'reply.txt').read_text('utf-8').strip()[:REPLY_MAX] or None
            replied = int((d / 'reply.txt').stat().st_mtime)
        except OSError:
            replied = None
        src = r.get('source') if isinstance(r.get('source'), dict) else {}
        out.append({'id': d.name, 'note': str(r.get('note') or ''), 'sent': r.get('sent'), 'source': src,
                    'file': next((x.name for x in d.iterdir() if x.is_file() and (x.name == 'memory.dat' or x.name.startswith('SARC'))), None),
                    'reply': reply, 'replied': replied if reply else None})
    return out


def delete(docs, rid):
    """Take a request out of the inbox (its folder goes to the lab's 'done' folder, nothing is lost)."""
    d = _req_dir(docs, rid)
    done = lab_dir(docs) / 'done'
    done.mkdir(parents=True, exist_ok=True)
    to, n = done / d.name, 2
    while to.exists():
        to, n = done / ('%s (%d)' % (d.name, n)), n + 1
    shutil.move(str(d), str(to))


def save_path(docs, rid):
    """The decrypted save of a request (for Claude to read)."""
    d = _req_dir(docs, rid)
    f = next((x for x in d.iterdir() if x.is_file() and (x.name == 'memory.dat' or x.name.startswith('SARC'))), None)
    if f is None:
        raise LabError('stale_item')
    return f


def reply(docs, rid, text):
    d = _req_dir(docs, rid)
    text = str(text or '').strip()
    if not text:
        raise LabError('no_note')
    (d / 'reply.txt').write_text(text[:REPLY_MAX] + '\n', 'utf-8')


def put_result(docs, rid, data, name):
    """A save Claude made for request rid -> Documents\\GTA VI Saves\\<date> - Claude\\<name>\\<the request's file name>,
    with the request's sce_sys. Save Swap lists it as "Claude". Returns the file path."""
    if not isinstance(data, (bytes, bytearray)) or data[:4] != b'JSAV':
        raise LabError('not_a_save')
    src = save_path(docs, rid)
    top = Path(docs) / 'GTA VI Saves' / ('%s - Claude' % time.strftime('%Y-%m-%d %H-%M-%S'))
    d, n = top / _name(name, 'Claude save'), 2
    while d.exists():
        d, n = top / ('%s (%d)' % (_name(name, 'Claude save'), n)), n + 1
    d.mkdir(parents=True)
    if (src.parent / 'sce_sys').is_dir():
        shutil.copytree(src.parent / 'sce_sys', d / 'sce_sys')
    out = d / src.name
    out.write_bytes(bytes(data))
    return out

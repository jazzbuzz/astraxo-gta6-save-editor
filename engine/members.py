"""New members (0.6.3, owner copy only). The owner, 2026-12-05: "make me on my tool notification when someone joined,
like it pops up like ring or something? So I know people are joining, and the count was joining every day."

Every minute while the editor is open it asks the Astra XO server who made an account lately (GET
/api/community/members: admins only, with the Community pass, server/deploy_members) and keeps:
  - the count per day for the last 7 days (this PC's days), today's count and the total number of accounts,
  - the newest accounts (name and when),
  - which accounts are new since the owner last opened the list (members_seen.json: the highest account id seen).
The page rings and shows a popup for new ones. The very first time, the accounts already there count as seen, so it
does not ring for every old account. Only names and times are read; nothing is ever written to the server.
"""
import datetime, json, threading, time

EVERY = 60            # seconds between asks
EVERY_FAIL = 300      # after a failed ask (server without the list yet, offline, editor not opened from Astra XO)
DAYS = 7
LATEST = 8
NEW_MAX = 20

_S = {'on': False, 'members': [], 'total': 0, 'at': 0, 'err': '', 'seen': None}
_LOCK = threading.Lock()
_CFG = {'fetch': None, 'file': None, 'thread': None}


def _day_start(t, back=0):
    """Unix time of this PC's midnight, `back` days before the day of t."""
    d = datetime.datetime.fromtimestamp(t).date() - datetime.timedelta(days=back)
    return datetime.datetime.combine(d, datetime.time()).timestamp()


def _load_seen():
    try:
        v = json.loads(_CFG['file'].read_text('utf-8')).get('id')
        return v if type(v) is int and v >= 0 else None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def _save_seen(i):
    try:
        _CFG['file'].parent.mkdir(parents=True, exist_ok=True)
        _CFG['file'].write_text(json.dumps({'id': int(i)}), 'utf-8')
    except (OSError, AttributeError):
        pass


def _clean(j):
    out = []
    for m in (j.get('members') if isinstance(j, dict) and isinstance(j.get('members'), list) else [])[:500]:
        if isinstance(m, dict) and type(m.get('id')) is int and type(m.get('at')) is int:
            out.append({'id': m['id'], 'name': str(m.get('name') or '?')[:40], 'at': m['at']})
    out.sort(key=lambda m: (m['at'], m['id']), reverse=True)
    return out


def setup(fetch, seen_file):
    """fetch(since) -> the server's answer (dict); seen_file: where the highest seen account id is kept."""
    with _LOCK:
        _CFG.update(fetch=fetch, file=seen_file)
        _S.update(on=False, members=[], total=0, at=0, err='', seen=_load_seen())


def poll_once(now=None):
    """One ask. True if it worked."""
    now = time.time() if now is None else now
    try:
        j = _CFG['fetch'](int(_day_start(now, DAYS - 1)))
        if not isinstance(j, dict) or j.get('ok') is not True:
            raise ValueError('bad answer')
    except Exception as e:                               # noqa: BLE001 - any failure: try again later, the page shows nothing
        with _LOCK:
            _S['err'] = str(getattr(e, 'code', '') or type(e).__name__)[:60]
        return False
    ms = _clean(j)
    with _LOCK:
        _S.update(on=True, members=ms, total=int(j.get('total') or 0) if type(j.get('total')) is int else len(ms), at=now, err='')
        if _S['seen'] is None:                           # the very first time: what is there now counts as seen
            _S['seen'] = max((m['id'] for m in ms), default=0)
            _save_seen(_S['seen'])
    return True


def _loop():
    while True:
        ok = poll_once()
        time.sleep(EVERY if ok else EVERY_FAIL)


def start(fetch, seen_file):
    """Once per engine: set up, then ask every minute in the background."""
    setup(fetch, seen_file)
    if _CFG['thread'] is None:
        _CFG['thread'] = threading.Thread(target=_loop, name='members', daemon=True)
        _CFG['thread'].start()


def view(now=None):
    """For the page: None until the first ask worked."""
    now = time.time() if now is None else now
    with _LOCK:
        if not _S['on']:
            return None
        ms, seen = list(_S['members']), _S['seen'] or 0
        total, at = _S['total'], _S['at']
    days = []
    for back in range(DAYS - 1, -1, -1):
        a, b = _day_start(now, back), (_day_start(now, back - 1) if back else float('inf'))
        days.append({'d': datetime.datetime.fromtimestamp(a).strftime('%Y-%m-%d'), 'n': sum(1 for m in ms if a <= m['at'] < b)})
    new = sorted((m for m in ms if m['id'] > seen), key=lambda m: m['id'])
    return {'on': True, 'today': days[-1]['n'], 'days': days, 'total': total, 'latest': ms[:LATEST],
            'new': new[-NEW_MAX:], 'newCount': len(new), 'newTop': new[-1]['id'] if new else seen, 'at': int(at)}


def mark_seen(top):
    """The owner opened the list (or pressed Seen): every account up to id `top` counts as seen."""
    if type(top) is not int or top < 0:
        return False
    with _LOCK:
        top = min(top, max((m['id'] for m in _S['members']), default=_S['seen'] or 0))   # never past the newest known
        if _S['seen'] is not None and top <= _S['seen']:
            return True
        _S['seen'] = top
        _save_seen(top)
    return True

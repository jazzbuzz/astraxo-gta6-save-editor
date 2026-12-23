# Started from gta6-save-editor by CoreyLyu76 (https://github.com/CoreyLyu76/gta6-save-editor), GPL-3.0; changed and extended by Astra XO since November 2026.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""下载子进程：连上 PS5，只下载指定游戏的存档，然后断开。stdout 每行一个 JSON 事件（poc 自己的日志行原样混在里面）。

Only one PSN account is downloaded: `owner` if the app asks for one, otherwise the account that saved a GTA game
most recently (the one the player is on). Every account's GTA entries are still reported, so the app can list them.

With `ask`, when more than one account has GTA saves, the `entries` event carries `choose: true` and the program waits
for the app's answer on stdin, one JSON line {"owner": "<user id>"}, while the PS5 stays on "Preparing to transfer"
(the "Choose a console user" step). If stdin closes without an answer, the default (`default` in the event) is used.
"""
import sys, json, sqlite3
from contextlib import closing
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass
from poc import dt_backend as B
from poc.dt_layout import metadata_file

opts = json.loads(sys.argv[1]); titles = set(opts.pop('titles')); owner = str(opts.pop('owner', None) or '').lower()
ask = bool(opts.pop('ask', False))
known = opts.pop('known', None)           # account ids this app saw on this PS5 before (None: first time)
known = None if known is None else {str(k).lower() for k in known}
state = {'ids': None, 'saves': [], 'asked': False, 'wait': False}
REAL_STDIN = sys.stdin


def newest_owner(saves):
    """Owner of the most recently saved GTA entry, from the console's metadata (downloaded before the entry list)."""
    try:
        with closing(sqlite3.connect(str(metadata_file(opts['output'])))) as db:
            when = {('%08x' % u, t): m or 0 for u, t, m in db.execute(
                'SELECT user_id, title_id, last_modified_time FROM users_savedata_tbl')}
    except Exception:
        return ''
    key = lambda e: when.get((e['owner'].lower(), e['title']), 0)
    best = max(saves, key=key, default=None)
    return best['owner'].lower() if best and key(best) else ''


def ids_for(pick, saves):
    chosen = [e for e in saves if pick and e['owner'].lower() == pick] or saves     # no match: everything, as before
    return [e['id'] for e in chosen]


def emit(kind, **v):
    if kind == 'entries':
        saves = [e for e in v['entries'] if e.get('kind') == 'save' and e['title'] in titles]
        pick = owner or newest_owner(saves)
        state['saves'] = saves
        if state['ids'] is None:        # the list is reported again after the download; keep the first choice
            state['ids'] = ids_for(pick, saves)
        users = v.get('users') or []
        owners = {e['owner'].lower() for e in saves}
        fresh = set() if known is None else {str(u.get('id', '')).lower() for u in users} - known   # new on this PS5
        if not owner and fresh & owners:        # a new account with a GTA VI save is the customer you just signed in
            pick = newest_owner([e for e in saves if e['owner'].lower() in fresh]) or pick
            if state['ids'] is None or not state['asked']:
                state['ids'] = ids_for(pick, saves)
        # every other account on the PS5 (a new customer who has not saved GTA VI yet): listed, not pickable
        others = [{'id': u['id'], 'name': u['name'], 'new': str(u['id']).lower() in fresh}
                  for u in users if str(u.get('id', '')).lower() not in owners]
        v = {'entries': saves, 'users': users, 'selected': state['ids'], 'default': pick, 'others': others, 'fresh': sorted(fresh)}
        if ask and not state['asked'] and saves and (len(owners) > 1 or others):
            v['choose'] = True; state['asked'] = state['wait'] = True
    print(json.dumps({'type': kind, **v}, ensure_ascii=False), flush=True)


B.emit = emit


def answer():
    """Block until the app says which account to download (stdin closing means: keep the default)."""
    for line in REAL_STDIN:
        try:
            pick = str(json.loads(line).get('owner') or '').lower()
        except (ValueError, AttributeError):
            continue
        if pick:
            state['ids'] = ids_for(pick, state['saves'])
        return


class Stdin:
    def __init__(self): self.step = 0
    def __iter__(self): return self
    def __next__(self):
        self.step += 1
        if self.step == 1 and state['ids']:
            if state['wait']:
                state['wait'] = False
                answer()
            return json.dumps({'entryIds': state['ids']}) + '\n'
        if self.step <= 2:
            if not state['ids']:
                emit('nosave')
            self.step = 2
            return json.dumps({'action': 'finish'}) + '\n'
        raise StopIteration


sys.stdin = Stdin()
try:
    B.download(opts)
except Exception as exc:
    emit('error', message='%s: %s' % (type(exc).__name__, exc))
    raise SystemExit(1)

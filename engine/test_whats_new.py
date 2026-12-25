# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""What's new popup: a new install sees nothing, an older install sees this version once, closing it hides it, and the
next version shows only its own notes."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import app
ok = bad = 0
def check(c, m):
    global ok, bad
    ok += bool(c); bad += not c; print(('PASS ' if c else 'FAIL ') + m)
def fresh(files=()):
    d = Path(tempfile.mkdtemp())
    for f in files: (d / f).write_text('{}', 'utf-8')
    app.DATA, app.WHATS_NEW_FILE = d, d / 'whats_new_seen.json'
    return d
check(app.VERSION in app.WHATS_NEW, 'this version has notes (every update gets notes)')
check(all(1 <= len(v) <= 6 and all(t in ('New', 'Fixed', 'Improved') and 10 < len(x) < 140 for t, x in v)
          for v in app.WHATS_NEW.values()), 'notes are short: 1-6 lines, tag New/Fixed/Improved, under 140 chars')
d = fresh(); d.rmdir()
app._whats_new_start(); check(app.whats_new() is None, 'new install: no popup')
fresh(['app.json']); app._whats_new_start(); w = app.whats_new()
check(w and [n['v'] for n in w['notes']] == [app.VERSION], 'older install: this version only')
app.news_mark('whatsnew'); check(app.whats_new() is None, 'closed: gone')
d = fresh(); (d / 'whats_new_seen.json').write_text(json.dumps({'v': '0.4.1'}), 'utf-8')
w = app.whats_new(); vs = [n['v'] for n in w['notes']]
check(vs[0] == app.VERSION and '0.4.1' not in vs and len(vs) <= 3, 'from 0.4.1: newer notes only, newest first, max 3')
# 2026-12-22 (the owner): the credits stand on GitHub, never in the notes the tool shows; the source keeps them
import re
shown = [i['text'] for n in app.whats_new()['notes'] for i in n['items']]
check(shown and not [x for x in shown if re.search(r'Credit|NotHGM|\bMic\b|(?i:xeno)', x)] and all(x.rstrip()[-1] in '.!?)' for x in shown), 'the notes name nobody and still end as sentences')
real, app.WHATS_NEW[app.VERSION] = app.WHATS_NEW[app.VERSION], [('New', 'A new thing for the test. Credit: Somebody (their.site).'), ('Fixed', 'No credit at the end of this one.')]
check([i['text'] for i in app.whats_new()['notes'][0]['items']] == ['A new thing for the test.', 'No credit at the end of this one.'], 'a closing credit is left out, the rest stays as it is')
app.WHATS_NEW[app.VERSION] = real
# 2026-12-23 APPTEXT (first-time users): the notes of this version in the other nine languages, line for line, shown by the page
LANGS9 = ['zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru']
fresh(['app.json']); app._whats_new_start(); w = app.whats_new()
items = w['notes'][0]['items'] if w else []
check(items and all(sorted(i['texts']) == sorted(LANGS9) and all(10 < len(x) < 160 and x.rstrip()[-1] in '.!?。！？)' for x in i['texts'].values()) for i in items),
      'this version: every note in nine more languages, short, ending as a sentence')
check(not [x for i in items for x in i['texts'].values() if re.search(r'Credit|NotHGM|\bMic\b|(?i:xeno)|Look builder', x)] and not [i for i in items if 'Look builder' in i['text']],
      'the notes name nobody and no old tab name (Look builder is the Character Studio now)')
# 2026-12-24 (the owner: "in big letters, like also highlighted"): the note over the list of a version, in ten languages, short; it names nobody either
big = {v: b for v, b in app.WHATS_NEW_BIG.items()}
check(all(v in app.WHATS_NEW and sorted(b) == sorted(LANGS9 + ['en']) and all(len(x) == 2 and 10 < len(x[0]) < 60 and 30 < len(x[1]) < 230 and x[1].rstrip()[-1] in '.!?。！？' for x in b.values())
          and not [x for y in b.values() for x in y if re.search(r'Credit|NotHGM|\bMic\b|(?i:xeno)', x)] for v, b in big.items()), 'the big note of a version: ten languages, a headline and one or two sentences, nobody named')
fresh(['app.json']); app._whats_new_start(); w = app.whats_new()
check(bool(w) and w['notes'][0].get('big') == app.WHATS_NEW_BIG.get(app.VERSION), 'the popup gets it with the notes of its version')
print(f'{ok} passed, {bad} failed'); sys.exit(1 if bad else 0)

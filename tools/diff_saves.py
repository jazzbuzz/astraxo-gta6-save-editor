# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Diff two decrypted saves: list every JSON leaf path that changed, was added or removed, per section."""
import sys, json
sys.path.insert(0, sys.argv[3]); import money
def load(p):
    ents, secs, *_ = money._load(open(p,'rb').read())
    return {'%08x'%e[0]: json.loads(s) for e,s in zip(ents,secs)}
def walk(a, b, path, out):
    if type(a) != type(b):
        out.append(('chg', path, a, b)); return
    if isinstance(a, dict):
        for k in a.keys() | b.keys():
            if k not in b: out.append(('del', path+'/'+k, a[k], None))
            elif k not in a: out.append(('add', path+'/'+k, None, b[k]))
            else: walk(a[k], b[k], path+'/'+k, out)
    elif isinstance(a, list):
        if len(a) != len(b): out.append(('len', path, len(a), len(b)))
        for i in range(min(len(a), len(b))): walk(a[i], b[i], '%s[%d]'%(path,i), out)
    elif a != b: out.append(('chg', path, a, b))
A, B = load(sys.argv[1]), load(sys.argv[2])
for k in sorted(A.keys() | B.keys()):
    if k not in A or k not in B: print('SECTION only in', 'B' if k in B else 'A', k); continue
    out=[]; walk(A[k], B[k], '', out)
    if out:
        print('== %s: %d changes' % (k, len(out)))
        for o in out[:int(sys.argv[4]) if len(sys.argv)>4 else 15]: print('  ', o[0], o[1][-90:], str(o[2])[:60], '->', str(o[3])[:60])

# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""rep() on a file keeping its line endings: old/new are written with \n and turned into the file's own."""
class Patch:
    def __init__(self, path):
        self.path = path
        self.s = open(path, encoding='utf-8', newline='').read()
        self.nl = '\r\n' if self.s.count('\r\n') * 2 > self.s.count('\n') else '\n'
    def rep(self, old, new, count=1):
        if self.nl == '\r\n':
            old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        n = self.s.count(old)
        assert n == count, (n, old[:80])
        self.s = self.s.replace(old, new)
    def save(self):
        open(self.path, 'w', encoding='utf-8', newline='').write(self.s)

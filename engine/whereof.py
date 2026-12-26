# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""An error nobody expected, with the place it happened (2026-12-25). A user on 2.5.0: "The clothes of Lucia could not be read ...
IndexError('list index out of range')", after every new download too. On 644 saves of this PC nobody could find where: the words alone say
nothing. say(e) adds the last places of the program it came through, the last one first; only file names, line numbers and names of functions,
never a path or anything of the save."""
import os
import traceback


def say(e):
    """"IndexError('list index out of range') [outfit_builder.py:515 colour < outfit_builder.py:561 build]", at most 290 characters."""
    words, home = repr(e), os.path.expanduser('~')
    for x in (home.replace('\\', '\\\\'), home):          # (people post this text: never the name of their Windows account)
        words = words.replace(x, '~') if len(x) > 3 else words
    try:
        way = ['%s:%d %s' % (os.path.basename(x.filename), x.lineno or 0, x.name) for x in traceback.extract_tb(e.__traceback__)][::-1]
    except Exception:                    # noqa: BLE001 - the words alone, then
        way = []
    return '%s [%s]' % (words[:120], ' < '.join(way[:4])[:165]) if way else words[:290]


def each(missed, what, f, other=None):
    """f()'s answer. An error nobody expected leaves this one thing out: `other` instead, and [what, say(e)] at the end of the list `missed`
    (a refusal with words of its own goes through)."""
    try:
        return f()
    except Exception as e:               # noqa: BLE001
        from sgx import savedit
        import money
        if isinstance(e, (savedit.SaveError, money.SaveError)):
            raise
        missed.append([what, say(e)])
        return other

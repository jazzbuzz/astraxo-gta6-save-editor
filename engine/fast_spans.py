# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""2026-12-23 A faster Prepare (the owner: "it's taking time when I press preparing ... they spam it"): where each value of the save's
text ends is looked up once, not again and again.

Save Garage's two scanners (engine/sgx/featurelib.py value_end, engine/sgx/jsonedit.py skip; by NotHGM, GPL-3.0; not changed) answer "where
does the value that starts at i end?" by reading it to its end. One Prepare asks that tens of thousands of times, most of them inside values
that were read a moment before: 1.1 of 1.8 seconds on one save, 6.5 of 7.2 on another. Here the same reading, once, notes the end of every
{ } and [ ] it passes; the next question about one of those is answered from the notes. Same text, same places, same errors: anything
unusual (a small text, a bytearray, a place that is no { or [, a damaged text) goes to Save Garage's own functions.

The notes belong to one text (a bytes object can't change; an equal one has the same notes); those of the last KEEP texts stay.
install() puts both in their modules' places, which their own members(), elements(), walk(), find(), get() ... use too."""
import json

from sgx import featurelib, jsonedit

KEEP = 6                                 # texts whose notes stay: a Prepare goes from one version of a section to the next
SMALL = 8192                             # shorter texts are read as before: they are quick, and would push the long ones' notes out
READ, SKIP = featurelib.value_end, jsonedit.skip         # Save Garage's own
_TOKENS = featurelib._STRUCTURAL.finditer                # its pattern: a whole string, a lone quote, or a bracket
_notes = ()                              # value_end: ((text, {start: end}), ...), the newest first; only ever replaced as a whole (threads)
_whole = ()                              # skip: ((text, {start: end} of every { and [ of the document, or None when it is not sound JSON), ...)


def _read(t, i, ends):
    """The end of the { or [ at i, every { and [ in it noted in ends; None when it never ends."""
    began = []
    for m in _TOKENS(t, i):
        j = m.start()
        c = t[j]
        if c == 0x22:                    # a string: passed over as a whole; a quote whose string never ends stops it
            if m.end() - j < 2:
                return None
        elif c == 0x7b or c == 0x5b:
            began.append(j)
        else:
            ends[began.pop()] = j + 1
            if not began:
                return j + 1
    return None


def _same(t, notes, none):
    """The notes of an equal text (2026-12-27: every step of a Prepare cuts the same sections out of the save again: a new object with the
    same bytes had to be read once more), else none."""
    n = len(t)
    return next((ends for text, ends in notes if len(text) == n and text == t), none)


def value_end(t, i):
    """featurelib.value_end(t, i): index just past the JSON value starting at i."""
    global _notes
    if type(t) is not bytes or len(t) < SMALL or t[i] not in b'{[':
        return READ(t, i)
    for text, ends in _notes:
        if text is t:
            break
    else:
        ends = _same(t, _notes, {})
        _notes = ((t, ends),) + _notes[:KEEP - 1]
    end = ends.get(i)
    if end is None:
        end = _read(t, i, ends)
    return READ(t, i) if end is None else end


def _no(word):
    raise ValueError(word)               # NaN and Infinity: Python reads them, jsonedit does not


_SOUND = json.JSONDecoder(strict=False, parse_constant=_no)


def _document(t):
    """{start: end} of every { and [ of the document t begins with; None when Python's own reader does not take it (jsonedit.skip then says
    what is wrong in its own words). Sound JSON is what both read alike: the same strings, numbers, words and white space."""
    first = jsonedit._ws(t, 0)
    if t[first:first + 1] not in (b'{', b'['):
        return None
    try:
        _SOUND.raw_decode(t.rstrip(b'\0').decode('utf-8'), first)
    except (ValueError, RecursionError):
        return None
    ends = {}
    return ends if _read(t, first, ends) is not None else None


def skip(txt, i):
    """jsonedit.skip(txt, i): index just after the JSON value that starts at i (leading white space allowed)."""
    global _whole
    if type(txt) is bytes and len(txt) >= SMALL:
        for text, ends in _whole:
            if text is txt:
                break
        else:
            ends = _same(txt, _whole, False)
            ends = _document(txt) if ends is False else ends
            _whole = ((txt, ends),) + _whole[:KEEP - 1]
        if ends is not None:
            end = ends.get(i)
            if end is None and txt[i:i + 1] in (b' ', b'\t', b'\r', b'\n'):
                end = ends.get(jsonedit._ws(txt, i))
            if end is not None:
                return end
    return SKIP(txt, i)


def install():
    featurelib.value_end, jsonedit.skip = value_end, skip

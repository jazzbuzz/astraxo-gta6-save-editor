# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
# Astra XO by JazzBuzz, GPL-3.0
"""Is the NPC of a Character Swap card proven? (C4, helper PROOF, 2026-12-22.) The verdicts are data (look_proof_data.py); this
reads them for characters_looks() (each row gets 'sure'), the 3D faces (stage3d.py) and the photo detector.

  'game'  a real game picture shows the same person as the code: the owner's PS5 photo of that very code, or a picture from a
          game site that finds the code's 3D face (the face finder's first hit, or looked at side by side) where the code's game
          model has only this one face
  'code'  no game picture yet, but the 3D face is the code's: the code's game model has only this one face
  ''      not proven (see HOW: more than one face in the model, no 3D face, ...)"""
import look_proof_data as D

PROOF, HOW, BAD_PICS, UNSURE_PICS, NO_3D, NO_FACE_PIC = D.PROOF, D.HOW, D.BAD_PICS, D.UNSURE_PICS, D.NO_3D, D.NO_FACE_PIC
VERDICTS = ('game', 'code', '')
# the first word of HOW, in plain words (for tests, the report and the photo detector; not shown to users)
WHY = {
    'ps5': "the owner's PS5 photo of this very code",
    'detector': "a real game picture finds this code's 3D face first; its game model has only this face",
    'eye': "a real game picture and this code's 3D face, looked at side by side; its game model has only this face",
    'twin': 'the same head (drawing and face textures) and eyes as the checked look named after the colon',
    'model': "the 3D face of the code's own game model, which has only this one face (our tables and XENO's list agree)",
    'faces': "the code's game model has more than one face (or one we can't read): not told which one the 3D face shows",
    'no3d': 'no 3D face of this code to compare',
    'other3d': "the 3D face is of another game model",
    'not3d': 'its 3D model shows another head than the code writes',
    'blank': 'its 3D face picture shows no face',
}
HIDDEN_FACES = frozenset(NO_FACE_PIC.values())        # 3D face pictures (by hash) no page may show


def verdict(who, look):
    """'game', 'code' or '' (also for a look this table does not know)."""
    return PROOF.get((who, look), '')


def how(who, look):
    """The proof in plain words, '' for a look this table does not know."""
    h = HOW.get((who, look), '')
    w, _, more = h.partition('+')
    base, _, of = w.partition(':')
    text = WHY.get(base, '') + (' (%s)' % of if of else '')
    if 'unclear' in more:
        text += '; its story picture is too unclear to tell'
    if 'wrongpic' in more:
        text += '; its story picture showed somebody else'
    return text


def extra(who, look, sg=None):
    """What characters_looks() adds to a row: {'sure': verdict} and, where the 3D figures know the look by another id (Save Garage's
    preset id), 'face3d': that id, so the card finds its 3D face."""
    out = {'sure': verdict(who, look)}
    if sg and sg != look and look not in NO_3D:
        out['face3d'] = sg
    return out


def pic_ok(look):
    """False for a story picture that must not be on a card (it shows somebody else, or the face can't be told)."""
    return look not in BAD_PICS and look not in UNSURE_PICS

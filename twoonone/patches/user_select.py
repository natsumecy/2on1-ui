"""User select (playerSelect Psl.szs, from the stock layouts) in the successor's style.

A bottom sheet with rounded top corners (its bottom corners pushed off screen), round avatars
with a round cursor ring, the name under the ring with no card or name plate, and a round "+"
button aligned with the avatars.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

CIRCLE = 1000.0
SHEET_RADIUS, SHEET_EXT = 28.0, 40.0
AVATAR = 124.0       # avatar circle
AVATAR_Y = 30.0      # avatar centre (card 140 x 188, centre 0)
RING = 130.0         # focus pane (the cursor ring draws ~5 px outside it)
NAME_Y = -66.0

_circle = usd.round_radius(CIRCLE)


def sheet(lyt):
    """P_Bg taller by SHEET_EXT and moved down by it, rounded; the "+" button part's per-pane
    radius overrides (inside the prt1) set to a circle."""
    parts = flyt.parts(lyt)
    p = flyt.pane(parts, 'P_Bg', ('pic1',))
    assert p[1] == 0x08                                     # bottom-anchored
    w, h = flyt.size(p)
    x, y, z = flyt.translate(p)
    flyt.set_size(p, w, h + SHEET_EXT)
    flyt.set_translate(p, x, y - SHEET_EXT, z)
    out = usd.edit_layout(flyt.rebuild(lyt, parts), {'P_Bg': usd.round_radius(SHEET_RADIUS)})

    parts = flyt.parts(out)
    q = next((p for t, p in parts if t == 'prt1' and flyt.pane_name(p) == 'L_BtnAdd'), None)
    if q is None:
        return out
    n = 0
    o = q.find(b'usd1')
    while o >= 0:
        body = bytes(q[o + 8:o + unpack_from('<I', q, o + 4)[0]])
        for i, (name, _, _) in enumerate(usd.parse(body)):
            if name == 'S_RoundRadius':
                e = 4 + 12 * i
                pack_into('<f', q, o + 8 + e + unpack_from('<I', body, e + 4)[0], CIRCLE)
                n += 1
        o = q.find(b'usd1', o + 4)
    assert n >= 4, n
    return flyt.rebuild(out, parts)


def sheet_anim(anim):
    """The sheet's slide-in (Skip) animation follows the taller sheet."""
    return flan.add_to_curve(anim, 'P_Bg', b'FLPA', flan.H, SHEET_EXT)


def card(lyt):
    """BtnCardPlayer: card base and name plate hidden, avatar / mask / touch areas a circle at
    AVATAR_Y, the focus ring around it, the name below."""
    parts = flyt.parts(lyt)

    def pane(name):
        return flyt.pane(parts, name, ('pic1', 'pan1', 'txt1'))

    for name in ('P_BtnCardBase', 'P_BgName'):
        pane(name)[0] &= ~1
    top = AVATAR_Y + AVATAR / 2
    p = pane('P_PlayerImage')
    assert p[1] == 0x44                                     # top-anchored in a 188-tall box
    flyt.set_translate(p, 0, -(94 - top), 0)
    flyt.set_size(p, AVATAR, AVATAR)
    p = pane('P_Mask')
    assert p[1] == 0x44
    flyt.set_size(p, AVATAR, AVATAR)
    flyt.set_translate(p, 0, top - 10, 0)                  # parent N_InvalidAdditional top = +10
    for name in ('P_BtnDecideKey', 'P_BtnTouch'):
        p = pane(name)
        flyt.set_translate(p, 0, AVATAR_Y, 0)
        flyt.set_size(p, AVATAR, AVATAR)
    p = pane('N_BtnFocusKey')
    flyt.set_translate(p, 0, AVATAR_Y, 0)
    flyt.set_size(p, RING, RING)
    flyt.set_size(pane('P_InnerCursor'), RING, RING)
    for name in ('T_PlayerName', 'N_PlayerNameScroll'):
        p = pane(name)
        x, _, z = flyt.translate(p)
        flyt.set_translate(p, x, NAME_Y, z)
    return usd.edit_layout(flyt.rebuild(lyt, parts), {n: _circle for n in (
        'P_PlayerImage', 'P_Mask', 'P_BtnDecideKey', 'P_BtnTouch', 'N_BtnFocusKey', 'P_InnerCursor')})


def plus_align(lyt):
    """The "+" button at the avatars' height."""
    parts = flyt.parts(lyt)
    p = flyt.pane(parts, 'L_BtnAdd', ('prt1',))
    x, y, z = flyt.translate(p)
    assert y == 0
    flyt.set_translate(p, x, AVATAR_Y, z)
    return flyt.rebuild(lyt, parts)

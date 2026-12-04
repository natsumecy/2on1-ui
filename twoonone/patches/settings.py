"""System Settings / data management (Set.szs, DataErase.szs) base rules.

User card (SetBtnCardPlayer, SetBtnCardPlayerOrder): rounded card (radius 12 on the base, name
plate, press highlights and inner cursor). The first rounded-avatar version faked the avatar's
round top corners with 1 px strips in the background colour (P_AvTop*, 11 per side) and closed
the gap between the avatar and the rounded name plate with a square seam strip (P_NameSeam);
the later round avatar (v200) hides those strips again.

Capacity meter (MeterDataMngSide): 20 px tall, rounded (radius 10) with a 2 px light-grey
border; the fixed track ends are masked round with 1 px strips (P_Inset*, 10 per side) in the
background colour (v127 binds them to the theme background).
"""
from math import sqrt
from struct import pack_into, unpack_from

from ..formats import flyt, usd

CARD_RADIUS = 12.0
TRIM_RGB = bytes.fromhex('1c1c1cff')          # dark background (the strips' material colour)


def _round(r):
    return usd.round_radius(r)


def user_card(lyt):
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_PlayerImage')
    avatar = parts[i][1]
    flyt.set_uvs(avatar, 0, 0, 1, 0, 0, 1, 1, 1)
    names = [n for n, _ in flyt.materials(parts)]
    mat = flyt.material_entry(parts, unpack_from('<H', avatar, flyt.MATERIAL)[0])
    mat[:28] = b'P_AvatarTopTrim'.ljust(28, b'\0')
    mat[36:46] = TRIM_RGB * 2 + b'\x02\x00'
    slot = flyt.add_material(parts, mat)
    assert slot == len(names)
    trims = []
    for sign, side in ((-1, 'L'), (1, 'R')):
        for row in range(11):
            width = 12.0 - sqrt(144.0 - (11.5 - row) ** 2)
            t = bytearray(avatar)
            t[:4] = bytes.fromhex('0144ff00')
            flyt.set_name(t, 'P_AvTop%s%02d' % (side, row))
            pack_into('<2f', t, flyt.TRANSLATE, sign * (85.0 - width / 2), -float(row))
            flyt.set_size(t, width, 1.0)
            pack_into('<H', t, flyt.MATERIAL, slot)
            trims.append(('pic1', t))
    parts[i + 1:i + 1] = trims                              # after the avatar (its usd1 is added below)

    j = flyt.find(parts, 'pic1', 'P_BgName')
    seam = bytearray(parts[j][1])
    seam[0] = 0x01
    flyt.set_name(seam, 'P_NameSeam')
    flyt.set_translate(seam, 0.0, 38.0, 0.0)
    flyt.set_size(seam, 170.0, 12.0)
    seam_usd = bytearray(parts[j + 1][1])
    k = flyt.find(parts, 'txt1', 'T_PlayerName')
    k += 2 if parts[k + 1][0] == 'usd1' else 1
    assert parts[k][0] == 'pae1'                            # end of the name plate's children
    parts[k + 1:k + 1] = [('pic1', seam), ('usd1', seam_usd)]
    out = flyt.rebuild(lyt, parts)
    edits = {n: _round(CARD_RADIUS) for n in ('P_BtnCardBase', 'P_BgName', 'P_BtnDecideKey', 'P_BtnTouch', 'P_InnerCursor')}
    edits.update({'P_PlayerImage': _round(0.0), 'P_NameSeam': _round(0.0)})
    return usd.edit_layout(out, edits, paired=True)


METER_H, METER_RADIUS = 20.0, 10.0
METER_BORDER, METER_BORDER_GREY = 2.0, 0.86
TRACK_HALF = 160.0                 # the fixed track ends (P_MeterEdge*) are at +-160
END_R, END_PAD = 5.0, 2.0          # rounded end radius; each strip also covers 2 px of the border


def meter(lyt):
    parts = flyt.parts(lyt)
    base = flyt.pane(parts, 'P_MeterBase', ('pic1',))
    w, _ = flyt.size(base)
    flyt.set_size(base, w, METER_H)
    i = flyt.find(parts, 'pic1', 'P_MeterEdgeF')
    edge = parts[i][1]
    mat = flyt.material_entry(parts, unpack_from('<H', edge, flyt.MATERIAL)[0])
    mat[:28] = b'P_CapacityInset'.ljust(28, b'\0')
    assert unpack_from('<H', mat, 44)[0] == 3              # White1x1^r
    mat[36:44] = TRIM_RGB * 2
    slot = flyt.add_material(parts, mat)
    strips = []
    for sign, side in ((-1, 'L'), (1, 'R')):
        for row in range(10):
            y = row - 4.5
            width = END_PAD + END_R - sqrt(END_R * END_R - y * y)
            s = bytearray(edge)
            s[:4] = bytes.fromhex('0100ff00')
            flyt.set_name(s, 'P_Inset%s%02d' % (side, row))
            pack_into('<2f', s, flyt.TRANSLATE, sign * (TRACK_HALF - width / 2), y)
            flyt.set_size(s, width, 1.0)
            pack_into('<H', s, flyt.MATERIAL, slot)
            strips.append(('pic1', s))
    assert parts[i + 1][0] == 'usd1' and parts[i + 2][0] == 'pae1'
    parts[i + 2:i + 2] = strips

    def shell(e):
        e = usd.setkey(e, 'S_RoundRadius', usd.FLOAT, [METER_RADIUS])
        e = usd.setkey(e, 'S_BorderSize', usd.FLOAT, [METER_BORDER])
        return usd.setkey(e, 'S_BorderColor0', usd.FLOAT, [METER_BORDER_GREY] * 3 + [1.0])
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_MeterBase': shell})


# ---- accent baked into borders (the early prototype; still in the output) ----------------------

NS1_CYAN = [28 / 255, 210 / 255, 249 / 255, 1.0]
BAKED_BORDERS = {  # archive: {layout: [panes]}
    '0100000000001000/romfs/lyt/Set.szs': {
        'blyt/IllustMigUser.bflyt': ['P_MypEmp'],
        'blyt/SetCntControllerStickCheck.bflyt': ['P_LineRoundActive'],
        'blyt/SetCntControllerStickCorrect.bflyt': ['P_LineRoundActive_%02d' % i for i in range(5)],
    },
    '0100000000001000/romfs/lyt/common.szs': {
        'blyt/BtnCenterPlateHelp.bflyt': ['P_00'],
        'blyt/VgcMessageBalloon.bflyt': ['P_BalloonBase'],
        'blyt/VgcPairing.bflyt': ['P_PairingAreaLine'],
    },
}


def _baked_border(e):
    e = usd.setkey(e, 'S_BorderColorSelect0', usd.INT, [0])
    return usd.setkey(e, 'S_BorderColor0', usd.FLOAT, list(NS1_CYAN))


def baked_borders(rel, files):
    for k, panes in BAKED_BORDERS.get(rel, {}).items():
        files[k] = usd.edit_layout(files[k], {p: _baked_border for p in panes})


# ---- controller applet: find button, island cursor; footer line --------------------------------

OLD_GRADIENT = bytes.fromhex('0066ffff8877ffffeeffffffff8ac6ff')   # TL TR BL BR, the first gradient cursor
NS1_CYAN_RGBA = bytes([28, 210, 249, 255])


def find_button(lyt):
    """CtrlBtnFind: press highlights in a fixed NS1 cyan, inner cursor in the first gradient."""
    parts = flyt.parts(lyt)
    mats = dict(flyt.materials(parts))
    m = next(p for t, p in parts if t == 'mat1')
    for name in ('P_BtnDecideKey', 'P_BtnTouch'):
        m[mats[name] + 40:mats[name] + 44] = NS1_CYAN_RGBA
    o = mats['P_InnerCursor']
    m[o + 36:o + 40] = b'\xff\xff\xff\x00'
    cur = flyt.pane(parts, 'P_InnerCursor', ('pic1',))
    cur[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = OLD_GRADIENT
    out = flyt.rebuild(lyt, parts)
    unbind = lambda e: usd.setkey(e, 'C_W', usd.INT, [0, 0, 0, 0])

    def cursor(e):
        e = unbind(e)
        e = usd.setkey(e, 'S_BorderColorSelect0', usd.INT, [0])
        return usd.setkey(e, 'S_BorderColor0', usd.FLOAT, [0.0, 0.0, 0.0, 0.0])
    return usd.edit_layout(out, {'P_BtnDecideKey': unbind, 'P_BtnTouch': unbind, 'P_InnerCursor': cursor})


def island_cursor(lyt):
    """BtnIslandNml: no border colour on the inner cursor."""
    return usd.edit_layout(lyt, {'P_InnerCursor': lambda e: usd.setkey(e, 'S_BorderColor0', usd.FLOAT, [0.0] * 4)})


def footer_line(lyt):
    """LineFooter: the footer's top line hidden."""
    parts = flyt.parts(lyt)
    flyt.pane(parts, 'P_Line', ('pic1',))[0] &= ~1
    return flyt.rebuild(lyt, parts)


# ---- the successor's proportions (v222, gap fixed in v223) ---------------------------------------
# From the successor's LCmnMeterDataMngSide and a successor screenshot (docs/NS2-LAYOUT.md): a 3 px
# border, a 2 px dark gap, then the 12 px visible fill - in NS1 units border 2, gap ~1.3, fill 8,
# ends fully round. Ours keeps its 10 px track with a 1 px gap: 2 + 1 + 10 + 1 + 2 = 16 high, and
# the track's round ends become concentric with the frame's inner edge (radius 6 around x +-155):
# the end masks cut a radius-5 end around +-155 instead of +-153, so the gap is 1 px all round.
# (v222 used 14: no gap, and the masks showed as light crescents inside the border.)
NS2_FRAME_H = 16.0
NS2_END_PAD = 0.0                  # was END_PAD 2: the round end's centre 2 px further in
RIM = 'P_MeterRim'


def ns2_meter(lyt):
    """The frame 14 / 16 high with round ends, and a copy of it (P_MeterRim) drawn after the track
    and its end masks so the frame's border always sits on top. The copy shares the frame's
    material (its White1x1A0 texture keeps the fill transparent; the border's opacity follows the
    material white) and its user data (border colour = palette C_W 9 x S_BorderColor0).
    (v222 / v223 gave the rim its own material with white alpha 0: an invisible border.)"""
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_MeterBase')
    base = parts[i][1]
    w, _ = flyt.size(base)
    flyt.set_size(base, w, NS2_FRAME_H)
    assert parts[i + 1][0] == 'usd1'
    rim, rim_usd = bytearray(base), bytearray(parts[i + 1][1])
    flyt.set_name(rim, RIM)
    for t, p in parts:
        if t == 'pic1' and flyt.pane_name(p).startswith('P_Inset'):
            name = flyt.pane_name(p)
            sign, row = (-1 if name[7] == 'L' else 1), int(name[8:])
            y = row - 4.5
            width = NS2_END_PAD + END_R - sqrt(END_R * END_R - y * y)
            pack_into('<2f', p, flyt.TRANSLATE, sign * (TRACK_HALF - width / 2), y)
            flyt.set_size(p, width, 1.0)
    j = flyt.find(parts, 'pic1', 'P_InsetR09')
    parts[j + 1:j + 1] = [('pic1', rim), ('usd1', rim_usd)]
    radius = usd.round_radius(NS2_FRAME_H / 2)
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_MeterBase': radius, RIM: radius})


def ns2_meter_error(anim):
    """MeterDataMngSide_Error: the rim dims with the frame (copy of P_MeterBase's entry)."""
    from ..formats import flan
    pai, table, ents = flan.entries(anim)
    src = next(e for e in ents if flan.entry_name(e) == 'P_MeterBase')
    return flan.with_entries(anim, pai, table, ents + [RIM.encode().ljust(28, b'\0') + src[28:]])


# ---- smooth track ends (v224) -------------------------------------------------------------------
# The 1 px mask strips cut the track's round ends as a staircase (no anti-aliasing: the ends looked
# blurred). One shape pane replaces them: a rounded rect around the track whose border, drawn
# inside its edge in the page background (palette 5), covers exactly the track's corners outside a
# radius-5 round end (the border's inner edge is the 320 x 10 track with radius 5, concentric with
# the frame's inner edge). The border spills 2.2 px past the track onto the gap and the frame
# border, which the rim redraws on top. NS1 shape borders take their colour from the palette
# binding C_W times S_BorderColor0 and their opacity from the material white (v224 had the mask
# invisible), so the mask binds C_W to the page background with S_BorderColor0 = 1.
END_MASK = 'P_MeterEndMask'
END_MASK_BORDER = 2.2
TRACK_W, TRACK_H = 320.0, 10.0
PAGE_BG_PALETTE = 5


def ns2_meter_ends(lyt):
    parts = flyt.parts(lyt)
    for t, p in parts:
        if t == 'pic1' and flyt.pane_name(p).startswith('P_Inset'):
            p[0] &= ~1
    j = flyt.find(parts, 'pic1', RIM)
    mask, mask_usd = bytearray(parts[j][1]), bytearray(parts[j + 1][1])
    flyt.set_name(mask, END_MASK)
    flyt.set_translate(mask, 0.0, 0.0, 0.0)
    b = END_MASK_BORDER
    flyt.set_size(mask, TRACK_W + 2 * b, TRACK_H + 2 * b)
    parts[j:j] = [('pic1', mask), ('usd1', mask_usd)]

    def edit(ents):
        ents = usd.setkey(ents, 'S_BorderSize', usd.FLOAT, [b])
        ents = usd.setkey(ents, 'C_W', usd.INT, [PAGE_BG_PALETTE, 0, 0, 0])   # border = palette x S_BorderColor0
        ents = usd.setkey(ents, 'S_BorderColor0', usd.FLOAT, [1.0, 1.0, 1.0, 1.0])
        return usd.setkey(ents, 'S_RoundRadius', usd.FLOAT, [TRACK_H / 2 + b])
    return usd.edit_layout(flyt.rebuild(lyt, parts), {END_MASK: edit})


# ---- settings footer divider (v227) -------------------------------------------------------------
# The footer (FooterAll) cannot tell HOME from Settings: both show it with BgType 0 and enter it
# with FooterAll_Enter (diagnostic build, 2026-12-03). The divider is therefore drawn by the
# settings' own header (TextH1Ex, used only by SetBaseHeader): a copy of its line, 560 px lower
# (header line on screen row 87, footer line row 647).
HEADER_TO_FOOTER = 560.0


def header_footer_line(lyt, dy=HEADER_TO_FOOTER):
    """TextH1Ex: N_Line (+ its L_Line) duplicated as N_LineFooter / L_LineFooter, dy lower."""
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pan1', 'N_Line')
    assert parts[i + 1][0] == 'pas1' and parts[i + 2][0] == 'prt1' and parts[i + 3][0] == 'pae1'
    copy = [(t, bytearray(p)) for t, p in parts[i:i + 4]]
    flyt.set_name(copy[0][1], 'N_LineFooter')
    flyt.set_name(copy[2][1], 'L_LineFooter')
    x, y, z = flyt.translate(copy[0][1])
    flyt.set_translate(copy[0][1], x, y - dy, z)
    parts[i + 4:i + 4] = copy
    return flyt.rebuild(lyt, parts)

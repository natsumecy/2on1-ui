"""The successor's on / off switch on NS1 list rows (BtnListCheckText).

Four shapes are added in front of the row's right edge (N_R), drawn by the system's rounded-shape
user data and coloured through the palette: a grey track (P_TglOff), an accent track that fades
in when on (P_TglOn), a darker disc behind the knob (P_TglEdge) and the white knob (P_TglKnob).
They ignore the part's magnify (the row stretches, the switch keeps its size). The stock
On / Off texts are hidden. The row's own Check animation (frame 0 = off, last = on) slides the
knob and fades the accent track in; the system keeps driving the state.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

W, H = 48.0, 26.0                  # track
KNOB, EDGE = 22.0, 24.0            # knob and its outline disc
CX = -W / 2                        # switch centre relative to N_R (the row's right edge)
TRAVEL = (W - EDGE) / 2 - 1        # knob centre offset from the track centre
WHITE_ID, ACCENT_ID = 4, 92        # palette: 4 = white in both themes, 92 = the theme accent
OFF_GREY, EDGE_GREY = 128, 72

SHAPES = [  # name, x when off, w, h, palette id, vertex grey / rgb, corner radius
    ('P_TglOff', CX, W, H, WHITE_ID, (OFF_GREY,) * 3, H / 2),
    ('P_TglOn', CX, W, H, ACCENT_ID, (255, 255, 255), H / 2),
    ('P_TglEdge', CX - TRAVEL, EDGE, EDGE, WHITE_ID, (EDGE_GREY,) * 3, EDGE / 2),
    ('P_TglKnob', CX - TRAVEL, KNOB, KNOB, WHITE_ID, (255, 255, 255), KNOB / 2),
]


def shape_usd(palette, radius):
    """User data of a palette-coloured rounded shape (C_TI, C_Id, C_B, C_W, S_RoundRadius)."""
    return usd.build([['C_TI', usd.INT, [0]], ['C_Id', usd.INT, [0]], ['C_B', usd.INT, [0, 0, 0, 0]],
                      ['C_W', usd.INT, [palette, 0, 0, 0]], ['S_RoundRadius', usd.FLOAT, [radius]]])


def shape(template, name, x, w, h, rgb, alpha=255, ignore_magnify=False):
    """A picture pane made from `template` (a 128-byte pic1): visible, at (x, 0), w x h, one
    vertex colour."""
    p = bytearray(template)
    flyt.set_name(p, name)
    p[0] |= 1
    p[2] = alpha
    if ignore_magnify:
        p[3] |= 1
    pack_into('<3f', p, flyt.TRANSLATE, x, 0, 0)
    pack_into('<3f', p, flyt.ROTATE, 0, 0, 0)
    pack_into('<2f', p, flyt.SCALE, 1, 1)
    flyt.set_size(p, w, h)
    p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = bytes(list(rgb) + [255]) * 4
    return p


def check_groups(anim):
    """Groups the row's Check animation drives (the new shapes join them)."""
    i = anim.index(b'pat1')
    n, off = unpack_from('<H', anim, i + 0x0a)[0], unpack_from('<I', anim, i + 0x10)[0]
    return [flyt.c_string(anim, i + off + 0x24 * k) for k in range(n)]


def add(lyt, groups):
    """BtnListCheckText layout with the switch (shapes use P_BtnDecideKey's material)."""
    ps = flyt.parts(lyt)
    template = flyt.pane(ps, 'P_BtnDecideKey', ('pic1',))
    assert len(template) == 128
    for t, p in ps:
        if t == 'txt1' and flyt.pane_name(p) in ('T_CheckOn', 'T_CheckOff'):
            p[0] &= ~1
    i = flyt.find(ps, 'pan1', 'N_R')
    assert ps[i + 1][0] == 'pas1'
    new = []
    for name, x, w, h, palette, rgb, r in SHAPES:
        new += [('pic1', shape(template, name, x, w, h, rgb, 0 if name == 'P_TglOn' else 255, True)),
                ('usd1', bytearray(shape_usd(palette, r)))]
    ps[i + 2:i + 2] = new
    for t, p in ps:
        if t == 'grp1' and flyt.c_string(p, 0) in groups:
            n = unpack_from('<H', p, 34)[0]
            for name, *_ in SHAPES:
                p.extend(name.encode().ljust(24, b'\0'))
            pack_into('<H', p, 34, n + len(SHAPES))
    return flyt.rebuild(lyt, ps)


def check_anim(anim, cx=CX):
    """Check animation + knob slide (off -> on over the animation) + accent track fade-in."""
    pai, table, ents = flan.entries(anim)
    frames = float(flan.frame_count(anim))
    ease = lambda a, b: [(0.0, a, 0.0), (frames, b, 0.0)]
    out = list(ents)
    for name in ('P_TglEdge', 'P_TglKnob'):
        out.append(flan.entry(name, [flan.tag(b'FLPA', [flan.hermite_curve(flan.TX, ease(cx - TRAVEL, cx + TRAVEL))])]))
    out.append(flan.entry('P_TglOn', [flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, ease(0.0, 255.0))])]))
    return flan.with_entries(anim, pai, table, out)


# ---- long-press HOME menu (overlay program, MiniSet MinBtnCheck) --------------------------------
# The overlay program uses an older shader set without S_RoundRadius, so the track and the knob
# are drawn from a texture: IcoChargingM_22^s (32 x 32 BC4 alpha, used only by the battery panes
# in MiniSet) becomes a 128 x 32 atlas - x 0-32 the original icon, 36-68 a disc, 72-128 a pill;
# the battery panes' UVs move into the left quarter. The panel is always dark, so the colours
# are fixed, except the "on" track (theme accent, like the volume bar).

ATLAS_TEX, AW, AH = 'IcoChargingM_22^s', 128, 32
DISC = (36, 0, 32, 32, 30.0)              # cell x, y, w, h, disc diameter in texels
PILL = (72, 0, 56, 32, 54.0)              # cell x, y, w, h, pill width in texels (48:26 aspect)
OVERLAY_CX = 190.0 - 12.0 - W / 2 - 170.0  # inside N_Check of the 380-wide row
OVERLAY_OFF, OVERLAY_EDGE = (96, 96, 100), (40, 40, 44)
SS = 8


def _pill(w, h, sw, sh):
    import numpy as np
    yy, xx = np.mgrid[0:h * SS, 0:w * SS]
    X, Y = (xx + .5) / SS - w / 2, (yy + .5) / SS - h / 2
    r = sh / 2
    cx = np.clip(X, -(sw / 2 - r), sw / 2 - r)
    m = ((X - cx) ** 2 + Y ** 2 <= r * r).astype(np.float32)
    return m.reshape(h, SS, w, SS).mean((1, 3))


def overlay_atlas(b):
    import numpy as np
    from ..formats import bntx
    t = bntx.texture(b, ATLAS_TEX)
    assert (t['w'], t['h'], t['fmt']) == (32, 32, 0x1d01)
    a = np.zeros((AH, AW), np.float32)
    a[:, :32] = bntx.decode_alpha(b, ATLAS_TEX) / 255
    x, y, w, h, d = DISC
    a[y:y + h, x:x + w] = _pill(w, h, d, d)
    x, y, w, h, pw = PILL
    a[y:y + h, x:x + w] = _pill(w, h, pw, pw * H / W)
    return (a * 255 + .5).astype(np.uint8)


def overlay_texture(b):
    from ..formats import bntx, texcodec
    return bntx.repack(b, {ATLAS_TEX: (texcodec.bc4(overlay_atlas(b), 1), AW, AH, 0, None, None)})


def overlay_battery(lyt):
    """Battery panes sharing the atlas: their UVs into its left quarter."""
    ps = flyt.parts(lyt)
    n = 0
    for t, p in ps:
        if t == 'pic1' and flyt.pane_name(p) in ('P_GaugeEdgeMask', 'P_ChargeMask', 'P_Charge'):
            uv = list(flyt.uvs(p))
            uv[0::2] = [u * 32 / AW for u in uv[0::2]]
            flyt.set_uvs(p, *uv)
            n += 1
    assert n == 3
    return flyt.rebuild(lyt, ps)


def overlay_material_template(battery_lyt):
    """The battery's P_Charge material (one texture map) as the switch shapes' material."""
    ps = flyt.parts(battery_lyt)
    names = [nm for nm, _ in flyt.materials(ps)]
    return bytearray(flyt.material_entry(ps, names.index('P_Charge')))


def _cell_uv(cell):
    x, y, w, h = cell[:4]
    u0, v0, u1, v1 = x / AW, y / AH, (x + w) / AW, (y + h) / AH
    return (u0, v0, u1, v0, u0, v1, u1, v1)


def overlay_add(lyt, groups, mat_template):
    """MinBtnCheck with the textured switch in N_Check."""
    ps = flyt.parts(lyt)
    ti = flyt.add_texture(ps, ATLAS_TEX)
    e = bytearray(mat_template)
    e[:28] = b'P_TglShape'.ljust(28, b'\0')
    e[36:40] = b'\0\0\0\0'
    e[40:44] = b'\xff\xff\xff\xff'
    pack_into('<H', e, 44, ti)
    mi = flyt.add_material(ps, e)
    template = flyt.pane(ps, 'P_BtnDecideKey', ('pic1',))
    assert len(template) == 128
    for t, p in ps:
        if t == 'txt1' and flyt.pane_name(p) in ('T_CheckOn', 'T_CheckOff'):
            p[0] &= ~1
    i = flyt.find(ps, 'pan1', 'N_Check')
    assert ps[i + 1][0] == 'pas1'
    dk = DISC[2] / DISC[4]
    pk_w = PILL[2] / PILL[4] * W
    pk_h = PILL[3] / (PILL[4] * H / W) * H
    spec = [('P_TglOff', OVERLAY_CX, pk_w, pk_h, PILL, OVERLAY_OFF, 0),
            ('P_TglOn', OVERLAY_CX, pk_w, pk_h, PILL, (255, 255, 255), ACCENT_ID),
            ('P_TglEdge', OVERLAY_CX - TRAVEL, EDGE * dk, EDGE * dk, DISC, OVERLAY_EDGE, 0),
            ('P_TglKnob', OVERLAY_CX - TRAVEL, KNOB * dk, KNOB * dk, DISC, (255, 255, 255), 0)]
    new = []
    for name, x, w, h, cell, rgb, palette in spec:
        p = shape(template, name, x, w, h, rgb, 0 if name == 'P_TglOn' else 255, True)
        pack_into('<HH', p, flyt.MATERIAL, mi, 1)
        flyt.set_uvs(p, *_cell_uv(cell))
        new += [('pic1', p), ('usd1', bytearray(shape_usd(palette, 0.0)))]
    ps[i + 2:i + 2] = new
    for t, p in ps:
        if t == 'grp1' and flyt.c_string(p, 0) in groups:
            n = unpack_from('<H', p, 34)[0]
            for name, *_ in spec:
                p.extend(name.encode().ljust(24, b'\0'))
            pack_into('<H', p, 34, n + len(spec))
    return flyt.rebuild(lyt, ps)


# ---- successor proportions (v232) ---------------------------------------------------------------
# The successor's LCmnBtnPartsToggle (docs/NS2-LAYOUT.md), successor px / 1.5: track 70 x 36 round,
# knob 34 round at x -+17 with a drop shadow (size 10, straight down, distance 1), no outline disc.
# Colours: off track FgInvalid (dark 96 / light 192 grey) -> NS1 palette 60 (120 / 200), on track
# the accent, knob white. Applied on top of the v126 / v160 switches (same pane names), keeping
# the switch's right edge where it was.
NS2_W, NS2_H = 70 / 1.5, 36 / 1.5
NS2_KNOB, NS2_TRAVEL = 34 / 1.5, 17 / 1.5
NS2_OFF_ID = 60
NS2_SHADOW = [('S_DropShadowDrawMode', usd.INT, [1]), ('S_DropShadowVolume', usd.FLOAT, [1.0]),
              ('S_DropShadowColorSelect', usd.INT, [64]), ('S_DropShadowColor', usd.FLOAT, [0.0, 0.0, 0.0, 1.0]),
              ('S_DropShadowAngle', usd.FLOAT, [1.5707963]), ('S_DropShadowDistance', usd.FLOAT, [1 / 1.5]),
              ('S_DropShadowSize', usd.FLOAT, [10 / 1.5]), ('S_DropShadowFunction', usd.INT, [5]),
              ('S_DropShadowKnockout', usd.INT, [1])]


def _drop_pane(ps, name):
    """Remove a picture pane (and its usd1) and its group memberships."""
    i = flyt.find(ps, 'pic1', name)
    del ps[i:i + (2 if i + 1 < len(ps) and ps[i + 1][0] == 'usd1' else 1)]
    for t, p in ps:
        if t != 'grp1':
            continue
        n = unpack_from('<H', p, 34)[0]
        names = [flyt.c_string(p, 36 + 24 * k) for k in range(n)]
        if name in names:
            keep = [x for x in names if x != name]
            del p[36:]
            for x in keep:
                p.extend(x.encode().ljust(24, b'\0'))
            pack_into('<H', p, 34, len(keep))


def _set_usd(ps, name, fn):
    i = next(k for k, (t, p) in enumerate(ps) if t == 'pic1' and flyt.pane_name(p) == name)
    assert ps[i + 1][0] == 'usd1'
    ps[i + 1] = ('usd1', bytearray(usd.build(fn(usd.parse(ps[i + 1][1])))))


def _old_cx(ps):
    """Switch centre of the existing switch (from the off track)."""
    return flyt.translate(flyt.pane(ps, 'P_TglOff', ('pic1',)))[0]


def ns2_layout(lyt, textured=False):
    """BtnListCheckText / MinBtnCheck switch -> successor proportions, no outline disc, knob shadow
    (shape version only: the overlay program has no shadow shader)."""
    ps = flyt.parts(lyt)
    right = _old_cx(ps) + W / 2                  # the switch's right edge stays
    cx = right - NS2_W / 2
    if textured:                                 # texture cells carry a margin around the shape
        kw = DISC[2] / DISC[4]
        pw, ph = PILL[2] / PILL[4] * NS2_W, PILL[3] / (PILL[4] * NS2_H / NS2_W) * NS2_H
        knob = NS2_KNOB * kw
    else:
        pw, ph, knob = NS2_W, NS2_H, NS2_KNOB
    for name in ('P_TglOff', 'P_TglOn'):
        p = flyt.pane(ps, name, ('pic1',))
        flyt.set_size(p, pw, ph)
        flyt.set_translate(p, cx, 0.0)
    k = flyt.pane(ps, 'P_TglKnob', ('pic1',))
    flyt.set_size(k, knob, knob)
    flyt.set_translate(k, cx - NS2_TRAVEL, 0.0)
    _drop_pane(ps, 'P_TglEdge')
    if not textured:
        r = lambda v: (lambda e: usd.setkey(e, 'S_RoundRadius', usd.FLOAT, [v]))
        _set_usd(ps, 'P_TglOff', lambda e: usd.setkey(r(NS2_H / 2)(e), 'C_W', usd.INT, [NS2_OFF_ID, 0, 0, 0]))
        flyt.pane(ps, 'P_TglOff', ('pic1',))[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = b'\xff' * 16
        _set_usd(ps, 'P_TglOn', r(NS2_H / 2))

        def knob_usd(e):
            e = r(NS2_KNOB / 2)(e)
            for key, typ, vals in NS2_SHADOW:
                e = usd.setkey(e, key, typ, vals)
            return e
        _set_usd(ps, 'P_TglKnob', knob_usd)
    return flyt.rebuild(lyt, ps), cx


def ns2_anim(anim, cx):
    """Check animation: knob slides cx -+ NS2_TRAVEL; the outline disc's curve is dropped."""
    frames = float(flan.frame_count(anim))
    anim = flan.drop(anim, 'P_TglEdge')
    pai, table, ents = flan.entries(anim)
    ents = [e for e in ents if flan.entry_name(e) != 'P_TglKnob']
    ents.append(flan.entry('P_TglKnob', [flan.tag(b'FLPA', [flan.hermite_curve(
        flan.TX, [(0.0, cx - NS2_TRAVEL, 0.0), (frames, cx + NS2_TRAVEL, 0.0)])])]))
    return flan.with_entries(anim, pai, table, ents)


def ns2_overlay_atlas(b):
    """The overlay atlas with the pill cell redrawn in the successor's 70:36 aspect."""
    import numpy as np
    from ..formats import bntx
    a = bntx.decode_alpha(b, ATLAS_TEX).astype(np.float32) / 255
    x, y, w, h, pw = PILL
    a[y:y + h, x:x + w] = _pill(w, h, pw, pw * NS2_H / NS2_W)
    return (a * 255 + .5).astype(np.uint8)


def ns2_overlay_texture(b):
    from ..formats import bntx, texcodec
    return bntx.repack(b, {ATLAS_TEX: (texcodec.bc4(ns2_overlay_atlas(b), 1), AW, AH, 0, None, None)})

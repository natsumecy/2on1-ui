"""Native backgrounds (no injected panes or textures).

The prototype inherited a background built the NXThemes way: the stock P_Bg_00 pushed
off screen, an injected picture (exelixBG / exelixFBG) on top, and stock textures
(White1x1A128^s, NavBg_03^d, White1x1^s) overwritten with custom images - which also
changed every stock pane that samples those textures.

Here the stock BgNml is used as is; only P_Bg_00's palette binding and vertex colour change:
palette 8 is (31,32,35) dark / 255 light, x 0.92 -> (28,29,32) / 235 like the successor.
The HOME navigation pill is one extra pane rounded by the system shader (no texture):
palette 11 (45 dark / 255 light) x 0.957 -> 43 / 244.
"""
from ..formats import bntx, flyt, usd

BG_ID, BG_VTX = 8, (235, 235, 232)
PILL_ID, PILL_VTX = 11, (244, 244, 244)
PILL_Y, PILL_W, PILL_H = -201.0, 844.0, 100.0



def _vertex(p, rgb):
    p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = bytes(list(rgb) + [255]) * 4


def native_bg(stock_bgnml):
    ps = flyt.parts(stock_bgnml)
    _vertex(flyt.pane(ps, 'P_Bg_00'), BG_VTX)
    return usd.edit_layout(flyt.rebuild(stock_bgnml, ps), {'P_Bg_00': usd.bind([BG_ID, 2], [BG_ID, 2])})


def restore_textures(cur_bntx, stock_bntx, names):
    """Put stock texture data, size, format and channel mapping back."""
    rep = {}
    for n in names:
        t = bntx.texture(stock_bntx, n)
        rep[n] = (bntx.raw(stock_bntx, t), t['w'], t['h'], t['layout'] & 7, t['fmt'], t['comp'])
    return bntx.repack(cur_bntx, rep)


def native_bg_with_pill(stock_bgnml, shape_material, texture='White1x1^r'):
    """Stock background + navigation pill drawn by the system shape shader.

    The stock P_Bg_00 material (flags 0x8015, texture SRT 0.1) cannot carry a rounded shape -
    a pill using it is not drawn at all - so the pill gets its own plain material
    (`shape_material`: a raw mat1 entry with one texture map, e.g. a nav button's P_Effect).
    """
    ps = flyt.parts(stock_bgnml)
    bg = flyt.pane(ps, 'P_Bg_00')
    _vertex(bg, BG_VTX)
    ti = flyt.add_texture(ps, texture)
    e = bytearray(shape_material)
    e[:28] = b'P_NavPill'.ljust(28, b'\0')
    e[36:40] = b'\0\0\0\0'
    e[40:44] = b'\xff\xff\xff\xff'
    from struct import pack_into
    pack_into('<H', e, 44, ti)
    mi = flyt.add_material(ps, e)
    i = flyt.find(ps, 'pic1', 'P_Bg_00')
    p = bytearray(bg)
    flyt.set_name(p, 'P_NavPill')
    flyt.set_translate(p, 0.0, PILL_Y)
    flyt.set_size(p, PILL_W, PILL_H)
    _vertex(p, PILL_VTX)
    pack_into('<HH', p, flyt.MATERIAL, mi, 1)
    flyt.set_uvs(p, 0, 0, 1, 0, 0, 1, 1, 1)
    j = i + 2 if ps[i + 1][0] == 'usd1' else i + 1
    ps[j:j] = [('pic1', p), ('usd1', usd.shape(PILL_ID, PILL_H / 2))]
    out = flyt.rebuild(stock_bgnml, ps)
    return usd.edit_layout(out, {'P_Bg_00': usd.bind([BG_ID, 2], [BG_ID, 2]),
                                 'P_NavPill': usd.bind([PILL_ID], [PILL_ID])})


# ---- applet backgrounds (v233) -----------------------------------------------------------------
# Every applet draws its own BgNml / BgNav_Root / BgPlate and fader on NS1 greys: palette 5
# (45 dark / 235 light) and 44 (70 / 240). The successor uses Bg (28 / 235) and BgPlate (46 / 244),
# so they get the HOME recipe above: palette 8 x BG_VTX and palette 11 x PILL_VTX.
APPLET_BG = {'blyt/BgNml.bflyt': {'P_Bg_00': (5, BG_ID, BG_VTX)},
             'blyt/BgNav_Root.bflyt': {'P_NavBg': (5, BG_ID, BG_VTX)},
             'blyt/SystemAppletFader.bflyt': {'P_Base': (5, BG_ID, BG_VTX)},
             'blyt/BgPlate.bflyt': {'P_PlateBg': (44, PILL_ID, PILL_VTX)}}


def _swap_ids(old, new):
    def fn(ents):
        for k in ('C_W', 'C_B'):
            v = usd.get(ents, k)
            if v:
                ents = usd.setkey(ents, k, usd.INT, [new if x == old else x for x in v])
        return ents
    return fn


def applet_grey(lyt, panes):
    """panes {name: (old palette id, new id, vertex rgb)}: rebind the pane's palette slots that
    use the old id and set its vertex colours (alpha kept). Panes not bound to the old id are left
    alone; returns (layout, names changed)."""
    ps = flyt.parts(lyt)
    done = []
    for i, (t, p) in enumerate(ps):
        if t != 'pic1' or flyt.pane_name(p) not in panes or i + 1 >= len(ps) or ps[i + 1][0] != 'usd1':
            continue
        old, new, rgb = panes[flyt.pane_name(p)]
        if old not in (usd.get(usd.parse(ps[i + 1][1]), 'C_W') or [])[:1]:
            continue
        q = bytearray(p)
        for k in range(4):
            o = flyt.VERTEX_COLORS + 4 * k
            q[o:o + 3] = bytes(rgb)
        ps[i] = (t, bytes(q))
        ps[i + 1] = ('usd1', usd.build(_swap_ids(old, new)(usd.parse(ps[i + 1][1]))))
        done.append(flyt.pane_name(p))
    return flyt.rebuild(lyt, ps), done


# ---- qlaunch colour fader (v235) ---------------------------------------------------------------
# SystemColorFader (HOME common.szs) covers the screen while an applet closes. Its _Color animation
# picks the colour by frame: C_Id 0 / 1 / 2 / 1 (palette slots 5 / 4 / 2 of P_Capture) with vertex
# colours 255 / 255 / 255 / 235, i.e. frame 0 NS1's background grey, 1 white, 2 black, 3 a fixed
# light grey (235 in both themes - the flash seen leaving Settings in the dark theme).
# Frames 0 and 3 become the successor background: slot 0 -> palette 8, vertex 235, frame 3 on slot 0.
FADER_RGB_TARGETS = (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14)


def color_fader(lyt, anim):
    from struct import pack, unpack_from as U
    from ..formats import flan
    lyt = usd.edit_layout(lyt, {'P_Capture': _swap_ids(5, BG_ID)})
    pai, table, ents = flan.entries(anim)
    assert [flan.entry_name(e) for e in ents] == ['P_Capture', 'P_Capture']
    v = BG_VTX[0]
    keys = [(0.0, v, 0.0), (1.0, v, 0.0), (1.0, 255.0, 0.0), (3.0, 255.0, 0.0), (3.0, v, 0.0)]
    assert U('<3f', ents[0], len(ents[0]) - 12) == (3.0, 235.0, 0.0)
    vc = flan.entry('P_Capture', [flan.tag(b'FLVC', [flan.hermite_curve(t, keys) for t in FADER_RGB_TARGETS])])
    old, new = pack('<3f', 3.0, 1.0, 0.0), pack('<3f', 3.0, 0.0, 0.0)
    m = ents[1]
    i = m.rindex(old)
    assert m[i - 12:i] == pack('<3f', 3.0, 2.0, 0.0)          # C_Id step 2 -> 1 at frame 3
    m = m[:i] + new + m[i + 12:]
    return lyt, flan.with_entries(anim, pai, table, [vc, m])

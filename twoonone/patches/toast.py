"""Notification pop-up (overlay program, OverlayNotification) in the successor's style.

Our own atlas (assets/toast/atlas.png, 512 x 256, one channel stored in both BC5 channels of
OvlIcoBatt_64^t): a filled plate with a rounded corner (8, 8 - 428, 95), the same plate as an
outline (8, 112 - 428, 199) and the battery outline (448, 16 - 512, 48). The overlay program's
shaders ignore S_RoundRadius, so the round corners come from the texture.

- base_layout (OvnBaseNml): the stock 1 px edge lines hidden, the base drawn from the plate cell
  (opaque), a grey outline on top, the invitation side plate rounded.
- battery_layout (OvnBatteryConsole): the battery pop-up gets its own plate and outline and the
  battery outline from the atlas; gauge and state icon moved inside it.
- state_layout (OvnBatteryState): the charging icon 26 x 30.
- battery_colour_anim: low battery / charging gauge colours like HOME's battery.
"""
import os
from struct import pack_into, unpack_from

import numpy as np

from ..formats import bntx, flan, flyt, texcodec, usd

ASSET = os.path.join(os.path.dirname(__file__), '..', 'assets', 'toast', 'atlas.png')
TEX, AW, AH = 'OvlIcoBatt_64^t', 512, 256
PLATE, OUTLINE, BATTERY = (8, 8, 420, 87), (8, 112, 420, 87), (448, 16, 64, 32)
PLATE_W, PLATE_H = 420.0, 87.0
BATTERY_W = 69.12
BLACK, OUTLINE_GREY, BATTERY_OUTLINE_GREY = 0x00, 0x73, 0x51


def _uv(cell):
    x, y, w, h = cell
    u0, v0, u1, v1 = x / AW, y / AH, (x + w) / AW, (y + h) / AH
    return u0, v0, u1, v0, u0, v1, u1, v1


def texture(b):
    from PIL import Image
    a = np.array(Image.open(ASSET).convert('L'))
    assert a.shape == (AH, AW)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


def _textured(entry, name, grey, texture_index):
    """A material entry from a one-texture material: name, colour (black channel = grey with
    alpha 0, white channel = opaque grey), texture, blending like a textured icon."""
    e = bytearray(entry)
    e[:28] = name.encode().ljust(28, b'\0')
    e[36:40] = bytes([grey] * 3 + [0])
    e[40:44] = bytes([grey] * 3 + [255])
    pack_into('<H', e, 44, texture_index)
    e[-4] = 5
    return e


def base_layout(lyt):
    parts = flyt.parts(lyt)
    ti = flyt.add_texture(parts, TEX)
    for name in ('P_LineU', 'P_LineD', 'P_LineR', 'P_LineL'):
        p = flyt.pane(parts, name, ('pic1',))
        p[0] &= ~1
        for v in range(4):
            p[flyt.VERTEX_COLORS + 4 * v + 3] = 0
    names = [n for n, _ in flyt.materials(parts)]
    textured = flyt.material_entry(parts, names.index('P_LineL'))
    plate = _textured(textured, 'P_Base', BLACK, ti)
    plate[36:40] = bytes(4)
    flyt.set_material(parts, names.index('P_Base'), plate)
    mi = flyt.add_material(parts, _textured(textured, 'P_ToastOutline', OUTLINE_GREY, ti))

    i = flyt.find(parts, 'pic1', 'P_Base')
    base = parts[i][1]
    base[2] = 255
    flyt.set_uvs(base, *_uv(PLATE))
    assert parts[i + 1][0] == 'usd1'
    del parts[i + 1]                                        # S_Type 1 (solid shape) off: textured
    outline = bytearray(base)
    flyt.set_name(outline, 'P_ToastOutline')
    flyt.set_uvs(outline, *_uv(OUTLINE))
    pack_into('<H', outline, flyt.MATERIAL, mi)
    j = flyt.find(parts, 'pan1', 'N_Content')
    parts[j:j] = [('pic1', outline)]
    out = flyt.rebuild(lyt, parts)
    return usd.edit_layout(out, {'P_BaseInvitation': usd.round_radius(14.0)}, paired=True)


def battery_layout(lyt):
    parts = flyt.parts(lyt)
    names = [n for n, _ in flyt.materials(parts)]
    icon = flyt.material_entry(parts, names.index('P_Ico00'))
    new = []
    for name, cell, grey in (('P_ToastPlate', PLATE, BLACK), ('P_ToastOutline', OUTLINE, BATTERY_OUTLINE_GREY)):
        e = _textured(icon, name, grey, unpack_from('<H', icon, 44)[0])
        if grey == BLACK:
            e[36:40] = bytes(4)
        new.append((name, cell, flyt.add_material(parts, e)))
    i = flyt.find(parts, 'pic1', 'P_Ico00')
    ico = parts[i][1]
    panes = []
    for name, cell, mi in new:
        p = bytearray(ico)
        flyt.set_name(p, name)
        flyt.set_translate(p, 0.0, 0.0, 0.0)
        flyt.set_size(p, PLATE_W, PLATE_H)
        flyt.set_uvs(p, *_uv(cell))
        pack_into('<H', p, flyt.MATERIAL, mi)
        panes.append(('pic1', p))
    flyt.set_size(ico, BATTERY_W, 32.0)
    flyt.set_uvs(ico, *_uv(BATTERY))
    parts[i:i] = panes
    for name, x in (('P_Gauge', -20.16), ('L_State', -2.0)):
        p = flyt.pane(parts, name)
        _, y, z = flyt.translate(p)
        flyt.set_translate(p, x, y, z)
    return flyt.rebuild(lyt, parts)


def state_layout(lyt):
    parts = flyt.parts(lyt)
    flyt.set_size(flyt.pane(parts, 'P_Charging', ('pic1',)), 26.0, 30.0)
    return flyt.rebuild(lyt, parts)


GAUGE_COLOURS = {5: (255, 255, 230, 230, 36), 6: (255, 255, 0, 0, 45)}   # FLMC target -> key values


def battery_colour_anim(anim):
    """P_Gauge's green / blue curves get the red curve's five keys with our values."""
    pai, table, ents = flan.entries(anim)
    out = []
    for e in ents:
        if flan.entry_name(e) == 'P_Gauge':
            o = unpack_from('<I', e, 32)[0]
            assert e[o:o + 4] == b'FLMC' and e[28] == 1
            curves = {}
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = unpack_from('<BBHH', e, b)
                assert typ == 2
                curves[tg] = [unpack_from('<3f', e, b + 12 + 12 * k) for k in range(nk)]
            frames = [k[0] for k in curves[4]]
            for tg, values in GAUGE_COLOURS.items():
                curves[tg] = [(f, float(v), 0.0) for f, v in zip(frames, values)]
            body = [flan.hermite_curve(tg, curves[tg]) for tg in sorted(curves)]
            kind = e[29]                                    # material animation
            e = bytearray(flan.entry('P_Gauge', [flan.tag(b'FLMC', body)]))
            e[29] = kind
        out.append(e)
    return flan.with_entries(anim, pai, table, out)


FILES = {'timg/__Combined.bntx': texture, 'blyt/OvnBaseNml.bflyt': base_layout,
         'blyt/OvnBatteryConsole.bflyt': battery_layout, 'blyt/OvnBatteryState.bflyt': state_layout,
         'anim/OvnBatteryConsole_BatteryColor.bflan': battery_colour_anim}


def apply(files):
    for k, fn in FILES.items():
        files[k] = fn(files[k])


# ---- floating pop-up (v249) --------------------------------------------------------------------
# The successor's pop-up floats: measured on its screen (1080p) ~11 px from the left edge and
# ~12 px from the top, all four corners rounded (~10 px) with a thin grey edge all round, and
# a black plate that lets the screen show through a little (235 -> ~40, 28 -> ~5: alpha ~0.83).
# The atlas cells keep their places and sizes (420 x 87, NS1 units); only their drawing changes.
FLOAT_X, FLOAT_Y = 7.0, 8.0          # NS1 units (1080p / 1.5)
FLOAT_R = 7.0
FLOAT_ALPHA = 212
# the successor's edge is about 1 px at 1080p = 2/3 px here: one whole pixel (the pop-up sits on
# whole pixels, v257) at 2/3 coverage (v261; v249 drew 1.5 px)
LINE, LINE_ALPHA = 1.0, 2.0 / 3.0


def _rounded(w, h, r, ss=8):
    """Coverage (0..1) of a w x h rounded rectangle, supersampled."""
    ys, xs = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (xs + 0.5) / ss, (ys + 0.5) / ss
    dx = np.maximum(np.maximum(r - x, x - (w - r)), 0)
    dy = np.maximum(np.maximum(r - y, y - (h - r)), 0)
    inside = (dx * dx + dy * dy) <= r * r
    return inside.reshape(h, ss, w, ss).mean((1, 3))


def float_atlas(old, line=LINE, line_alpha=LINE_ALPHA, plate_alpha=None):
    """New atlas array from the old one: plate and outline cells redrawn, battery cell kept.
    line: edge width (NS1 px); line_alpha: its coverage, for an edge thinner than a pixel;
    plate_alpha: the plate's opacity (default FLOAT_ALPHA)."""
    a = old.copy()
    a[0:208, 0:440] = 0                       # both cells and the old drawings' bleed around them
    x, y, w, h = PLATE
    outer = _rounded(w, h, FLOAT_R)
    a[y:y + h, x:x + w] = np.round(outer * (FLOAT_ALPHA if plate_alpha is None else plate_alpha))
    x, y, w, h = OUTLINE
    l = line
    iw, ih = int(round(w - 2 * l)), int(round(h - 2 * l))
    big = np.zeros((h * 4, w * 4))
    o = int(round(l * 4))
    big[o:o + ih * 4, o:o + iw * 4] = _rounded(iw * 4, ih * 4, (FLOAT_R - l) * 4, ss=2)
    inner = big.reshape(h, 4, w, 4).mean((1, 3))
    a[y:y + h, x:x + w] = np.round(np.clip(outer - inner, 0, 1) * 255 * line_alpha)
    return a.astype(np.uint8)


def float_texture(b, **kw):
    from PIL import Image
    a = float_atlas(np.array(Image.open(ASSET).convert('L')), **kw)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


def float_layout(lyt):
    parts = flyt.parts(lyt)
    p = flyt.pane(parts, 'N_Pos', ('pan1',))
    x, y, z = flyt.translate(p)
    assert (x, y) == (-640.0, 316.0), (x, y)
    flyt.set_translate(p, x + FLOAT_X, y - FLOAT_Y, z)
    return flyt.rebuild(lyt, parts)


def float_position_anim(anim):
    """OvnBaseNml_Position: N_Pos y keys 228 / 316 -> FLOAT_Y lower."""
    from struct import pack
    out = anim
    for v in (228.0, 316.0):
        key = pack('<f', v)
        assert out.count(key) >= 1, v
        out = out.replace(key, pack('<f', v - FLOAT_Y))
    return out


# ---- plate opacity, volume track (v271-v273) ------------------------------------------------------------
# At alpha 212 the pop-up was lighter than the successor's and the volume bar's black track showed
# as a black rim: OvnVolume draws a black 140 x 16 track (P_MaterBaseL / R, Slider_02) under the
# white 138 x 12 fill (P_MaterL / R, Slider_01), invisible on the stock opaque plate. The
# successor's track (NtfVolume P_MeterBase) is the fill's size and shape in OvlFgInvalidMeter (96).
# The plate's opacity (v273): the successor's, measured on a successor screenshot where the
# notification and the quick settings panel both read 41 over the HOME background's 239 (black at
# 1 - 41/239 = 0.828). v271 had 232, v272 221 (Ultrahand's default bg_alpha 13 / 15).
PLATE_ALPHA = 211
TRACK_GREY = 96


def volume_track(lyt):
    """The track the fill's size and shape (its texture, UVs and translate) in grey."""
    parts = flyt.parts(lyt)
    tex = flyt.texture_names(parts)
    names = [n for n, _ in flyt.materials(parts)]
    for side in ('L', 'R'):
        fill = flyt.pane(parts, 'P_Mater' + side, ('pic1',))
        base = flyt.pane(parts, 'P_MaterBase' + side, ('pic1',))
        assert flyt.size(base) == (140.0, 16.0) and flyt.size(fill) == (138.0, 12.0)
        flyt.set_size(base, *flyt.size(fill))
        base[96:128] = fill[96:128]                              # UVs
        fm = flyt.material_entry(parts, names.index('P_Mater' + side))
        bm = bytearray(flyt.material_entry(parts, names.index('P_MaterBase' + side)))
        assert tex[unpack_from('<H', fm, 44)[0]] == 'Slider_01^t' and bytes(bm[40:44]) == bytes.fromhex('000000ff')
        bm[44:46] = fm[44:46]                                    # Slider_01
        bm[40:44] = bytes([TRACK_GREY] * 3 + [255])
        flyt.set_material(parts, names.index('P_MaterBase' + side), bm)
    return flyt.rebuild(lyt, parts)


# ---- plate opacity through the overlay's texture alpha, no edge ring (v274) -----------------------
# Measured on the console (capture card, over the HOME background 238): the long-press menu's plate
# (pane alpha 211) reads 37 = 0.845, the pop-up's plate (texture alpha 211) reads 88 = 0.63. The
# overlay program takes texture alpha through the sRGB curve (srgb_to_linear(211 / 255) = 0.651),
# so the atlas stores linear_to_srgb(opacity). The successor's pop-up shows no edge ring over a
# light background (its edge goes straight from the background to the plate); ours showed the grey
# outline (P_ToastOutline) as a ring, so it is hidden.

def texture_alpha(opacity):
    """Atlas alpha (0..255) that the overlay draws at `opacity` (0..1)."""
    c = opacity
    v = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return int(round(255 * v))


def hide_outline(lyt):
    parts = flyt.parts(lyt)
    flyt.pane(parts, 'P_ToastOutline', ('pic1',))[0] &= ~1
    return flyt.rebuild(lyt, parts)


# ---- the successor's edge, exactly (v275) -------------------------------------------------------
# Its pop-up layout (NtfBase P_BgHome_00, 630 x 130 at 1080p = our 420 x 87) draws the plate with a
# border of palette OvlFgLine (152 grey) 2 px wide at 1080p = 4/3 px here. The ring is drawn with
# that exact width (coverage supersampled) and, like the plate, its texture alpha sRGB-encoded so the
# overlay shows the intended coverage. Battery pop-up grey scaled as before (0x51 / 0x73).
EDGE_GREY = 152
EDGE_W = 2.0 / 1.5
BATTERY_EDGE_GREY = round(EDGE_GREY * BATTERY_OUTLINE_GREY / OUTLINE_GREY)


def _rrect(w, h, x0, y0, rw, rh, r, ss=8):
    """Coverage over a w x h grid of the rounded rectangle at (x0, y0) of size rw x rh, radius r."""
    ys, xs = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (xs + 0.5) / ss - x0, (ys + 0.5) / ss - y0
    dx = np.maximum(np.maximum(r - x, x - (rw - r)), 0)
    dy = np.maximum(np.maximum(r - y, y - (rh - r)), 0)
    inside = (dx * dx + dy * dy <= r * r) & (x >= 0) & (y >= 0) & (x <= rw) & (y <= rh)
    return inside.reshape(h, ss, w, ss).mean((1, 3))


_encode = np.vectorize(lambda c: texture_alpha(float(c)))


def edge_atlas(old, plate_opacity, width=EDGE_W):
    a = old.copy()
    a[0:208, 0:440] = 0
    x, y, w, h = PLATE
    a[y:y + h, x:x + w] = _encode(_rounded(w, h, FLOAT_R) * plate_opacity)
    x, y, w, h = OUTLINE
    ring = np.clip(_rrect(w, h, 0, 0, w, h, FLOAT_R) - _rrect(w, h, width, width, w - 2 * width,
                                                                h - 2 * width, FLOAT_R - width), 0, 1)
    a[y:y + h, x:x + w] = _encode(ring)
    return a.astype(np.uint8)


def edge_texture(b, plate_opacity, width=EDGE_W):
    from PIL import Image
    a = edge_atlas(np.array(Image.open(ASSET).convert('L')), plate_opacity, width)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


def show_edge(lyt, grey):
    parts = flyt.parts(lyt)
    p = flyt.pane(parts, 'P_ToastOutline', ('pic1',))
    p[0] |= 1
    mi = unpack_from('<H', p, flyt.MATERIAL)[0]
    e = bytearray(flyt.material_entry(parts, mi))
    e[36:40] = bytes([grey] * 3 + [0])
    e[40:44] = bytes([grey] * 3 + [255])
    flyt.set_material(parts, mi, e)
    return flyt.rebuild(lyt, parts)


# v276: one pixel wide (v275's 2 px at 1080p read as too thick on the console)
EDGE_W_1PX = 1.0


# v277: the plate under the edge's corner pixels. Plate and edge are drawn as two layers, each
# blended with its own coverage, so where the corner pixel is half covered the plate darkened the
# uncovered half again under the edge: the corner read darker than the straight edge, as if the edge
# did not follow the plate. The plate alpha is now o * inner / (1 - ring) (inner = the part inside
# the edge), which makes the two layers together give ring * grey + inner * plate + outside * screen.
def tight_edge_atlas(old, plate_opacity, width):
    a = old.copy()
    a[0:208, 0:440] = 0
    x, y, w, h = PLATE
    assert (w, h) == OUTLINE[2:]
    outer = _rrect(w, h, 0, 0, w, h, FLOAT_R)
    inner = _rrect(w, h, width, width, w - 2 * width, h - 2 * width, FLOAT_R - width)
    ring = np.clip(outer - inner, 0, 1)
    free = 1 - ring
    plate = np.where(free > 1e-3, plate_opacity * inner / np.maximum(free, 1e-3), 0)
    a[y:y + h, x:x + w] = _encode(np.clip(plate, 0, plate_opacity))
    x, y = OUTLINE[:2]
    a[y:y + h, x:x + w] = _encode(ring)
    return a.astype(np.uint8)


def tight_edge_texture(b, plate_opacity, width):
    from PIL import Image
    a = tight_edge_atlas(np.array(Image.open(ASSET).convert('L')), plate_opacity, width)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


# ---- plate and edge in three slices (v279) -----------------------------------------------------------
# OvnBaseNml_BaseSize sets P_Base 420, 330 or 364 wide by pop-up kind (the capture pop-up is 364): the
# plate's 420-texel cell was squeezed (corners narrower, side edges 0.87 px) and the edge pane
# (P_ToastOutline, not in the animation) stayed 420. Plate and edge are now each drawn by three
# children of P_Base: fixed corner caps and a middle stretched only across straight columns,
# moved / sized with P_Base's own BaseSize keys. P_Base itself samples a transparent texel and
# passes its alpha on (G_BaseAlpha), P_ToastOutline is hidden.
CAP = 12.0                                   # texels / NS1 px: radius 7 plus the edge's antialiasing
SLICES = ('P_PlateL', 'P_PlateM', 'P_PlateR', 'P_EdgeL', 'P_EdgeM', 'P_EdgeR')
EMPTY_TEXELS = (432, 8, 436, 12)             # cleared by the atlas redraws


def _slice_uv(cell, part):
    x, y, w, h = cell
    x0, x1 = {'L': (x, x + CAP), 'M': (x + CAP, x + w - CAP), 'R': (x + w - CAP, x + w)}[part]
    return x0 / AW, y / AH, x1 / AW, y / AH, x0 / AW, (y + h) / AH, x1 / AW, (y + h) / AH


def _slice_geom(part, width):
    """(x relative to P_Base's centre, width) of a slice for a plate `width` wide."""
    return {'L': (-width / 2 + CAP / 2, CAP), 'M': (0.0, width - 2 * CAP), 'R': (width / 2 - CAP / 2, CAP)}[part]


def three_slice_layout(lyt):
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Base')
    base = parts[i][1]
    assert parts[i + 1][0] == 'pas1' and flyt.size(base) == (PLATE_W, PLATE_H)
    base[0] |= 2                                             # children take its alpha
    x0, y0, x1, y1 = EMPTY_TEXELS
    flyt.set_uvs(base, x0 / AW, y0 / AH, x1 / AW, y0 / AH, x0 / AW, y1 / AH, x1 / AW, y1 / AH)
    outline = flyt.pane(parts, 'P_ToastOutline', ('pic1',))
    outline[0] &= ~1
    plate_mat = unpack_from('<H', base, flyt.MATERIAL)[0]
    edge_mat = unpack_from('<H', outline, flyt.MATERIAL)[0]
    new = []
    for name in SLICES:
        part = name[-1]
        p = bytearray(outline)
        flyt.set_name(p, name)
        p[0] |= 1
        p[1] = 0                                             # centred on P_Base's centre
        x, w = _slice_geom(part, PLATE_W)
        flyt.set_translate(p, x, 0.0, 0.0)
        flyt.set_size(p, w, PLATE_H)
        flyt.set_uvs(p, *_slice_uv(PLATE if name.startswith('P_Plate') else OUTLINE, part))
        pack_into('<H', p, flyt.MATERIAL, plate_mat if name.startswith('P_Plate') else edge_mat)
        new.append(('pic1', p))
    parts[i + 2:i + 2] = new                                 # first children: drawn under the rest
    g = next(p for t, p in parts if t == 'grp1' and flyt.c_string(p, 0) == 'G_BaseSize')
    n = unpack_from('<H', g, 34)[0]
    for name in SLICES:
        g.extend(name.encode().ljust(24, b'\0'))
    pack_into('<H', g, 34, n + len(SLICES))
    return flyt.rebuild(lyt, parts)


def _curve_keys(e, target):
    for o in unpack_from('<%dI' % e[28], e, 32):
        if e[o:o + 4] != b'FLPA':
            continue
        for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
            b = o + c
            _, tg, typ, nk = unpack_from('<BBHH', e, b)
            if tg == target:
                assert typ == 2
                return [unpack_from('<3f', e, b + 12 + 12 * k) for k in range(nk)]
    raise KeyError(target)


def three_slice_anim(anim):
    pai, table, ents = flan.entries(anim)
    base = next(e for e in ents if flan.entry_name(e) == 'P_Base')
    widths = _curve_keys(base, flan.W)
    for name in SLICES:
        part = name[-1]
        tx = [(f, _slice_geom(part, w)[0], 0.0) for f, w, _ in widths]
        ws = [(f, _slice_geom(part, w)[1], 0.0) for f, w, _ in widths]
        ents.append(flan.flpa(name, [(flan.TX, tx), (flan.W, ws)]))
    return flan.with_entries(anim, pai, table, ents)


# v280: P_Base is placed by its top edge (origin flags 4: centred across, top down) and its children
# are placed from that point: v279's slices, centred at y 0, sat half a plate too high.
def slices_down(lyt):
    parts = flyt.parts(lyt)
    base = flyt.pane(parts, 'P_Base', ('pic1',))
    assert base[1] == 4
    for name in SLICES:
        p = flyt.pane(parts, name, ('pic1',))
        x, y, z = flyt.translate(p)
        assert y == 0.0
        flyt.set_translate(p, x, -PLATE_H / 2, z)
    return flyt.rebuild(lyt, parts)


# ---- v282: linear texture alpha, slices beside P_Base -----------------------------------------------
# Measured on a capture-card shot (v281, light HOME 238): the plate read 71 = 0.70 with texture alpha
# 235, and v273's 211 had read 0.63: texture alpha is linear and the pop-up multiplies P_Base (and
# its children, v279) by about 0.76 from code (G_BaseAlpha). v274's sRGB "compensation" was wrong: it
# made the plate merely 0.92 x 0.76 and spread the edge's partial pixels (1/3 coverage drawn at 0.65),
# so the edge read soft and wide and its corners heavy. The atlas now holds the plain values and the
# slices sit beside P_Base (under N_Base, its anchor: top edge, centred across), moved by BaseSize
# with P_Base's own keys plus their offsets.
def linear_edge_atlas(old, plate_opacity, width):
    a = old.copy()
    a[0:208, 0:440] = 0
    x, y, w, h = PLATE
    outer = _rrect(w, h, 0, 0, w, h, FLOAT_R)
    inner = _rrect(w, h, width, width, w - 2 * width, h - 2 * width, FLOAT_R - width)
    ring = np.clip(outer - inner, 0, 1)
    free = 1 - ring
    plate = np.where(free > 1e-3, plate_opacity * inner / np.maximum(free, 1e-3), 0)
    a[y:y + h, x:x + w] = np.round(np.clip(plate, 0, plate_opacity) * 255)
    x, y = OUTLINE[:2]
    a[y:y + h, x:x + w] = np.round(ring * 255)
    return a.astype(np.uint8)


def linear_edge_texture(b, plate_opacity, width):
    from PIL import Image
    a = linear_edge_atlas(np.array(Image.open(ASSET).convert('L')), plate_opacity, width)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


def slices_beside(lyt):
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Base')
    base = parts[i][1]
    base[0] &= ~2
    bx, by, _ = flyt.translate(base)
    assert base[1] == 4 and (bx, by) == (210.0, 44.0)
    moved = []
    for name in SLICES:
        j = flyt.find(parts, 'pic1', name)
        t, p = parts.pop(j)
        x, y, z = flyt.translate(p)
        p[1] = base[1]
        flyt.set_translate(p, bx + x, by, z)
        moved.append((t, p))
    j = flyt.find(parts, 'pic1', 'P_ToastOutline')
    parts[j:j] = moved
    return flyt.rebuild(lyt, parts)


def slices_beside_anim(anim):
    pai, table, ents = flan.entries(anim)
    base = next(e for e in ents if flan.entry_name(e) == 'P_Base')
    xs, widths = _curve_keys(base, flan.TX), _curve_keys(base, flan.W)
    assert [k[0] for k in xs] == [k[0] for k in widths]
    out = [e for e in ents if flan.entry_name(e) not in SLICES]
    for name in SLICES:
        part = name[-1]
        tx = [(f, cx + _slice_geom(part, w)[0], 0.0) for (f, cx, _), (_, w, _) in zip(xs, widths)]
        ws = [(f, _slice_geom(part, w)[1], 0.0) for f, w, _ in widths]
        out.append(flan.flpa(name, [(flan.TX, tx), (flan.W, ws)]))
    return flan.with_entries(anim, pai, table, out)


# v283: v282 read 47 over 238 (0.80) for 211, a few per cent under the successor's 41 (0.83): the
# atlas plate goes to 218 (the long-press menu's pane alpha stays PLATE_ALPHA, it measured 0.845).
TOAST_PLATE_ALPHA = 218


# v284: the overlay is drawn at 720p and scaled 1.5x (bilinear) to a 1080p TV, so v276's 1 px edge
# showed as ~1.5 px and soft; 2/3 px here = 1 px at 1080p (the successor's look when docked; fainter
# in handheld).
EDGE_W_1080 = 2.0 / 3.0

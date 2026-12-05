"""Notification pop-up (overlay program, OverlayNotification) in the successor's style.

Our own atlas (assets/toast/atlas.png, 512 x 256, one channel stored in both BC5 channels of
OvlIcoBatt_64^t, channel selector: colour and alpha from it): the plate cell (8, 8 - 428, 95), the
edge cell (8, 112 - 428, 199), both drawn at build time (edge_atlas), and the battery outline
(448, 16 - 512, 48). The overlay program's shaders ignore S_RoundRadius, so the round corners
come from the texture.

Rules on stock (recipe.pre, apply):
- base_layout (OvnBaseNml): the stock 1 px edge lines hidden, P_Base textured, an edge pane
  (P_ToastOutline) added, the invitation side plate rounded.
- battery_layout (OvnBatteryConsole): the battery pop-up gets its own plate and edge and the
  battery outline from the atlas; gauge and state icon moved inside it.
- state_layout (OvnBatteryState): the charging icon 26 x 30.
- battery_colour_anim: low battery / charging gauge colours like HOME's battery.
Steps (recipe.overlay): float_* (position), then the plate, edge and slices (v271-v284 section).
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
BATTERY_DY = 0.5                      # battery outline + gauge: onto whole pixels (see battery_layout)
BLACK, OUTLINE_GREY, BATTERY_OUTLINE_GREY = 0x00, 0x73, 0x51


def _uv(cell):
    x, y, w, h = cell
    u0, v0, u1, v1 = x / AW, y / AH, (x + w) / AW, (y + h) / AH
    return u0, v0, u1, v0, u0, v1, u1, v1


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
    # The pop-up's centre sits on a half pixel (recipe.overlay toast_float, v257), so the outline
    # (32 high) and the gauge (16 high) at y -1 had their edges on half pixels: the outline was
    # filtered half a pixel off while the solid gauge snapped to whole pixels, leaving a wider gap
    # under the gauge than over it. Half a pixel up puts both on whole pixels.
    for name in ('P_Ico00', 'N_Blink'):
        p = flyt.pane(parts, name)
        x, y, z = flyt.translate(p)
        assert y == -1.0, (name, y)
        flyt.set_translate(p, x, y + BATTERY_DY, z)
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


FILES = {'blyt/OvnBaseNml.bflyt': base_layout,
         'blyt/OvnBatteryConsole.bflyt': battery_layout, 'blyt/OvnBatteryState.bflyt': state_layout,
         'anim/OvnBatteryConsole_BatteryColor.bflan': battery_colour_anim}


def apply(files):
    for k, fn in FILES.items():
        files[k] = fn(files[k])


# ---- floating pop-up position (v249, v257) ------------------------------------------------------
# The successor's pop-up floats ~11 px from the left edge and ~12 px from the top of its 1080p
# screen (NS1 units = /1.5); recipe.overlay.toast_float also puts both edges on whole pixels.
FLOAT_X, FLOAT_Y = 7.0, 8.0
FLOAT_R = 7.0                         # corner radius (NS1 px)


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


# ---- plate, edge and volume track (v271-v284) ---------------------------------------------------
# Measured on the console with a capture card (light HOME background 238/239):
#   - texture alpha is drawn as is (linear), and the pop-up's code multiplies P_Base (and anything
#     under it) by about 0.76 (group G_BaseAlpha); so the plate is not drawn by P_Base;
#   - OvnBaseNml_BaseSize sets P_Base 420, 330 or 364 wide by pop-up kind (the capture pop-up is
#     364), so a single 420-texel plate would be squeezed: plate and edge are drawn in three slices
#     each (fixed corner caps, a middle stretched across straight columns only), beside P_Base and
#     moved by BaseSize with P_Base's keys;
#   - the overlay is drawn at 720p and scaled 1.5x to a 1080p TV: the successor's 1 px edge
#     (layout NtfBase: border 2 px at 1080p in OvlFgLine 152; it reads 1 px on screen) is 2/3 px here.
# Plate texture alpha 218 reads 39 over 239, the successor's 41 (0.83); the long-press menu's
# plate is a pane (alpha 211, read 0.845). The volume bar's black track, invisible on the stock
# opaque plate, showed as a black rim: it takes the fill's size and shape in the successor's
# OvlFgInvalidMeter grey (NtfVolume P_MeterBase).
PLATE_ALPHA = 211                     # long-press menu plate (pane alpha)
TOAST_PLATE_ALPHA = 218               # pop-up plate (texture alpha)
TRACK_GREY = 96
EDGE_GREY = 152
BATTERY_EDGE_GREY = round(EDGE_GREY * BATTERY_OUTLINE_GREY / OUTLINE_GREY)   # same look, its material
EDGE_W = 2.0 / 3.0
CAP = 12.0                            # slice caps (texels = NS1 px): radius 7 plus antialiasing
SLICES = ('P_PlateL', 'P_PlateM', 'P_PlateR', 'P_EdgeL', 'P_EdgeM', 'P_EdgeR')
EMPTY_TEXELS = (432, 8, 436, 12)      # inside the cleared part of the atlas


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


def _rrect(w, h, x0, y0, rw, rh, r, ss=8):
    """Coverage over a w x h grid of the rounded rectangle at (x0, y0) of size rw x rh, radius r."""
    ys, xs = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (xs + 0.5) / ss - x0, (ys + 0.5) / ss - y0
    dx = np.maximum(np.maximum(r - x, x - (rw - r)), 0)
    dy = np.maximum(np.maximum(r - y, y - (rh - r)), 0)
    inside = (dx * dx + dy * dy <= r * r) & (x >= 0) & (y >= 0) & (x <= rw) & (y <= rh)
    return inside.reshape(h, ss, w, ss).mean((1, 3))


def edge_atlas(old, plate_opacity=TOAST_PLATE_ALPHA / 255, width=EDGE_W):
    """The atlas with the plate and edge cells redrawn (battery cell kept).

    Plate and edge are two layers each blended with its own coverage, so under the edge's partial
    corner pixels the plate would darken the uncovered part again (corners darker than the straight
    edge): the plate alpha is opacity * inner / (1 - ring), which makes the two layers together give
    ring * grey + inner * plate + outside * screen."""
    a = old.copy()
    a[0:208, 0:440] = 0
    x, y, w, h = PLATE
    assert (w, h) == OUTLINE[2:]
    outer = _rrect(w, h, 0, 0, w, h, FLOAT_R)
    inner = _rrect(w, h, width, width, w - 2 * width, h - 2 * width, FLOAT_R - width)
    ring = np.clip(outer - inner, 0, 1)
    free = 1 - ring
    plate = np.where(free > 1e-3, plate_opacity * inner / np.maximum(free, 1e-3), 0)
    a[y:y + h, x:x + w] = np.round(np.clip(plate, 0, plate_opacity) * 255)
    x, y = OUTLINE[:2]
    a[y:y + h, x:x + w] = np.round(ring * 255)
    return a.astype(np.uint8)


def edge_texture(b):
    from PIL import Image
    old = np.array(Image.open(ASSET).convert('L'))
    assert old.shape == (AH, AW)
    a = edge_atlas(old)
    t = bntx.texture(b, TEX)
    bh = t['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(a, a, 1 << bh), AW, AH, bh, None, None)})


def edge_grey(lyt, grey):
    """P_ToastOutline (and the slices sharing its material) in `grey`."""
    parts = flyt.parts(lyt)
    p = flyt.pane(parts, 'P_ToastOutline', ('pic1',))
    mi = unpack_from('<H', p, flyt.MATERIAL)[0]
    e = bytearray(flyt.material_entry(parts, mi))
    e[36:40] = bytes([grey] * 3 + [0])
    e[40:44] = bytes([grey] * 3 + [255])
    flyt.set_material(parts, mi, e)
    return flyt.rebuild(lyt, parts)


def _slice_uv(cell, part):
    x, y, w, h = cell
    x0, x1 = {'L': (x, x + CAP), 'M': (x + CAP, x + w - CAP), 'R': (x + w - CAP, x + w)}[part]
    return x0 / AW, y / AH, x1 / AW, y / AH, x0 / AW, (y + h) / AH, x1 / AW, (y + h) / AH


def _slice_geom(part, width):
    """(x from the plate's centre, width) of a slice for a plate `width` wide."""
    return {'L': (-width / 2 + CAP / 2, CAP), 'M': (0.0, width - 2 * CAP), 'R': (width / 2 - CAP / 2, CAP)}[part]


def slice_layout(lyt):
    """OvnBaseNml: P_Base samples a clear texel, P_ToastOutline is hidden, and six slice panes
    (plate and edge: L / M / R) beside P_Base with its anchor (centred across, top edge) draw them."""
    parts = flyt.parts(lyt)
    base = flyt.pane(parts, 'P_Base', ('pic1',))
    bx, by, _ = flyt.translate(base)
    assert base[1] == 4 and (bx, by) == (210.0, 44.0) and flyt.size(base) == (PLATE_W, PLATE_H)
    x0, y0, x1, y1 = EMPTY_TEXELS
    flyt.set_uvs(base, x0 / AW, y0 / AH, x1 / AW, y0 / AH, x0 / AW, y1 / AH, x1 / AW, y1 / AH)
    outline = flyt.pane(parts, 'P_ToastOutline', ('pic1',))
    outline[0] &= ~1
    plate_mat = unpack_from('<H', base, flyt.MATERIAL)[0]
    edge_mat = unpack_from('<H', outline, flyt.MATERIAL)[0]
    new = []
    for name in SLICES:
        part, plate = name[-1], name.startswith('P_Plate')
        p = bytearray(outline)
        flyt.set_name(p, name)
        p[0] |= 1
        x, w = _slice_geom(part, PLATE_W)
        flyt.set_translate(p, bx + x, by, 0.0)
        flyt.set_size(p, w, PLATE_H)
        flyt.set_uvs(p, *_slice_uv(PLATE if plate else OUTLINE, part))
        pack_into('<H', p, flyt.MATERIAL, plate_mat if plate else edge_mat)
        new.append(('pic1', p))
    j = flyt.find(parts, 'pic1', 'P_ToastOutline')
    parts[j:j] = new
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


def slice_anim(anim):
    """OvnBaseNml_BaseSize: each slice follows P_Base's x and width keys."""
    pai, table, ents = flan.entries(anim)
    base = next(e for e in ents if flan.entry_name(e) == 'P_Base')
    xs, widths = _curve_keys(base, flan.TX), _curve_keys(base, flan.W)
    assert [k[0] for k in xs] == [k[0] for k in widths]
    for name in SLICES:
        part = name[-1]
        tx = [(f, cx + _slice_geom(part, w)[0], 0.0) for (f, cx, _), (_, w, _) in zip(xs, widths)]
        ws = [(f, _slice_geom(part, w)[1], 0.0) for f, w, _ in widths]
        ents.append(flan.flpa(name, [(flan.TX, tx), (flan.W, ws)]))
    return flan.with_entries(anim, pai, table, ents)

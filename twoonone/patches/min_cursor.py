"""Overlay program cursors (long-press HOME menu MiniSet, sleep menu SleepMenu).

The overlay program's older shaders ignore S_RoundRadius, so the rounded cursor is a texture:
Cursor_00^t becomes a 386 x 76 ring (our asset assets/cursor/frame.png, 4 px stroke, outer
corner radius 12) drawn by the top edge pane P_T stretched over the whole cursor; the other
three edges are hidden. The ring is coloured by vertex colours in the first gradient-cursor
colours (palette bindings off); the slider knob cursor is a fixed NS1 cyan (both from the early
prototype, kept until the cursor is unified with the current one).
"""
import os
from struct import pack, pack_into

import numpy as np

from ..formats import bntx, flyt, texcodec, usd

ASSET = os.path.join(os.path.dirname(__file__), '..', 'assets', 'cursor', 'frame.png')
TEX, W, H = 'Cursor_00^t', 386, 76
OLD_GRADIENT = bytes.fromhex('0066ffff8877ffffeeffffffff8ac6ff')    # TL TR BL BR
EDGE_VTX = {'P_R': bytes.fromhex('8877ffffff8ac6ff8877ffffff8ac6ff'),  # the hidden edges' share of it
            'P_B': bytes.fromhex('8877ffff0066ffff8877ffff0066ffff'),
            'P_L': bytes.fromhex('eeffffff0066ffffeeffffff0066ffff')}
NS1_CYAN = bytes([28, 210, 249])


def texture(b):
    from PIL import Image
    a = np.array(Image.open(ASSET).convert('L'))
    assert a.shape == (H, W)
    pad = np.zeros((H, -(-W // 4) * 4), np.uint8)
    pad[:, :W] = a
    bh = bntx.texture(b, TEX)['layout'] & 7
    return bntx.repack(b, {TEX: (texcodec.bc5(pad, pad, 1 << bh), W, H, bh, None, None)})


def _textured_material(name, texture_index):
    """One-texture material, white colour, black channel transparent white."""
    e = bytearray(name.encode().ljust(28, b'\0'))
    e += bytes.fromhex('1514000000020408') + b'\xff\xff\xff\x00' + b'\xff\xff\xff\xff'
    e += pack('<H', texture_index) + bytes.fromhex('0404')
    e += pack('<5f', 0, 0, 0, 1, 1) + bytes(16) + bytes.fromhex('0104050005010100')
    return e


def cursor(lyt):
    parts = flyt.parts(lyt)
    ti = flyt.texture_names(parts).index(TEX)
    flyt.add_texture(parts, 'White1x1^r')
    m = next(p for t, p in parts if t == 'mat1')
    for name, off in flyt.materials(parts):
        if name in ('P_T', 'P_R', 'P_B', 'P_L'):
            m[off + 36:off + 40] = b'\xff\xff\xff\x00'
    mi = flyt.add_material(parts, _textured_material('P_RoundCursor', ti))
    i = flyt.find(parts, 'pic1', 'P_T')
    top = parts[i][1]
    top[:4] = bytes.fromhex('0100ff04')
    flyt.set_translate(top, 0.0, 0.0, 0.0)
    flyt.set_size(top, float(W), float(H))
    top[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = OLD_GRADIENT
    pack_into('<H', top, flyt.MATERIAL, mi)
    top[flyt.MATERIAL + 2] = 1                              # one texture -> one UV set
    del top[flyt.UVS + 32:]
    flyt.set_uvs(top, 0, 0, 1, 0, 0, 1, 1, 1)
    assert parts[i + 1][0] == 'usd1'
    del parts[i + 1]
    for name, vtx in EDGE_VTX.items():
        p = flyt.pane(parts, name, ('pic1',))
        p[0] &= ~1
        p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = vtx
    return usd.edit_layout(flyt.rebuild(lyt, parts), {n: usd.bind([0]) for n in EDGE_VTX})


def slider_cursor(lyt):
    parts = flyt.parts(lyt)
    m = next(p for t, p in parts if t == 'mat1')
    off = dict(flyt.materials(parts))['P_Cursor']
    m[off + 36:off + 44] = NS1_CYAN + b'\x00' + NS1_CYAN + b'\xff'
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_Cursor': usd.bind([0])})


# ---- the rotating rainbow (v222) ------------------------------------------------------------------
# The overlay shaders cannot turn a texture under a mask the way Cursor3 does, so the rainbow runs
# through the vertex colours: over a LOOP_FRAMES loop each corner takes the rainbow colour at its
# own angle minus the turn (same table, period and clockwise sense as the system cursor). The
# stock alpha pulse goes (the successor's ring does not pulse).
RAINBOW_KEY_STEP = 5               # degrees between keys (hermite, slopes from neighbours)
CORNERS = (('TL', 225), ('TR', 315), ('BL', 135), ('BR', 45))   # FLVC vertex order, angle (y down)


def _rainbow_at(deg):
    from .cursor import RAINBOW
    a = (deg % 360) / 10
    i = int(a) % 36
    f = a - int(a)
    c0, c1 = RAINBOW[i], RAINBOW[(i + 1) % 36]
    return [c0[k] + (c1[k] - c0[k]) * f for k in range(3)]


def rainbow_entry(pane, frames):
    """FLVC entry: the four vertex colours (RGB) of `pane` turning once per `frames`."""
    from ..formats import flan
    n = 360 // RAINBOW_KEY_STEP
    dt = frames / n
    curves = []
    for v, (_, angle) in enumerate(CORNERS):
        cols = [_rainbow_at(angle - k * RAINBOW_KEY_STEP) for k in range(n + 1)]
        for ch in range(3):
            keys = []
            for k in range(n + 1):
                prev, nxt = cols[(k - 1) % n][ch], cols[(k + 1) % n][ch]
                keys.append((k * dt, float(cols[k][ch]), (nxt - prev) / (2 * dt)))
            curves.append(flan.hermite_curve(4 * v + ch, keys))
    return flan.entry(pane, [flan.tag(b'FLVC', curves)])


def rainbow_wait(anim, pane, frames=None):
    """A Wait animation with `pane`'s rainbow and without the panes' alpha pulse."""
    from ..formats import flan
    from .cursor import LOOP_FRAMES
    frames = frames or LOOP_FRAMES
    pai, table, ents = flan.entries(anim)
    keep = []
    for e in ents:
        if e[29] == 0 and b'FLVC' in e[:64]:
            continue                                      # pane alpha pulse
        keep.append(e)
    out = flan.with_entries(anim, pai, table, keep + [rainbow_entry(pane, frames)])
    return flan.set_frame_count(out, frames)


def slider_rainbow(lyt):
    """MinSliderCursor: the knob ring white and off the accent binding (C_W 92 would multiply the
    rainbow by the accent); the vertex colours carry the rainbow."""
    parts = flyt.parts(lyt)
    m = next(p for t, p in parts if t == 'mat1')
    off = dict(flyt.materials(parts))['P_Cursor']
    m[off + 36:off + 44] = b'\xff\xff\xff\x00\xff\xff\xff\xff'
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_Cursor': usd.bind([0])})

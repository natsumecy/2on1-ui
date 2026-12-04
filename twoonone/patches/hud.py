"""Top-of-screen HUD (HOME ResidentMenu, lock screen, long-press menu MiniSet): clock, battery
digits, charging bolt.

Clock (HudTime): the digit atlas OceanFontNumL^d is 2x (28 x 480) but the digit cells stay 14
wide, and the 1x colon gets blurry under N_Root's 1.08 scale. Digit parts are made 2 px wider
(x 16/14, in HudTime only so the battery % keeps its own), the digit pitch tightens so each gap
shrinks by 2 px, and the colon is redrawn at 2x (16 x 56 BC4). MiniSet still has the stock 1x
digits and gets the HOME atlas.

Battery digits (HudBatteryNum): the same 16-wide digit box; the pitch stays 14.

Charging bolt (BatteryConsole): bound like the battery outline P_Ico00 (white in dark, dark grey
in light) instead of a fixed white. On HOME its masks take the HOME background colour: palette 8
x vertex 0.92 = dark (29, 29, 32) / light (235, 235, 232).
"""
from struct import pack_into, unpack_from

import numpy as np

from ..formats import bntx, flyt, texcodec, usd

DIGIT_X = {'L_GTNum_00': -66.0, 'L_GTNum_01': -52.0, 'L_GTNum_02': -22.0, 'L_GTNum_03': -8.0}
COLON_X = -39.0                    # P_Colon sits at +2 inside N_Mark: centre -37, 15 from each neighbour
DIGIT_SX = 16 / 14
NUM_ATLAS, COLON = 'OceanFontNumL^d', 'OceanFontColonM^s'


def _scale_x(p, sx):
    _, sy = unpack_from('<2f', p, flyt.SCALE)
    pack_into('<2f', p, flyt.SCALE, sx, sy)


def clock_layout(lyt):
    parts = flyt.parts(lyt)
    for t, p in parts:
        if t not in ('prt1', 'pan1'):
            continue
        name = flyt.pane_name(p)
        if name in DIGIT_X:
            _, y, z = flyt.translate(p)
            flyt.set_translate(p, DIGIT_X[name], y, z)
            _scale_x(p, DIGIT_SX)
        elif name == 'N_Mark':
            _, y, z = flyt.translate(p)
            flyt.set_translate(p, COLON_X, y, z)
    return flyt.rebuild(lyt, parts)


def colon_2x():
    """Two 3.6-radius dots at 2x on a 16 x 56 cell, 8x supersampled."""
    ss, w, h = 8, 16, 56
    yy, xx = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (xx + .5) / ss, (yy + .5) / ss
    r, m = 3.6, np.zeros(x.shape)
    for cy in (19.0, 37.0):
        m = np.maximum(m, np.clip(r - np.hypot(x - 9.0, y - cy) + .5, 0, 1))
    return (m.reshape(h, ss, w, ss).mean((1, 3)) * 255 + .5).astype(np.uint8)


def clock_textures(home_bntx=None):
    """bntx.repack replacements: the 2x colon, plus HOME's 2x digit atlas when `home_bntx` is given."""
    rep = {COLON: (texcodec.bc4(colon_2x(), 4), 16, 56, 2, None, None)}
    if home_bntx is not None:
        t = bntx.texture(home_bntx, NUM_ATLAS)
        assert (t['w'], t['h']) == (28, 480)
        rep[NUM_ATLAS] = (bntx.raw(home_bntx, t), 28, 480, t['layout'] & 7, None, None)
    return rep


def battery_digits(lyt):
    parts = flyt.parts(lyt)
    for t, p in parts:
        if t == 'prt1' and flyt.pane_name(p).startswith('L_GTNum_'):
            _scale_x(p, DIGIT_SX)
    return flyt.rebuild(lyt, parts)


# ---- charging bolt ----------------------------------------------------------------------------

MASK_VTX = bytes([235, 235, 232, 255] * 4)
HOME_BG_ID = 8
MASKS = ('P_ChargeMask', 'P_GaugeEdgeMask')


def charge_bolt(lyt, home_masks):
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Ico00')
    assert parts[i + 1][0] == 'usd1'
    outline = usd.parse(bytes(parts[i + 1][1]))
    out = usd.edit_layout(lyt, {'P_Charge': lambda e: [list(x) for x in outline]})
    if not home_masks:
        return out
    out = usd.edit_layout(out, {m: usd.bind([HOME_BG_ID]) for m in MASKS})
    parts = flyt.parts(out)
    n = 0
    for t, p in parts:
        if t == 'pic1' and flyt.pane_name(p) in MASKS:
            assert bytes(p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 4]) == b'\x1c\x1c\x1c\xff'
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = MASK_VTX
            n += 1
    assert n == 2
    return flyt.rebuild(out, parts)


# ---- base layout (before the clock / digit work above) ----------------------------------------

HUD_POS = {'L_BatteryNum': (-6.0, 1.0), 'L_Time': (0.0, 1.0)}
NUM_SCALE = 1.08                   # battery % block
PER_SCALE = 0.9692307710647583     # the % sign inside it
PER_Y = {'home': -3.68461537361145, 'lock': -2.7586894035339355}


def hud_layout(lyt):
    """Hud: battery % and clock 1 px up, the battery % 6 px left of stock."""
    parts = flyt.parts(lyt)
    for name, (x, y) in HUD_POS.items():
        p = flyt.pane(parts, name, ('prt1',))
        flyt.set_translate(p, x, y, flyt.translate(p)[2])
    return flyt.rebuild(lyt, parts)


def battery_num_layout(lyt, per_y):
    """HudBatteryNum: the block 1.08x, the % sign scaled back (0.97) and lowered to the digit
    baseline (per_y), digits at full height (stock 0.95)."""
    parts = flyt.parts(lyt)
    root = flyt.pane(parts, 'N_Root', ('pan1',))
    pack_into('<2f', root, flyt.SCALE, NUM_SCALE, NUM_SCALE)
    per = flyt.pane(parts, 'P_Per', ('pic1',))
    x, _, z = flyt.translate(per)
    flyt.set_translate(per, x, per_y, z)
    pack_into('<2f', per, flyt.SCALE, PER_SCALE, PER_SCALE)
    for t, p in parts:
        if t == 'prt1' and flyt.pane_name(p).startswith('L_GTNum_'):
            sx, _ = unpack_from('<2f', p, flyt.SCALE)
            pack_into('<2f', p, flyt.SCALE, sx, 1.0)
    return flyt.rebuild(lyt, parts)


def time_layout(lyt):
    """HudTime: the clock 1.08x (like the battery % block)."""
    parts = flyt.parts(lyt)
    pack_into('<2f', flyt.pane(parts, 'N_Root', ('pan1',)), flyt.SCALE, NUM_SCALE, NUM_SCALE)
    return flyt.rebuild(lyt, parts)


# white textures the first theme tool rewrote (info flags 0x01, access 0x20; stock 0x09 / 0x21)
TOOL_FLAGGED = {'home': 'White1x1A128^s', 'lock': 'White1x1^s'}


def white_texture_flags(b, screen):
    return bntx.set_header(b, TOOL_FLAGGED[screen], flags=0x01, access=0x20)


DIGIT_SX_FINAL = 15 / 14           # v155: digits 15 px wide (HOME and the long-press menu)


def digit_width(lyt, sx=DIGIT_SX_FINAL):
    """Every L_GTNum_ digit part at horizontal scale sx."""
    parts = flyt.parts(lyt)
    for t, p in parts:
        if t == 'prt1' and flyt.pane_name(p).startswith('L_GTNum_'):
            _scale_x(p, sx)
    return flyt.rebuild(lyt, parts)

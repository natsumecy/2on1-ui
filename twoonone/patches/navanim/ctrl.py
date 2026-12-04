"""NS2 controller-icon KeyDecide ported to NS1 RdtBtnCtrl.

NS2 (LCmnBtnPartsAppletCtrl.buil, KeyDecide, 20 frames), y up:
  N_AnchorPoint at (-9,-28) (the Joy-Con's lower end) rotates the whole icon:
    0 (out slope -0.138/f) -> -0.209 rad @5 (in slope +0.108) hold @10 -> +0.087 @15 -> 0 @20.
  P_Bar 48x5 inside N_Rotate (45deg), i.e. parallel to the Joy-Con, offset along its normal
    9 -> 16 (@15) -> 15 (@20) while alpha 0 -> 1 (f10-15). It stays (Reset fades it out).
NS1: P_Form sits in N_pict (texel units, N_ScaleTest 0.833 above). N_pict gets rotZ plus tx/ty
keys that put the pivot on the Joy-Con's lower end; P_Bar is a new child pic of N_pict using a
capsule drawn next to the icon in RdtIcoCtrl_00^s (enlarged 64x56 -> 128x128).
"""
from struct import pack_into
import math

import numpy as np

from ...config import inp as _inp
from ...formats import flan, flyt
from .common import add_to_group, box_uv, curve, entry, ev, tag

TEX = 'RdtIcoCtrl_00^s'
ATW = ATH = 128
K = 0.92                                     # NS1 texel per NS2 unit (Joy-Con length 58 / 63.6)
CENTRE = (31.14 - 32, -(27.79 - 28))         # NS2 icon centre in N_pict coords (y up)
PIVOT = (22.86 - 32, -(53.55 - 28))          # NS2 (-9,-28) in N_pict coords
BAR_BOX = (16, 72, 112, 82)                  # capsule 96x10 in the atlas (48:5)
HOLD_END, TOTAL = 40, 44


ROT = curve([0, 0, 5, 5, 10, 10, 15, 15, 20, 20],
            [0, 0, 0, -0.138, -0.209, 0.108, -0.209, 0, -0.209, 0, -0.209, 0.152, 0.087, 0, 0.087, -0.017, 0, -0.017, 0, 0])
BAR_D = curve([10, 15, 20], [9, 0, 16, 0, 15, 0])

def keys_of(fn, frames, step=1e-3):
    out = []
    for f in frames:
        sl = (fn(f + step) - fn(f - step)) / (2 * step) if frames[0] < f < frames[-1] else 0.0
        out.append((float(f), fn(f), sl))
    return out

def swing(f):
    return ev(ROT, f)

def pict_tracks():
    """rotZ (deg) about PIVOT: N_pict t = p - R(th) p"""
    fr = list(range(0, 21))
    px, py = PIVOT
    tx = lambda f: px - (math.cos(swing(f)) * px - math.sin(swing(f)) * py)
    ty = lambda f: py - (math.sin(swing(f)) * px + math.cos(swing(f)) * py)
    rz = lambda f: math.degrees(swing(f))
    out = [keys_of(tx, fr), keys_of(ty, fr), keys_of(rz, fr)]
    w0 = -0.138                                   # segment 0..5 leaves frame 0 at this rad/frame
    out[0][0] = (0.0, 0.0, py * w0); out[1][0] = (0.0, 0.0, -px * w0); out[2][0] = (0.0, 0.0, math.degrees(w0))
    return out

BAR_DIR = (-math.sin(math.pi / 4), math.cos(math.pi / 4))

def bar_pos(f):
    d = ev(BAR_D, f) * K
    return CENTRE[0] + d * BAR_DIR[0], CENTRE[1] + d * BAR_DIR[1]

# ---------- texture ----------
def atlas():
    a = np.zeros((ATH, ATW))
    a[:56, :64] = np.load(_inp('RdtIcoCtrl_00.npy')) / 255.0
    x0, y0, x1, y1 = BAR_BOX; SS = 8
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h * SS, 0:w * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS; r = h / 2
    cx = np.clip(X, r, w - r)
    m = ((X - cx) ** 2 + (Y - r) ** 2 <= r * r).astype(float)
    a[y0:y1, x0:x1] = m.reshape(h, SS, w, SS).mean((1, 3))
    return (a * 255 + 0.5).astype(np.uint8)

def set_uv(p, x0, y0, x1, y1):
    box_uv(p, x0, y0, x1, y1, ATW)

# ---------- layout ----------
def rewrite_layout(data):
    parts = flyt.parts(data)
    i = flyt.find(parts, 'pic1', 'P_Form'); form = parts[i][1]
    assert len(form) == 128 and parts[i + 1][0] == 'usd1'
    set_uv(form, 0, 0, 64, 56)
    bar = bytearray(form); bar[4:28] = b'P_Bar'.ljust(24, b'\0')
    bar[2] = 0                                                   # alpha 0 until the animation shows it
    bx, by = bar_pos(0)
    pack_into('<3f', bar, 36, bx, by, 0); pack_into('<3f', bar, 48, 0, 0, 45.0)
    pack_into('<2f', bar, 68, 48 * K, 5 * K); set_uv(bar, *BAR_BOX)
    parts[i + 2:i + 2] = [('pic1', bar)]                         # drawn right after the Joy-Con
    add_to_group(parts, ['P_Bar'])
    return flyt.rebuild(data, parts)

# ---------- animation ----------


def bar_tracks():
    fr = list(range(10, 21))
    tx = keys_of(lambda f: bar_pos(f)[0], fr); ty = keys_of(lambda f: bar_pos(f)[1], fr)
    alpha = [(0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (15.0, 255.0, 0.0), (float(HOLD_END), 255.0, 0.0), (float(HOLD_END), 0.0, 0.0)]
    return tx, ty, alpha

def rewrite_effect(data):
    pai, table, entries = flan.entries(data)
    out = [e for e in entries if flyt.c_string(e) != 'N_pict']
    tx, ty, rz = pict_tracks()
    out.append(entry('N_pict', [tag(b'FLPA', [(0, tx), (1, ty), (5, rz)])]))
    btx, bty, ba = bar_tracks()
    out.append(entry('P_Bar', [tag(b'FLPA', [(0, btx), (1, bty)]), tag(b'FLVC', [(16, ba)])]))
    return flan.set_frame_count(flan.with_entries(data, pai, table, out), TOTAL)

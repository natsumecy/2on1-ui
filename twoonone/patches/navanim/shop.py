"""NS2 shop-icon KeyDecide ported to NS1 RdtBtnShop.

NS2 (LCmnBtnPartsAppletShop.buil, KeyDecide, 20 frames):
  N_AnchorPoint rotZ, pivot 28 units above the icon centre (= top of the handle):
    0 (out slope -0.256 rad/f) -> -0.349 @3 -> +0.262 @10 -> -0.087 @15 -> 0 @20   (a swing)
  P_Fill width (stepped) 0 @6, 10 @7, 19 @8, 26 @9, 34 @10, 45 @11 (x from -22, h 35): a left-to-right
  fill wipe of the bag body; at frame 11 P_IconFix switches to the filled icon.
NS1: P_Pict rotates about its own centre, so the pivot is emulated with per-frame tx/ty keys.
Fill frames are full images (child pics of P_Pict, cycled with FLVI; P_Pict's own alpha drops to 0
meanwhile - its children do not inherit alpha - so no outline edge shows through the fill) in an atlas that
replaces RdtIcoShop^s (64x56 -> 128x256, slot 0 = untouched outline icon).
"""
from struct import pack_into, unpack_from
import math

import numpy as np

from ...config import inp as _inp
from ...formats import flan, flyt
from .common import add_to_group, entry, ev, tag, vis_keys

TEX = 'RdtIcoShop^s'
W, H = 64, 56
ATW, ATH = 128, 256
PIVOT = 23.0                    # P_Pict centre (row 28) -> handle top (row 5)
S = 0.78                        # NS1 texel per NS2 unit (bag 54 -> 42 wide)
HOLD_END, TOTAL = 40, 44

# ---------- swing ----------
ROT_KEYS = [(0, 0.0, -0.256), (3, -0.349, 0.0), (10, 0.262, 0.0), (15, -0.087, 0.0), (20, 0.0, 0.0)]


def theta(f):
    return ev(ROT_KEYS, f)

def swing_tracks():
    """rotZ in degrees plus pivot compensation; y up, positive = counter-clockwise"""
    rot = [(k[0], math.degrees(k[1]), math.degrees(k[2])) for k in ROT_KEYS]
    fs = range(0, 21)
    def keys(fn):
        v = [fn(theta(f)) for f in fs]
        e = 1e-3
        sl = [(fn(theta(f + e)) - fn(theta(f - e))) / (2 * e) if 0 < f < 20 else 0.0 for f in fs]
        return [(float(f), v[i], sl[i]) for i, f in enumerate(fs)]
    tx = keys(lambda a: PIVOT * math.sin(a))
    ty = keys(lambda a: PIVOT - PIVOT * math.cos(a))
    tx[0] = (0.0, 0.0, PIVOT * -0.256); ty[0] = (0.0, 0.0, 0.0)
    return tx, ty, rot

# ---------- fill frames ----------
def outline_icon():
    return np.load(_inp('shop_ns1.npy')).astype(float) / 255.0

def body_hole(o):
    """pixels inside the bag body: flood from the body centre over not-fully-opaque pixels"""
    free = o < 0.98
    seen = np.zeros_like(free); st = [(30, 32)]
    while st:
        y, x = st.pop()
        if not (0 <= y < H and 0 <= x < W) or seen[y, x] or not free[y, x]: continue
        seen[y, x] = True
        st += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    assert not seen[0].any() and not seen[:, 0].any() and seen.sum() < 0.6 * W * H
    return seen.astype(float)

def bbox_x(o):
    xs = np.nonzero((o > 0.5).any(0))[0]; return xs.min(), xs.max()

def edge_x(o, w):
    """NS2 fill right edge (x from -22, width w) mapped into NS1 texels"""
    x0, x1 = bbox_x(o); c2 = 39.5                       # NS2 bag bbox 13..66
    return (x0 + x1 + 1) / 2 + (40 - 22 + w - c2 - 0.5) * S

WIPES = [10, 19, 26, 34]                                # frames 7..10
def targets():
    o = outline_icon(); hole = body_hole(o)
    xs = np.arange(W) + 0.5
    out = []
    for w in WIPES:
        cov = np.clip(edge_x(o, w) - (xs - 0.5), 0, 1)[None, :]
        out.append(np.maximum(o, hole * cov))
    out.append(np.maximum(o, hole))                     # frame 11+: filled icon
    return o, out

def overlay(o, t):
    """fill-only image f such that f over o == t"""
    return np.where(o < 0.999, np.clip((t - o) / np.maximum(1 - o, 1e-6), 0, 1), 0)

def atlas():
    o, ts = targets()
    a = np.zeros((ATH, ATW))
    imgs = [o] + ts                                     # full frames; P_Pict's own image is hidden meanwhile
    for i, im in enumerate(imgs):
        x, y = (i % 2) * 64, (i // 2) * 64
        a[y:y + H, x:x + W] = im
    return (a * 255 + 0.5).astype(np.uint8)

CELLS = 1 + len(WIPES) + 1
TIMELINE = [(0, 0), (7, 1), (8, 2), (9, 3), (10, 4), (11, 5), (HOLD_END, 0)]

# ---------- layout ----------
def set_uv(p, i):
    x, y = (i % 2) * 64, (i // 2) * 64
    pack_into('<8f', p, 96, *(v for v in (x / ATW, y / ATH, (x + W) / ATW, y / ATH,
                                          x / ATW, (y + H) / ATH, (x + W) / ATW, (y + H) / ATH)))

def cell_name(c):
    return f'P_ShopFill{c}'

def rewrite_layout(data):
    parts = flyt.parts(data)
    i = flyt.find(parts, 'pic1', 'P_Pict'); pict = parts[i][1]
    assert len(pict) == 128 and unpack_from('<H', pict, 94)[0] == 1
    assert [t for t, _ in parts[i:i + 2]] == ['pic1', 'usd1']
    if parts[i + 2][0] != 'pas1':                        # give P_Pict a child list
        parts[i + 2:i + 2] = [('pas1', bytearray()), ('pae1', bytearray())]
    set_uv(pict, 0)
    new = []
    for c in range(1, CELLS):
        p = bytearray(pict); p[4:28] = cell_name(c).encode().ljust(24, b'\0'); p[0] &= ~1
        pack_into('<3f', p, 36, 0, 0, 0); pack_into('<3f', p, 48, 0, 0, 0); pack_into('<2f', p, 60, 1, 1)
        set_uv(p, c); new.append(('pic1', p))
    parts[i + 3:i + 3] = new                             # first children of P_Pict: swing with it
    add_to_group(parts, [cell_name(c) for c in range(1, CELLS)])
    return flyt.rebuild(data, parts)

# ---------- animation ----------

def rewrite_effect(data):
    pai, table, entries = flan.entries(data)
    tx, ty, rot = swing_tracks()
    out = [e for e in entries if flyt.c_string(e) != 'P_Pict']
    alpha = [(0.0, 255.0, 0.0), (7.0, 255.0, 0.0), (7.0, 0.0, 0.0), (float(HOLD_END), 0.0, 0.0), (float(HOLD_END), 255.0, 0.0)]
    out.append(entry('P_Pict', [tag(b'FLPA', [(0, tx), (1, ty), (5, rot)]), tag(b'FLVC', [(16, alpha)])]))
    for c in range(1, CELLS):
        out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.set_frame_count(flan.with_entries(data, pai, table, out), TOTAL)

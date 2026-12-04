"""NS2 power (Sleep) icon KeyDecide ported to NS1 RdtBtnPow.

NS2 (LCmnBtnPartsAppletSleep.buil, KeyDecide, 15 frames), y up:
  N_Bg (the ring) scale 1.1 (f0-5) -> 1.0 (f10); its top gap is closed by P_03 (a full ring) whose
    alpha goes 1 -> 0 over f10-15 (the gap opens).
  The bar (P_IconFix01 inside S_03) sits 13 lower (inside the ring) until f10, then shoots up
    13 to its rest position by f15 (out slope 7.5/f).  f15: static icon.
NS1: ring and bar are split out of the current RdtIcoPwrForm^s; the closed ring adds an annulus
segment over the gap. Frames go into a 4x4 atlas of 64x64 cells.
"""

import numpy as np

from ...config import inp as _inp
from ...formats import flan, flyt
from .common import cell_layout, curve, ev, grid_uv, icon_cell, vis_keys

TEX = 'RdtIcoPwrForm^s'
CELL, OFF = 64, 4
SS = 8
K = 0.78
ICON_C = (32.0, 27.4)                    # NS1 texture coords of the NS2 icon centre (scale pivot)


SCALE = curve([0, 5, 5, 10, 10], [1.1, 0, 1.1, 0, 1.1, -0.02, 1.0, -0.02, 1.0, 0])
GAP_A = curve([10, 15, 15], [1, 0, 0, -0.2, 0, 0])
GAP_OPEN = curve([10, 15, 15], [0, 0, 0, 0, 0, 0])
BAR_Y = curve([0, 10, 10, 15], [0, 0, 0, 0, 0, 7.522, 13, 0])       # S_03 y; bar = -13 + this

def _bar_mask(o, seed=(8, 31)):
    """Pixels connected to the bar (any coverage > 0, 4-neighbour) above the ring's centre: the
    bar with its anti-aliased edge columns, whatever the icon's exact column range."""
    m = np.zeros(o.shape, bool)
    todo = [seed]
    while todo:
        y, x = todo.pop()
        if not (0 <= y < 28 and 0 <= x < o.shape[1]) or m[y, x] or o[y, x] <= 0:
            continue
        m[y, x] = True
        todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    return m

def parts():
    o = np.load(_inp('RdtIcoPwrForm.npy')).astype(np.float32) / 255
    m = _bar_mask(o)
    bar = np.where(m, o, 0).astype(np.float32); ring = np.where(m, 0, o).astype(np.float32)
    ys, xs = np.nonzero(ring > 0.5)
    cx = (xs.min() + xs.max() + 1) / 2; r_out = (xs.max() + 1 - xs.min()) / 2
    cy = ys.max() + 1 - r_out
    w = (np.nonzero(ring[int(cy)] > 0.5)[0]); stroke = (w[w < cx].max() + 1 - w.min())
    return o, ring, bar, (cx, cy, r_out, stroke)

def gap_fill():
    """annulus segment covering the ring's top gap (supersampled)"""
    o, ring, bar, (cx, cy, ro, st) = parts()
    yy, xx = np.mgrid[0:56 * SS, 0:64 * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS
    d = np.hypot(X - cx, Y - cy)
    ann = ((d <= ro) & (d >= ro - st)).astype(np.float32).reshape(56, SS, 64, SS).mean((1, 3))
    region = np.zeros_like(ann); region[:int(cy) - 4, int(cx) - 12:int(cx) + 12] = 1
    return np.clip(ann * region - ring, 0, 1)          # ring + gap == max(ring, annulus)

def sample(img, X, Y):
    h, w = img.shape
    x = X - 0.5; y = Y - 0.5
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    p = np.pad(img, 1)
    at = lambda yy, xx: p[np.clip(yy + 1, 0, h + 1), np.clip(xx + 1, 0, w + 1)]
    return ((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy)
            + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)

def render(f, gap_curve=None):
    o, ring, bar, _ = parts(); gap = gap_fill()
    s = ev(SCALE, f); ga = ev(GAP_A if gap_curve is None else gap_curve, f); dy = (13 - ev(BAR_Y, f)) * K       # bar moved down dy texels
    yy, xx = np.mgrid[0:CELL * SS, 0:CELL * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS - OFF
    RX = ICON_C[0] + (X - ICON_C[0]) / s; RY = ICON_C[1] + (Y - ICON_C[1]) / s
    over = lambda a, b: a + b * (1 - a)
    a = sample(ring, RX, RY)
    a = a + sample(gap, RX, RY) * ga
    a = over(a, sample(bar, X, Y - dy))
    a = a.reshape(CELL, SS, CELL, SS).mean((1, 3))
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

def original_cell():
    return icon_cell('RdtIcoPwrForm.npy', OFF)

FRAMES = list(range(5, 15))                       # 1-5 identical (cell of frame 5)
def cell_of(f):
    if f <= 0 or f >= 15: return 0
    return FRAMES.index(max(f, 5)) + 1
NCELL = len(FRAMES) + 1
TIMELINE = [(f, cell_of(f)) for f in range(0, 16)]

def cells(gap_curve=None):
    return [original_cell()] + [render(f, gap_curve) for f in FRAMES]

def atlas(gap_curve=None):
    """gap_curve: alpha of the ring's top gap fill over time (GAP_OPEN keeps it open, v174)."""
    a = np.zeros((CELL * 4, CELL * 4), np.uint8)
    for i, c in enumerate(cells(gap_curve)):
        a[(i // 4) * CELL:(i // 4 + 1) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL] = c
    return a

def cell_name(c):
    return f'P_PowCell{c:02d}'

def rewrite_layout(data):
    return cell_layout(data, 'P_Pict_00', [cell_name(c) for c in range(1, NCELL)], lambda p, i: grid_uv(p, i, 4, 4), 'pic1')

def rewrite_effect(data):
    """drop the stock squash/fade (P_Pict_00) and glow ring (P_Pict_01)"""
    pai, table, entries = flan.entries(data)
    out = [e for e in entries if flyt.c_string(e) not in ('P_Pict_00', 'P_Pict_01')]
    out.append(flan.flvi('P_Pict_00', vis_keys(TIMELINE, 0)))
    for c in range(1, NCELL):
        out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.with_entries(data, pai, table, out)

"""NS2 album-icon KeyDecide ported to NS1 RdtBtnPvr.

NS2 (LCmnBtnPartsAppletAlbum.buil, KeyDecide, 20 frames), decoded geometry (y up, units = NS2 px):
  N_IconPane 59x42, origin bottom-left at (-29.5,-22); scale 0.7->1 (f0-5), rot 3deg->10deg (f5) hold,
    ->0 (f15). Children positioned from its bottom-left corner.
  Photo frame (P_BgFill/Ent and the back copy P_BgFillLineBack/Ent): rect 53x36 at (3,2.5),
    grown by g (0.7->3, f0-5): outer 53+2g, stroke g+2 (rest: 59x42, stroke 5).
  Back frame rotates about its bottom-left corner 0 -> -18deg (f5) hold -> 0 (f15); the front
    photo's dark fill hides the overlap.
  Mountains (N_Img, bottom at y=4, x centre 29.5): white arches LineL (x-7) / LineR (x+8),
    dark inner arches FgFillL / FillR, dark FillC (x+1) with a white dot LineC on top; all grown by 1.
    f0-10 the arches widen (stroke constant), LineC shrinks away; f10-13 the white arches swell to
    35x35 and fill the photo, f14 the photo turns white, f15 the static filled icon takes over.
NS1: every frame is pre-rendered into a 4x4 atlas of 64x64 cells replacing RdtIcoPvr_00^s,
cycled with FLVI in RdtBtnPvr_Effect (like the news icon).
"""
import math

import numpy as np

from ...formats import flan, flyt
from .common import cell_layout, curve, ev, grid_uv, icon_cell, vis_keys

TEX = 'RdtIcoPvr_00^s'
CELL, OFF, CELLS = 64, 4, 16
SS = 8
S = 0.77                                   # NS1 texel per NS2 unit
C1 = (28.0, 29.0)                          # NS1 texture coords of the NS2 frame centre (0,-1)
HOLD_END, TOTAL = 40, 44

# ---------- NS2 curves: (frame, value, slope) pairs, consecutive pairs = hermite segments ----------


ROT = curve([0, 0, 5, 5, 10, 10, 15, 15], [0.052, 0, 0.052, 0.024, 0.175, 0.024, 0.175, 0, 0.175, 0, 0.175, -0.035, 0, -0.035, 0, 0])
SCALE = curve([0, 5], [0.7, 0, 1.0, 0])
GROW = curve([0, 5], [0.7, 0, 3.0, 0])
BACK = curve([0, 0, 5, 5, 10, 10, 15, 15], [0, 0, 0, -0.063, -0.314, -0.063, -0.314, 0, -0.314, 0, -0.314, 0.063, 0, 0.063, 0, 0])
lin = lambda a, b, c=None: (curve([0, 0, 10, 10], [a, 0, a, (b - a) / 10, b, (b - a) / 10, b, 0]) if c is None else
                            curve([0, 0, 10, 10, 13, 13], [a, 0, a, (b - a) / 10, b, (b - a) / 10, b, (c - b) / 3, c, (c - b) / 3, c, 0]))
FILL_L = (lin(9, 14), lin(20.5, 23))
FILL_R = (lin(6, 12), lin(13.5, 16))
FILL_C_H = lin(9.5, 12)
DOT = (lin(4, 0), lin(1, 0))               # LineC size, grow
LINE_L = (lin(19, 24, 35), lin(25.5, 28, 35))
LINE_R = (lin(17, 22, 35), lin(18.5, 21, 34))

def state(f):
    return dict(rot=ev(ROT, f), s=ev(SCALE, f), g=ev(GROW, f), back=ev(BACK, f),
                fl=[ev(c, f) for c in FILL_L], fr=[ev(c, f) for c in FILL_R], fc=ev(FILL_C_H, f),
                dot=[ev(c, f) for c in DOT], ll=[ev(c, f) for c in LINE_L], lr=[ev(c, f) for c in LINE_R],
                white=f >= 14)

REST = dict(rot=0.0, s=1.0, g=3.0, back=0.0, fl=[9, 20.5], fr=[6, 13.5], fc=9.5, dot=[4, 1],
            ll=[19, 25.5], lr=[17, 18.5], white=False)
FILLED = dict(REST, fl=[14, 23], fr=[12, 16], fc=12, dot=[0, 0], ll=[35, 35], lr=[35, 34], white=True)

# ---------- shapes (local N_IconPane coords, y up) ----------
def rrect(x, y, x0, y0, x1, y1, r):
    r = max(min(r, (x1 - x0) / 2, (y1 - y0) / 2), 1e-3)
    dx = np.maximum(np.maximum(x0 + r - x, x - (x1 - r)), 0)
    dy = np.maximum(np.maximum(y0 + r - y, y - (y1 - r)), 0)
    inside = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
    return inside & (dx * dx + dy * dy <= r * r)

def arch(x, y, cx, w, h, grow=1.0):
    """capsule-topped column standing on y=4"""
    hw = w / 2 + grow; top = 4 + h + grow
    body = (np.abs(x - cx) <= hw) & (y >= 4 - grow) & (y <= top - hw)
    cap = (x - cx) ** 2 + (y - (top - hw)) ** 2 <= hw * hw
    return body | (cap & (y <= top))

def frame_parts(x, y, g):
    outer = rrect(x, y, 3 - g, 2.5 - g, 56 + g, 38.5 + g, 1.5 + g)
    hole = rrect(x, y, 5, 4.5, 54, 36.5, 0.5)
    return outer, outer & ~hole

def render(st, W=CELL, H=CELL):
    yy, xx = np.mgrid[0:H * SS, 0:W * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS - OFF
    nx = (X - C1[0]) / S; ny = -(Y - C1[1]) / S - 1             # NS2 coords, y up, centre (0,0)
    px, py = nx + 29.5, ny + 22                                # relative to N_IconPane origin
    c, s_ = math.cos(-st['rot']), math.sin(-st['rot'])
    lx = (c * px - s_ * py) / st['s']; ly = (s_ * px + c * py) / st['s']
    a = np.zeros(lx.shape)
    def paint(m, v): a[m] = v
    # back photo, rotated about its bottom-left corner (3, 2.5)
    c2, s2 = math.cos(-st['back']), math.sin(-st['back'])
    bx = c2 * (lx - 3) - s2 * (ly - 2.5) + 3; by = s2 * (lx - 3) + c2 * (ly - 2.5) + 2.5
    paint(frame_parts(bx, by, st['g'])[1], 1)
    outer, ring = frame_parts(lx, ly, st['g'])
    paint(outer, 0)                                            # front photo body
    if st['white']: paint(outer, 1)
    ix = 29.5
    paint(arch(lx, ly, ix - 7, *st['ll']), 1)
    paint(arch(lx, ly, ix + 8, *st['lr']), 1)
    paint(arch(lx, ly, ix - 7, *st['fl']), 0)
    paint(arch(lx, ly, ix + 8, *st['fr']), 0)
    fc_top = 4 + st['fc'] + 1
    paint((np.abs(lx - (ix + 1)) <= 5) & (ly >= 3) & (ly <= fc_top), 0)
    r = st['dot'][0] / 2 + st['dot'][1]
    if r > 0: paint((lx - (ix + 1)) ** 2 + (ly - (fc_top + 1)) ** 2 <= r * r, 1)
    paint(ring, 1)
    a = a.reshape(H, SS, W, SS).mean((1, 3))
    return (a * 255 + 0.5).astype(np.uint8)

# ---------- atlas ----------
def original_cell():
    return icon_cell('RdtIcoPvr_00.npy', OFF)

def cells():
    return [original_cell()] + [render(state(f)) for f in range(1, 15)] + [render(FILLED)]

TIMELINE = [(0, 0)] + [(f, f) for f in range(1, 16)] + [(HOLD_END, 0)]

def atlas():
    a = np.zeros((CELL * 4, CELL * 4), np.uint8)
    for i, c in enumerate(cells()):
        a[(i // 4) * CELL:(i // 4 + 1) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL] = c
    return a

# ---------- layout ----------
def cell_name(c):
    return f'P_AlbumCell{c:02d}'

def rewrite_layout(data):
    return cell_layout(data, 'P_Pict_00', [cell_name(c) for c in range(1, CELLS)], lambda p, i: grid_uv(p, i, 4, 4), 'pae1', group_pict=True)

# ---------- animation ----------

def rewrite_effect(data):
    """drop the stock tilt (N_00/N_02 rotZ) and colour flash (N_01 alpha), add the frame cycling"""
    pai, table, entries = flan.entries(data)
    out = []
    for e in entries:
        nm = flyt.c_string(e)
        if nm in ('N_01', 'N_02'): continue
        if nm == 'N_00':
            e = flan.flpa('N_00', [(1, [(0.0, -13.0, 0.0), (12.0, -13.0, 0.0)])])
        out.append(e)
    out.append(flan.flvi('P_Pict_00', vis_keys(TIMELINE, 0)))
    for c in range(1, CELLS):
        out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.set_frame_count(flan.with_entries(data, pai, table, out), TOTAL)

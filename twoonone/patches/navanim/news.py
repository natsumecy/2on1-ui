"""NS2 news-icon decide animation ported to NS1 RdtBtnNtf.

Frames are drawn into a 4x4 atlas of 64x64 cells that replaces RdtIcoNews_00_Home^s
(enlarged 64x56 -> 256x256 in place at the end of BRTD). One pic pane per cell, cycled
with FLVI step keys inside RdtBtnNtf_Effect. Cell rows are offset 8 px down from the
original 64x56 texture so the tall unrolled page fits.
"""
from struct import pack_into, unpack_from

import numpy as np

from ...formats import flan, flyt
from .common import CELL, SS, add_to_group, grid_uv, hidden_cells, icon_cell, vis_keys

OFF = 8                      # cell y = original texture y + OFF
TEX = 'RdtIcoNews_00_Home^s'
CELLS = 16
HOLD_END = 40                # back to the outline icon here (screen has switched by then)
TOTAL = 44

# ---------- drawing (cell coordinates, y down, continuous pixel edges) ----------
_yy, _xx = np.mgrid[0:CELL * SS, 0:CELL * SS]
X = (_xx + 0.5) / SS
Y = (_yy + 0.5) / SS

def rrect(x0, y0, x1, y1, r):
    r = max(min(r, (x1 - x0) / 2, (y1 - y0) / 2), 0.01)
    cx = np.clip(X, x0 + r, x1 - r); cy = np.clip(Y, y0 + r, y1 - r)
    return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & ((X - cx) ** 2 + (Y - cy) ** 2 <= r * r)

def outline(x0, y0, x1, y1, r=4, w=4):
    return rrect(x0, y0, x1, y1, r) & ~rrect(x0 + w, y0 + w, x1 - w, y1 - w, max(r - w, 0.5))

def pill(x0, y0, x1, y1):
    return rrect(x0, y0, x1, y1, min(x1 - x0, y1 - y0) / 2)

def pill_outline(x0, y0, x1, y1, w=4):
    return pill(x0, y0, x1, y1) & ~pill(x0 + w, y0 + w, x1 - w, y1 - w)

LINES = [(29, 24, 46, 27), (29, 33, 46, 36), (29, 42, 46, 45)]
def lines(top=0, bottom=99):
    m = np.zeros_like(X, bool)
    for x0, y0, x1, y1 in LINES:
        if y0 >= top and y1 <= bottom:
            m |= rrect(x0, y0, x1, y1, 0.6)
    return m

def down(m):
    a = m.reshape(CELL, SS, CELL, SS).mean((1, 3))
    return (a * 255 + 0.5).astype(np.uint8)

def original_cell():
    return icon_cell('news_ns1.npy', OFF)                   # 56x64 alpha of the current icon

def front_and_back(top, btop=None):
    """front page rolling down to `top`, optional taller back page behind it"""
    rr = 6 if 55 - top < 26 else 4                     # the rolled-up front becomes a capsule
    front_region = rrect(10, top, 54, 55, rr)
    m = outline(21, top, 54, 55, rr) | pill_outline(10, top, 23, 55)
    if btop is not None:
        m |= outline(10, btop, 43, 55) & ~front_region
    m |= lines(top + 5) & front_region
    return m

def filling(y_end, left):
    tall = outline(10, 6, 43, 55, 6.5)
    fill = rrect(19, 6, 54, y_end, 6)
    m = (tall if isinstance(left, str) else left) | fill
    return m & ~(lines(0, y_end - 3) & fill)

def rolled_band():
    """The page rolled up into its top roll, filled (successor capture, the frame before the filled page
    unrolls): a band over the top 30 units, the roll's hole on the left, the first line showing."""
    outer = rrect(10, 6, 54, 35, 5) | rrect(21, 6, 53, 36.5, 4)
    return outer & ~rrect(13.5, 9.5, 21, 31.5, 3.75) & ~rrect(29, 25, 46, 28.5, 0.8)

def final_filled():
    base = original_cell() / 255.0
    inner = down(rrect(24, 17, 51, 52, 1)) / 255.0
    cut = down(lines()) / 255.0
    return (np.clip(np.maximum(base, inner) - cut, 0, 1) * 255 + 0.5).astype(np.uint8)

def cells(roll=None):
    """Frames; `roll` draws the rolling page (front_and_back, or front_and_back_sheet)."""
    front_and_back_ = roll or front_and_back
    fin = final_filled()
    out = [original_cell()]
    out += [down(front_and_back_(22)),
            down(front_and_back_(27, 20)),
            down(front_and_back_(32, 15)),
            down(front_and_back_(38, 11)),
            down(front_and_back_(43, 8)),
            down(outline(10, 6, 43, 55, 6.5)),
            down(filling(18, 'tall')),
            down(filling(28, 'tall')),
            down(rolled_band()),
            down(filling(52, pill_outline(10, 6, 23, 24))),
            down(rrect(15, 6, 54, 55, 5) & ~lines()),
            down((rrect(17, 8, 54, 55, 5) | (pill_outline(10, 36, 24, 55) & ~rrect(17, 8, 54, 55, 5))) & ~lines()),
            down((rrect(21, 11, 54, 55, 5) | pill_outline(10, 34, 24, 55)) & ~lines()),
            fin]
    while len(out) < CELLS:
        out.append(fin)
    return out

# frame -> cell index
TIMELINE = [(0, 0)] + [(f, f) for f in range(1, 15)] + [(15, 14), (HOLD_END, 0)]

def atlas(roll=None):
    a = np.zeros((CELL * 4, CELL * 4), np.uint8)
    for i, c in enumerate(cells(roll)):
        a[(i // 4) * CELL:(i // 4 + 1) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL] = c
    return a

# ---------- layout ----------
def set_uv(p, i):
    grid_uv(p, i, 4, 4)

def cell_name(c):
    return f'P_NewsCell{c:02d}'

def rewrite_layout(data):
    """P_PictNtf_00 on cell 0, OFF / 2 higher (the cell is taller than the stock texture), hidden
    cells after its subtree."""
    parts = flyt.parts(data)
    i = flyt.find(parts, 'pic1', 'P_PictNtf_00'); pict = parts[i][1]
    tx, ty = unpack_from('<2f', pict, 36)
    pack_into('<2f', pict, 36, tx, ty + OFF / 2)
    pack_into('<2f', pict, 68, 64.0, 64.0); set_uv(pict, 0)
    j = i + 1                                      # after P_PictNtf_00's subtree (pas1 ... pae1)
    if parts[j][0] == 'usd1': j += 1
    if parts[j][0] == 'pas1':
        depth = 0
        while True:
            depth += {'pas1': 1, 'pae1': -1}.get(parts[j][0], 0); j += 1
            if depth == 0: break
    names = [cell_name(c) for c in range(1, CELLS)]
    parts[j:j] = hidden_cells(pict[:128], names, set_uv)
    add_to_group(parts, ['P_PictNtf_00'] + names)
    return flyt.rebuild(data, parts)

# ---------- animation ----------
# NS2 N_IconScale dip 15-20 (1 -> 0.8 -> 1); NS1 pivot is the icon centre, so pull it down too
SQUASH = [(0, 1.0, 0), (15, 1.0, 0), (17, 0.9, 0), (18, 0.9, 0), (20, 1.0, 0)]
def rewrite_effect(data, base_y):
    pai, table, entries = flan.entries(data)
    out = [e for e in entries if flyt.c_string(e) != 'N_Pict_00']
    drop = [(f, base_y - (1 - s) * 20, 0) for f, s, _ in SQUASH]
    out.append(flan.flpa('N_Pict_00', [(1, drop), (7, SQUASH)]))
    out.append(flan.flvi('P_PictNtf_00', vis_keys(TIMELINE, 0)))
    for c in range(1, CELLS):
        if any(cc == c for _, cc in TIMELINE):
            out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.set_frame_count(flan.with_entries(data, pai, table, out), TOTAL)


# ---- v175: the rolled page as one sheet (roll slot and page hole cut from one outline) ----
def roll_rr(h):
    return 4.0 if h >= 26 else (h / 2 if h <= 18 else 4 + (h / 2 - 4) * (26 - h) / 8)

def front_and_back_sheet(top, btop=None):
    h = 55 - top; rr = roll_rr(h)
    outer = rrect(10, top, 54, 55, rr)
    roll_hole = pill(14, top + 4, 19, 51) if h > 9 else rrect(14, top + 4, 19, 51, 1)
    page_hole = rrect(23, top + 4, 50, 51, max(rr - 4, 0.5))
    m = outer & ~roll_hole & ~page_hole
    if btop is not None:
        m |= outline(10, btop, 43, 55) & ~outer
    m |= lines(top + 5) & page_hole
    return m


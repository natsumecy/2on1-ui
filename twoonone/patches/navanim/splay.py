"""NS2 GameShare (Splay) icon KeyDecide ported to NS1 RdtBtnSplay.

NS2 (LCmnBtnPartsAppletSplay.buil, KeyDecide, 22 frames), y up, NS2 px:
  P_Frame (tray, SplayAnim_03 60x40) at (0,-4); N_Wave y 20 -> 18 (f0-16) holding three arcs
  SplayAnim_00/01/02 at +1 / -9 / -19.  Arc alphas ripple top -> bottom:
    top 0 -> 1 (f0-6); middle drops to 0 at f6 -> 1 (f11); bottom drops to 0 at f11 -> 1 (f16).
  f19: arcs hidden, P_IconFill (filled icon, y -1.96 under the tray) appears; N_Icon y: -3 @19 -> +1 @22.
  f22: static filled icon.
NS1's theme bakes the arcs into RdtIcoHomeSplayFrame^s (N_Wave hidden), so every frame is
pre-rendered from the NS2 parts into 64x64 cells of a 256x512 atlas replacing that texture.
"""

from PIL import Image
import numpy as np

from ...config import inp as _inp
from ...formats import flan, flyt
from .common import cell_layout, curve, ev, grid_uv, icon_cell, vis_keys

TEX = 'RdtIcoHomeSplayFrame^s'
CELL, OFF, COLS, ROWS = 64, 4, 4, 8
SS = 8
S = 0.76                                  # NS1 texel per NS2 px
NS2_C, NS1_C = (40.0, 39.0), (32.0, 28.0)   # bbox centres (image coords, y down)
HOLD_END, TOTAL = 40, 44
from ...config import ns2_png as _ns2_png

def load(n):
    return np.array(Image.open(_ns2_png(n + '.png')).convert('RGBA'))[..., 3].astype(np.float32) / 255


A_TOP = curve([0, 0, 6, 6], [0, 0, 0, 0.167, 1, 0.167, 1, 0])
A_MID = curve([0, 6, 6, 6, 11, 11], [1, 0, 1, 0, 0.01, -0.165, 0.01, 0.198, 1, 0.198, 1, 0])
A_BTM = curve([0, 11, 11, 11, 16, 16], [1, 0, 1, 0, 0, -0.091, 0, 0.2, 1, 0.2, 1, 0])
WAVE_Y = curve([0, 16], [20, 0, 18, 0])
ICON_Y = curve([16, 19, 19, 22], [0, 0, 0, 0, -3, 0, 1, 0])

def state(f):
    if f >= 22: return dict(fill=True, fill_y=0.0, tray=False, arcs=None)
    if f >= 19: return dict(fill=True, fill_y=-1.96 + ev(ICON_Y, f), tray=True, tray_y=ev(ICON_Y, f), arcs=None)
    return dict(fill=False, tray=True, tray_y=0.0, wave_y=ev(WAVE_Y, f),
                arcs=[ev(A_TOP, f), ev(A_MID, f), ev(A_BTM, f)])

REST = dict(fill=False, tray=True, tray_y=0.0, wave_y=20.0, arcs=[1, 1, 1])

# ---------- render from the NS1 texture's own parts (pixel-tuned by the theme) ----------
def ns1_parts():
    """split the current NS1 icon into tray + 3 arcs (connected components, top arc first)"""
    o = np.load(_inp('RdtIcoHomeSplayFrame.npy')).astype(np.float32) / 255
    lab = np.zeros(o.shape, int); n = 0
    for y0, x0 in zip(*np.nonzero(o > 0.02)):
        if lab[y0, x0]: continue
        n += 1; st = [(y0, x0)]
        while st:
            y, x = st.pop()
            if 0 <= y < o.shape[0] and 0 <= x < o.shape[1] and not lab[y, x] and o[y, x] > 0.02:
                lab[y, x] = n; st += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    comps = sorted(range(1, n + 1), key=lambda k: -(lab == k).sum())
    assert n == 4, n
    tray = np.where(lab == comps[0], o, 0)
    arcs = sorted((np.where(lab == k, o, 0) for k in comps[1:]), key=lambda a: np.nonzero(a)[0].min())
    return tray, arcs

def shift_y(img, dy):
    """move down by dy texels (sub-pixel, linear)"""
    k = int(np.floor(dy)); t = dy - k
    a = np.roll(img, k, 0); b = np.roll(img, k + 1, 0)
    return a * (1 - t) + b * t

def fill_icon():
    """NS2 filled icon mapped onto the NS1 tray box (NS2 tray edges x 11..69, y 24..63)"""
    tray, _ = ns1_parts()
    ys, xs = np.nonzero(tray > 0.5)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    sx, sy = (x1 - x0) / 58.0, (y1 - y0) / 39.0
    src = Image.fromarray((load('png/Icon80SplayFill_A') * 255).astype(np.uint8)).resize((640, 640), Image.LANCZOS)
    big = np.array(src).astype(np.float32) / 255                       # 8x NS2
    yy, xx = np.mgrid[0:56 * SS, 0:64 * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS
    u = ((X - x0) / sx + 11) * 8; v = ((Y - y0) / sy + 24) * 8
    ui = np.clip(u.astype(int), 0, 639); vi = np.clip(v.astype(int), 0, 639)
    a = np.where((u >= 0) & (u < 640) & (v >= 0) & (v < 640), big[vi, ui], 0)
    return a.reshape(56, SS, 64, SS).mean((1, 3)), sy

def render(st):
    tray, arcs = ns1_parts()
    fill, sy = fill_icon()
    over = lambda a, b: a + b * (1 - a)
    a = np.zeros(tray.shape, np.float32)
    if st['tray']: a = over(a, shift_y(tray, -st['tray_y'] * sy))
    if st['fill']: a = over(a, shift_y(fill, -st['fill_y'] * sy))
    if st['arcs']:
        for img, al in zip(arcs, st['arcs']):
            a = over(a, shift_y(img, (20 - st['wave_y']) * sy) * al)
    c = np.zeros((CELL, CELL), np.float32); c[OFF:OFF + 56] = a
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)

# ---------- atlas ----------
def original_cell():
    return icon_cell('RdtIcoHomeSplayFrame.npy', OFF)

LAST = 22                                         # cell index == frame for 1..22
def cells():
    return [original_cell()] + [render(state(f)) for f in range(1, LAST + 1)]
CELLS = LAST + 1
TIMELINE = [(0, 0)] + [(f, f) for f in range(1, LAST + 1)] + [(HOLD_END, 0)]

def atlas():
    a = np.zeros((CELL * ROWS, CELL * COLS), np.uint8)
    for i, c in enumerate(cells()):
        a[(i // COLS) * CELL:(i // COLS + 1) * CELL, (i % COLS) * CELL:(i % COLS + 1) * CELL] = c
    return a

def set_uv(p, i):
    grid_uv(p, i, COLS, ROWS)

# ---------- layout ----------
def cell_name(c):
    return f'P_SplayCell{c:02d}'

def rewrite_layout(data):
    return cell_layout(data, 'P_Pict_00', [cell_name(c) for c in range(1, CELLS)], set_uv, 'pan1')

# ---------- animation ----------

def rewrite_effect(data):
    """drop the stock bounce (N_Pict ty) and the (hidden) wave tracks; NS2 motion is in the cells"""
    pai, table, entries = flan.entries(data)
    out = [e for e in entries if flyt.c_string(e) not in ('N_Pict', 'N_Wave', 'P_Pict_01', 'P_Pict_02', 'P_Pict_03')]
    out.append(flan.flvi('P_Pict_00', vis_keys(TIMELINE, 0)))
    for c in range(1, CELLS):
        out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.set_frame_count(flan.with_entries(data, pai, table, out), TOTAL)

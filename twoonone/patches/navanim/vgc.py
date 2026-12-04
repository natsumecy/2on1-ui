"""NS2 virtual-game-card icon KeyDecide ported to NS1 RdtBtnVgc.

NS2 (LCmnBtnPartsAppletVgc.buil, KeyDecide, 20 frames), y up:
  S_00 scissor 42x54 around the card; P_IconFix (card) y: 0 (out slope -24/f) -> -35 @10, hold,
    -> 0 @20 (out slope 7/f): the card dives into a slot and pops back up.
  P_Line (slot) at y -27 (bottom of the scissor), 5 tall, visible f1-19, width 42 -> 52 (@5) hold
    -> 42 (@16-20).
NS1 has no scissor, so frames are pre-rendered (the NS1 card texture shifted and clipped) into a
4x4 atlas of 64x64 cells replacing RdtIcoHomeVgc^s. Frames 10-15 share one cell.
"""

import numpy as np

from ...config import inp as _inp
from ...formats import flan, flyt
from .common import cell_layout, curve, ev, grid_uv, icon_cell, vis_keys

TEX = 'RdtIcoHomeVgc^s'
CELL, OFF, CELLS = 64, 4, 16
SS = 8
K = 0.77                                   # NS1 texel per NS2 unit (card 32x40 vs 42x52)
CY = 28.0                                  # texture row of the NS2 icon centre
HOLD_END, TOTAL = 40, 44


CARD_Y = curve([0, 0, 10, 15, 15, 20], [0, 0, 0, -24, -35, 0, -35, 0, -35, 7, 0, 0])
LINE_W = curve([0, 5, 16, 16, 20, 20], [42, 0, 52, 0, 52, 0, 52, -2.5, 42, -2.5, 42, 0])

def card():
    return np.load(_inp('RdtIcoHomeVgc.npy')).astype(np.float32) / 255

def shift_down(img, dy):
    k = int(np.floor(dy)); t = dy - k
    out = np.zeros_like(img)
    for kk, w in ((k, 1 - t), (k + 1, t)):
        if w == 0 or kk >= img.shape[0]: continue
        out[kk:] += img[:img.shape[0] - kk] * w if kk >= 0 else 0
    return out

def render(f):
    """f in 1..19; NS1 cell (64x64, texture rows offset by OFF)"""
    yy, xx = np.mgrid[0:CELL * SS, 0:CELL * SS]
    X = (xx + 0.5) / SS; Y = (yy + 0.5) / SS - OFF                 # texture coords
    c = np.zeros((CELL, CELL), np.float32)
    moved = shift_down(card(), -ev(CARD_Y, f) * K)
    clip_y = CY + 27 * K                                           # scissor bottom (texture row)
    rows = np.arange(56) + 0.5
    cov = np.clip(clip_y - (rows - 0.5), 0, 1)[:, None]
    c[OFF:OFF + 56] = moved * cov
    w = ev(LINE_W, f) * K; h = 5 * K; r = h / 2
    cx = np.clip(X, 32 - w / 2 + r, 32 + w / 2 - r)
    line = ((X - cx) ** 2 + (Y - clip_y) ** 2 <= r * r).astype(np.float32)
    line = line.reshape(CELL, SS, CELL, SS).mean((1, 3))
    c = c + line * (1 - c)
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)

def original_cell():
    return icon_cell('RdtIcoHomeVgc.npy', OFF)

FRAMES = list(range(1, 11)) + [16, 17, 18, 19]                     # 11-15 == 10, 20 == rest
def cells():
    return [original_cell()] + [render(f) for f in FRAMES]

def cell_of(f):
    if f <= 0 or f >= 20: return 0
    if 10 <= f <= 15: return FRAMES.index(10) + 1
    return FRAMES.index(f) + 1

TIMELINE = [(f, cell_of(f)) for f in range(0, 21)]

def atlas():
    a = np.zeros((CELL * 4, CELL * 4), np.uint8)
    for i, c in enumerate(cells()):
        a[(i // 4) * CELL:(i // 4 + 1) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL] = c
    return a

def cell_name(c):
    return f'P_VgcCell{c:02d}'

NCELL = len(FRAMES) + 1

def rewrite_layout(data):
    return cell_layout(data, 'P_Pict_00', [cell_name(c) for c in range(1, NCELL)], lambda p, i: grid_uv(p, i, 4, 4), 'pic1')

def rewrite_effect(data):
    """drop the stock bounce (P_Pict_00 ty) and slot pieces (P_00/P_01); NS2 motion is in the cells"""
    pai, table, entries = flan.entries(data)
    out = [e for e in entries if flyt.c_string(e) not in ('P_Pict_00', 'P_00', 'P_01')]
    out.append(flan.flvi('P_Pict_00', vis_keys(TIMELINE, 0)))
    for c in range(1, NCELL):
        out.append(flan.flvi(cell_name(c), vis_keys(TIMELINE, c)))
    return flan.with_entries(data, pai, table, out)

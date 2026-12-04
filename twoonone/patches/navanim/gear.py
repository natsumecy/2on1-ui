"""Settings gear, faithful to NS2 KeyDecide: ring and teeth shrink together to 26/40 and pop back.

NS2: P_Gear size 40 -> 26 (frames 1-3) -> 40 (frame 8, hermite, zero slopes); stroke width and
tooth size stay constant, teeth sit on the ring edge. NS1 has no procedural strokes, so each
distinct ring size gets its own pre-drawn ring (one per frame 1..7) in an enlarged
RdtIcoSet^s atlas (128x128); teeth move radially with the same curve.
"""
from struct import pack_into

import numpy as np

from ...formats import flan, flyt
from .common import add_to_group, box_uv

# ---- geometry (NS1 texel units). Tip radius and ring outer edge from v99 RdtIcoSet^s; ring inner
# edge and tooth width in the successor's proportions (Icon80Set: ring 15.0..19.75, tooth 5.5 wide,
# tip 28.25; v266 - v102 had a 4.6 ring and 4.0 teeth, a little heavy next to it) ----
NS2_TIP = 28.25
R_OUT = 15.6
TW = 5.5 * 22.3 / NS2_TIP                # 4.34
R_IN = 15.0 * 22.3 / NS2_TIP             # 11.84
TIP_REST, TIP_RETRACT = 22.3, 17.1   # tooth tip radius (NS2 pitch 40 -> 26, x0.78)
ROOT_REST, ROOT_RETRACT = 13.3, 11.8 # tooth root buried inside the ring body (R_IN..R_OUT), drawn under the ring
REST_C, RETRACT_C = (TIP_REST+ROOT_REST)/2, (TIP_RETRACT+ROOT_RETRACT)/2
REST_H, RETRACT_H = TIP_REST-ROOT_REST, TIP_RETRACT-ROOT_RETRACT
SS=8
def tooth_alpha():
    w,h=6,10; y,x=np.mgrid[0:h*SS,0:w*SS]; X=(x+0.5)/SS; Y=(y+0.5)/SS
    # solid to the bottom edge; pane height sets the tooth length, only the tip is anti-aliased
    m=((abs(X-3)<=TW/2)&(Y>=0.5)).astype(float)
    return m.reshape(h,SS,w,SS).mean((1,3))
ROT=[(0,0,0),(5,45,9.0),(5,45,0),(8,20,-8.333333),(8,20,0),(20,0,0)]


S = 0.78                         # NS1 texel per NS2 unit
R_OUT_REST = 15.6
STROKE = R_OUT_REST - R_IN       # 3.76
ROOT_IN = 2.3                    # tooth root buried this far inside the ring outer edge
TOOTH_H = 9.0
ATLAS = 128
BOX = 36
TOOTH_BOX = (108, 0, 114, 10)

def herm(keys, f):
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0) if f1 > f0 else 1
            return v0 + (v1 - v0) * (3 * t * t - 2 * t ** 3)
    return keys[-1][1]

SIZE = [(0, 40.0), (1, 26.0), (3, 26.0), (8, 40.0)]          # NS2 size curve, frame 0 = rest pose
def r_out(f):
    return R_OUT_REST * herm(SIZE, f) / 40.0

RING_FRAMES = list(range(1, 8))                               # frames that need their own ring
def ring_sizes():
    sizes = {}
    for f in RING_FRAMES:
        sizes.setdefault(round(r_out(f), 3), []).append(f)
    return sizes                                              # radius -> frames

def ring_img(ro):
    n = BOX * SS; y, x = np.mgrid[0:n, 0:n]; c = n / 2
    r = np.hypot(x + 0.5 - c, y + 0.5 - c) / SS
    m = ((r <= ro) & (r >= ro - STROKE)).astype(float)
    return m.reshape(BOX, SS, BOX, SS).mean((1, 3))

def boxes():
    """slot 0 = rest ring, then one slot per distinct shrunken ring"""
    radii = [R_OUT_REST] + sorted(ring_sizes(), key=lambda r: -r)
    return [(r, ((i % 3) * BOX, (i // 3) * BOX)) for i, r in enumerate(radii)]

def atlas():
    a = np.zeros((ATLAS, ATLAS))
    for r, (x, y) in boxes():
        a[y:y + BOX, x:x + BOX] = ring_img(r)
    x0, y0, x1, y1 = TOOTH_BOX
    a[y0:y1, x0:x1] = tooth_alpha()
    return (a * 255 + 0.5).astype(np.uint8)

def set_uv(p, x0, y0, x1, y1):
    box_uv(p, x0, y0, x1, y1, ATLAS)

def ring_pane_name(i):
    return 'P_Pict' if i == 0 else f'P_GearRing{i}'

def rewrite_layout(data):
    parts = flyt.parts(data)
    i = flyt.find(parts, 'pic1', 'P_Pict'); pict = parts[i][1]
    assert parts[i + 1][0] == 'usd1' and parts[i + 2][0] == 'pae1'
    tmpl = bytearray(pict[:128])
    bx = boxes()
    pack_into('<2f', pict, 68, BOX, BOX); set_uv(pict, bx[0][1][0], bx[0][1][1], bx[0][1][0] + BOX, bx[0][1][1] + BOX)
    rings = []
    for k, (r, (x, y)) in enumerate(bx[1:], 1):
        p = bytearray(tmpl); p[4:28] = ring_pane_name(k).encode().ljust(24, b'\0'); p[0] &= ~1
        pack_into('<2f', p, 68, BOX, BOX); set_uv(p, x, y, x + BOX, y + BOX); rings.append(('pic1', p))
    parts[i + 2:i + 2] = rings                                # rings drawn after (over) P_Pict
    arm_tmpl = bytearray(parts[flyt.find(parts, 'pan1', 'N_PictPos')][1])
    teeth = []
    for k in range(8):
        arm = bytearray(arm_tmpl); arm[4:28] = f'N_ToothArm{k}'.encode().ljust(24, b'\0')
        pack_into('<3f', arm, 48, 0, 0, -45.0 * k); pack_into('<2f', arm, 68, 4.0, 4.0)
        t = bytearray(tmpl); t[4:28] = f'P_Tooth{k}'.encode().ljust(24, b'\0')
        pack_into('<3f', t, 36, 0, tooth_c(0), 0); pack_into('<2f', t, 68, 6.0, TOOTH_H); set_uv(t, *TOOTH_BOX)
        teeth += [('pan1', arm), ('pas1', bytearray()), ('pic1', t), ('pae1', bytearray())]
    parts[i:i] = teeth                                         # teeth under every ring
    names = [f'P_Tooth{k}' for k in range(8)] + ['P_Pict'] + [ring_pane_name(k) for k in range(1, len(bx))]
    assert add_to_group(parts, names) == 3
    return flyt.rebuild(data, parts)

def tooth_c(f):
    return r_out(f) - ROOT_IN + TOOTH_H / 2

def ring_slot(f):
    if f not in RING_FRAMES: return 0
    r = round(r_out(f), 3)
    return next(k for k, (rr, _) in enumerate(boxes()) if round(rr, 3) == r)

def vis_keys(slot, last=28):
    keys = []
    for f in range(0, last + 1):
        v = 1 if ring_slot(f) == slot else 0
        if not keys or keys[-1][1] != v: keys.append((f, v))
    return keys

TEETH = [(0, tooth_c(0), 0), (1, tooth_c(1), 0), (3, tooth_c(3), 0), (8, tooth_c(8), 0)]

def rewrite_effect(data):
    pai, table, entries = flan.entries(data)
    out = [flan.flpa('N_PictRotate', [(5, ROT)]) if flyt.c_string(e) == 'N_PictRotate' else e for e in entries]
    out += [flan.flpa(f'P_Tooth{k}', [(1, TEETH)]) for k in range(8)]
    out += [flan.flvi(ring_pane_name(k), vis_keys(k)) for k in range(len(boxes()))]
    return flan.with_entries(data, pai, table, out)

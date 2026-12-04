"""'All software' button in the NS2 style (LHomeBtnFullLauncher KeyDecide, 20 f):
N_Pict 1 -> 0.9 (f1) -> 1 (f5); squares TL,TR,BL,BR fill one by one over f0-4, 4-8, 8-12, 12-16;
each square scales about its inner corner 1 -> 1.15/1.1 (at f4/8/12/16) -> 1 (f20).
Squares get NS2's small corner radius (3.46 @ 42 px -> 2.5 @ 28 px) and FgFullLauncher-like colour
(palette 28 x vertex): dark ~(192,192,200), light ~(134,134,140). Fill held until f40 (screen has
changed by then), then back to outlines (frame 0 = rest pose)."""
from ..formats import flan, flyt, usd


def _sections(d):
    return list(flyt.sections(d))

from struct import pack_into, unpack_from as U
from .navanim import common as nc
from . import accent as NA

SQ = [('00', -16, 16, 1.15), ('01', 16, 16, 1.10), ('02', -16, -16, 1.10), ('03', 16, -16, 1.10)]
RADIUS = 2.5
COLOUR_ID, VTX = 28, (245, 245, 255)
HOLD_END, TOTAL = 40, 44

def ev(keys, f):
    for (f0, v0, s0), (f1, v1, s1) in zip(keys, keys[1:]):
        if f1 > f0 and f0 <= f <= f1:
            d = f1 - f0; t = (f - f0) / d
            return ((2*t**3 - 3*t**2 + 1) * v0 + (t**3 - 2*t**2 + t) * d * s0 + (-2*t**3 + 3*t**2) * v1 + (t**3 - t**2) * d * s1)
    return keys[0][1] if f < keys[0][0] else keys[-1][1]

def layout(v):
    def style(ents):
        usd.setkey(ents, 'S_RoundRadius', 2, [RADIUS])
        for k in ('C_W', 'C_B'):
            cur = next((e for e in ents if e[0] == k), None)
            usd.setkey(ents, k, 1, [COLOUR_ID] + (cur[2][1:] if cur else [0, 0, 0]))
        return ents
    names = [f'P_Pict_{i}' for i, *_ in SQ] + [f'P_PictBase_{i}' for i, *_ in SQ]
    v = usd.edit_layout(v, {n: style for n in names})
    v = bytearray(v); panes, _ = NA.panes(bytes(v))
    for n in names: pack_into('<16B', v, panes[n]['start'] + 76, *(list(VTX) + [255]) * 4)
    return bytes(v)

def effect(d):
    pai, table, entries = flan.entries(d)
    drop = {'N_Pict'} | {f'P_Pict_{i}' for i, *_ in SQ} | {f'P_PictBase_{i}' for i, *_ in SQ}
    out = [e for e in entries if flyt.c_string(e) not in drop]
    dip = [(0.0, 1.0, 0.0), (1.0, 0.9, 0.0), (5.0, 1.0, 0.0)]
    out.append(nc.entry('N_Pict', [nc.tag(b'FLPA', [(6, dip), (7, dip)])]))
    for k, (i, cx, cy, peak) in enumerate(SQ):
        top = 4.0 * (k + 1)
        sc = [(0.0, 1.0, 0.0), (top, peak, 0.0), (20.0, 1.0, 0.0)]
        px, py = (2 if cx > 0 else -2), (2 if cy > 0 else -2)            # inner corner = pivot
        fr = list(range(0, 21))
        tx = [(float(f), px + (cx - px) * ev(sc, f), 0.0) for f in fr]
        ty = [(float(f), py + (cy - py) * ev(sc, f), 0.0) for f in fr]
        out.append(nc.entry(f'P_Pict_{i}', [nc.tag(b'FLPA', [(0, tx), (1, ty), (6, sc), (7, sc)])]))
        a0 = 4.0 * k
        fill = [(0.0, 0.0, 0.0), (a0, 0.0, 0.0), (a0 + 4, 255.0, 0.0), (float(HOLD_END), 255.0, 0.0), (float(HOLD_END), 0.0, 0.0)]
        if a0 == 0: fill = fill[1:]
        out.append(nc.entry(f'P_PictBase_{i}', [nc.tag(b'FLVC', [(16, fill)])]))
    d = bytearray(flan.with_entries(d, pai, table, out))
    p = d.index(b'pai1'); pack_into('<H', d, p + 8, TOTAL)
    q = d.index(b'pat1'); s = U('<H', d, q + 0x18)[0]; pack_into('<H', d, q + 0x1a, s + TOTAL)
    return bytes(d)

"""Pieces every decide animation shares: curves, the frame cells and their visibility keys, the
enlarged icon texture (BC3, NS1 block-linear)."""
from struct import pack, pack_into, unpack_from

import numpy as np

from ...config import inp
from ...formats import flan, flyt

CELL = 64                    # atlas cell (texels)
SS = 8                       # supersampling of the drawn frames


# ---------- curves ----------
def curve(ts, vs):
    """Hermite keys from frames and flat (value, slope) pairs."""
    return [(t, vs[2 * i], vs[2 * i + 1]) for i, t in enumerate(ts)]


def ev(keys, f):
    """Value of hermite keys [(frame, value, slope)] at frame f."""
    for (f0, v0, s0), (f1, v1, s1) in zip(keys, keys[1:]):
        if f1 > f0 and f0 <= f <= f1:
            d = f1 - f0; t = (f - f0) / d
            return ((2*t**3 - 3*t**2 + 1) * v0 + (t**3 - 2*t**2 + t) * d * s0
                    + (-2*t**3 + 3*t**2) * v1 + (t**3 - t**2) * d * s1)
    return keys[0][1] if f < keys[0][0] else keys[-1][1]


def vis_keys(timeline, cell):
    """FLVI step keys showing `cell` where the [(frame, cell)] timeline has it."""
    keys = []
    for f, c in timeline:
        v = 1 if c == cell else 0
        if not keys or keys[-1][1] != v:
            keys.append((f, v))
    if keys[0][0] != 0:
        keys.insert(0, (0, 0))
    return keys


# ---------- cells ----------
def icon_cell(npy, off):
    """The stock 64 x 56 icon alpha (rendered by the build) in a 64 x 64 cell, `off` rows down."""
    c = np.zeros((CELL, CELL), np.uint8)
    c[off:off + 56] = np.load(inp(npy))
    return c


def grid_uv(p, i, cols, rows):
    """Picture pane UVs on cell i of a cols x rows atlas."""
    x0, y0 = (i % cols) / cols, (i // cols) / rows
    pack_into('<8f', p, 96, x0, y0, x0 + 1 / cols, y0, x0, y0 + 1 / rows, x0 + 1 / cols, y0 + 1 / rows)


def box_uv(p, x0, y0, x1, y1, aw, ah=None):
    """Picture pane UVs on a texel box of an aw x ah atlas."""
    ah = ah or aw
    pack_into('<8f', p, 96, x0 / aw, y0 / ah, x1 / aw, y0 / ah, x0 / aw, y1 / ah, x1 / aw, y1 / ah)


def named(p, name):
    q = bytearray(p)
    q[4:28] = name.encode().ljust(24, b'\0')
    return q


def hidden_cells(pict, names, uv):
    """Hidden copies of a picture pane, one per name, cell c (from 1) through uv(pane, c)."""
    out = []
    for c, n in enumerate(names, 1):
        p = named(pict, n)
        p[0] &= ~1
        uv(p, c)
        out.append(('pic1', p))
    return out


def add_to_group(parts, names, group='G_Effect'):
    g = next(p for t, p in parts if t == 'grp1' and flyt.c_string(p, 0) == group)
    n = unpack_from('<H', g, 34)[0]
    assert len(g) == 36 + 24 * n
    for nm in names:
        g.extend(nm.encode().ljust(24, b'\0'))
    pack_into('<H', g, 34, n + len(names))
    return n


def cell_layout(data, pict, names, uv, expect_next, group_pict=False):
    """The usual layout change: P_Pict 64 x 64 on cell 0, hidden cell panes right after it (and
    its user data), all in G_Effect (P_Pict too if group_pict)."""
    parts = flyt.parts(data)
    i = flyt.find(parts, 'pic1', pict)
    p = parts[i][1]
    j = i + 2 if parts[i + 1][0] == 'usd1' else i + 1
    assert len(p) == 128 and parts[j][0] == expect_next, [t for t, _ in parts[i:i + 3]]
    pack_into('<2f', p, 68, 64.0, 64.0)
    uv(p, 0)
    parts[j:j] = hidden_cells(p, names, uv)
    add_to_group(parts, ([pict] if group_pict else []) + list(names))
    return flyt.rebuild(data, parts)


# ---------- texture: BC3 alpha, NS1 block-linear, enlarged in place at the end of BRTD ----------
def bc3_alpha_block(px):
    mx, mn = int(px.max()), int(px.min())
    if mx == mn:
        return bytes([mx, mn]) + bytes(6)
    pal = [mx, mn] + [((7 - k) * mx + k * mn) // 7 for k in range(1, 7)]
    idx = [min(range(8), key=lambda i: abs(pal[i] - int(v))) for v in px.flatten()]
    bits = sum(i << (3 * p) for p, i in enumerate(idx))
    return bytes([mx, mn]) + bits.to_bytes(6, 'little')


def encode(a, bh):
    hb, wb = a.shape[0] // 4, a.shape[1] // 4; bpe = 16; gw = (wb * bpe + 63) // 64
    rows = -(-hb // (8 * bh))
    out = bytearray(gw * rows * bh * 512); white = pack('<HHI', 0xffff, 0xffff, 0)
    for y in range(hb):
        for x in range(wb):
            blk = bc3_alpha_block(a[y * 4:y * 4 + 4, x * 4:x * 4 + 4]) + white
            xb = x * bpe
            ad = (y // (8 * bh)) * 512 * bh * gw + (xb // 64) * 512 * bh + ((y % (8 * bh)) // 8) * 512
            ad += ((xb % 64) // 32) * 256 + ((y % 8) // 2) * 64 + ((xb % 32) // 16) * 32 + (y % 2) * 16 + (xb % 16)
            out[ad:ad + 16] = blk
    return bytes(out)


def enlarge_texture(b, name, img, bh_log2):
    b = bytearray(b); U = unpack_from
    count = U('<I', b, 0x24)[0]; infoarr = U('<Q', b, 0x28)[0]; brtd = U('<Q', b, 0x30)[0]
    rlt = U('<I', b, 0x18)[0]
    assert b[brtd:brtd + 4] == b'BRTD' and b[rlt:rlt + 4] == b'_RLT'
    assert brtd + U('<Q', b, brtd + 8)[0] == rlt and rlt % 0x1000 == 0
    for i in range(count):
        o = U('<Q', b, infoarr + 8 * i)[0]; nm = U('<Q', b, o + 0x60)[0]
        if b[nm + 2:nm + 2 + U('<H', b, nm)[0]].decode() == name:
            brti = o; break
    else:
        raise KeyError(name)
    assert U('<I', b, brti + 0x1c)[0] == 0x1c01 and U('<H', b, brti + 0x16)[0] == 1   # BC3, 1 mip
    data = encode(img, 1 << bh_log2)
    grow = -(-len(data) // 0x1000) * 0x1000
    data = data.ljust(grow, b'\0')
    pack_into('<II', b, brti + 0x24, img.shape[1], img.shape[0])
    pack_into('<I', b, brti + 0x34, bh_log2)
    pack_into('<I', b, brti + 0x50, len(data))
    pack_into('<Q', b, U('<Q', b, brti + 0x70)[0], rlt)          # mip 0 -> new data
    tail = bytes(b[rlt:])
    b[rlt:] = data + tail
    new_rlt = rlt + grow
    pack_into('<Q', b, brtd + 8, U('<Q', b, brtd + 8)[0] + grow)
    pack_into('<I', b, 0x18, new_rlt); pack_into('<I', b, 0x1c, len(b))
    pack_into('<I', b, new_rlt + 4, new_rlt)
    nsec = U('<I', b, new_rlt + 8)[0]
    for s in range(nsec):
        so = new_rlt + 0x10 + 0x18 * s
        off, size = U('<II', b, so + 8)
        if off == brtd:
            pack_into('<I', b, so + 12, size + grow)
    return bytes(b)


# ---------- animation entries ----------
def tag(magic, curves):
    """magic + hermite curves [(target, keys)]."""
    return flan.tag(magic, [flan.hermite_curve(t, k) for t, k in curves])


entry = flan.entry

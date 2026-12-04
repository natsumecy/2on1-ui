"""Round nav buttons: back to the system cursor (Cursor3, with its rotating shimmer), plus a faint
halo in the cursor's own NS2 gradient behind it.

The system cursor's circle is exactly as wide as its quad, so the outer anti-aliased pixel is cut
flat at 0/90/180/270 deg; the stock glow (P_Grow) used to hide that. The successor has no white
glow, so instead each round button gets a narrow halo (same four vertex colours as the cursor,
~45 % at the ring edge, fading out over ~3 px) drawn *behind* the cursor.
The halo reuses the textured-ring pane (P_NavRing) and its atlas cells, so no memory is added.
"""
import numpy as np

from ..formats import bntx, flyt, texcodec

OUT, PAD = 5.0, 8.0            # cursor ring outer edge = focus + 5; quad margin
PEAK, FADE = 0.35, 2.5         # halo opacity at the ring edge, fade-out width (px)
# halo tint: the cursor's NS2 gradient mixed 50/50 with white (a saturated halo reads as a thicker, darker ring)
HALO_COLORS = bytes([135, 192, 255, 255, 210, 200, 255, 255, 240, 255, 255, 255, 255, 222, 240, 255])   # TL TR BL BR
INNER = 4.5                    # halo starts this far inside the outer edge (hidden under the ring)


def halo(cell, focus):
    D = focus + 2 * OUT
    P = D + 2 * PAD
    k = cell / P
    SS = 4
    yy, xx = np.mgrid[0:cell * SS, 0:cell * SS]
    r = np.hypot((xx + .5) / SS - cell / 2, (yy + .5) / SS - cell / 2) / k     # in screen px
    R = D / 2
    a = np.where(r < R - INNER, 0.0, np.where(r <= R, PEAK, PEAK * np.clip(1 - (r - R) / FADE, 0, 1) ** 2))
    a = a.reshape(cell, SS, cell, SS).mean((1, 3))
    return (a * 255 + .5).astype(np.uint8)


def replace_cells(b, tex, cells):
    """cells [(x, y, size, uint8 array)] into the BC4 atlas `tex` (block-aligned)."""
    t = bntx.texture(b, tex)
    assert t['fmt'] == 0x1d01
    bhl = t['layout'] & 7
    wb, hb = t['w'] // 4, t['h'] // 4
    lin = bytearray(bntx.deswizzle(bntx.raw(b, t), wb, hb, 8, 1 << bhl))
    for x, y, s, img in cells:
        blk = bntx.deswizzle(texcodec.bc4(img, 1), s // 4, s // 4, 8, 1)
        for by in range(s // 4):
            row = (y // 4 + by) * wb + x // 4
            lin[row * 8:(row + s // 4) * 8] = blk[by * (s // 4) * 8:(by + 1) * (s // 4) * 8]
    return bntx.repack(b, {tex: (bntx.swizzle(bytes(lin), wb, hb, 8, 1 << bhl), t['w'], t['h'], bhl, None, None)})


def use_system_cursor(lyt):
    """UF_Cursor visible again; P_NavRing (now the halo) moved behind it."""
    ps = flyt.parts(lyt)
    k = flyt.find(ps, 'pan1', 'N_BtnFocusKey')
    depth, j, cur, ring = 0, k + 1, None, None
    while True:
        t, p = ps[j]
        if t == 'pas1':
            depth += 1
        elif t == 'pae1':
            depth -= 1
            if depth == 0:
                break
        elif depth == 1 and t == 'prt1' and flyt.pane_name(p) == 'UF_Cursor':
            cur = j
        elif depth == 1 and t == 'pic1' and flyt.pane_name(p) == 'P_NavRing':
            ring = j
        j += 1
    assert cur is not None and ring is not None and ring > cur
    ps[cur][1][2] = 255
    ring_secs = [ps[ring]] + ([ps[ring + 1]] if ps[ring + 1][0] == 'usd1' else [])
    del ps[ring:ring + len(ring_secs)]
    ps[cur:cur] = ring_secs
    return flyt.rebuild(lyt, ps)


def tint(lyt, colors=HALO_COLORS):
    ps = flyt.parts(lyt)
    p = flyt.pane(ps, 'P_NavRing', ('pic1',))
    p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = colors
    return flyt.rebuild(lyt, ps)

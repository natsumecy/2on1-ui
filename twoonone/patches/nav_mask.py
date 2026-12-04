"""Navigation bar: trim the system cursor's outer edge with a ring in the pill colour.

The system cursor (Cursor3 P_Main) always fills its quad (focus + 10 px), so its outer
anti-aliased pixel is cut flat at 0/90/180/270 deg. On the navigation pill the background is
one flat colour, so a ring in exactly that colour, drawn right after the cursor, hides the
outer `TRIM` px of the cursor ring (flat spots included).

Border-only shapes (S_BorderDrawMode) are drawn only for the cursor itself: on an ordinary
picture pane the same keys give a filled disc (tried in v185). So the ring is a texture:
the nav buttons' halo pane (P_NavRing) and its atlas cell are reused - on the pill the halo
would be covered anyway - so no texture memory is added. The pane moves in front of the
cursor and takes the pill's palette binding and vertex colour.
"""
import numpy as np

from ..formats import flyt, usd
from .background import PILL_ID, PILL_VTX
from .ring_glow import OUT, PAD

NAV = ('RdtBtnLR', 'RdtBtnNtf', 'RdtBtnShop', 'RdtBtnPvr', 'RdtBtnSplay',
       'RdtBtnCtrl', 'RdtBtnVgc', 'RdtBtnSet', 'RdtBtnPow')
CELL = (128, 0, 128)   # atlas cell (x, y, size) of RdtStartVgcCircle^s used only by NAV
FOCUS = 80.0
TRIM = 1.0             # px of the cursor ring hidden
WIDTH = 4.0            # mask ring width


def ring(cell=CELL[2], focus=FOCUS, trim=TRIM, width=WIDTH):
    """Alpha of the mask ring, same mapping as ring_glow.halo (pane = focus + 2 * (OUT + PAD))."""
    P = focus + 2 * (OUT + PAD)
    k = cell / P
    SS = 4
    yy, xx = np.mgrid[0:cell * SS, 0:cell * SS]
    r = np.hypot((xx + .5) / SS - cell / 2, (yy + .5) / SS - cell / 2) / k
    r0 = focus / 2 + OUT - trim
    a = ((r >= r0) & (r <= r0 + width)).astype(float)
    a = a.reshape(cell, SS, cell, SS).mean((1, 3))
    return (a * 255 + .5).astype(np.uint8)


# ---- v197: mask + halo ----------------------------------------------------------------------
# Even as a true circle (focus radius 45) the cursor fills its quad, so its outer anti-aliased
# half pixel is cut flat at 0/90/180/270 deg. Without a mask that shows; with a mask alone the
# nav cursor loses its halo and looks thinner than the avatar / All Software ones.
# So both: a pill-coloured ring (free atlas cell 128,128) right after the cursor trims TRIM2 px,
# and the halo (cell 128,0, now starting at the trimmed edge) is drawn after the mask.
MASK_CELL = (128, 128, 128)
TRIM2 = 0.5


def halo_outside(cell=CELL[2], focus=FOCUS, trim=TRIM2):
    from .ring_glow import PEAK, FADE
    P = focus + 2 * (OUT + PAD)
    k = cell / P
    SS = 4
    yy, xx = np.mgrid[0:cell * SS, 0:cell * SS]
    r = np.hypot((xx + .5) / SS - cell / 2, (yy + .5) / SS - cell / 2) / k
    r0 = focus / 2 + OUT - trim
    a = np.where(r < r0, 0.0, PEAK * np.clip(1 - (r - r0) / FADE, 0, 1) ** 2)
    a = a.reshape(cell, SS, cell, SS).mean((1, 3))
    return (a * 255 + .5).astype(np.uint8)


def mask_and_halo(lyt, atlas_w=512, atlas_h=256):
    """UF_Cursor, then P_NavMask (pill colour, mask cell), then P_NavRing (halo)."""
    ps = flyt.parts(lyt)
    ring_i = flyt.find(ps, 'pic1', 'P_NavRing')
    secs = [ps[ring_i]] + ([ps[ring_i + 1]] if ps[ring_i + 1][0] == 'usd1' else [])
    del ps[ring_i:ring_i + len(secs)]
    m = bytearray(secs[0][1])
    flyt.set_name(m, 'P_NavMask')
    m[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = bytes(list(PILL_VTX) + [255]) * 4
    x, y, s = MASK_CELL
    u0, u1 = (x + 1) / atlas_w, (x + s - 1) / atlas_w
    v0, v1 = (y + 1) / atlas_h, (y + s - 1) / atlas_h
    flyt.set_uvs(m, u0, v0, u1, v0, u0, v1, u1, v1)
    cur = flyt.find(ps, 'prt1', 'UF_Cursor')
    j = cur + 2 if ps[cur + 1][0] == 'usd1' else cur + 1
    ps[j:j] = [('pic1', m), ('usd1', usd.build([]))] + secs
    out = flyt.rebuild(lyt, ps)
    return usd.edit_layout(out, {'P_NavMask': usd.bind([PILL_ID], [PILL_ID])})

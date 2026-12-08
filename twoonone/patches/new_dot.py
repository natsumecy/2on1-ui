"""The "new" badge dot (IconNew) without a clipped edge.

The dot is a shader circle (S_RoundRadius) as wide as its quad, so the anti-aliased pixels just
outside the circle are cut off by the quad. Whether that shows depends on where the quad lands
on the pixel grid: on the HOME nav bar the buttons are not a whole number of pixels apart, so
every other button's dot lost about 0.6 px on one side (measured on the console, 23.5.0).

A same-colour drop shadow of 1 px at distance 0 is drawn around the quad, so it supplies the
missing edge pixels: on the console every test dot came out round, about 5 % larger in area
(2 px was visibly bigger and softer). The colour is the palette slot of whatever is the dot's
outer edge: the fill (C_W) or, for the stock dot with a white outline, the outline.

The dot is used as a part (prt1 'IconNew') whose property override usually replaces the dot's
user data, so each override gets the shadow too; parts without an override use IconNew.bflyt's.
"""
from struct import pack, unpack_from

from ..formats import flyt, usd

PART = b'IconNew\0'
SIZE = 1.0


def shadow(ents):
    """ents + a same-colour 1 px drop shadow (existing shadow keys replaced)."""
    border = usd.get(ents, 'S_BorderDrawMode', [0])[0] and usd.get(ents, 'S_BorderSize', [0.0])[0] > 0
    slot = usd.get(ents, 'S_BorderColorSelect0')[0] if border else usd.get(ents, 'C_W')[0]
    out = [e for e in ents if not e[0].startswith('S_DropShadow')]
    return out + [['S_DropShadowDrawMode', usd.INT, [1]], ['S_DropShadowVolume', usd.FLOAT, [1.0]],
                  ['S_DropShadowColorSelect', usd.INT, [slot]], ['S_DropShadowColor', usd.FLOAT, [1.0, 1.0, 1.0, 1.0]],
                  ['S_DropShadowAngle', usd.FLOAT, [1.570796012878418]], ['S_DropShadowDistance', usd.FLOAT, [0.0]],
                  ['S_DropShadowSize', usd.FLOAT, [SIZE]], ['S_DropShadowFunction', usd.INT, [5]],
                  ['S_DropShadowKnockout', usd.INT, [1]]]


def _part(p):
    """prt1 payload of an IconNew part with its override's user data softened (or unchanged)."""
    n = unpack_from('<I', p, 76)[0]
    names = 76 + 12 + 40 * n
    if bytes(p[names:names + len(PART)]) != PART:
        return p
    ud = unpack_from('<I', p, 88 + 32)[0] if n == 1 else 0
    if not ud:
        return p                                  # no user data override: IconNew.bflyt's applies
    assert bytes(p[88:97]) == b'P_Base_00', 'unexpected IconNew override'
    i = ud - 8                                    # offsets count from the section start
    assert bytes(p[i:i + 4]) == b'usd1' and i + unpack_from('<I', p, i + 4)[0] == len(p)
    u = usd.build(shadow(usd.parse(bytes(p[i + 8:]))))
    return bytearray(p[:i]) + b'usd1' + pack('<I', 8 + len(u)) + bytes(u)


def layout(lyt):
    """Every IconNew part's override in one layout; returns (layout, parts changed)."""
    ps = flyt.parts(lyt)
    k = 0
    for j, (t, p) in enumerate(ps):
        if t == 'prt1':
            q = _part(p)
            if q is not p:
                ps[j] = (t, q)
                k += 1
    return (flyt.rebuild(lyt, ps) if k else lyt), k


def archive(files):
    """IconNew.bflyt's dot and every IconNew part override in one archive (edited copy); count."""
    out, k = dict(files), 0
    if 'blyt/IconNew.bflyt' in out:
        out['blyt/IconNew.bflyt'] = usd.edit_layout(out['blyt/IconNew.bflyt'], {'P_Base_00': shadow})
        k += 1
    for name in sorted(out):
        if name.startswith('blyt/') and name != 'blyt/IconNew.bflyt':
            out[name], n = layout(out[name])
            k += n
    return out, k


# ---- the dot under the focused nav cursor ---------------------------------------------------
# The nav buttons' pill-coloured mask ring (nav_mask, focus radius 44.75-48.75) lies right on the
# dot (centre 45 px from the button centre, radius 4 + 1 shadow), and the cursor covers its inner
# half: a focused button hid its dot completely. Stock draws the cursor over the dot, the outer
# half showing. The mask is a texture cell shared by the nav buttons, so it gets a hole where the
# dots are; the cursor has no flat spot at 45 deg, so the hole changes nothing on other buttons.
HOLE = 4.0 + SIZE + 1.0        # dot radius + shadow + margin (px)


def mask_hole(alpha, centres, focus, out, pad):
    """Mask ring alpha (cell px, same mapping as nav_mask.ring) with soft holes at `centres`
    (layout px from the button centre, y up)."""
    import numpy as np
    cell = alpha.shape[0]
    k = cell / (focus + 2 * (out + pad))
    SS = 4
    yy, xx = np.mgrid[0:cell * SS, 0:cell * SS]
    x = ((xx + .5) / SS - cell / 2) / k
    y = (cell / 2 - (yy + .5) / SS) / k
    keep = np.ones(xx.shape)
    for cx, cy in centres:
        keep *= np.hypot(x - cx, y - cy) > HOLE
    keep = keep.reshape(cell, SS, cell, SS).mean((1, 3))
    return (alpha * keep + .5).astype(np.uint8)

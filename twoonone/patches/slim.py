"""Memory diet for layout archives.

Alpha-only BC3 textures (white colour block + alpha block) are re-stored as BC4 with a
(1, 1, 1, R) channel mapping: BC3's alpha half *is* a BC4 block, so the conversion is
lossless and halves the texture memory.
"""

from ..formats import bntx

BC3, BC4 = 0x1c01, 0x1d01
WHITE_BLOCK = bytes.fromhex('ffffffff00000000')          # colour endpoints white, indices 0
COMP_ALPHA_FROM_R = 0x02010101                          # r, g, b = one; a = R  (as stock ^s BC4 icons)


def alpha_only_bc3(b, t):
    """True if every colour block of this BC3 texture is plain white."""
    if t['fmt'] != BC3 or t['mips'] != 1:
        return False
    wb, hb = -(-t['w'] // 4), -(-t['h'] // 4)
    lin = bntx.deswizzle(bntx.raw(b, t), wb, hb, 16, 1 << (t['layout'] & 7))
    return all(lin[i + 8:i + 16] == WHITE_BLOCK for i in range(0, len(lin), 16))


def bc3_to_bc4(b, names=None):
    """Convert alpha-only BC3 textures (all, or only `names`) to BC4. Returns (new bntx, converted names)."""
    rep, done = {}, []
    for t in bntx.textures(b):
        if names is not None and t['name'] not in names:
            continue
        if not alpha_only_bc3(b, t):
            continue
        bhl = t['layout'] & 7
        wb, hb = -(-t['w'] // 4), -(-t['h'] // 4)
        lin = bntx.deswizzle(bntx.raw(b, t), wb, hb, 16, 1 << bhl)
        alpha = b''.join(lin[i:i + 8] for i in range(0, len(lin), 16))
        rep[t['name']] = (bntx.swizzle(alpha, wb, hb, 8, 1 << bhl), t['w'], t['h'], bhl, BC4, COMP_ALPHA_FROM_R)
        done.append(t['name'])
    return (bntx.repack(b, rep) if rep else b), done

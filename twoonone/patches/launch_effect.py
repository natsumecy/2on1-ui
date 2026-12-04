"""Game-launch glow (EffectLaunch_00^t, quarter of a soft square, mirrored) with rounded corners.
Stock alpha is separable f(x)*f(y)/255 -> square corners behind the theme's rounded icons. Here alpha =
f(s) with s the distance inside a rounded rectangle (corner centre at C texels), same edge profile f."""
from ..formats import bntx, flyt


def _sections(d):
    return list(flyt.sections(d))


def _decode_rgba(b, t):
    """RGBA image (PIL) of a block-compressed texture (NS1 block-linear layout)."""
    import texture2ddecoder as t2d
    from PIL import Image
    kind, blk, bpe = bntx.FORMATS[t['fmt'] >> 8]
    w, h = t['w'], t['h']
    wb, hb = (w + blk - 1) // blk, (h + blk - 1) // blk
    lin = bntx.deswizzle(bntx.raw(b, t), wb, hb, bpe, 1 << (t['layout'] & 7), ns1=True)
    px = getattr(t2d, 'decode_' + kind)(lin, wb * blk, hb * blk)
    return Image.frombytes('RGBA', (wb * blk, hb * blk), px, 'raw', 'BGRA').crop((0, 0, w, h))

import numpy as np
from .navanim import common as navanim
TEX, C = 'EffectLaunch_00^t', 38.0

def rebuild(b):
    t = next(t for t in bntx.textures(b) if t['name'] == TEX)
    a = np.array(_decode_rgba(b, t)).astype(float)
    w, h = t['w'], t['h']
    prof = a[h - 10, :, 1]                                   # edge profile along x (far from the corner)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    s = np.minimum(xx, yy)
    corner = (xx < C) & (yy < C)
    s = np.where(corner, C - np.hypot(C - xx, C - yy), s)
    alpha = np.interp(s - 0.5, np.arange(w), prof)
    alpha = np.clip(alpha, 0, 255)
    W, H = (w + 3) // 4 * 4, (h + 3) // 4 * 4
    g = np.zeros((H, W)); g[:h, :w] = alpha; g[:h, w:] = alpha[:, -1:]; g[h:, :] = g[h - 1:h, :]
    r = np.full((H, W), 255.0)
    blocks = b''.join(navanim.bc3_alpha_block(r[y*4:y*4+4, x*4:x*4+4].astype(np.uint8)) + navanim.bc3_alpha_block((g[y*4:y*4+4, x*4:x*4+4] + 0.5).astype(np.uint8))
                      for y in range(H // 4) for x in range(W // 4))
    data = bntx.swizzle(blocks, W // 4, H // 4, 16, 1 << (t['layout'] & 7))
    assert len(data) == t['size'], (len(data), t['size'])
    return {TEX: (data, w, h, t['layout'] & 7, None, None)}, alpha

"""Screen header icons (top left of Settings, Controllers, Album, ...) in the new icon style.

The program picks the header icon by texture name (e.g. IcoSet_64^t), a 64x64 BC5 texture with
R = white and G = alpha (comp 0x03020202). The replacement shape comes from a white-on-
transparent PNG supplied by the user (not shipped). It is scaled so that its bounding box has
the same size as the stock icon's (stock icons fill 48 of 64 px; NS2 80-px icons fill 56) and
centred, rendered with box filtering from a supersampled image. Same size and format: no
memory cost.
"""
import numpy as np
from PIL import Image

from ..formats import bntx, texcodec


def _bbox(a, thr=128):
    ys, xs = np.where(a > thr)
    return xs.min(), xs.max() + 1, ys.min(), ys.max() + 1


def render(png_path, target_span, size=64):
    """Alpha (size x size) of the PNG's shape scaled to `target_span` px and centred."""
    src = Image.open(png_path).convert('RGBA')
    a = np.asarray(src)[..., 3]
    x0, x1, y0, y1 = _bbox(a)
    span = max(x1 - x0, y1 - y0)
    s = target_span / span
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = size / s / 2
    box = (cx - half, cy - half, cx + half, cy + half)
    big = Image.fromarray(a).resize((src.width * 8, src.height * 8), Image.BICUBIC)
    out = big.resize((size, size), Image.BOX, box=tuple(v * 8 for v in box))
    return np.asarray(out, np.uint8)


def replace(bntx_bytes, name, alpha):
    t = bntx.texture(bntx_bytes, name)
    assert (t['w'], t['h'], t['fmt']) == (64, 64, 0x1e01), t
    bhl = t['layout'] & 7
    data = texcodec.bc5(np.full_like(alpha, 255), alpha, 1 << bhl)
    return bntx.repack(bntx_bytes, {name: (data, 64, 64, bhl, None, None)})

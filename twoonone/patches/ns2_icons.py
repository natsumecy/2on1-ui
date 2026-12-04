"""HOME nav icons from the successor's own icon images (user-supplied, not shipped).

Each icon is fitted into the 64 x 56 icon cell at a fixed box (its longer side spans the box,
centred on it) and rendered with crisp edges: the source alpha is upsampled 8x (bicubic),
thresholded at 50 %, then box-filtered down - one clean anti-aliased edge, no soft halo.
The decide-animation atlases (ns2_* modules) start from these alphas.
"""
import numpy as np
from PIL import Image

W, H = 64, 56
SS = 8
# input name read by the animation modules: (successor icon image, box x0, x1, y0, y1 in the cell)
ICONS = {
    'news_ns1.npy': ('Icon80News_A.png', 10, 54, 6, 47),
    'shop_ns1.npy': ('Icon80Shop_A.png', 11, 53, 5, 46),
    'RdtIcoPvr_00.npy': ('Icon80Album_A.png', 5, 51, 13, 46),
    'RdtIcoHomeSplayFrame.npy': ('Icon80Splay_A.png', 10, 54, 10, 46),
    'RdtIcoCtrl_00.npy': ('Icon80Ctrl_A.png', 5, 59, 1, 55),
    'RdtIcoHomeVgc.npy': ('Icon80Vgc_A.png', 16, 48, 8, 48),
    'RdtIcoPwrForm.npy': ('Icon80Sleep_A.png', 13, 51, 6, 48),
}


def _bbox(a, thr=128):
    ys, xs = np.where(a > thr)
    return xs.min(), xs.max() + 1, ys.min(), ys.max() + 1


def render(png_path, x0, x1, y0, y1, w=W, h=H, pad=200):
    """uint8 alpha (h, w) of the image's shape fitted to the box, crisp edges."""
    src = np.pad(np.asarray(Image.open(png_path).convert('RGBA'))[..., 3], pad)
    sx0, sx1, sy0, sy1 = _bbox(src)
    s = max(x1 - x0, y1 - y0) / max(sx1 - sx0, sy1 - sy0)
    cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
    # output pixel u covers source x in [cx + (u - tx) / s, ...]
    box = (cx - tx / s, cy - ty / s, cx + (w - tx) / s, cy + (h - ty) / s)
    big = Image.fromarray(src).resize((src.shape[1] * SS, src.shape[0] * SS), Image.BICUBIC)
    crop = big.crop(tuple(int(round(v * SS)) for v in box))
    # supersampled binary shape at SS x the output, then box down
    hi = crop.resize((w * SS, h * SS), Image.BICUBIC)
    hard = Image.fromarray(((np.asarray(hi) >= 128) * 255).astype(np.uint8))
    return np.asarray(hard.resize((w, h), Image.BOX), np.uint8)


def render_all(png_dir):
    """{input name: alpha} for every nav icon."""
    import os
    return {name: render(os.path.join(png_dir, png), *box) for name, (png, *box) in ICONS.items()}


def render_centred(png_path, width, w, h, pad=0):
    """uint8 alpha (h, w): the image's shape scaled to `width` px wide, centred, crisp edges
    (crop scaled straight to 8x the output with bicubic, thresholded at 50 %, box-filtered down).
    Used for the 2x NSO mark (v208)."""
    src = np.asarray(Image.open(png_path).convert('RGBA'))[..., 3]
    if pad:
        src = np.pad(src, pad)
    x0, x1, y0, y1 = _bbox(src)
    s = width / (x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box = (cx - w / 2 / s, cy - h / 2 / s, cx + w / 2 / s, cy + h / 2 / s)
    hi = Image.fromarray(src).resize((w * SS, h * SS), Image.BICUBIC, box=box)
    hard = Image.fromarray(((np.asarray(hi) >= 128) * 255).astype(np.uint8))
    return np.asarray(hard.resize((w, h), Image.BOX), np.uint8)

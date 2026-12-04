"""The game card icon beside the game title (HOME / Flaunch title balloon, P_Card / P_CardLine /
P_CardDash, switched by the balloon's CardStatus animation).

Two kinds:
- physical card (CardStatus frames 6 / 7): the colour card IcoGameCard_P_In^w / P_Out^w with
  the outline IcoGameCard_P_InLine^t / P_OutLine^t and the dashed slot P_OutDashLine^t. They
  become the successor's rounded ones (HomeBalloonCard*, from the user's dump; 72 x 72, the card
  sits at the same place in the texture, so the 42 x 42 panes are unchanged). The colour cards
  are stored uncompressed (R8G8B8A8) so the label stays sharp.
- virtual card (frames 0 / 1): the white silhouette IcoGameCardIn_64^s / Out_64^s, drawn in the
  accent. Its corners are rounded here like the successor's card (radius 0.1 x card width), the
  dashed one as a rounded stroke; no successor file is needed.
"""
import os

import numpy as np

from ..formats import bntx, texcodec

NS2 = {  # NS1 texture: (successor png, kind)
    'IcoGameCard_P_In^w': ('HomeBalloonCard01In', 'rgba'),
    'IcoGameCard_P_Out^w': ('HomeBalloonCard01Out', 'rgba'),
    'IcoGameCard_P_InLine^t': ('HomeBalloonCardInOutline', 'line'),
    'IcoGameCard_P_OutLine^t': ('HomeBalloonCardOutOutline', 'line'),
    'IcoGameCard_P_OutDashLine^t': ('HomeBalloonCardDashline', 'line'),
}
RGBA8 = 0x0b01                       # R8G8B8A8_UNORM
IDENTITY = 0x05040302                # R, G, B, A
LINE_COMP = 0x03020202               # white from R, alpha from G (the stock outlines' mapping)
MONO = ('IcoGameCardIn_64^s', 'IcoGameCardOut_64^s')
RADIUS = 0.1                         # of the card width (successor HomeBalloonCard01In: ~4 of 40)
SS = 8                               # supersampling of the rounded corners


def ns2_textures(b, png_dir):
    from PIL import Image
    rep = {}
    for name, (png, kind) in NS2.items():
        img = np.array(Image.open(os.path.join(png_dir, png + '.png')).convert('RGBA'))
        h, w = img.shape[:2]
        assert h % 4 == 0 and w % 4 == 0, (png, w, h)
        bh = bntx.texture(b, name)['layout'] & 7
        if kind == 'rgba':
            data = texcodec.swizzle(img.tobytes(), w, h, 4, 1 << bh)
            rep[name] = (data, w, h, bh, RGBA8, IDENTITY)
        else:
            assert bntx.texture(b, name)['comp'] == LINE_COMP
            rep[name] = (texcodec.bc5(img[..., 0], img[..., 3], 1 << bh), w, h, bh, None, None)
    return bntx.repack(b, rep)


def _rounded_cov(h, w, x0, y0, x1, y1, r):
    """Coverage (0..1) of the rounded rect [x0, x1) x [y0, y1) with corner radius r, per texel."""
    ys = (np.arange(h * SS) + 0.5) / SS
    xs = (np.arange(w * SS) + 0.5) / SS
    X, Y = np.meshgrid(xs, ys)
    cx = np.clip(X, x0 + r, x1 - r)
    cy = np.clip(Y, y0 + r, y1 - r)
    inside = ((X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
              & ((X - cx) ** 2 + (Y - cy) ** 2 <= r * r))
    return inside.reshape(h, SS, w, SS).mean((1, 3))


def round_mono(a):
    """Round a silhouette's corners (alpha uint8). Solid: the alpha times a rounded mask. Stroke
    (the dashed slot): each corner square redrawn as a rounded stroke of the same width."""
    h, w = a.shape
    ys, xs = np.where(a >= 128)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    r = RADIUS * (x1 - x0)
    run = 0                                                      # stroke width: along the diagonal
    while run < min(x1 - x0, y1 - y0) and a[y0 + run, x0 + run] >= 128:
        run += 1
    out = a.astype(float)
    outer = _rounded_cov(h, w, x0, y0, x1, y1, r)
    if run > (x1 - x0) // 3:                                     # solid
        return np.round(out * outer).astype(np.uint8)
    inner = _rounded_cov(h, w, x0 + run, y0 + run, x1 - run, y1 - run, max(r - run, 0.0))
    ring = np.clip(outer - inner, 0, 1) * 255
    c = int(np.ceil(r)) + run + 1                                # corner squares only
    for yy, xx in ((slice(y0, y0 + c), slice(x0, x0 + c)), (slice(y0, y0 + c), slice(x1 - c, x1)),
                   (slice(y1 - c, y1), slice(x0, x0 + c)), (slice(y1 - c, y1), slice(x1 - c, x1))):
        out[yy, xx] = ring[yy, xx]
    return np.round(out).astype(np.uint8)


def mono_textures(b):
    """The two silhouettes (BC4, white with alpha from R) with rounded corners."""
    rep = {}
    for name in MONO:
        t = bntx.texture(b, name)
        assert t['fmt'] >> 8 == 0x1d and t['comp'] == 0x02010101, name
        bh = t['layout'] & 7
        wb, hb = t['w'] // 4, t['h'] // 4
        lin = bntx.deswizzle(bntx.raw(b, t), wb, hb, 8, 1 << bh)
        a = texcodec.bc4_decode(lin, t['w'], t['h'])
        rep[name] = (texcodec.bc4(round_mono(a), 1 << bh), t['w'], t['h'], bh, None, None)
    return bntx.repack(b, rep)

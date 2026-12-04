"""Settings Mii / amiibo logos on a transparent background, like the successor's.

The stock logos (Set.szs SetMiiLogo^o 160 x 110, SetAmiiboLogo^o 290 x 96) are opaque BC1 with a
white background, a white sticker in the dark theme. The successor shows them without background:
- Mii: the same two-tone logo in both themes -> the background (white, connected to the border)
  becomes transparent; the outline's anti-aliasing towards it is un-blended against white.
- amiibo: black letters in the light theme, white in the dark one, the coloured marks unchanged ->
  the texture becomes two cells stacked (290 x 192): the letters as a white mask (top) and the
  coloured marks with alpha (bottom). P_Logo shows the top cell bound to palette 9 (main text), a
  copy P_LogoMarks shows the bottom cell unbound.
"""
import numpy as np

from ..formats import bntx, flyt, texcodec, usd

MII, AMIIBO = 'SetMiiLogo^o', 'SetAmiiboLogo^o'
BC3 = 0x1c01
TEXT_ID = 9


def _decode(b, name):
    import texture2ddecoder as t2d
    t = bntx.texture(b, name)
    kind, blk, bpe = bntx.FORMATS[t['fmt'] >> 8]
    wb, hb = -(-t['w'] // blk), -(-t['h'] // blk)
    lin = bntx.deswizzle(bntx.raw(b, t), wb, hb, bpe, 1 << (t['layout'] & 7))
    px = np.frombuffer(getattr(t2d, 'decode_' + kind)(lin, wb * blk, hb * blk), np.uint8).reshape(hb * blk, wb * blk, 4)
    return px[:t['h'], :t['w'], [2, 1, 0, 3]].astype(np.float64), t


def _pad4(a):
    h, w = a.shape[:2]
    H, W = -(-h // 4) * 4, -(-w // 4) * 4
    out = np.zeros((H, W) + a.shape[2:], a.dtype)
    out[:h, :w] = a
    return out


def _encode(rgb, alpha, t):
    bh = t['layout'] & 7
    data = texcodec.bc3(_pad4(np.clip(np.round(rgb), 0, 255).astype(np.uint8)),
                        _pad4(np.clip(np.round(alpha), 0, 255).astype(np.uint8)), 1 << bh)
    return data, bh


def _dilate(m, n=1):
    for _ in range(n):
        d = m.copy()
        d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
        m = d
    return m


def _border_white(rgb, thr=232):
    """Near-white pixels connected to the image border."""
    from collections import deque
    white = rgb.min(2) >= thr
    h, w = white.shape
    seen = np.zeros_like(white)
    q = deque((y, x) for y in range(h) for x in (0, w - 1) if white[y, x])
    q.extend((y, x) for x in range(w) for y in (0, h - 1) if white[y, x])
    for y, x in q:
        seen[y, x] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and white[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def mii(b):
    px, t = _decode(b, MII)
    rgb = px[:, :, :3]
    bg = _border_white(rgb)
    alpha = np.where(bg, 0.0, 255.0)
    # anti-aliased rim next to the background: un-blend against white towards the outline colour
    rim = _dilate(bg, 2) & ~bg
    outline = np.median(rgb[rim & (rgb.min(2) < 160)], axis=0) if (rim & (rgb.min(2) < 160)).any() else np.array([60, 110, 115.0])
    lum_o = outline.mean()
    a = np.clip((255 - rgb.mean(2)) / max(255 - lum_o, 1), 0, 1)
    alpha = np.where(rim, a * 255, alpha)
    rgb = np.where(rim[..., None], outline, rgb)
    rgb = np.where(bg[..., None], outline, rgb)          # colour under alpha 0 = outline (clean filtering)
    data, bh = _encode(rgb, alpha, t)
    return bntx.repack(b, {MII: (data, t['w'], t['h'], bh, BC3, None)})


def amiibo(b):
    px, t = _decode(b, AMIIBO)
    rgb = px[:, :, :3]
    sat = rgb.max(2) - rgb.min(2)
    marks = sat > 40
    marks = _dilate(marks, 1) & (rgb.min(2) < 250)
    # letters: dark, unsaturated -> coverage from darkness
    letters_a = np.where(marks, 0.0, np.clip(255 - rgb.mean(2), 0, 255))
    letters_a[letters_a < 8] = 0
    # marks: each pixel takes the colour of the most saturated core pixel within 3 px (the mark's
    # flat colour), its alpha = its distance from white relative to that colour's
    h, w = rgb.shape[:2]
    col = np.zeros_like(rgb)
    a = np.zeros((h, w))
    for y, x in zip(*np.nonzero(marks)):
        y0, y1, x0, x1 = max(0, y - 3), min(h, y + 4), max(0, x - 3), min(w, x + 4)
        win = sat[y0:y1, x0:x1]
        k = np.unravel_index(np.argmax(win), win.shape)
        c = rgb[y0 + k[0], x0 + k[1]]
        col[y, x] = c
        a[y, x] = np.clip((255 - rgb[y, x]).sum() / max((255 - c).sum(), 1), 0, 1)
    big_rgb = np.zeros((2 * h, w, 3))
    big_a = np.zeros((2 * h, w))
    big_rgb[:h] = 255
    big_a[:h] = letters_a
    big_rgb[h:] = np.clip(col, 0, 255)
    big_a[h:] = a * 255
    data, bh = _encode(big_rgb, big_a, t)
    return bntx.repack(b, {AMIIBO: (data, w, 2 * h, bh, BC3, None)})


def amiibo_layout(lyt):
    """P_Logo -> top cell bound to the main text colour; P_LogoMarks (copy) -> bottom cell."""
    ps = flyt.parts(lyt)
    i = flyt.find(ps, 'pic1', 'P_Logo')
    logo = ps[i][1]
    marks = bytearray(logo)
    flyt.set_uvs(logo, 0, 0, 1, 0, 0, 0.5, 1, 0.5)
    flyt.set_name(marks, 'P_LogoMarks')
    flyt.set_uvs(marks, 0, 0.5, 1, 0.5, 0, 1, 1, 1)
    j = i + 1
    while j < len(ps) and ps[j][0] == 'usd1':
        j += 1
    ps[j:j] = [('pic1', marks)]
    out = flyt.rebuild(lyt, ps)
    return usd.edit_layout(out, {'P_Logo': usd.bind([TEXT_ID])})

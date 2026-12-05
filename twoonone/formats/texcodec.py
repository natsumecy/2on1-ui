"""Block-compression encoders for single-channel (alpha/shape) textures, output already swizzled."""
from struct import pack

from .bntx import swizzle


def bc4_block(px):
    """8-byte BC4 (= BC3 alpha) block for a 4x4 uint8 array; exhaustive nearest palette index."""
    mx, mn = int(px.max()), int(px.min())
    if mx == mn:
        return bytes([mx, mn]) + bytes(6)
    pal = [mx, mn] + [((7 - k) * mx + k * mn) // 7 for k in range(1, 7)]
    idx = [min(range(8), key=lambda i: abs(pal[i] - int(v))) for v in px.flatten()]
    bits = sum(i << (3 * p) for p, i in enumerate(idx))
    return bytes([mx, mn]) + bits.to_bytes(6, 'little')


def _blocks(a):
    hb, wb = a.shape[0] // 4, a.shape[1] // 4
    return hb, wb, [a[y * 4:y * 4 + 4, x * 4:x * 4 + 4] for y in range(hb) for x in range(wb)]


def bc4(a, bh):
    """BC4 texture from a uint8 array (dims multiple of 4); bh = block height in GOBs."""
    hb, wb, blocks = _blocks(a)
    return swizzle(b''.join(bc4_block(p) for p in blocks), wb, hb, 8, bh)


def bc3_alpha(a, bh):
    """BC3 texture with white colour and `a` as alpha."""
    hb, wb, blocks = _blocks(a)
    white = pack('<HHI', 0xffff, 0xffff, 0)
    return swizzle(b''.join(bc4_block(p) + white for p in blocks), wb, hb, 16, bh)


def bc5(r, g, bh):
    """BC5 texture from two uint8 channels."""
    hb, wb, rb = _blocks(r)
    _, _, gb = _blocks(g)
    return swizzle(b''.join(bc4_block(x) + bc4_block(y) for x, y in zip(rb, gb)), wb, hb, 16, bh)


def _rgb565(c):
    r, g, b = (int(round(v)) for v in c)
    return ((r * 31 + 127) // 255) << 11 | ((g * 63 + 127) // 255) << 5 | ((b * 31 + 127) // 255)


def _from565(v):
    return ((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)


def bc1_block(px):
    """8-byte BC1 block (opaque, 4-colour mode) for a 4x4x3 uint8 array: endpoints at the
    extremes along the block's principal colour axis, nearest palette index per pixel."""
    import numpy as np
    p = px.reshape(16, 3).astype(float)
    mean = p.mean(0)
    cov = np.cov((p - mean).T) if p.std() > 0 else np.zeros((3, 3))
    axis = np.linalg.eigh(cov)[1][:, -1] if cov.any() else np.array([1.0, 1.0, 1.0]) / 3 ** .5
    t = (p - mean) @ axis
    hi, lo = p[t.argmax()], p[t.argmin()]
    c0, c1 = _rgb565(hi), _rgb565(lo)
    if c0 < c1:
        c0, c1 = c1, c0
    if c0 == c1:
        return pack('<HHI', c0, c1, 0)
    e0, e1 = np.array(_from565(c0), float), np.array(_from565(c1), float)
    pal = np.array([e0, e1, (2 * e0 + e1) / 3, (e0 + 2 * e1) / 3])
    idx = ((p[:, None, :] - pal[None]) ** 2).sum(2).argmin(1)
    return pack('<HHI', c0, c1, sum(int(i) << (2 * k) for k, i in enumerate(idx)))


def bc1(rgb, bh):
    """BC1 texture from an (h, w, 3) uint8 array (dims multiple of 4)."""
    h, w = rgb.shape[:2]
    blocks = [rgb[y * 4:y * 4 + 4, x * 4:x * 4 + 4] for y in range(h // 4) for x in range(w // 4)]
    return swizzle(b''.join(bc1_block(b) for b in blocks), w // 4, h // 4, 8, bh)


def bc3(rgb, alpha, bh):
    """BC3 texture: colour from an (h, w, 3) uint8 array, alpha from an (h, w) uint8 array."""
    h, w = rgb.shape[:2]
    out = []
    for y in range(h // 4):
        for x in range(w // 4):
            out.append(bc4_block(alpha[y * 4:y * 4 + 4, x * 4:x * 4 + 4]) + bc1_block(rgb[y * 4:y * 4 + 4, x * 4:x * 4 + 4]))
    return swizzle(b''.join(out), w // 4, h // 4, 16, bh)


def bc4_decode(lin, w, h):
    """uint8 (h, w) array from linear (deswizzled) BC4 blocks."""
    import numpy as np
    out = np.zeros((h, w), np.uint8)
    k = 0
    for by in range(h // 4):
        for bx in range(w // 4):
            a0, a1 = lin[k], lin[k + 1]
            bits = int.from_bytes(lin[k + 2:k + 8], 'little')
            if a0 > a1:
                pal = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
            else:
                pal = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
            for p in range(16):
                out[by * 4 + p // 4, bx * 4 + p % 4] = pal[(bits >> (3 * p)) & 7]
            k += 8
    return out


def bc5_decode(lin, w, h):
    """(r, g) uint8 (h, w) arrays from linear (deswizzled) BC5 blocks."""
    n = len(lin) // 16
    r = b''.join(lin[16 * i:16 * i + 8] for i in range(n))
    g = b''.join(lin[16 * i + 8:16 * i + 16] for i in range(n))
    return bc4_decode(r, w, h), bc4_decode(g, w, h)

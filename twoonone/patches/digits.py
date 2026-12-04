"""HUD digits (OceanFontNumL^d, 0-9 stacked vertically, 8-bit alpha) from the successor's HUD font.

The font is the successor's own jet_hud (user-supplied: Font2/Font.Nin_Ounce_NVN2.bfarc.zs from
any successor system applet; zstd SARC, scft/jet_hud.bfttf, XOR-obfuscated TTF). Each digit is
drawn into a 480 x 720 frame at a fixed size and per-digit position (PLACE), then reduced into its
cell like the first SVG version: scaled to 6/7 x 3/4 of the cell (Lanczos) and placed at
(w/14, g/6).

Our hand-tuned shapes differ from the font in a few digits (0, 2, 8, 9 reshaped, edges); that
difference is stored as a per-pixel correction (assets/digits/correction_<w>x<h>.png, the target
minus the font rendering, modulo 256), so the repository carries no glyph outlines, only the
adjustment, and the result is exact.
"""
import io
import os

import numpy as np

from ..formats import bntx, sarc

TEX = 'OceanFontNumL^d'
ASSETS = os.path.join(os.path.dirname(__file__), '..', 'assets', 'digits')
FRAME_W, FRAME_H = 480, 720
FONT_PX = 563            # digit 7 (flat top and base) as tall as our shapes
PLACE = {}            # digit: (x, y) drawing origin in the frame; filled from assets/digits/place.txt


def _place():
    if not PLACE:
        for line in open(os.path.join(ASSETS, 'place.txt')):
            if line.strip() and not line.startswith('#'):
                d, x, y = line.split()
                PLACE[int(d)] = (int(x), int(y))
    return PLACE


def font_from_archive(raw):
    """jet_hud TTF bytes from the successor's font archive (.bfarc.zs or decompressed)."""
    if raw[:4] != b'SARC':
        import zstandard
        raw = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)).read()
    b = sarc.read(raw)['scft/jet_hud.bfttf']
    key = bytes(x ^ y for x, y in zip(b[:4], bytes.fromhex('7f9a0218')))     # obfuscation key from the magic
    n = int.from_bytes(bytes(x ^ y for x, y in zip(b[4:8], key)), 'big')
    return bytes(c ^ key[i % 4] for i, c in enumerate(b[8:8 + n]))


def frames(ttf):
    """{digit: 480 x 720 uint8 alpha} drawn with the font."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(io.BytesIO(ttf), FONT_PX)
    out = {}
    for d, (x, y) in _place().items():
        im = Image.new('L', (FRAME_W, FRAME_H))
        ImageDraw.Draw(im).text((x, y), str(d), font=font, fill=255)
        out[d] = im
    return out


def atlas(glyphs, w, h):
    """The digit atlas (h x w, ten cells of h/10) from 480 x 720 glyph frames."""
    from PIL import Image
    g = h // 10
    out = np.zeros((h, w), np.uint8)
    for d in range(10):
        tile = Image.new('L', (w, g))
        tile.paste(glyphs[d].resize((w * 6 // 7, g * 3 // 4), Image.LANCZOS), (w // 14, g // 6))
        out[d * g:(d + 1) * g] = np.asarray(tile)
    return out


def correction(w, h):
    from PIL import Image
    return np.asarray(Image.open(os.path.join(ASSETS, 'correction_%dx%d.png' % (w, h))).convert('L'))


def digits(ttf, w, h):
    return ((atlas(frames(ttf), w, h).astype(np.uint16) + correction(w, h)) % 256).astype(np.uint8)


def texture(b, ttf, w, h, bh=4):
    """__Combined.bntx with the w x h digit atlas (R8)."""
    lin = digits(ttf, w, h).tobytes()
    return bntx.repack(b, {TEX: (bntx.swizzle(lin, w, h, 1, 1 << bh), w, h, bh, None, None)})

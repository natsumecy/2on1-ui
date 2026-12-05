"""Build inputs taken from the user's own successor (NS2) system files.

The build needs a few successor files that this repository does not carry: the HUD font, two
sound archives and the HOME nav icon textures. `extract` finds them in the user's dump of the
successor's system applets (the extracted RomFS folders, searched recursively; titles 0400000000001000
System and 040000000000100C Overlay) and writes the
inputs folder the build reads:

    ns2-font/Font.Nin_Ounce_NVN2.bfarc.zs        HUD digits (patches.digits)
    snd/Static.SystemApplet.500.bars             HOME / My Page sounds
    snd/Static.OverlayApplet.500.bars            notification / quick settings sounds
    ns2-nav/png/Icon80<name>_A.png               nav icons, 80 x 80 white on transparent
    ns2-nav/png/HomeBalloonCard<name>.png        title balloon game card icons, 72 x 72

Usage: python -m twoonone.ns2inputs <successor romfs dump> <inputs folder>
"""
import io
import os
import sys
from struct import unpack_from

import numpy as np

from .formats import sarc

FONT = 'Font2/Font.Nin_Ounce_NVN2.bfarc.zs'
SOUNDS = ('Sound/Resource/Static.SystemApplet.500.bars.zs', 'Sound/Resource/Static.OverlayApplet.500.bars.zs')
ICONS_ARCHIVE = 'UI/Layout2Archive/Boot.SystemApplet.500.Nin_Ounce_NVN2.blarc.zs'
ICONS = ('Album', 'AlbumFill', 'Cmenu', 'CmenuFill', 'Ctrl', 'News', 'NewsFill', 'Nso', 'Set', 'Shop',
         'ShopFill', 'Sleep', 'Splay', 'SplayFill', 'Vgc')

# BNTX texture formats used by the icons: format id >> 8 -> (decoder, block size, bytes per block)
_FORMATS = {0x1d: ('bc4', 4, 8), 0x1e: ('bc5', 4, 16), 0x2d: ('astc', 4, 16)}


def _zstd(raw):
    import zstandard
    return zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)).read()


def find(root, suffix):
    """Path of the first file under root whose path ends with suffix (sorted walk), else None."""
    for d, dirs, files in sorted(os.walk(root)):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(d, f)
            if p.replace(os.sep, '/').endswith('/' + suffix):
                return p
    return None


def _textures(b):
    """{name: info} of the BRTI entries of a successor BNTX."""
    out = {}
    o = b.find(b'BRTI')
    while o >= 0:
        tile, = unpack_from('<H', b, o + 0x12)
        fmt, = unpack_from('<I', b, o + 0x1c)
        w, h = unpack_from('<2I', b, o + 0x24)
        layout, = unpack_from('<I', b, o + 0x34)
        size, = unpack_from('<I', b, o + 0x50)
        comp, = unpack_from('<I', b, o + 0x58)
        name_at, = unpack_from('<Q', b, o + 0x60)
        ptrs, = unpack_from('<Q', b, o + 0x70)
        n, = unpack_from('<H', b, name_at)
        name = b[name_at + 2:name_at + 2 + n].decode()
        out[name] = dict(fmt=fmt, w=w, h=h, layout=layout, tile=tile, size=size, comp=comp,
                         data=unpack_from('<Q', b, ptrs)[0])
        o = b.find(b'BRTI', o + 4)
    return out


def _deswizzle(src, wb, hb, bpe, bh):
    """Block-linear -> linear. The successor's GOB bit order differs from NS1's:
    address bits a4..a8 = y0, y1, x4, y2, x5."""
    gw = (wb * bpe + 63) // 64
    out = bytearray(wb * hb * bpe)
    for y in range(hb):
        for x in range(wb):
            xb = x * bpe
            a = (y // (8 * bh)) * 512 * bh * gw + (xb // 64) * 512 * bh + ((y % (8 * bh)) // 8) * 512
            a += (xb % 16) + (y & 1) * 16 + ((y >> 1) & 1) * 32 + ((xb >> 4) & 1) * 64 + ((y >> 2) & 1) * 128 \
                + ((xb >> 5) & 1) * 256
            if a + bpe <= len(src):
                out[(y * wb + x) * bpe:(y * wb + x + 1) * bpe] = src[a:a + bpe]
    return bytes(out)


def decode(b, t):
    """RGBA uint8 array of a texture, with its channel mapping applied (bytes of comp: source of
    R, G, B, A; 0 = zero, 1 = one, 2..5 = R, G, B, A of the decoded data)."""
    import texture2ddecoder as t2d
    kind, blk, bpe = _FORMATS[t['fmt'] >> 8]
    wb, hb = -(-t['w'] // blk), -(-t['h'] // blk)
    raw = b[t['data']:t['data'] + t['size']]
    lin = raw if t['tile'] == 1 else _deswizzle(raw, wb, hb, bpe, 1 << (t['layout'] & 7))
    args = (blk, blk) if kind == 'astc' else ()
    px = np.frombuffer(getattr(t2d, 'decode_' + kind)(lin, wb * blk, hb * blk, *args), np.uint8)
    px = px.reshape(hb * blk, wb * blk, 4)[:t['h'], :t['w'], [2, 1, 0, 3]]     # BGRA -> RGBA
    src = [np.zeros(px.shape[:2], np.uint8), np.full(px.shape[:2], 255, np.uint8)] + [px[..., i] for i in range(4)]
    return np.stack([src[(t['comp'] >> (8 * i)) & 0xff] for i in range(4)], -1)


def nav_icons(blarc):
    """{name: RGBA array} of the nav icons in the successor's Boot.SystemApplet layout archive."""
    b = sarc.read(_zstd(blarc) if blarc[:4] != b'SARC' else blarc)['__Combined.bntx']
    ts = _textures(b)
    return {n: decode(b, ts['Icon80%s_A' % n]) for n in ICONS}


# the title balloon's game card (physical card in / out in colour, its outline, the dashed slot)
CARDS = ('HomeBalloonCard01In', 'HomeBalloonCard01Out', 'HomeBalloonCardInOutline',
         'HomeBalloonCardOutOutline', 'HomeBalloonCardDashline')


def game_cards(blarc):
    """{name: RGBA array} of the game card icons in the same archive."""
    b = sarc.read(_zstd(blarc) if blarc[:4] != b'SARC' else blarc)['__Combined.bntx']
    ts = _textures(b)
    return {n: decode(b, ts[n]) for n in CARDS}


def extract(root, out):
    """Write the inputs folder `out` from the successor dump under `root`; returns the written paths."""
    from PIL import Image
    need = [FONT, ICONS_ARCHIVE] + list(SOUNDS)
    found = {s: find(root, s) for s in need}
    missing = [s for s, p in found.items() if not p]
    if missing:
        raise FileNotFoundError('not in the successor dump: ' + ', '.join(missing))
    written = []

    def put(rel, data):
        p = os.path.join(out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
        written.append(p)
    put('ns2-font/' + os.path.basename(FONT), open(found[FONT], 'rb').read())
    for s in SOUNDS:
        put('snd/' + os.path.basename(s)[:-3], _zstd(open(found[s], 'rb').read()))
    for n, rgba in nav_icons(open(found[ICONS_ARCHIVE], 'rb').read()).items():
        buf = io.BytesIO()
        Image.fromarray(rgba, 'RGBA').save(buf, 'PNG')
        put('ns2-nav/png/Icon80%s_A.png' % n, buf.getvalue())
    for n, rgba in game_cards(open(found[ICONS_ARCHIVE], 'rb').read()).items():
        buf = io.BytesIO()
        Image.fromarray(rgba, 'RGBA').save(buf, 'PNG')
        put('ns2-nav/png/%s.png' % n, buf.getvalue())
    return written


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for p in extract(sys.argv[1], sys.argv[2]):
        print(p)

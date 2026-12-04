"""BNTX texture containers (__Combined.bntx inside layout archives).

Textures are stored block-linear (NVIDIA GOB swizzle). `layout & 7` is log2 of the
block height in GOBs. Formats seen: 0x1a BC1, 0x1c BC3, 0x1d BC4, 0x1e BC5, 0x0b RGBA8, 0x02 R8.
"""
import re
from struct import pack_into, unpack_from

FORMATS = {0x1a: ('bc1', 4, 8), 0x1b: ('bc2', 4, 16), 0x1c: ('bc3', 4, 16), 0x1d: ('bc4', 4, 8),
           0x1e: ('bc5', 4, 16), 0x20: ('bc7', 4, 16), 0x0b: ('rgba8', 1, 4), 0x02: ('r8', 1, 1),
           0x2d: ('astc4', 4, 16), 0x09: ('rg8', 1, 2)}


def textures(b):
    """Texture headers: name, fmt, w, h, mips, layout, tile, size, data (offset), comp, brti (offset)."""
    out = []
    for m in re.finditer(b'BRTI', b):
        o = m.start()
        flags, dim, tile, swz, mips = unpack_from('<BBHHH', b, o + 0x10)
        samples, fmt, acc, w, h, d, arr, layout = unpack_from('<8I', b, o + 0x18)
        imgsize, align, comp, ttype = unpack_from('<4I', b, o + 0x50)
        nameoff, parent, ptrs = unpack_from('<3Q', b, o + 0x60)
        nl = unpack_from('<H', b, nameoff)[0]
        name = b[nameoff + 2:nameoff + 2 + nl].decode()
        data = unpack_from('<Q', b, ptrs)[0]
        out.append(dict(name=name, fmt=fmt, w=w, h=h, mips=mips, layout=layout, tile=tile,
                        size=imgsize, data=data, comp=comp, brti=o))
    return out


def texture(b, name):
    return next(t for t in textures(b) if t['name'] == name)


def set_header(b, name, flags=None, fmt=None, access=None, comp=None):
    """Header fields of one texture, data untouched: info flags (u8 at BRTI+0x10), format
    (+0x1c), access flags (+0x20), channel selector (+0x58)."""
    from struct import pack_into as _pack_into
    out = bytearray(b)
    o = texture(b, name)['brti']
    if flags is not None:
        out[o + 0x10] = flags
    for off, v in ((0x1c, fmt), (0x20, access), (0x58, comp)):
        if v is not None:
            _pack_into('<I', out, o + off, v)
    return bytes(out)


def raw(b, t):
    return bytes(b[t['data']:t['data'] + t['size']])


# ---- GOB swizzle ----

def _gob(x_bytes, y, gw, bh):
    a = (y // (8 * bh)) * 512 * bh * gw + (x_bytes // 64) * 512 * bh + ((y % (8 * bh)) // 8) * 512
    return a + ((x_bytes % 64) // 32) * 256 + ((y % 8) // 2) * 64 + ((x_bytes % 32) // 16) * 32 + (y % 2) * 16 + (x_bytes % 16)


def _gob_ns2(x_bytes, y, gw, bh):
    # successor GOB: a4=y0 a5=y1 a6=x4 a7=y2 a8=x5 (found empirically)
    a = (y // (8 * bh)) * 512 * bh * gw + (x_bytes // 64) * 512 * bh + ((y % (8 * bh)) // 8) * 512
    return a + (x_bytes % 16) + (y & 1) * 16 + ((y >> 1) & 1) * 32 + ((x_bytes >> 4) & 1) * 64 + ((y >> 2) & 1) * 128 + ((x_bytes >> 5) & 1) * 256


def deswizzle(src, wb, hb, bpe, bh, ns1=True):
    """Block-linear -> linear. wb/hb in blocks, bpe bytes per block, bh block height in GOBs."""
    gob = _gob if ns1 else _gob_ns2
    gw = (wb * bpe + 63) // 64
    out = bytearray(wb * hb * bpe)
    for y in range(hb):
        for x in range(wb):
            a = gob(x * bpe, y, gw, bh)
            if a + bpe <= len(src):
                out[(y * wb + x) * bpe:(y * wb + x + 1) * bpe] = src[a:a + bpe]
    return bytes(out)


def swizzle(lin, wb, hb, bpe, bh):
    """Linear -> block-linear (first-generation GOB order)."""
    gw = (wb * bpe + 63) // 64
    rows = -(-hb // (8 * bh))
    out = bytearray(gw * rows * bh * 512)
    for y in range(hb):
        for x in range(wb):
            a = _gob(x * bpe, y, gw, bh)
            out[a:a + bpe] = lin[(y * wb + x) * bpe:(y * wb + x + 1) * bpe]
    return bytes(out)


def _align(v, a):
    return -(-v // a) * a


def _brtis(b):
    count = unpack_from('<I', b, 0x24)[0]
    arr = unpack_from('<Q', b, 0x28)[0]
    out = []
    for i in range(count):
        o = unpack_from('<Q', b, arr + 8 * i)[0]
        nm = unpack_from('<Q', b, o + 0x60)[0]
        name = b[nm + 2:nm + 2 + unpack_from('<H', b, nm)[0]].decode()
        mips = unpack_from('<H', b, o + 0x16)[0]
        mp = unpack_from('<Q', b, o + 0x70)[0]
        out.append(dict(o=o, name=name, mp=mp, mips=mips, data=unpack_from('<Q', b, mp)[0],
                        size=unpack_from('<I', b, o + 0x50)[0], bh=unpack_from('<I', b, o + 0x34)[0]))
    return out


def repack(b, replace):
    """Rebuild BRTD with some textures replaced; orphaned data is dropped.

    replace {name: (data, w, h, bh_log2, fmt or None, comp or None)}.
    """
    b = bytearray(b)
    brtd = unpack_from('<Q', b, 0x30)[0]
    rlt = unpack_from('<I', b, 0x18)[0]
    assert b[brtd:brtd + 4] == b'BRTD' and b[rlt:rlt + 4] == b'_RLT'
    texs = sorted(_brtis(b), key=lambda t: t['data'])
    body = bytearray()
    start = texs[0]['data']
    for t in texs:
        data = bytes(b[t['data']:t['data'] + t['size']])
        if t['name'] in replace:
            data, w, h, bhl, fmt, comp = replace[t['name']]
            pack_into('<II', b, t['o'] + 0x24, w, h)
            pack_into('<I', b, t['o'] + 0x34, bhl)
            if fmt is not None:
                pack_into('<I', b, t['o'] + 0x1c, fmt)
            if comp is not None:
                pack_into('<I', b, t['o'] + 0x58, comp)
            t['bh'] = bhl
        size = _align(len(data), 0x200)
        off = _align(start + len(body), max(0x200, 0x200 << t['bh']))
        body.extend(b'\0' * (off - start - len(body)))
        delta = off - t['data']
        for m in range(t['mips']):
            p = t['mp'] + 8 * m
            pack_into('<Q', b, p, unpack_from('<Q', b, p)[0] + delta)
        pack_into('<I', b, t['o'] + 0x50, size)
        body.extend(data.ljust(size, b'\0'))
    new_rlt = _align(start + len(body), 0x1000)
    body.extend(b'\0' * (new_rlt - start - len(body)))
    tail = bytes(b[rlt:])
    out = bytearray(b[:start]) + body + tail
    pack_into('<Q', out, brtd + 8, new_rlt - brtd)
    pack_into('<I', out, 0x18, new_rlt)
    pack_into('<I', out, 0x1c, len(out))
    pack_into('<I', out, new_rlt + 4, new_rlt)
    nsec = unpack_from('<I', out, new_rlt + 8)[0]
    for s in range(nsec):
        so = new_rlt + 0x10 + 0x18 * s
        off, size = unpack_from('<II', out, so + 8)
        if off == brtd:
            pack_into('<I', out, so + 12, new_rlt - brtd)
    return bytes(out)


def decode_alpha(b, name):
    """Single-channel view (R of BC4/BC5-R, A of BC3) as a uint8 array; needs texture2ddecoder."""
    import numpy as np
    import texture2ddecoder as t2d
    t = texture(b, name)
    kind, blk, bpe = FORMATS[t['fmt'] >> 8]
    wb, hb = -(-t['w'] // blk), -(-t['h'] // blk)
    lin = deswizzle(raw(b, t), wb, hb, bpe, 1 << (t['layout'] & 7))
    px = np.frombuffer(getattr(t2d, 'decode_' + kind)(lin, wb * blk, hb * blk), np.uint8).reshape(hb * blk, wb * blk, 4)
    ch = 3 if kind == 'bc3' else 2
    return px[:t['h'], :t['w'], ch]

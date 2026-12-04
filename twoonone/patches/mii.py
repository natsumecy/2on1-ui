"""Mii Maker layouts (miiEdit archive/Layout.bin.cmp).

ZCMP container: 0x80-byte header (decompressed size at 0x10) + one zlib stream.
Inside, an ME01 package: magic, count, data base (0x4000), `count` offsets (relative to the base),
`count` sizes, then names; every entry is an ordinary SARC (one layout .arc), entries aligned to
0x1000.
"""
import zlib
from struct import pack_into, unpack_from

ALIGN = 0x1000


def unzcmp(raw):
    d = zlib.decompress(raw[0x80:])
    assert raw[:4] == b'ZCMP' and unpack_from('<I', raw, 0x10)[0] == len(d)
    return raw[:0x80], d


def zcmp(header, d):
    h = bytearray(header)
    pack_into('<I', h, 0x10, len(d))
    return bytes(h) + zlib.compress(d, 9)


def unpack(d):
    """(header bytes up to the data base, [entry bytes])."""
    assert d[:4] == b'ME01'
    n, base = unpack_from('<II', d, 4)
    offs = unpack_from('<%dI' % n, d, 12)
    sizes = unpack_from('<%dI' % n, d, 12 + 4 * n)
    return bytes(d[:base]), [bytes(d[base + o:base + o + s]) for o, s in zip(offs, sizes)]


def names(header):
    """Entry names (path strings) in table order."""
    import re
    return [m.group(0).decode() for m in re.finditer(rb'lyt/[\w/]+\.arc', header)]


def repack(header, entries, original=None):
    """Rebuild with the original entry order; offsets and sizes recomputed (0x1000 aligned).
    With `original`, an entry that keeps its offset and size keeps its original padding too
    (the stock package's padding is not zero-filled)."""
    h = bytearray(header)
    n, base = unpack_from('<II', h, 4)
    assert n == len(entries)
    if original is not None:
        o_offs = unpack_from('<%dI' % n, original, 12)
        o_sizes = unpack_from('<%dI' % n, original, 12 + 4 * n)
    body = bytearray()
    for i, e in enumerate(entries):
        start = len(body)
        pack_into('<I', h, 12 + 4 * i, start)
        pack_into('<I', h, 12 + 4 * (n + i), len(e))
        body += e
        pad = -len(body) % ALIGN
        if original is not None and o_offs[i] == start and o_sizes[i] == len(e):
            o = base + start + len(e)
            body += original[o:o + pad]
        else:
            body += bytes(pad)
    return bytes(h) + bytes(body)

"""SARC archives (the container inside .szs)."""
from struct import pack_into, unpack_from

from .flyt import c_string


def read(d):
    """{path: bytes} for every file in the archive."""
    assert d[:4] == b'SARC'
    e = '<' if d[6:8] == b'\xff\xfe' else '>'
    sfat, = unpack_from(e + 'H', d, 4)
    fat_len, count = unpack_from(e + 'HH', d, sfat + 4)
    base, = unpack_from(e + 'I', d, 0xc)
    table = sfat + fat_len
    sfnt = table + count * 16
    assert d[sfnt:sfnt + 4] == b'SFNT'
    names = sfnt + unpack_from(e + 'H', d, sfnt + 4)[0]
    files = {}
    for i in range(count):
        _, flags, start, end = unpack_from(e + 'IIII', d, table + i * 16)
        assert flags >> 24
        name_pos = names + (flags & 0xffffff) * 4
        name = d[name_pos:d.index(0, name_pos)].decode()
        files[name] = bytes(d[base + start:base + end])
    return files


def repack(original, updated):
    """Rebuild `original` (little-endian SARC) with the file contents in `updated`.

    The FAT order, name table and each file's original alignment are kept, so an
    unchanged `updated` reproduces the original byte for byte.
    """
    data_offset = unpack_from('<I', original, 12)[0]
    result = bytearray(original[:data_offset])
    pos = unpack_from('<H', original, 4)[0]
    fat_length, count = unpack_from('<HH', original, pos + 4)
    fat = pos + fat_length
    sfnt = fat + count * 16
    name_base = sfnt + unpack_from('<H', original, sfnt + 4)[0]
    by_offset = []
    for i in range(count):
        entry = fat + 16 * i
        flags, old_start, old_end = unpack_from('<III', original, entry + 4)
        name = c_string(original, name_base + (flags & 0xffffff) * 4)
        by_offset.append((old_start, entry, name))
    for old_start, entry, name in sorted(by_offset):
        original_absolute = data_offset + old_start
        original_alignment = min(original_absolute & -original_absolute, 0x1000)
        result.extend(bytes(-len(result) % original_alignment))
        new_start = len(result) - data_offset
        result.extend(updated[name])
        pack_into('<II', result, entry + 8, new_start, len(result) - data_offset)
    pack_into('<I', result, 8, len(result))
    return bytes(result)

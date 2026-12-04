"""Yaz0 compression (the wrapper around .szs archives)."""
from struct import pack_into, unpack_from

MAGIC = b'Yaz0'


def decompress(data):
    """Return the decompressed payload; data that is not Yaz0 is returned unchanged."""
    if data[:4] != MAGIC:
        return data
    expected, = unpack_from('>I', data, 4)
    out = bytearray()
    p = 16
    while len(out) < expected:
        mask = data[p]
        p += 1
        for bit in range(7, -1, -1):
            if len(out) >= expected:
                break
            if mask & (1 << bit):
                out.append(data[p])
                p += 1
                continue
            distance = ((data[p] & 15) << 8) + data[p + 1] + 1
            length = data[p] >> 4
            p += 2
            if length:
                length += 2
            else:
                length = data[p] + 18
                p += 1
            for _ in range(length):
                out.append(out[-distance])
    assert len(out) == expected
    return out


def compress(data, header):
    """LZ77 with a 4096-byte window and matches up to 273 bytes.

    `header` is the 16-byte Yaz0 header of the original archive (its alignment
    field is kept); the size field is rewritten. The output is deterministic.
    """
    recent = {}
    out = bytearray(header)
    pack_into('>I', out, 4, len(data))
    pos = 0
    while pos < len(data):
        flags = len(out)
        out.append(0)
        for bit in range(7, -1, -1):
            if pos == len(data):
                break
            seq = data[pos:pos + 3]
            near = recent.get(seq, [])
            best, dist = 0, 0
            limit = min(273, len(data) - pos)
            if limit >= 3:
                for prev in reversed(near):
                    back = pos - prev
                    if back > 4096:
                        break
                    end = 3
                    while end < limit and data[prev + end] == data[pos + end]:
                        end += 1
                    if end > best:
                        best, dist = end, back - 1
                    if best == limit:
                        break
            if best >= 3:
                if best >= 18:
                    out.extend((dist >> 8, dist & 255, best - 18))
                else:
                    out.extend(((best - 2) << 4 | dist >> 8, dist & 255))
            else:
                out[flags] |= 1 << bit
                out.append(data[pos])
                best = 1
            for i in range(pos, pos + best):
                key = data[i:i + 3]
                history = recent.setdefault(key, [])
                history.append(i)
                if len(history) > 64:
                    del history[:32]
            pos += best
    return bytes(out)


def store(data, header):
    """Yaz0 container with literal blocks only (fast, larger)."""
    out = bytearray(header)
    pack_into('>I', out, 4, len(data))
    for offset in range(0, len(data), 8):
        out.append(0xff)
        out.extend(data[offset:offset + 8])
    return bytes(out)

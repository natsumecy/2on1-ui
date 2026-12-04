"""BFLYT layouts: section walking, pane lookup, rebuilding.

Pane payload offsets (little-endian, payload = section without its 8-byte header):
  0 flags (bit0 visible, bit1 influenced alpha)   1 origin   2 alpha   3 flagEx
  4 name[24]   28 user info[8]   36 translate xyz   48 rotate xyz   60 scale xy   68 size wh
pic1 only: 76 vertex colours (4 x RGBA)   92 material index   94 tex-coord count   96 UVs (8 floats)
"""
from struct import pack, pack_into, unpack_from

PANE_TAGS = ('pan1', 'pic1', 'txt1', 'wnd1', 'prt1', 'bnd1', 'scr1', 'ali1')
TRANSLATE, ROTATE, SCALE, SIZE = 36, 48, 60, 68
VERTEX_COLORS, MATERIAL, UVS = 76, 92, 96


def c_string(data, off=0):
    return data[off:].split(b'\0', 1)[0].decode(errors='replace')


def sections(d):
    """Yield (tag, payload) for every section."""
    assert d[:4] == b'FLYT'
    e = '<' if d[4:6] == b'\xff\xfe' else '>'
    p, = unpack_from(e + 'H', d, 6)
    while p < len(d):
        tag, length = unpack_from(e + '4sI', d, p)
        assert length >= 8
        yield tag.decode(), d[p + 8:p + length]
        p += length


def parts(data):
    """Mutable [(tag, bytearray)] list of the layout's sections."""
    return [(t, bytearray(p)) for t, p in sections(data)]


def rebuild(data, parts):
    """Serialise `parts` with the header of `data` (size and section count updated)."""
    header = bytearray(data[:20])
    body = b''.join(pack('<4sI', t.encode(), len(q) + 8) + q for t, q in parts)
    pack_into('<IH', header, 12, len(header) + len(body), len(parts))
    return bytes(header + body)


def pane_name(payload):
    return c_string(payload, 4)


def find(parts, tag, name):
    """Index of the section with this tag and pane/material name."""
    return next(i for i, (t, p) in enumerate(parts) if t == tag and c_string(p, 4) == name)


def pane(parts, name, tags=PANE_TAGS):
    """Payload of the pane called `name`."""
    return next(p for t, p in parts if t in tags and c_string(p, 4) == name)


def set_name(payload, name):
    payload[4:28] = name.encode().ljust(24, b'\0')


def translate(payload):
    return unpack_from('<3f', payload, TRANSLATE)


def set_translate(payload, x, y, z=0.0):
    pack_into('<3f', payload, TRANSLATE, x, y, z)


def size(payload):
    return unpack_from('<2f', payload, SIZE)


def set_size(payload, w, h):
    pack_into('<2f', payload, SIZE, w, h)


def uvs(payload):
    return unpack_from('<8f', payload, UVS)


def set_uvs(payload, *uv):
    pack_into('<8f', payload, UVS, *uv)


# ---- txl1 / mat1 / grp1 tables ----

def texture_names(parts):
    p = next(p for t, p in parts if t == 'txl1')
    n = unpack_from('<H', p, 0)[0]
    return [c_string(p, 4 + o) for o in unpack_from('<%dI' % n, p, 4)]


def materials(parts):
    """[(name, offset)] of every material entry inside the mat1 payload."""
    m = next(p for t, p in parts if t == 'mat1')
    n = unpack_from('<H', m, 0)[0]
    return [(c_string(m, o - 8), o - 8) for o in unpack_from('<%dI' % n, m, 4)]


def _set_texture_names(parts, names):
    i = next(i for i, (t, p) in enumerate(parts) if t == 'txl1')
    offs, s = [], b''
    for x in names:
        offs.append(4 * len(names) + len(s))
        s += x.encode() + b'\0'
    body = pack('<HH', len(names), 0) + b''.join(pack('<I', o) for o in offs) + s
    while len(body) % 4:
        body += b'\0'
    parts[i] = ('txl1', bytearray(body))


def add_texture(parts, name):
    """Index of `name` in txl1, appending it if missing."""
    names = texture_names(parts)
    if name in names:
        return names.index(name)
    _set_texture_names(parts, names + [name])
    return len(names)


def rename_texture(parts, old, new):
    """Point every material using texture `old` at `new` (same txl1 slot)."""
    names = texture_names(parts)
    names[names.index(old)] = new
    _set_texture_names(parts, names)


def _material_entries(parts):
    i = next(i for i, (t, p) in enumerate(parts) if t == 'mat1')
    m = parts[i][1]
    n = unpack_from('<H', m, 0)[0]
    offs = [o - 8 for o in unpack_from('<%dI' % n, m, 4)] + [len(m)]
    return i, [bytes(m[offs[k]:offs[k + 1]]) for k in range(n)]


def _set_material_entries(parts, i, ents):
    head = 4 + 4 * len(ents)
    body = bytearray(pack('<HH', len(ents), 0))
    pos, po = head, []
    for e in ents:
        po.append(pos + 8)
        pos += len(e)
    body += b''.join(pack('<I', o) for o in po) + b''.join(ents)
    parts[i] = ('mat1', body)


def add_material(parts, entry):
    """Append a raw material entry to mat1; returns its index."""
    i, ents = _material_entries(parts)
    _set_material_entries(parts, i, ents + [bytes(entry)])
    return len(ents)


def set_material(parts, index, entry):
    """Replace material entry `index` (any size)."""
    i, ents = _material_entries(parts)
    ents[index] = bytes(entry)
    _set_material_entries(parts, i, ents)


def material_entry(parts, index):
    m = next(p for t, p in parts if t == 'mat1')
    n = unpack_from('<H', m, 0)[0]
    offs = [o - 8 for o in unpack_from('<%dI' % n, m, 4)] + [len(m)]
    return bytearray(m[offs[index]:offs[index + 1]])


def group_add(parts, group, names):
    """Append pane names to the grp1 called `group`."""
    p = next(p for t, p in parts if t == 'grp1' and c_string(p, 0) == group)
    n = unpack_from('<H', p, 34)[0]
    assert len(p) == 36 + 24 * n
    for x in names:
        p.extend(x.encode().ljust(24, b'\0'))
    pack_into('<H', p, 34, n + len(names))

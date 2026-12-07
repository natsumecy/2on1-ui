"""usd1 extended user data: [name, type, values] entries; type 0 string, 1 int, 2 float.
Other types (3: the 'ui2dsys' system data nearly every layout carries, itself a nested structure
with self-relative offsets) are kept byte for byte as a Raw value.

Shape/colour parameters the system shaders read live here, e.g. S_RoundRadius, S_Border*,
S_DropShadow*, and the palette bindings C_W / C_B (material white / black channel).
"""
from struct import pack, pack_into, unpack_from

from . import flyt

STRING, INT, FLOAT = 0, 1, 2


class Raw:
    """Value of an entry of another type: its count and its bytes, from its data offset up to the
    next name or value in the payload (nothing in between belongs to anything else)."""
    def __init__(self, cnt, data):
        self.cnt, self.data = cnt, bytes(data)

    def __eq__(self, o):
        return isinstance(o, Raw) and (self.cnt, self.data) == (o.cnt, o.data)

    def __repr__(self):
        return 'Raw(%d, %d bytes)' % (self.cnt, len(self.data))


def parse(u):
    n = unpack_from('<H', u, 0)[0]
    heads = [(4 + 12 * i,) + unpack_from('<IIHB', u, 4 + 12 * i) for i in range(n)]
    starts = sorted({e + no for e, no, _, _, _ in heads} | {e + do for e, _, do, _, _ in heads} | {len(u)})
    out = []
    for e, no, do, cnt, typ in heads:
        name = flyt.c_string(u, e + no)
        if typ == STRING:
            vals = flyt.c_string(u, e + do)
        elif typ in (INT, FLOAT):
            vals = list(unpack_from('<%d%s' % (cnt, 'i' if typ == INT else 'f'), u, e + do))
        else:
            end = next(x for x in starts if x > e + do)
            vals = Raw(cnt, u[e + do:end])
        out.append([name, typ, vals])
    return out


def _value(typ, vals):
    if typ == STRING:
        return vals.encode() + b'\0'
    if typ in (INT, FLOAT):
        return pack('<%d%s' % (len(vals), 'i' if typ == INT else 'f'), *vals)
    return vals.data


def _count(typ, vals):
    return len(vals) + 1 if typ == STRING else vals.cnt if isinstance(vals, Raw) else len(vals)


def build(ents):
    n = len(ents)
    head = 4 + 12 * n
    data, doffs = b'', []
    for name, typ, vals in ents:
        doffs.append(head + len(data))
        data += _value(typ, vals)
        while len(data) % 4:
            data += b'\0'
    names, noffs = b'', []
    for name, _, _ in ents:
        noffs.append(head + len(data) + len(names))
        names += name.encode() + b'\0'
    out = bytearray(pack('<HH', n, 0))
    for i, (name, typ, vals) in enumerate(ents):
        e = 4 + 12 * i
        out += pack('<IIHBB', noffs[i] - e, doffs[i] - e, _count(typ, vals), typ, 0)
    out += data + names
    while len(out) % 4:
        out += b'\0'
    return out


def build_paired(ents):
    """Like build, but each entry's value is followed by its name (value, name, value, name ...;
    each 4-byte aligned), the layout the early prototype wrote."""
    n = len(ents)
    body, offs = b'', []
    for name, typ, vals in ents:
        d = _value(typ, vals)
        while len(d) % 4:
            d += b'\0'
        nm = name.encode() + b'\0'
        while len(nm) % 4:
            nm += b'\0'
        offs.append((4 + 12 * n + len(body), 4 + 12 * n + len(body) + len(d)))
        body += d + nm
    out = bytearray(pack('<HH', n, 0))
    for i, (name, typ, vals) in enumerate(ents):
        e = 4 + 12 * i
        out += pack('<IIHBB', offs[i][1] - e, offs[i][0] - e, _count(typ, vals), typ, 0)
    return out + body


def prepend_raw(payload, name, typ, vals):
    """A new first entry, existing bytes kept: the table grows by one entry at the front and the
    new value and name are appended at the end (relative offsets of the old entries unchanged)."""
    n = unpack_from('<H', payload, 0)[0]
    body = bytes(payload[4:])
    total = 4 + 12 + len(body)
    val = pack('<%d%s' % (len(vals), 'i' if typ == INT else 'f'), *vals)
    nm = name.encode() + b'\0'
    nm += bytes(-(total + len(val) + len(nm)) % 4)
    entry = pack('<IIHBB', total + len(val) - 4, total - 4, len(vals), typ, 0)
    return pack('<HH', n + 1, 0) + entry + body + val + nm


def setkey(ents, name, typ, vals):
    for e in ents:
        if e[0] == name:
            e[1], e[2] = typ, vals
            return ents
    ents.append([name, typ, vals])
    return ents


def get(ents, name, default=None):
    return next((e[2] for e in ents if e[0] == name), default)


def edit_layout(data, edits, paired=False):
    """edits {pane name: fn(ents) -> ents}; panes without a usd1 get one. paired: write the
    edited user data with build_paired."""
    write = build_paired if paired else build
    secs = flyt.parts(data)
    out, k = [], 0
    while k < len(secs):
        t, p = secs[k]
        out.append((t, p))
        if t in ('pic1', 'pan1', 'txt1', 'wnd1') and flyt.c_string(p, 4) in edits:
            fn = edits[flyt.c_string(p, 4)]
            if k + 1 < len(secs) and secs[k + 1][0] == 'usd1':
                out.append(('usd1', write(fn(parse(secs[k + 1][1])))))
                k += 1
            else:
                out.append(('usd1', write(fn([]))))
        k += 1
    return flyt.rebuild(data, out)


def round_radius(r):
    return lambda e: setkey(e, 'S_RoundRadius', FLOAT, [r])


def bind(white, black=(0, 0, 0, 0)):
    """Palette binding: C_W (material white channel) / C_B (black channel); id 0 = keep layout colour."""
    w = list(white) + [0] * (4 - len(white))
    b = list(black) + [0] * (4 - len(black))
    return lambda e: setkey(setkey(setkey(setkey(e, 'C_TI', INT, [0]), 'C_Id', INT, [0]), 'C_B', INT, b), 'C_W', INT, w)


def shape(cw, radius):
    """Fresh usd1 for a new shape pane: C_TI, C_Id, C_B, C_W and S_RoundRadius."""
    return build([['C_TI', INT, [0]], ['C_Id', INT, [0]], ['C_B', INT, [0, 0, 0, 0]],
                  ['C_W', INT, [cw, 0, 0, 0]], ['S_RoundRadius', FLOAT, [radius]]])


def remap_in_parts(payload, fn):
    """Patch C_W/C_B ints of every usd1 block embedded in a prt1 payload (part overrides), in place.
    fn(tuple) -> tuple. Returns the number of changed bindings."""
    n = 0
    o = payload.find(b'usd1')
    while o >= 0:
        size = unpack_from('<I', payload, o + 4)[0]
        body = bytes(payload[o + 8:o + size])
        try:
            ents = parse(body)
        except Exception:
            ents = []
        for i, (name, typ, vals) in enumerate(ents):
            if name in ('C_W', 'C_B') and typ == INT:
                new = tuple(fn(tuple(vals)))
                if new != tuple(vals):
                    e = 4 + 12 * i
                    do = unpack_from('<I', body, e + 4)[0]
                    pack_into('<%di' % len(new), payload, o + 8 + e + do, *new)
                    n += 1
        o = payload.find(b'usd1', o + 4)
    return n

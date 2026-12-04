"""Successor layouts (.buil: BFFH container, Nintendo.Ui.ResModels.LayoutResData) - read only.

Reverse-engineered from the successor's own system applet layouts; every field below was
checked against layouts whose look is known (see docs/NS2-LAYOUT.md for the evidence).

Container: 'BFFH' header, a 'Default' section with the data ('UIL' root at 0x100) and a
'StringPool'. All references are absolute 64-bit file offsets; strings are NUL-terminated.
The 'UIL' tag sits at 0xf8, right before the root.

UIL root (0x100): 0x00 u64 ?, 0x10 -> layout name, then descriptor groups of 0x20 bytes from
0x18: (-> names[n], -> records[n], -> hashes[n], u32 n, u32 8).
  group 0  panes      68-byte records (geometry, tree)
  group 1  materials  64 / 112 bytes
  group 2  pictures   24-byte record -> shape node
  group 3  texts      168 bytes
  group 4  'A_' auto-layout containers
After the groups: colour bindings (-> array of 32-byte nodes), auto-layout constraints, ...

Pane record (68 bytes): +16 f32 scale x, y; +28 f32 translate x, +32 f32 translate y (y up);
+40 i32 parent pane index (-1 for the root); +44 f32 width, +48 f32 height; +52 i32 end of the
pane's subtree (index of the first pane after its descendants). A pane's index is its position.

Picture shape node (48 bytes): u64 kind (5 / 7 seen), then fixed slots (0 = absent):
+8 corners -> 4 x -> (f32 corner exponent, f32 radius) (exponent 2 = circular arc; the radius
is clamped to half the shorter side), +16 border -> (u32 mode, f32 width) (mode 2 = centred on
the edge), +40 drop shadow -> (u32 mode, f32 size, f32 angle, f32 distance, ...).

Colour binding (32 bytes): (-> ?, -> palette colour name, u32 target, u32 0x3fff, 0).
target: 0x1ffc0000 | pane index << 9 | property; property 0x5c picture colour, 0xa0 border
colour, 0xe1 / 0xe4 text colours. (Targets 0x0007ff7e with a state index in the high word are
per-state colours, not decoded yet.)
"""
import struct
from dataclasses import dataclass, field

ROOT = 0x100
GROUPS = 0x118
PANES, MATERIALS, PICTURES, TEXTS, AUTO = range(5)
COLOUR_PROPS = {0x5c: 'colour', 0xa0: 'border', 0xca: 'shadow', 0xe1: 'text0', 0xe4: 'text1'}


def _q(d, o):
    return struct.unpack_from('<Q', d, o)[0]


def _cs(d, o):
    return d[o:d.index(b'\0', o)].decode('ascii')


@dataclass
class Pane:
    name: str
    index: int
    parent: int
    subtree_end: int
    translate: tuple
    scale: tuple
    size: tuple
    shape: dict = field(default_factory=dict)       # pictures: corners, border
    colours: dict = field(default_factory=dict)     # property -> palette colour name


def group(d, g):
    """[(name, record offset)] of descriptor group g."""
    o = GROUPS + 0x20 * g
    names, recs, n = _q(d, o), _q(d, o + 8), _q(d, o + 24) & 0xffffffff
    return [(_cs(d, _q(d, names + 8 * i)), _q(d, recs + 8 * i)) for i in range(n)]


def _shape(d, rec):
    """Fixed slots after the u64 kind: 0 corners, 1 border, 4 drop shadow (0 = absent)."""
    node = _q(d, rec)
    out = {'kind': _q(d, node)}
    corners, border, shadow = _q(d, node + 8), _q(d, node + 16), _q(d, node + 40)
    if corners:
        out['corners'] = [struct.unpack_from('<ff', d, _q(d, corners + 8 * k)) for k in range(4)]
    if border:
        out['border'] = struct.unpack_from('<If', d, border)
    if shadow:
        mode, size, angle, distance = struct.unpack_from('<Ifff', d, shadow)
        out['shadow'] = dict(mode=mode, size=size, angle=angle, distance=distance)
    return out


def colour_bindings(d):
    """[(pane index, property, palette colour name)] of the pane-addressed bindings."""
    arr, n = _q(d, ROOT + 0x118), _q(d, ROOT + 0x120) & 0xffffffff
    out = []
    for i in range(n):
        node = _q(d, arr + 8 * i)
        name = _cs(d, _q(d, node + 8))
        lo, hi = struct.unpack_from('<II', d, node + 16)
        if lo >> 18 == 0x1ffc0000 >> 18 and hi == 0x3fff:
            out.append(((lo >> 9) & 0x1ff, lo & 0x1ff, name))
    return out


def read(d):
    """{pane name: Pane} of a .buil layout."""
    assert d[:4] == b'BFFH' and d[ROOT - 8:ROOT - 4] == b'UIL\0'
    panes = {}
    for index, (name, rec) in enumerate(group(d, PANES)):
        sx, sy = struct.unpack_from('<ff', d, rec + 16)
        tx, ty = struct.unpack_from('<ff', d, rec + 28)
        parent = struct.unpack_from('<i', d, rec + 40)[0]
        w, h = struct.unpack_from('<ff', d, rec + 44)
        end = struct.unpack_from('<i', d, rec + 52)[0]
        panes[name] = Pane(name, index, parent, end, (tx, ty), (sx, sy), (w, h))
    for name, rec in group(d, PICTURES):
        panes[name].shape = _shape(d, rec)
    by_index = {p.index: p for p in panes.values()}
    for idx, prop, colour in colour_bindings(d):
        if idx in by_index:
            by_index[idx].colours[COLOUR_PROPS.get(prop, hex(prop))] = colour
    return panes


if __name__ == '__main__':
    import sys
    for p in read(open(sys.argv[1], 'rb').read()).values():
        extra = ''
        if p.shape:
            extra += ' corners=%s' % sorted(set(p.shape.get('corners', [])))
            if 'border' in p.shape:
                extra += ' border=%s' % (p.shape['border'],)
            if 'shadow' in p.shape:
                extra += ' shadow=%s' % p.shape['shadow']
        if p.colours:
            extra += ' colours=%s' % p.colours
        print('%2d %-26s parent=%-3d pos=(%g,%g) size=(%g,%g)%s' % (p.index, p.name, p.parent, *p.translate, *p.size, extra))


# ---- animations ---------------------------------------------------------------------------------
# An animation group holds named animation nodes; node -> info:
#   +0 u32 name (string offset), +8 -> targets[n] (+16 u32 n), +24 -> curves[n] (+32 u32 n),
#   ..., +88 u32 loop flag, +92 u32 frame count (the last two of the trailing u32 block).
# Target: +0 u32 property path (string offset: short byte string, last byte = property id,
#   e.g. corner radii 0x4a-0x4d), +8 u32 0xffff0000 | index, +12 u32 kind.
# Curve: -> keys (f32 start, f32 end, -> frames[n], u32 n, u32 4),
#        -> values (f32 ?, -> floats[n], u32 n, u32 4); values are (value, slope) per frame.
# Repeated frame times make a step (the button-type animations switch shapes that way).

@dataclass
class Curve:
    path: bytes
    index: int
    kind: int
    frames: list
    keys: list            # [(value, slope)]


@dataclass
class Animation:
    name: str
    frames: int
    loop: bool
    curves: list


def _groups_any(d):
    for o in range(GROUPS, 0x600, 8):
        try:
            names, recs, cnt = _q(d, o), _q(d, o + 8), _q(d, o + 24)
        except struct.error:
            return
        n = cnt & 0xffffffff
        if cnt >> 32 == 8 and 0 < n <= 4096 and 0 < names < len(d) and 0 < recs < len(d):
            yield names, recs, n


def animations(d):
    """[Animation] of the layout's animation group (found by shape: info nodes named like the
    group's names, with a target array of 8-byte entries)."""
    for names, recs, n in _groups_any(d):
        try:
            info = _q(d, _q(d, recs))
            if _cs(d, struct.unpack_from('<I', d, info)[0]) != _cs(d, _q(d, names)):
                continue
            if struct.unpack_from('<I', d, info + 20)[0] != 8:
                continue
        except (struct.error, ValueError, UnicodeDecodeError):
            continue
        out = []
        for i in range(n):
            info = _q(d, _q(d, recs + 8 * i))
            name = _cs(d, struct.unpack_from('<I', d, info)[0])
            nc = struct.unpack_from('<I', d, info + 32)[0]
            loop, frames = struct.unpack_from('<II', d, info + 88)
            curves = []
            for k in range(nc):
                t = _q(d, _q(d, info + 8) + 8 * k)
                po = struct.unpack_from('<I', d, t)[0]
                path = d[po:d.index(b'\0', po)]
                idx, kind = struct.unpack_from('<II', d, t + 8)
                c = _q(d, _q(d, info + 24) + 8 * k)
                a1, a2 = _q(d, c), _q(d, c + 8)
                fn, vn = struct.unpack_from('<I', d, a1 + 16)[0], struct.unpack_from('<I', d, a2 + 16)[0]
                fr = list(struct.unpack_from('<%df' % fn, d, _q(d, a1 + 8)))
                vs = struct.unpack_from('<%df' % vn, d, _q(d, a2 + 8))
                curves.append(Curve(path, idx & 0xffff, kind, fr, list(zip(vs[0::2], vs[1::2]))))
            out.append(Animation(name, frames, bool(loop), curves))
        return out
    return []

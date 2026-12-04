"""BFLAN animations: entry tables and keyframe builders.

An animation (pai1) holds one entry per pane/material. Each entry has tags
(FLPA pane SRT, FLVI visibility, FLVC vertex colour/alpha, FLMC material colour,
FLTS texture SRT, ...); each tag has curves addressed by a target index.
Hermite keys are (frame, value, slope); step keys are (frame, int value).
"""
from struct import pack, pack_into, unpack_from

# FLPA targets
TX, TY, TZ, RX, RY, RZ, SX, SY, W, H = range(10)
# FLVC target 16 = pane alpha
ALPHA = 16


def entries(data):
    """(pai offset, table offset, [entry bytes]) of an animation.

    Texture-pattern animations keep their texture name table before `table`;
    with_entries copies everything up to `table`, so it is preserved.
    """
    pai = data.index(b'pai1')
    frames, loop, _, textures, count, table = unpack_from('<HBBHHI', data, pai + 8)
    assert pai + unpack_from('<I', data, pai + 4)[0] == len(data)
    offsets = unpack_from('<' + 'I' * count, data, pai + table) + (len(data) - pai,)
    return pai, table, [data[pai + a:pai + b] for a, b in zip(offsets, offsets[1:])]


def with_entries(data, pai, table, ents):
    """Replace the entry list (the animation's groups and frame count are kept)."""
    result = bytearray(data[:pai + table])
    offset = table + 4 * len(ents)
    for entry in ents:
        result.extend(pack('<I', offset))
        offset += len(entry)
    for entry in ents:
        result.extend(entry)
    pack_into('<I', result, 12, len(result))
    pack_into('<I', result, pai + 4, len(result) - pai)
    pack_into('<H', result, pai + 14, len(ents))
    return bytes(result)


def entry_name(entry):
    return entry[:28].split(b'\0', 1)[0].decode(errors='replace')


def frame_count(data):
    return unpack_from('<H', data, data.index(b'pai1') + 8)[0]


def set_frame_count(data, frames):
    """Set pai1 frame count and the pat1 end frame (start + frames)."""
    d = bytearray(data)
    pai = d.index(b'pai1')
    pack_into('<H', d, pai + 8, frames)
    pat = d.index(b'pat1')
    s = unpack_from('<H', d, pat + 0x18)[0]
    pack_into('<H', d, pat + 0x1a, s + frames)
    return bytes(d)


def hermite_curve(target, keys):
    return pack('<BBHHHI', 0, target, 2, len(keys), 0, 12) + b''.join(pack('<3f', *k) for k in keys)


def step_curve(target, keys):
    return pack('<BBHHHI', 0, target, 1, len(keys), 0, 12) + b''.join(pack('<fHH', f, v, 0) for f, v in keys)


def tag(magic, curves):
    """magic (e.g. b'FLPA') + already-built curves."""
    offs, o = [], 8 + 4 * len(curves)
    for c in curves:
        offs.append(o)
        o += len(c)
    return magic + pack('<B3x', len(curves)) + b''.join(pack('<I', x) for x in offs) + b''.join(curves)


def entry(pane, tags):
    head = 28 + 4 + 4 * len(tags)
    offs, o = [], head
    for t in tags:
        offs.append(o)
        o += len(t)
    return pane.encode().ljust(28, b'\0') + pack('<BBH', len(tags), 0, 0) + b''.join(pack('<I', x) for x in offs) + b''.join(tags)


def flpa(pane, curves):
    """curves: [(target, hermite keys)]."""
    return entry(pane, [tag(b'FLPA', [hermite_curve(t, k) for t, k in curves])])


def flvi(pane, keys):
    """Visibility step keys [(frame, 0/1)]."""
    return entry(pane, [tag(b'FLVI', [step_curve(0, keys)])])


def add_to_curve(anim, pane, magic, target, delta):
    """Add `delta` to every key value of one hermite curve (in place)."""
    d = bytearray(anim)
    pai, table, ents = entries(anim)
    n = 0
    for e in ents:
        if entry_name(e) != pane:
            continue
        at = bytes(d).find(bytes(e))
        assert at > 0
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != magic:
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = unpack_from('<BBHH', e, b)
                if tg != target:
                    continue
                assert typ == 2
                for i in range(nk):
                    p = at + b + 12 + 12 * i + 4
                    pack_into('<f', d, p, unpack_from('<f', d, p)[0] + delta)
                    n += 1
    assert n, (pane, magic, target)
    return bytes(d)


def set_curve(anim, pane, magic, target, keys):
    """Replace the hermite keys [(frame, value, slope)] of one curve in place (same key count)."""
    d = bytearray(anim)
    pai, table, ents = entries(anim)
    n = 0
    for e in ents:
        if entry_name(e) != pane:
            continue
        at = bytes(d).find(bytes(e))
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != magic:
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = unpack_from('<BBHH', e, b)
                if tg != target:
                    continue
                assert typ == 2 and nk == len(keys), (pane, magic, target, nk)
                for i, k in enumerate(keys):
                    pack_into('<3f', d, at + b + 12 + 12 * i, *k)
                n += 1
    assert n == 1, (pane, magic, target, n)
    return bytes(d)


def drop(anim, pane):
    """Remove every entry for `pane`."""
    pai, table, ents = entries(anim)
    keep = [e for e in ents if entry_name(e) != pane]
    return anim if len(keep) == len(ents) else with_entries(anim, pai, table, keep)

"""Accent colour through the system palette, pointed at the successor accent.

NS1 colours accent elements through palette bindings (usd1 C_W / C_B, one id per C_Id state).
The NS1 accent family ids become ACCENT_ID (92: dark (30,160,255) / light (21,114,254)); the
binding stays, so the colour follows the light / dark theme.

- remap(lyt): every pane's own user data (only panes with a C_W binding, as the system reads it).
- remap_all(lyt): C_W and C_B of every pane (programs taken over from stock wholesale).
- remap_parts(lyt): the per-pane overrides embedded in part instances (prt1).
- remap_borders(lyt): border colour palette selects (S_BorderColorSelect0) in the family.
- rebind_baked(lyt, stock_panes): panes with no stock counterpart whose binding was removed
  and whose colour was baked to the NS1 accent: bound to ACCENT_ID again, baked colour -> white.
All edits are in place (sizes unchanged).
"""
from struct import pack_into, unpack_from

from ..formats import flyt

ACCENT_ID = 92
FAMILY = {18, 77, 113, 49, 10, 94, 66, 40, 41, 42, 43}
NS1_ACCENT = bytes([28, 210, 249])
PANES = ('pic1', 'txt1', 'pan1', 'prt1', 'wnd1', 'bnd1')
SKIP = {'blyt/Cursor3.bflyt'}                    # the gradient cursor has no accent binding


def remap_ids(vals):
    return tuple(ACCENT_ID if x in FAMILY else x for x in vals)


def _sections(v):
    p = unpack_from('<H', v, 6)[0]
    out = []
    for _ in range(unpack_from('<H', v, 0x10)[0]):
        tag = bytes(v[p:p + 4]).decode('latin1')
        size = unpack_from('<I', v, p + 4)[0]
        out.append((p, tag))
        p += size
    return out


def _bindings(v, c):
    """{key: (abs offset, count, values)} of the int C_* entries of the usd1 body at c."""
    out = {}
    for i in range(unpack_from('<H', v, c)[0]):
        e = c + 4 + 12 * i
        no, do, cnt, typ = unpack_from('<IIHB', v, e)
        key = flyt.c_string(v, e + no)
        if typ == 1 and key.startswith('C_'):
            out[key] = (e + do, cnt, unpack_from('<%di' % cnt, v, e + do))
    return out


def panes(v):
    """{pane name: dict(tag, start, usd, mat)} in layout order (a usd1 belongs to the pane right
    before it, pas1 / pae1 in between allowed); also the material table [(name, offset)]."""
    out, mats, prev = {}, [], None
    for a, tag in _sections(v):
        c = a + 8
        if tag == 'mat1':
            n = unpack_from('<H', v, c)[0]
            mats = [(flyt.c_string(v, a + o), a + o) for o in unpack_from('<%dI' % n, v, c + 4)]
        if tag in PANES:
            nm = flyt.c_string(v, c + 4)
            prev = nm
            info = dict(tag=tag, start=c, usd={})
            if tag == 'pic1':
                info['mat'] = unpack_from('<H', v, c + 92)[0]
            if tag == 'txt1':
                info['mat'] = unpack_from('<H', v, c + 80)[0]
            out[nm] = info
        elif tag == 'usd1' and prev:
            out[prev]['usd'] = _bindings(v, c)
            prev = None
        elif tag not in ('pas1', 'pae1'):
            prev = None
    return out, mats


def _set(v, slot, vals):
    off, cnt, _ = slot
    pack_into('<%di' % cnt, v, off, *vals)


def remap(lyt):
    v = bytearray(lyt)
    for info in panes(bytes(v))[0].values():
        cw, cb = info['usd'].get('C_W'), info['usd'].get('C_B')
        if cw:
            _set(v, cw, remap_ids(cw[2]))
            if cb:
                _set(v, cb, remap_ids(cb[2]))
    return bytes(v)


def remap_all(lyt):
    v = bytearray(lyt)
    for info in panes(bytes(v))[0].values():
        for key in ('C_W', 'C_B'):
            if key in info['usd']:
                _set(v, info['usd'][key], remap_ids(info['usd'][key][2]))
    return bytes(v)


def remap_parts(lyt):
    v = bytearray(lyt)
    for a, tag in _sections(bytes(v)):
        if tag != 'prt1':
            continue
        end = a + unpack_from('<I', v, a + 4)[0]
        o = bytes(v).find(b'usd1', a + 8, end)
        while o >= 0:
            body = o + 8
            try:
                slots = _bindings(v, body)
            except Exception:
                slots = {}
            for key in ('C_W', 'C_B'):
                if key in slots:
                    _set(v, slots[key], remap_ids(slots[key][2]))
            o = bytes(v).find(b'usd1', o + 4, end)
    return bytes(v)


def _colour_slots(info, mats):
    out = []
    if info['tag'] == 'txt1':
        out.append((info['start'] + 96, 8))
    if info['tag'] == 'pic1':
        out.append((info['start'] + 76, 16))
    if info.get('mat') is not None and info['mat'] < len(mats):
        out.append((mats[info['mat']][1] + 0x24, 8))
    return out


def rebind_baked(lyt, stock_panes):
    v = bytearray(lyt)
    ps, mats = panes(bytes(v))
    for pn, info in ps.items():
        cw = info['usd'].get('C_W')
        if not cw or any(cw[2]) or pn in stock_panes:
            continue
        slots = _colour_slots(info, mats)
        if any(NS1_ACCENT in bytes(v[o:o + n]) for o, n in slots):
            pack_into('<i', v, cw[0], ACCENT_ID)
            for o, n in slots:
                for k in range(o, o + n, 4):
                    if bytes(v[k:k + 3]) == NS1_ACCENT:
                        v[k:k + 3] = b'\xff\xff\xff'
    return bytes(v)


def remap_borders(lyt):
    """S_BorderColorSelect0 of every pane's user data: NS1 accent family -> ACCENT_ID (in place)."""
    v = bytearray(lyt)
    for a, tag in _sections(bytes(v)):
        if tag != 'usd1':
            continue
        c = a + 8
        for i in range(unpack_from('<H', v, c)[0]):
            e = c + 4 + 12 * i
            no, do, cnt, typ = unpack_from('<IIHB', v, e)
            if typ == 1 and cnt == 1 and flyt.c_string(v, e + no) == 'S_BorderColorSelect0':
                if unpack_from('<i', v, e + do)[0] in FAMILY:
                    pack_into('<i', v, e + do, ACCENT_ID)
    return bytes(v)

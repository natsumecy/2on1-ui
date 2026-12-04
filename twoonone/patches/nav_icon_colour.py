"""Bottom-nav icon colours on the native palette, fitted to NS2's FgNews/FgShop/FgAlbum/FgLSP/FgSet.
Icon colour = palette(C_W) x vertex colour; every pane sharing the icon material gets the vertex colour."""
from ..formats import flyt


def _sections(d):
    return list(flyt.sections(d))

from struct import pack_into, unpack_from as U
from . import accent as NA

# layout -> (stock palette id, new id, vertex rgb)
PLAN = {
    'RdtBtnNtf':   (88, 115, (220, 184, 60)),
    'RdtBtnShop':  (90, 4, (230, 68, 52)),
    'RdtBtnPvr':   (92, 33, (126, 133, 254)),
    'RdtBtnSplay': (110, 110, (255, 255, 255)),
    'RdtBtnCtrl':  (34, 28, (227, 227, 239)),
    'RdtBtnVgc':   (34, 28, (227, 227, 239)),
    'RdtBtnSet':   (34, 28, (227, 227, 239)),
    'RdtBtnPow':   (34, 28, (227, 227, 239)),
}

def convert(name, v):
    key = name.split('/')[-1].split('.')[0]
    if key not in PLAN: return v, []
    old, new, rgb = PLAN[key]
    v = bytearray(v); panes, mats = NA.panes(bytes(v)); log = []
    icon_mats = set()
    for pn, info in panes.items():
        cw = info['usd'].get('C_W')
        if cw and cw[2][0] == old and 'Btn' not in pn and info.get('mat') is not None:
            pack_into('<i', v, cw[0], new); icon_mats.add(info['mat']); log.append(('rebind', pn))
    for pn, info in panes.items():
        if info['tag'] == 'pic1' and info.get('mat') in icon_mats:
            pack_into('<16B', v, info['start'] + 76, *(list(rgb) + [v[info['start'] + 79]]) * 4)
            log.append(('vtx', pn))
    return bytes(v), log

def convert2(name, v):
    """v121: palette is applied per pane at draw time, so every pane drawing with the icon material
    needs its own usd1 binding; C_B = C_W kills the dark fringe (lerp(black, colour, alpha) on AAAA icons)."""
    v, log = convert(name, v)
    key = name.split('/')[-1].split('.')[0]
    if key not in PLAN: return v, log
    new = PLAN[key][1]
    parts = [(t, bytearray(p)) for t, p in _sections(v)]
    icon_mat, tmpl = set(), None
    for k, (t, p) in enumerate(parts):
        if t == 'pic1' and k + 1 < len(parts) and parts[k + 1][0] == 'usd1':
            u = parts[k + 1][1]; vals = _usd_vals(u)
            if vals.get('C_W', (None,))[0] == new and 'Btn' not in flyt.c_string(p, 4):
                icon_mat.add(U('<H', p, 92)[0]); tmpl = tmpl or bytes(u)
    out = []; k = 0
    while k < len(parts):
        t, p = parts[k]; out.append((t, p))
        if t == 'pic1' and U('<H', p, 92)[0] in icon_mat:
            if k + 1 < len(parts) and parts[k + 1][0] == 'usd1':
                u = parts[k + 1][1]; _set(u, 'C_B', new); _set(u, 'C_W', new, first_only=True)
                out.append(('usd1', u)); k += 1; log.append(('cb', flyt.c_string(p, 4)))
            else:
                u = bytearray(tmpl); _set(u, 'C_W', new); _set(u, 'C_B', new); _set(u, 'C_Id', 0)
                out.append(('usd1', u)); log.append(('usd+', flyt.c_string(p, 4)))
        k += 1
    header = bytearray(v[:20]); from struct import pack
    body = b''.join(pack('<4sI', t.encode(), len(q) + 8) + q for t, q in out)
    pack_into('<IH', header, 12, len(header) + len(body), len(out))
    return bytes(header + body), log

def _entries(u):
    n = U('<H', u, 0)[0]; out = {}
    for i in range(n):
        e = 4 + 12 * i; no, do, cnt, typ = U('<IIHB', u, e); out[flyt.c_string(u, e + no)] = (e + do, cnt, typ)
    return out
def _usd_vals(u):
    return {k: U('<%di' % c, u, o) for k, (o, c, t) in _entries(u).items() if t == 1}
def _set(u, key, val, first_only=False):
    e = _entries(u)
    if key in e:
        o, c, t = e[key]
        if first_only: pack_into('<i', u, o, val)
        elif key == 'C_Id': pack_into('<i', u, o, val)
        else: pack_into('<%di' % c, u, o, *([val] + list(U('<%di' % c, u, o))[1:]))

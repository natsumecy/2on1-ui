"""Round focus rings for the HOME nav buttons without the clipped edges.
The shader cursor (Cursor3) draws its circle exactly as wide as its quad, so the outer anti-aliased pixel is cut
flat at 0/90/180/270 deg. Here each round button gets its own textured ring (quad 16 px larger than the ring)
inside N_BtnFocusKey (so it fades with focus like the cursor), and the shader cursor there is made transparent.
Texture: RdtStartVgcCircle^s (128 BC4, used only by RdtBtnStartVgc's P_Mask) becomes a 256x256 atlas:
cell 0 = the original mask, cells 1-3 = rings for focus 80 / 64 / ~192."""
from ..formats import bntx, flyt, texcodec


def _sections(d):
    return list(flyt.sections(d))

import numpy as np
from struct import pack, pack_into, unpack_from as U
TEX = 'RdtStartVgcCircle^s'
W = 4.5                    # ring width (px)
PAD = 8.0                  # quad margin around the ring (px)
OUT = 5.0                  # ring outer edge = focus pane + 5 (same as Cursor3)
COLORS = bytes([14,129,255,255, 165,145,255,255, 225,255,255,255, 255,190,225,255])   # TL TR BL BR
BUTTONS = {n: 1 for n in ('RdtBtnCtrl','RdtBtnLR','RdtBtnNtf','RdtBtnPow','RdtBtnPvr','RdtBtnSet','RdtBtnShop','RdtBtnSplay','RdtBtnVgc')}
BUTTONS.update({'RdtBtnMyPage': 2, 'RdtBtnFullLauncher': 3})
FOCUS = {1: 80.0, 2: 64.0, 3: 191.82691955566406}

def ring_cell(focus):
    D = focus + 2 * OUT; P = D + 2 * PAD; k = 128 / P; SS = 8
    ro, ri = D / 2 * k, (D / 2 - W) * k
    yy, xx = np.mgrid[0:128 * SS, 0:128 * SS]
    r = np.hypot((xx + .5) / SS - 64, (yy + .5) / SS - 64)
    a = ((r <= ro) & (r >= ri)).astype(np.float32).reshape(128, SS, 128, SS).mean((1, 3))
    return (a * 255 + .5).astype(np.uint8)

def decode_orig(b):
    import texture2ddecoder as T
    t = next(t for t in bntx.textures(b) if t['name'] == TEX)
    assert (t['w'], t['h'], t['fmt']) == (128, 128, 0x1d01)
    lin = bntx.deswizzle(b[t['data']:t['data'] + t['size']], 32, 32, 8, 1 << (t['layout'] & 7), ns1=True)
    return np.frombuffer(T.decode_bc4(lin, 128, 128), np.uint8).reshape(128, 128, 4)[..., 2]

def atlas(b):
    a = np.zeros((256, 256), np.uint8)
    a[:128, :128] = decode_orig(b)
    a[:128, 128:] = ring_cell(FOCUS[1]); a[128:, :128] = ring_cell(FOCUS[2]); a[128:, 128:] = ring_cell(FOCUS[3])
    return a

def texture(b):
    return bntx.repack(b, {TEX: (texcodec.bc4(atlas(b), 8), 256, 256, 3, None, None)})

INSET = 1                  # texels; ring cells are empty at their borders, neighbours are not (filter bleed)
def cell_uv(c, inset=0):
    e = inset / 256
    x, y = (c % 2) * .5, (c // 2) * .5
    return (x + e, y + e, x + .5 - e, y + e, x + e, y + .5 - e, x + .5 - e, y + .5 - e)

def start_vgc(lyt):
    parts = [(t, bytearray(p)) for t, p in _sections(lyt)]
    p = next(p for t, p in parts if t == 'pic1' and flyt.c_string(p, 4) == 'P_Mask')
    assert U('<8f', p, 96) == (0, 0, 1, 0, 0, 1, 1, 1); pack_into('<8f', p, 96, *cell_uv(0))
    return flyt.rebuild(lyt, parts)

def ring_material(start_lyt):
    """the P_Base material entry of RdtBtnStartVgc (1 texmap, plain) as a template"""
    m = next(p for t, p in _sections(start_lyt) if t == 'mat1'); n = U('<H', m, 0)[0]
    offs = [o - 8 for o in U('<%dI' % n, m, 4)] + [len(m)]
    i = next(i for i in range(n) if flyt.c_string(m, offs[i]) == 'P_Base')
    e = bytearray(m[offs[i]:offs[i + 1]]); assert len(e) == 84 and e[28] == 0x15
    return e

def _add_texture(parts, name):
    i = next(i for i, (t, p) in enumerate(parts) if t == 'txl1'); p = parts[i][1]; n = U('<H', p, 0)[0]
    names = [flyt.c_string(p, 4 + o) for o in U('<%dI' % n, p, 4)]
    if name in names: return names.index(name)
    names.append(name); offs = []; s = b''
    for x in names: offs.append(4 * len(names) + len(s)); s += x.encode() + b'\0'
    body = pack('<HH', len(names), 0) + b''.join(pack('<I', o) for o in offs) + s
    while len(body) % 4: body += b'\0'
    parts[i] = ('txl1', bytearray(body)); return len(names) - 1

def _add_material(parts, entry):
    i = next(i for i, (t, p) in enumerate(parts) if t == 'mat1'); m = parts[i][1]; n = U('<H', m, 0)[0]
    offs = [o - 8 for o in U('<%dI' % n, m, 4)] + [len(m)]
    ents = [bytes(m[offs[k]:offs[k + 1]]) for k in range(n)] + [bytes(entry)]
    head = 4 + 4 * len(ents); body = bytearray(pack('<HH', len(ents), 0)); pos = head; po = []
    for e in ents: po.append(pos + 8); pos += len(e)
    body += b''.join(pack('<I', o) for o in po) + b''.join(ents)
    parts[i] = ('mat1', body); return len(ents) - 1

def add_ring(lyt, cell, tmpl):
    parts = [(t, bytearray(p)) for t, p in _sections(lyt)]
    ti = _add_texture(parts, TEX)
    e = bytearray(tmpl); e[:28] = b'P_NavRing'.ljust(28, b'\0')
    e[36:40] = b'\0\0\0\0'; e[40:44] = b'\xff\xff\xff\xff'; pack_into('<H', e, 44, ti)
    mi = _add_material(parts, e)
    k = next(k for k, (t, p) in enumerate(parts) if t == 'pan1' and flyt.c_string(p, 4) == 'N_BtnFocusKey')
    fw, fh = U('<2f', parts[k][1], 68); assert abs(fw - FOCUS[cell]) < .01 and parts[k][1][0] & 2
    # find the pae1 closing N_BtnFocusKey's children; make UF_Cursor transparent
    depth = 0; j = k + 1
    while True:
        t, p = parts[j]
        if t == 'pas1': depth += 1
        elif t == 'pae1':
            depth -= 1
            if depth == 0: break
        elif t == 'prt1' and flyt.c_string(p, 4) == 'UF_Cursor': p[2] = 0
        j += 1
    tmplpic = next(p for t, p in parts if t == 'pic1')
    pic = bytearray(tmplpic[:92]) + bytearray(tmplpic[92:96]) + bytearray(32)
    pic[0] = 0x01; pic[1] = 0; pic[2] = 255; pic[3] = 0
    pic[4:28] = b'P_NavRing'.ljust(24, b'\0'); pic[28:36] = b'\0' * 8
    D = fw + 2 * OUT; P = D + 2 * PAD
    pack_into('<3f', pic, 36, 0, 0, 0); pack_into('<3f', pic, 48, 0, 0, 0); pack_into('<2f', pic, 60, 1, 1)
    P *= (128 - 2 * INSET) / 128
    pack_into('<2f', pic, 68, P, P); pic[76:92] = COLORS
    pack_into('<HH', pic, 92, mi, 1); pack_into('<8f', pic, 96, *cell_uv(cell, INSET))
    parts[j:j] = [('pic1', pic)]
    return flyt.rebuild(lyt, parts)

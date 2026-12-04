"""Lock-screen news column in the NS2 look: light panel (a step darker than the right side), dark label,
softer/taller gradient under the titles; lock-screen battery masks follow the lock background (palette 5)."""
from struct import pack_into, unpack_from as U

from ...formats import bntx, flan, flyt, texcodec, usd


PANEL_VTX = bytes([240, 240, 240, 255] * 4)     # palette 5 x 0.94: light ~221 (NS2), dark ~42
MASK_H, MASK_A = 120.0, 0x8c

def _mat(parts, name):
    m = next(p for t, p in parts if t == 'mat1'); n = U('<H', m, 0)[0]
    for o in U('<%dI' % n, m, 4):
        if flyt.c_string(m, o - 8) == name: return m, o - 8
    raise KeyError(name)

def main(lyt):
    out = usd.edit_layout(lyt, {'P_BgL': lambda e: usd.setkey(e, 'C_B', 1, [5, 0, 0, 0])})
    parts = flyt.parts(out)
    p = next(p for t, p in parts if t == 'pic1' and flyt.c_string(p, 4) == 'P_BgL'); p[76:92] = PANEL_VTX
    return flyt.rebuild(out, parts)

def label(lyt):
    def to9(e):
        d = {x[0]: x for x in e}; assert d['C_W'][2][0] == 75
        return usd.setkey(e, 'C_W', 1, [9, 0, 0, 0])
    return usd.edit_layout(lyt, {n: to9 for n in ('T_00', 'T_01', 'P_Pict', 'P_IcoSub')})

def card_mask(lyt):
    parts = flyt.parts(lyt)
    mk = next(p for t, p in parts if t == 'pic1' and flyt.c_string(p, 4) == 'P_Mask'); assert mk[1] == 0x08
    w, h = U('<2f', mk, 68); pack_into('<2f', mk, 68, w, MASK_H)
    tt = next(p for t, p in parts if t == 'txt1' and flyt.c_string(p, 4) == 'T_Title')
    x, y, z = U('<3f', tt, 36); pack_into('<3f', tt, 36, x, y - (MASK_H - h) / 2, z)   # title stays put
    m, o = _mat(parts, 'P_Mask'); assert m[o + 40:o + 43] == b'\0\0\0'; m[o + 43] = MASK_A
    return flyt.rebuild(lyt, parts)

def battery(lyt):
    mask = lambda e: usd.setkey(usd.setkey(usd.setkey(usd.setkey(e, 'C_TI', 1, [0]), 'C_Id', 1, [0]), 'C_B', 1, [0, 0, 0, 0]), 'C_W', 1, [5, 0, 0, 0])
    out = usd.edit_layout(lyt, {'P_ChargeMask': mask, 'P_GaugeEdgeMask': mask})
    parts = flyt.parts(out); n = 0
    for t, p in parts:
        if t == 'pic1' and flyt.c_string(p, 4) in ('P_ChargeMask', 'P_GaugeEdgeMask'): p[76:92] = b'\xff' * 16; n += 1
    assert n == 2
    return flyt.rebuild(out, parts)

# ---- v162 ----
def card_mask_scaled(lyt):
    """same softer/taller gradient on the small lock-screen cards (EntBtnNtf, mask 304x74)"""
    global MASK_H
    parts = flyt.parts(lyt)
    h0 = U('<2f', next(p for t, p in parts if t == 'pic1' and flyt.c_string(p, 4) == 'P_Mask'), 68)[1]
    keep = MASK_H; MASK_H = round(h0 * 120.0 / 88.0)
    try: return card_mask(lyt)
    finally: MASK_H = keep

def checkered(b, dark=237):
    """Checkered1px^r (2x2, clamp-slid under P_BgL): dark texels 0 -> 237 so the panel (B=36,W=5) is
    lerp(36,5,0.93): light ~221 / dark ~43, and after the slide-out it is exactly the right side (palette 5)"""
    import numpy as np
    t = next(t for t in bntx.textures(b) if t['name'] == 'Checkered1px^r'); assert (t['w'], t['h']) == (2, 2)
    a = np.full((4, 4), 255, np.uint8); a[0, 0] = a[1, 1] = dark
    return bntx.repack(b, {'Checkered1px^r': (texcodec.bc4(a, 1), 2, 2, 0, None, None)})

def main_v162(lyt):
    """undo v161's panel recolour (back to stock C_B 36 / vertex white), keep the right side in news state:
    P_LockBgR / P_LocBgRMask fully transparent"""
    out = usd.edit_layout(lyt, {'P_BgL': lambda e: usd.setkey(e, 'C_B', 1, [36, 0, 0, 0])})
    parts = flyt.parts(out)
    for t, p in parts:
        if t == 'pic1':
            n = flyt.c_string(p, 4)
            if n == 'P_BgL': p[76:92] = b'\xff' * 16
            elif n in ('P_LockBgR', 'P_LocBgRMask'):
                for v in range(4): p[76 + 4 * v + 3] = 0
    return flyt.rebuild(out, parts)

def drop_bgr_hide(anim):
    """news-state animations hide P_BgR (the normal right background) -> keep it"""
    pai, table, ents = flan.entries(anim)
    keep = [e for e in ents if flyt.c_string(e) != 'P_BgR']
    return anim if len(keep) == len(ents) else flan.with_entries(anim, pai, table, keep)

def lock_text(lyt):
    return usd.edit_layout(lyt, {'T_00': lambda e: usd.setkey(e, 'C_W', 1, [9, 9, 0, 0])})

def indicator(lyt):
    return usd.edit_layout(lyt, {'P_BtnNews': lambda e: usd.setkey(e, 'C_W', 1, [9, 0, 0, 0])})

# ---- v163 ----
def restore_title(lyt, y):
    parts = flyt.parts(lyt)
    p = next(p for t, p in parts if t == 'txt1' and flyt.c_string(p, 4) == 'T_Title')
    x, _, z = U('<3f', p, 36); pack_into('<3f', p, 36, x, y, z)
    return flyt.rebuild(lyt, parts)

FLIP_MASK = True
def news_mask_texture(b):
    """NewsMask_00^s (70x30, tiled twice across the card) had a horizontal ramp too -> a hard dark block at the
    tile seam. Redrawn as a pure vertical smoothstep (identical columns)."""
    import numpy as np
    t = next(t for t in bntx.textures(b) if t['name'] == 'NewsMask_00^s'); assert (t['w'], t['h']) == (70, 30)
    y = (np.arange(32) + .5) / 30; s = np.clip(y, 0, 1); s = s * s * (3 - 2 * s)
    if FLIP_MASK: s = s[29::-1].tolist() + [0.0, 0.0]; s = np.array(s)    # rendered upside down: row 29 at the top
    a = np.repeat((s * 255 + .5).astype(np.uint8)[:, None], 72, 1)
    return bntx.repack(b, {'NewsMask_00^s': (texcodec.bc4(a, 1 << (t['layout'] & 7)), 70, 30, t['layout'] & 7, None, None)})

def back_button(lyt):
    return usd.edit_layout(lyt, {n: (lambda e: usd.setkey(e, 'C_W', 1, [9, 9, 0, 0])) for n in ('T_BtnB', 'T_00')})

def add_bgl_slide(anim, src_anim):
    """copy the P_BgL texture-slide entry (panel slides away / back) into a news-state animation"""
    pai, table, ents = flan.entries(anim)
    if any(flyt.c_string(e) == 'P_BgL' for e in ents): return anim
    _, _, src = flan.entries(src_anim)
    e = next(e for e in src if flyt.c_string(e) == 'P_BgL')
    return flan.with_entries(anim, pai, table, ents + [e])

# ---- v166 ----
MW, MH, MR = 304, 104, 10.0          # mask texture at card resolution, bottom corner radius = card radius
def news_mask_v166(b):
    """vertical smoothstep, transparent at the top (texture row 0 = mask top with UV 0..1), with the card's
    rounded bottom corners baked in; replaces S_RoundRadius (which rounds all four corners)"""
    import numpy as np
    SS = 4; yy, xx = np.mgrid[0:MH * SS, 0:MW * SS]; X = (xx + .5) / SS; Y = (yy + .5) / SS
    s = np.clip(Y / MH, 0, 1); grad = s * s * (3 - 2 * s)
    cx = np.clip(X, MR, MW - MR); cy = np.minimum(Y, MH - MR)
    inside = ((X - cx) ** 2 + (Y - cy) ** 2 <= MR * MR).astype(np.float32)
    a = (grad * inside).reshape(MH, SS, MW, SS).mean((1, 3))
    img = (a * 255 + .5).astype(np.uint8)
    return bntx.repack(b, {'NewsMask_00^s': (texcodec.bc4(img, 4), MW, MH, 2, None, None)})

def mask_no_round(lyt):
    return usd.edit_layout(lyt, {'P_Mask': lambda e: [x for x in e if x[0] != 'S_RoundRadius'] or [['C_TI', 1, [0]]]})

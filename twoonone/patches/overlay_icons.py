"""Notification pop-up content without the rims made for the first-generation opaque plate (v278).

The stock pop-up sat on an opaque dark plate, so its white icons carry a baked black outline (BC5:
R = grey, G = alpha, ~1.5 px of R = 0 round the white shape) and its text a black drop shadow
(1 px down-right, opaque). On the successor's see-through plate (0.83) both read as black rims
round the text and icons; the successor draws them plain white. The outlined icons keep only their
white part (alpha * grey, colour white); icons whose black is part of the drawing (filled boxes,
the inverted X) are left alone. Text shadows are made transparent.
"""

import numpy as np

from ..formats import bntx, flyt, texcodec

OUTLINED = (
    'OvlBluetooth_32^t', 'OvlBluetooth_64^t', 'OvlCtrlUnknown_64^t', 'OvlIcoBtnHomeBan_64^t',
    'OvlIcoBtnShotBan_64^t', 'OvlIcoBtnZoomBan_64^t', 'OvlIcoCharging_32^t', 'OvlIcoHeadPhoneMute_64^t',
    'OvlIcoHeadPhone_64^t', 'OvlIcoHearingProtection_64^t', 'OvlIcoPlayTimer_64^t', 'OvlIcoSoundL_64^t',
    'OvlIcoSoundMuteUSB_64^t', 'OvlIcoSoundMute_64^t', 'OvlIcoSoundUSB_64^t', 'OvlIcoX_32^t',
)
GREY_ALPHA = 0x03020202          # BC5 channel selector: colour from R, alpha from G
TXT_SHADOW_COLOURS = 76 + 64     # txt1: shadow top / bottom colours (RGBA8 each)


def white_only(r, g):
    """(colour, alpha) of the white part: colour 255, alpha = alpha * grey."""
    a = np.round(g.astype(float) * r.astype(float) / 255).astype(np.uint8)
    return np.full_like(r, 255), a


def icons(b):
    rep = {}
    for t in bntx.textures(b):
        if t['name'] not in OUTLINED:
            continue
        assert t['fmt'] >> 8 == 0x1e and t['comp'] == GREY_ALPHA and t['mips'] == 1, t['name']
        bh = 1 << (t['layout'] & 7)
        wb, hb = -(-t['w'] // 4), -(-t['h'] // 4)
        r, g = texcodec.bc5_decode(bntx.deswizzle(bntx.raw(b, t), wb, hb, 16, bh), wb * 4, hb * 4)
        c, a = white_only(r, g)
        rep[t['name']] = (texcodec.bc5(c, a, bh), t['w'], t['h'], t['layout'] & 7, None, None)
    assert len(rep) == len(OUTLINED), sorted(set(OUTLINED) - set(rep))
    return bntx.repack(b, rep)


def no_text_shadow(lyt):
    parts = flyt.parts(lyt)
    n = 0
    for t, p in parts:
        if t == 'txt1':
            for o in (TXT_SHADOW_COLOURS, TXT_SHADOW_COLOURS + 4):
                p[o + 3] = 0
            n += 1
    return flyt.rebuild(lyt, parts) if n else lyt


# v281: the charging bolt sits on the green battery gauge, where its black outline is part of the
# drawing (it parts the white bolt from the green): back to stock.
KEEP_OUTLINE = ('OvlIcoCharging_32^t',)


def stock_icons(b, stock):
    rep = {}
    for name in KEEP_OUTLINE:
        t = bntx.texture(stock, name)
        rep[name] = (bntx.raw(stock, t), t['w'], t['h'], t['layout'] & 7, None, None)
    return bntx.repack(b, rep)

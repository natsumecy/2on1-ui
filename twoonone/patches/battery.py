"""The successor's console battery icon (BatteryConsole: HOME, lock screen, long-press menu).

Our own drawings (assets/battery/*.alpha, 8-bit alpha): a rounded outline (shell 36 x 20) and a
32 x 32 atlas with the charging bolt (0, 0, 16 x 20), the bolt's outline used as a mask
(16, 0, 16 x 20) and the rounded gauge end (0, 21, 25 x 11).

Layout: the outline (P_Ico00, 38.88 wide) is drawn under the battery contents, the stock solid
base is invisible, the gauge fills (P_GaugeNml / P_GaugeOther) cover the outline's inner area,
and two masks in the background colour cut the bolt's outline (P_ChargeMask, shown with the
bolt) and the gauge's rounded end (P_GaugeEdgeMask) out of the fill.
"""
import os
from struct import pack_into, unpack_from

import numpy as np

from ..formats import bntx, flan, flyt, texcodec

ASSETS = os.path.join(os.path.dirname(__file__), '..', 'assets', 'battery')
ATLAS = 32
MASK_RGB = bytes.fromhex('1c1c1cff')          # dark HOME background (hud.charge_bolt rebinds it)
GAUGE_X, GAUGE_W, GAUGE_H = -15.12, 27.0, 12.0
SHELL_W = 38.88
BOLT, BOLT_MASK, GAUGE_END = (0, 0, 16, 20), (16, 0, 16, 20), (0, 21, 25, 11)


def _uv(cell, size=ATLAS):
    x, y, w, h = cell
    u0, v0, u1, v1 = x / size, y / size, (x + w) / size, (y + h) / size
    return u0, v0, u1, v0, u0, v1, u1, v1


def layout(lyt):
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Ico00')
    assert parts[i + 1][0] == 'usd1'
    shell = parts[i:i + 2]
    del parts[i:i + 2]
    flyt.set_size(shell[0][1], SHELL_W, 20.0)
    j = flyt.find(parts, 'pan1', 'N_00')
    parts[j:j] = shell                                     # under the battery contents
    flyt.pane(parts, 'P_BatBase', ('pic1',))[2] = 0          # stock solid base invisible
    for name in ('P_GaugeNml', 'P_GaugeOther'):
        p = flyt.pane(parts, name, ('pic1',))
        _, y, z = flyt.translate(p)
        flyt.set_translate(p, GAUGE_X, y, z)
        flyt.set_size(p, GAUGE_W, GAUGE_H)

    c = flyt.find(parts, 'pic1', 'P_Charge')
    bolt = parts[c][1]
    flyt.set_translate(bolt, -2.0, 0.0, 0.0)
    flyt.set_size(bolt, *BOLT[2:])
    flyt.set_uvs(bolt, *_uv(BOLT))
    assert parts[c + 1][0] == 'usd1'
    del parts[c + 1]                                       # the bolt takes the material colour
    mask = bytearray(bolt)
    flyt.set_name(mask, 'P_ChargeMask')
    mask[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = MASK_RGB * 4
    flyt.set_uvs(mask, *_uv(BOLT_MASK))
    edge = bytearray(mask)
    flyt.set_name(edge, 'P_GaugeEdgeMask')
    edge[0] |= 1
    flyt.set_translate(edge, GAUGE_X + GAUGE_W / 2, 0.0, 0.0)
    flyt.set_size(edge, GAUGE_W, GAUGE_H)
    flyt.set_uvs(edge, *_uv(GAUGE_END))
    parts[c:c] = [('pic1', edge), ('pic1', mask)]
    flyt.group_add(parts, 'G_State', ['P_ChargeMask'])
    return flyt.rebuild(lyt, parts)


def _keys(anim, pane, magic, target):
    """[(absolute offset of each key value, value)] of one hermite curve."""
    pai, table, ents = flan.entries(anim)
    out = []
    for e in ents:
        if flan.entry_name(e) != pane:
            continue
        at = anim.find(e)
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != magic:
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = unpack_from('<BBHH', e, b)
                if tg == target:
                    assert typ == 2
                    out += [(at + b + 12 + 12 * k + 4, unpack_from('<f', e, b + 12 + 12 * k + 4)[0]) for k in range(nk)]
    return out


def state_anim(anim):
    """BatteryConsole_State: the bolt stays at x -2 inside the outline (stock slides it out to 26
    while charging); the mask follows it (copy of the bolt's entry)."""
    d = bytearray(anim)
    for o, _ in _keys(anim, 'P_Charge', b'FLPA', flan.TX):
        pack_into('<f', d, o, -2.0)
    pai, table, ents = flan.entries(bytes(d))
    bolt = next(e for e in ents if flan.entry_name(e) == 'P_Charge')
    mask = b'P_ChargeMask'.ljust(28, b'\0') + bolt[28:]
    return flan.with_entries(bytes(d), pai, table, ents + [mask])


def color_anim(anim):
    """BatteryConsole_Color: the stock base's fade stays at 0 (it would show the solid base); the
    bolt keeps its own colour (its entries go)."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    e = next(e for e in ents if flan.entry_name(e) == 'P_BatBase' and e[29] == 0)
    at = anim.find(e)
    t = e.index(b'FLVC') + 12
    typ, n, _, off = unpack_from('<HHHI', e, t + 2)
    assert (typ, n) == (2, 5)
    for k in range(n):
        pack_into('<f', d, at + t + off + 12 * k + 4, 0.0)
    pai, table, ents = flan.entries(bytes(d))
    return flan.with_entries(bytes(d), pai, table, [e for e in ents if flan.entry_name(e) != 'P_Charge'])


GAUGE_COLOURS = {   # FLMC target: (stock keys, ours) - low battery / charging fill colours
    4: ((255, 255, 90, 90, 255), (255, 255, 0, 0, 255)),
    5: ((255, 255, 85), (230, 230, 64)),
    6: ((255, 255, 12, 12, 0), (255, 255, 0, 0, 72)),
}


def battery_colour_anim(anim):
    d = bytearray(anim)
    for target, (stock, ours) in GAUGE_COLOURS.items():
        keys = _keys(anim, 'P_GaugeOther', b'FLMC', target)
        assert tuple(v for _, v in keys) == stock, keys
        for (o, _), v in zip(keys, ours):
            pack_into('<f', d, o, v)
    return bytes(d)


def _alpha(name, w, h):
    return np.frombuffer(open(os.path.join(ASSETS, name + '.alpha'), 'rb').read(), np.uint8).reshape(h, w)


def atlas():
    a = np.zeros((ATLAS, ATLAS), np.uint8)
    for name, (x, y, w, h) in (('bolt', BOLT), ('bolt_mask', BOLT_MASK)):
        a[y:y + h, x:x + w] = _alpha(name, w, h)
    x, y, w, h = GAUGE_END
    a[y:y + h, x:x + w] = 255 - _alpha('gauge', w, h)      # mask = everything outside the rounded end
    return a


def textures(b):
    """__Combined.bntx with the outline and the bolt / mask / gauge-end atlas."""
    return bntx.repack(b, {'IcoBattM_64^s': (texcodec.bc4(_alpha('shell', 36, 20), 1), 36, 20, 0, None, None),
                           'IcoChargingM_22^s': (texcodec.bc4(atlas(), 1), ATLAS, ATLAS, 0, None, None)})


FILES = {'blyt/BatteryConsole.bflyt': layout, 'anim/BatteryConsole_State.bflan': state_anim,
         'anim/BatteryConsole_Color.bflan': color_anim,
         'anim/BatteryConsole_BatteryColor.bflan': battery_colour_anim, 'timg/__Combined.bntx': textures}


def apply(files):
    """The console battery in one archive's {path: bytes} (in place)."""
    for k, fn in FILES.items():
        files[k] = fn(files[k])

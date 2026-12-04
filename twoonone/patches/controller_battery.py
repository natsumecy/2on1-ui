"""Controller applet battery icons in the successor's style already used on HOME.

- textures / LYT_ANIMS: HOME's battery textures and BatteryConsole layout + animations copied in.
- battery_ctrl: the Joy-Con gauge as three segments on HOME's inner area.
- slim_texture: controller frames draw the outline from the slim BC5 texture (R = 255,
  G = shape); it is redrawn with HOME's outline shape so it fits the resized gauge.
- console_bolt / ctrl_bolt / ctrl_state_anim: charging bolts like the HUD, masks in the panel
  colour, the Joy-Con bolt centred inside the battery with its own outline mask.
"""
from struct import pack_into, unpack_from

import numpy as np

from ..formats import bntx, flan, flyt, texcodec, usd
from . import toggle

TEXTURES = ('IcoBattM_64^s', 'IcoChargingM_22^s', 'OceanFontNumL^d')
LYT_ANIMS = ('blyt/BatteryConsole.bflyt', 'anim/BatteryConsole_BatteryColor.bflan',
             'anim/BatteryConsole_Color.bflan', 'anim/BatteryConsole_State.bflan')


def textures(ctrl_bntx, home_bntx):
    rep = {}
    for n in TEXTURES:
        t = bntx.texture(home_bntx, n)
        rep[n] = (bntx.raw(home_bntx, t), t['w'], t['h'], t['layout'] & 7, t['fmt'], t['comp'])
    return bntx.repack(ctrl_bntx, rep)


# Joy-Con gauge: 3 segments on HOME's inner area (x -15.1 .. 11.9, height 12)
SEGMENT_X = {'P_Gauge_00': -15.1, 'P_Gauge_03': -15.1, 'P_GaugeLow': -15.1,
             'P_Gauge_01': -6.1, 'P_Gauge_04': -6.1, 'P_Gauge_02': 2.9, 'P_Gauge_05': 2.9}


def battery_ctrl(lyt):
    parts = flyt.parts(lyt)
    seen = set()
    for t, p in parts:
        if t != 'pic1':
            continue
        name = flyt.pane_name(p)
        if name in SEGMENT_X:
            _, y, z = flyt.translate(p)
            flyt.set_translate(p, SEGMENT_X[name], y, z)
            flyt.set_size(p, 2.0 if name == 'P_GaugeLow' else 9.0, 12.0)
            seen.add(name)
        elif name == 'P_Ico_00':
            flyt.set_size(p, 38.9, 20.0)
            seen.add(name)
    assert len(seen) == len(SEGMENT_X) + 1, seen
    return flyt.rebuild(lyt, parts)


SLIM = 'IcoBattMSlim_64^t'


def slim_texture(ctrl_bntx, home_bntx):
    h = bntx.texture(home_bntx, 'IcoBattM_64^s')
    s = bntx.texture(ctrl_bntx, SLIM)
    assert (h['w'], h['h']) == (s['w'], s['h']) == (36, 20) and s['fmt'] >> 8 == 0x1e
    shape = bntx.decode_alpha(home_bntx, 'IcoBattM_64^s')
    red = np.full((20, 36), 255, np.uint8)
    bh = s['layout'] & 7
    return bntx.repack(ctrl_bntx, {SLIM: (texcodec.bc5(red, shape, 1 << bh), 36, 20, bh, None, None)})


# ---- charging bolts ---------------------------------------------------------------------------

PANEL_ID = 44                      # palette 44: dark 70 / light 240 = controller panel (measured)
OUTLINE_BINDING = [9, 2, 4, 71]    # P_Ico00's binding
BOLT_UV = (0.0, 0.0, 0.5, 0.0, 0.0, 0.625, 0.5, 0.625)     # HOME 32 x 32 atlas: left cell = bolt
MASK_UV = (0.5, 0.0, 1.0, 0.0, 0.5, 0.625, 1.0, 0.625)     # right cell = bolt outline (mask)
WHITE = b'\xff' * 16


def console_bolt(lyt):
    """BatteryConsole (copied from HOME): bolt like the outline, masks in the panel colour."""
    panel = usd.bind([PANEL_ID])
    out = usd.edit_layout(lyt, {'P_Charge': usd.bind(OUTLINE_BINDING),
                                'P_ChargeMask': panel, 'P_GaugeEdgeMask': panel})
    parts = flyt.parts(out)
    for t, p in parts:
        if t == 'pic1' and flyt.pane_name(p) in ('P_ChargeMask', 'P_GaugeEdgeMask'):
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = WHITE
    return flyt.rebuild(out, parts)


def ctrl_bolt(lyt, groups):
    """BatteryCtrl (Joy-Con): bolt 16 x 20 from the atlas' left cell, and an outline mask from its
    right cell with its own material (BatteryCtrl_Color animates P_Charge's material)."""
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Charge')
    bolt = parts[i][1]
    flyt.set_size(bolt, 16.0, 20.0)
    flyt.set_uvs(bolt, *BOLT_UV)
    e = flyt.material_entry(parts, unpack_from('<H', bolt, flyt.MATERIAL)[0])
    e[:28] = b'P_ChargeMask'.ljust(28, b'\0')
    mi = flyt.add_material(parts, e)
    mask = bytearray(bolt)
    flyt.set_name(mask, 'P_ChargeMask')
    flyt.set_uvs(mask, *MASK_UV)
    mask[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = WHITE
    pack_into('<H', mask, flyt.MATERIAL, mi)
    parts[i:i] = [('pic1', mask), ('usd1', bytes(toggle.shape_usd(PANEL_ID, 0.0)))]
    for t, p in parts:
        if t == 'grp1' and flyt.c_string(p, 0) in groups:
            k = unpack_from('<H', p, 34)[0]
            p.extend(b'P_ChargeMask'.ljust(24, b'\0'))
            pack_into('<H', p, 34, k + 1)
    return flyt.rebuild(lyt, parts)


def ctrl_state_anim(anim):
    """Charging: the bolt stays centred (stock moved it to x 26 and the battery 6 left); the mask
    follows the bolt; both visible only in the charging frame."""
    pai, table, ents = flan.entries(anim)
    out = [e for e in ents if flan.entry_name(e) not in ('N_State', 'P_Charge')]
    pos = [(-110.0, -2.0, 0.0), (1.0, -2.0, 0.0)]
    for name in ('P_ChargeMask', 'P_Charge'):
        out.append(flan.flpa(name, [(flan.TX, pos)]))
        out.append(flan.flvi(name, [(0, 0), (1, 1), (2, 0)]))
    return flan.with_entries(anim, pai, table, out)

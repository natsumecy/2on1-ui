"""HOME navigation row in the successor's arrangement, written against the stock layouts.

- RdtBase: the nine round buttons sit evenly 92.5 px apart, 15 px below the stock row, the
  system area (N_System) centred.
- RdtBtnIconGame: game icons, their press flash and blank tile rounded 12 px, focus frame
  16 px; press / touch flash in the accent palette (92).
"""
from struct import pack

from ..formats import bntx, flan, flyt, usd

ACCENT = 92
ROW_Y, ROW_STEP = -15.0, 92.5
# part instance: (x slot, size or None = keep)
ROW = {'L_BtnLR': (-4, (508.0, 180.0)), 'L_BtnNoti': (-3, (508.0, 180.0)), 'L_BtnShop': (-2, (508.0, 180.0)),
       'L_BtnPvr': (-1, (100.0, 100.0)), 'L_BtnSplay': (0, None), 'L_BtnCtrl': (1, (100.0, 100.0)),
       'L_BtnVgc': (2, None), 'L_BtnSet': (3, (100.0, 100.0)), 'L_BtnPow': (4, (100.0, 100.0))}
SYSTEM_Y = -186.0


def row(lyt):
    """RdtBase: nav buttons evenly spaced under the pill."""
    ps = flyt.parts(lyt)
    for t, p in ps:
        if t not in flyt.PANE_TAGS:
            continue
        name = flyt.pane_name(p)
        if name == 'N_System':
            flyt.set_translate(p, 0.0, SYSTEM_Y, flyt.translate(p)[2])
        elif name in ROW:
            slot, size = ROW[name]
            flyt.set_translate(p, slot * ROW_STEP, ROW_Y, flyt.translate(p)[2])
            if size:
                flyt.set_size(p, *size)
    return flyt.rebuild(lyt, ps)


def _radius_first(r):
    """S_RoundRadius set in place, or inserted as the first entry (order kept identical to the
    reference output; the system does not care)."""
    def fn(e):
        if usd.get(e, 'S_RoundRadius') is not None:
            return usd.setkey(e, 'S_RoundRadius', usd.FLOAT, [r])
        return [['S_RoundRadius', usd.FLOAT, [r]]] + e
    return fn


def icon_game(lyt):
    """RdtBtnIconGame: rounded icon tiles, accent press flash."""
    r12 = usd.round_radius(12.0)
    r12_first = _radius_first(12.0)

    def flash(e):
        return r12(usd.setkey(e, 'C_W', usd.INT, [ACCENT, 0, 0, 0]))
    return usd.edit_layout(lyt, {'P_BtnBase': r12_first, 'P_PresentBack': r12, 'P_IconGame': r12, 'P_Blank': r12_first,
                                 'P_BtnDecideKey': flash, 'P_BtnTouch': flash,
                                 'P_InnerCursor': usd.round_radius(16.0)})


# ---- single-texture icons ------------------------------------------------------------------
# The successor draws each nav icon as one picture. The stock buttons build some icons from
# several panes (controller: body + stick + ABXY, album: stacked photos, ...) and show a base
# circle and a balloon tip; all of that is hidden and the one remaining icon pane is 64 x 56
# (the icon texture size). Power has no press flash (vertex colours transparent).

ICON_W, ICON_H = 64.0, 56.0
CLEAR = bytes(16)
ICONS = {
    'RdtBtnCtrl': dict(hide=('P_PictBase', 'N_Tip', 'P_Stick', 'P_Y', 'P_X', 'P_A', 'P_B'), icon=('P_Form',)),
    'RdtBtnLR': dict(hide=('N_Tip', 'P_LR_01'), icon=('P_LR_00',)),
    'RdtBtnNtf': dict(hide=('P_PictBase', 'N_Tip', 'P_PictNtf_01')),
    'RdtBtnPow': dict(hide=('P_PictBase', 'N_Tip'), clear=('P_PictBase', 'P_Effect')),
    'RdtBtnPvr': dict(hide=('P_PictBase', 'N_Tip', 'N_01', 'N_02', 'P_Pict_01', 'P_Color'),
                      move={'P_Pict_00': (22.0, 13.0)}, vtx={'P_Pict_01': bytes.fromhex('4c99ebff') * 4},
                      white=('P_Pict_01',)),
    'RdtBtnSet': dict(hide=('P_PictBase', 'N_Tip')),
    'RdtBtnShop': dict(hide=('P_PictBase', 'N_Tip'), icon=('P_Pict',)),
    'RdtBtnSplay': dict(hide=('P_PictBase', 'N_Tip', 'N_Wave', 'P_Pict_01', 'P_Pict_02', 'P_Pict_03')),
    'RdtBtnVgc': dict(hide=('P_PictBase', 'N_Tip', 'P_00', 'P_01')),
    'RdtBtnMyPage': dict(hide=('L_Balloon',)),
}


def single_icon(lyt, button):
    """One nav button layout (stock) with the successor's single-picture icon."""
    rule = ICONS[button]
    ps = flyt.parts(lyt)
    for t, p in ps:
        if t not in flyt.PANE_TAGS:
            continue
        name = flyt.pane_name(p)
        if name in rule.get('hide', ()):
            p[0] &= ~1
        if name in rule.get('icon', ()):
            flyt.set_size(p, ICON_W, ICON_H)
        if name in rule.get('clear', ()):
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = CLEAR
        if name in rule.get('vtx', {}):
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = rule['vtx'][name]
        if name in rule.get('move', {}):
            x, y = rule['move'][name]
            flyt.set_translate(p, x, y, flyt.translate(p)[2])
    if rule.get('white'):                       # material white channel -> white (hidden photo stack)
        mat = next(q for t, q in ps if t == 'mat1')
        for nm, off in flyt.materials(ps):
            if nm in rule['white']:
                mat[off + 40:off + 43] = b'\xff\xff\xff'
    return flyt.rebuild(lyt, ps)


# Basic build (stock icons): the nav pill is the buttons' background, so their white base circles
# (P_PictBase) are hidden too, as the full build's single icons do; the NSO button keeps its red
# circle (RdtBtnLR has no P_PictBase rule).
def no_base_circles(files):
    for b, rule in ICONS.items():
        if 'P_PictBase' not in rule.get('hide', ()):
            continue
        k = 'blyt/%s.bflyt' % b
        ps = flyt.parts(files[k])
        flyt.pane(ps, 'P_PictBase', ('pic1',))[0] &= ~1
        files[k] = flyt.rebuild(files[k], ps)
    return files


# The nav icon textures are replaced by the icon / decide-animation steps, which grow the
# texture in place and keep its header: BC3 with alpha in every channel, and the info / access
# flags the first theme tool wrote (0x01 / 0x20; stock BC4, 0x09 / 0x21). The base rule sets
# these header fields; the stock data stays until those steps replace it.
NAV_TEXTURES = ('RdtIcoCtrl_00^s', 'RdtIcoHomeSplayFrame^s', 'RdtIcoHomeVgc^s', 'RdtIcoLR_00^s',
                'RdtIcoNews_00_Home^s', 'RdtIcoPvr_00^s', 'RdtIcoPwrForm^s', 'RdtIcoSet^s', 'RdtIcoShop^s')


def icon_texture_flags(b):
    for name in NAV_TEXTURES:
        b = bntx.set_header(b, name, flags=0x01, fmt=0x1c01, access=0x20, comp=0x05050505)
    return b


def single_icons(files):
    """All nav buttons of the HOME archive {path: bytes} (edited in place)."""
    for b in ICONS:
        k = 'blyt/%s.bflyt' % b
        files[k] = single_icon(files[k], b)
    return files


# ---- All Software button: starting geometry ---------------------------------------------------
# The later steps (v128 successor layout, v131 circle, v135 2.5x matrix) start from a 108 px tile
# shown at 0.65 with 12 px corners and a 133 px focus at 0.8; the balloon is hidden.

def full_launcher_tile(lyt):
    ps = flyt.parts(lyt)
    for t, p in ps:
        if t not in flyt.PANE_TAGS:
            continue
        name = flyt.pane_name(p)
        if name == 'P_PictBase':
            p[flyt.SCALE:flyt.SCALE + 8] = pack('<2f', 0.65, 0.65)
            p[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = bytes.fromhex('6e7a91ff') * 4
        elif name in ('P_BtnDecideKey', 'P_BtnTouch', 'P_Effect'):
            flyt.set_size(p, 108.0, 108.0)
        elif name == 'N_BtnFocusKey':
            p[flyt.SCALE:flyt.SCALE + 8] = pack('<2f', 0.8, 0.8)
            flyt.set_size(p, 133.0, 133.0)
        elif name == 'L_Balloon':
            p[0] &= ~1
        elif name == 'B_Hit':
            flyt.set_size(p, 140.0, 140.0)
    out = flyt.rebuild(lyt, ps)
    r12 = usd.round_radius(12.0)
    return usd.edit_layout(out, {
        'P_PictBase': lambda e: usd.setkey(r12(e), 'S_DropShadowSize', usd.FLOAT, [2.0]),
        'N_BtnFocusKey': r12, 'P_Effect': r12, 'P_BtnDecideKey': r12, 'P_BtnTouch': r12})


# ---- Settings button decide effect and the error icon ------------------------------------------

SET_EFFECT = [  # (pane, tag, target, hermite keys): the gear turns a quarter, no bounce, softer flash
    # (0.0600000024: the computed slope as stored, one float32 step above 0.06)
    ('P_Effect', b'FLPA', 6, [(0.0, 1.0, 0.0600000024), (5.0, 1.156, 0.012), (20.0, 1.18, 0.0)]),
    ('P_Effect', b'FLPA', 7, [(0.0, 1.0, 0.0600000024), (5.0, 1.156, 0.012), (20.0, 1.18, 0.0)]),
    ('P_Effect', b'FLVC', 16, [(0.0, 0.0, 40.0), (3.0, 110.0, 0.0), (20.0, 0.0, 0.0)]),
    ('N_PictRotate', b'FLPA', 5, [(0.0, 0.0, 0.0), (5.0, -45.0, 0.0), (14.0, -90.0, 0.0)]),
    ('N_PictPos', b'FLPA', 0, [(0.0, 0.0, 0.0), (5.0, 0.0, 0.0), (14.0, 0.0, 0.0)]),
]


def set_effect(anim):
    """RdtBtnSet_Effect."""
    for pane, magic, target, keys in SET_EFFECT:
        anim = flan.set_curve(anim, pane, magic, target, keys)
    return anim


def icon_error(lyt):
    """IconError: the half-transparent white texture from the 64-alpha one (as on other screens)."""
    parts = flyt.parts(lyt)
    flyt.rename_texture(parts, 'White1x1A128^s', 'White1x1A64^t')
    return flyt.rebuild(lyt, parts)


# ---- icon baselines --------------------------------------------------------------------------
# Shop and Album sat 1 / 2 px above Game Share's bottom edge (-18 from the button centre); News is
# taller and only centres (1 px down -> centre -0.5). Whole pixels only: the 64 px icon textures
# blur on half pixels. The panes move together with everything drawn on the icon (Shop's fill
# layers are its siblings), and every y key of theirs in the button's
# animations moves by the same amount.
ICON_NUDGE = {  # button: (panes, dy)
    'RdtBtnShop': (('P_Pict', 'P_ShopFill1', 'P_ShopFill2', 'P_ShopFill3', 'P_ShopFill4', 'P_ShopFill5'), -1.0),
    'RdtBtnPvr': (('N_Pos',), -2.0),
    'RdtBtnNtf': (('N_Pict_00',), -1.0),
}


def _shift_y_keys(anim, panes, dy):
    from struct import pack_into as _pi, unpack_from as _uf
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    for e in ents:
        if flan.entry_name(e) not in panes or e[29] != 0:
            continue
        at = bytes(d).find(bytes(e))
        for o in _uf('<%dI' % e[28], e, 32):
            if e[o:o + 4] != b'FLPA':
                continue
            for c in _uf('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = _uf('<BBHH', e, b)
                if tg != flan.TY:
                    continue
                size = 12 if typ == 2 else 8
                for k in range(nk):
                    p = at + b + 12 + size * k + 4
                    _pi('<f', d, p, _uf('<f', d, p)[0] + dy)
    return bytes(d)


def icon_baselines(files):
    """HOME archive {path: bytes}: the ICON_NUDGE moves (in place)."""
    for button, (panes, dy) in ICON_NUDGE.items():
        k = 'blyt/%s.bflyt' % button
        parts = flyt.parts(files[k])
        for t, p in parts:
            if t in flyt.PANE_TAGS and flyt.pane_name(p) in panes:
                x, y, z = flyt.translate(p)
                flyt.set_translate(p, x, y + dy, z)
        files[k] = flyt.rebuild(files[k], parts)
        for a in [a for a in files if a.startswith('anim/%s_' % button)]:
            files[a] = _shift_y_keys(files[a], panes, dy)


# ---- News / Shop icon panes on the whole 64 x 56 texture cell (UVs 0..1): the decide animations'
# frame cells are laid out against it (the first theme tool had cropped them)
FULL_CELL_ICONS = {'RdtBtnNtf': 'P_PictNtf_00', 'RdtBtnShop': 'P_Pict'}


def full_cell_icons(files):
    for button, pane in FULL_CELL_ICONS.items():
        k = 'blyt/%s.bflyt' % button
        parts = flyt.parts(files[k])
        pic = flyt.pane(parts, pane, ('pic1',))
        flyt.set_size(pic, 64.0, 56.0)
        flyt.set_uvs(pic, 0, 0, 1, 0, 0, 1, 1, 1)
        files[k] = flyt.rebuild(files[k], parts)

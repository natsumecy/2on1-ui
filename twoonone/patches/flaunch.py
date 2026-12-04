"""All Software page (Flaunch.szs) in the successor's arrangement, written against stock.

- FlcCntMain: no sort row and no header, content 35 px from the top (scroll area from y 90,
  580 high), group / sort buttons in the bottom right corner.
- FlcBtnIconGame: icons rounded 8 px, focus 14 px; press / touch flash neutral white.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd


def main_layout(lyt):
    ps = flyt.parts(lyt)
    for t, p in ps:
        if t not in flyt.PANE_TAGS:
            continue
        name = flyt.pane_name(p)
        if name == 'N_PosAll':
            x, _, z = flyt.translate(p)
            flyt.set_translate(p, x, -35.0, z)
        elif name in ('N_Sort', 'L_Header'):
            p[0] &= ~1
        elif name in ('L_BtnGrp', 'L_BtnSort'):
            flyt.set_translate(p, 604.0, -375.0, flyt.translate(p)[2])
        elif name == 'NH_CntInOut':                 # scroll area: from y 90, 580 high
            x, _, z = flyt.translate(p)
            flyt.set_translate(p, x, 90.0, z)
            flyt.set_size(p, 0.0, 580.0)
    return flyt.rebuild(lyt, ps)


def icon_game(lyt):
    def first(r):
        def fn(e):
            if usd.get(e, 'S_RoundRadius') is not None:
                return usd.setkey(e, 'S_RoundRadius', usd.FLOAT, [r])
            return [['S_RoundRadius', usd.FLOAT, [r]]] + e
        return fn
    return usd.edit_layout(lyt, {'P_BtnBase': first(8.0), 'P_IconGame': first(8.0), 'P_Blank': first(8.0),
                                 'P_InnerCursor': first(14.0), 'N_BtnFocusKey': first(14.0)})


def _visibility_keys(anim, pane, values):
    """Set the FLVI step key values of `pane` (one per key, in order)."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    for e in ents:
        if flan.entry_name(e) != pane:
            continue
        at = bytes(d).find(bytes(e))
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != b'FLVI':
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, _, typ, nk = unpack_from('<BBHH', e, b)
                assert typ == 1 and nk == len(values)
                for i, v in enumerate(values):
                    pack_into('<H', d, at + b + 12 + 8 * i + 4, v)
    return bytes(d)


def type_anim(anim):
    """FlcCntMain_Type: the re-download link and the empty-list text stay hidden."""
    anim = _visibility_keys(anim, 'L_ReDL', [0])
    return _visibility_keys(anim, 'T_Empty', [0, 0])


def nav_background(lyt):
    """BgNav_Root: plain white instead of the stock nav background texture."""
    parts = flyt.parts(lyt)
    flyt.rename_texture(parts, 'NavBg_03^d', 'White1x1^r')
    return flyt.rebuild(lyt, parts)


def rules(files):
    """Stock Flaunch {path: bytes} -> with the rules above (edited in place)."""
    files['blyt/BgNav_Root.bflyt'] = nav_background(files['blyt/BgNav_Root.bflyt'])
    files['blyt/FlcCntMain.bflyt'] = main_layout(files['blyt/FlcCntMain.bflyt'])
    files['blyt/FlcBtnIconGame.bflyt'] = icon_game(files['blyt/FlcBtnIconGame.bflyt'])
    files['anim/FlcCntMain_Type.bflan'] = type_anim(files['anim/FlcCntMain_Type.bflan'])
    return files

"""Friend online indicator in the successor style: an opaque green dot on the avatar, and no
status lamp under the name (the text alone - game title or "online" - centred like the name).

The dot/ring panes must not use the card-base material: its texture is White1x1A0^t (alpha 0)
and its black channel alpha 0x50, which renders them ~31 % opaque.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

SHAPE_MAT = 'P_OnlineShape'


def opaque_material(lyt, panes, template='P_BtnCardBase', texture='White1x1^r'):
    ps = flyt.parts(lyt)
    idx = [n for n, _ in flyt.materials(ps)].index(template)
    e = flyt.material_entry(ps, idx)
    e[:28] = SHAPE_MAT.encode().ljust(28, b'\0')
    e[36:40] = b'\0\0\0\0'
    e[40:44] = b'\xff\xff\xff\xff'
    ti = flyt.add_texture(ps, texture)
    assert e[28] & 3
    pack_into('<H', e, 44, ti)
    mi = flyt.add_material(ps, e)
    for n in panes:
        p = flyt.pane(ps, n, ('pic1',))
        pack_into('<H', p, flyt.MATERIAL, mi)
    return flyt.rebuild(lyt, ps)


def hide(lyt, names):
    ps = flyt.parts(lyt)
    for n in names:
        flyt.pane(ps, n)[2] = 0                      # pane alpha 0: visibility keys still run, never seen
    return flyt.rebuild(lyt, ps)


def centre_text(lyt, name, width):
    ps = flyt.parts(lyt)
    p = flyt.pane(ps, name, ('txt1',))
    p[1] = 0                                         # origin centre
    p[0x54] = 0                                      # text position: centre
    p[0x55] = 0                                      # alignment: centre
    x, y, z = flyt.translate(p)
    flyt.set_translate(p, 0.0, y, z)
    w, h = flyt.size(p)
    flyt.set_size(p, width, h)
    return flyt.rebuild(lyt, ps)


def move_text(lyt, name, dx):
    ps = flyt.parts(lyt)
    p = flyt.pane(ps, name, ('txt1',))
    x, y, z = flyt.translate(p)
    flyt.set_translate(p, x + dx, y, z)
    return flyt.rebuild(lyt, ps)


def map_keys(anim, fn):
    """fn(pane, magic, target, value) -> value for every hermite key."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    n = 0
    for e in ents:
        name = flan.entry_name(e)
        at = bytes(d).find(bytes(e))
        for o in unpack_from('<%dI' % e[28], e, 32):
            magic = bytes(e[o:o + 4])
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                b = o + c
                _, tg, typ, nk = unpack_from('<BBHH', e, b)
                if typ != 2:
                    continue
                for i in range(nk):
                    pos = at + b + 12 + 12 * i + 4
                    v = unpack_from('<f', d, pos)[0]
                    nv = fn(name, magic, tg, v)
                    if nv != v:
                        pack_into('<f', d, pos, nv)
                        n += 1
    return bytes(d), n


def no_lamp_sizes(anim):
    """FrdBtnList_OnOffSize: frame 0 = lamp shown (offset 11, widths 144/136), frame 1 = no lamp
    (0, 162/154). Make both frames the no-lamp layout."""
    table = {(flan.TX, 11.0): 0.0, (flan.W, 144.0): 162.0, (flan.W, 136.0): 154.0}
    return map_keys(anim, lambda pane, magic, tg, v: table.get((tg, round(v, 3)), v) if magic == b'FLPA' else v)


# ---- online count texts (part-instance overrides) ----------------------------------------------
# The HOME avatar's online-friend count (RdtBtnMyPage L_Num_00..02, GTNumM digits) and the My Page
# nav subtitle "Online: n" (MypNav L_BtnFrdList -> BtnNav_Root T_Sub) take the system lime from
# palette ids written into the part instances' own user data, not into the part layouts.
# The successor's online green (FgOnlineText / BgOnlineLamp) is (24, 200, 64) dark / (32, 176, 0)
# light. No NS1 palette entry follows the theme closer than one fixed colour, and this one is
# about dE 6.5 from both (the earlier (72, 166, 32) was dE 19.5 / 14.6).
ONLINE_GREEN = bytes([28, 190, 40, 255])


def _unbind(lime):
    return lambda vals: tuple(0 if x in lime else x for x in vals)


def count_digits(lyt, parts_named, lime, rgba=ONLINE_GREEN):
    """Part instances whose override carries the digit pane itself (with a material of this layout):
    lime slots unbound, that material's white -> rgba."""
    ps = flyt.parts(lyt)
    mats = flyt.materials(ps)
    mat = next(p for t, p in ps if t == 'mat1')
    done = 0
    for t, p in ps:
        if t != 'prt1' or flyt.c_string(p, 4) not in parts_named:
            continue
        assert usd.remap_in_parts(p, _unbind(lime)) == 1
        o = p.find(b'pic1')
        mi = unpack_from('<H', p, o + 8 + flyt.MATERIAL)[0]
        off = mats[mi][1]
        mat[off + 40:off + 44] = rgba
        done += 1
    assert done == len(parts_named)
    return flyt.rebuild(lyt, ps)


def unbind_override(lyt, part, lime):
    """Lime slots of one part instance's user-data override -> 0 (the part pane's material white)."""
    ps = flyt.parts(lyt)
    p = flyt.pane(ps, part, ('prt1',))
    assert usd.remap_in_parts(p, _unbind(lime)) == 1
    return flyt.rebuild(lyt, ps)


def material_white(lyt, pane, rgba=ONLINE_GREEN):
    """Material white of `pane` (txt1/pic1 with its own material) -> rgba."""
    ps = flyt.parts(lyt)
    t, p = next((t, p) for t, p in ps if t in ('txt1', 'pic1') and flyt.pane_name(p) == pane)
    mi = unpack_from('<H', p, flyt.MATERIAL if t == 'pic1' else 80)[0]
    name, off = flyt.materials(ps)[mi]
    assert name == pane, (name, pane)
    next(q for tt, q in ps if tt == 'mat1')[off + 40:off + 44] = rgba
    return flyt.rebuild(lyt, ps)


# ---- "Online: 0" in grey (v236) ----------------------------------------------------------------
# The nav sub text has three colour slots: online, online selected, nobody online (slot 2, palette
# 12 grey; BtnNav_Root_SubText frame 2 switches C_Id to it). A bound palette colour is multiplied by
# the material white, so with the material green (count_digits / material_white) slot 2 drew a dark
# green. The successor shows FgSub (176 dark / 106 light): slot 2 -> palette 74 (191 / 112) and the
# SubText animation steps the material white to ZERO_WHITE at frame 2 (green before).
ZERO_ID, ZERO_WHITE = 74, 255          # palette 74 = successor FgSub (color_table, v242/v243)


def zero_override(lyt, part, old=12):
    """The part instance's nobody-online slot (palette `old`) -> ZERO_ID."""
    ps = flyt.parts(lyt)
    p = flyt.pane(ps, part, ('prt1',))
    assert usd.remap_in_parts(p, lambda vals: tuple(ZERO_ID if x == old else x for x in vals)) == 1
    return flyt.rebuild(lyt, ps)


def zero_anim(anim, material='T_Sub', rgba=ONLINE_GREEN):
    """SubText animation: material white = rgba until frame 2, ZERO_WHITE grey at frame 2."""
    pai, table, ents = flan.entries(anim)
    assert flan.frame_count(anim) == 2
    curves = [flan.hermite_curve(4 + c, [(0.0, float(rgba[c]), 0.0), (2.0, float(rgba[c]), 0.0),
                                         (2.0, float(ZERO_WHITE), 0.0)]) for c in range(3)]
    e = bytearray(flan.entry(material, [flan.tag(b'FLMC', curves)]))
    e[29] = 1                                                  # material entry
    return flan.with_entries(anim, pai, table, ents + [bytes(e)])

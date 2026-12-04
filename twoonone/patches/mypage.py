"""MyPage friend cards and avatars in the successor's style.

Friend card (FrdBtnList, 170 x 240): the rectangular avatar becomes a 140 circle near the top with
21 px top padding, matching the space under the status text. The name / status block moves up
under it, and the name backdrop plates (which would cover the avatar's lower edge) are hidden.
The row pitch (250) is fixed by code, so the card keeps its height and is filled instead.

Avatars elsewhere (MypUserIcon friend detail, MypBtnUserIcon own profile) and their cursors are
rounded to circles.

Online dot: a copy of the system's own L_OnlineLamp part, enlarged, on the avatar's lower right.
On a friend card it sits on a card-coloured ring and both are shown by FrdBtnList_Online
frame >= 1 (0 = offline). On the own profile (MypBtnPresence) it lives inside N_Online, which is
visible exactly when you are online.

Favourite star: the plain blue star in the card's top-left corner, without the tag plate.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

CIRCLE = 1000.0                    # radius larger than half the pane = circle
AVATAR = 140.0


def _round(ents):
    return usd.setkey(ents, 'S_RoundRadius', usd.FLOAT, [CIRCLE])


def _move(lyt, spec):
    """spec {pane: dict(y=, size=(w, h), hide=True)}; every pane must exist."""
    parts = flyt.parts(lyt)
    seen = set()
    for t, p in parts:
        name = flyt.pane_name(p)
        if t not in ('pan1', 'pic1', 'txt1', 'prt1') or name not in spec:
            continue
        s = spec[name]
        seen.add(name)
        if 'y' in s:
            x, _, z = flyt.translate(p)
            flyt.set_translate(p, x, s['y'], z)
        if 'size' in s:
            flyt.set_size(p, *s['size'])
        if s.get('hide'):
            p[0] &= ~1
            p[2] = 0
    assert seen == set(spec), set(spec) - seen
    return flyt.rebuild(lyt, parts)


# ---- friend card ------------------------------------------------------------------------------

def friend_card(lyt):
    """Round avatar, text block moved up, name plates hidden (first pass, 124 avatar)."""
    a = 124.0
    out = _move(lyt, {
        'P_Image': dict(y=2.0, size=(a, a)),
        'P_RecoUser': dict(y=2.0, size=(a, a)),
        'P_NoImage': dict(y=5.0, size=(a, a)),
        'L_Loading': dict(y=2.0),
        'N_Text': dict(y=-52.0),
        'P_BgText': dict(hide=True), 'P_NameSeam': dict(hide=True)})
    return usd.edit_layout(out, {'P_Image': _round, 'P_RecoUser': _round, 'P_NoImage': _round})


def friend_card_fill(lyt):
    """Avatar 140 (side padding 15), centre +29 so its top is 21 under the card top; name -62,
    status -91 (text bottom 21 above the card bottom)."""
    return _move(lyt, {
        'P_Image': dict(y=-9.0, size=(AVATAR, AVATAR)),
        'P_RecoUser': dict(y=-9.0, size=(AVATAR, AVATAR)),
        'P_NoImage': dict(y=-6.0, size=(AVATAR, AVATAR)),
        'L_Loading': dict(y=-9.0),
        'N_Text': dict(y=-72.0)})


def user_icon(lyt):
    return usd.edit_layout(lyt, {n: _round for n in ('P_CardBase', 'P_Image', 'P_NoImage')})


def profile_icon(lyt):
    return usd.edit_layout(lyt, {n: _round for n in (
        'P_BtnShdw', 'P_BtnImageBaseInv', 'P_Image', 'P_BtnDecideKey', 'P_BtnTouch',
        'N_BtnFocusKey', 'P_InnerCursor')})


# ---- online dot -------------------------------------------------------------------------------

LAMP = 16.0                        # L_OnlineLamp's own size
DOT, RING = 24.0, 32.0
DOT_X, DOT_Y = 49.0, -9.0 - 49.0   # P_Image centre (0, -9), 45 degrees, radius 70 -> 49
PROFILE_DOT = 30.0


def _index(parts, tag, name):
    return next(i for i, (t, p) in enumerate(parts) if t == tag and flyt.pane_name(p) == name)


def _copy(parts, i):
    """A pane section and its usd1 (if any), copied."""
    out = [(parts[i][0], bytearray(parts[i][1]))]
    if parts[i + 1][0] == 'usd1':
        out.append(('usd1', bytearray(parts[i + 1][1])))
    return out


def _lamp(parts, name, x, y, d, visible):
    q = _copy(parts, _index(parts, 'prt1', 'L_OnlineLamp'))
    p = q[0][1]
    flyt.set_name(p, name)
    flyt.set_translate(p, x, y, 0)
    flyt.set_size(p, d, d)
    pack_into('<2f', p, 0x50, d / LAMP, d / LAMP)          # part magnify
    if visible:
        p[0] |= 1
        p[2] = 255
    else:
        p[0] &= ~1
    return q


def friend_dot(lyt):
    parts = flyt.parts(lyt)
    ring = _copy(parts, _index(parts, 'pic1', 'P_BtnCardBase'))
    p = ring[0][1]
    flyt.set_name(p, 'P_OnlineRing')
    p[0] &= ~1
    flyt.set_translate(p, DOT_X, DOT_Y, 0)
    flyt.set_size(p, RING, RING)
    dot = _lamp(parts, 'L_OnlineDot', DOT_X, DOT_Y, DOT, False)
    i = _index(parts, 'pic1', 'P_RecoUser')
    i += 2 if parts[i + 1][0] == 'usd1' else 1
    parts[i:i] = ring + dot
    flyt.group_add(parts, 'G_Online', ['P_OnlineRing', 'L_OnlineDot'])

    def ring_usd(ents):
        ents = _round(ents)
        for k in ('S_DropShadowVolume', 'S_DropShadowSize', 'S_DropShadowDistance'):
            ents = usd.setkey(ents, k, usd.FLOAT, [0.0])
        return ents
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_OnlineRing': ring_usd})


def friend_dot_anim(anim):
    """FrdBtnList_Online: ring and dot visible from frame 1."""
    pai, table, ents = flan.entries(anim)
    ents = ents + [flan.flvi(n, [(0, 0), (1, 1)]) for n in ('P_OnlineRing', 'L_OnlineDot')]
    return flan.with_entries(anim, pai, table, ents)


def own_dot(presence):
    """MypBtnPresence: dot over the bottom right of the parent's 222-across avatar.
    Avatar centre (-250, -110) in MypMyStatus; the presence part sits at (125, -129) and its
    N_Online at (-113, -16) inside it."""
    ax, ay, r = -250.0, -110.0, 111.0 * 0.70
    ox, oy = 125.0 - 113.0, -129.0 - 16.0
    parts = flyt.parts(presence)
    dot = _lamp(parts, 'L_AvatarDot', ax + r - ox, ay - r - oy, PROFILE_DOT, True)
    i = _index(parts, 'pan1', 'N_Online')
    assert parts[i + 1][0] == 'pas1'
    parts[i + 2:i + 2] = dot
    return flyt.rebuild(presence, parts)


# ---- favourite star ---------------------------------------------------------------------------

STAR = 20.0
STAR_RGB = (50, 95, 240)
# P_Tag at (-53, 50) in N_Image (+38) -> (-53, 88); card corner (-85, 120); star centre 22.6 / 24.4 in
STAR_POS = (-85.0 + 22.6 + 53.0, 120.0 - 24.4 - 88.0)


def fav_star(lyt):
    parts = flyt.parts(lyt)
    tag = flyt.pane(parts, 'P_Tag', ('pic1',))
    for v in range(4):
        tag[flyt.VERTEX_COLORS + 4 * v + 3] = 0            # plate transparent, children keep alpha
    star = flyt.pane(parts, 'P_Pict', ('pic1',))
    flyt.set_translate(star, *STAR_POS, 0)
    flyt.set_size(star, STAR, STAR)
    mi = unpack_from('<H', star, flyt.MATERIAL)[0]
    users = [flyt.pane_name(p) for t, p in parts if t == 'pic1' and unpack_from('<H', p, flyt.MATERIAL)[0] == mi]
    assert users == ['P_Pict'], users
    name, o = flyt.materials(parts)[mi]
    m = next(p for t, p in parts if t == 'mat1')
    assert name == 'P_Pict' and bytes(m[o + 40:o + 44]) == b'\xff\xff\xff\xff'
    m[o + 40:o + 44] = bytes(STAR_RGB + (255,))                # material white = star colour
    return flyt.rebuild(lyt, parts)


# ---- base card (the first rounded-card version; friend_card / friend_card_fill build on it) ---

CARD_RADIUS, CURSOR_RADIUS = 12.0, 14.0
AVATAR_PANES = {'P_Image': -9.0, 'P_NoImage': -6.0, 'P_RecoUser': -9.0}   # y; all 170 x 182


def card_base(lyt):
    """FrdBtnList: rounded card (12, inner cursor 14), the avatar panes 182 tall over the card
    top, a square seam strip under the rounded name plate (P_NameSeam)."""
    parts = flyt.parts(lyt)
    for name, y in AVATAR_PANES.items():
        p = flyt.pane(parts, name, ('pic1',))
        x, _, z = flyt.translate(p)
        flyt.set_translate(p, x, y, z)
        flyt.set_size(p, 170.0, 182.0)
    j = flyt.find(parts, 'pic1', 'P_BgText')
    seam = bytearray(parts[j][1])
    seam[:4] = bytes.fromhex('0104ff05')
    flyt.set_name(seam, 'P_NameSeam')
    flyt.set_translate(seam, 0.0, 30.0, 0.0)
    flyt.set_size(seam, 170.0, 12.0)
    assert parts[j + 1][0] == 'usd1'
    parts[j + 2:j + 2] = [('pic1', seam), ('usd1', bytearray(parts[j + 1][1]))]
    edits = {n: _round_r(CARD_RADIUS) for n in ('P_BtnCardBase', 'P_BtnCardBaseInv', 'P_Image', 'P_NoImage',
                                                  'P_RecoUser', 'P_BgText', 'P_BgAll', 'P_BtnDecideKey', 'P_BtnTouch')}
    edits['P_InnerCursor'] = _round_r(CURSOR_RADIUS)
    edits['P_NameSeam'] = _round_r(0.0)
    return usd.edit_layout(flyt.rebuild(lyt, parts), edits, paired=True)


def _round_r(r):
    return usd.round_radius(r)


# ---- "played with" cards (v228) -----------------------------------------------------------------
# The played-with list reuses FrdBtnList; FrdBtnList_SubInfo frame 2 shows N_Reco (date) and the
# game title. Successor look: the date in a band across the card's bottom (bottom corners follow
# the card, radius 12), above it the name and game title, the avatar smaller and higher. The code
# also plays FrdBtnList_Online there, so the online dot is wrapped in N_OnlineWrap, hidden by
# SubInfo frame 2. Positions are relative to the card centre (card 170 x 240).
RECO_BAND_H = 34.0
RECO_TEXT_DY = 24.0                       # N_Text -72 -> -48 in the played-with state
RECO_IMAGE = (55.0, 124.0 / 140.0)        # N_Image y, scale
RECO_BAND_PAL, RECO_TEXT_PAL = 74, 20     # light grey / dark grey band, dark / white text


def _usd_after(parts, i):
    return parts[i + 1] if i + 1 < len(parts) and parts[i + 1][0] == 'usd1' else None


def reco_card(lyt):
    parts = flyt.parts(lyt)
    # online dot wrapper
    i = flyt.find(parts, 'pic1', 'P_OnlineRing')
    j = flyt.find(parts, 'pic1', 'L_OnlineDot')
    end = j + 1 + (1 if _usd_after(parts, j) else 0)
    wrap = bytearray(flyt.pane(parts, 'N_Loading', ('pan1',)))
    flyt.set_name(wrap, 'N_OnlineWrap')
    flyt.set_translate(wrap, 0.0, 0.0)
    wrap[0] |= 1
    wrap[2] = 255                           # (N_Loading itself starts at alpha 0)
    parts[end:end] = [('pae1', bytearray())]
    parts[i:i] = [('pan1', wrap), ('pas1', bytearray())]
    # date band: two shapes cloned from the card background P_BgAll
    nt_y = flyt.translate(flyt.pane(parts, 'N_Text', ('pan1',)))[1] + RECO_TEXT_DY
    base = nt_y + flyt.translate(flyt.pane(parts, 'N_SubInfo', ('pan1',)))[1] + \
        flyt.translate(flyt.pane(parts, 'N_Reco', ('pan1',)))[1]
    card_h = flyt.size(flyt.pane(parts, 'P_BgAll', ('pic1',)))[1]
    card_w = flyt.size(flyt.pane(parts, 'P_BgAll', ('pic1',)))[0]
    band_y = -card_h / 2 + RECO_BAND_H / 2 - base
    radius = usd.get(usd.parse(_usd_after(parts, flyt.find(parts, 'pic1', 'P_BgAll'))[1]), 'S_RoundRadius')[0]
    k = flyt.find(parts, 'pic1', 'P_BgAll')
    src, src_u = parts[k][1], usd.parse(_usd_after(parts, k)[1])
    new = []
    for name, h, y, r in (('P_DateBand', RECO_BAND_H, band_y, radius),
                          ('P_DateBandTop', radius, band_y + RECO_BAND_H / 2 - radius / 2, 0.0)):
        p = bytearray(src)
        flyt.set_name(p, name)
        p[2] = 255                          # (P_BgAll itself starts at alpha 0)
        flyt.set_size(p, card_w, h)
        flyt.set_translate(p, 0.0, y)
        u = [list(e) for e in src_u]
        u = usd.setkey(usd.setkey(u, 'C_W', usd.INT, [RECO_BAND_PAL, 0, 0, 0]), 'S_RoundRadius', usd.FLOAT, [r])
        new += [('pic1', p), ('usd1', bytearray(usd.build(u)))]
    # P_BgAll's material samples an alpha-0 texture (clear fill): the band takes the opaque
    # shape material of the online dot (online_dot.SHAPE_MAT)
    mi = [n for n, _ in flyt.materials(parts)].index('P_OnlineShape')
    for _t, p in new[0::2]:
        pack_into('<H', p, flyt.MATERIAL, mi)
    flyt.pane(parts, 'P_DateBg', ('pic1',))[0] &= ~1
    t = flyt.find(parts, 'txt1', 'T_DateTime')
    parts[t:t] = new
    tp = flyt.pane(parts, 'T_DateTime', ('txt1',))
    flyt.set_translate(tp, flyt.translate(tp)[0], band_y)
    # FrdBtnList_SubInfo is bound to G_SubInfo only: its new curves need their panes there
    flyt.group_add(parts, 'G_SubInfo', ['N_OnlineWrap', 'N_Text', 'N_Image'])
    out = flyt.rebuild(lyt, parts)
    return usd.edit_layout(out, {'T_DateTime': usd.bind([RECO_TEXT_PAL])})


def reco_anim(anim, lyt):
    """FrdBtnList_SubInfo: frame 2 (played with) hides the online dot, moves N_Text up and the
    avatar (N_Image) up and smaller."""
    parts = flyt.parts(lyt)
    nt = flyt.translate(flyt.pane(parts, 'N_Text', ('pan1',)))[1]
    ni = flyt.translate(flyt.pane(parts, 'N_Image', ('pan1',)))[1]
    iy, s = RECO_IMAGE

    def step(a, b):
        return [(0.0, a, 0.0), (1.0, a, 0.0), (2.0, b, 0.0)]
    pai, table, ents = flan.entries(anim)
    ents = ents + [flan.flvi('N_OnlineWrap', [(0.0, 1), (2.0, 0)]),
                   flan.flpa('N_Text', [(flan.TY, step(nt, nt + RECO_TEXT_DY))]),
                   flan.flpa('N_Image', [(flan.TY, step(ni, iy)), (flan.SX, step(1.0, s)), (flan.SY, step(1.0, s))])]
    return flan.with_entries(anim, pai, table, ents)

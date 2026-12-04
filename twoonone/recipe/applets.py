"""System applets: My Page, System Settings, user select, controllers, data management."""


from ..formats import bntx, flan, flyt, usd
from ..patches import accent, flat_nav, header_icons, online_dot, round_follow, toggle
from .. import config
from .common import CONTROLLER, DATA_ERASE, FLASH_ALPHA, FLAT_SCALE, HOME, MINISET, MYPAGE, PSL, SET, THEME_ARCHIVES, _remap_bindings



def _full_launcher_size(f, d_mul):
    from struct import pack_into as PK, unpack_from as U
    L = 'blyt/RdtBtnFullLauncher.bflyt'
    matrix = 60.0                                   # 4 squares 28 at +-16 -> 60 wide
    D = d_mul * matrix
    K = D / (160 * 0.65)
    parts = [(t, bytearray(b)) for t, b in flyt.sections(f[L])]

    def pane(n):
        return parts[flyt.find(parts, 'pic1' if n.startswith('P_') else 'bnd1' if n.startswith('B_') else 'pan1', n)][1]
    p = pane('P_PictBase')
    assert U('<2f', p, 60) == (0.6499999761581421,) * 2
    PK('<2f', p, 60, D / 160, D / 160)
    for n in ('P_BtnDecideKey', 'P_BtnTouch', 'P_Effect', 'N_BtnFocusKey', 'B_Hit'):
        q = pane(n)
        w, h = U('<2f', q, 68)
        PK('<2f', q, 68, w * K, h * K)
    t = pane('N_Tip')
    x, y, zz = U('<3f', t, 36)
    PK('<3f', t, 36, x, y + (D - 104) / 2, zz)
    f[L] = flyt.rebuild(f[L], parts)


def applets_from_stock(A, ctx):
    """(v130-138) MyPage / user-select applets themed from stock, All Software circle, HUD clock and battery."""
    from struct import pack_into as PK, unpack_from as U
    from ..patches import hud
    # v130
    for tid, names in (('0100000000001013', ('common', 'Set')), ('0100000000001007', ('common', 'Pin'))):
        for nm in names:
            rel = '%s/romfs/lyt/%s.szs' % (tid, nm)
            f = ctx.stock(rel)
            for k, v in list(f.items()):
                if k.endswith('.bflyt'):
                    f[k] = _remap_bindings(v)
            A[rel] = f
    # v131: All Software button is a circle (stock radius), base palette 6
    f = A[HOME]
    L = 'blyt/RdtBtnFullLauncher.bflyt'

    def circle(ents):
        return usd.setkey(ents, 'S_RoundRadius', 2, [100.0])

    def base(ents):
        circle(ents)
        for k in ('C_W', 'C_B'):
            cur = next((e for e in ents if e[0] == k), None)
            usd.setkey(ents, k, 1, [6] + (cur[2][1:] if cur else [0, 0, 0]))
        return ents
    v = usd.edit_layout(f[L], {'P_PictBase': base, 'P_BtnDecideKey': circle, 'P_BtnTouch': circle,
                             'P_Effect': circle, 'N_BtnFocusKey': circle})
    v = bytearray(v)
    p, _ = accent.panes(bytes(v))
    PK('<16B', v, p['P_PictBase']['start'] + 76, *[255] * 16)
    f[L] = bytes(v)
    # (v133 All Software background work is gone: v179 rebuilds that background from stock)
    # v135 (v134 discarded): circle 2.5x the 60 px matrix
    _full_launcher_size(A[HOME], 2.5)
    # v136: stock balloon and tip position
    f = A[HOME]
    parts = [(t, bytearray(b)) for t, b in flyt.sections(f[L])]
    parts[flyt.find(parts, 'prt1', 'L_Balloon')][1][0] |= 1
    t = parts[flyt.find(parts, 'pan1', 'N_Tip')][1]
    x, y, zz = U('<3f', t, 36)
    PK('<3f', t, 36, x, 117.0, zz)
    f[L] = flyt.rebuild(f[L], parts)
    if not config.has_ns2():                   # the digit spacing below is made for the successor digits
        return
    # v137: HUD clock digits
    rm_bntx = A[HOME]['timg/__Combined.bntx']
    for rel, num in ((HOME, None), (MINISET, rm_bntx)):
        f = A[rel]
        files = dict(f)
        f['blyt/HudTime.bflyt'] = hud.clock_layout(files['blyt/HudTime.bflyt'])
        f['timg/__Combined.bntx'] = bntx.repack(files['timg/__Combined.bntx'], hud.clock_textures(num))
    # v138: battery digits
    for rel in (HOME, MINISET):
        A[rel]['blyt/HudBatteryNum.bflyt'] = hud.battery_digits(A[rel]['blyt/HudBatteryNum.bflyt'])


def friend_cards(A, ctx):
    """(v140-145) Friend cards: round avatar, card 240 (v141 discarded), online dot, favourite star."""
    from ..patches import mypage as M
    f = A[MYPAGE]
    files = dict(f)
    f['blyt/FrdBtnList.bflyt'] = M.friend_card(files['blyt/FrdBtnList.bflyt'])
    f['blyt/MypUserIcon.bflyt'] = M.user_icon(files['blyt/MypUserIcon.bflyt'])
    f['blyt/MypBtnUserIcon.bflyt'] = M.profile_icon(files['blyt/MypBtnUserIcon.bflyt'])
    f['blyt/FrdBtnList.bflyt'] = M.friend_card_fill(f['blyt/FrdBtnList.bflyt'])
    files = dict(f)
    f['blyt/FrdBtnList.bflyt'] = M.fav_star(M.friend_dot(files['blyt/FrdBtnList.bflyt']))
    f['anim/FrdBtnList_Online.bflan'] = M.friend_dot_anim(files['anim/FrdBtnList_Online.bflan'])
    f['blyt/MypBtnPresence.bflyt'] = M.own_dot(files['blyt/MypBtnPresence.bflyt'])


def online_dots_round(A, ctx):
    """(v167-168) Friend-card and own online dots as plain round shapes."""
    from struct import pack_into as P, unpack_from as U
    green, dot_d = tuple(online_dot.ONLINE_GREEN[:3]), 24.0
    f = A[MYPAGE]
    parts = [(t, bytearray(p)) for t, p in flyt.sections(f['blyt/FrdBtnList.bflyt'])]
    i = next(i for i, (t, p) in enumerate(parts) if t == 'pic1' and flyt.c_string(p, 4) == 'P_OnlineRing')
    ring = parts[i][1]
    parts[i + 1] = ('usd1', toggle.shape_usd(31, 1000.0))
    j = next(j for j, (t, p) in enumerate(parts) if t == 'prt1' and flyt.c_string(p, 4) == 'L_OnlineDot')
    k = j + 1
    while parts[k][0] == 'usd1':
        k += 1
    dot = bytearray(ring)
    dot[4:28] = b'L_OnlineDot'.ljust(24, b'\0')
    P('<2f', dot, 68, dot_d, dot_d)
    P('<16B', dot, 76, *(list(green) + [255]) * 4)
    parts[j:k] = [('pic1', dot), ('usd1', toggle.shape_usd(0, 1000.0))]
    f['blyt/FrdBtnList.bflyt'] = flyt.rebuild(f['blyt/FrdBtnList.bflyt'], parts)
    # v168
    parts = [(t, bytearray(p)) for t, p in flyt.sections(f['blyt/MypBtnPresence.bflyt'])]
    tmpl = next(p for t, p in parts if t == 'pic1' and flyt.c_string(p, 4) == 'P_BtnTouch')
    j = next(j for j, (t, p) in enumerate(parts) if t == 'prt1' and flyt.c_string(p, 4) == 'L_AvatarDot')
    x, y, _ = U('<3f', parts[j][1], 36)
    k = j + 1
    while parts[k][0] == 'usd1':
        k += 1
    dot = toggle.shape(tmpl, 'L_AvatarDot', x, 30.0, 30.0, green)
    P('<3f', dot, 36, x, y, 0)
    dot[3] = 0
    parts[j:k] = [('pic1', dot), ('usd1', toggle.shape_usd(0, 1000.0))]
    f['blyt/MypBtnPresence.bflyt'] = flyt.rebuild(f['blyt/MypBtnPresence.bflyt'], parts)


def controller_charging_bolts(A, ctx):
    """(v170) Controller applet: charging bolts like the HUD."""
    from ..patches import controller_battery as B
    f = A[CONTROLLER]
    files = dict(f)
    f['blyt/BatteryConsole.bflyt'] = B.console_bolt(files['blyt/BatteryConsole.bflyt'])
    g = toggle.check_groups(files['anim/BatteryCtrl_State.bflan'])
    f['blyt/BatteryCtrl.bflyt'] = B.ctrl_bolt(files['blyt/BatteryCtrl.bflyt'], g)
    f['anim/BatteryCtrl_State.bflan'] = B.ctrl_state_anim(files['anim/BatteryCtrl_State.bflan'])


def friend_list_online_dot(A, ctx):
    """(v181)"""
    f = A[MYPAGE]
    L = 'blyt/FrdBtnList.bflyt'
    f[L] = online_dot.opaque_material(f[L], ['P_OnlineRing', 'L_OnlineDot'])
    f[L] = online_dot.hide(f[L], ['L_OnlineLamp'])
    f[L] = online_dot.centre_text(f[L], 'T_SubInfo', 160.0)
    f['anim/FrdBtnList_OnOffSize.bflan'], _ = online_dot.no_lamp_sizes(f['anim/FrdBtnList_OnOffSize.bflan'])
    P = 'blyt/MypBtnPresence.bflyt'
    f[P] = online_dot.hide(f[P], ['L_OnlineLamp'])
    f[P] = online_dot.move_text(f[P], 'T_Online', -24.0)


def no_avatar_pencil(A, ctx):
    """(v194)"""
    f = A[MYPAGE]
    L = 'blyt/MypBtnUserIcon.bflyt'
    ps = flyt.parts(f[L])
    p = flyt.pane(ps, 'N_IcoPencil', ('pan1',))
    p[0] &= ~1                 # invisible
    p[2] = 0                   # and alpha 0, in case the program shows it
    f[L] = flyt.rebuild(f[L], ps)


def settings_user_card(A, ctx):
    """(v200-201)"""
    f = A[SET]
    av, av_y, name_y = 140.0, 110 - 12 - 70.0, -74.0
    for L in ('blyt/SetBtnCardPlayer.bflyt', 'blyt/SetBtnCardPlayerOrder.bflyt'):
        ps = flyt.parts(f[L])
        img = flyt.pane(ps, 'P_PlayerImage', ('pic1',))
        img[1] = 0
        flyt.set_translate(img, 0.0, av_y)
        flyt.set_size(img, av, av)
        bg = flyt.pane(ps, 'P_BgName', ('pic1',))          # name plate, parent of T_PlayerName
        bg[1] = 0
        flyt.set_translate(bg, 0.0, name_y)
        seam = flyt.pane(ps, 'P_NameSeam', ('pic1',))
        seam[1] = 0
        flyt.set_translate(seam, 0.0, name_y + 19)
        flyt.set_translate(flyt.pane(ps, 'T_PlayerName', ('txt1',)), 0.0, 0.0)
        for t, p in ps:
            if t == 'pic1' and flyt.pane_name(p).startswith('P_AvTop'):   # strips faking rounded corners
                p[0] &= ~1
                p[2] = 0
        f[L] = flyt.rebuild(f[L], ps)
        f[L] = usd.edit_layout(f[L], {'P_PlayerImage': usd.round_radius(av / 2)})
        ps = flyt.parts(f[L])                               # v201: plate and seam transparent
        for n in ('P_BgName', 'P_NameSeam'):
            p = flyt.pane(ps, n, ('pic1',))
            for c in range(4):
                p[flyt.VERTEX_COLORS + 4 * c + 3] = 0
        f[L] = flyt.rebuild(f[L], ps)


HEADER_ICONS = {'0100000000001000/romfs/lyt/Set.szs': ('IcoSet_64^t', 'Set'),
                '0100000000001004/romfs/lyt/DataErase.szs': ('IcoSet_64^t', 'Set'),
                '0100000000001003/romfs/lyt/Controller.szs': ('IcoCtrl_64^t', 'Ctrl'),
                '010000000000100D/romfs/lyt/PhotoViewer.szs': ('IcoAlbm_64^t', 'Album')}


HEADER_SPAN = {'Set': 48.0, 'Ctrl': 49.0, 'Album': 52.0}      # icon size in the 64 px header cell


def flat_nav_columns(A, ctx):
    """(v206)"""
    for rel in sorted(A):
        A[rel], _ = flat_nav.apply(A[rel])
    # v204: stock T_SubInfo geometry (the program places the game-title scroller from it)
    f = A[MYPAGE]
    L = 'blyt/FrdBtnList.bflyt'
    ps = flyt.parts(f[L])
    p = flyt.pane(ps, 'T_SubInfo')
    p[1] = 0x01
    p[0x54] = 1
    p[0x55] = 1
    flyt.set_translate(p, -57.0, 1.0, 0.0)
    flyt.set_size(p, 136.0, 24.0)
    flyt.set_translate(flyt.pane(ps, 'N_SubInfoIcon'), 0.0, -2.0, 0.0)
    f[L] = flyt.rebuild(f[L], ps)
    # v205: own user card body like the friend card (material black alpha 0x50), kept when focused
    f = A[SET]
    for L in ('blyt/SetBtnCardPlayer.bflyt', 'blyt/SetBtnCardPlayerOrder.bflyt'):
        ps = flyt.parts(f[L])
        m = next(q for t, q in ps if t == 'mat1')
        off = dict(flyt.materials(ps))['P_BtnCardBase']
        if m[off + 39] == 0:
            m[off + 39] = 0x50
            f[L] = flyt.rebuild(f[L], ps)
        stem = L[5:-6]
        for a in ('anim/%s_FocusKey.bflan' % stem, 'anim/%s_UnFocusKey.bflan' % stem):
            if a in f:
                f[a] = flan.drop(f[a], 'P_BtnCardBase')
    for rel, (tex, icon) in (HEADER_ICONS.items() if config.has_ns2() else ()):     # successor icons
        f = A[rel]
        bk = next(k for k in f if k.endswith('.bntx'))
        alpha = header_icons.render(ctx.input_path('ns2-nav/png/Icon80%s_A.png' % icon), HEADER_SPAN[icon])
        f[bk] = header_icons.replace(f[bk], tex, alpha)


def user_select_header_and_launcher_flash(A, ctx):
    """(v211) User select header without its line; All Software press flash without the scale-up."""
    f = A[PSL]
    k = 'blyt/DBtmHeaderNml.bflyt'
    parts = [(t, bytearray(p)) for t, p in flyt.sections(f[k])]
    for t, p in parts:
        if t == 'pic1' and flyt.c_string(p, 4) == 'P_Line':
            p[0] &= ~1
    f[k] = flyt.rebuild(f[k], parts)
    h = A[HOME]
    a = 'anim/RdtBtnFullLauncher_Effect.bflan'
    pai, table, ents = flan.entries(h[a])
    out = []
    for e in ents:
        if e[29] == 0 and flan.entry_name(e) == 'P_Effect':
            e = flan.entry('P_Effect', [
                flan.tag(b'FLPA', [flan.hermite_curve(flan.SX, FLAT_SCALE), flan.hermite_curve(flan.SY, FLAT_SCALE)]),
                flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, FLASH_ALPHA)])])
        out.append(e)
    h[a] = round_follow.scale_to_size(h['blyt/RdtBtnFullLauncher.bflyt'],
                                      flan.with_entries(h[a], pai, table, out), 'P_Effect')


def meter_track_ends(A, ctx):
    """(v224) Capacity meter track ends anti-aliased (one shape mask instead of the 1 px strips;
    patches.settings)."""
    from ..patches import settings
    for rel in (SET, DATA_ERASE):
        A[rel]['blyt/MeterDataMngSide.bflyt'] = settings.ns2_meter_ends(A[rel]['blyt/MeterDataMngSide.bflyt'])


def settings_footer_line(A, ctx):
    """(v227) Footer divider on the System Settings only, drawn by their header (patches.settings
    header_footer_line); HOME keeps no divider."""
    from ..patches import settings
    f = A[SET]
    f['blyt/TextH1Ex.bflyt'] = settings.header_footer_line(f['blyt/TextH1Ex.bflyt'])


def played_with_cards(A, ctx):
    """(v228) Played-with cards in the successor style (date band across the card bottom, avatar smaller)
    and no online dot there (patches.mypage reco_card / reco_anim)."""
    from ..patches import mypage
    f = A[MYPAGE]
    lyt = f['blyt/FrdBtnList.bflyt']
    f['anim/FrdBtnList_SubInfo.bflan'] = mypage.reco_anim(f['anim/FrdBtnList_SubInfo.bflan'], lyt)
    f['blyt/FrdBtnList.bflyt'] = mypage.reco_card(lyt)


def switch_proportions(A, ctx):
    """(v232) Switches in the successor's proportions: track 70 x 36, knob 34 with a drop shadow, no
    outline disc, off track in the successor's invalid grey (patches.toggle ns2_*). The long-press
    menu's textured switch gets the same geometry (no shadow: old shaders)."""
    for rel in THEME_ARCHIVES:
        f = A[rel]
        L, An = 'blyt/BtnListCheckText.bflyt', 'anim/BtnListCheckText_Check.bflan'
        if L not in f or An not in f:
            continue
        f[L], cx = toggle.ns2_layout(f[L])
        f[An] = toggle.ns2_anim(f[An], cx)
    f = A[MINISET]
    f['timg/__Combined.bntx'] = toggle.ns2_overlay_texture(f['timg/__Combined.bntx'])
    f['blyt/MinBtnCheck.bflyt'], cx = toggle.ns2_layout(f['blyt/MinBtnCheck.bflyt'], textured=True)
    f['anim/MinBtnCheck_Check.bflan'] = toggle.ns2_anim(f['anim/MinBtnCheck_Check.bflan'], cx)


def settings_logos(A, ctx):
    """(v252) Settings Mii / amiibo logos without their white background, like the successor's: the Mii
    logo keeps its colours, the amiibo letters follow the main text colour (black / white) with
    the coloured marks unchanged (patches.logos). Every Set archive that has them."""
    from ..patches import logos
    n = 0
    for rel, f in A.items():
        b = f.get('timg/__Combined.bntx')
        if b is None:
            continue
        names = {t['name'] for t in bntx.textures(b)}
        if logos.MII in names and 'blyt/SetCntMii.bflyt' in f:
            b = logos.mii(b)
            n += 1
        if logos.AMIIBO in names and 'blyt/SetCntAmiibo.bflyt' in f:
            b = logos.amiibo(b)
            f['blyt/SetCntAmiibo.bflyt'] = logos.amiibo_layout(f['blyt/SetCntAmiibo.bflyt'])
            n += 1
        f['timg/__Combined.bntx'] = b
    assert n >= 2, n

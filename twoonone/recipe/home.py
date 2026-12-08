"""HOME menu: nav bar (icons, rings, press animations, names), All Software button, game title."""
import logging
from struct import pack, pack_into, unpack_from

import numpy as np

from ..formats import bntx, flan, flyt, texcodec, usd
from ..patches import (accent, background, nav_effect, nav_mask, new_dot, ns2_icons, ring_glow, round_follow, slim,
                       toggle)
from .common import CONTROLLER, ENTRANCE, FLASH_ALPHA, FLAT_SCALE, FLAUNCH, HOME, PSL, RING_TEX, THEME_ARCHIVES, _snaps, needs_ns2

log = logging.getLogger(__name__)


FULL_FOCUS = 191.82691955566406


RING_W = 4.5


@needs_ns2
def nav_decide_animations(A, ctx):
    """(v102-113) NS2 nav button decide animations (gear, news, shop, album, splay, controller, VGC, power)."""
    from ..patches.navanim import (album as alb, common as nav, ctrl as ctl, gear as gear2, news, power as pw, shop,
                                  splay as spl, vgc)
    v99 = dict(A[HOME])
    # (v102's first gear is gone: v104 redoes the button from the v99 state)
    f = A[HOME]
    # v103: news
    files = dict(f)
    f['timg/__Combined.bntx'] = nav.enlarge_texture(files['timg/__Combined.bntx'], news.TEX, news.atlas(), 3)
    f['blyt/RdtBtnNtf.bflyt'] = news.rewrite_layout(files['blyt/RdtBtnNtf.bflyt'])
    f['anim/RdtBtnNtf_Effect.bflan'] = news.rewrite_effect(files['anim/RdtBtnNtf_Effect.bflan'], -4.0)
    # v104: gear as the successor (from the untouched v99 settings button)
    files = dict(f)
    f['timg/__Combined.bntx'] = nav.enlarge_texture(files['timg/__Combined.bntx'], 'RdtIcoSet^s', gear2.atlas(), 2)
    f['blyt/RdtBtnSet.bflyt'] = gear2.rewrite_layout(v99['blyt/RdtBtnSet.bflyt'])
    f['anim/RdtBtnSet_Effect.bflan'] = gear2.rewrite_effect(v99['anim/RdtBtnSet_Effect.bflan'])
    # (v105's news re-encode is gone: v174 replaces the whole news atlas)
    # v106-v111: shop, album, splay, controller, VGC, power
    for mod, bh in ((shop, 3), (alb, 3), (spl, 4), (ctl, 2), (vgc, 3), (pw, 3)):
        files = dict(f)
        users = [k for k, v in files.items() if mod.TEX.encode() in v and not k.endswith('bntx')]
        assert len(users) == 1, users
        lay = users[0]
        anim = 'anim/%s_Effect.bflan' % lay[5:-6]
        f['timg/__Combined.bntx'] = nav.enlarge_texture(files['timg/__Combined.bntx'], mod.TEX, mod.atlas(), bh)
        f[lay] = mod.rewrite_layout(files[lay])
        f[anim] = mod.rewrite_effect(files[anim])


def nav_basics(A, ctx):
    """(v119-129) Native accent bindings, nav icon colours, native lock screen, cursor without glow,
    NS2 switches, assorted fixes, All Software button, launch effect."""
    import re
    from ..patches.lock import native as LN
    from ..patches import full_launcher as FL, launch_effect as LE, nav_icon_colour as NI
    fixed = (30, 160, 255)
    # v119
    for rel in THEME_ARCHIVES:
        f = A[rel]
        files = dict(f)
        arc = rel.split('/')[-1]
        for k, v in files.items():
            if not k.endswith('.bflyt'):
                continue
            if k in accent.SKIP:
                continue
            nv = accent.rebind_baked(accent.remap(v), _accent_stock_panes(arc, k, ctx))
            if accent.NS1_ACCENT in nv:                # baked accent the palette cannot drive
                b = bytearray(nv)
                for m in re.finditer(re.escape(accent.NS1_ACCENT), nv):
                    assert m.start() % 4 == 0
                    b[m.start():m.start() + 3] = bytes(fixed)
                nv = bytes(b)
            f[k] = nv
    # v121
    f = A[HOME]
    for k, v in list(f.items()):
        if k.startswith('blyt/RdtBtn'):
            f[k], _ = NI.convert2(k, v)
    # v122
    f = A[ENTRANCE]
    files = dict(f)
    f['blyt/EntMain.bflyt'] = LN.layout(files['blyt/EntMain.bflyt'])
    # (the v119 lock probe and v122's 4x4 placeholder for the dropped picture are gone: the
    # injected picture never reaches the build and v177 keeps the stock texture)
    # (v125 / v127 cursor glow and shadow: patches.cursor, step `cursors`)
    # v126: switches
    for rel in THEME_ARCHIVES:
        f = A[rel]
        L, An = 'blyt/BtnListCheckText.bflyt', 'anim/BtnListCheckText_Check.bflan'
        if L not in f or An not in f:
            continue
        f[L] = toggle.add(f[L], toggle.check_groups(f[An]))       # (v127 magnify flag included)
        f[An] = toggle.check_anim(f[An])
    # v127

    def bind(cw):
        def fn(ents):
            usd.setkey(ents, 'C_TI', 1, [0])
            usd.setkey(ents, 'C_Id', 1, [0])
            usd.setkey(ents, 'C_B', 1, [cw, 0, 0, 0])
            usd.setkey(ents, 'C_W', 1, [cw, 0, 0, 0])
            return ents
        return fn

    def radius(r):
        return lambda ents: usd.setkey(ents, 'S_RoundRadius', 2, [r])

    for rel in THEME_ARCHIVES:
        f = A[rel]
        files = dict(f)
        M = 'blyt/MeterDataMngSide.bflyt'
        if M in files and b'P_InsetL00' in files[M]:
            names = ['P_Inset%s%02d' % (s, i) for s in 'LR' for i in range(10)]
            f[M] = usd.edit_layout(files[M], {nm: bind(5) for nm in names})
        G = 'blyt/RdtBtnIconGame.bflyt'
        if G in files:
            f[G] = usd.edit_layout(files[G], {'P_InnerCursor': radius(16.0), 'P_BtnDecideKey': radius(12.0),
                                            'P_BtnTouch': radius(12.0), 'P_PresentBack': radius(12.0)})
    # v128
    f = A[HOME]
    files = dict(f)
    f['blyt/RdtBtnFullLauncher.bflyt'] = FL.layout(files['blyt/RdtBtnFullLauncher.bflyt'])
    f['anim/RdtBtnFullLauncher_Effect.bflan'] = FL.effect(files['anim/RdtBtnFullLauncher_Effect.bflan'])
    # v129
    rep, _ = LE.rebuild(f['timg/__Combined.bntx'])
    f['timg/__Combined.bntx'] = bntx.repack(f['timg/__Combined.bntx'], rep)


PHOTO = '010000000000100D/romfs/lyt/PhotoViewer.szs'


# stock layouts the accent pass compares with (as the prototype did: HOME, MyPage and user
# select programs; a layout missing from its own program is looked up in these, in this order)
ACCENT_STOCK = ['0100000000001013/romfs/lyt/MyPage.szs', '0100000000001007/romfs/lyt/Psl.szs'] + [
    '0100000000001000/romfs/lyt/%s.szs' % n for n in ('Entrance', 'Flaunch', 'Notification', 'ResidentMenu', 'Set', 'common')]


ACCENT_FALLBACK = ('common.szs', 'ResidentMenu.szs', 'Set.szs', 'Flaunch.szs', 'Notification.szs', 'Entrance.szs', 'MyPage.szs')


def _accent_stock_panes(arc, name, ctx):
    cache = ctx.__dict__.setdefault('accent_stock', {})
    if not cache:
        for rel in ACCENT_STOCK:
            cache[rel.split('/')[-1]] = {k: v for k, v in ctx.stock(rel).items() if k.endswith('.bflyt')}
    lyt = cache.get(arc, {}).get(name)
    if lyt is None:
        lyt = next((cache[a][name] for a in ACCENT_FALLBACK if a in cache and name in cache[a]), None)
    return set(accent.panes(lyt)[0]) if lyt is not None else set()


def nav_rings_and_applet_fixes(A, ctx):
    """(v152-153) Textured nav rings (HOME from v150), user select fixes, album rounded thumbs,
    controller battery icons like HOME."""
    from ..patches import album, user_select as P
    from ..patches import controller_battery as B
    from ..patches import nav_rings as N
    home_before = dict(A[HOME])

    def rings(files):
        upd = dict(files)
        upd['timg/__Combined.bntx'] = N.texture(files['timg/__Combined.bntx'])
        upd['blyt/RdtBtnStartVgc.bflyt'] = N.start_vgc(files['blyt/RdtBtnStartVgc.bflyt'])
        tm = N.ring_material(files['blyt/RdtBtnStartVgc.bflyt'])
        for n, c in N.BUTTONS.items():
            upd['blyt/%s.bflyt' % n] = N.add_ring(files['blyt/%s.bflyt' % n], c, tm)
        return upd
    # v152
    A[HOME] = rings(_snaps(ctx)['home150'])
    f = A[PSL]
    files = dict(f)
    for n in ('PslSelectSinglePlayer', 'PslSelectSinglePlayerData'):
        k = 'anim/%s_Skip.bflan' % n
        f[k] = P.sheet_anim(files[k])
    f['blyt/PslSelectSinglePlayer.bflyt'] = P.plus_align(files['blyt/PslSelectSinglePlayer.bflyt'])
    A[PHOTO]['blyt/PvrThumb.bflyt'] = album.thumb(A[PHOTO]['blyt/PvrThumb.bflyt'])
    f = A[CONTROLLER]
    files = dict(f)
    f['timg/__Combined.bntx'] = B.textures(files['timg/__Combined.bntx'], home_before['timg/__Combined.bntx'])
    for k in B.LYT_ANIMS:
        f[k] = home_before[k]
    f['blyt/BatteryCtrl.bflyt'] = B.battery_ctrl(files['blyt/BatteryCtrl.bflyt'])
    # v153
    home152 = dict(A[HOME])
    A[HOME] = rings(_snaps(ctx)['home150'])
    f = A[CONTROLLER]
    f['timg/__Combined.bntx'] = B.slim_texture(f['timg/__Combined.bntx'], home152['timg/__Combined.bntx'])


def round_buttons_circles(A, ctx):
    """(v171)"""
    f = A[HOME]
    for b in nav_effect.BUTTONS:
        f['blyt/%s.bflyt' % b], _ = nav_effect.circles(f['blyt/%s.bflyt' % b])
        a = 'anim/%s_Effect.bflan' % b
        if a in f:
            f[a] = nav_effect.effect_peak(f[a])


NEWS_TEX, POW_TEX = 'RdtIcoNews_00_Home^s', 'RdtIcoPwrForm^s'


def _news_atlas():
    """News decide frames with the rolled page as one sheet (v175)."""
    from ..patches.navanim import news
    return news.atlas(news.front_and_back_sheet)


def _pow_atlas():
    """Power decide frames with the ring gap kept open (v174)."""
    from ..patches.navanim import power
    return power.atlas(power.GAP_OPEN)


@needs_ns2
def news_power_atlases(A, ctx):
    """(v174-176)"""
    f = A[HOME]
    b = f['timg/__Combined.bntx']
    rep = {}
    for name, atlas in ((NEWS_TEX, _news_atlas()), (POW_TEX, _pow_atlas())):
        t = bntx.texture(b, name)
        assert (t['w'], t['h'], t['fmt']) == (256, 256, 0x1c01), (name, t)
        bhl = t['layout'] & 7
        rep[name] = (texcodec.bc3_alpha(atlas, 1 << bhl), 256, 256, bhl, None, None)
    f['timg/__Combined.bntx'], _ = slim.bc3_to_bc4(bntx.repack(b, rep))


def _big_ring_atlas(b):
    """RdtStartVgcCircle^s 256x256 -> 512x256: left half unchanged, right half one ring for the
    All Software button (focus FULL_FOCUS)."""
    t = bntx.texture(b, RING_TEX)
    assert (t['w'], t['h'], t['fmt']) == (256, 256, 0x1d01)
    bhl = t['layout'] & 7
    old = bntx.deswizzle(bntx.raw(b, t), 64, 64, 8, 1 << bhl)
    D = FULL_FOCUS + 2 * ring_glow.OUT
    P = D + 2 * ring_glow.PAD
    k, SS = 256 / P, 4
    yy, xx = np.mgrid[0:256 * SS, 0:256 * SS]
    r = np.hypot((xx + .5) / SS - 128, (yy + .5) / SS - 128)
    ring = (((r <= D / 2 * k) & (r >= (D / 2 - RING_W) * k)).astype(np.float32)
            .reshape(256, SS, 256, SS).mean((1, 3)) * 255 + .5).astype(np.uint8)
    right = bntx.deswizzle(texcodec.bc4(ring, 1), 64, 64, 8, 1)
    lin = bytearray(128 * 64 * 8)
    for y in range(64):
        lin[(y * 128) * 8:(y * 128 + 64) * 8] = old[y * 64 * 8:(y + 1) * 64 * 8]
        lin[(y * 128 + 64) * 8:(y * 128 + 128) * 8] = right[y * 64 * 8:(y + 1) * 64 * 8]
    return bntx.repack(b, {RING_TEX: (bntx.swizzle(bytes(lin), 128, 64, 8, 1 << bhl), 512, 256, bhl, None, None)}), P


def _halve_ring_uvs(files, P, inset=1):
    """Every pane using the ring atlas: u / 2 (atlas twice as wide); the All Software ring uses
    the new right half."""
    for name in [n for n in files if n.startswith('blyt/')]:
        ps = flyt.parts(files[name])
        if not any(tg == 'txl1' for tg, _ in ps) or RING_TEX not in flyt.texture_names(ps):
            continue
        ti = flyt.texture_names(ps).index(RING_TEX)
        mats = flyt.materials(ps)
        m = next(q for tg, q in ps if tg == 'mat1')
        changed = False
        for tg, p in ps:
            if tg != 'pic1':
                continue
            o = mats[unpack_from('<H', p, 92)[0]][1]
            if not (m[o + 28] & 3 and unpack_from('<H', m, o + 44)[0] == ti):
                continue
            if name == 'blyt/RdtBtnFullLauncher.bflyt' and flyt.pane_name(p) == 'P_NavRing':
                e, f = inset / 512, inset / 256
                flyt.set_uvs(p, 0.5 + e, f, 1 - e, f, 0.5 + e, 1 - f, 1 - e, 1 - f)
                s = P * (256 - 2 * inset) / 256
                flyt.set_size(p, s, s)
            else:
                uv = list(flyt.uvs(p))
                uv[0::2] = [u / 2 for u in uv[0::2]]
                flyt.set_uvs(p, *uv)
            changed = True
        if changed:
            files[name] = flyt.rebuild(files[name], ps)


def scale_keys(anim, pane, targets, fn):
    """Map the values of FLPA keys of `pane` (curve targets `targets`) through fn."""
    d = bytearray(anim)
    _, _, ents = flan.entries(anim)
    for e in ents:
        if flan.entry_name(e) != pane:
            continue
        at = bytes(d).find(bytes(e))
        for o in unpack_from('<%dI' % e[28], e, 32):
            if e[o:o + 4] != b'FLPA':
                continue
            for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
                bb = o + c
                _, tg, _, nk = unpack_from('<BBHH', e, bb)
                if tg not in targets:
                    continue
                for i in range(nk):
                    pos = at + bb + 12 + 12 * i + 4
                    v = unpack_from('<f', d, pos)[0]
                    nv = fn(v)
                    if nv != v:
                        pack_into('<f', d, pos, nv)
    return bytes(d)


def nav_pill_and_big_rings(A, ctx):
    """(v179)"""
    f, stock = A[HOME], ctx.stock(HOME)
    sps = flyt.parts(stock['blyt/RdtBtnShop.bflyt'])
    eff = flyt.pane(sps, 'P_Effect')
    f['blyt/BgNml.bflyt'] = background.native_bg_with_pill(
        stock['blyt/BgNml.bflyt'], flyt.material_entry(sps, unpack_from('<H', eff, 92)[0]))
    b = background.restore_textures(f['timg/__Combined.bntx'], stock['timg/__Combined.bntx'], ['White1x1A128^s'])
    f['timg/__Combined.bntx'], P = _big_ring_atlas(b)
    _halve_ring_uvs(f, P)
    for a in ('anim/RdtBtnLR_Active.bflan', 'anim/RdtBtnLR_Inactive.bflan'):
        f[a] = scale_keys(f[a], 'P_PictBase', (8, 9), lambda v: 72.0 if abs(v - 80) < 1e-3 else v)
    f['anim/RdtBtnLR_Effect.bflan'] = scale_keys(
        f['anim/RdtBtnLR_Effect.bflan'], 'P_Effect', (6, 7),
        lambda v: {1.28: 1.08, 1.39: 1.1, 1.41: 1.1}.get(round(v, 2), v))
    # All Software page (v177): stock background, stock NavBg_03^d data back
    fl, fls = A[FLAUNCH], ctx.stock(FLAUNCH)
    fl['blyt/BgNml.bflyt'] = background.native_bg(fls['blyt/BgNml.bflyt'])
    fl['timg/__Combined.bntx'] = background.restore_textures(fl['timg/__Combined.bntx'],
                                                             fls['timg/__Combined.bntx'], ['NavBg_03^d'])


HALO_CELLS = [(128, 0, 128, 80.0), (0, 128, 128, 64.0), (256, 0, 256, FULL_FOCUS)]


def round_button_halos(A, ctx):
    """(v183-184)"""
    f = A[HOME]
    cells = [(x, y, s, ring_glow.halo(s, foc)) for x, y, s, foc in HALO_CELLS]
    f['timg/__Combined.bntx'] = ring_glow.replace_cells(f['timg/__Combined.bntx'], RING_TEX, cells)
    for n in sorted(x for x in f if x.startswith('blyt/RdtBtn')):
        if b'P_NavRing' in f[n]:
            f[n] = ring_glow.use_system_cursor(f[n])
    f['timg/__Combined.bntx'] = ring_glow.replace_cells(f['timg/__Combined.bntx'], RING_TEX, cells)
    for n in sorted(x for x in f if x.startswith('blyt/RdtBtn')):
        if b'P_NavRing' in f[n]:
            f[n] = ring_glow.tint(f[n])


def focus_radius_follow(A, ctx):
    """(v188-193)"""
    f = A[HOME]
    for n in nav_mask.NAV:
        k = 'blyt/%s.bflyt' % n
        f[k] = usd.edit_layout(f[k], {'N_BtnFocusKey': usd.round_radius(45.0)})
    for n in ('RdtBtnFullLauncher', 'RdtBtnMyPage'):
        k = 'blyt/%s.bflyt' % n
        w = flyt.size(flyt.pane(flyt.parts(f[k]), 'N_BtnFocusKey', ('pan1',)))[0]
        f[k] = usd.edit_layout(f[k], {'N_BtnFocusKey': usd.round_radius((w + 10) / 2)})
    for k in sorted(f):
        if k.startswith('anim/RdtBtn') and (k.endswith('_Active.bflan') or k.endswith('_Inactive.bflan')):
            f[k], _ = round_follow.follow(f['blyt/' + k[5:].rsplit('_', 1)[0] + '.bflyt'], f[k])
    # v193: avatar press flash radius follows its size (the nav ones are redone in v196)
    a = 'anim/RdtBtnMyPage_Effect.bflan'
    f[a] = round_follow.scale_to_size(f['blyt/RdtBtnMyPage.bflyt'], f[a], 'P_Effect')


FLASH_SCALE = [(0.0, 1.0, 0.11), (7.0, 1.36, 0.01), (20.0, 1.44, 0.0)]


def nav_press_flash(A, ctx):
    """(v196)"""
    f = A[HOME]
    for n in ('Ctrl', 'FullLauncher', 'LR', 'Ntf', 'Pow', 'Pvr', 'Set', 'Shop', 'Splay', 'Vgc'):
        a = 'anim/RdtBtn%s_Effect.bflan' % n
        src = f[a]                      # scale-based Effect animations (state after v190)
        pai, table, ents = flan.entries(src)
        out = []
        for e in ents:
            if e[29] == 0 and flan.entry_name(e) == 'P_Effect':
                e = flan.entry('P_Effect', [
                    flan.tag(b'FLPA', [flan.hermite_curve(flan.SX, FLASH_SCALE), flan.hermite_curve(flan.SY, FLASH_SCALE)]),
                    flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, FLASH_ALPHA)])])
            out.append(e)
        f[a] = round_follow.scale_to_size(f['blyt/RdtBtn%s.bflyt' % n],
                                          flan.with_entries(src, pai, table, out), 'P_Effect')


def nav_mask_and_halo(A, ctx):
    """(v198)"""
    f = A[HOME]
    hx, hy, hs = nav_mask.CELL
    mx, my, ms = nav_mask.MASK_CELL
    f['timg/__Combined.bntx'] = ring_glow.replace_cells(f['timg/__Combined.bntx'], RING_TEX, [
        (hx, hy, hs, nav_mask.halo_outside(trim=0.25)), (mx, my, ms, nav_mask.ring(cell=ms, trim=0.25))])
    for n in nav_mask.NAV:
        f['blyt/%s.bflyt' % n] = nav_mask.mask_and_halo(f['blyt/%s.bflyt' % n])


@needs_ns2
def nso_icon(A, ctx):
    """(v209)"""
    f = A[HOME]
    bk = 'timg/__Combined.bntx'
    t = bntx.texture(f[bk], 'RdtIcoLR_00^s')
    assert t['fmt'] == 0x1c01
    a = ns2_icons.render_centred(ctx.input_path('ns2-nav/png/Icon80Nso_A.png'), 84, 128, 112)   # 2x, 42 px at 1x
    f[bk] = bntx.repack(f[bk], {'RdtIcoLR_00^s': (texcodec.bc3_alpha(a, 4), 128, 112, 2, None, 0x05010101)})


def launcher_flash_size(A, ctx):
    """(v213) All Software press flash covers the focused circle (it no longer scales up, v211, so it
    must already be the focused size: base 172 x scale)."""
    f = A[HOME]
    k, a = 'blyt/RdtBtnFullLauncher.bflyt', 'anim/RdtBtnFullLauncher_Effect.bflan'
    ps = flyt.parts(f[k])
    base = flyt.pane(ps, 'P_PictBase', ('pic1',))
    d = 172.0 * unpack_from('<f', base, flyt.SCALE)[0]
    flyt.set_size(flyt.pane(ps, 'P_Effect', ('pic1',)), d, d)
    f[k] = usd.edit_layout(flyt.rebuild(f[k], ps), {'P_Effect': usd.round_radius(d / 2)})
    pai, table, ents = flan.entries(f[a])
    out = []
    for e in ents:
        if e[29] == 0 and flan.entry_name(e) == 'P_Effect':
            e = flan.entry('P_Effect', [
                flan.tag(b'FLPA', [flan.hermite_curve(flan.SX, FLAT_SCALE), flan.hermite_curve(flan.SY, FLAT_SCALE)]),
                flan.tag(b'FLVC', [flan.hermite_curve(flan.ALPHA, FLASH_ALPHA)])])
        out.append(e)
    f[a] = round_follow.scale_to_size(f[k], flan.with_entries(f[a], pai, table, out), 'P_Effect')


@needs_ns2
def nav_icon_baseline(A, ctx):
    """(v221) HOME nav icons on one baseline: Shop and Album down to Game Share's bottom edge, News
    1 px lower (patches.home_nav ICON_NUDGE)."""
    from ..patches import home_nav
    home_nav.icon_baselines(A[HOME])


def nav_pill_in_rdtbase(A, ctx):
    """(v246) The HOME nav pill (P_NavPill, drawn in the background layout BgNml since v179) stayed on screen
    when HOME animated out (leaving for another program): BgNml is animated apart from N_Root. The pill
    moves into RdtBase as the first child of N_System (the nav buttons' parent, alpha influenced), so
    it is drawn under the buttons and fades / moves with them. Same material, shape and palette."""
    f = A[HOME]
    bg = f['blyt/BgNml.bflyt']
    bps = flyt.parts(bg)
    j = flyt.find(bps, 'pic1', 'P_NavPill')
    pill, pill_usd = bytearray(bps[j][1]), bytes(bps[j + 1][1])
    assert bps[j + 1][0] == 'usd1'
    entry = flyt.material_entry(bps, unpack_from('<H', pill, flyt.MATERIAL)[0])
    tex = flyt.texture_names(bps)[unpack_from('<H', entry, 44)[0]]
    del bps[j:j + 2]
    f['blyt/BgNml.bflyt'] = flyt.rebuild(bg, bps)

    base = f['blyt/RdtBase.bflyt']
    ps = flyt.parts(base)
    if not any(t == 'mat1' for t, _ in ps):            # RdtBase has only parts: create the tables
        at = next(i for i, (t, _) in enumerate(ps) if t in ('pan1', 'pas1', 'usd1') and i > 0)
        ps.insert(at, ('mat1', bytearray(4)))
    if not any(t == 'txl1' for t, _ in ps):
        at = next(i for i, (t, _) in enumerate(ps) if t in ('fnl1', 'mat1'))
        ps.insert(at, ('txl1', bytearray(4)))
    e = bytearray(entry)
    pack_into('<H', e, 44, flyt.add_texture(ps, tex))
    mi = flyt.add_material(ps, e)
    pack_into('<H', pill, flyt.MATERIAL, mi)
    k = flyt.find(ps, 'pan1', 'N_System')
    sx, sy, _ = flyt.translate(ps[k][1])
    px, py, pz = flyt.translate(pill)
    flyt.set_translate(pill, px - sx, py - sy, pz)
    at = k + 1
    while ps[at][0] == 'usd1':
        at += 1
    assert ps[at][0] == 'pas1', ps[at][0]
    ps[at + 1:at + 1] = [('pic1', pill), ('usd1', bytearray(pill_usd))]
    f['blyt/RdtBase.bflyt'] = flyt.rebuild(base, ps)


FULL_OVERLAP = 0.5            # the focused circle reaches this far under the cursor ring


def launcher_circle(A, ctx):
    """(v259-260) All Software button circle. Focused, it grows until it reaches FULL_OVERLAP under the
    cursor ring (ring inner edge = focus + 0.5 a side: outer edge focus + ring_glow.OUT, HOME ring
    BORDER_HOME wide), like the nav buttons' mask; v212 had left 4.5 px of background between them.
    At rest it keeps the stock rest : focused ratio (160 : 172), so it grows with it. The layout size
    and radius and the Active / Inactive size and radius curves change; the press flash, the ring
    and its halo stay as they are."""
    from ..patches.cursor import BORDER_HOME
    f = A[HOME]
    k = 'blyt/RdtBtnFullLauncher.bflyt'
    a, i = 'anim/RdtBtnFullLauncher_Active.bflan', 'anim/RdtBtnFullLauncher_Inactive.bflan'
    ps = flyt.parts(f[k])
    base = flyt.pane(ps, 'P_PictBase', ('pic1',))
    assert flyt.size(base) == (160.0, 160.0)
    bs = unpack_from('<f', base, flyt.SCALE)[0]
    fk = flyt.pane(ps, 'N_BtnFocusKey', ('pan1',))
    focus = flyt.size(fk)[0] * unpack_from('<f', fk, flyt.SCALE)[0]
    inner = focus / 2 + ring_glow.OUT - BORDER_HOME
    size = 2 * (inner + FULL_OVERLAP) / bs
    rest = size * 160.0 / 172.0
    flyt.set_size(base, rest, rest)
    f[k] = usd.edit_layout(flyt.rebuild(f[k], ps), {'P_PictBase': usd.round_radius(rest / 2)})
    for t in (flan.W, flan.H):
        f[a] = flan.set_curve(f[a], 'P_PictBase', b'FLPA', t, [(0.0, rest, size - rest), (1.0, size, 0.0)])
        f[i] = flan.set_curve(f[i], 'P_PictBase', b'FLPA', t, [(0.0, size, (rest - size) / 3), (3.0, rest, 0.0)])

    # the radius curves (FLEU S_RoundRadius, round_follow) are written as whole key blocks
    def keys(*k):
        return pack('<6f', *[v for t in k for v in t])
    for n, old, new in ((a, keys((0.0, 80.0, 6.0), (1.0, 86.0, 0.0)),
                         keys((0.0, rest / 2, (size - rest) / 2), (1.0, size / 2, 0.0))),
                        (i, keys((0.0, 86.0, -2.0), (3.0, 80.0, 0.0)),
                         keys((0.0, size / 2, (rest - size) / 6), (3.0, rest / 2, 0.0)))):
        assert f[n].count(old) == 1, n
        f[n] = f[n].replace(old, new)
    log.info('All Software circle: focus %.3f ring inner r %.3f, circle %.3f focused / %.3f at rest (%.3f / %.3f on screen)',
             focus, inner, size, rest, size * bs, rest * bs)


TITLE_FONT = 24.0             # successor HOME title: N cap 26 px / kana ink 31 px at 1080p = about 24 here


def title_font(A, ctx):
    """(v262) HOME game title (RdtBalloon T_Main / T_Sub) at the successor's size: font 28 -> TITLE_FONT
    (height 1.5 x), the same as the All Software balloon (RdtBalloonSystemApplet, stock 24)."""
    from struct import pack_into
    f = A[HOME]
    k = 'blyt/RdtBalloon.bflyt'
    ps = flyt.parts(f[k])
    for n in ('T_Main', 'T_Sub'):
        p = flyt.pane(ps, n, ('txt1',))
        assert unpack_from('<2f', p, 104) == (28.0, 42.0), n
        pack_into('<2f', p, 104, TITLE_FONT, TITLE_FONT * 1.5)
    f[k] = flyt.rebuild(f[k], ps)


NAV_TIPS = ('RdtBtnCtrl', 'RdtBtnLR', 'RdtBtnNtf', 'RdtBtnPow', 'RdtBtnPvr', 'RdtBtnSet', 'RdtBtnShop',
            'RdtBtnSplay', 'RdtBtnVgc')


NAV_TIP_SCALE = 21.0 / 24.0   # successor nav label: kana ink 27 px at 1080p (18 here), the title's 31 (v262 at 24)
NAV_TIP_Y = -68.0             # successor: label top 8.7 px under the nav pill (720p); the stock -65 gave 6


def nav_names(A, ctx):
    """(v263-264) Nav button names under the focused icon, like the successor's: the stock tip (N_Tip,
    plain accent text from RdtBalloonSystemApplet) shown again (home_nav.ICONS hid it), scaled to
    the successor's label size and moved to its distance under the pill."""
    from struct import pack_into
    f = A[HOME]
    for n in NAV_TIPS:
        k = 'blyt/%s.bflyt' % n
        ps = flyt.parts(f[k])
        p = flyt.pane(ps, 'N_Tip', ('pan1',))
        x, y, z = flyt.translate(p)
        assert y == -65.0, n                     # (hidden by home_nav.single_icons in the full build)
        p[0] |= 1
        flyt.set_translate(p, x, NAV_TIP_Y, z)
        pack_into('<2f', p, flyt.SCALE, NAV_TIP_SCALE, NAV_TIP_SCALE)
        f[k] = flyt.rebuild(f[k], ps)


def game_card_icons(A, ctx):
    """(v270) The game card icon beside the title (patches.game_card): the physical card, its outline
    and the dashed slot become the successor's rounded ones (needs the successor inputs); the
    virtual card silhouettes get rounded corners in every build."""
    import os
    from .. import config
    from ..patches import game_card
    for rel in (HOME, FLAUNCH):
        f = A[rel]
        b = game_card.mono_textures(f['timg/__Combined.bntx'])
        if config.has_ns2():
            d = os.path.join(config.CONFIG['inputs_dir'], 'ns2-nav', 'png')
            if not os.path.exists(os.path.join(d, 'HomeBalloonCard01In.png')):
                raise FileNotFoundError('the inputs folder predates the game card icons: run '
                                        '`python -m twoonone inputs` again')
            b = game_card.ns2_textures(b, d)
        f['timg/__Combined.bntx'] = b


def new_badge_dots(A, ctx):
    """(v288) The "new" badge dot (IconNew: HOME nav buttons, notifications, user page) gets a
    same-colour 1 px drop shadow, so its quad no longer clips its edge (patches.new_dot)."""
    for name in sorted(A):
        if any(k == 'blyt/IconNew.bflyt' for k in A[name]):
            A[name], n = new_dot.archive(A[name])
            log.info('new badge dot: %s, %d', name.rsplit('/', 1)[-1], n)
    # The nav buttons are 92.5 px apart, so every other button sits half a pixel off the grid and its
    # dot's right edge rendered as a thin column. The News dot moves 0.5 px left: 92 px from the
    # Online dot at 720p, 138 px at 1080p, on the same pixel phase in both.
    k = 'blyt/RdtBtnNtf.bflyt'
    ps = flyt.parts(A[HOME][k])
    p = flyt.pane(ps, 'L_New', ('prt1',))
    x, y, z = flyt.translate(p)
    flyt.set_translate(p, x - 0.5, y, z)
    A[HOME][k] = flyt.rebuild(A[HOME][k], ps)
    # the focused cursor covers the dot instead of the mask hiding it (patches.new_dot.mask_hole)
    f = A[HOME]
    dots = sorted({flyt.translate(flyt.pane(flyt.parts(f['blyt/%s.bflyt' % n]), 'L_New', ('prt1',)))[:2]
                   for n in nav_mask.NAV if b'L_New' in f['blyt/%s.bflyt' % n]})
    mx, my, ms = nav_mask.MASK_CELL
    m = new_dot.mask_hole(nav_mask.ring(cell=ms, trim=0.25), dots, nav_mask.FOCUS, ring_glow.OUT, ring_glow.PAD)
    f['timg/__Combined.bntx'] = ring_glow.replace_cells(f['timg/__Combined.bntx'], RING_TEX, [(mx, my, ms, m)])
    log.info('nav mask holes at %s', dots)

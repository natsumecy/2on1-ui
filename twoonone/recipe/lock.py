"""Lock screen and the HUD (clock, battery digits, charging bolt)."""


from ..formats import bntx, flyt, usd
from .. import config
from .common import ENTRANCE, HOME, LOCK_TEXEL, MINISET, NOTIFICATION, needs_ns2



def lock_news_and_hud_digits(A, ctx):
    """(v154-157) Lock-screen news cards, HUD digits 15 px, news cursor radius, news side column."""
    from struct import pack_into as PK, unpack_from as U
    from ..patches.lock import news as L
    # v154
    f = A[ENTRANCE]
    stock = ctx.stock(ENTRANCE)
    files = dict(f)
    f['blyt/EntMain.bflyt'] = L.restore(files['blyt/EntMain.bflyt'], stock['blyt/EntMain.bflyt'])
    for n in L.CARDS:
        f['blyt/%s.bflyt' % n] = L.round_card(files['blyt/%s.bflyt' % n])
    # v155

    def narrow(lyt):
        parts = [(t, bytearray(q)) for t, q in flyt.sections(lyt)]
        for t, q in parts:
            if t == 'prt1' and flyt.c_string(q, 4).startswith('L_GTNum_'):
                sx, sy = U('<2f', q, 60)
                assert abs(sx - 16 / 14) < 1e-4
                PK('<2f', q, 60, 15 / 14, sy)
        return flyt.rebuild(lyt, parts)
    for rel in (HOME, MINISET) if config.has_ns2() else ():     # successor digits only
        for k in ('blyt/HudTime.bflyt', 'blyt/HudBatteryNum.bflyt'):
            A[rel][k] = narrow(A[rel][k])
    # v156
    f = A[ENTRANCE]
    for n in L.CARDS:
        f['blyt/%s.bflyt' % n] = L.round_card(f['blyt/%s.bflyt' % n])
    A[NOTIFICATION]['blyt/NtfBtnSquareList.bflyt'] = L.news_app_card(A[NOTIFICATION]['blyt/NtfBtnSquareList.bflyt'])
    # v157
    f = A[NOTIFICATION]
    secs = list(flyt.sections(f['blyt/BgNml.bflyt']))
    i = next(i for i, (t, q) in enumerate(secs) if t == 'pic1' and flyt.c_string(q, 4) == 'P_Bg_00')
    bg = dict((e[0], e[2]) for e in usd.parse(secs[i + 1][1]))

    def same_as_bg(ents):
        d = {e[0]: e for e in ents}
        assert d['C_W'][2] == [6, 4, 0, 0]
        return usd.setkey(usd.setkey(ents, 'C_W', 1, list(bg['C_W'])), 'C_B', 1, list(bg['C_B']))
    f['blyt/BgNav_Root.bflyt'] = usd.edit_layout(f['blyt/BgNav_Root.bflyt'], {'P_NavBg': same_as_bg})


def hud_charging_bolt(A, ctx):
    """(v158) HUD charging bolt follows the theme (HOME / lock screen; MiniSet redone in v160)."""
    from ..patches import hud
    for rel, home in ((HOME, True), (ENTRANCE, False)):
        A[rel]['blyt/BatteryConsole.bflyt'] = hud.charge_bolt(A[rel]['blyt/BatteryConsole.bflyt'], home)


def lock_screen(A, ctx):
    """(v161-166) Lock screen NS2 style: news cards, mask, labels, back button, BgL slide."""
    from struct import pack_into as P, unpack_from as U
    from ..patches.lock import ns2 as L
    f = A[ENTRANCE]
    orig = dict(f)
    # v161
    files = dict(f)
    f['blyt/EntMain.bflyt'] = L.main(files['blyt/EntMain.bflyt'])
    f['blyt/EntBtnCenterNtf.bflyt'] = L.label(files['blyt/EntBtnCenterNtf.bflyt'])
    for n in ('EntBtnNtfLock', 'EntBtnSpecialNtfLock'):
        if b'P_Mask' in files['blyt/%s.bflyt' % n]:
            f['blyt/%s.bflyt' % n] = L.card_mask(files['blyt/%s.bflyt' % n])
    f['blyt/BatteryConsole.bflyt'] = L.battery(files['blyt/BatteryConsole.bflyt'])
    # v162
    files = dict(f)
    f['blyt/EntMain.bflyt'] = L.main_v162(files['blyt/EntMain.bflyt'])
    f['timg/__Combined.bntx'] = L.checkered(files['timg/__Combined.bntx'])
    f['blyt/EntBtnNtf.bflyt'] = L.card_mask_scaled(files['blyt/EntBtnNtf.bflyt'])
    f['blyt/EntBtnLock.bflyt'] = L.lock_text(files['blyt/EntBtnLock.bflyt'])
    f['blyt/EntBtnLockIndicator.bflyt'] = L.indicator(files['blyt/EntBtnLockIndicator.bflyt'])
    for k, v in files.items():
        if k.startswith('anim/EntMain_') and b'P_BgR' in v:
            f[k] = L.drop_bgr_hide(v)
    # v163
    files = dict(f)

    def title_y(lyt):
        return next(U('<3f', p, 36)[1] for t, p in flyt.sections(lyt) if t == 'txt1' and flyt.c_string(p, 4) == 'T_Title')
    for n in ('EntBtnNtf', 'EntBtnNtfLock'):
        f['blyt/%s.bflyt' % n] = L.restore_title(files['blyt/%s.bflyt' % n], title_y(orig['blyt/%s.bflyt' % n]))
    f['timg/__Combined.bntx'] = L.news_mask_texture(files['timg/__Combined.bntx'])
    f['blyt/EntBtnBack.bflyt'] = L.back_button(files['blyt/EntBtnBack.bflyt'])
    in_a, out_a = files['anim/EntMain_LockMainIn.bflan'], files['anim/EntMain_LockMainOut.bflan']
    for k in sorted(files):
        if k.startswith('anim/EntMain_Lock') and 'News' in k:
            src = in_a if k.endswith('In.bflan') else out_a if k.endswith('Out.bflan') else None
            if src is not None:
                f[k] = L.add_bgl_slide(files[k], src)
    # v164
    f['timg/__Combined.bntx'] = L.news_mask_texture(f['timg/__Combined.bntx'])
    # v165
    for n in ('EntBtnNtf', 'EntBtnNtfLock'):
        k = 'blyt/%s.bflyt' % n
        parts = [(t, bytearray(p)) for t, p in flyt.sections(f[k])]
        for t, p in parts:
            if t == 'pic1' and flyt.c_string(p, 4) == 'P_Mask':
                P('<8f', p, 96, 0, 0, 1, 0, 0, 1, 1, 1)
        f[k] = flyt.rebuild(f[k], parts)
    # v166
    f['timg/__Combined.bntx'] = L.news_mask_v166(f['timg/__Combined.bntx'])
    for n in ('EntBtnNtf', 'EntBtnNtfLock'):
        f['blyt/%s.bflyt' % n] = L.mask_no_round(f['blyt/%s.bflyt' % n])


@needs_ns2
def lock_hud_digits(A, ctx):
    """(v219) The lock screen's top clock and battery digits like HOME's: the clock (v137), battery
    digit (v138) and 15 px digit (v155) steps had only covered HOME and the long-press menu."""
    from ..patches import hud
    f = A[ENTRANCE]
    f['blyt/HudTime.bflyt'] = hud.digit_width(hud.clock_layout(f['blyt/HudTime.bflyt']))
    f['blyt/HudBatteryNum.bflyt'] = hud.digit_width(f['blyt/HudBatteryNum.bflyt'])
    f['timg/__Combined.bntx'] = bntx.repack(f['timg/__Combined.bntx'], hud.clock_textures())


def lock_greys(A, ctx):
    """(v238) Lock screen in the successor's dark greys (measured on its lock screen: right side 28, news
    column 38, the column lighter than the right side). The lock screen stays on palette 5 (= the
    successor Bg after color_table), the column is lerp(palette 36, palette 5, texel): its texel goes
    237 -> 200 for resolution and palette 36, used only by EntMain (P_BgL C_B and the transparent
    P_LockBgR / P_LocBgRMask), is set in color_table so the column is 38 dark / 221 light.
    (v237 had moved the lock screen to palette 52, the stock grey, instead.)"""
    from ..patches.lock import ns2 as L
    f = A[ENTRANCE]
    f['timg/__Combined.bntx'] = L.checkered(f['timg/__Combined.bntx'], LOCK_TEXEL)

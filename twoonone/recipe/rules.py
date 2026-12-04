"""Rules applied to stock before the steps (recipe.pre) and the steps that rebuild layouts from stock."""
import os

from .. import config


from .common import CONTROLLER, DATA_ERASE, ENTRANCE, FLAUNCH, HOME, HOME_COMMON, MINISET, MYPAGE, NOTIFICATION, OVERLAY, SET, SLEEPMENU



def pre(rel, files):
    """Stock archive {path: bytes} -> the same with our base rules (edited copy)."""
    from ..patches import battery, digits, flaunch, home_nav, hud, min_cursor, mypage, notification, settings, toast
    from ..patches.lock import native as lock_native
    files = dict(files)
    if rel == FLAUNCH:
        flaunch.rules(files)
    if rel == HOME:
        if config.has_ns2():                   # nav icons prepared for the successor's (stock icons otherwise)
            home_nav.single_icons(files)
        files['blyt/RdtBtnFullLauncher.bflyt'] = home_nav.full_launcher_tile(files['blyt/RdtBtnFullLauncher.bflyt'])
        if config.has_ns2():
            files['timg/__Combined.bntx'] = home_nav.icon_texture_flags(files['timg/__Combined.bntx'])
            home_nav.full_cell_icons(files)
            files['anim/RdtBtnSet_Effect.bflan'] = home_nav.set_effect(files['anim/RdtBtnSet_Effect.bflan'])
        files['blyt/IconError.bflyt'] = home_nav.icon_error(files['blyt/IconError.bflyt'])
    if rel in (HOME, ENTRANCE, MINISET):
        battery.apply(files)
        if config.has_ns2():                   # clock / battery % sized for the successor digits
            files['blyt/Hud.bflyt'] = hud.hud_layout(files['blyt/Hud.bflyt'])
            per_y = hud.PER_Y['lock' if rel == ENTRANCE else 'home']
            files['blyt/HudBatteryNum.bflyt'] = hud.battery_num_layout(files['blyt/HudBatteryNum.bflyt'], per_y)
            files['blyt/HudTime.bflyt'] = hud.time_layout(files['blyt/HudTime.bflyt'])
        if rel != MINISET:
            screen = 'lock' if rel == ENTRANCE else 'home'
            files['timg/__Combined.bntx'] = hud.white_texture_flags(files['timg/__Combined.bntx'], screen)
    if rel == OVERLAY:
        toast.apply(files)
    if rel == SET:
        for k in ('blyt/SetBtnCardPlayer.bflyt', 'blyt/SetBtnCardPlayerOrder.bflyt'):
            files[k] = settings.user_card(files[k])
    if rel in (SET, DATA_ERASE):
        files['blyt/MeterDataMngSide.bflyt'] = settings.meter(files['blyt/MeterDataMngSide.bflyt'])
    if rel == HOME_COMMON:
        files['blyt/LineFooter.bflyt'] = settings.footer_line(files['blyt/LineFooter.bflyt'])
    if rel == CONTROLLER:
        files['blyt/CtrlBtnFind.bflyt'] = settings.find_button(files['blyt/CtrlBtnFind.bflyt'])
        files['blyt/BtnIslandNml.bflyt'] = settings.island_cursor(files['blyt/BtnIslandNml.bflyt'])
    if rel in (MINISET, SLEEPMENU):
        files['blyt/MinCursor.bflyt'] = min_cursor.cursor(files['blyt/MinCursor.bflyt'])
        files['timg/__Combined.bntx'] = min_cursor.texture(files['timg/__Combined.bntx'])
    if rel == MINISET:
        files['blyt/MinSliderCursor.bflyt'] = min_cursor.slider_cursor(files['blyt/MinSliderCursor.bflyt'])
    if rel == MYPAGE:
        files['blyt/FrdBtnList.bflyt'] = mypage.card_base(files['blyt/FrdBtnList.bflyt'])
    if rel == NOTIFICATION:
        files['blyt/NtfBtnSquareList.bflyt'] = notification.card(files['blyt/NtfBtnSquareList.bflyt'])
        files['anim/NtfBtnSquareList_ModeFilter.bflan'] = notification.mode_filter(files['anim/NtfBtnSquareList_ModeFilter.bflan'])
        if config.has_ns2():                   # header icon: one picture (stock: mirrored half + badge)
            files['blyt/TextH1Ntf.bflyt'] = notification.header(files['blyt/TextH1Ntf.bflyt'])
            files['timg/__Combined.bntx'] = notification.header_icon(
                files['timg/__Combined.bntx'], os.path.join(config.CONFIG['inputs_dir'], 'ns2-nav/png/Icon80News_A.png'))
    if rel == ENTRANCE:
        files['blyt/EntMain.bflyt'] = lock_native.base_main(files['blyt/EntMain.bflyt'])
        files['blyt/EntBtnResumeGame.bflyt'] = lock_native.resume_game(files['blyt/EntBtnResumeGame.bflyt'])
        files['blyt/EntBtnResumeSystemApplet.bflyt'] = lock_native.resume_applet(files['blyt/EntBtnResumeSystemApplet.bflyt'])
    if rel in (HOME, ENTRANCE, MINISET) and config.has_ns2():          # HUD digits from the successor font
        ttf = _hud_font()
        w, h = (14, 240) if rel == MINISET else (28, 480)
        files['timg/__Combined.bntx'] = digits.texture(files['timg/__Combined.bntx'], ttf, w, h)
    settings.baked_borders(rel, files)
    return files


_TTF = {}


def _hud_font():
    """The successor's HUD font (user-supplied font archive), decoded once per build inputs."""
    from ..patches import digits
    key = config.CONFIG['inputs_dir']
    if key not in _TTF:
        _TTF[key] = digits.font_from_archive(config.input_file('ns2-font/Font.Nin_Ounce_NVN2.bfarc.zs'))
    return _TTF[key]


def _native():
    from ..patches import home_nav
    return {HOME: {'blyt/RdtBase.bflyt': home_nav.row, 'blyt/RdtBtnIconGame.bflyt': home_nav.icon_game}}


def native(A, ctx):
    for rel, files in _native().items():
        stock = ctx.stock(rel)
        for k, fn in files.items():
            A[rel][k] = fn(stock[k])


def canonical(A, ctx):
    from ..patches import canonical as C
    for rel in A:
        A[rel] = C.archive(A[rel])

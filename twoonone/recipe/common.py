"""Archive paths, palette ids and helpers shared by the steps."""


import functools

from .. import config
from ..patches import accent


def needs_ns2(step):
    """Step that draws from the successor inputs: skipped (stock look kept) in a build without them."""
    @functools.wraps(step)
    def run(A, ctx):
        if config.has_ns2():
            return step(A, ctx)
    run.needs_ns2 = True
    return run



HOME = '0100000000001000/romfs/lyt/ResidentMenu.szs'


FLAUNCH = '0100000000001000/romfs/lyt/Flaunch.szs'


SET = '0100000000001000/romfs/lyt/Set.szs'


ENTRANCE = '0100000000001000/romfs/lyt/Entrance.szs'


NOTIFICATION = '0100000000001000/romfs/lyt/Notification.szs'


MINISET = '010000000000100C/romfs/lyt/MiniSet.szs'


SLEEPMENU = '010000000000100C/romfs/lyt/SleepMenu.szs'


OVERLAY = '010000000000100C/romfs/lyt/OverlayNotification.szs'


DATA_ERASE = '0100000000001004/romfs/lyt/DataErase.szs'


HOME_COMMON = '0100000000001000/romfs/lyt/common.szs'


CURTAIN = '010000000000100C/romfs/lyt/Curtain.szs'


CONTROLLER = '0100000000001003/romfs/lyt/Controller.szs'


MYPAGE = '0100000000001013/romfs/lyt/MyPage.szs'


RING_TEX = 'RdtStartVgcCircle^s'


THEME_ARCHIVES = ('0100000000001000/romfs/lyt/Entrance.szs', '0100000000001000/romfs/lyt/Flaunch.szs',
                  '0100000000001000/romfs/lyt/Notification.szs', '0100000000001000/romfs/lyt/ResidentMenu.szs',
                  '0100000000001000/romfs/lyt/Set.szs', '0100000000001000/romfs/lyt/common.szs',
                  '0100000000001003/romfs/lyt/Controller.szs', '0100000000001003/romfs/lyt/common.szs',
                  '0100000000001004/romfs/lyt/DataErase.szs', '0100000000001004/romfs/lyt/common.szs',
                  '0100000000001005/romfs/lyt/Error.szs', '0100000000001005/romfs/lyt/common.szs',
                  '0100000000001006/romfs/lyt/NetConnect.szs', '0100000000001006/romfs/lyt/common.szs',
                  '0100000000001007/romfs/lyt/Psl.szs', '010000000000100C/romfs/lyt/MiniSet.szs',
                  '010000000000100C/romfs/lyt/OverlayNotification.szs', '010000000000100C/romfs/lyt/SleepMenu.szs',
                  '0100000000001013/romfs/lyt/MyPage.szs')     # archives the theme shipped (v79)




PSL = '0100000000001007/romfs/lyt/Psl.szs'




def _snaps(ctx):
    return ctx.__dict__.setdefault('snaps', {})


def _remap_bindings(v):
    return accent.remap_all(v)


FLASH_ALPHA = [(0.0, 0.0, 34.88), (3.0, 60.0, 0.0), (20.0, 0.0, 0.0)]


FLAT_SCALE = [(0.0, 1.0, 0.0), (20.0, 1.0, 0.0)]


SHADE_ID = 97                              # unused, black in both themes like its neighbours 95 / 98


SHADE_ALPHA = 182                          # 0.714: the successor's dark-theme dim strength


LINE_ID = 98                               # unused, black in both themes: successor FgLine


BG_SELECT = ((248, 248, 248), (60, 60, 60))        # 83: focused dialog button base (stock 255 / (57,61,67))


BG_SELECT = ((250, 250, 250), (62, 62, 62))        # 83 re-set: drawn at ~0.86 -> 248 / 60 (v243)


LOCK_TEXEL = 200                           # lock news column: lerp(36, 5, LOCK_TEXEL / 255)

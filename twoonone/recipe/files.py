"""Whole files generated from their stock copies: sound archives, the Mii Maker package."""


from .. import config
from ..formats import sarc
from ..patches import sounds
from .colours import color_table
from .common import _remap_bindings



SND = '0100000000001000/romfs/sound/qlaunch.bfsar'


# NS1 sound name -> successor sound
SOUNDS_V211 = {'StartupMypage': 'Home_AppletBtn_Decide_Myp_NA',   # avatar (StartupMypage): the gliding two-note version
               'EntMypage': 'Home_AppletBtn_Decide_Myp_NA',   # EntMypage
               'SeGameIconScroll': None}                              # SeGameIconScroll (v212): silent - the successor only


def _waves(data, stock, mapping, ctx):
    if not config.has_ns2():                       # no successor sounds: the waves stay stock
        return data
    if all(isinstance(k, str) for k in mapping):   # keyed by sound name: find the wave slots
        mapping = sounds.slots(stock, mapping)
    return sounds.replace_waves(data, stock, mapping, ctx.input('snd/Static.SystemApplet.500.bars'))


def sounds_v211(data, ctx):
    """qlaunch.bfsar: SOUNDS_V211 on top of the history sounds."""
    return _waves(data, ctx.stock_file(SND), SOUNDS_V211, ctx)


MYPAGE_SND = '0100000000001013/romfs/sound/myPage.bfsar'


def sounds_qlaunch(stock, ctx):
    if not config.has_ns2():
        return stock
    as_is = sounds.slots(stock, sounds.QLAUNCH_AS_IS)
    mapping = {**as_is, **sounds.slots(stock, sounds.QLAUNCH)}
    return sounds.replace_waves(stock, stock, mapping, ctx.input('snd/Static.SystemApplet.500.bars'),
                                as_is=set(as_is) - set(sounds.slots(stock, sounds.QLAUNCH)))


def sounds_mypage(stock, ctx):
    cur = sounds.mute_mypage_startup(stock)         # MyPage's own start-up sounds muted (v133)
    return _waves(cur, stock, sounds.MYPAGE, ctx)


MII = '0100000000001009/romfs/archive/Layout.bin.cmp'


def mii_layout(stock, ctx):
    """Mii Maker: accent bindings remapped in every layout (v214); the programs' gradient, rounded
    cursor (v215)."""
    from ..patches import mii
    header, d = mii.unzcmp(stock)
    h, entries = mii.unpack(d)
    names = mii.names(h)
    from ..patches import cursor as C
    out = []
    for name, e in zip(names, entries):
        files = sarc.read(e)
        new = {k: (_remap_bindings(v) if k.endswith('.bflyt') else v) for k, v in files.items()}
        if name.endswith('/Cursor3.arc'):
            from ..patches import canonical as CN
            new['blyt/Cursor3.bflyt'] = CN.layout(C.cursor3(files['blyt/Cursor3.bflyt'], C.RADIUS_APPS))
        out.append(e if new == files else sarc.repack(e, new))
    return mii.zcmp(header, mii.repack(h, out, d))


COLOR_TABLE = '010000000000081E/romfs/lyt/ColorTable'


OVERLAY_SND = '010000000000100C/romfs/sound/%s.raw'


def _overlay_sound(name):
    def make(stock, ctx):
        """v247 notifications / v248 quick settings: overlay sound -> the successor's, stock loudness
        (and stock length, except the quick-settings clicks, see sounds.OVERLAY_UI)."""
        if not config.has_ns2():
            return stock
        ui = name in sounds.OVERLAY_UI
        label = sounds.OVERLAY_UI[name] if ui else sounds.OVERLAY[name]
        return sounds.overlay_raw(stock, ctx.input('snd/Static.OverlayApplet.500.bars'), label, grow=ui)
    return make


SOUND_FILES = {SND: sounds_qlaunch, MYPAGE_SND: sounds_mypage,       # made from <stock>/<path>
               MII: mii_layout, COLOR_TABLE: color_table}


SOUND_FILES.update({OVERLAY_SND % n: _overlay_sound(n) for n in list(sounds.OVERLAY) + list(sounds.OVERLAY_UI)})


FILE_STEPS = {SND: [sounds_v211]}          # whole files (sounds): applied after NEXT

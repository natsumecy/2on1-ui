"""System sounds from the successor's sound archive.

NS1 sound archives keep their exact size (a size change of qlaunch.bfsar stops HOME from
starting, 2162-0002), so successor sounds replace NS1 waves in place: each one is re-encoded as
an FWAV, matched to the loudness of the stock wave it replaces, and the wave archive (FWAR) is
rebuilt at its original length.

QLAUNCH: NS1 sound name -> successor sound, chosen by function; slots() finds the wave each name
plays in the stock archive, so the table survives firmware updates that insert waves (23.5.0 added
three Present sounds and shifted the later slots). MYPAGE (user page) and NETCONNECT (Wi-Fi
settings) work the same way. None = silence.
"""
from struct import pack_into

from ..formats import bars, bfsar

SILENCE_SOURCE = 'Cmn_Btn_Cursor_Invalid'      # short successor sound, encoded at gain 0
MYPAGE_STARTUP = ('StartupMyPage', 'StartupMyPageContent')
# Gain on top of the loudness match, so a sound keeps its level relative to the others as on the
# successor. Its cancel is 10.9 dB under its decide; matched to NS1's loud back sound it was only
# about 1.4 dB under (HOME, user page and quick settings alike), so it is lowered 9.5 dB.
TRIM = {'Cmn_Shortcut_Cancel': 10 ** (-9.5 / 20)}

# qlaunch.bfsar: NS1 sound name -> successor sound (resolved to wave slots by slots())
QLAUNCH = {
 # cursor / focus
 'SeFullLancherBtnFocus': 'Cmn_Btn_Cursor',                 # SeBtnFocus, SeToggleBtnFocus, SeCheckboxFocus, SeRadioBtnFocus, SeSliderFocus, SeFooterFocus, SeFullLancherBtnFocus
 'SeMypageBtnFocus': 'Cmn_UserIconBtn_Cursor',         # SeMypageBtnFocus, SeAccountFocus
 'SeNaviFocus': 'Cmn_NavBtn_Cursor',            # SeNaviFocus
 'SeSetNaviFocus': 'Cmn_NavBtn_Cursor',             # SeSetNaviFocus
 'SeHelpBtnFocus': 'Cmn_HelpBtn_Cursor',           # SeHelpBtnFocus
 'SeNtfBtnFocus': 'Cmn_Btn_Cursor',                # SeNtfBtnFocus
 # touch
 'SeTouchInner': 'Cmn_Btn_Touch',                # SeTouch, SeTouchInner
 'SeTouchUnfocus': 'Cmn_Btn_Touch_Unselect',       # SeTouchUnfocus
 # decide / toggles
 'SeToggleBtnOn': 'Cmn_CheckBtn_Check',           # SeToggleBtnOn, SeCheckboxOn, SeRadioBtnOn, SeSelectCheck
 'SeToggleBtnOff': 'Cmn_CheckBtn_Uncheck',         # SeToggleBtnOff, SeCheckboxOff, SeSelectUncheck
 'SeBtnDecideRepeat': 'Cmn_SlotBtn_Decide_Repeat',    # SeBtnDecideRepeat
 'SeKeyError': 'Cmn_Invalid_Key',              # SeKeyError*
 'SeFooterDecideBack': 'Cmn_Shortcut_Cancel',          # SeFooterDecideBack, SeFooterDecideFinish
 'SeNtfBtnDecide': 'Cmn_Btn_Decide',                # SeNtfBtnDecide
 # games
 'SeGameIconDecide': 'Home_Btn_IconGame_Decide_Ounce', # SeGameIconDecide, SeFlcIconDecide
 'SeGameIconDecideSupend': 'Home_Btn_IconGame_Decide_Resume',# SeGameIconDecideSupend
 'SeGameIconCardInsert': 'Home_Btn_IconGame_Card_Insert',  # SeGameIconCardInsert
 'SeGameIconPhysicalCardInsert': 'Home_Btn_IconGame_PhysicalCard_Insert',
 'SeGameIconPhysicalCardEject': 'Home_Btn_IconGame_PhysicalCard_Eject',
 'SeGameIconAdd': 'Cmn_GameIconBtn_Add',           # SeGameIconAdd
 'SeGameIconLimit': 'Cmn_Scroll_Limit',              # SeGameIconLimit
 'SeFlcIconFloat': 'Cmn_SlideList_Float',           # SeFlcIconFloat, SeIconFloat
 'SeFlcIconSink': 'Cmn_SlideList_Sink',            # SeFlcIconSink, SeIconSink
 'SeFlcIconMove': 'Cmn_SlideList_Move',            # SeFlcIconMove, SeIconMove
 'SeFlcIconLoadedInner': 'Flc_Btn_IconGame_Loaded',       # SeFlcIconLoaded(Inner)
 'SeFlcGroupAdd': 'Flc_Group_Add', 'SeFlcGroupDelete': 'Flc_Group_Delete',
 'SeRefreshOut': 'Home_Refresh_Out', 'SeRefreshIn': 'Home_Refresh_In',
 # HUD / system info
 'SeBatteryRateIn': 'Cmn_Hud_Battery_In',            # SeBatteryRateIn
 'SeBatteryRateOut': 'Cmn_Hud_Battery_Out',           # SeBatteryRateOut
 'SeDialogOpen': 'Cmn_Info_Dialog_In',           # SeDialogOpen
 'SeDialogOpen_Accent': 'Cmn_Info_Dialog_Highlight',     # SeDialogOpen_Accent
 'SeSuccess': 'Cmn_Info_Complete',             # SeSuccess, SeOptPointGet
 'SeWaiting': "'\x9d%9Cmn_Loading",                  # SeWaiting
 'SePage': 'Cmn_Slide_LR',                  # SePage
 'SeDialogParentalControllOn': 'Ptcl_Info_On',                  # SeDialogParentalControllOn
 'SeDialogPtclRating': 'Ptcl_Info_GameLimitation',      # SeDialogPtclRating
 # lock screen launch / other launches
 'StartupMypage': 'Home_AppletBtn_Decide_Myp_UA', 'EntMypage': 'Home_AppletBtn_Decide_Myp_UA',   # StartupMypage, EntMypage
 'StartupVgc': 'Home_AppletBtn_Decide_Vgc',    # StartupVgc, EntVgc
 'EntSet': 'Home_AppletBtn_Decide_Set',    # EntSet
 'EntAlbum': 'Home_AppletBtn_Decide_Album',  # EntAlbum
 'EntShop': 'Home_AppletBtn_Decide_Shop',   # EntShop
 'SeUnlock': 'Home_PressHome',                # SeUnlock, SeUnlockKeyL/R/Plus/Minus/Home (lock screen press)
 'SeVgcBtnCard_Check': 'Cmn_CheckBtn_Check', 'SeVgcBtnCard_Uncheck': 'Cmn_CheckBtn_Uncheck',  # SeVgcBtnCard_Check/Uncheck
 # virtual game card
 'SeVgcCard_Appear_01': 'Vgc_Card_Appear', 'SeVgcCard_Appear_02': 'Vgc_Card_Appear_02', 'SeVgcCard_Appear_03': 'Vgc_Card_Appear_03', 'SeVgcCard_Appear_04': 'Vgc_Card_Appear_04',
 'SeVgcCard_Eject_Others': 'Vgc_Card_Eject',
 'SeVgcCard_Move_Others': 'Vgc_Card_Move', 'SeVgcCard_Move_Mine': 'Vgc_Card_Move', 'SeVgcCard_Move': 'Vgc_Card_Move',
 'SeVgc_Paring_Fix': 'Vgc_Paring_Fix',
 'SeVgcBtnCard_Loaded_Inner': 'Vgc_Card_Loaded',               # SeVgcBtnCard_Loaded
 'SeVgcCard_Insert_Others': 'Vgc_Card_Insert_End',          # SeVgcCard_Insert
 'SeGameIconVgcInsert_Slide': 'Vgc_Card_Insert_Start',         # SeGameIconVgcInsert_Slide, SeVgcCard_Insert_Start ...
 'SeVgcCard_Overlap': 'Vgc_Card_Pile',                 # SeVgcCard_Overlap
 # applet focus / decide / start-ups (early versions; loudness-matched since v287)
 'SeAppletBtnFocus': 'Home_AppletBtn_Cursor',        # also SeAlbum/News/Nso/Shop/AppletGrayBtnFocus
 'SeGameIconFocus': 'Home_Btn_IconGame_Cursor',
 'SeBtnDecide': 'Cmn_SubActionBtn_Decide',           # also SeNaviDecide, SeAccountDecide
 'StartupMenu_Game': '\xa0%\xa8/Home_Enter',          # also StartupMenu_Applet, StartupMenu_Ent
 'StartupNews': 'Home_AppletBtn_Decide_News',        # also EntNews
 'StartupSet': 'Home_AppletBtn_Decide_Set',
 'StartupAlbum': 'Home_AppletBtn_Decide_Album',
 'StartupController': 'Home_AppletBtn_Decide_Ctrl',  # also EntController
 'StartupShop': 'Home_AppletBtn_Decide_Shop',
 'StartupSplay': 'Home_AppletBtn_Decide_Splay',      # also EntSplay
 'StartupSleep': 'Home_AppletBtn_Decide_Sleep',
 'StartupFlc': 'Home_AppletBtn_Decide_Flc',          # also EntFlc
 'SeTestTone': None,
}

# myPage.bfsar: NS1 sound name -> successor sound (resolved to wave slots by slots(), as QLAUNCH: the
# slots moved between firmware versions, 23.x added SeDialogOpen_Accent before the shared ones);
# same choices as QLAUNCH for shared Se* names. Each name stands for every sound on its wave.
MYPAGE = {
 'SeFavoriteFocus': 'Cmn_Btn_S_Cursor',
 'SeFavoriteCheck': 'Cmn_RegistBtn_Decide',
 'SeFavoriteUncheck': 'Cmn_CheckBtn_Uncheck',
 'SePageNext': 'Cmn_Slide_LR',
 'SeGameFocus': 'Cmn_GameIconBtn_Cursor',        # also SeFrdMeetPanelFocus
 'SeGameDecide': 'Cmn_GameIconBtn_Decide',       # also SeFrdMeetPanelDecide
 'SeGameIconFocus': 'Home_Btn_IconGame_Cursor',
 'SeCardFocus_Heart': 'Cmn_Btn_Cursor',          # SeCardFocus_*
 'SeFrdDialogSuccess': 'Na_Info_Success',
 'SeDialogOpen_Accent': 'Cmn_Info_Dialog_Highlight',
 'SeNaviFocus': 'Cmn_NavBtn_Cursor',
 'SeBtnDecide': 'Cmn_SubActionBtn_Decide',       # also SeNaviDecide, SeAccountDecide
 'SeTouchUnfocus': 'Cmn_Btn_Touch_Unselect',
 'SeBtnFocus': 'Cmn_Btn_Cursor',                 # also Toggle/Checkbox/Radio/Slider/Footer/SelectFocus
 'SeBtnDecideRepeat': 'Cmn_SlotBtn_Decide_Repeat',
 'SeToggleBtnOn': 'Cmn_CheckBtn_Check',          # also SeCheckboxOn, SeRadioBtnOn, SeSelectCheck
 'SeToggleBtnOff': 'Cmn_CheckBtn_Uncheck',       # also SeCheckboxOff, SeSelectUncheck
 'SeKeyError': 'Cmn_Invalid_Key',                # SeKeyError*
 'SeFooterDecideBack': 'Cmn_Shortcut_Cancel',    # also SeFooterDecideFinish
 'SeWaiting': "'\x9d%9Cmn_Loading",             # loop
 'SeDialogOpen': 'Cmn_Info_Dialog_In',
 'SeAccountFocus': 'Cmn_UserIconBtn_Cursor',
 'SeTouchInner': 'Cmn_Btn_Touch',                # also SeTouch
 'SeHelpBtnFocus': 'Cmn_HelpBtn_Cursor',
}
# Sounds only some firmware versions have (22.5.0's user page has no SeDialogOpen_Accent): slots()
# skips them when the archive lacks them; any other missing name is an error.
OPTIONAL = frozenset({'SeDialogOpen_Accent'})


# netConnect.bfsar (Wi-Fi settings, 0100000000001006; same file on 22.5.0 and 23.5.0): NS1 sound
# name -> successor sound, the same choices as QLAUNCH for the shared Se* names. The
# connection test (SeNetConnectTest*), service discovery, jingles, SeKeyReceived, SeBtnPreDecide and
# the slider ticks have no successor counterpart in the system applet archive and stay stock.
NETCONNECT = {
 'SeBtnFocus': 'Cmn_Btn_Cursor',                   # also Toggle/Checkbox/Radio/Slider/Footer/SelectFocus
 'SeNaviFocus': 'Cmn_NavBtn_Cursor',
 'SeHelpBtnFocus': 'Cmn_HelpBtn_Cursor',
 'SeBtnDecide': 'Cmn_SubActionBtn_Decide',         # also SeNaviDecide
 'SeBtnDecideRepeat': 'Cmn_SlotBtn_Decide_Repeat',
 'SeTouchInner': 'Cmn_Btn_Touch',                  # also SeTouch
 'SeTouchUnfocus': 'Cmn_Btn_Touch_Unselect',
 'SeToggleBtnOn': 'Cmn_CheckBtn_Check',            # also SeCheckboxOn, SeRadioBtnOn, SeSelectCheck
 'SeToggleBtnOff': 'Cmn_CheckBtn_Uncheck',         # also SeCheckboxOff, SeSelectUncheck
 'SeKeyError': 'Cmn_Invalid_Key',                  # SeKeyError*
 'SeFooterDecideBack': 'Cmn_Shortcut_Cancel',      # also SeFooterDecideFinish
 'SeWaiting': "'\x9d%9Cmn_Loading",
 'SeDialogOpen': 'Cmn_Info_Dialog_In',
}

def _warc(d):
    """(offset, size) of the first wave archive inside a BFSAR."""
    s = bfsar.BFSAR(d)
    for i in range(64):
        try:
            off, size = s.file_offset(i)
        except Exception:
            continue
        if d[off:off + 4] == b'FWAR':
            return off, size


def slots(stock, by_name):
    """{wave slot in the first wave archive: successor} for a table keyed by NS1 sound name."""
    s = bfsar.BFSAR(stock)
    out, seen = {}, set()
    for x in s.sounds:
        if x['name'] not in by_name or x['wsd_index'] is None:
            continue
        seen.add(x['name'])
        for wa, wi in bfsar.wsd_waves(s.file_bytes(x['file']), x['wsd_index']):
            assert wa & 0xffffff == 0, x['name']
            assert out.get(wi, by_name[x['name']]) == by_name[x['name']], x['name']
            out[wi] = by_name[x['name']]
    missing = set(by_name) - seen - OPTIONAL
    assert not missing, 'sounds not in this archive: %s' % sorted(missing)
    return out


def replace_waves(data, stock, mapping, successor):
    """Sound archive `data` with the NS1 wave slots in `mapping` replaced by successor sounds
    (from the BARS `successor`), each matched to the loudness of the stock wave; same size."""
    entries = bars.by_name(successor)
    co, cs = _warc(data)
    so, ss = _warc(stock)
    war, swar = data[co:co + cs], stock[so:so + ss]
    wf, sf = bfsar.fwar_files(war), bfsar.fwar_files(swar)
    rep = {}
    for wi, name in mapping.items():
        now = bfsar.fwav_pcm(war[wf[wi][0]:wf[wi][0] + wf[wi][1]])
        loop = bool(now['loop'])
        if name is None:
            rep[wi] = bfsar.fwav_from_bwav(successor, entries[SILENCE_SOURCE]['wav'], gain=0.0, loop=loop)
            continue
        ref = bfsar.fwav_pcm(swar[sf[wi][0]:sf[wi][0] + sf[wi][1]])
        wav = entries[name]['wav']
        gain = bfsar.match_gain(ref['pcm'], bars.bwav_pcm(successor, wav)['pcm'], tol_db=1.0) * TRIM.get(name, 1.0)
        rep[wi] = bfsar.fwav_from_bwav(successor, wav, gain=gain, loop=loop)
    out = bytearray(data)
    out[co:co + cs] = bfsar.rebuild_fwar(war, rep)
    assert len(out) == len(data)
    return bytes(out)


def mute_mypage_startup(d):
    """myPage.bfsar with the applet's own opening sounds silenced in place, so opening the user
    page plays only HOME's decide sound, as on the successor."""
    s = bfsar.BFSAR(d)
    out = bytearray(d)
    warcs = {}
    for k, w in enumerate(s.warcs):
        o, n = s.file_offset(w['file'])
        warcs[k] = (o, bfsar.fwar_files(d[o:o + n]))
    for x in s.sounds:
        if x['name'] not in MYPAGE_STARTUP:
            continue
        for wa, wi in bfsar.wsd_waves(s.file_bytes(x['file']), x['wsd_index']):
            base, files = warcs[wa & 0xffffff]
            fo, fsz = files[wi]
            fo += base
            f = bfsar.fwav_pcm(d[fo:fo + fsz])
            for ch in f['chans']:
                if f['enc'] == 2:                                   # DSP-ADPCM: zero frames, zero history
                    n = -(-f['samples'] // 14) * 8
                    out[fo + ch['off']:fo + ch['off'] + n] = bytes(n)
                    pack_into('<Hhh', out, fo + ch['info'] + 32, 0, 0, 0)
                else:
                    n = (2 if f['enc'] == 1 else 1) * f['samples']
                    out[fo + ch['off']:fo + ch['off'] + n] = bytes(n)
    assert len(out) == len(d)
    return bytes(out)


# ---- overlay notifications (v247) --------------------------------------------------------------
# The overlay program (010000000000100C) plays its notification sounds from plain romfs files:
# sound/<name>.raw = 16-bit mono PCM at 48 kHz. Each is replaced by the successor's OverlayApplet
# sound for the same notification, matched to the stock file's loudness and kept at the stock byte
# length (shorter sounds padded with silence, longer ones faded out over the last 10 ms).
OVERLAY = {'infoAlarm': 'Ntf_Info_Alarm', 'infoCapture': 'Ntf_Info_Capture',
           'infoCondition': 'Ntf_Info_Condition', 'infoLHub': 'Ntf_Info_Condition_LHub',
           'infoPtcl': 'Ntf_Info_Condition_Ptcl', 'infoReactionError': 'Ntf_Info_Error',
           'infoTimer': 'Ntf_Info_Ptcl_Timer', 'infoTimerOver': 'Ntf_Info_Ptcl_TimerOver',
           'movieSaved': 'Ntf_Info_MovieSaved', 'movieStart': 'Ntf_Info_MovieStart'}
FADE = 480
# quick settings / overlay UI (v248): same treatment; the stock clicks are only 2-3 ms long, so a
# successor sound still audible past the stock length makes the file longer (until its last
# audible sample + 5 ms) instead of being cut.
OVERLAY_UI = {'btnFocus': 'Cmn_Btn_Cursor', 'focus_2': 'Cmn_Btn_Cursor', 'btnDecide': 'Cmn_Btn_Decide',
              'touchUnfocus': 'Cmn_Btn_Touch_Unselect', 'checkOn': 'Cmn_CheckBtn_Check',
              'checkOff': 'Cmn_CheckBtn_Uncheck', 'footerBack': 'Cmn_Shortcut_Cancel',
              'keyError': 'Cmn_Invalid_Key', 'batteryIn': 'Cmn_Hud_Battery_In',
              'batteryOut': 'Cmn_Hud_Battery_Out', 'slider_release': 'Cmn_Slider_MoveFinish',
              'slider_tickover': 'Cmn_SliderBtn_Cursor'}
AUDIBLE = 200


def overlay_raw(stock_raw, successor_bars, label, grow=False):
    import numpy as np
    ref = np.frombuffer(stock_raw, '<i2').astype(np.float64)
    w = bars.bwav_pcm(successor_bars, bars.by_name(successor_bars)[label]['wav'])
    assert w['rate'] == 48000 and len(w['pcm']) == 1, (label, w['rate'], len(w['pcm']))
    new = np.asarray(w['pcm'][0], np.float64)
    new = new * (bfsar.match_gain([ref], [new], tol_db=0.0) * TRIM.get(label, 1.0))
    n = len(ref)
    if grow:
        loud = np.nonzero(np.abs(new) > AUDIBLE)[0]
        if len(loud) and loud[-1] + 240 > n:
            n = min(len(new), loud[-1] + 240)
    if len(new) < n:
        new = np.concatenate([new, np.zeros(n - len(new))])
    elif len(new) > n:
        new = new[:n].copy()
        new[-FADE:] *= np.linspace(1.0, 0.0, FADE)
    return np.clip(np.round(new), -32768, 32767).astype('<i2').tobytes()

"""System sounds from the successor's sound archive.

NS1 sound archives keep their exact size (a size change of qlaunch.bfsar stops HOME from
starting, 2162-0002), so successor sounds replace NS1 waves in place: each one is re-encoded as
an FWAV, matched to the loudness of the stock wave it replaces, and the wave archive (FWAR) is
rebuilt at its original length.

QLAUNCH / MYPAGE: NS1 wave slot -> successor sound, chosen by function (the NS1 sound names that
use the slot are noted). None = silence.
"""
from struct import pack_into

from ..formats import bars, bfsar

SILENCE_SOURCE = 'Cmn_Btn_Cursor_Invalid'      # short successor sound, encoded at gain 0
MYPAGE_STARTUP = ('StartupMyPage', 'StartupMyPageContent')

# qlaunch.bfsar wave index -> successor sound
QLAUNCH = {
 # cursor / focus
 1: 'Cmn_Btn_Cursor',                 # SeBtnFocus, SeToggleBtnFocus, SeCheckboxFocus, SeRadioBtnFocus, SeSliderFocus, SeFooterFocus, SeFullLancherBtnFocus
 2: 'Cmn_UserIconBtn_Cursor',         # SeMypageBtnFocus, SeAccountFocus
 135: 'Cmn_NavBtn_Cursor',            # SeNaviFocus
 47: 'Cmn_NavBtn_Cursor',             # SeSetNaviFocus
 148: 'Cmn_HelpBtn_Cursor',           # SeHelpBtnFocus
 58: 'Cmn_Btn_Cursor',                # SeNtfBtnFocus
 # touch
 147: 'Cmn_Btn_Touch',                # SeTouch, SeTouchInner
 137: 'Cmn_Btn_Touch_Unselect',       # SeTouchUnfocus
 # decide / toggles
 139: 'Cmn_CheckBtn_Check',           # SeToggleBtnOn, SeCheckboxOn, SeRadioBtnOn, SeSelectCheck
 140: 'Cmn_CheckBtn_Uncheck',         # SeToggleBtnOff, SeCheckboxOff, SeSelectUncheck
 138: 'Cmn_SlotBtn_Decide_Repeat',    # SeBtnDecideRepeat
 143: 'Cmn_Invalid_Key',              # SeKeyError*
 144: 'Cmn_Shortcut_Cancel',          # SeFooterDecideBack, SeFooterDecideFinish
 59: 'Cmn_Btn_Decide',                # SeNtfBtnDecide
 # games
 4: 'Home_Btn_IconGame_Decide_Ounce', # SeGameIconDecide, SeFlcIconDecide
 5: 'Home_Btn_IconGame_Decide_Resume',# SeGameIconDecideSupend
 7: 'Home_Btn_IconGame_Card_Insert',  # SeGameIconCardInsert
 9: 'Home_Btn_IconGame_PhysicalCard_Insert',
 10: 'Home_Btn_IconGame_PhysicalCard_Eject',
 19: 'Cmn_GameIconBtn_Add',           # SeGameIconAdd
 27: 'Cmn_Scroll_Limit',              # SeGameIconLimit
 28: 'Cmn_SlideList_Float',           # SeFlcIconFloat, SeIconFloat
 29: 'Cmn_SlideList_Sink',            # SeFlcIconSink, SeIconSink
 30: 'Cmn_SlideList_Move',            # SeFlcIconMove, SeIconMove
 23: 'Flc_Btn_IconGame_Loaded',       # SeFlcIconLoaded(Inner)
 31: 'Flc_Group_Add', 32: 'Flc_Group_Delete',
 21: 'Home_Refresh_Out', 22: 'Home_Refresh_In',
 # HUD / system info
 24: 'Cmn_Hud_Battery_In',            # SeBatteryRateIn
 25: 'Cmn_Hud_Battery_Out',           # SeBatteryRateOut
 146: 'Cmn_Info_Dialog_In',           # SeDialogOpen
 54: 'Cmn_Info_Dialog_Highlight',     # SeDialogOpen_Accent
 44: 'Cmn_Info_Complete',             # SeSuccess, SeOptPointGet
 145: "'\x9d%9Cmn_Loading",                  # SeWaiting
 60: 'Cmn_Slide_LR',                  # SePage
 35: 'Ptcl_Info_On',                  # SeDialogParentalControllOn
 34: 'Ptcl_Info_GameLimitation',      # SeDialogPtclRating
 # lock screen launch / other launches
 119: 'Home_AppletBtn_Decide_Myp_UA', 130: 'Home_AppletBtn_Decide_Myp_UA',   # StartupMypage, EntMypage
 127: 'Home_AppletBtn_Decide_Vgc',    # StartupVgc, EntVgc
 131: 'Home_AppletBtn_Decide_Set',    # EntSet
 132: 'Home_AppletBtn_Decide_Album',  # EntAlbum
 133: 'Home_AppletBtn_Decide_Shop',   # EntShop
 71: 'Home_PressHome',                # SeUnlock, SeUnlockKeyL/R/Plus/Minus/Home (lock screen press)
 92: 'Cmn_CheckBtn_Check', 93: 'Cmn_CheckBtn_Uncheck',  # SeVgcBtnCard_Check/Uncheck
 # virtual game card
 96: 'Vgc_Card_Appear', 97: 'Vgc_Card_Appear_02', 98: 'Vgc_Card_Appear_03', 99: 'Vgc_Card_Appear_04',
 103: 'Vgc_Card_Eject',
 104: 'Vgc_Card_Move', 105: 'Vgc_Card_Move', 106: 'Vgc_Card_Move',
 107: 'Vgc_Paring_Fix',
 88: 'Vgc_Card_Loaded',               # SeVgcBtnCard_Loaded
 102: 'Vgc_Card_Insert_End',          # SeVgcCard_Insert
 11: 'Vgc_Card_Insert_Start',         # SeGameIconVgcInsert_Slide, SeVgcCard_Insert_Start ...
 94: 'Vgc_Card_Pile',                 # SeVgcCard_Overlap
}

# myPage.bfsar wave index (warc 0) -> successor sound; same choices as QLAUNCH for shared Se* names
MYPAGE = {
 0: 'Cmn_Btn_S_Cursor',            # SeFavoriteFocus
 1: 'Cmn_RegistBtn_Decide',        # SeFavoriteCheck
 2: 'Cmn_CheckBtn_Uncheck',        # SeFavoriteUncheck
 3: 'Cmn_Slide_LR',                # SePageNext
 4: 'Cmn_GameIconBtn_Cursor',      # SeGameFocus, SeFrdMeetPanelFocus
 5: 'Cmn_GameIconBtn_Decide',      # SeGameDecide, SeFrdMeetPanelDecide
 8: 'Home_Btn_IconGame_Cursor',    # SeGameIconFocus
 9: 'Cmn_Btn_Cursor',              # SeCardFocus_*
 10: 'Na_Info_Success',            # SeFrdDialogSuccess
 11: 'Cmn_Info_Dialog_Highlight',  # SeDialogOpen_Accent
 13: 'Cmn_NavBtn_Cursor',          # SeNaviFocus
 14: 'Cmn_SubActionBtn_Decide',    # SeNaviDecide, SeBtnDecide, SeAccountDecide
 15: 'Cmn_Btn_Touch_Unselect',     # SeTouchUnfocus
 16: 'Cmn_Btn_Cursor',             # SeBtnFocus, SeToggleBtnFocus, ...
 17: 'Cmn_SlotBtn_Decide_Repeat',  # SeBtnDecideRepeat
 18: 'Cmn_CheckBtn_Check',         # SeToggleBtnOn, SeCheckboxOn, ...
 19: 'Cmn_CheckBtn_Uncheck',       # SeToggleBtnOff, ...
 22: 'Cmn_Invalid_Key',            # SeKeyError*
 23: 'Cmn_Shortcut_Cancel',        # SeFooterDecideBack/Finish
 24: "'\x9d%9Cmn_Loading",         # SeWaiting (loop)
 25: 'Cmn_Info_Dialog_In',         # SeDialogOpen
 26: 'Cmn_UserIconBtn_Cursor',     # SeAccountFocus
 27: 'Cmn_Btn_Touch',              # SeTouch, SeTouchInner
 28: 'Cmn_HelpBtn_Cursor',         # SeHelpBtnFocus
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
        gain = bfsar.match_gain(ref['pcm'], bars.bwav_pcm(successor, wav)['pcm'], tol_db=1.0)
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
    new = new * bfsar.match_gain([ref], [new], tol_db=0.0)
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

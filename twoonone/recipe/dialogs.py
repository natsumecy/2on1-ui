"""Dialogs and bottom sheets."""
from struct import unpack_from


from ..formats import flyt, usd
from ..patches import background
from .common import LINE_ID, SHADE_ALPHA, SHADE_ID



DIALOG_RADIUS = 16.0 / 1.5                 # successor dialog corners: 16 px at 1080p (measured)


def dialog_radius(A, ctx):
    """(v250, v258) Dialog corners like the successor's: DBaseNml P_Base S_RoundRadius 5 -> 16 / 1.5. The
    successor's focused dialog button fill follows the dialog's corner, so the dialog button's
    fills (base, key-focus, press flashes) get the same radius (their inner corners sit under the
    cursor ring). Every program. The controller applet's own dialog base (CtrlDBase2, the help /
    disconnect dialogs) and its strap guide boards (CtrlGuideStrap*) get it on P_Base too (v258)."""
    n = 0
    r = usd.round_radius(DIALOG_RADIUS)
    for rel, f in A.items():
        if 'blyt/DBaseNml.bflyt' in f:
            f['blyt/DBaseNml.bflyt'] = usd.edit_layout(f['blyt/DBaseNml.bflyt'], {'P_Base': r})
            n += 1
        if 'blyt/BtnDialogNml.bflyt' in f:
            f['blyt/BtnDialogNml.bflyt'] = usd.edit_layout(
                f['blyt/BtnDialogNml.bflyt'], {k: r for k in ('P_BtnBase', 'P_BtnFocusKeyInv', 'P_BtnDecideKey', 'P_BtnTouch')})
            n += 1
        for k in ('blyt/CtrlDBase2.bflyt', 'blyt/CtrlGuideStrap.bflyt', 'blyt/CtrlGuideStrapForPalma.bflyt'):
            if k in f:
                f[k] = usd.edit_layout(f[k], {'P_Base': r})
                n += 1
    assert n >= 23, n


def sheet_dim_and_header_lines(A, ctx):
    """(v251) Leftovers found on screen: the bottom sheets' own dim (DBtmBaseNml P_DummyBgMask, the stock
    (10,20,30) at 180 like BgMask was) gets v240's successor dim; the controller applet's and My
    Page's dialog header lines (P_HeaderLine, palette 71 = main text, drawn black / white) and the
    cloud backup user lists' line overrides (71) go to LINE_ID. Every program."""
    nm = nl = 0
    for rel, f in A.items():
        k = 'blyt/DBtmBaseNml.bflyt'
        if k in f:
            ps = flyt.parts(f[k])
            m = next(q for t, q in ps if t == 'mat1')
            cnt = unpack_from('<H', m, 0)[0]
            for o in (o - 8 for o in unpack_from('<%dI' % cnt, m, 4)):
                if flyt.c_string(m, o) == 'P_DummyBgMask':
                    assert bytes(m[o + 40:o + 44]) == bytes([10, 20, 30, 180]), bytes(m[o + 40:o + 44])
                    m[o + 40:o + 44] = bytes([255, 255, 255, SHADE_ALPHA])
            f[k] = usd.edit_layout(flyt.rebuild(f[k], ps), {'P_DummyBgMask': usd.bind([SHADE_ID])})
            nm += 1
        for k in ('blyt/CtrlDCntInfo.bflyt', 'blyt/DialogHeaderNml.bflyt'):
            if k in f:
                f[k] = usd.edit_layout(f[k], {'P_HeaderLine': background._swap_ids(71, LINE_ID)})
                nl += 1
        for k in ('blyt/RdtCloudBackupSelectUser.bflyt', 'blyt/RdtCloudBackupSelectDownloadUser.bflyt'):
            if k in f:
                ps = flyt.parts(f[k])
                q = flyt.pane(ps, 'L_Line', ('prt1',))
                assert usd.remap_in_parts(q, lambda v: tuple(LINE_ID if x == 71 else x for x in v)) == 1
                f[k] = flyt.rebuild(f[k], ps)
                nl += 1
    assert nm >= 10 and nl >= 4, (nm, nl)

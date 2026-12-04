"""HOME round buttons: true circles and a press flash that stays inside the ring.

Shape panes whose S_RoundRadius exceeds half their size are not clamped by the shader
(only the cursor is), so P_Effect (72 px, radius 100) drew as a rounded square poking
out of the ring. Radius -> exactly half the size; the flash peak 1.18 -> 1.1.
"""
import struct

from ..formats import flyt, usd

PEAK_OLD, PEAK_NEW = 1.18, 1.10
BUTTONS = ('RdtBtnCtrl', 'RdtBtnLR', 'RdtBtnNtf', 'RdtBtnPow', 'RdtBtnPvr', 'RdtBtnSet', 'RdtBtnShop',
           'RdtBtnSplay', 'RdtBtnVgc', 'RdtBtnMyPage', 'RdtBtnFullLauncher')


def circles(lyt):
    """Clamp S_RoundRadius to half the size on round panes (>= 40 px); returns (layout, {pane: r})."""
    secs = flyt.parts(lyt)
    fix = {}
    for i, (t, p) in enumerate(secs):
        if t in ('pic1', 'pan1') and i + 1 < len(secs) and secs[i + 1][0] == 'usd1':
            r = usd.get(usd.parse(secs[i + 1][1]), 'S_RoundRadius')
            if not r:
                continue
            w, h = flyt.size(p)
            half = min(w, h) / 2
            if r[0] > half + 1e-3 and half >= 20:          # round buttons only (skip thin bars)
                fix[flyt.pane_name(p)] = half
    if not fix:
        return lyt, {}
    return usd.edit_layout(lyt, {n: usd.round_radius(h) for n, h in fix.items()}), fix


def effect_peak(anim):
    """Every float 1.18 in the animation -> 1.1 (the flash scale keys)."""
    d = bytearray(anim)
    old = struct.pack('<f', PEAK_OLD)
    i = d.find(old)
    while i >= 0:
        struct.pack_into('<f', d, i, PEAK_NEW)
        i = d.find(old, i + 4)
    return bytes(d)

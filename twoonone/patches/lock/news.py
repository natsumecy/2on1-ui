"""Lock screen news back (the theme pushed the news column off screen), news cards with rounded corners."""

from ...formats import flyt, usd


STOCK_EN_REL = '0100000000001000/romfs/lyt/Entrance.szs'
MOVED = ('N_CntRMain', 'L_BtnSystemApplet', 'L_BtnSystemAppletLock', 'L_BtnResume', 'N_CntL', 'N_News', 'L_BtnNtf')

def restore(theme, stock):
    sp = {flyt.c_string(p, 4): bytes(p) for t, p in flyt.sections(stock) if t in ('pan1', 'prt1')}
    parts = flyt.parts(theme); done = set()
    for t, p in parts:
        n = flyt.c_string(p, 4) if t in ('pan1', 'prt1') else None
        if n in MOVED: p[36:48] = sp[n][36:48]; done.add(n)
    assert done == set(MOVED), set(MOVED) - done
    return flyt.rebuild(theme, parts)

R_IMG, R_INNER, R_FOCUS = 10.0, 12.0, 16.0          # inner = focus - 4 (HOME icon rule)
CARDS = ('EntBtnNtfLock', 'EntBtnNtf', 'EntBtnSpecialNtf', 'EntBtnSpecialNtfLock')
def round_card(lyt):
    names = {flyt.c_string(p, 4) for t, p in flyt.sections(lyt) if t in ('pic1', 'pan1')}
    rr = lambda r: (lambda e: usd.setkey(e, 'S_RoundRadius', 2, [r]))
    want = {n: rr(R_IMG) for n in ('P_BtnBase', 'P_BtnFocusKeyInv', 'P_Blank', 'P_Loading', 'P_Image', 'P_Mask',
                                   'P_BtnDecideKey', 'P_BtnTouch', 'P_ImageEffect')}
    want.update({'P_InnerCursor': rr(R_INNER), 'N_BtnFocusKey': rr(R_FOCUS)})
    return usd.edit_layout(lyt, {k: v for k, v in want.items() if k in names})

def news_app_card(lyt):
    """News app NtfBtnSquareList: theme rounded the card to 14 but left cursor/inner frame square"""
    rr = lambda r: (lambda e: usd.setkey(e, 'S_RoundRadius', 2, [r]))
    return usd.edit_layout(lyt, {'P_BtnDecideKey': rr(14.0), 'P_BtnTouch': rr(14.0),
                               'P_InnerCursor': rr(16.0), 'N_BtnFocusKey': rr(20.0)})

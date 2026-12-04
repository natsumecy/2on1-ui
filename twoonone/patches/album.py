"""Album thumbnails (PvrThumb) rounded like the HOME game icons: picture 8, inner frame 10,
focus 14 (the programs' cursor radius)."""
from ..formats import usd

R_PICTURE, R_INNER, R_FOCUS = 8.0, 10.0, 14.0
PICTURE_PANES = ('P_BtnShdw', 'P_BtnImageBaseInv', 'P_Picture', 'P_Loading', 'P_BgMask',
                 'P_BtnDecideKey', 'P_BtnTouch')


def thumb(lyt):
    edits = {n: usd.round_radius(R_PICTURE) for n in PICTURE_PANES}
    edits['P_InnerCursor'] = usd.round_radius(R_INNER)
    edits['N_BtnFocusKey'] = usd.round_radius(R_FOCUS)
    return usd.edit_layout(lyt, edits)

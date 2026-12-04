"""Decide (press) animations of the HOME navigation buttons in the successor's style.

Each button's icon becomes a texture atlas of frames (64 x 64 cells, the first one the static
icon); one picture pane per frame is switched with FLVI step keys inside <button>_Effect, and
the button's own panes get the successor's scale / rotation curves. Frames are drawn with numpy
from the icon alphas the build renders from the successor's icon images.

news: page unrolling (RdtBtnNtf)       shop: bag swings and fills (RdtBtnShop)
album: photos fan out (RdtBtnPvr)      splay: share waves (RdtBtnSplay)
ctrl: controller tilt (RdtBtnCtrl)     vgc: card slides (RdtBtnVgc)
power: ring and bar (RdtBtnPow)        gear: settings gear spins (RdtBtnSet)
common: curves, frame cells, visibility keys, the enlarged BC3 texture (shared by all of them)
"""

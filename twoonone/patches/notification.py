"""News (Notification.szs): rounded news cards and the News header.

Card (NtfBtnSquareList): radius 14 on the card, its background and the thumbnail. The thumbnail
group moves in front of the title background and the thumbnail grows down by 1/8 of its height
over the title plate (UVs keep the image's own coordinates down to the seam), so the rounded
thumbnail and the rounded title plate overlap and close the inner corners; a square seam strip
(P_NameSeam) under the title covers the junction. The display-mode animation (ModeFilter) keeps
the same overlap in every mode.

Header (TextH1Ntf): the News icon from the top half of its two-cell texture, the small badge
hidden.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

RADIUS = 14.0
OVERLAP = 0.125
THUMBS = ('P_Image', 'P_ImageExpired')


def _subtree_end(parts, i):
    p = i + 1
    if parts[p][0] == 'usd1':
        p += 1
    if parts[p][0] != 'pas1':
        return p
    depth, p = 1, p + 1
    while depth:
        depth += (parts[p][0] == 'pas1') - (parts[p][0] == 'pae1')
        p += 1
    return p


def card(lyt):
    parts = flyt.parts(lyt)
    for name in THUMBS:
        p = flyt.pane(parts, name, ('pic1',))
        x, y, z = flyt.translate(p)
        w, h = flyt.size(p)
        assert p[1] == 8 and abs(h - 201.375) < 1e-6
        extra = h * OVERLAP
        flyt.set_translate(p, x, y - extra, z)
        flyt.set_size(p, w, h + extra)
        for pos in (flyt.UVS + 20, flyt.UVS + 28):              # bottom-left / bottom-right v
            pack_into('<f', p, pos, 1 + extra / h)
    bg = flyt.find(parts, 'pic1', 'P_Bg')
    n = flyt.find(parts, 'pan1', 'N_Image')
    end = _subtree_end(parts, n)
    block = parts[n:end]
    del parts[n:end]
    parts[bg:bg] = block
    bg = flyt.find(parts, 'pic1', 'P_Bg')
    seam = bytearray(parts[bg][1])
    seam[:4] = bytes.fromhex('0104ff05')
    flyt.set_name(seam, 'P_NameSeam')
    flyt.set_translate(seam, 0.0, -43.0, 0.0)
    flyt.set_size(seam, 358.0, 24.0)
    assert parts[bg + 1][0] == 'usd1'
    parts[bg + 2:bg + 2] = [('pic1', seam), ('usd1', bytearray(parts[bg + 1][1]))]
    edits = {n: usd.round_radius(RADIUS) for n in ('P_BtnCardBase', 'P_BtnCardBaseInv', 'P_Bg') + THUMBS}
    edits['P_NameSeam'] = usd.round_radius(0.0)
    return usd.edit_layout(flyt.rebuild(lyt, parts), edits, paired=True)


def mode_filter(anim):
    """NtfBtnSquareList_ModeFilter: thumbnail y / height keys with the same overlap."""
    d = bytearray(anim)
    pai, table, ents = flan.entries(anim)
    for e in ents:
        if flan.entry_name(e) not in THUMBS:
            continue
        at = anim.find(e)
        o = next(o for o in unpack_from('<%dI' % e[28], e, 32) if e[o:o + 4] == b'FLPA')
        curves = {}
        for c in unpack_from('<%dI' % e[o + 4], e, o + 8):
            b = o + c
            _, tg, typ, nk = unpack_from('<BBHH', e, b)
            curves[tg] = [at + b + 12 + 12 * k + 4 for k in range(nk)]
        for yo, ho in zip(curves[flan.TY], curves[flan.H]):
            y, h = unpack_from('<f', d, yo)[0], unpack_from('<f', d, ho)[0]
            pack_into('<f', d, yo, y - h * OVERLAP)
            pack_into('<f', d, ho, h + h * OVERLAP)
    return bytes(d)


def header(lyt):
    parts = flyt.parts(lyt)
    icon = flyt.pane(parts, 'P_PictNtf_00', ('pic1',))
    flyt.set_uvs(icon, 0, 0, 1, 0, 0, .5, 1, .5)
    badge = flyt.pane(parts, 'P_PictNtf_01', ('pic1',))
    badge[0] &= ~1
    badge[2] = 0
    # the icon's user data is unchanged but written in the paired layout like the other edits
    return usd.edit_layout(flyt.rebuild(lyt, parts), {'P_PictNtf_00': lambda e: e}, paired=True)


# ---- News header icon (EntIcoNews_00^s, 42 x 83 = the icon twice, cells 41.5 apart) drawn from the
# successor's news icon (the user's own dump, inputs ns2-nav), its 54 x 52 box scaled to 39 px wide

ICON_TEX = 'EntIcoNews_00^s'
ICON_W, ICON_H = 42, 83
ICON_SPAN = 39.0                         # icon width in the cell (x 1..40)
ICON_CENTRES = ((20.5, 21.0), (20.5, 62.5))


def header_icon_alpha(png_path, ss=8):
    import numpy as np
    from PIL import Image
    src = np.asarray(Image.open(png_path).convert('RGBA'))[..., 3]
    ys, xs = np.nonzero(src > 127)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    s = ICON_SPAN / (x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    img = Image.fromarray(src)
    out = np.zeros((ICON_H * ss, ICON_W * ss))
    for ox, oy in ICON_CENTRES:
        # output (u, v) in ss-scaled pixels -> source x = cx + (u / ss - ox) / s
        k = 1 / (s * ss)
        m = (k, 0, cx - ox / s, 0, k, cy - oy / s)
        out = np.maximum(out, np.asarray(img.transform((ICON_W * ss, ICON_H * ss), Image.AFFINE, m, Image.BICUBIC), float))
    return (out.reshape(ICON_H, ss, ICON_W, ss).mean((1, 3)) + 0.5).astype(np.uint8)


def header_icon(b, png_path):
    import numpy as np
    from ..formats import bntx, texcodec
    a = header_icon_alpha(png_path)
    h, w = a.shape
    pad = np.zeros((-(-h // 4) * 4, -(-w // 4) * 4), np.uint8)
    pad[:h, :w] = a
    bh = bntx.texture(b, ICON_TEX)['layout'] & 7
    return bntx.repack(b, {ICON_TEX: (texcodec.bc4(pad, 1 << bh), w, h, bh, None, None)})

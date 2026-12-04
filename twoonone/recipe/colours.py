"""Colours: the system palette, backgrounds, lines, cards, online green, dim overlay."""
import logging
from struct import pack, pack_into, unpack_from

import numpy as np

from ..formats import bntx, flyt, usd
from ..patches import accent, background, online_dot, ring_glow
from .common import BG_SELECT, HOME, HOME_COMMON, LINE_ID, LOCK_TEXEL, MYPAGE, RING_TEX, SHADE_ALPHA, SHADE_ID

log = logging.getLogger(__name__)


def part_accent_overrides(A, ctx):
    """(v169) Accent colour overrides inside part (prt1) instances; online dots without flagEx 06."""
    for rel in sorted(A):
        f = A[rel]
        for k, v in list(f.items()):
            if k.endswith('.bflyt'):
                f[k] = accent.remap_parts(v)
        if rel == MYPAGE:
            for lyt in ('blyt/FrdBtnList.bflyt', 'blyt/MypBtnPresence.bflyt'):
                parts = [(t, bytearray(p)) for t, p in flyt.sections(f[lyt])]
                for t, p in parts:
                    if t == 'pic1' and flyt.c_string(p, 4) in ('P_OnlineRing', 'L_OnlineDot', 'L_AvatarDot'):
                        p[3] = 1
                f[lyt] = flyt.rebuild(f[lyt], parts)


ONLINE_GREEN = online_dot.ONLINE_GREEN


LIME_IDS = (22, 25, 55, 57, 116)                      # NS1 palette entries drawn lime (180, 255, 0)


GREEN_PANES = {MYPAGE: [('blyt/FrdBtnList.bflyt', 'T_SubInfo'), ('blyt/FrdBtnList.bflyt', 'P_Color'),
                        ('blyt/MypBtnPresence.bflyt', 'T_Online'), ('blyt/MypBtnPresencePlate.bflyt', 'T_Online'),
                        ('blyt/FrdCntInvititerStatus.bflyt', 'T_Online')]}


FULL_FOCUS_GAP = 4.0          # like game icons: focus = content + 8


def _green(lyt, pane):
    """Lime palette slots of `pane` -> unbound, its material white -> the online dot's green."""
    ps = flyt.parts(lyt)
    idx = next(i for i, (t, p) in enumerate(ps) if t in flyt.PANE_TAGS and flyt.pane_name(p) == pane)
    t, p = ps[idx]
    mi = unpack_from('<H', p, 92 if t == 'pic1' else 80)[0]
    name, off = flyt.materials(ps)[mi]
    assert name == pane, (name, pane)
    mat = next(q for tt, q in ps if tt == 'mat1')
    mat[off + 40:off + 44] = ONLINE_GREEN
    out = flyt.rebuild(lyt, ps)

    def fn(e):
        for key in ('C_W', 'C_B'):
            v = usd.get(e, key)
            if v:
                usd.setkey(e, key, usd.INT, [0 if x in LIME_IDS else x for x in v])
        return e
    return usd.edit_layout(out, {pane: fn})


def online_green_and_launcher_ring(A, ctx):
    """(v212) Online texts in the dot's green; All Software cursor ring 4 px off the focused circle."""
    for rel, items in GREEN_PANES.items():
        for k, pane in items:
            A[rel][k] = _green(A[rel][k], pane)
    f = A[HOME]
    k = 'blyt/RdtBtnFullLauncher.bflyt'
    ps = flyt.parts(f[k])
    base = flyt.pane(ps, 'P_PictBase', ('pic1',))
    focused = 172.0 * unpack_from('<f', base, flyt.SCALE)[0]          # Active: base 160 -> 172
    fk = flyt.pane(ps, 'N_BtnFocusKey', ('pan1',))
    fs = unpack_from('<f', fk, flyt.SCALE)[0]
    focus = (focused + 2 * FULL_FOCUS_GAP) / fs
    flyt.set_size(fk, focus, focus)
    ring = flyt.pane(ps, 'P_NavRing', ('pic1',))
    s = (focus + 2 * (ring_glow.OUT + ring_glow.PAD)) * (256 - 2) / 256
    flyt.set_size(ring, s, s)
    f[k] = usd.edit_layout(flyt.rebuild(f[k], ps), {'N_BtnFocusKey': usd.round_radius((focus + 10) / 2)})
    f['timg/__Combined.bntx'] = ring_glow.replace_cells(f['timg/__Combined.bntx'], RING_TEX,
                                                        [(256, 0, 256, ring_glow.halo(256, focus))])


def online_counts_green(A, ctx):
    """(v226) Online counts in the dot's green: the HOME avatar's online-friend number and the My Page
    nav subtitle "Online: n" (their lime comes from part-instance overrides; patches.online_dot).
    (v226 also tried the footer divider via FooterAll_In - the settings do not play it; v227.)"""
    f = A[HOME]
    k = 'blyt/RdtBtnMyPage.bflyt'
    f[k] = online_dot.count_digits(f[k], ('L_Num_00', 'L_Num_01', 'L_Num_02'), LIME_IDS)
    f = A[MYPAGE]
    f['blyt/MypNav.bflyt'] = online_dot.unbind_override(f['blyt/MypNav.bflyt'], 'L_BtnFrdList', LIME_IDS)
    f['blyt/BtnNav_Root.bflyt'] = online_dot.material_white(f['blyt/BtnNav_Root.bflyt'], 'T_Sub')


def applet_backgrounds(A, ctx):
    """(v233) Applet backgrounds on the successor greys: every BgNml / BgNav_Root / SystemAppletFader
    still bound to NS1's 45 / 235 grey gets HOME's Bg recipe (28 / 235), every BgPlate on 70 / 240
    gets HOME's pill recipe (43 / 244) (patches.background applet_grey)."""
    for rel in sorted(A):
        f = A[rel]
        for name, panes in background.APPLET_BG.items():
            if name in f:
                f[name], _ = background.applet_grey(f[name], panes)


def leave_fader(A, ctx):
    """(v235) Leaving an applet: qlaunch's colour fader shows the successor background (frames 0 and 3
    of SystemColorFader_Color were NS1's grey and a fixed light grey; patches.background color_fader)."""
    f = A[HOME_COMMON]
    f['blyt/SystemColorFader.bflyt'], f['anim/SystemColorFader_Color.bflan'] = background.color_fader(
        f['blyt/SystemColorFader.bflyt'], f['anim/SystemColorFader_Color.bflan'])


def online_zero_grey(A, ctx):
    """(v236) My Page nav "Online: 0" in the successor's sub-text grey instead of a dark green
    (patches.online_dot zero_override / zero_anim)."""
    f = A[MYPAGE]
    f['blyt/MypNav.bflyt'] = online_dot.zero_override(f['blyt/MypNav.bflyt'], 'L_BtnFrdList')
    f['anim/BtnNav_Root_SubText.bflan'] = online_dot.zero_anim(f['anim/BtnNav_Root_SubText.bflan'])


PLATE_ID = 13                              # unused by every stock layout: successor BgPlate


def palette_backgrounds(A, ctx):
    """(v239, v243) Every system program reads the system palette (color_table), so the backgrounds no longer need the
    palette 8 x vertex (235,235,232) approximation (a 1-3 step tint): panes drawn that way go back to
    palette 5 (= successor Bg 28 / 235) with white vertices, the HOME nav pill and BgPlate
    (palette 11 x 244) move to PLATE_ID (= successor BgPlate 46 / 244), and qlaunch's colour fader
    follows. (v239 did qlaunch only; v243 found the other programs read the palette too.)"""
    bg_vtx, plate_vtx = bytes(background.BG_VTX), bytes(background.PILL_VTX)
    n = {'bg': 0, 'plate': 0}
    for rel, f in A.items():
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            ps = flyt.parts(v)
            hit = False
            for i, (t, q) in enumerate(ps):
                if t != 'pic1' or i + 1 >= len(ps) or ps[i + 1][0] != 'usd1':
                    continue
                vtx = bytes(q[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 3])
                ents = usd.parse(ps[i + 1][1])
                cw = usd.get(ents, 'C_W') or []
                if vtx == bg_vtx and background.BG_ID in cw:
                    old, new, kind = background.BG_ID, 5, 'bg'
                elif vtx == plate_vtx and background.PILL_ID in cw:
                    old, new, kind = background.PILL_ID, PLATE_ID, 'plate'
                else:
                    continue
                for c in range(4):
                    q[flyt.VERTEX_COLORS + 4 * c:flyt.VERTEX_COLORS + 4 * c + 3] = b'\xff\xff\xff'
                ps[i + 1] = ('usd1', usd.build(background._swap_ids(old, new)(ents)))
                n[kind] += 1
                hit = True
            if hit:
                f[k] = flyt.rebuild(v, ps)
    assert n['bg'] >= 8 and n['plate'] >= 3, n
    c = A[HOME_COMMON]
    c['blyt/SystemColorFader.bflyt'] = usd.edit_layout(c['blyt/SystemColorFader.bflyt'],
                                                        {'P_Capture': background._swap_ids(background.BG_ID, 5)})
    a = bytearray(c['anim/SystemColorFader_Color.bflan'])
    key = pack('<f', float(background.BG_VTX[0]))
    assert a.count(key) == 12 * 3, a.count(key)
    c['anim/SystemColorFader_Color.bflan'] = bytes(a).replace(key, pack('<f', 255.0))


def dim_overlay(A, ctx):
    """(v240, v243) The dim overlay behind dialogs (BgMask P_Mask, a fixed material colour (10,20,30) at alpha 180
    in both themes) is bound to SHADE_ID. A C_W binding brings the palette RGB only (its alpha is
    ignored: v240 tried (0,0,13) with per-theme alpha and got an opaque overlay), so the material keeps
    one alpha (SHADE_ALPHA, the successor's dark strength) and the palette colour differs per theme
    so that the successor's results come out over its backgrounds: 28 -> (8,8,18), 235 -> 156.
    (Palette 15, used in v240, also feeds the toggle knob's drop shadow.) Every program."""
    n = 0
    for rel, f in A.items():
        if 'blyt/BgMask.bflyt' not in f:
            continue
        lyt = f['blyt/BgMask.bflyt']
        ps = flyt.parts(lyt)
        m = next(q for t, q in ps if t == 'mat1')
        cnt = unpack_from('<H', m, 0)[0]
        offs = [o - 8 for o in unpack_from('<%dI' % cnt, m, 4)]
        o = next(o for o in offs if flyt.c_string(m, o) == 'P_Mask')
        assert bytes(m[o + 40:o + 44]) == bytes([10, 20, 30, 180]), bytes(m[o + 40:o + 44])
        m[o + 40:o + 44] = bytes([255, 255, 255, SHADE_ALPHA])
        lyt = flyt.rebuild(lyt, ps)
        f['blyt/BgMask.bflyt'] = usd.edit_layout(lyt, {'P_Mask': usd.bind([SHADE_ID])})
        n += 1
    assert n >= 3, n


def divider_lines(A, ctx):
    """(v242, v243) Divider lines in the successor's FgLine: Line_Root's P_Line was palette 12 (sub text) at pane
    alpha 70, the dialog / plate / select-box instances override it with palette 74 - both
    translucent greys (85 measured in a dialog where the successor shows an opaque 108). Line_Root
    becomes opaque on LINE_ID and the overrides follow. Text colours change in color_table.
    Every program."""
    n = 0
    for rel, f in A.items():
        if 'blyt/Line_Root.bflyt' in f:
            lyt = f['blyt/Line_Root.bflyt']
            ps = flyt.parts(lyt)
            q = flyt.pane(ps, 'P_Line')
            assert q[2] == 70, q[2]
            q[2] = 255
            lyt = flyt.rebuild(lyt, ps)
            f['blyt/Line_Root.bflyt'] = usd.edit_layout(lyt, {'P_Line': background._swap_ids(12, LINE_ID)})
            n += 1
        for k in ('blyt/LinePlateDlg.bflyt', 'blyt/LinePlate.bflyt', 'blyt/LineSelBox.bflyt'):
            if k not in f:
                continue
            ps = flyt.parts(f[k])
            c = sum(usd.remap_in_parts(q, lambda v: tuple(LINE_ID if x == 74 else x for x in v))
                    for t, q in ps if t == 'prt1')
            assert c >= 1, (rel, k)
            f[k] = flyt.rebuild(f[k], ps)
    assert n >= 6, n


def other_lines(A, ctx):
    """(v243) The remaining lines go to LINE_ID, opaque: the header
    and footer lines (palette 9 / 71, now 224 where the successor draws 108), the settings column
    divider (LineVertical, palette 12 at alpha 70) and nav separators (P_NavSep0, palette 12), and
    the bottom-sheet header lines (palette 71). Measured selected states: palette 6 (settings / My
    Page nav focus, drawn at ~0.87) and 83 (dialog button focus, ~0.86) are set so the results are
    the successor's BgSelect (color_table)."""
    targets = {'blyt/LineVertical.bflyt': ('P_Line', 12), 'blyt/LineHeader_Root.bflyt': ('P_Line', 9),
               'blyt/LineFooter.bflyt': ('P_Line', None), 'blyt/DBtmHeaderNml.bflyt': ('P_Line', 71),
               'blyt/DBtmHeaderSub.bflyt': ('P_Line', 71)}
    n = 0
    for rel, f in A.items():
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            want = targets.get(k)
            ps = flyt.parts(v)
            hit = False
            for i, (t, q) in enumerate(ps):
                if t != 'pic1' or i + 1 >= len(ps) or ps[i + 1][0] != 'usd1':
                    continue
                name = flyt.c_string(q, 4)
                if want and name == want[0]:
                    pass
                elif name == 'P_NavSep0':
                    pass
                else:
                    continue
                ents = usd.parse(ps[i + 1][1])
                ps[i + 1] = ('usd1', usd.build(usd.setkey(ents, 'C_W', usd.INT, [LINE_ID, 0, 0, 0])))
                q[2] = 255
                n += 1
                hit = True
            if hit:
                f[k] = flyt.rebuild(v, ps)
    assert n >= 10, n


CARD_ID = 95                               # unused, black in both themes: successor BgFill (cards)


GREEN_ID = 22                              # unused lime entry: successor online green per theme


CARD_PANES = {'blyt/FrdBtnList.bflyt': ('P_BtnCardBase', 'P_OnlineRing', 'P_BgText', 'P_NameSeam'),
              'blyt/SetBtnCardPlayer.bflyt': ('P_BtnCardBase', 'P_BgName'),
              'blyt/SetBtnCardPlayerOrder.bflyt': ('P_BtnCardBase', 'P_BgName')}


def _cw_only(payload, fn):
    """Like usd.remap_in_parts, C_W only."""
    from struct import pack_into as P
    n, o = 0, payload.find(b'usd1')
    while o >= 0:
        size = unpack_from('<I', payload, o + 4)[0]
        body = bytes(payload[o + 8:o + size])
        try:
            ents = usd.parse(body)
        except Exception:
            ents = []
        for j, (name, typ, vals) in enumerate(ents):
            if name == 'C_W' and typ == usd.INT:
                new = tuple(fn(tuple(vals)))
                if new != tuple(vals):
                    e = 4 + 12 * j
                    P('<%di' % len(new), payload, o + 8 + e + unpack_from('<I', body, e + 4)[0], *new)
                    n += 1
        o = payload.find(b'usd1', o + 4)
    return n


def cards_and_green(A, ctx):
    """(v245) Friend cards (and the settings user cards made like them in v205) in the successor's BgFill:
    palette 31 seen through the material black alpha 0x50 (44 / 241 measured, successor 68 / 254)
    -> CARD_ID, opaque. The online green follows the theme like the successor's (FgOnlineText):
    every pane drawn with the fixed ONLINE_GREEN (material white or vertex colour, its lime slots
    unbound) gets white and GREEN_ID in its unbound C_W slots; color_table sets both."""
    from struct import pack as P
    green = bytes(ONLINE_GREEN[:3])
    nc = ng = 0
    for rel, f in A.items():
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            ps = flyt.parts(v)
            if not any(t == 'mat1' for t, _ in ps):
                continue
            hit = False
            cards = CARD_PANES.get(k, ())
            mats = flyt.materials(ps)
            mat1 = next((q for t, q in ps if t == 'mat1'), None)
            green_mats = {mi for mi, (name, off) in enumerate(mats) if bytes(mat1[off + 40:off + 43]) == green}
            for mi in green_mats:
                off = mats[mi][1]
                mat1[off + 40:off + 43] = b'\xff\xff\xff'
                hit = True
            for i, (t, q) in enumerate(ps):
                if t == 'prt1':
                    o = q.find(b'pic1')
                    if o >= 0 and green_mats and unpack_from('<H', q, o + 8 + flyt.MATERIAL)[0] in green_mats:
                        ng += _cw_only(q, lambda vals: tuple(GREEN_ID if x == 0 else x for x in vals))
                        hit = True
                    continue
                if t not in ('pic1', 'txt1'):
                    continue
                name = flyt.c_string(q, 4)
                has_usd = i + 1 < len(ps) and ps[i + 1][0] == 'usd1'
                mi = unpack_from('<H', q, flyt.MATERIAL if t == 'pic1' else 80)[0]
                vgreen = t == 'pic1' and bytes(q[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 3]) == green
                if (mi in green_mats or vgreen) and has_usd:
                    if vgreen:
                        for c in range(4):
                            q[flyt.VERTEX_COLORS + 4 * c:flyt.VERTEX_COLORS + 4 * c + 3] = b'\xff\xff\xff'
                    ents = usd.parse(ps[i + 1][1])
                    cw = usd.get(ents, 'C_W') or [0, 0, 0, 0]
                    ps[i + 1] = ('usd1', usd.build(usd.setkey(ents, 'C_W', usd.INT, [GREEN_ID if x == 0 else x for x in cw])))
                    ng += 1
                    hit = True
                elif name in cards and has_usd:
                    ents = usd.parse(ps[i + 1][1])
                    if 31 not in (usd.get(ents, 'C_W') or []):
                        continue
                    ps[i + 1] = ('usd1', usd.build(background._swap_ids(31, CARD_ID)(ents)))
                    if name == 'P_BtnCardBase':
                        off = mats[mi][1]
                        assert mat1[off + 39] == 0x50, (rel, k, mat1[off + 36:off + 40])
                        mat1[off + 39] = 0xff
                    nc += 1
                    hit = True
            if hit:
                f[k] = flyt.rebuild(v, ps)
    # My Page nav "Online: n": the instance override binds T_Sub (BtnNav_Root's material, now white)
    nav = A[MYPAGE]['blyt/MypNav.bflyt']
    ps = flyt.parts(nav)
    q = flyt.pane(ps, 'L_BtnFrdList', ('prt1',))
    assert _cw_only(q, lambda vals: tuple(GREEN_ID if x == 0 else x for x in vals)) == 1
    A[MYPAGE]['blyt/MypNav.bflyt'] = flyt.rebuild(nav, ps)
    a = A[MYPAGE]['anim/BtnNav_Root_SubText.bflan']
    for c in green:
        key = P('<f', float(c))
        assert a.count(key) >= 2, (c, a.count(key))
        a = a.replace(key, P('<f', 255.0))
    A[MYPAGE]['anim/BtnNav_Root_SubText.bflan'] = a
    log.info('v245 cards %d green panes %d', nc, ng)
    assert nc >= 6 and ng >= 6, (nc, ng)


SEP_FADE_ROWS = 20                         # NavBg_03^d rows of the fade (mirrored: both ends of the line)


# successor dividers (measured, 1080p / 1.5): settings-like screens x 426, top 89; the software
# options x 485, top 111; both end on the footer line (645). Ours: x 409 / 479, 93..639.
SEP_FIX = {'blyt/BaseTop.bflyt': (17.0, 556.0), 'blyt/OptBaseTop.bflyt': (6.0, 534.0)}


def divider_fade(A, ctx):
    """(v244, v254) Dividers like the successor's. The nav / content separators added by flat_nav
    (P_NavSep<n>) use a copy of P_NavBg's material with its soft-ended texture NavBg_03^d, whose alpha
    left the line at ~0.23 (46 measured over 28 where the successor draws an opaque 108). NavBg_03^d
    (only drawn by P_NavBg, which carries the page colour, and by the separators) becomes opaque with
    the successor's ease-out fade over its last rows. Where it cannot (Flaunch, whose NavBg_03^d is
    used for something else, and programs without it) the separators take the plain White1x1^r
    (v244), so LINE_ID shows as is. The settings / options column dividers move to the successor's
    place and reach the footer line. The software options panel (Option BgPlate) takes the dialog
    colour like the successor's (palette 44)."""
    n = {'tex': 0, 'sep': 0, 'fix': 0}
    for rel, f in A.items():
        b = f.get('timg/__Combined.bntx')
        flaunch = rel.endswith('/Flaunch.szs')
        has_tex = b is not None and any(t['name'] == 'NavBg_03^d' for t in bntx.textures(b))
        if has_tex and not flaunch:
            t = bntx.texture(b, 'NavBg_03^d')
            w, h = t['w'], t['h']
            col = np.full(h, 255.0)
            for r in range(SEP_FADE_ROWS):
                x = (r + 0.5) / SEP_FADE_ROWS
                col[h - 1 - r] = 255.0 * (1 - (1 - x) ** 1.8)
            a = np.repeat(np.round(col).astype(np.uint8)[:, None], w, axis=1)
            bh = t['layout'] & 7
            f['timg/__Combined.bntx'] = bntx.repack(b, {'NavBg_03^d': (bntx.swizzle(a.tobytes(), w, h, 1, 1 << bh), w, h, bh, None, None)})
            n['tex'] += 1
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            ps = flyt.parts(v)
            hit = False
            names = [m for m, _ in flyt.materials(ps)] if b'P_NavSep' in v else []
            if 'P_NavSep' in names:
                mi = names.index('P_NavSep')
                e = flyt.material_entry(ps, mi)
                tex = flyt.texture_names(ps)[unpack_from('<H', e, 44)[0]]
                assert tex.startswith('NavBg') or tex == 'White1x1^r', (rel, k, tex)
                plain = flyt.add_texture(ps, 'White1x1^r')        # kept in the list where faded too (v244)
                pack_into('<H', e, 44, flyt.add_texture(ps, 'NavBg_03^d') if has_tex and not flaunch else plain)
                flyt.set_material(ps, mi, e)
                hit = True
                n['sep'] += 1
            if k in SEP_FIX:
                dx, hgt = SEP_FIX[k]
                for t_, q in ps:
                    if t_ == 'pic1' and flyt.c_string(q, 4) == 'P_NavSep0':
                        x, y, z = flyt.translate(q)
                        _, h0 = flyt.size(q)
                        flyt.set_translate(q, x + dx, y - 6.0, z)
                        flyt.set_size(q, 1.0, hgt)
                        hit = True
                        n['fix'] += 1
            if hit:
                f[k] = flyt.rebuild(v, ps)
    o = A['0100000000001000/romfs/lyt/Option.szs']
    o['blyt/BgPlate.bflyt'] = usd.edit_layout(o['blyt/BgPlate.bflyt'], {'P_PlateBg': background._swap_ids(PLATE_ID, 44)})
    log.info('v254 %s', n)
    assert n['tex'] >= 8 and n['sep'] >= 20 and n['fix'] >= 3, n


def option_header_line(A, ctx):
    """(v255) The software options header line (OptMain L_Line override,
    palette 71) goes to LINE_ID, and its column divider starts under that header (y 134 instead of
    99, the header line is at 129) and ends at 645 like the successor's."""
    o = A['0100000000001000/romfs/lyt/Option.szs']
    ps = flyt.parts(o['blyt/OptMain.bflyt'])
    q = flyt.pane(ps, 'L_Line', ('prt1',))
    assert usd.remap_in_parts(q, lambda v: tuple(LINE_ID if x == 71 else x for x in v)) == 1
    o['blyt/OptMain.bflyt'] = flyt.rebuild(o['blyt/OptMain.bflyt'], ps)
    ps = flyt.parts(o['blyt/OptBaseTop.bflyt'])
    q = flyt.pane(ps, 'P_NavSep0', ('pic1',))
    x, y, z = flyt.translate(q)
    flyt.set_translate(q, x, y - 8.0, z)                 # bottom-anchored: 637 -> 645
    flyt.set_size(q, 1.0, 507.0)                         # top 99 -> 134
    o['blyt/OptBaseTop.bflyt'] = flyt.rebuild(o['blyt/OptBaseTop.bflyt'], ps)


def line_colour_slots(A, ctx):
    """(v256) The user selector's lines were white whatever palette they took: its LineFooter / header lines
    draw colour slot 1 (C_Id), which v243 left at 0 (unbound = material white). Every line pane bound
    to LINE_ID now carries it in all four slots. (v254 / v255 had tried palette 12 and 9 at partial
    alpha for the user selector before this was found.)"""
    n = 0
    for rel, f in A.items():
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            ps = flyt.parts(v)
            hit = False
            for j, (t_, q) in enumerate(ps):
                if t_ != 'pic1' or j + 1 >= len(ps) or ps[j + 1][0] != 'usd1':
                    continue
                ents = usd.parse(ps[j + 1][1])
                cw = usd.get(ents, 'C_W') or []
                if not cw:
                    continue
                if cw[0] == LINE_ID:
                    new = [LINE_ID] * 4
                    if list(cw) != new:
                        ps[j + 1] = ('usd1', usd.build(usd.setkey(ents, 'C_W', usd.INT, new)))
                        hit = True
                        n += 1
            if hit:
                f[k] = flyt.rebuild(v, ps)
    assert n >= 20, n


BG_DARK = (28, 28, 28)                     # successor Bg, dark theme


PLATE_RGB = {0: (244, 244, 244), 1: (46, 46, 46)}      # successor BgPlate (v239)


DIALOG_RGB = {0: (239, 239, 239), 1: (46, 46, 46)}     # successor BgDialog: palette 44 = dialog bases (v239)


SHADE_RGB = {0: (124, 124, 127), 1: (0, 0, 14)}         # dim colour at SHADE_ALPHA: 235 -> 156 / 28 -> (8,8,18) (v241)


# successor foreground colours (light, dark) for the NS1 palette ids that play the same part (v242)
FG_MAIN = ((16, 16, 16), (224, 224, 224))          # 9 / 71: main text and icons (stock 45 / 255)


FG_SUB = ((106, 106, 112), (176, 176, 176))        # 12 / 74: sub text (stock 112 / 160, 112 / 190)


FG_ACCENT = ((2, 102, 216), (32, 204, 255))        # 92: dialog button text (stock (20,115,255) / (30,160,255))


FG_LINE = ((162, 162, 162), (108, 108, 108))       # LINE_ID: divider lines


CARD_RGB = ((254, 254, 254), (68, 68, 68))         # CARD_ID: successor BgFill (v245)


GREEN_RGB = ((32, 176, 0), (24, 200, 64))         # GREEN_ID: successor FgOnlineText / BgOnlineLamp (v245)


NAV_SELECT = ((250, 250, 250), (65, 65, 65))       # 6: nav focus base, drawn at ~0.87 -> 248 / 60 (v243)


LOCK_COLUMN = {0: 224, 1: 38}              # successor lock column grey, light / dark (measured)


def accent_borders(A, ctx):
    """(v268) Borders drawn in the NS1 accent (S_BorderColorSelect0 18 / 77: stick ring, transfer
    illustration, help plate, pairing area and balloons, QR frames) take the successor accent 92 and
    so follow the light / dark theme. (Six of them had NS1 cyan baked in since the early prototype.)"""
    for f in A.values():
        for k, v in list(f.items()):
            if k.endswith('.bflyt') and b'S_BorderColorSelect0' in v:
                new = accent.remap_borders(v)
                if new != v:
                    f[k] = new


def color_table(stock, ctx):
    """The system palette (patches.palette). Palette 5 in the dark theme becomes the successor
    background: qlaunch also clears the screen with it, which showed as a one-frame grey flash
    between scenes once the layouts' backgrounds were darker (v237)."""
    from ..patches import palette
    assert palette.get(stock, palette.DARK, 5) == (45, 45, 45, 255)
    t = LOCK_TEXEL / 255
    changes = {(palette.DARK, 5): BG_DARK,
               (palette.LIGHT, PLATE_ID): PLATE_RGB[palette.LIGHT], (palette.DARK, PLATE_ID): PLATE_RGB[palette.DARK],
               (palette.LIGHT, 44): DIALOG_RGB[palette.LIGHT], (palette.DARK, 44): DIALOG_RGB[palette.DARK],
               (palette.LIGHT, SHADE_ID): SHADE_RGB[palette.LIGHT], (palette.DARK, SHADE_ID): SHADE_RGB[palette.DARK]}
    for ids, rgb in (((9, 71), FG_MAIN), ((12, 74), FG_SUB), ((83,), BG_SELECT), ((92,), FG_ACCENT), ((LINE_ID,), FG_LINE), ((6,), NAV_SELECT), ((CARD_ID,), CARD_RGB), ((GREEN_ID,), GREEN_RGB)):
        for pid in ids:
            for block in (palette.LIGHT, palette.DARK):
                changes[(block, pid)] = rgb[block]
    for block in (palette.LIGHT, palette.DARK):
        right = palette.get(stock, block, 5)[0] if block == palette.LIGHT else BG_DARK[0]
        g = round((LOCK_COLUMN[block] - right * t) / (1 - t))
        assert 0 <= g <= 255, g
        changes[(block, 36)] = (g, g, g)
    return palette.edit(stock, changes)

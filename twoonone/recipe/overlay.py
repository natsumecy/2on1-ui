"""Overlay program: notification pop-up, long-press menu."""


from ..formats import flyt
from ..patches import toggle
from .common import CURTAIN, DATA_ERASE, MINISET, OVERLAY, SET, SLEEPMENU



def long_press_switches(A, ctx):
    """(v160) Long-press HOME menu: the successor's switches drawn from a texture atlas."""
    f = A[MINISET]
    files = dict(f)
    f['timg/__Combined.bntx'] = toggle.overlay_texture(files['timg/__Combined.bntx'])
    f['blyt/BatteryConsole.bflyt'] = toggle.overlay_battery(files['blyt/BatteryConsole.bflyt'])
    groups = toggle.check_groups(files['anim/MinBtnCheck_Check.bflan'])
    f['blyt/MinBtnCheck.bflyt'] = toggle.overlay_add(
        files['blyt/MinBtnCheck.bflyt'], groups, toggle.overlay_material_template(files['blyt/BatteryConsole.bflyt']))
    f['anim/MinBtnCheck_Check.bflan'] = toggle.check_anim(files['anim/MinBtnCheck_Check.bflan'], toggle.OVERLAY_CX)


def overlay_rainbow_cursors_and_meter(A, ctx):
    """(v222) The overlay cursors (long-press menu, sleep menu, Curtain) and the long-press menu's slider
    cursor turn with the same rainbow as the system cursor (patches.min_cursor); the capacity
    meter takes the successor's proportions (patches.settings.ns2_meter)."""
    from ..patches import min_cursor
    for rel in (MINISET, SLEEPMENU, CURTAIN):
        f = A[rel]
        if 'anim/MinCursor_Wait.bflan' in f:
            f['anim/MinCursor_Wait.bflan'] = min_cursor.rainbow_wait(f['anim/MinCursor_Wait.bflan'], 'P_T')
    f = A[MINISET]
    f['blyt/MinSliderCursor.bflyt'] = min_cursor.slider_rainbow(f['blyt/MinSliderCursor.bflyt'])
    f['anim/MinSliderCursor_Wait.bflan'] = min_cursor.rainbow_wait(f['anim/MinSliderCursor_Wait.bflan'], 'P_Cursor')
    # the capacity meter in the successor's proportions (thinner frame, round ends)
    from ..patches import settings
    for rel in (SET, DATA_ERASE):
        A[rel]['blyt/MeterDataMngSide.bflyt'] = settings.ns2_meter(A[rel]['blyt/MeterDataMngSide.bflyt'])
        A[rel]['anim/MeterDataMngSide_Error.bflan'] = settings.ns2_meter_error(A[rel]['anim/MeterDataMngSide_Error.bflan'])


def toast_float(A, ctx):
    """(v249, v257, v261) Notification pop-up floating like the successor's: 7 / 8 NS1 units from the
    left / top edge, four rounded corners with a thin grey edge all round, the plate slightly
    see-through (patches.toast float_*; the battery pop-up shares the atlas). The edge is one pixel
    at 2/3 coverage, the successor's 1 px at 1080p (v261; v249 had 1.5 px). The pop-up is 87 high
    and centred, so its edges fell on half pixels and were filtered unevenly: N_Pos and its
    Position keys go 0.5 lower, putting both edges on whole pixels (v257)."""
    from struct import pack
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.float_texture(f['timg/__Combined.bntx'])
    lyt = toast.float_layout(f['blyt/OvnBaseNml.bflyt'])
    ps = flyt.parts(lyt)
    q = flyt.pane(ps, 'N_Pos', ('pan1',))
    x, y, z = flyt.translate(q)
    assert y == 308.0, y
    flyt.set_translate(q, x, y - 0.5, z)
    f['blyt/OvnBaseNml.bflyt'] = flyt.rebuild(lyt, ps)
    a = toast.float_position_anim(f['anim/OvnBaseNml_Position.bflan'])
    for v in (220.0, 308.0):
        key = pack('<f', v)
        assert a.count(key) >= 1, v
        a = a.replace(key, pack('<f', v - 0.5))
    f['anim/OvnBaseNml_Position.bflan'] = a


def toast_darker_and_volume_track(A, ctx):
    """(v271-v273) Notification pop-up plate at the successor's opacity (211; v271 232, v272 221) and the volume bar's track the
    successor's grey, the fill's size (its black 2 px larger track had shown as a black rim)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.float_texture(f['timg/__Combined.bntx'], plate_alpha=toast.PLATE_ALPHA)
    f['blyt/OvnVolume.bflyt'] = toast.volume_track(f['blyt/OvnVolume.bflyt'])


def miniset_plate(A, ctx):
    """(v273) The long-press HOME menu's plate (MinBase P_Bg, black at pane alpha 240) at the same
    opacity as the notification pop-up: the successor draws its quick settings panel and its
    notifications alike (patches.toast PLATE_ALPHA)."""
    from ..patches import toast
    f = A[MINISET]
    ps = flyt.parts(f['blyt/MinBase.bflyt'])
    p = flyt.pane(ps, 'P_Bg', ('pic1',))
    assert p[2] == 240, p[2]
    p[2] = toast.PLATE_ALPHA
    f['blyt/MinBase.bflyt'] = flyt.rebuild(f['blyt/MinBase.bflyt'], ps)


def toast_plate_opacity(A, ctx):
    """(v274) The pop-up plate really at PLATE_ALPHA: the overlay draws texture alpha through the sRGB
    curve (v249-v273 showed 0.63 for 211), so the atlas stores the encoded value; the grey edge ring
    hidden (notification and battery pop-ups) like the successor's (patches.toast)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.float_texture(
        f['timg/__Combined.bntx'], plate_alpha=toast.texture_alpha(toast.PLATE_ALPHA / 255))
    for k in ('blyt/OvnBaseNml.bflyt', 'blyt/OvnBatteryConsole.bflyt'):
        f[k] = toast.hide_outline(f[k])


def toast_edge(A, ctx):
    """(v275) The pop-up's edge back, as the successor's layout has it: 152 grey, 2 px at 1080p
    (v274 had hidden v249's 0x73 ring), its coverage sRGB-compensated like the plate."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.edge_texture(f['timg/__Combined.bntx'], toast.PLATE_ALPHA / 255)
    f['blyt/OvnBaseNml.bflyt'] = toast.show_edge(f['blyt/OvnBaseNml.bflyt'], toast.EDGE_GREY)
    f['blyt/OvnBatteryConsole.bflyt'] = toast.show_edge(f['blyt/OvnBatteryConsole.bflyt'], toast.BATTERY_EDGE_GREY)


def toast_edge_1px(A, ctx):
    """(v276) The pop-up edge one pixel wide (v275 drew 4/3 px; the user tried an Ultrahand-like
    432 x 80, radius 12, #555 edge comparison build and kept the successor's plate)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.edge_texture(f['timg/__Combined.bntx'], toast.PLATE_ALPHA / 255,
                                                   toast.EDGE_W_1PX)


def toast_tight_edge(A, ctx):
    """(v277) The edge's rounded corners follow the plate: the plate thinned under the edge's corner
    pixels (v276's corners read darker than the straight edge; patches.toast)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.tight_edge_texture(f['timg/__Combined.bntx'], toast.PLATE_ALPHA / 255,
                                                         toast.EDGE_W_1PX)


def toast_plain_content(A, ctx):
    """(v278) Pop-up text and icons without the black rims made for the stock opaque plate: the
    icons' baked outline and the text's drop shadow (patches.overlay_icons)."""
    from ..patches import overlay_icons as O
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = O.icons(f['timg/__Combined.bntx'])
    for k in sorted(f):
        if k.startswith('blyt/Ovn'):
            f[k] = O.no_text_shadow(f[k])


def toast_three_slice(A, ctx):
    """(v279) Plate and edge drawn in three slices that follow BaseSize (the capture pop-up is 364
    wide: v249-v278 squeezed the plate's corners and left the edge 420 wide; patches.toast)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['blyt/OvnBaseNml.bflyt'] = toast.three_slice_layout(f['blyt/OvnBaseNml.bflyt'])
    f['anim/OvnBaseNml_BaseSize.bflan'] = toast.three_slice_anim(f['anim/OvnBaseNml_BaseSize.bflan'])


def toast_slices_down(A, ctx):
    """(v280) The three-slice plate and edge under P_Base's top-edge anchor (v279 drew them half a
    plate too high)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['blyt/OvnBaseNml.bflyt'] = toast.slices_down(f['blyt/OvnBaseNml.bflyt'])


def charging_bolt_outline(A, ctx):
    """(v281) The pop-up's charging bolt keeps its black outline (on the green gauge it parts the
    bolt from the green; v278 had removed it with the other icons' rims)."""
    from ..patches import overlay_icons as O
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = O.stock_icons(f['timg/__Combined.bntx'], ctx.stock(OVERLAY)['timg/__Combined.bntx'])


def toast_linear_alpha(A, ctx):
    """(v282) Pop-up plate at 211 and its 1 px edge in plain (linear) texture alpha, the slices beside
    P_Base so the code's ~0.76 on P_Base leaves them alone (v274-v281 read 0.70 with soft edges;
    patches.toast). The battery pop-up shares the atlas."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.linear_edge_texture(f['timg/__Combined.bntx'], toast.PLATE_ALPHA / 255,
                                                          toast.EDGE_W_1PX)
    f['blyt/OvnBaseNml.bflyt'] = toast.slices_beside(f['blyt/OvnBaseNml.bflyt'])
    f['anim/OvnBaseNml_BaseSize.bflan'] = toast.slices_beside_anim(f['anim/OvnBaseNml_BaseSize.bflan'])


def toast_plate_218(A, ctx):
    """(v283) Pop-up plate texture alpha 218 so it reads the successor's 41 over a light screen (v282's
    211 read 47)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.linear_edge_texture(f['timg/__Combined.bntx'], toast.TOAST_PLATE_ALPHA / 255,
                                                          toast.EDGE_W_1PX)


def toast_edge_1080(A, ctx):
    """(v284) Pop-up edge 2/3 px = 1 px on a 1080p TV (the overlay is scaled 1.5x when docked)."""
    from ..patches import toast
    f = A[OVERLAY]
    f['timg/__Combined.bntx'] = toast.linear_edge_texture(f['timg/__Combined.bntx'], toast.TOAST_PLATE_ALPHA / 255,
                                                          toast.EDGE_W_1080)

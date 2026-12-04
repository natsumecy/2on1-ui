"""NS2 list screens: one background colour, a line between nav and content, lighter focus fill.

NS1 settings-like screens draw the navigation / side column (part BgNav_Root, pane P_NavBg) in
a second palette colour (6/4) and the focused item's fill (P_BtnBase, palette 1) darker than
the page in the dark theme. NS2 keeps the page colour everywhere, separates the columns with a
thin vertical line and makes the focused item lighter.

- P_NavBg is rebound to the page background's palette (BgNml P_Bg_00: C_W = C_B = [5, 2]); its
  own animations stay (v203 made it transparent and dropped its colour animation: ghosting).
  Instances that override the binding (dialogs) get the dialog colour (44).
- The separator is NOT in the shared part (the part is used on the left and on the right of the
  screen and inside dialogs). Every instance gets a sibling pic P_NavSep_<n> at the edge that
  faces the content: right edge if the instance sits left of / at the centre, else left edge.
  It uses a copy of P_NavBg's material (texture NavBg_03^d gives the soft ends) bound to the
  list separator palette (12), and copies the instance's animation entries and group membership.
- P_BtnBase bound to palette 1 and hidden until focused (pane alpha 0): palette 6
  (dark 67 over page 45; light 255 over 235). Always-visible fills (alpha 220) keep theirs.
"""
from struct import pack_into, unpack_from

from ..formats import flan, flyt, usd

PAGE = [5, 2, 0, 0]
DIALOG = [44, 4, 0, 0]
LINE_ID = 12
FOCUS_FROM, FOCUS_TO = 1, 6
INSET = 8.0
PART = b'BgNav_Root'
# P_NavBg inside BgNav_Root: x centre, bottom -288, 410 x 562
NAV_W, NAV_H, NAV_BOTTOM = 410.0, 562.0, -288.0


def rebind_base(lyt):
    return usd.edit_layout(lyt, {'P_NavBg': usd.bind(PAGE, PAGE)})


def _nav_material(base_parts):
    names = [n for n, _ in flyt.materials(base_parts)]
    entry = flyt.material_entry(base_parts, names.index('P_NavBg'))
    tex = flyt.texture_names(base_parts)[unpack_from('<H', entry, 44)[0]]
    return entry, tex


def _part_name(p):
    if len(p) < 0x58:
        return None
    n = unpack_from('<I', p, 0x4c)[0]
    o = 0x58 + 40 * n
    return bytes(p[o:o + 24]).split(b'\0')[0] if len(p) >= o + 1 else None


def separators(lyt, base_lyt, anims):
    """Add a separator next to every BgNav_Root instance of `lyt`.
    anims: {name: bytes} of this layout's animations (edited copies returned)."""
    ps = flyt.parts(lyt)
    hits = [i for i, (t, p) in enumerate(ps) if t == 'prt1' and _part_name(p) == PART]
    if not hits:
        return lyt, anims, []
    entry, tex = _nav_material(flyt.parts(base_lyt))
    m = bytearray(entry)
    m[:28] = b'P_NavSep'.ljust(28, b'\0')
    # section order: lyt1 [cnt1] txl1 fnl1 mat1 pan1 ...; create empty tables when missing
    if not any(t == 'mat1' for t, _ in ps):
        at = next(i for i, (t, _) in enumerate(ps) if t in ('pan1', 'pas1', 'usd1') and i > 0)
        ps.insert(at, ('mat1', bytearray(4)))
    if not any(t == 'txl1' for t, _ in ps):
        at = next(i for i, (t, _) in enumerate(ps) if t in ('fnl1', 'mat1'))
        ps.insert(at, ('txl1', bytearray(4)))
    pack_into('<H', m, 44, flyt.add_texture(ps, tex))
    mat = flyt.add_material(ps, m)
    hits = [i for i, (t, p) in enumerate(ps) if t == 'prt1' and _part_name(p) == PART]
    base_ps = flyt.parts(base_lyt)
    tmpl = flyt.pane(base_ps, 'P_NavBg')
    rep, edits, new = [], {}, []
    for k, i in enumerate(sorted(hits, reverse=True)):
        p = ps[i][1]
        name = flyt.pane_name(p)
        # dialogs override the part's binding: give them the dialog colour
        n_over = usd.remap_in_parts(p, lambda v: tuple(DIALOG))
        if p[1] != 0:
            rep.append('%s origin %#x skipped' % (name, p[1]))
            continue
        tx, ty, tz = flyt.translate(p)
        mx, my = unpack_from('<2f', p, 0x50)
        half = NAV_W / 2 * mx - 0.5
        x = tx - half if tx > 100 else tx + half
        sep = 'P_NavSep%d' % k
        q = bytearray(tmpl)
        flyt.set_name(q, sep)
        q[1] = 0x08
        q[2] = p[2]
        q[3] = 0
        q[flyt.VERTEX_COLORS:flyt.VERTEX_COLORS + 16] = bytes([255] * 16)
        pack_into('<H', q, flyt.MATERIAL, mat)
        flyt.set_size(q, 1.0, (NAV_H - 2 * INSET) * my)
        flyt.set_translate(q, x, ty + (NAV_BOTTOM + INSET) * my, tz)
        j = i + 2 if i + 1 < len(ps) and ps[i + 1][0] == 'usd1' else i + 1
        ps[j:j] = [('pic1', q), ('usd1', usd.build([]))]
        edits[sep] = usd.bind([LINE_ID])
        new.append((name, sep))
        rep.append('%s %s x%.1f%s' % (name, 'L' if tx > 100 else 'R', x, ' dialog' if n_over else ''))
    out = flyt.rebuild(lyt, ps)
    for name, sep in new:
        out = _join_groups(out, name, sep)
        for a in list(anims):
            anims[a] = _copy_entries(anims[a], name, sep)
    return usd.edit_layout(out, edits), anims, rep


def _join_groups(lyt, name, sep):
    ps = flyt.parts(lyt)
    for t, p in ps:
        if t != 'grp1':
            continue
        n = unpack_from('<H', p, 34)[0]
        members = [flyt.c_string(p, 36 + 24 * i) for i in range(n)]
        if name in members:
            flyt.group_add(ps, flyt.c_string(p, 0), [sep])
    return flyt.rebuild(lyt, ps)


def _copy_entries(anim, name, sep):
    pai, table, ents = flan.entries(anim)
    extra = []
    for e in ents:
        if flan.entry_name(e) == name:
            c = bytearray(e)
            c[:28] = sep.encode().ljust(28, b'\0')
            extra.append(bytes(c))
    return flan.with_entries(anim, pai, table, ents + extra) if extra else anim


def lighter_focus(lyt):
    """Palette 1 -> 6 on focus-only P_BtnBase panes; returns (layout, count)."""
    ps = flyt.parts(lyt)
    n, last = 0, None
    for k, (t, p) in enumerate(ps):
        if t in flyt.PANE_TAGS:
            last = p
        elif t == 'usd1' and last is not None and flyt.pane_name(last) == 'P_BtnBase' and last[2] == 0:
            ents = usd.parse(p)
            cw = usd.get(ents, 'C_W')
            if cw and cw[0] == FOCUS_FROM:
                ents = usd.setkey(ents, 'C_W', usd.INT, [FOCUS_TO] + list(cw[1:]))
                ps[k] = (t, bytearray(usd.build(ents)))
                n += 1
    return (flyt.rebuild(lyt, ps) if n else lyt), n


def apply(files):
    """files: {path: bytes} of one archive. Returns (files, report)."""
    rep = []
    base = files.get('blyt/BgNav_Root.bflyt')
    if base is not None:
        for k in list(files):
            if not k.endswith('.bflyt') or k == 'blyt/BgNav_Root.bflyt':
                continue
            stem = k[5:-6]
            anims = {a: files[a] for a in files if a.startswith('anim/' + stem + '_')}
            lyt, anims, r = separators(files[k], base, anims)
            if r:
                files[k] = lyt
                files.update(anims)
                rep += ['%s: %s' % (k, x) for x in r]
        files['blyt/BgNav_Root.bflyt'] = rebind_base(base)
        rep.append('BgNav_Root rebound')
    for k, d in list(files.items()):
        if not k.endswith('.bflyt'):
            continue
        d2, n = lighter_focus(d)
        if n:
            files[k] = d2
            rep.append('%s focus x%d' % (k, n))
    return files, rep

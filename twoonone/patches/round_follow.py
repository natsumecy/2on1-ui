"""Keep round panes round while their size animates.

Round buttons grow on focus (Active: P_PictBase 72 -> 82, avatar 60 -> 66, All Software
160 -> 172) but S_RoundRadius stays at the rest size / 2, so the grown pane is drawn as a
rounded square. The animations can also drive user data (FLEU, used by stock for
S_BorderSize), so each such size curve gets an S_RoundRadius curve at half its value.
"""
from struct import pack, unpack_from

from ..formats import flan, flyt, usd

W, H = 8, 9


def fleu_entry(pane, key, keys):
    """Extended-user-data animation entry (same layout as the stock S_BorderSize one)."""
    name = key.encode() + b'\0'
    name += b'\0' * (-len(name) % 4)
    curve = pack('<BBHHHI', 0, 0, 2, len(keys), 0, 12) + b''.join(pack('<3f', *k) for k in keys)
    tag = b'FLEU' + pack('<B3xI', 1, 12) + curve
    head = pane.encode().ljust(28, b'\0') + pack('<BBH', 1, 2, 0)
    # tag table -> [tag offset], then the user-data name table -> [name offset (relative)]
    tags_at, tag_at = 40, 44
    names_at = tag_at + len(tag)
    return head + pack('<III', tags_at, names_at, tag_at) + tag + pack('<I', 4) + name


def size_keys(entry):
    for o in unpack_from('<%dI' % entry[28], entry, 32):
        if entry[o:o + 4] != b'FLPA':
            continue
        for c in unpack_from('<%dI' % entry[o + 4], entry, o + 8):
            b = o + c
            _, tg, typ, nk = unpack_from('<BBHH', entry, b)
            if tg == W and typ == 2:
                return [unpack_from('<3f', entry, b + 12 + 12 * i) for i in range(nk)]
    return None


def follow(lyt, anim):
    """Add S_RoundRadius curves for every round pane whose width animates. Returns (anim, panes)."""
    ps = flyt.parts(lyt)
    pai, table, ents = flan.entries(anim)
    have = {flan.entry_name(e) for e in ents if e[29] == 2 and b'S_RoundRadius' in e}
    add, done = [], []
    for e in ents:
        if e[29] != 0:
            continue
        nm = flan.entry_name(e)
        keys = size_keys(e)
        if not keys or nm in have or nm in done:
            continue
        i = next((i for i, (t, p) in enumerate(ps) if t == 'pic1' and flyt.pane_name(p) == nm), None)
        if i is None or ps[i + 1][0] != 'usd1':
            continue
        w, h = flyt.size(ps[i][1])
        r = usd.get(usd.parse(ps[i + 1][1]), 'S_RoundRadius')
        if not r or w != h or abs(r[0] - w / 2) > 1e-3:
            continue
        add.append(fleu_entry(nm, 'S_RoundRadius', [(f, v / 2, s / 2) for f, v, s in keys]))
        done.append(nm)
    return (flan.with_entries(anim, pai, table, ents + add) if add else anim), done


SX, SY = 6, 7


def _tags(entry):
    offs = list(unpack_from('<%dI' % entry[28], entry, 32)) + [len(entry)]
    return [bytes(entry[a:b]) for a, b in zip(offs, offs[1:])]


def scale_to_size(lyt, anim, pane):
    """Replace a round pane's uniform scale animation by a size animation + radius curve
    (the shape shader takes the radius in unscaled pane units, so a scaled circle turns square)."""
    ps = flyt.parts(lyt)
    i = flyt.find(ps, 'pic1', pane)
    w, h = flyt.size(ps[i][1])
    assert w == h and abs(usd.get(usd.parse(ps[i + 1][1]), 'S_RoundRadius')[0] - w / 2) < 1e-3
    pai, table, ents = flan.entries(anim)
    out = []
    for e in ents:
        if e[29] != 0 or flan.entry_name(e) != pane:
            out.append(e)
            continue
        tags, sx = [], None
        for t in _tags(e):
            if t[:4] != b'FLPA':
                tags.append(t)
                continue
            curves = []
            for c in unpack_from('<%dI' % t[4], t, 8):
                _, tg, typ, nk = unpack_from('<BBHH', t, c)
                end = c + 12 + (12 if typ == 2 else 8) * nk
                if tg in (SX, SY):
                    assert typ == 2
                    keys = [unpack_from('<3f', t, c + 12 + 12 * k) for k in range(nk)]
                    if tg == SX:
                        sx = keys
                    continue
                curves.append(bytes(t[c:end]))
            assert sx
            curves += [flan.hermite_curve(W, [(f, v * w, s * w) for f, v, s in sx]),
                       flan.hermite_curve(H, [(f, v * w, s * w) for f, v, s in sx])]
            tags.append(flan.tag(b'FLPA', curves))
        out.append(flan.entry(pane, tags))
        out.append(fleu_entry(pane, 'S_RoundRadius', [(f, v * w / 2, s * w / 2) for f, v, s in sx]))
    return flan.with_entries(anim, pai, table, out)

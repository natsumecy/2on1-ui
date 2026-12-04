"""Canonical form of layout user data.

NXThemes (and other tools) serialise usd1 entries in their own order (new entries first,
their data and names appended at the end). The system reads entries by offset, so any
consistent layout works; rebuilding every usd1 with formats.usd.build gives one canonical
byte layout, so outputs made by different routes compare byte for byte.
"""
from ..formats import flyt, usd


def layout(lyt):
    ps = flyt.parts(lyt)
    changed = False
    for i, (t, p) in enumerate(ps):
        if t == 'usd1':
            q = bytearray(usd.build(usd.parse(p)))
            if q != p:
                ps[i] = (t, q)
                changed = True
    return flyt.rebuild(lyt, ps) if changed else lyt


def archive(files):
    """Canonical usd1 in every layout of one archive (edited copy)."""
    return {k: layout(v) if k.endswith('.bflyt') else v for k, v in files.items()}

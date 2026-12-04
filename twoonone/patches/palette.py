"""The system palette (ColorTable in system data 010000000000081E, mounted by qlaunch as
oceanShared://lyt/ColorTable).

Format: u8 version (1), u8 ?, u8 blocks (30), u8 colours per block (116), then blocks x colours
entries of 4 bytes (A, B, G, R). Block 0 is the light theme, block 1 the dark theme (checked against
screenshots of both themes on the console); the other 28 blocks are not
identified yet. Entry i of a block is palette id i + 1 (id 0 means unbound: material white).

Besides the layouts' C_W / C_B bindings, qlaunch clears the screen with palette 5 of the current
theme: that colour shows for a frame between scenes (e.g. leaving System Settings).
"""

LIGHT, DARK = 0, 1


def _offset(table, block, pid):
    blocks, n = table[2], table[3]
    assert table[0] == 1 and 0 <= block < blocks and 1 <= pid <= n, (block, pid)
    return 4 + 4 * (block * n + pid - 1)


def get(table, block, pid):
    """(r, g, b, a) of palette id pid in block."""
    o = _offset(table, block, pid)
    a, b, g, r = table[o:o + 4]
    return r, g, b, a


def edit(table, changes):
    """changes {(block, pid): (r, g, b[, a])}; returns the new table."""
    out = bytearray(table)
    for (block, pid), rgba in changes.items():
        r, g, b = rgba[:3]
        a = rgba[3] if len(rgba) > 3 else 255
        o = _offset(out, block, pid)
        out[o:o + 4] = bytes([a, b, g, r])
    return bytes(out)

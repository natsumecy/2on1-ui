"""Lock screen back to stock: drop the theme's full-screen picture exelixLK, restore the stock
background panes (P_BgL/P_BgR/P_LockBgR/P_LocBgRMask) which are coloured by the system palette."""
from struct import pack, pack_into

from ...config import stock_path as _stock_path
from ...formats import flyt, sarc, usd, yaz0


STOCK_EN_REL = '0100000000001000/romfs/lyt/Entrance.szs'
RESTORE = ('P_BgL', 'P_BgR', 'P_LockBgR', 'P_LocBgRMask')

def layout(data):
    stock = sarc.read(yaz0.decompress(open(_stock_path(STOCK_EN_REL), 'rb').read()))['blyt/EntMain.bflyt']
    sp = {flyt.c_string(b, 4): bytes(b) for t, b in flyt.sections(stock) if t == 'pic1'}
    parts = flyt.parts(data)
    out = []; k = 0
    while k < len(parts):
        t, p = parts[k]
        if t == 'pic1' and flyt.c_string(p, 4) == 'exelixLK':
            k += 2 if k + 1 < len(parts) and parts[k + 1][0] == 'usd1' else 1
            continue
        if t == 'pic1' and flyt.c_string(p, 4) in RESTORE:
            s = sp[flyt.c_string(p, 4)]; assert len(s) == len(p); p = bytearray(s)
        out.append((t, p)); k += 1
    header = bytearray(data[:20])
    body = b''.join(pack('<4sI', t.encode(), len(q) + 8) + q for t, q in out)
    pack_into('<IH', header, 12, len(header) + len(body), len(out))
    return bytes(header + body)

# ---- base rules (stock -> the state the history steps start from) -------------------------------

OFFSCREEN = (5000.0, 60000.0)


def base_main(lyt, custom_material=True):
    """EntMain: the stock lock backgrounds hidden (P_BgL / P_BgR moved off screen, all three
    transparent). custom_material: the unused 'P_Custm' material (white texture) the first theme
    tool added with its custom-background support."""
    parts = flyt.parts(lyt)
    ti = flyt.add_texture(parts, 'White1x1^s')
    for name in ('P_BgL', 'P_BgR', 'P_LockBgR'):
        p = flyt.pane(parts, name, ('pic1',))
        for v in range(4):
            p[flyt.VERTEX_COLORS + 4 * v + 3] = 0
        if name != 'P_LockBgR':
            p[0] &= ~1
            flyt.set_translate(p, *OFFSCREEN, 0.0)
    if custom_material:
        e = bytearray(b'P_Custm'.ljust(28, b'\0'))
        e += bytes.fromhex('1500000000020408') + bytes(4) + b'\xff' * 4
        e += bytes([ti, 0, 0, 0]) + bytes(4) + bytes(4) + bytes(4) + bytes.fromhex('0000803f0000803f') + bytes(16)
        flyt.add_material(parts, e)
    return flyt.rebuild(lyt, parts)


def resume_game(lyt):
    """EntBtnResumeGame: the suspended game's image rounded (12)."""
    parts = flyt.parts(lyt)
    i = flyt.find(parts, 'pic1', 'P_Image')
    assert parts[i + 1][0] == 'usd1'
    parts[i + 1] = ('usd1', bytearray(usd.prepend_raw(parts[i + 1][1], 'S_RoundRadius', usd.FLOAT, [12.0])))
    return flyt.rebuild(lyt, parts)


def resume_applet(lyt):
    """EntBtnResumeSystemApplet: plain white instead of the 1x1 white with separate alpha."""
    parts = flyt.parts(lyt)
    flyt.rename_texture(parts, 'White1x1^s', 'White1x1^r')
    return flyt.rebuild(lyt, parts)

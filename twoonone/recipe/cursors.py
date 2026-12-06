"""The system cursor in every program."""


from ..formats import flyt
from .common import CURTAIN, HOME, PSL, SLEEPMENU, _remap_bindings, _snaps



APPLETS = (('010000000000100D', ('EditScreenshot', 'PhotoViewer', 'common')),
           ('0100000000001008', ('50on', 'Numeric', 'Qwerty', 'Sign', 'Swkbd', 'common')),
           ('0100000000001002', ('common', 'dataDelete', 'entry', 'initialize')),
           ('0100000000001012', ('common',)))


CURSOR_OLD = bytes.fromhex('0066ffff8877ffffeeffffffff8ac6ff')


CURSOR_NEW = bytes([14, 129, 255, 255, 165, 145, 255, 255, 225, 255, 255, 255, 255, 190, 225, 255])   # TL TR BL BR


def cursor_colours_and_user_select(A, ctx):
    """(v146-150) NS2 cursor colours everywhere, user select from stock + NS2 sheet, applets themed."""
    from ..patches import user_select as P
    # v146: Psl.szs rebuilt from stock with native accent bindings (cursors: step `cursors`)
    psl = ctx.stock(PSL)
    for k, v in list(psl.items()):
        if k.endswith('.bflyt'):
            psl[k] = _remap_bindings(v)
    A[PSL] = psl
    # v147: user select sheet and cards
    f = A[PSL]
    files = dict(f)
    for n in ('PslSelectSinglePlayer', 'PslSelectSinglePlayerData'):
        f['blyt/%s.bflyt' % n] = P.sheet(files['blyt/%s.bflyt' % n])
    card = next(k for k in ('blyt/BtnCardPlayer.bflyt', 'blyt/PslBtnCardPlayer.bflyt') if k in files)  # 23.0.1: Psl prefix
    f[card] = P.card(files[card])
    # v148: remaining old gradient stops (other cursor-like panes)
    cmap = {CURSOR_OLD[i:i + 4]: CURSOR_NEW[i:i + 4] for i in range(0, 16, 4)}
    for rel in sorted(A):
        f = A[rel]
        for k, v in list(f.items()):
            if not k.endswith('.bflyt'):
                continue
            parts = [(t, bytearray(q)) for t, q in flyt.sections(v)]
            n = 0
            for t, q in parts:
                if t == 'pic1' and sum(bytes(q[76 + 4 * i:80 + 4 * i]) in cmap for i in range(4)) >= 2:
                    for i in range(4):
                        c = bytes(q[76 + 4 * i:80 + 4 * i])
                        if c in cmap:
                            q[76 + 4 * i:80 + 4 * i] = cmap[c]
                            n += 1
            if n:
                f[k] = flyt.rebuild(v, parts)
    # v149: photo viewer, keyboard, amiibo, initial setup from stock with accent bindings
    for tid, names in APPLETS:
        for nm in names:
            rel = '%s/romfs/lyt/%s.szs' % (tid, nm)
            f = ctx.stock(rel)
            for k, v in list(f.items()):
                if k.endswith('.bflyt'):
                    f[k] = _remap_bindings(v)
            A[rel] = f
    # v150: sleep curtain cursor
    cur = ctx.stock(CURTAIN)
    cur['blyt/MinCursor.bflyt'] = A[SLEEPMENU]['blyt/MinCursor.bflyt']
    A[CURTAIN] = cur
    _snaps(ctx)['home150'] = dict(A[HOME])


def cursors(A, ctx):
    """Every program's system cursor made from its stock layout (patches.cursor)."""
    from ..patches import cursor as C
    for rel, f in A.items():
        if 'blyt/Cursor3.bflyt' in f:
            f['blyt/Cursor3.bflyt'] = C.for_archive(rel, ctx.stock(rel)['blyt/Cursor3.bflyt'])


def rainbow_cursors(A, ctx):
    """v217: the successor's rotating rainbow on every system cursor (patches.cursor RAINBOW)."""
    from ..patches import cursor as C
    for rel, f in A.items():
        if 'blyt/Cursor3.bflyt' in f:
            f['blyt/Cursor3.bflyt'] = C.rainbow_layout(f['blyt/Cursor3.bflyt'])
            f['anim/Cursor3_Wait.bflan'] = C.rainbow_wait(f['anim/Cursor3_Wait.bflan'])
            f['timg/__Combined.bntx'] = C.rainbow_texture(f['timg/__Combined.bntx'])

"""The look, as an ordered list of steps over all archives.

A step is `fn(archives, ctx)`: `archives` maps '<tid>/romfs/lyt/X.szs' to the archive's
{path: bytes} (edited in place); `ctx.stock(rel)` gives the stock archive's files,
`ctx.input(name)` / `ctx.input_path(name)` the build inputs taken from the successor dump.

Build order: stock -> `pre` (rules.py) -> `STEPS` (order.py) -> written. The steps are grouped by
the part of the UI they change (home, lock, applets, colours, dialogs, overlay, cursors); each
docstring starts with the release it came from, e.g. "(v263)". `SOUND_FILES` / `FILE_STEPS`
(files.py) generate whole files from their stock copies.
"""
from .common import *  # noqa: F401,F403  (archive paths for scripts)
from .files import FILE_STEPS, SOUND_FILES  # noqa: F401
from .order import FINAL, HISTORY, NEXT, STEPS  # noqa: F401
from .rules import native, pre  # noqa: F401

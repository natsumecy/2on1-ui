"""Where patches find the user's files during a build (set by twoonone.build.Context; environment
variables override, e.g. to replay a capture with old inputs)."""
import os as _os

CONFIG = {
    'stock_dir': _os.environ.get('TWOONONE_STOCK_DIR'),            # <tid>/romfs/... stock tree
    'inputs': _os.environ.get('TWOONONE_ICON_ALPHAS'),           # icon alphas (*.npy)
    'ns2_png': _os.environ.get('TWOONONE_NS2_PNG'),                # successor icon images
    'inputs_dir': _os.environ.get('TWOONONE_INPUTS'),              # the build-inputs folder
}
_ENV = {k for k, v in CONFIG.items() if v}


def configure(stock_dir=None, icon_alphas=None, ns2_png=None, inputs_dir=None):
    """Set locations not fixed by the environment."""
    kw = {'stock_dir': stock_dir, 'inputs': icon_alphas, 'ns2_png': ns2_png, 'inputs_dir': inputs_dir}
    for k, v in kw.items():
        if v is not None and k not in _ENV:
            CONFIG[k] = v


def inp(name):
    """Path of an icon alpha rendered from the user's own images."""
    return _os.path.join(CONFIG['inputs'], name)


def stock_path(rel):
    """Path of a stock file, rel = '<tid>/romfs/...'."""
    return _os.path.join(CONFIG['stock_dir'], rel)


def ns2_png(name):
    return _os.path.join(CONFIG['ns2_png'], name)


def input_file(name):
    """Bytes of a user-supplied build input (<inputs>/<name>)."""
    return open(_os.path.join(CONFIG['inputs_dir'], name), 'rb').read()


def has_ns2():
    """True when this build has the successor inputs (twoonone.ns2inputs); without them the steps
    marked recipe.common.needs_ns2 leave the stock look (icons, HUD digits, sounds)."""
    d = CONFIG['inputs_dir']
    return bool(d) and _os.path.isdir(_os.path.join(d, 'ns2-nav', 'png'))

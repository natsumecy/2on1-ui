"""Build an atmosphere/ folder from the user's stock files.

    stock --recipe.pre--> --recipe.STEPS--> written (Yaz0 as the stock file)

Stock directory layout: <tid>/romfs/<same path as on the console>; the files read are listed in
targets.json. Inputs directory: the successor files twoonone.ns2inputs extracts.
"""
import hashlib
import json
import os

import numpy as np

from . import recipe
from .formats import sarc, yaz0


class Context:
    def __init__(self, stock_sarcs, inputs_dir, stock_dir=None):
        self._stock, self._inputs, self._stock_dir = stock_sarcs, inputs_dir, stock_dir
        _configure_inputs(inputs_dir, stock_dir)

    def stock_file(self, rel):
        """Bytes of a stock file that is not a layout archive (e.g. a sound archive)."""
        with open(os.path.join(self._stock_dir, rel), 'rb') as f:
            return f.read()

    def stock(self, rel):
        return sarc.read(self._stock[rel])

    def asset(self, name):
        return np.load(os.path.join(self._inputs, name + '.npy'))

    def input_path(self, name):
        return os.path.join(self._inputs, name)

    def input(self, name):
        """Bytes of a user-supplied input file (e.g. the successor's sound archive)."""
        with open(os.path.join(self._inputs, name), 'rb') as f:
            return f.read()


_ICON_CACHE = {}


def _configure_inputs(inputs_dir, stock_dir):
    """Point twoonone.config at this build's files: the stock tree, the successor icon
    images (<inputs>/ns2-nav) and the icon alphas rendered from them (once per inputs folder)."""
    import tempfile
    from . import config
    from .patches import ns2_icons
    if inputs_dir is None:                                     # basic build
        config.configure(stock_dir=stock_dir)
        config.CONFIG.update(inputs=None, ns2_png=None, inputs_dir=None)
        return
    png = os.path.join(inputs_dir, 'ns2-nav')
    icons = _ICON_CACHE.get(inputs_dir)
    if icons is None and os.path.isdir(os.path.join(png, 'png')):
        icons = tempfile.mkdtemp(prefix='twoonone-icons-')
        for name, a in ns2_icons.render_all(os.path.join(png, 'png')).items():
            np.save(os.path.join(icons, name), a)
        _ICON_CACHE[inputs_dir] = icons
    config.configure(stock_dir=stock_dir, icon_alphas=icons, ns2_png=png, inputs_dir=inputs_dir)


def _dec(raw):
    return yaz0.decompress(raw) if raw[:4] == b'Yaz0' else raw


def _write(root, rel, data):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)


def run_steps(stock, base_files, ctx, steps=None):
    """Apply the recipe steps to {rel: files} (edited copy returned)."""
    A = {r: dict(f) for r, f in base_files.items()}
    for step in (recipe.STEPS if steps is None else steps):
        step(A, ctx)
    return A



def _pre(rel, stock_sarc):
    """Stock SARC with recipe.pre rules applied."""
    files = sarc.read(stock_sarc)
    out = recipe.pre(rel, files)
    return stock_sarc if out == files else sarc.repack(stock_sarc, out)




TARGETS = os.path.join(os.path.dirname(__file__), 'targets.json')
TESTED_FIRMWARE = json.load(open(TARGETS))['firmware']     # the only version tested and supported
# Stock files only some firmware versions have: 22.5.0's and 23.0.1's HOME have no Present.szs (the present button
# came later). The build skips them when they are missing; every other file must be there.
OPTIONAL_STOCK = ('0100000000001000/romfs/lyt/Present.szs',)


def targets():
    """The packaged list of stock files the build reads (targets.json) as a build manifest."""
    t = json.load(open(TARGETS))
    return {'archives': [dict(a) for a in t['archives']],
            'files': [dict(f) for f in t['files']]}


def check_stock(stock_dir, warn=print):
    """Compare the user's stock files with the firmware the recipe was made against; returns the
    paths that are missing or differ (a different firmware may still build, but is untested)."""
    t = json.load(open(TARGETS))
    odd = []
    for e in t['archives'] + t['files']:
        p = os.path.join(stock_dir, e['path'])
        if not os.path.exists(p):
            warn('missing stock file: ' + e['path'])
            odd.append(e['path'])
        elif hashlib.sha1(open(p, 'rb').read()).hexdigest() != e['stock_sha1']:
            warn('stock file differs from firmware %s (untested, unsupported): %s' % (TESTED_FIRMWARE, e['path']))
            odd.append(e['path'])
    return odd


def build(stock_dir, inputs_dir, out_dir, compress=True, steps=None, file_steps=True):
    """Write out_dir/atmosphere/contents/... ; returns the list of written paths. inputs_dir: the
    successor inputs (twoonone.ns2inputs), or None for the basic build (stock icons, HUD digits
    and sounds)."""
    man = targets()
    for kind in ('archives', 'files'):
        man[kind] = [e for e in man[kind]
                     if e['path'] not in OPTIONAL_STOCK or os.path.exists(os.path.join(stock_dir, e['path']))]
    _configure_inputs(inputs_dir, stock_dir)                  # recipe.pre reads inputs too
    headers, stock, base = {}, {}, {}
    for a in man['archives']:
        raw = open(os.path.join(stock_dir, a['path']), 'rb').read()
        headers[a['path']], stock[a['path']] = raw[:16], _dec(raw)
        base[a['path']] = sarc.read(_pre(a['path'], stock[a['path']]))
    ctx = Context(stock, inputs_dir, stock_dir)
    after = run_steps(stock, base, ctx, steps)
    ctx.archives = after                      # generated files may use the final layouts
    written, tids = [], set()
    for a in man['archives']:
        rel = a['path']
        dec = sarc.repack(stock[rel], after[rel])
        data = yaz0.compress(dec, headers[rel]) if compress else yaz0.store(dec, headers[rel])
        written.append(_emit(out_dir, rel, data))
        tids.add(rel.split('/')[0])
    for f in man['files']:
        data = recipe.SOUND_FILES[f['path']](ctx.stock_file(f['path']), ctx)
        if file_steps:
            for fn in recipe.FILE_STEPS.get(f['path'], ()):
                data = fn(data, ctx)
        if data == ctx.stock_file(f['path']):          # unchanged (e.g. sounds without the successor's)
            continue
        written.append(_emit(out_dir, f['path'], data))
        tids.add(f['path'].split('/')[0])
    for tid in sorted(tids):
        written.append(_emit(out_dir, tid + '/fsmitm.flag', b''))
    return written


def _emit(out_dir, rel, data):
    rel = 'atmosphere/contents/' + rel
    _write(out_dir, rel, data)
    return rel

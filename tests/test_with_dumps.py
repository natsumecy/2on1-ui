"""Tests on the user's own console files (skipped when they are not given).

  TWOONONE_NS1      first-gen stock files, <title id>/romfs/<path> (see twoonone/targets.json)
  TWOONONE_NS2      the successor's system applet dump (extracted RomFS folders)
  TWOONONE_EXPECT   optional: a release zip the build must reproduce byte for byte
"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from twoonone import build, ns2inputs  # noqa: E402
from twoonone.formats import bntx, flan, flyt, sarc, usd, yaz0  # noqa: E402

NS1 = os.environ.get('TWOONONE_NS1')
NS2 = os.environ.get('TWOONONE_NS2')
EXPECT = os.environ.get('TWOONONE_EXPECT')


def _dec(raw):
    return yaz0.decompress(raw) if raw[:4] == b'Yaz0' else raw


@unittest.skipUnless(NS1, 'needs TWOONONE_NS1')
class StockFormats(unittest.TestCase):
    """Reading and writing every stock archive without changes gives the same bytes."""

    def archives(self):
        for a in build.targets()['archives']:
            yield a['path'], _dec(open(os.path.join(NS1, a['path']), 'rb').read())

    def test_sarc(self):
        for rel, raw in self.archives():
            self.assertEqual(sarc.repack(raw, sarc.read(raw)), raw, rel)

    def test_layouts_and_animations(self):
        for rel, raw in self.archives():
            for name, data in sarc.read(raw).items():
                if name.endswith('.bflyt'):
                    ps = flyt.parts(data)
                    self.assertEqual(flyt.rebuild(data, ps), data, (rel, name))
                    for t, p in ps:
                        if t == 'usd1':
                            self.assertEqual(usd.parse(usd.build(usd.parse(p))), usd.parse(p), (rel, name))
                elif name.endswith('.bflan'):
                    pai, table, ents = flan.entries(data)
                    self.assertEqual(flan.with_entries(data, pai, table, ents), data, (rel, name))


@unittest.skipUnless(NS1, 'needs TWOONONE_NS1')
class BasicBuild(unittest.TestCase):
    """Without the successor files: the successor's icons, digits and sounds stay stock."""

    def test_build(self):
        stock_tex = ('RdtIcoNews_00_Home^s', 'RdtIcoSet^s', 'IcoSet_64^t', 'EntIcoNews_00^s', 'OceanFontNumL^d',
                     'IcoGameCard_P_In^w', 'IcoGameCard_P_OutLine^t')
        with tempfile.TemporaryDirectory() as out:
            written = build.build(NS1, None, out)
            self.assertFalse(any(w.endswith(('.raw', 'qlaunch.bfsar')) for w in written))
            for rel in written:
                if not rel.endswith('.szs'):
                    continue
                got = sarc.read(_dec(open(os.path.join(out, rel), 'rb').read()))
                st = sarc.read(_dec(open(os.path.join(NS1, rel[len('atmosphere/contents/'):]), 'rb').read()))
                for k in ('blyt/Hud.bflyt', 'blyt/HudTime.bflyt', 'blyt/HudBatteryNum.bflyt'):
                    if k in got:                                 # clock and battery % untouched
                        geo = lambda d: [(flyt.pane_name(p), bytes(p[36:76])) for t, p in flyt.parts(d)
                                         if t in flyt.PANE_TAGS]
                        self.assertEqual(geo(got[k]), geo(st[k]), (rel, k))
                if rel.endswith('/Notification.szs'):           # the header icon's panes stay stock
                    pg, ps = flyt.parts(got['blyt/TextH1Ntf.bflyt']), flyt.parts(st['blyt/TextH1Ntf.bflyt'])
                    for n in ('P_PictNtf_00', 'P_PictNtf_01'):
                        a, b = flyt.pane(pg, n, ('pic1',)), flyt.pane(ps, n, ('pic1',))
                        self.assertEqual((a[0] & 1, a[2], flyt.size(a), bytes(a[96:128])),
                                         (b[0] & 1, b[2], flyt.size(b), bytes(b[96:128])), n)
                for k, v in got.items():
                    if k.endswith('.bntx'):
                        for t in bntx.textures(v):
                            if t['name'] in stock_tex:
                                s = next(x for x in bntx.textures(st[k]) if x['name'] == t['name'])
                                self.assertEqual(bntx.raw(v, t), bntx.raw(st[k], s), (rel, t['name']))


@unittest.skipUnless(NS1 and NS2, 'needs TWOONONE_NS1 and TWOONONE_NS2')
class FullBuild(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            inputs = os.path.join(d, 'inputs') + os.sep
            ns2inputs.extract(NS2, inputs)
            out = os.path.join(d, 'out')
            written = build.build(NS1, inputs, out)
            self.assertTrue(any(w.endswith('ResidentMenu.szs') for w in written))
            if EXPECT:
                z = zipfile.ZipFile(EXPECT)
                want = {n for n in z.namelist() if n.startswith('atmosphere/') and not n.endswith('/')}
                self.assertEqual(set(written), want)
                for rel in written:
                    self.assertEqual(open(os.path.join(out, rel), 'rb').read(), z.read(rel), rel)


if __name__ == '__main__':
    unittest.main()

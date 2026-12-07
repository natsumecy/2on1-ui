"""Unit tests that need no console files."""
import json
import os
import random
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from twoonone import __main__ as cli, build, ns2inputs  # noqa: E402
from twoonone.formats import texcodec, usd, yaz0  # noqa: E402
from twoonone.patches import cursor, digits, game_card, palette, toast  # noqa: E402

HEADER = b'Yaz0' + bytes(12)


class Yaz0(unittest.TestCase):
    def test_round_trip(self):
        rnd = random.Random(1)
        for data in (b'', b'a', bytes(1000), bytes(rnd.randrange(4) for _ in range(5000)),
                     bytes(rnd.randrange(256) for _ in range(3000))):
            for pack in (yaz0.compress, yaz0.store):
                self.assertEqual(yaz0.decompress(pack(data, HEADER)), data)

    def test_compress_shrinks_repeats(self):
        data = b'abcdefgh' * 500
        self.assertLess(len(yaz0.compress(data, HEADER)), len(data) // 10)


class UserData(unittest.TestCase):
    def test_round_trip(self):
        ents = [['C_W', usd.INT, [98, 98, 98, 98]], ['S_RoundRadius', usd.FLOAT, [10.5]], ['Name', usd.STRING, 'x']]
        self.assertEqual(usd.parse(usd.build(ents)), ents)

    def test_system_data_kept(self):
        # a stock root pane's usd1: one 'ui2dsys' entry (type 3) holding nested data with its own
        # offsets ("Auto" / "Manual"); it must come back byte for byte, also after an edit
        u = bytes.fromhex('01000000640000000c00000001000300000001000800000000000000020000001000000015000000'
                          '4175746f004d616e75616c00') + bytes(0x34) + b'ui2dsys\0'
        e = usd.parse(u)
        self.assertEqual(e[0][1], 3)
        self.assertEqual(len(e[0][2].data), 0x58)
        self.assertEqual(bytes(usd.build(e)), u)
        e2 = usd.parse(usd.build(usd.round_radius(4.0)(e)))
        self.assertEqual(e2[0], e[0])
        self.assertEqual(usd.get(e2, 'S_RoundRadius'), [4.0])
        self.assertEqual(usd.parse(usd.build_paired(e))[0], e[0])

    def test_setkey(self):
        e = usd.round_radius(7.0)([['C_W', usd.INT, [9, 0, 0, 0]]])
        self.assertEqual(usd.get(e, 'S_RoundRadius'), [7.0])
        self.assertEqual(usd.get(e, 'C_W'), [9, 0, 0, 0])


class Palette(unittest.TestCase):
    def table(self):
        return bytes([1, 0, 2, 4]) + bytes(range(32))

    def test_get_edit(self):
        t = palette.edit(self.table(), {(palette.DARK, 3): (10, 20, 30), (palette.LIGHT, 1): (1, 2, 3, 4)})
        self.assertEqual(palette.get(t, palette.DARK, 3), (10, 20, 30, 255))
        self.assertEqual(palette.get(t, palette.LIGHT, 1), (1, 2, 3, 4))
        self.assertEqual(palette.get(t, palette.LIGHT, 2), palette.get(self.table(), palette.LIGHT, 2))

    def test_bounds(self):
        with self.assertRaises(AssertionError):
            palette.get(self.table(), 2, 1)
        with self.assertRaises(AssertionError):
            palette.get(self.table(), 0, 0)


class Toast(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        self.old = np.array(Image.open(toast.ASSET).convert('L'))
        self.a = toast.edge_atlas(self.old)

    def test_edge_coverage(self):
        x, y, w, h = toast.OUTLINE
        mid = self.a[y:y + h, x + w // 2]
        # 2/3 px, supersampled 8x: within one sample (1/8) of 2/3
        self.assertLessEqual(abs(int(mid[0]) - 255 * toast.EDGE_W), 255 / 8)
        self.assertEqual(mid[1], 0)
        self.assertEqual(mid[-1], mid[0])

    def test_plate_alpha_and_corner(self):
        x, y, w, h = toast.PLATE
        self.assertEqual(self.a[y + h // 2, x + w // 2], toast.TOAST_PLATE_ALPHA)
        self.assertEqual(self.a[y, x], 0)                             # rounded corner is clear

    def test_plate_thinned_under_the_edge(self):
        """Plate x (1 - ring) + ring = the outer coverage: no darker corner under the edge."""
        x, y, w, h = toast.PLATE
        p = self.a[y:y + h, x:x + w] / 255
        x, y = toast.OUTLINE[:2]
        r = self.a[y:y + h, x:x + w] / 255
        o = toast.TOAST_PLATE_ALPHA / 255
        outer = toast._rrect(w, h, 0, 0, w, h, toast.FLOAT_R)
        inner = np.clip(outer - r, 0, 1)
        self.assertLess(abs(p * (1 - r) - o * inner).max(), 0.02)

    def test_battery_cell_kept(self):
        x, y, w, h = toast.BATTERY
        self.assertTrue((self.a[y:y + h, x:x + w] == self.old[y:y + h, x:x + w]).all())


class Ns2Textures(unittest.TestCase):
    def test_bc4_channel_mapping(self):
        """White picture whose alpha comes from the red channel (mapping 1, 1, 1, R)."""
        img = np.zeros((8, 8), np.uint8)
        img[2:6, 1:7] = 255
        data = b''.join(texcodec.bc4_block(img[by:by + 4, bx:bx + 4].reshape(16))
                        for by in (0, 4) for bx in (0, 4))
        t = dict(fmt=0x1d01, w=8, h=8, tile=1, layout=0, size=len(data), data=0, comp=0x02010101)
        try:
            rgba = ns2inputs.decode(data, t)
        except ImportError:
            self.skipTest('texture2ddecoder not installed')
        self.assertTrue((rgba[..., :3] == 255).all())
        self.assertTrue((rgba[..., 3] == img).all())

    def test_find(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'x', 'romfs', 'Font2')
            os.makedirs(p)
            open(os.path.join(p, 'Font.Nin_Ounce_NVN2.bfarc.zs'), 'wb').close()
            self.assertTrue(ns2inputs.find(d, ns2inputs.FONT).endswith('Font.Nin_Ounce_NVN2.bfarc.zs'))
            self.assertIsNone(ns2inputs.find(d, ns2inputs.ICONS_ARCHIVE))
            with self.assertRaises(FileNotFoundError):
                ns2inputs.extract(d, os.path.join(d, 'out'))


class PackagedData(unittest.TestCase):
    def test_targets(self):
        t = json.load(open(build.TARGETS))
        paths = [e['path'] for e in t['archives'] + t['files']]
        self.assertEqual(len(paths), len(set(paths)))
        for e in t['archives'] + t['files']:
            self.assertRegex(e['path'], r'^[0-9A-F]{16}/romfs/')
            self.assertRegex(e['stock_sha1'], r'^[0-9a-f]{40}$')
        self.assertTrue(all(e['path'].endswith('.szs') for e in t['archives']))

    def test_digit_corrections(self):
        for w, h in ((14, 240), (28, 480)):
            self.assertEqual(digits.correction(w, h).shape, (h, w))
        self.assertEqual(sorted(digits._place()), list(range(10)))

    def test_rainbow(self):
        img = cursor.rainbow_image(16)
        self.assertEqual(img.shape, (16, 16, 3))
        self.assertEqual(len(cursor.RAINBOW), 36)


class GameCard(unittest.TestCase):
    def test_round_solid(self):
        a = np.zeros((64, 64), np.uint8)
        a[8:56, 12:52] = 255
        r = game_card.round_mono(a)
        self.assertEqual(r[8, 12], 0)                                  # corner cut
        self.assertEqual(r[32, 32], 255)
        self.assertEqual(r[8, 32], 255)                                # straight edge kept

    def test_round_stroke(self):
        a = np.zeros((64, 64), np.uint8)
        a[8:56, 12:52] = 255
        a[12:52, 16:48] = 0                                            # 4 px frame
        r = game_card.round_mono(a)
        self.assertEqual(r[8, 12], 0)
        self.assertEqual(r[32, 32], 0)                                 # inside stays clear
        self.assertEqual(r[8, 32], 255)

    def test_bc4_round_trip(self):
        from twoonone.formats import texcodec
        a = np.zeros((8, 8), np.uint8)
        a[2:6, 1:7] = 255
        lin = b''.join(texcodec.bc4_block(a[y:y + 4, x:x + 4].reshape(16)) for y in (0, 4) for x in (0, 4))
        self.assertTrue((texcodec.bc4_decode(lin, 8, 8) == a).all())


class CommandLine(unittest.TestCase):
    def test_check_missing_stock(self):
        import contextlib
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['check', '--ns1', d]), 1)


if __name__ == '__main__':
    unittest.main()


class OverlayIcons(unittest.TestCase):
    def test_bc5_round_trip_and_white_only(self):
        import numpy as np
        from twoonone.formats import texcodec
        from twoonone.patches import overlay_icons
        r = np.zeros((8, 8), np.uint8); r[2:6, 2:6] = 255
        g = np.zeros((8, 8), np.uint8); g[1:7, 1:7] = 255
        lin = b''.join(texcodec.bc4_block(r[y:y + 4, x:x + 4]) + texcodec.bc4_block(g[y:y + 4, x:x + 4])
                       for y in (0, 4) for x in (0, 4))
        r2, g2 = texcodec.bc5_decode(lin, 8, 8)
        self.assertTrue((r2 == r).all() and (g2 == g).all())
        c, a = overlay_icons.white_only(r2, g2)
        self.assertTrue((c == 255).all())
        self.assertEqual(int(a[1, 1]), 0)        # the black rim: transparent
        self.assertEqual(int(a[3, 3]), 255)      # the white shape: kept

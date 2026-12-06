"""2on1 UI command line.

    python -m twoonone build --ns1 <stock dir> [--ns2 <successor dump>] --out <folder>
    python -m twoonone inputs --ns2 <successor dump> --out <inputs folder>
    python -m twoonone check --ns1 <stock dir>

--ns1   the user's own first-gen system files, laid out as <title id>/romfs/<path on the console>
        (see targets.json for the list)
--ns2   optional, advanced: the user's own dump of the successor's system applets (extracted RomFS
        folders; searched recursively for the files twoonone.ns2inputs needs). It adds the
        successor's nav / header icons and their press animations, HUD digits and sounds; without
        it those stay the console's own.
--out   build: the folder to write atmosphere/contents/... into (copy it to the SD card root)
"""
import argparse
import os
import sys
import tempfile

from . import build, ns2inputs


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m twoonone', description='2on1 UI')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build', help='build the atmosphere folder')
    b.add_argument('--ns1', required=True)
    b.add_argument('--ns2', help='optional, advanced: your own successor dump')
    b.add_argument('--out', required=True)
    i = sub.add_parser('inputs', help='only extract the successor inputs')
    i.add_argument('--ns2', required=True)
    i.add_argument('--out', required=True)
    c = sub.add_parser('check', help='compare the stock files with the tested firmware (%s)' % build.TESTED_FIRMWARE)
    c.add_argument('--ns1', required=True)
    a = ap.parse_args(argv)

    if a.cmd == 'inputs':
        for p in ns2inputs.extract(a.ns2, a.out):
            print(p)
        return 0
    if a.cmd == 'check':
        odd = build.check_stock(a.ns1)
        print('all stock files match firmware %s' % build.TESTED_FIRMWARE if not odd else
              '%d file(s) differ from firmware %s or are missing: untested, build at your own risk' % (len(odd), build.TESTED_FIRMWARE))
        return 1 if odd else 0
    missing = [p for p in build.check_stock(a.ns1, warn=lambda m: print(m, file=sys.stderr))
               if not os.path.exists(os.path.join(a.ns1, p)) and p not in build.OPTIONAL_STOCK]
    if missing:
        print('stock files missing, nothing built', file=sys.stderr)
        return 1
    if a.ns2:
        with tempfile.TemporaryDirectory(prefix='twoonone-inputs-') as inputs:
            ns2inputs.extract(a.ns2, inputs)
            written = build.build(a.ns1, inputs + os.sep, a.out)
    else:
        print('building 2on1 UI (nav icons, HUD digits and sounds stay the console\'s own; --ns2 adds them)')
        written = build.build(a.ns1, None, a.out)
    print('wrote %d files under %s' % (len(written), os.path.join(a.out, 'atmosphere')))
    return 0


if __name__ == '__main__':
    sys.exit(main())

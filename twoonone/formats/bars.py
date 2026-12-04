"""Successor sound archive: BARS v1.2 with AMTA names and BWAV audio."""
from struct import unpack_from

import numpy as np

from . import dsp


def parse(d):
    """[{i, hash, amta, wav, wav_end, name}] for every entry."""
    assert d[:4] == b'BARS'
    n = unpack_from('<I', d, 0x0c)[0]
    hashes = unpack_from('<%dI' % n, d, 0x10)
    p = 0x10 + 4 * n
    out = []
    for i in range(n):
        amta, wav = unpack_from('<II', d, p + 8 * i)
        out.append(dict(i=i, hash=hashes[i], amta=amta, wav=wav, name=amta_name(d, amta)))
    for e in out:
        nxt = sorted(x['wav'] for x in out if x['wav'] > e['wav'])
        e['wav_end'] = nxt[0] if nxt else len(d)
    return out


def by_name(d):
    return {e['name']: e for e in parse(d)}


def amta_name(d, o):
    assert d[o:o + 4] == b'AMTA', d[o:o + 4]
    size = unpack_from('<I', d, o + 8)[0]
    blk = d[o:o + size].rstrip(b'\0')
    return blk[blk.rindex(b'\0') + 1:].decode('latin1')


def bwav_info(d, o):
    """Per-channel info of the BWAV at offset o (0x4c bytes per channel)."""
    assert d[o:o + 4] == b'BWAV', d[o:o + 4]
    nch = unpack_from('<H', d, o + 0x0e)[0]
    chans = []
    for c in range(nch):
        b = o + 0x10 + 0x4c * c
        codec, pan, rate, samples, samples2 = unpack_from('<HHIII', d, b)
        coefs = unpack_from('<16h', d, b + 0x10)
        abs_off, abs_off2 = unpack_from('<II', d, b + 0x30)
        loop, loop_end, loop_start = unpack_from('<III', d, b + 0x38)
        chans.append(dict(codec=codec, rate=rate, samples=samples, coefs=coefs, off=abs_off,
                          loop=loop, loop_start=loop_start))
    return chans


def bwav_pcm(d, o):
    chs = bwav_info(d, o)
    pcm = []
    for c in chs:
        if c['codec'] == 1:
            pcm.append(dsp.decode(d[o + c['off']:], c['coefs'], c['samples']))
        else:
            pcm.append(np.frombuffer(d[o + c['off']:o + c['off'] + 2 * c['samples']], '<i2').astype(np.int32))
    return dict(rate=chs[0]['rate'], pcm=pcm, codec=chs[0]['codec'], samples=chs[0]['samples'])

"""First-generation sound archive (BFSAR) and its wave containers (FWSD, FWAR, FWAV).

Replacing waves keeps every container at its original size: a size change of the
system sound archive makes the HOME program fail to start (2162-0002).
"""
from struct import pack_into, unpack_from

import numpy as np

from . import bars, dsp


def _align(v, a):
    return -(-v // a) * a


def refs(d, o):
    """Reference table at o: [(type, offset relative to o)]."""
    n = unpack_from('<I', d, o)[0]
    return [(unpack_from('<H', d, o + 4 + 8 * i)[0], unpack_from('<i', d, o + 8 + 8 * i)[0]) for i in range(n)]


class BFSAR:
    def __init__(s, d):
        s.d = d
        assert d[:4] == b'FSAR'
        secs = {unpack_from('<H', d, 0x14 + 12 * i)[0]: unpack_from('<II', d, 0x18 + 12 * i)
                for i in range(unpack_from('<H', d, 0x10)[0])}
        s.strg, s.info, s.file = secs[0x2000][0], secs[0x2001][0], secs[0x2002][0]
        b = s.strg + 8
        t, off = unpack_from('<Hxxi', d, b)
        st = b + off
        n = unpack_from('<I', d, st)[0]
        s.strings = []
        for i in range(n):
            ty, so, sz = unpack_from('<HxxiI', d, st + 4 + 12 * i)
            s.strings.append(d[st + so:st + so + sz - 1].decode('latin1'))
        ib = s.info + 8
        s.irefs = {unpack_from('<H', d, ib + 8 * i)[0]: ib + unpack_from('<i', d, ib + 8 * i + 4)[0] for i in range(8)}
        s.sounds = s._sounds()
        s.files = s._files()
        s.warcs = s._warcs()

    def _name(s, o, flags_off):
        flags = unpack_from('<I', s.d, flags_off)[0]
        return s.strings[unpack_from('<I', s.d, flags_off + 4)[0]] if flags & 1 else None

    def _sounds(s):
        d, t, out = s.d, s.irefs[0x2100], []
        for ty, off in refs(d, t):
            o = t + off
            file_id, player = unpack_from('<II', d, o)
            dty, doff = unpack_from('<Hxxi', d, o + 0x0c)
            wsd_index = unpack_from('<I', d, o + doff) if dty == 0x2202 else None
            out.append(dict(name=s._name(o, o + 0x14), file=file_id, player=player,
                            kind={0x2201: 'strm', 0x2202: 'wave', 0x2203: 'seq'}.get(dty, hex(dty)),
                            wsd_index=wsd_index[0] if wsd_index else None))
        return out

    def _files(s):
        d, t, out = s.d, s.irefs[0x2106], []
        for ty, off in refs(d, t):
            o = t + off
            lty, loff = unpack_from('<Hxxi', d, o)
            if lty == 0x220c:
                fty, foff, size = unpack_from('<HxxiI', d, o + loff)
                out.append((s.file + 8 + foff, size) if foff >= 0 else (None, 0))
            else:
                out.append((None, 0))
        return out

    def _warcs(s):
        d, t, out = s.d, s.irefs[0x2103], []
        for ty, off in refs(d, t):
            o = t + off
            out.append(dict(file=unpack_from('<I', d, o)[0], name=s._name(o, o + 8)))
        return out

    def groups(s):
        """Files stored inside FGRP blocks: {file id: (abs offset, size)}."""
        import re
        d, loc = s.d, {}
        for m in re.finditer(b'FGRP', d[s.file:]):
            g = s.file + m.start()
            ib = unpack_from('<I', d, g + 0x18)[0]
            fb = unpack_from('<I', d, g + 0x24)[0]
            for ty, off in refs(d, g + ib + 8):
                e = g + ib + 8 + off
                fid, rty, roff, size = unpack_from('<IHxxiI', d, e)
                loc[fid] = (g + fb + 8 + roff, size)
        return loc

    def file_offset(s, fid):
        o, n = s.files[fid]
        return (o, n) if o is not None else s.groups().get(fid, (None, 0))

    def file_bytes(s, fid):
        o, n = s.file_offset(fid)
        return s.d[o:o + n] if o is not None else None


def wsd_waves(b, index):
    """FWSD wave sound #index -> [(wave archive item id, wave index)]."""
    assert b[:4] == b'FWSD'
    base = unpack_from('<I', b, 0x18)[0] + 8
    wid_ty, wid_off = unpack_from('<Hxxi', b, base)
    wsd_ty, wsd_off = unpack_from('<Hxxi', b, base + 8)
    wtab = base + wid_off
    n = unpack_from('<I', b, wtab)[0]
    waves = [unpack_from('<II', b, wtab + 4 + 8 * i) for i in range(n)]
    sd = refs(b, base + wsd_off)
    o = base + wsd_off + sd[index][1]
    nty, noff = unpack_from('<Hxxi', b, o + 16)
    return [waves[unpack_from('<I', b, o + noff + off)[0]] for ty, off in refs(b, o + noff)]


def fwar_files(b):
    """[(abs offset, size)] of the FWAVs inside an FWAR."""
    assert b[:4] == b'FWAR'
    ib = unpack_from('<I', b, 0x18)[0]
    fb = unpack_from('<I', b, 0x24)[0]
    out = []
    for i in range(unpack_from('<I', b, ib + 8)[0]):
        ty, off, size = unpack_from('<HxxiI', b, ib + 12 + 12 * i)
        out.append((fb + 8 + off, size))
    return out


def rebuild_fwar(war, replace):
    """replace {wave index: fwav bytes}; returns an FWAR of identical length (0x20 alignment)."""
    ib = unpack_from('<I', war, 0x18)[0]
    fb = unpack_from('<I', war, 0x24)[0]
    files = fwar_files(war)
    out = bytearray(war[:files[0][0]])
    for i, (o, sz) in enumerate(files):
        b = replace.get(i, bytes(war[o:o + sz]))
        pos = _align(len(out), 0x20)
        out.extend(b'\0' * (pos - len(out)))
        pack_into('<II', out, ib + 12 + 12 * i + 4, pos - (fb + 8), len(b))
        out.extend(b)
    assert len(out) <= len(war), (len(out), len(war))
    out.extend(b'\0' * (len(war) - len(out)))
    return bytes(out)


def fwav_pcm(b):
    """Decode an FWAV: dict(enc, rate, loop, samples, chans, pcm, info, data)."""
    assert b[:4] == b'FWAV'
    info = unpack_from('<I', b, 0x18)[0]
    data = unpack_from('<I', b, 0x24)[0]
    enc, loop = b[info + 8], b[info + 9]
    rate, lstart, lend = unpack_from('<III', b, info + 0x0c)
    tab = info + 0x1c
    chans = []
    for i in range(unpack_from('<I', b, tab)[0]):
        ty, off = unpack_from('<Hxxi', b, tab + 4 + 8 * i)
        ci = tab + off
        sty, soff = unpack_from('<Hxxi', b, ci)
        aty, aoff = unpack_from('<Hxxi', b, ci + 8)
        so = data + 8 + soff
        if enc == 2:
            ai = ci + aoff
            chans.append(dict(off=so, coefs=unpack_from('<16h', b, ai), info=ai))
        else:
            chans.append(dict(off=so))
    pcm = []
    for ch in chans:
        if enc == 2:
            pcm.append(dsp.decode(b[ch['off']:], ch['coefs'], lend))
        elif enc == 1:
            pcm.append(np.frombuffer(b[ch['off']:ch['off'] + 2 * lend], '<i2').astype(np.int32))
        else:
            pcm.append(np.frombuffer(b[ch['off']:ch['off'] + lend], np.int8).astype(np.int32) << 8)
    return dict(enc=enc, rate=rate, loop=loop, samples=lend, chans=chans, pcm=pcm, info=info, data=data)


def fwav_from_bwav(d, o, gain=1.0, loop=False):
    """Build an FWAV from the successor BWAV at offset o (DSP passthrough or PCM16; re-encoded when gain != 1)."""
    chs = bars.bwav_info(d, o)
    n, codec, rate = chs[0]['samples'], chs[0]['codec'], chs[0]['rate']
    enc = 2 if codec == 1 else 1
    blobs = []
    for c in chs:
        ln = _align(n, 14) // 14 * 8 if enc == 2 else 2 * n
        raw = bytes(d[o + c['off']:o + c['off'] + ln])
        if gain != 1.0:
            p = dsp.decode(raw, c['coefs'], n) if enc == 2 else np.frombuffer(raw, '<i2').astype(np.int64)
            p = np.clip(np.round(p * gain), -32768, 32767).astype(np.int64)
            raw = dsp.encode(p, c['coefs']) if enc == 2 else p.astype('<i2').tobytes()
            assert len(raw) == ln
        blobs.append(raw)
    nc = len(chs)
    tab = 0x1c
    ci0 = 4 + 8 * nc
    ad0 = ci0 + 0x14 * nc
    info_len = _align(tab + ad0 + (0x2e * nc if enc == 2 else 0), 0x20)
    info = bytearray(info_len)
    info[:4] = b'INFO'
    pack_into('<I', info, 4, info_len)
    pack_into('<BBxxIIII', info, 8, enc, 1 if loop else 0, rate, 0, n, 0)
    pack_into('<I', info, tab, nc)
    soffs, so = [], 0x38
    for b in blobs:
        soffs.append(so)
        so = _align(so + 8 + len(b), 0x20) - 8
    for i, c in enumerate(chs):
        pack_into('<HxxI', info, tab + 4 + 8 * i, 0x7100, ci0 + 0x14 * i)
        ci = tab + ci0 + 0x14 * i
        if enc == 2:
            adp = tab + ad0 + 0x2e * i
            pack_into('<HxxIHxxiI', info, ci, 0x1f00, soffs[i], 0x0300, adp - ci, 0)
            pack_into('<16hHhhHhh', info, adp, *c['coefs'], blobs[i][0], 0, 0, blobs[i][0] if loop else 0, 0, 0)
        else:
            pack_into('<HxxIHxxiI', info, ci, 0x1f00, soffs[i], 0, -1, 0)
    data = bytearray(8 + so)
    data[:4] = b'DATA'
    pack_into('<I', data, 4, len(data))
    for b, s in zip(blobs, soffs):
        data[8 + s:8 + s + len(b)] = b
    hdr = bytearray(0x40)
    hdr[:4] = b'FWAV'
    pack_into('<HHI', hdr, 4, 0xfeff, 0x40, 0x00010200)
    pack_into('<IHxx', hdr, 12, 0x40 + len(info) + len(data), 2)
    pack_into('<HxxII', hdr, 0x14, 0x7000, 0x40, len(info))
    pack_into('<HxxII', hdr, 0x20, 0x7001, 0x40 + len(info), len(data))
    return bytes(hdr + info + data)


def loudness(pcm, win=480):
    """Max short-term RMS over all channels."""
    best = 0.0
    for p in pcm:
        p = np.asarray(p, float)
        if len(p) < win:
            p = np.pad(p, (0, win - len(p)))
        c = np.cumsum(np.concatenate([[0], p * p]))
        best = max(best, float(np.sqrt((c[win:] - c[:-win]).max() / win)))
    return best


def match_gain(reference_pcm, new_pcm, tol_db=1.5):
    """Gain that brings new_pcm to the loudness of reference_pcm (capped below clipping)."""
    g = loudness(reference_pcm) / max(loudness(new_pcm), 1e-6)
    pk = max(float(np.abs(np.asarray(p)).max()) for p in new_pcm)
    g = min(g, 32000.0 / max(pk, 1.0))
    return 1.0 if abs(20 * np.log10(g)) < tol_db else g

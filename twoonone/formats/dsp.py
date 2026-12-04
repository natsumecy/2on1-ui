"""DSP-ADPCM (GameCube/Wii/Switch 4-bit ADPCM, 14 samples per 8-byte frame)."""
import numpy as np


def decode(data, coefs, nsamples, hist1=0, hist2=0):
    out = np.zeros(nsamples, np.int32)
    n = p = 0
    c = [(coefs[2 * i], coefs[2 * i + 1]) for i in range(8)]
    while n < nsamples:
        hdr = data[p]
        p += 1
        scale = 1 << (hdr & 0xf)
        c1, c2 = c[hdr >> 4]
        for k in range(14):
            if n >= nsamples:
                break
            b = data[p + k // 2]
            nib = (b >> 4) if k % 2 == 0 else (b & 0xf)
            if nib >= 8:
                nib -= 16
            s = ((nib * scale) << 11) + 1024 + c1 * hist1 + c2 * hist2
            s >>= 11
            s = max(-32768, min(32767, s))
            out[n] = s
            hist2, hist1 = hist1, s
            n += 1
        p += 7
    return out


def encode(pcm, coefs):
    """Encode with given coefficients: per frame, brute force over 8 predictors x 12 scales."""
    pcm = np.asarray(pcm, np.int64)
    n = len(pcm)
    nf = -(-n // 14)
    x = np.zeros(nf * 14, np.int64)
    x[:n] = pcm
    C = np.array([(coefs[2 * i], coefs[2 * i + 1]) for i in range(8)], np.int64)
    P = np.repeat(np.arange(8), 12)
    S = np.tile(np.arange(12), 8)
    c1, c2, sc = C[P, 0], C[P, 1], (1 << S)
    out = bytearray()
    h1 = h2 = 0
    for f in range(nf):
        fr = x[f * 14:(f + 1) * 14]
        a1 = np.full(96, h1, np.int64)
        a2 = np.full(96, h2, np.int64)
        nib = np.zeros((96, 14), np.int64)
        err = np.zeros(96)
        for k in range(14):
            pred = c1 * a1 + c2 * a2
            q = np.round(((fr[k] << 11) - pred - 1024) / (sc << 11)).astype(np.int64)
            q = np.clip(q, -8, 7)
            s = np.clip(((q * sc) << 11) + 1024 + pred >> 11, -32768, 32767)
            nib[:, k] = q
            err += (s - fr[k]).astype(float) ** 2
            a2 = a1
            a1 = s
        b = int(np.argmin(err))
        out.append((P[b] << 4) | S[b])
        for k in range(0, 14, 2):
            out.append(((nib[b, k] & 0xf) << 4) | (nib[b, k + 1] & 0xf))
        h1, h2 = int(a1[b]), int(a2[b])
    return bytes(out)

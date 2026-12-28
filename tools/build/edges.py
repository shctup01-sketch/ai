#!/usr/bin/env python3
"""Lighter edges for the figures' sheets: python3 tools/build/edges.py <folder or .webp> ... [--step 8] [--dry]
Half of a held weapon's sheet is its transparency (thin edges, 170 levels of it). Kept in steps of 8 of 255 no edge moves by more than 4 of 255 (the monsters' sheets are kept to within 9)
and the sheet is a sixth smaller. Only the ALPH chunk is written anew: the colours (VP8) stay byte for byte, clear stays clear and solid stays solid. A second run changes nothing.
The top steps are laid around what index.html asks of an edge: 250 and over is solid (a composed figure's edges between 150 and 250 become 150), 235 and over stays on the 2D stage."""
import io, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image


def chunks(b):
    i = 12; o = []
    while i + 8 <= len(b): n = struct.unpack('<I', b[i + 4:i + 8])[0]; o.append((b[i:i + 4], b[i + 8:i + 8 + n])); i += 8 + n + (n & 1)
    return o


def one(a):
    f, step, dry = a; b = open(f, 'rb').read()
    if b[:4] != b'RIFF' or b[8:12] != b'WEBP': return f, 0, 0, 0
    C = chunks(b); D = dict(C)
    if b'ALPH' not in D or b'VP8 ' not in D or b'ANIM' in D: return f, 0, 0, 0
    A = np.array(Image.open(io.BytesIO(b)).convert('RGBA'))[..., 3]; L = np.array([*range(0, 233, step), 236, 240, 246, 252, 255]); q = L[np.abs(L[None, :] - np.arange(256)[:, None]).argmin(1)][A].astype(np.uint8)
    e = int(np.abs(q.astype(int) - A).max())
    if not e: return f, len(b), len(b), 0
    im = np.zeros(A.shape + (4,), np.uint8); im[..., 3] = q; o = io.BytesIO(); Image.fromarray(im, 'RGBA').save(o, 'WEBP', quality=1, alpha_quality=100, method=6); n = dict(chunks(o.getvalue()))[b'ALPH']
    if len(n) > len(D[b'ALPH']) * .97: return f, len(b), len(b), 0
    B = b''.join(k + struct.pack('<I', len(v)) + v + b'\0' * (len(v) & 1) for k, v in ((k, n if k == b'ALPH' else v) for k, v in C)); B = b'RIFF' + struct.pack('<I', len(B) + 4) + b'WEBP' + B
    N = np.array(Image.open(io.BytesIO(B)).convert('RGBA')); assert (N[..., 3] == q).all(), f
    if not dry: open(f, 'wb').write(B)
    return f, len(b), len(B), e


if __name__ == '__main__':
    a = sys.argv[1:]; dry = '--dry' in a; step = int(a[a.index('--step') + 1]) if '--step' in a else 8; F = []
    for p in [x for i, x in enumerate(a) if not x.startswith('--') and (not i or a[i - 1] != '--step')]:
        F += [p] if os.path.isfile(p) else sorted(os.path.join(d, x) for d, _, fs in os.walk(p) for x in fs if x.endswith('.webp'))
    with ProcessPoolExecutor(3) as X: R = [r for r in X.map(one, [(f, step, dry) for f in F], chunksize=8) if r[1]]
    c = [r for r in R if r[1] != r[2]]; print('%d sheets, %d changed: %.1f -> %.1f MB, an edge moves by %d of 255 at most' % (len(R), len(c), sum(r[1] for r in R) / 1e6, sum(r[2] for r in R) / 1e6, max([r[3] for r in c] or [0])))

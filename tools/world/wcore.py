# shared numeric helpers for the world generator: hash noise that can be sampled at any coordinates (so a block's fine detail lines up with
# its neighbours), smoothstep, colour helpers
import numpy as np
def _h(ix, iz, s):
    n = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + np.int64(s) * 1442695041) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    n = n ^ (n >> 16)
    return (n & 0xffffff).astype(np.float32) / np.float32(16777216.0)
def vn(x, z, s=0):
    xi = np.floor(x); zi = np.floor(z); fx = (x - xi).astype(np.float32); fz = (z - zi).astype(np.float32)
    u = fx * fx * (3 - 2 * fx); v = fz * fz * (3 - 2 * fz); xi = xi.astype(np.int64); zi = zi.astype(np.int64)
    a = _h(xi, zi, s); b = _h(xi + 1, zi, s); c = _h(xi, zi + 1, s); d = _h(xi + 1, zi + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
def fbm(x, z, o=4, s=0, gain=0.5):
    t = np.zeros(np.broadcast(x, z).shape, np.float32); a = 0.5; f = 1.0; n = 0.0
    for k in range(o): t += vn(x * f + k * 17.3, z * f - k * 9.1, s + k * 101) * a; n += a; f *= 2.03; a *= gain
    return t / n
def ridged(x, z, o=3, s=0):
    t = np.zeros(np.broadcast(x, z).shape, np.float32); a = 0.5; f = 1.0; n = 0.0
    for k in range(o): t += (1 - np.abs(vn(x * f + k * 31.7, z * f + k * 5.3, s + k * 77) * 2 - 1)) * a; n += a; f *= 2.1; a *= 0.5
    return t / n
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
C45 = 0.7071067811865476
def to_game(X, Z, XT, ZT): return (X - XT) * C45 - (Z - ZT) * C45, (X - XT) * C45 + (Z - ZT) * C45
def to_map(x, z, XT, ZT): return XT + (x + z) * C45, ZT + (z - x) * C45

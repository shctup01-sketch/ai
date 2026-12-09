# dungeons: the rock between the chambers reads as rock, not as more floor. Run ONCE on freshly generated g_ files
# (after footfix.py):  python3 dunshade.py [write]
# The lit slopes gen_d gives the ridge looked like open ground nobody could walk on; the ground picture is darkened from
# the edge of the blocked rock (under props too, hidden by them) to near black 2 m in,
# keeping its grain, with a faint rim of light where floor meets rock.
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = 'rpg/world'; W = json.load(open(D + '/world.json')); n = 0
for k in W['blocks']:
    bi, bj = map(int, k.split('_'))
    if bi * 256 < 6000: continue
    d = np.array(Image.open('%s/d_%s.png' % (D, k)).convert('RGB')); b = (d[..., 0] & 1) == 1
    if not b.any() or b.all(): continue
    dt = ndi.distance_transform_edt(b) * 0.5                       # metres into the rock
    f = np.clip(1 - (dt - 0.1) / 1.8, 0.14, 1.0); f = ndi.gaussian_filter(f, 1.2)
    rim = np.exp(-((dt - 0.6) / 0.45) ** 2) * (dt > 0) * 0.10      # the edge catches a little light
    f = np.repeat(f, 2, axis=1); rim = np.repeat(rim, 2, axis=1)    # g is 1024 x 512 over the same block
    gf = '%s/g_%s.webp' % (D, k); g = np.asarray(Image.open(gf).convert('RGB')).astype(np.float32)
    rng = np.random.default_rng(bi * 1000 + bj); grain = 1 + ndi.gaussian_filter(rng.standard_normal(f.shape).astype(np.float32), 1.5) * 0.35 * (1 - f)
    out = np.clip(g * (f * grain)[..., None] + rim[..., None] * np.array([150, 135, 110]), 0, 255).astype(np.uint8)
    n += 1
    if len(sys.argv) > 1: Image.fromarray(out).save(gf, quality=84, method=4)
print('dungeon blocks shaded', n)

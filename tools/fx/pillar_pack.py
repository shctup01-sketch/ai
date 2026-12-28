#!/usr/bin/env python3
"""python3 tools/fx/pillar_pack.py <dir> -> rpg/fx/pillar.webp : 48 fire frames of 144x288 (12 a row: 12 eruption, 24 standing (a seamless loop), 12 dying) · below them the split ground 480x288, its glow 480x288 (alpha = brightness, drawn additively), 8 stones 48 px (from meteor.webp)"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
D = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '../../rpg/fx/pillar.webp'); W, Hh = 144, 288
def fr(i):
    a = np.asarray(Image.merge('RGBA', [c.resize((W, Hh), Image.LANCZOS) for c in Image.open(f'{D}/raw_{i:03d}.png').split()]), float) / 255          # colour already multiplied by its cover
    y = (np.arange(Hh) + .5)[:, None, None] / Hh; x = np.abs((np.arange(W) + .5)[None, :, None] / W - .5) * 2; return a * np.clip(y / .16, 0, 1) ** 1.3 * np.clip((1 - x) / .14, 0, 1) * np.clip((1 - y) / .05, 0, 1)   # soft at the picture's edges
f = [fr(i) for i in range(60)]; L = [f[36 + i] * (1 - i / 10) + f[12 + i] * (i / 10) if i < 10 else f[12 + i] for i in range(24)]; A = f[:12] + L + f[46:58]
S = Image.new('RGBA', (W * 12, Hh * 5), (0, 0, 0, 0))
for i, a in enumerate(A):
    k = np.maximum(a[..., 3:], 1e-3); q = np.dstack([np.clip(a[..., :3] / k, 0, 1), a[..., 3]]); S.paste(Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8), 'RGBA'), (i % 12 * W, i // 12 * Hh))
S.paste(Image.open(D + '/ground.png').convert('RGBA').resize((480, 288), Image.LANCZOS), (0, Hh * 4))
h = np.asarray(Image.open(D + '/ground_hot.png').convert('RGB').filter(ImageFilter.MedianFilter(3)).resize((480, 288), Image.LANCZOS), float) / 255; r, g, b = h[..., 0], h[..., 1], h[..., 2]; g = np.clip(g + r * .20, 0, 1); a = np.maximum(np.maximum(r, g), b); k = np.maximum(a, 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([r / k, g / k, b / k * .8, a]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (480, Hh * 4))
M = Image.open(os.path.join(H, '../../rpg/fx/meteor.webp')).convert('RGBA')
for i in range(8): S.paste(M.crop((704 + i % 6 * 48, 448 + i // 6 * 48, 752 + i % 6 * 48, 496 + i // 6 * 48)), (960 + i * 48, Hh * 4))
S.save(OUT, quality=78, alpha_quality=82, method=6); print(S.size, os.path.getsize(OUT))

#!/usr/bin/env python3
"""python3 tools/fx/meteor_pack.py <dir with meteor.py's pictures> -> rpg/fx/meteor.webp : crater 704x408 at 0,0 · its glow at 0,408 (alpha = brightness, drawn additively) · 12 tumbling rocks 112 px and 8 stones 48 px in the right-hand columns"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/meteor.webp'); CW, CH = 704, 408
A = Image.new('RGBA', (CW + 336, CH * 2), (0, 0, 0, 0)); A.paste(Image.open(D + '/crater.png').convert('RGBA').resize((CW, CH), Image.LANCZOS), (0, 0))
h = np.asarray(Image.open(D + '/crater_hot.png').convert('RGB').filter(ImageFilter.MedianFilter(3)).resize((CW, CH), Image.LANCZOS), float) / 255
y, x = np.mgrid[0:CH, 0:CW]; e = np.hypot((x / CW - .5) / .235, (y / CH - .455) / .29); h *= np.clip((1.12 - e) * 6, 0, 1)[..., None]     # only the inside of the hole glows
r, g, b = h[..., 0], h[..., 1], h[..., 2]; g = np.clip(g + r * .20, 0, 1); a = np.maximum(np.maximum(r, g), b); k = np.maximum(a, 1e-3); G = np.dstack([r / k, g / k, b / k * .8, a]); A.paste(Image.fromarray((np.clip(G, 0, 1) * 255).astype(np.uint8), 'RGBA'), (0, CH))
for i in range(12): A.paste(Image.open(f'{D}/rock_{i:02d}.png').convert('RGBA').resize((112, 112), Image.LANCZOS), (CW + i % 3 * 112, i // 3 * 112))
for i in range(8): A.paste(Image.open(f'{D}/stone_{i}.png').convert('RGBA').resize((48, 48), Image.LANCZOS), (CW + i % 6 * 48, 448 + i // 6 * 48))
A.save(OUT, quality=88, alpha_quality=92, method=6); print(A.size, os.path.getsize(OUT))

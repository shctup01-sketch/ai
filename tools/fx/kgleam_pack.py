#!/usr/bin/env python3
"""python3 tools/fx/kgleam_pack.py <dir> -> rpg/fx/kgleam.webp (512x216): what the iron of fx/kchain.webp mirrors of a cold sky (kchain.py <dir> gleam), in the same places as there: 4 chain tiles 124x72 (every 128) · hook 192x144 at (0,72) · stake 72x144 at (200,72). Added to the picture as light: the strength is in the alpha, the colour a cold white"""
import sys, os
import numpy as np
from PIL import Image
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/kgleam.webp'); S = Image.new('RGBA', (512, 216), (0, 0, 0, 0))
def rs(p, w, h, tile=False):
    a = np.asarray(Image.open(p).convert('RGBA'), float) / 255; l = (a[..., :3] @ [.3, .59, .11]) * a[..., 3]
    if tile: l = np.concatenate([l, l, l], 1)                                   # resized with its neighbours so the ends still meet
    l = np.asarray(Image.fromarray(l.astype(np.float32)).resize((w * (3 if tile else 1), h), Image.LANCZOS)).clip(0, 1); l = l[:, w:2 * w] if tile else l
    l = np.clip((l - .06) / .94, 0, 1) ** 1.1; k = l[..., None] ** 2; c = np.array([.66, .80, 1.]) * (1 - k) + np.array([.93, .97, 1.]) * k      # the faint parts are bluer than the bright ones
    return Image.fromarray((np.dstack([c, l]).clip(0, 1) * 255).astype(np.uint8), 'RGBA')
for k in range(4):
    t = rs(f'{D}/g_tile_{k}.png', 124, 72, True); S.paste(t.crop((122, 0, 124, 72)), (k * 128, 0)); S.paste(t.crop((0, 0, 2, 72)), (k * 128 + 126, 0)); S.paste(t, (k * 128 + 2, 0))
S.paste(rs(f'{D}/g_hook.png', 192, 144), (0, 72)); S.paste(rs(f'{D}/g_pin.png', 72, 144), (200, 72)); S.save(OUT, quality=88, alpha_quality=90, method=6); print(os.path.getsize(OUT))

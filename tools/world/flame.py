# The game's own fire (fx/knight.webp) as small pictures for a brazier, with a soft shine round it: the same as dungeon.py makes, one size
import math, os
import numpy as np
from PIL import Image, ImageFilter


def frames(rpg, width, K, box=(0, 680, 160, 208, 9, 14), high=1.12, tint=(1, 1.12, 1.1), rich=0.8, foot=0.14, soft=0.28, shine=0.42):
    sh = Image.open(os.path.join(rpg, 'fx', 'knight.webp')).convert('RGBA'); fx, fy, fw, fh, col, cnt = box; tw = round(width * K); th = round(tw * fh / fw * high); soft *= K * width / 0.9; pad = math.ceil(soft * 2.2); out = []
    for m in range(cnt):
        f = np.array(sh.crop((fx + m % col * fw, fy + m // col * fh, fx + m % col * fw + fw, fy + m // col * fh + fh)).convert('RGBa').resize((tw, th), Image.LANCZOS)).astype(float) / 255; c, a = f[..., :3], f[..., 3:]
        g = c.sum(2, keepdims=True) / 3; c = (g + (c - g) * rich) * np.array(tint); a = np.clip(np.maximum(a, c.max(2, keepdims=True)), 0, 1); fade = np.clip((th - np.arange(th) - 0.5) / max(1, th * foot), 0, 1)[:, None, None]; f = np.pad(np.dstack([c * fade, a * fade]).clip(0, 1), ((pad, pad), (pad, pad), (0, 0)))
        glow = np.array(Image.fromarray((f[..., :3].max(2) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(soft))).astype(float)[..., None] / 255 * shine; f = np.dstack([f[..., :3] + glow * np.array([255, 176, 96]) / 255 * (1 - f[..., 3:]), f[..., 3:] + glow * (1 - f[..., 3:])]).clip(0, 1); a = f[..., 3:]
        out.append((np.dstack([f[..., :3] / np.maximum(a, 1e-4), a]).clip(0, 1) * 255 + 0.5).astype(np.uint8))
    return out, pad

#!/usr/bin/env python3
"""Brings the light parts of the townspeople down to those of the new map's houses, so that white clothes do not float over the ground.

   python3 tools/npcs/light.py <npcs folder as it was drawn> <npcs folder of the new map> [bright] [ids...]

Always from the pictures as they were drawn (rpg/npcs on the branch of the running game), never from ones already done: a second time would darken them again.
teleporter, tailor and cartographer were drawn anew for the new map (faces that can be seen): theirs come from tools/autorig/npcstrip.py, not from the running game.
Brightness alone: a point's red, green and blue go down by the same share, so its colour stays. What is darker than KNEE stays as it is; above it the light is pressed together evenly until
the lightest 3 % of a person reach "bright" (the houses of Harben: 135 to 168). How far a point goes down is told by the light of the cloth or skin round it (edges kept), not by its own, so
folds and faces keep their drawing. One curve for a whole strip, so nothing flickers. Whoever is not brighter than that is copied as it is.
The soft shadow on the ground, the sizes and npcs.json stay; so do the portraits (port.webp), which are shown in windows and not on the ground."""
import json, os, shutil, sys
import numpy as np
from PIL import Image
LW = np.array([.299, .587, .114]); KNEE = 62; R = 3; EPS = 18 ** 2

def light(a): return a[..., :3] @ LW
def top(a): return float(np.percentile(light(a)[a[..., 3] > 200], 97))
def box(v):
    v = np.pad(v, ((R + 1, R), (R + 1, R))).cumsum(0).cumsum(1); n = 2 * R + 1; return v[n:, n:] - v[:-n, n:] - v[n:, :-n] + v[:-n, :-n]
def smooth(L, A):   # a guided filter over what is seen: even within a cloth, sharp where one ends
    w = np.maximum(box(A), 1e-6); m = box(L * A) / w; v = np.maximum(box(L * L * A) / w - m * m, 0); k = v / (v + EPS); return (box(k * A) / w) * L + box((1 - k) * m * A) / w
def press(a, bright, w):
    """w: how wide one picture of the strip is"""
    t = top(a)
    if t <= bright + 1: return None
    L = light(a); A = a[..., 3] / 255; S = np.maximum(np.concatenate([smooth(L[:, x:x + w], A[:, x:x + w]) for x in range(0, L.shape[1], w)], 1), 1); seen = a[..., 3] > 200; lo, up = .2, 1.
    for _ in range(12):   # the share left above the knee that brings the lightest 3 % to "bright"
        c = (lo + up) / 2; f = np.where(S > KNEE, KNEE + (S - KNEE) * c, S) / S; lo, up = (lo, c) if np.percentile((L * f)[seen], 97) > bright else (c, up)
    o = a.copy(); o[..., :3] *= f[..., None]; return o

if __name__ == '__main__':
    src, out = sys.argv[1:3]; rest = sys.argv[3:]; bright = float(rest.pop(0)) if rest and rest[0].replace('.', '').isdigit() else 160; J = json.load(open(f'{src}/npcs.json', encoding='utf8'))
    for k in rest or [k for k in J if k[0] != '_' and not J[k].get('join')]:   # "join": made for the new map, already as bright as they should be
        f = J[k]['s'].split('/', 1)[1]; a = np.asarray(Image.open(f'{src}/{f}').convert('RGBA'), np.float64); o = press(a, bright, J[k]['trim'][2]); os.makedirs(os.path.dirname(f'{out}/{f}'), exist_ok=True)
        if o is None: shutil.copyfile(f'{src}/{f}', f'{out}/{f}'); print(f'{k:14s} {top(a):5.0f}  as it was'); continue
        Image.fromarray((o + .5).clip(0, 255).astype(np.uint8), 'RGBA').save(f'{out}/{f}', quality=90, alpha_quality=95, method=6); b = np.asarray(Image.open(f'{out}/{f}').convert('RGBA'), np.float64)
        assert b.shape == a.shape; print(f'{k:14s} {top(a):5.0f} -> {top(b):4.0f}   {os.path.getsize(f"{src}/{f}") >> 10} -> {os.path.getsize(f"{out}/{f}") >> 10} KB')

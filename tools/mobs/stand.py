"""The monsters of the open lands, painted by material (2026-12-31; takes the place of the sharpening of 2026-12-30, which made them chrome and grey stone).

    python -I -X utf8 tools/mobs/stand.py <out folder> [sprite names]        run at the root of the repository; without names: all in RULES

The colours are taken anew from the sheets before they were darkened for the new map (version 390, BASE); the outline and the shadow under the
feet stay those of now, to the last point. Nothing is sharpened any more. On the body alone:
  material   each monster has rules (RULES) that tell its materials apart by hue, colourfulness and lightness of the neighbourhood, so that a whole
             patch of cloth is cloth. Each material has its own grain, its own ceiling of brightness and its own kind of highlight (MAT): cloth, straw,
             bark and stone stay dull, leather gets a narrow quiet sheen, skin a broad warm one, wet hide a small bright one, steel a hard cool one
  grain      the hard white and black points of the old texture are held within limits (a soft stop, no blur over edges)
  form       light from the upper left, as the shadows on the ground fall to the right: the figure is round, not lit alike everywhere
  tone       every monster is brought to its own level (LEVEL) against the ground of its land; colour is not taken away to do that
All frames of a monster go through the same sums with the same numbers. The picture of a frame is made from that frame alone; only the question of
which material a place is, and its broad colour, is settled together with the frames just before and after it, in the order the game plays them
(sheet n and sheet nb in turn), and only where the colour stays the same: so nothing shimmers and nothing leaves a trail.
Nothing but standard Python, numpy, Pillow and git."""
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image

BASE, LIVE = '4e186f19', '147f12db'      # LIVE: version 391, for figures that came with the new map
LUM = np.array([.299, .587, .114], np.float32)
CAST = np.array([1.05, 1., 1.06], np.float32); CAST /= CAST @ LUM          # the green light of the fields; the beach has a warm one of its own and needs next to nothing
SAND = np.array([.99, 1., 1.02], np.float32); SAND /= SAND @ LUM; BEACH = ('hull_barnacle', 'kelp_tangle', 'lizard_bog')

# grain (1 point), relief (3 points), folds and muscles (a hand's width): how much of each is left; up, down: where the soft stop sits for lights and for gaps;
# top: ceiling of brightness; sat: colour; sheen: light added in the highlight, how narrow it is, its colour
MAT = {
    #            grain relief folds   up  down  top   sat  sheen sharp  colour of the highlight
    'cloth':   ( .70, 1.15, 1.30,    32,  60,  190, 1.02,   0, 2.0, (200, 196, 186)),
    'straw':   ( .85, 1.20, 1.25,    40,  66,  205,  .95,   8, 4.0, (226, 206, 160)),
    'leather': ( .68, 1.15, 1.35,    28,  60,  184, 1.14,  46, 5.0, (236, 218, 198)),
    'skin':    ( .66, 1.15, 1.35,    32,  60,  208, 1.14,  28, 2.5, (246, 214, 176)),
    'hide':    ( .74, 1.18, 1.35,    32,  62,  200, 1.10,  56, 5.0, (228, 234, 226)),     # wet or scaly
    'fur':     ( .82, 1.22, 1.35,    40,  62,  206, 1.02,  16, 2.5, (220, 214, 206)),
    'bone':    ( .70, 1.18, 1.35,    34,  68,  214, 1.04,  20, 3.0, (250, 238, 210)),
    'steel':   ( .95, 1.35, 1.60,    60,  70,  222,  .45,  75, 4.0, (216, 230, 248)),
    'stone':   ( .74, 1.25, 1.45,    32,  70,  204, 1.00,   6, 4.0, (200, 200, 200)),
    'bark':    ( .78, 1.28, 1.40,    34,  70,  196, 1.00,   4, 4.0, (206, 190, 160)),
    'leaf':    ( .72, 1.15, 1.30,    32,  60,  190,  .98,  20, 4.0, (214, 226, 190)),
    'feather': ( .74, 1.15, 1.35,    32,  60,  216, 1.04,  12, 3.0, (236, 234, 230)),
}
CON = 1.14          # light against dark about the middle of the figure

# per monster: LEVEL (middle brightness of the body on the standing sheet), GRAIN (how far the points differ from their neighbours, 12 to 14 on a villager) and its materials. The first entry is what everything is that no later rule takes.
# rule: material, hue (from, to, in degrees; None = any), colourfulness (from, to), lightness (from, to), then what is changed:
#   tint (r, g, b), t = how much of it, k = brightness of this material against the rest, sat = colourfulness on top of the material's
#   sh = how much of the material's highlight, gr = how much of its grain and relief, dn = how deep its dark gaps go; dome = how round the patch itself is (a belly without folds); near = 1: judged by the point and its next neighbours (thorns, ribs), not by the wider place
R = lambda mat, h=None, s=(0, 1), v=(0, 255), tint=None, t=0., k=1., sat=1., sh=1., gr=1., dn=1., dome=0., near=0: (mat, h, s, v, tint, t, k, sat, sh, gr, dn, dome, near)
LINEN = R('cloth', None, (0, .33), (150, 255), tint=(178, 160, 132), t=.45, k=.86)
RED = lambda *c: R('cloth', (-30, 11), (.42, 1), (34, 255), tint=c, t=.35, sat=.9)
RULES = {
    'goblin_bog':      (68, 18, [R('skin', tint=(114, 116, 82), t=.5), R('leather', (0, 26), (.36, 1), tint=(104, 66, 42), t=.4, k=.95), R('bone', None, (0, .24), (150, 255), tint=(196, 184, 152), t=.3)]),
    'spider_forest':   (62, 20, [R('fur', tint=(98, 66, 44), t=.25), R('hide', (0, 21), (.55, 1), tint=(92, 46, 30), t=.35), R('fur', None, (0, .30), (120, 255), tint=(176, 158, 128), t=.45, k=.74)]),
    'scarecrow_golem': (78, 18.5, [R('straw', tint=(148, 120, 84), t=.5, k=.95), R('cloth', (0, 27.5), (.45, 1), tint=(112, 74, 50), t=.45, k=.9), R('cloth', (0, 19), (.62, 1), (40, 255), tint=(132, 56, 34), t=.35), R('straw', (36, 60), (.38, 1), (150, 255), tint=(176, 146, 94), t=.4, k=.9)]),
    'goblin_thief':    (82, 18.5, [R('cloth', tint=(112, 72, 44), t=.3), R('skin', (31, 70), (.42, 1), tint=(112, 116, 74), t=.62), R('cloth', None, (0, .40), (120, 255), tint=(164, 146, 114), t=.4, k=.85)]),
    'bandit_nomad':   (82, 18, [R('cloth', tint=(106, 110, 116), t=.5), R('leather', (0, 32), (.42, 1), tint=(118, 72, 42), t=.35), R('cloth', (18, 40), (.24, .42), (110, 255), tint=(172, 150, 116), t=.4, k=.9), R('cloth', None, (0, .3), (172, 255), tint=(180, 162, 134), t=.55, k=.88)]),
    'troll_stone':     (78, 16, [R('stone', tint=(124, 118, 98), t=.55), R('cloth', (0, 26.5), (.40, 1), (50, 255), tint=(122, 74, 48), t=.45), R('bark', (36, 80), (.27, 1), tint=(98, 106, 62), t=.5)]),
    'bandit_grunt':    (72, 18.5, [R('leather', tint=(98, 68, 48), t=.3), RED(128, 34, 30), LINEN]),
    'bandit_desert':   (66, 18.5, [R('leather', tint=(116, 76, 46), t=.35), RED(136, 40, 30), LINEN]),
    'toadfolk':       (76, 20, [R('hide', tint=(120, 116, 72), t=.4), R('skin', None, (0, .27), (165, 255), tint=(196, 170, 118), t=.6, k=.84, sh=.4, dome=1.2)]),
    'goblin_shaman':   (74, 18.5, [R('cloth', tint=(104, 74, 92), t=.3), R('leather', (4, 26), (.28, 1), (30, 200), tint=(108, 76, 52), t=.3), R('skin', (27, 75), (.27, 1), tint=(120, 118, 86), t=.62), R('bone', (5, 60), (0, .24), (170, 255), tint=(190, 176, 146), t=.35, k=.9), R('hide', (262, 300), (.3, 1), sat=1.15), R('hide', (-60, -32), (.3, 1), sat=1.15)]),
    'poacher':        (70, 19, [R('leather', tint=(96, 74, 50), t=.45), R('cloth', (40, 90), (.3, 1), tint=(86, 96, 50), t=.5, sat=.95, k=.92), R('bark', (20, 32), (.62, 1), (105, 255), tint=(140, 88, 48), t=.3), LINEN]),
    'treant':          (80, 18, [R('bark', tint=(120, 98, 76), t=.45), R('leaf', (44, 100), (.38, 1), tint=(84, 104, 48), t=.6, k=.82), R('skin', (18, 38), (.2, .42), (185, 255), tint=(192, 168, 132), t=.3, k=.9)]),
    'wolf_grey':       (80, 19, [R('fur', tint=(106, 96, 88), t=.7, k=.94), R('fur', None, (0, .22), (145, 255), tint=(182, 164, 140), t=.75, k=.96)]),
    'werewolf':       (54, 18, [R('fur', tint=(84, 74, 66), t=.55, sh=.3, gr=1.5, dn=1.2), R('skin', None, (0, .36), (112, 255), tint=(138, 122, 100), t=.55, k=.86, sh=.35), R('leather', (-10, 25), (.24, 1), (15, 110), tint=(88, 58, 42), t=.45)]),
    'ratman':          (68, 18, [R('fur', tint=(108, 94, 80), t=.3), R('leather', (0, 30), (.44, 1), (30, 130), tint=(98, 64, 42), t=.35), R('skin', (-30, 23), (.14, .44), (130, 255), tint=(178, 134, 118), t=.4, k=.86), R('fur', None, (0, .2), (160, 255), tint=(178, 162, 142), t=.4, k=.82)]),
    'bone_outlaw':    (56, 21, [R('leather', tint=(80, 66, 54), t=.3), R('leather', (8, 30), (.38, 1), (55, 200), tint=(112, 74, 46), t=.35), R('bone', None, (0, .36), (105, 255), tint=(196, 178, 144), t=.5, k=.84, gr=1.7, dn=2.4, near=1)]),
    'kobold_miner':    (84, 18, [R('cloth', tint=(108, 88, 70), t=.35), R('leather', (20, 28), (.5, 1), (25, 130), tint=(104, 68, 42), t=.35), R('hide', (0, 23), (.33, 1), (62, 255), tint=(160, 88, 64), t=.45), R('cloth', (26, 42), (.34, .62), (90, 255), tint=(140, 112, 70), t=.4), R('cloth', None, (0, .3), (160, 255), tint=(174, 154, 128), t=.4, k=.84), R('steel', None, (0, .15), (20, 170), k=.75)]),
    'kobold_smith':   (83, 19, [R('leather', tint=(98, 74, 50), t=.55, k=.9), R('steel', None, (0, .33), (45, 130), tint=(104, 102, 100), t=.55, k=.86, sh=.6), R('hide', (-10, 17), (.43, 1), (62, 255), tint=(160, 68, 48), t=.3, sh=.7), LINEN, R('steel', None, (0, .17), (10, 170), sh=.8)]),
    'canyon_harpy':   (90, 18, [R('feather', tint=(120, 108, 102), t=.3), R('feather', None, (0, .2), (135, 255), tint=(188, 176, 156), t=.75, k=.86), R('feather', (-20, 16), (.3, 1), tint=(118, 50, 38), t=.45, k=.8, sat=.82)]),
    'beast_thorn':    (57, 21, [R('hide', tint=(88, 70, 56), t=.4, sh=.45, gr=1.2, dn=1.3), R('bone', None, (0, .40), (112, 255), tint=(200, 178, 138), t=.5, k=1.02, sh=.6, near=1)]),
    'golem_moss':      (70, 18.5, [R('stone', tint=(122, 122, 106), t=.45), R('bark', (36, 80), (.24, 1), (20, 175), tint=(88, 100, 54), t=.5), R('cloth', (10, 33), (.42, 1), tint=(104, 72, 48), t=.45)]),
    'hyena_spot':      (74, 18, [R('fur', tint=(96, 82, 70), t=.3), R('fur', None, (0, .32), (120, 255), tint=(176, 152, 120), t=.5, k=.84)]),
    'hull_barnacle':  (66, 15.5, [R('bark', tint=(106, 94, 80), t=.35), R('bone', None, (0, .24), (125, 255), tint=(172, 164, 146), t=.4, k=.9), R('bone', None, (0, .4), (190, 255), k=1.3, sh=0, near=1)]),
    'kelp_tangle':    (52, 18, [R('hide', tint=(66, 80, 44), t=.35, sh=.8), R('leaf', (26, 46), (.45, 1), (52, 255), tint=(132, 102, 54), t=.3, sh=.6)]),
    'lizard_bog':     (64, 19, [R('hide', tint=(92, 104, 58), t=.42, sh=.8), R('leather', (6, 33), (.34, 1), (0, 125), tint=(104, 74, 46), t=.45, k=.92, sh=.7), R('skin', None, (0, .30), (150, 255), tint=(172, 160, 116), t=.5, k=.88, sh=.5), R('steel', (6, 30), (0, .31), (55, 165), tint=(118, 112, 102), t=.7, sh=.35, k=.84), R('cloth', (-30, 17), (.46, 1), (34, 255), tint=(130, 42, 32), t=.4)]),
}

def show(rev, path):
    r = subprocess.run(['git', '--no-optional-locks', 'show', f'{rev}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None
def old(path, size):          # the untouched sheet; it must have the size of the one of now
    b = os.environ.get('BASEDIR') and os.path.join(os.environ['BASEDIR'], *path.split('/')[2:])
    for src in ([b] if b else [(BASE, path), (LIVE, path)]):
        im = (open(src, 'rb').read() if os.path.exists(src) else None) if isinstance(src, str) else show(*src)
        if im and (im := Image.open(io.BytesIO(im)).convert('RGBA')).size == size: return im

def conv(a, w, r):          # mean over (2r+1)² twice, inside the figure only and inside each frame only: a (n, h, w[, 3]), w (n, h, w)
    def one(x):
        for ax in (1, 2):
            n = x.shape[ax]; q = np.cumsum(np.pad(x, [(r + 1, r) if k == ax else (0, 0) for k in range(x.ndim)]), ax, dtype=np.float32)
            x = (q.take(range(2 * r + 1, 2 * r + 1 + n), ax) - q.take(range(n), ax)) / (2 * r + 1)
        return x
    f = lambda x: one(one(x)); W = np.maximum(f(w), 1e-3)
    return (f(a * w[..., None]) / W[..., None] if a.ndim == 4 else f(a * w) / W), W
def soft(w): return w * w * (3 - 2 * w)
def window(x, lo, hi, m): return np.clip((x - lo) / m + .5, 0, 1) * np.clip((hi - x) / m + .5, 0, 1)
def stop(d, up, dn): return np.where(d > 0, up * np.log1p(np.maximum(d, 0) / up), -dn * np.log1p(np.maximum(-d, 0) / dn)).astype(np.float32)

WIDE = (.14, 9., 44.)          # how gently a material ends: colourfulness, hue in degrees, lightness. Narrow limits let places near a limit jump from one material to the other
def near_frames(cc, w, reach=2, sig=16.):          # how much the frames before and after may be mixed in at a place: only where it still has the same colour there; what moved is not mixed in
    o = []
    for k in range(1, min(reach, len(cc) - 1) + 1):
        for a, b in ((slice(k, None), slice(None, -k)), (slice(None, -k), slice(k, None))): o.append((a, b, np.exp(-((cc[a] - cc[b]) ** 2).sum(-1) / (sig * sig)) * w[b] * np.clip(w[a] * 9, 0, 1)))
    W = np.ones_like(w)
    for a, b, q in o: W[a] += q
    return o, W
def calm(x, Q):          # the mean over those frames: the colour and the material of a place stay the same while it stands still
    o = x.copy(); L, W = Q
    for a, b, q in L: o[a] += x[b] * (q[..., None] if x.ndim > q.ndim else q)
    o /= W[..., None] if x.ndim > W.ndim else W; return o

def hsv(col):
    mx, mn = col.max(-1), col.min(-1); d = np.maximum(mx - mn, 1e-3); r, g, b = col[..., 0], col[..., 1], col[..., 2]
    hue = np.where(mx == r, (g - b) / d, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60; hue = np.where(hue > 300, hue - 360, hue); return hue, d / np.maximum(mx, 1), col @ LUM
def weights(wide, tight, rules):          # how much of each material a place is; wide, tight: colour of the wider and of the nearest neighbourhood
    P = [hsv(wide), hsv(tight) if any(r[-1] for r in rules) else None]; W, left = [], np.ones(wide.shape[:-1], np.float32)
    for i, (mat, h, ss, vv, *_, close) in list(enumerate(rules))[:0:-1]:          # the last rule goes first
        hue, s, val = P[close]
        w = window(s, ss[0] - (.5 if ss[0] <= 0 else 0), ss[1] + (.5 if ss[1] >= 1 else 0), WIDE[0]) * window(val, vv[0] - (99 if vv[0] <= 0 else 0), vv[1] + (99 if vv[1] >= 255 else 0), WIDE[2])
        if h: w = w * window(hue, h[0], h[1], WIDE[1]) * np.clip((s - .05) / .08, 0, 1)
        w = soft(w); W.append((i, w * left)); left = left * (1 - w)
    return [(0, left)] + W[::-1]

FORM = float(os.environ.get('FORM', 1))
def paint(c, alpha, was, rules, gain, box, grain=1., lev=70, cast=CAST, reach=2):
    """c (n, h, w, 3) colours of the old frames, alpha now and then; box: top and foot of the figure in this cut"""
    body = np.clip((was - 150) / 90, 0, 1) * np.clip((alpha - 150) / 90, 0, 1); y = c @ LUM; w = body + 1e-4
    g1, _ = conv(y, w, 1); g2, _ = conv(y, w, 2); g3, _ = conv(y, w, 5); cc, _ = conv(c, w, 2); Q = near_frames(cc, body, reach); cc = calm(cc, Q); val = cc @ LUM; ct = calm(conv(c, w, 1)[0], Q) if any(r[-1] for r in rules) else None
    d1, d2, d3 = y - g1, g1 - g2, g2 - g3
    # form: which way the outline turns away, from the figure's own shape; light from the upper left
    tall = box[1] - box[0]
    def turn(a, r):
        _, sh = conv(a, a, int(r)); sx = np.zeros_like(sh); sy = np.zeros_like(sh); sx[:, :, 1:-1] = sh[:, :, 2:] - sh[:, :, :-2]; sy[:, 1:-1] = sh[:, 2:] - sh[:, :-2]; return np.tanh((sx * .8 + sy * .6) * tall * .05)          # points into the figure
    lam = turn((body > .5).astype(np.float32), np.clip(round(tall * .045), 3, 9)); H = np.arange(c.shape[1], dtype=np.float32)[None, :, None]; up = np.clip((box[1] - H) / max(box[1] - box[0], 1), 0, 1.1)
    light = (1 + FORM * (np.where(lam > 0, .16, .34) * lam + .30 * (up - .55))).astype(np.float32)
    o = np.zeros_like(c)
    for i, m in weights(cc, ct, rules):
        if m.max() < .01: continue
        m = calm(m, Q)
        mat, _, _, _, tint, t, k, sat, sh_, gr_, dn_, dome, _ = rules[i]; a1, a2, a3, pu, pd, top, ms, she, sharp, hc = MAT[mat]; a1, a2, pd, she = a1 * gr_, a2 * gr_ ** .5, pd * dn_, she * sh_
        v = (g3 + a3 * stop(d3, 50., 50.) + a2 * grain ** .5 * stop(d2, 2.2 * pu, 1.4 * pd) + a1 * grain * stop(d1, pu, pd)) * gain * k * light; v = v * (1 + dome * (lambda q: np.where(q > 0, .14, .34) * q)(turn(m, np.clip(round(tall * .09), 4, 14)))) if dome else v; v = lev * (np.maximum(v, 0) / lev) ** CON
        kn = top * .55; v = np.where(v > kn, kn + (top - kn) * np.tanh((v - kn) / (top - kn)), v)          # the ceiling, reached softly
        yy = np.maximum(y, 1)[..., None]; chroma = (c - y[..., None]) / yy; base = (cc - val[..., None]) / np.maximum(val, 1)[..., None]; own = (.5 * np.clip((y - 14) / 60, 0, 1))[..., None]; chroma = own * np.clip(chroma, -1, 1.2) + (1 - own) * base          # colour of the place, half of it from the neighbourhood: no coloured points
        if tint is not None: tt = np.array(tint, np.float32); ty = float(tt @ LUM); chroma = chroma * (1 - t) + ((tt - ty) / ty) * t
        q = v[..., None] * (1 + chroma * ms * sat)
        if she:
            bump = np.clip((d2 + d3 + .5 * d1) / 60 + .22 * lam + .25 * (up - .4) + .30, 0, 1) ** sharp; s = (she * bump)[..., None]; q = q + s * (np.array(hc, np.float32) / 255) * np.clip((235 - q) / 90, 0, 1)
        o += q * m[..., None]
    o *= cast          # the light of the open lands takes red and blue away; without this skin, bone and grey fur turn green on the screen
    n = o @ LUM
    # at the outline: what is half see-through takes the colour of the figure just inside it, never lighter than that: no pale fringe, no dark one
    ins = (alpha > 246) & (was > 246); near, nw = conv(o, ins.astype(np.float32) + 1e-6, 1); nw = np.clip(nw / .08, 0, 1)[..., None]; near = near * nw + o * (1 - nw); rim = 1 - ins.astype(np.float32); ny = np.maximum(near @ LUM, 1); rim_o = near * np.clip(n / ny, .72, 1.0)[..., None]; o = o + (rim_o - o) * rim[..., None]
    b = body[..., None]; o = c * (1 - b) + o * b; n = o @ LUM; o = o * np.where((rim > 0) & (n > ny), ny / np.maximum(n, 1), 1)[..., None]
    return np.clip(np.rint(o), 0, 255).astype(np.float32)

_J = None
def info(n):
    global _J
    if _J is None: _J = json.load(open('rpg/mobs/mobs.json', encoding='utf8'))
    return _J[n]
def cells(J, f, size):          # the cuts of a sheet: (x step, left, top in the cell; y in the sheet, w, h), one per direction
    r = f[0]; t = J.get('trim', {}).get(r)
    if t: return [(t[i * 5], t[i * 5 + 1], t[i * 5 + 4], t[i * 5 + 2], t[i * 5 + 3]) for i in range(8)]
    C = size[1] // 8; return [(0, 0, i * C, C, C) for i in range(8)]

def sheets(n, fs, gain, box, rules, grain=1., step=0):          # fs: one sheet, or the two of a movement (n and nb): the game plays them in turn, frame by frame, so they are painted as one row of frames. step: only every so many frames (to set the level, and for quick looks)
    S = []
    for f in fs:
        path = f'rpg/mobs/{n}/{f}'; now = Image.open(path).convert('RGBA'); was = old(path, now.size)
        if was is not None: A = np.asarray(was); S.append((f, A, np.asarray(now)[..., 3], A[..., :3].copy()))
    some = []
    if not S: return some if step else S
    for d in range(8):
        C = []; K = []
        for i, (f, A, al, out) in enumerate(S):
            x, y, Y, w, h = cells(info(n), f, al.shape[::-1])[d]; k = al.shape[1] // w; cut = lambda a: a[Y:Y + h, :k * w].reshape(h, k, w, *a.shape[2:]).swapaxes(0, 1)[::step or 1]
            C.append((cut(A), cut(al))); K += [(j * 2 + i, i, j) for j in range(len(C[-1][0]))]
        if not K: continue
        order = np.argsort([q[0] for q in K]); c = np.concatenate([q[0] for q in C])[order].astype(np.float32); a = np.concatenate([q[1] for q in C])[order].astype(np.float32)
        q = (c[..., 3] > 150).any(0); q0, q1 = q.any(1).nonzero()[0], q.any(0).nonzero()[0]; r = c[..., :3].copy()
        if len(q0) and len(q1): j = slice(max(q0[0] - 14, 0), q0[-1] + 15); i = slice(max(q1[0] - 14, 0), q1[-1] + 15); r[:, j, i] = paint(c[:, j, i, :3], a[:, j, i], c[:, j, i, 3], rules, gain, (box[0] - y - j.start, box[1] - y - j.start), grain, RULES[n][0], SAND if n in BEACH else CAST, 2 * len(S))
        if step: some.append(np.concatenate([r, a[..., None]], -1)); continue
        for g, z in enumerate(order): _, i, j = K[z]; S[i][3][Y:Y + h, j * w:j * w + w] = r[g]
    return some if step else [(f, np.dstack([out, al])) for f, A, al, out in S]

def frame0(n):          # top and foot of the standing figure in the cell
    J = info(n); path = f'rpg/mobs/{n}/0.webp'; a = np.asarray(old(path, Image.open(path).size))[..., 3]; lo, hi = 999, 0
    for x, y, Y, w, h in cells(J, '0.webp', a.shape[::-1]):
        r = np.nonzero((a[Y:Y + h] > 200).sum(1) > 2)[0]; lo = min(lo, y + r[0]); hi = max(hi, y + r[-1])
    return lo, hi
def middle(L): y = np.concatenate([(a[..., :3].astype(np.float32) @ LUM)[a[..., 3] > 235] for a in L]); return float(np.median(y))
def fine(L):          # how far a point differs from the mean of the 3 x 3 round it, on the solid body
    q = []
    for a in L:
        y = a[..., :3].astype(np.float32) @ LUM; s = ((a[..., 3] > 235) & (y > 8)).astype(np.float32); P = lambda x: np.pad(x, [(0, 0), (1, 1), (1, 1)])
        f = lambda x: sum(P(x)[:, 1 + i:x.shape[1] + 1 + i, 1 + j:x.shape[2] + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)); q.append((y - f(y * s) / np.maximum(f(s), 1))[s > 0])
    return float(np.concatenate(q).std())
def tune(n, step=5):          # level and grain are set on the standing sheet once and then used for all
    lev, gr, rules = RULES[n]; box = frame0(n); gain, grain = .8, 1.
    for i in range(4):
        L = sheets(n, ['0.webp'], gain, box, rules, grain, step); gain *= (lev / middle(L)) ** 1.05
        if i < 3: grain = float(np.clip(grain * (gr / fine(L)) ** 1.3, .5, 1.7))
    return gain, grain, box, rules

def one(job):
    out, n = job; gain, grain, box, rules = tune(n)
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None; k = 0; os.makedirs(f'{out}/{n}', exist_ok=True)
    fs = [f for f in sorted(os.listdir(f'rpg/mobs/{n}')) if f.endswith('.webp') and f not in ('port.webp', 'full.webp') and not (only and f not in only)]
    for i in sorted({f[0] for f in fs}):
        g = sorted((f for f in fs if f[0] == i), key=len); L = sheets(n, g, gain, box, rules, grain)
        for f in set(g) - {q[0] for q in L}: print(f'{n}/{f}: no older sheet of this size, left alone')
        for f, a in L: Image.fromarray(a).save(f'{out}/{n}/{f}', 'WEBP', quality=int(os.environ.get('Q', 90)), method=4 if os.environ.get('FAST') else 6, alpha_quality=90, exact=False); k += 1
    return f'{n}: {k} sheets, gain {gain:.2f}, grain {grain:.2f}'

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    names = sys.argv[2:] or list(RULES)
    with ProcessPoolExecutor(int(os.environ.get('CPUS', 2))) as ex:
        for r in ex.map(one, [(sys.argv[1], n) for n in names]): print(r, flush=True)

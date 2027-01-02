"""The guide's trail: bootprints of ash with embers in them, seen from the game's height. Every shape here is computed.
   python trail.py out.webp   -> 24 directions across; down: soot, embers, heat, each of them left/right foot in two wears"""
import sys, numpy as np
from PIL import Image, ImageFilter
N, CW, CH, PX, SS = 24, 74, 38, 64, 6            # directions, cell, cell, px to the metre, drawn that much larger
L = 0.62; S = int(1.1 * PX * SS)                 # length of the print; side of the square it is drawn in
yy, xx = np.mgrid[0:S, 0:S]; X = (xx + .5) / (PX * SS) - 0.55; Y = (yy + .5) / (PX * SS) - 0.55
T = [0, .02, .06, .14, .24, .31, .37, .44, .56, .68, .79, .88, .95, .985, 1]
W = [0, .30, .56, .70, .69, .56, .50, .54, .72, .84, .82, .68, .44, .24, 0]    # half width, in tenths of a metre
def fbm(seed, f0, n=4, p=.55):
    r = np.random.default_rng(seed); o = np.zeros((S, S)); a = 1; t = 0
    for k in range(n):
        m = max(2, int(f0 * 2 ** k)); g = Image.fromarray(r.random((m + 3, m + 3)).astype('f4')).resize((S, S), Image.BICUBIC); o += a * np.asarray(g); t += a; a *= p
    return o / t
def blur(a, m): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).filter(ImageFilter.GaussianBlur(m * PX * SS)), 'f4') / 255
def sole(side, wear):
    u = X / L + .5; cx = side * (.016 * np.sin(np.pi * np.clip(u, 0, 1)) - .020 * np.clip(u - .6, 0, 1) * 2.2)
    n1, n2, n3 = fbm(wear * 7 + 1, 9), fbm(wear * 7 + 2, 22), fbm(wear * 7 + 3, 5, 3)
    w = np.interp(u, T, W, 0, 0) * .128 + (n1 - .5) * .016; d = w - np.abs(Y - cx)                       # metres inside the edge
    inn = np.clip(d / .007, 0, 1) * (u > 0) * (u < 1)
    arch = np.exp(-((u - .345) / .050) ** 2); inn = inn * (1 - .86 * arch * np.clip(.4 + 1.4 * n2, 0, 1))  # the hollow of the foot hardly touches
    gone = np.clip((n2 - .36) * 7, 0, 1); body = inn * (.45 + .55 * gone)                                  # ash blown thin here and there
    edge = np.exp(-((d - .008) / .0125) ** 2) * inn                                                       # where it burns longest
    nails = np.zeros((S, S)); r = np.random.default_rng(wear + 40)
    for k in range(9):
        q = [.07, .15, .23, .50, .60, .70, .80, .89, .955][k]; h = np.interp(q, T, W) * .128 * .56
        for s in ((-1, 1) if k != 8 else (0,)):
            if r.random() < .12: continue
            x0 = (q - .5) * L; y0 = np.interp(q, u[0], cx[0]) + s * h; nails += np.exp(-(((X - x0) ** 2 + (Y - y0) ** 2) / .0125 ** 2)) * r.uniform(.6, 1)
    return dict(body=body, edge=edge, nails=np.clip(nails, 0, 1) * (inn > .05), n=n3, n2=n2, inn=inn)
def turn(a, ang): return np.asarray(Image.fromarray(a.astype('f4')).rotate(-np.degrees(ang), Image.BICUBIC), 'f4')   # rows grow downward: turned the way atan2 on the page counts
def cell(rgba):
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype('u1'), 'RGBA'); h = int(round(S * .5)); im = im.resize((S, h), Image.BOX); w = CW * SS; c = Image.new('RGBA', (w, CH * SS)); c.paste(im, ((w - S) // 2, (CH * SS - h) // 2)); return np.asarray(c, 'f4') / 255
def small(c):                                       # premultiplied on the way down
    p = c.copy(); p[..., :3] *= p[..., 3:]; p = p.reshape(CH, SS, CW, SS, 4).mean((1, 3)); a = np.maximum(p[..., 3:], 1e-4); p[..., :3] /= a; return p
ramp = np.array([[0, .22, .03, .0], [.35, .74, .17, .03], [.65, 1, .46, .12], [.85, 1, .74, .34], [1, 1, .92, .70]])
def fire(v): return np.stack([np.interp(v, ramp[:, 0], ramp[:, k]) for k in (1, 2, 3)], -1)
out = np.zeros((CH * 12, CW * N, 4), 'f4')
for row, (side, wear) in enumerate([(1, 1), (-1, 1), (1, 2), (-1, 2)]):
    P = sole(side, wear)
    for k in range(N):
        g = 2 * np.pi * k / N; b, e, nl, n, n2, inn = (turn(P[q], g) for q in ('body', 'edge', 'nails', 'n', 'n2', 'inn'))
        # soot: dark, pressed in; the side away from the light catches a little of it, the side toward it lies in shade (light from the upper left)
        hgt = -blur(inn, .008); gy, gx = np.gradient(hgt); sh = (gx * -.80 + gy * -.60) * PX * SS * .012
        dark = np.clip(b * .62 + blur(inn, .03) * .24, 0, .74); lit = np.clip(sh, 0, 1) * .75; shade = np.clip(-sh, 0, 1) * .5
        a = np.clip(dark + shade * .4, 0, .92); col = np.stack([.060 + lit * .55, .046 + lit * .45, .038 + lit * .33], -1); so = np.concatenate([col, np.maximum(a, lit * .6)[..., None]], -1)
        # embers: the burning edge and the nails, uneven
        v = np.clip(e * np.clip((n - .24) * 3.0, .18, 1) * .92 + nl * (.5 + .4 * n2) + b * (.16 + np.clip((n2 - .50) * 4, 0, 1) * .42), 0, 1); hz = blur(inn, .045) * .30; em = np.concatenate([fire(np.clip(v * .9 + hz * .7, 0, 1)), np.clip(v * 1.3 + hz * (1 - v), 0, 1)[..., None]], -1)
        # heat: the moment the foot is set down
        w = np.clip(b * (.50 + .5 * n2) + e * .42 + nl * .5, 0, 1); gl = blur(inn, .055) * .46; z = np.clip(w + gl * (1 - w), 0, 1); he = np.concatenate([fire(np.clip(w * .86 + gl * .55, 0, 1)), z[..., None]], -1)
        for q, c in enumerate((so, em, he)): out[(q * 4 + row) * CH:(q * 4 + row + 1) * CH, k * CW:(k + 1) * CW] = small(cell(c))
im = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype('u1'), 'RGBA'); im.save(sys.argv[1], quality=88, method=6, alpha_quality=92); print(im.size)

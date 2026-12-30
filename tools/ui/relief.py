"""The empty slots of the status window: the game's own painted item pictures pressed into dark stone.
  python3 tools/ui/relief.py [--out rpg/ui/relief.webp] [--sheet sheet.png]
Each picture of rpg/icons becomes a height: its outline is cut into the stone with a soft wall, what is painted inside it stands up again as a low relief
(large forms weak, small ones strong, so a white shirt and a black boot come out alike). The height is lit from the upper left, shaded in its hollows and laid on
the rock of rpg/world/m_rock.webp, another piece of it in every slot. No colour of the picture is kept. All stand side by side in one strip, in the order of ORDER,
which RELIEF in rpg/index.html repeats. The rim of each is clear, so the stone of the slot itself goes on into it."""
import sys, os, argparse, numpy as np
from PIL import Image, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/')
# slot: picture, share of the slot it fills, turn in degrees, and how strongly its inside stands out
ORDER = [('ear', 'a_er_sap', .90, 0, 1), ('helm', 'a_hm_iron', .88, 0, 1), ('neck', 'a_nk_con', .94, 0, 1), ('cloak', 'a_ck_travel', .92, 0, 1), ('armor', 'a_ar_steel', .94, 0, 1), ('shirt', 'a_sh_linen', .94, 0, 1.1),
         ('sword', 'w_sw_wind', .98, 0, 1), ('bow', 'w_bw_hunter', .98, 0, 1), ('staff', 'w_st_frost', .98, 0, 1), ('belt', 'a_bl_leather', .94, 0, 1), ('shield', 'w_sd_big', .92, 0, 1), ('gloves', 'a_gl_leather', .92, 0, 1), ('boots', 'a_bt_iron', .92, 0, 1),
         ('ring1', 'a_rg_mana', .84, 0, 1), ('ring2', 'a_rg_hunter', .80, 0, 1)]
T, S = 104, 4                     # a slot in the strip, and how much larger it is worked out
N = T * S; L = np.array([-.52, -.62, .59]); L = L / np.linalg.norm(L)

def g(a, s):                      # gaussian blur of a float field, s in pixels of the strip
    im = Image.fromarray(a.astype(np.float32), 'F'); r = s * S
    n = int(r * 3 + 1); k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r)); k /= k.sum(); p = np.pad(np.asarray(im), n, mode='edge')
    f = np.fft.rfft; m = p.shape[0] + 2 * n; K = f(k, m)
    p = np.fft.irfft(f(p, m, axis=0) * K[:, None], m, axis=0)[2 * n:2 * n + N]; p = np.fft.irfft(f(p, m, axis=1) * K[None], m, axis=1)[:, 2 * n:2 * n + N]; return p
def smooth(a, lo, hi): t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
def load(name, fill, turn):       # brightness and outline, centred, in a square of N
    im = Image.open(f'{R}icons/{name}.webp').convert('RGBA'); im = im.rotate(turn, Image.BICUBIC, expand=True) if turn else im
    a = np.asarray(im, float) / 255; al = a[..., 3]; ys, xs = np.where(al > .35); b = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); k = N * fill / max(b[2] - b[0], b[3] - b[1])
    lum = (a[..., :3] * (.3, .59, .11)).sum(2); w, h = int(round((b[2] - b[0]) * k)), int(round((b[3] - b[1]) * k)); x, y = (N - w) // 2, (N - h) // 2
    def put(f): q = Image.fromarray(f.astype(np.float32), 'F').crop(b).resize((w, h), Image.BICUBIC); o = np.zeros((N, N)); o[y:y + h, x:x + w] = np.asarray(q); return np.clip(o, 0, 1)
    return put(lum * al), put(al)
ROCK = np.asarray(Image.open(R + 'world/m_rock.webp').convert('L'), float); ROCK = ROCK / ROCK.mean()
def rock(i): r = np.random.default_rng(40 + i); w = 128; x, y = r.integers(0, ROCK.shape[1] - w), r.integers(0, ROCK.shape[0] - w); q = np.rot90(ROCK[y:y + w, x:x + w], i % 4); return np.asarray(Image.fromarray(q.astype(np.float32), 'F').resize((N, N), Image.BICUBIC), float)

def press(i, name, fill, turn, amt):
    lum, al = load(name, fill, turn); lum = np.where(al > .02, lum / np.maximum(al, .02), 0)
    m = smooth(g(al, .5), .42, .62); ma = lambda s, f=None: g((lum if f is None else f) * m, s) / np.maximum(g(m, s), .02)       # means taken inside the outline only
    fine, mid, big = lum - ma(1.6), ma(1.1) - ma(6), ma(5) - ma(16); sd = lambda f: f / max(1e-3, np.sqrt((f * f * m).sum() / m.sum()))
    det = np.tanh(sd(g(fine, .45)) * .55) * .55 + np.tanh(sd(mid) * .6) * 1.45 + np.tanh(sd(big) * .6) * 1.1
    wall = smooth(g(m, 1.5), .12, .88); swell = smooth(g(m, 5), .35, 1.0)                                          # the cut, and the rounding of what lies in it
    H = (-3.0 * wall + 2.0 * swell * wall + det * amt * wall) * S
    st = rock(i); H = H + (st - 1) * .42 * S; H = g(H, .35)
    gy, gx = np.gradient(H); n = np.dstack([-gx, -gy, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2, keepdims=True); d = np.clip((n * L).sum(2), 0, 1) / L[2]
    ao = np.clip(1 - .11 * (g(H, 2.4) - H) / S, .45, 1.18) * np.clip(1 - .06 * (g(H, 6) - H) / S, .6, 1.12)
    sh = np.clip(g(np.roll(np.roll(1 - wall, int(1.6 * S), 0), int(1.6 * S), 1), 1.1) * wall, 0, 1)                # the wall's own shadow, thrown to the lower right
    v = (.30 + .70 * d ** 1.25) * ao * (1 - .42 * sh) * (.72 + .28 * st)
    tone = .098 + .105 * wall; v = v * tone                                                                            # the stone left standing is darker than the worn hollow
    k = (v * wall).sum() / wall.sum(); v = np.where(wall > 0, v * (1 + (.208 / k - 1) * wall), v)                      # and every slot is as bright as the next: 21 of 100 inside the outline
    e = np.minimum.reduce([np.arange(N)[None].repeat(N, 0), np.arange(N)[:, None].repeat(N, 1), N - 1 - np.arange(N)[None].repeat(N, 0), N - 1 - np.arange(N)[:, None].repeat(N, 1)]) / S
    a = np.maximum(smooth(e, 1, 15) * .85, wall); rgb = np.dstack([v * 1.07, v * 1.0, v * .90])                      # warm grey, the stone of the frames
    im = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a]) * 255).round().astype(np.uint8), 'RGBA').resize((T, T), Image.BOX); return im, float((v * wall).sum() / wall.sum())

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', default=R + 'ui/relief.webp'); p.add_argument('--sheet'); o = p.parse_args(); W = Image.new('RGBA', (T * len(ORDER), T))
    for i, (slot, *a) in enumerate(ORDER): im, v = press(i, *a); W.paste(im, (i * T, 0)); print(f'{slot:7} {a[0]:14} {v:.3f}')
    W.save(o.out, quality=82, alpha_quality=80, method=6); print(o.out, W.size, os.path.getsize(o.out))
    if o.sheet:                   # on the stone of the slot, at three sizes
        B = [Image.open(f'{R}ui/dragon/slot{k}.webp').convert('RGBA') for k in ('', '2', '3')]; W = Image.open(o.out).convert('RGBA'); sh = Image.new('RGB', (8 * 190, 2 * 190 + 60 + 50), (16, 12, 10))
        def cell(i, n): c = B[i % 3].resize((n, n), Image.LANCZOS); t = W.crop((i * T, 0, i * T + T, T)); q = round(n * .84); t = t.resize((q, q), Image.LANCZOS); c.alpha_composite(t, ((n - q) // 2, (n - q) // 2)); return c
        for i in range(len(ORDER)):
            c = cell(i, 184); sh.paste(c, (i % 8 * 190, i // 8 * 190), c); c = cell(i, 48); sh.paste(c, (i * 54 + 4, 386), c); c = cell(i, 38); sh.paste(c, (i * 54 + 9, 444), c)
        sh.save(o.sheet)

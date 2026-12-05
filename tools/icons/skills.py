# Skill icons for rpg/index.html: painted glyph on a dark stone tile, drawn procedurally with PIL + numpy (no Blender).
#   python3 tools/icons/skills.py                 -> all skill icons into rpg/icons/
#   python3 tools/icons/skills.py skill_bash --out DIR
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, grey_dilation, sobel

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
W = 1024          # glyph drawing resolution (supersampled)
R = 512           # compositing resolution
TAU = math.tau

TINT = {  # (glow colour, glyph shadow tint)
    'ice': ((110, 190, 255), (150, 190, 230)),
    'knight': ((255, 170, 70), (235, 190, 130)),
    'archer': ((120, 230, 110), (170, 220, 150)),
    'fire': ((255, 110, 30), (255, 170, 70)),
    'arcane': ((170, 120, 255), (190, 170, 240)),
}


# ------------------------------------------------------------------ vector helpers (coords in 0..1 of the tile)
class G:
    def __init__(self):
        self.im = Image.new('L', (W, W), 0)
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [(x * W, y * W) for x, y in pts]

    def poly(self, pts, v=255):
        self.d.polygon(self.P(pts), fill=v)

    def circle(self, cx, cy, r, v=255):
        self.d.ellipse([(cx - r) * W, (cy - r) * W, (cx + r) * W, (cy + r) * W], fill=v)

    def ring(self, cx, cy, r, w, v=255):
        self.d.ellipse([(cx - r) * W, (cy - r) * W, (cx + r) * W, (cy + r) * W], outline=v, width=int(w * W))

    def line(self, pts, w, v=255):
        self.d.line(self.P(pts), fill=v, width=int(w * W), joint='curve')
        for x, y in (pts[0], pts[-1]):
            self.circle(x, y, w / 2, v)

    def mask(self, bold=9):
        im = self.im.filter(ImageFilter.MaxFilter(bold)) if bold else self.im
        return np.asarray(im.resize((R, R), Image.LANCZOS)).astype(np.float32) / 255.0


def rot(pts, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def crescent(cx, cy, r, a0, a1, w, inner_shift=0.0, n=40):
    """Tapered arc blade from angle a0 to a1 (radians), max thickness w in the middle."""
    out, inn = [], []
    for i in range(n + 1):
        t = i / n
        a = a0 + (a1 - a0) * t
        th = w * math.sin(math.pi * t) ** 0.9
        out.append((cx + (r + th / 2) * math.cos(a), cy + (r + th / 2) * math.sin(a)))
        inn.append((cx + (r - th / 2 + inner_shift * t) * math.cos(a), cy + (r - th / 2 + inner_shift * t) * math.sin(a)))
    return out + inn[::-1]


def sword(g, x0, y0, x1, y1, w=0.05, guard=0.16, v=255, cut=None):
    """Sword from pommel (x0,y0) to tip (x1,y1)."""
    a = math.atan2(y1 - y0, x1 - x0)
    L = math.hypot(x1 - x0, y1 - y0)
    # local frame: +x along the blade
    loc = lambda u, s: (x0 + u * L * math.cos(a) - s * math.sin(a), y0 + u * L * math.sin(a) + s * math.cos(a))
    gu = 0.24
    blade = [loc(gu, -w / 2), loc(0.86, -w / 2), loc(1.0, 0), loc(0.86, w / 2), loc(gu, w / 2)]
    g.poly(blade, v)
    g.poly([loc(gu - 0.03, -guard / 2), loc(gu + 0.012, -guard / 2 - 0.01), loc(gu + 0.012, guard / 2 + 0.01), loc(gu - 0.03, guard / 2)], v)
    g.poly([loc(0.05, -w * 0.32), loc(gu - 0.02, -w * 0.32), loc(gu - 0.02, w * 0.32), loc(0.05, w * 0.32)], v)
    px, py = loc(0.03, 0)
    g.circle(px, py, w * 0.6, v)
    if cut:  # fuller groove
        g.line([loc(gu + 0.04, 0), loc(0.8, 0)], w * 0.18, 0)


def arrow(g, x0, y0, x1, y1, w=0.022, head=0.07, fl=True, v=255):
    a = math.atan2(y1 - y0, x1 - x0)
    c, s = math.cos(a), math.sin(a)
    hx, hy = x1 - c * head, y1 - s * head
    g.line([(x0, y0), (hx, hy)], w, v)
    g.poly([(x1, y1), (hx - s * head * 0.55, hy + c * head * 0.55), (hx + c * head * 0.25, hy + s * head * 0.25), (hx + s * head * 0.55, hy - c * head * 0.55)], v)
    if fl:
        for k in range(2):
            bx, by = x0 + c * (0.03 + 0.045 * k), y0 + s * (0.03 + 0.045 * k)
            for sg in (-1, 1):
                g.poly([(bx, by), (bx - c * 0.06 + sg * -s * 0.045, by - s * 0.06 + sg * c * 0.045), (bx - c * 0.03 + sg * -s * 0.04, by - s * 0.03 + sg * c * 0.04), (bx + c * 0.03, by + s * 0.03)], v)


def flame(g, cx, cy, wdt, hgt, ang=0.0, wav=1.0, v=255, seed=0):
    """Flame tongue: round base at (cx,cy), tip at distance hgt in direction ang (0 = up)."""
    rnd = np.random.RandomState(seed)
    ph = rnd.rand(3) * TAU
    left, right = [], []
    n = 30
    for i in range(n + 1):
        t = i / n
        wl = wdt * (1 - t) ** 0.85 * (1 + 0.22 * wav * math.sin(t * 7 + ph[0]))
        wr = wdt * (1 - t) ** 0.85 * (1 + 0.22 * wav * math.sin(t * 6 + ph[1]))
        sway = 0.25 * wdt * wav * math.sin(t * 4 + ph[2]) * t
        left.append((-wl + sway, -hgt * t))
        right.append((wr + sway, -hgt * t))
    base = [(wdt * math.cos(math.pi * k / 12), wdt * 0.85 * math.sin(math.pi * k / 12)) for k in range(13)]
    pts = base[::-1] + left[1:] + right[::-1][:-1]
    pts = rot([(cx + x, cy + y) for x, y in pts], cx, cy, ang)
    g.poly(pts, v)


# ------------------------------------------------------------------ glyphs
def skill_attack(g):
    sword(g, 0.24, 0.76, 0.78, 0.22, w=0.11, guard=0.28, cut=True)
    g.poly(crescent(0.5, 0.5, 0.36, math.radians(195), math.radians(295), 0.07))
    return 'ice'


def skill_auto(g):
    for k in range(2):
        a0 = math.radians(-60 + 180 * k)
        a1 = a0 + math.radians(140)
        g.poly(crescent(0.5, 0.5, 0.32, a0, a1, 0.1))
        # arrow head at a1
        hx, hy = 0.5 + 0.3 * math.cos(a1), 0.5 + 0.3 * math.sin(a1)
        tx, ty = -math.sin(a1), math.cos(a1)
        nx, ny = math.cos(a1), math.sin(a1)
        g.poly([(hx + tx * 0.11, hy + ty * 0.11), (hx + nx * 0.08 - tx * 0.01, hy + ny * 0.08 - ty * 0.01), (hx - nx * 0.08 - tx * 0.01, hy - ny * 0.08 - ty * 0.01)])
    sword(g, 0.5, 0.72, 0.5, 0.27, w=0.07, guard=0.17)
    return 'ice'


def skill_bash(g):
    sword(g, 0.5, 0.1, 0.5, 0.7, w=0.12, guard=0.3, cut=True)
    # impact burst at the tip
    cx, cy = 0.5, 0.74
    for k in range(9):
        a = math.radians(180 + 22.5 * k)
        L = 0.15 + 0.07 * (k % 2)
        g.poly([(cx + math.cos(a + 0.09) * 0.05, cy + math.sin(a + 0.09) * 0.05), (cx + math.cos(a) * (0.05 + L), cy + math.sin(a) * (0.05 + L)),
                (cx + math.cos(a - 0.09) * 0.05, cy + math.sin(a - 0.09) * 0.05)])
    g.poly([(0.2, 0.78), (0.8, 0.78), (0.74, 0.81), (0.26, 0.81)])
    for x in (0.31, 0.69):  # speed lines
        g.line([(x, 0.2), (x, 0.5)], 0.035)
    return 'knight'


def skill_whirl(g):
    for k in range(3):
        a0 = TAU * k / 3
        out, inn = [], []
        for i in range(41):
            t = i / 40
            a = a0 + 2.3 * t
            r = 0.1 + 0.3 * t
            th = 0.13 * math.sin(math.pi * t ** 0.8) ** 0.8
            out.append((0.5 + (r + th / 2) * math.cos(a), 0.5 + (r + th / 2) * math.sin(a)))
            inn.append((0.5 + (r - th / 2) * math.cos(a - 0.25 * t), 0.5 + (r - th / 2) * math.sin(a - 0.25 * t)))
        g.poly(out + inn[::-1])
    g.circle(0.5, 0.5, 0.07)
    return 'knight'


def skill_warcry(g):
    # war horn: curved cone from a narrow mouthpiece (lower left) to a flared bell (upper right), sound waves out of the bell
    p0, p1, p2 = (0.16, 0.74), (0.22, 0.36), (0.55, 0.4)
    pts_o, pts_i = [], []
    for i in range(41):
        t = i / 40
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        th = 0.022 + 0.1 * t ** 1.8 + (0.03 * ((t - 0.9) / 0.1) ** 2 if t > 0.9 else 0)
        pts_o.append((x + nx * th, y + ny * th))
        pts_i.append((x - nx * th, y - ny * th))
    g.poly(pts_o + pts_i[::-1])
    for i in (12, 22, 31):
        g.line([pts_o[i], pts_i[i]], 0.014, 0)
    g.circle(p0[0], p0[1], 0.032)
    for k, r in enumerate((0.13, 0.21, 0.29)):
        g.poly(crescent(p2[0] - 0.02, p2[1], r, math.radians(-50), math.radians(50), 0.045 - 0.007 * k))
    return 'knight'


def skill_aim(g):
    g.ring(0.5, 0.5, 0.28, 0.05)
    for k in range(4):
        a = TAU * k / 4
        g.line([(0.5 + math.cos(a) * 0.17, 0.5 + math.sin(a) * 0.17), (0.5 + math.cos(a) * 0.38, 0.5 + math.sin(a) * 0.4)], 0.045)
    g.circle(0.5, 0.5, 0.03)
    arrow(g, 0.2, 0.8, 0.6, 0.4, w=0.042, head=0.13)
    return 'archer'


def skill_volley(g):
    for k, (dx, dy) in enumerate(((-0.11, -0.11), (0.0, 0.0), (0.11, 0.11))):
        arrow(g, 0.24 + dx, 0.76 + dy, 0.7 + dx, 0.3 + dy, w=0.036, head=0.11)
    return 'archer'


def skill_hawkeye(g):
    # almond eye
    up = [(0.16 + 0.68 * t, 0.58 - 0.2 * math.sin(math.pi * t) ** 0.9) for t in [i / 30 for i in range(31)]]
    lo = [(0.16 + 0.68 * t, 0.58 + 0.13 * math.sin(math.pi * t) ** 0.9) for t in [i / 30 for i in range(31)]]
    g.poly(up + lo[::-1])
    g.circle(0.5, 0.54, 0.105, 0)
    g.circle(0.5, 0.54, 0.075)
    g.circle(0.5, 0.54, 0.03, 0)
    g.circle(0.53, 0.51, 0.018)
    # hawk-wing brow of three feathers
    for k in range(3):
        x0 = 0.24 + 0.17 * k
        g.poly([(x0, 0.32 - 0.02 * k), (x0 + 0.26, 0.17 - 0.035 * k), (x0 + 0.12, 0.31 - 0.02 * k)])
    # tear mark
    g.poly([(0.3, 0.68), (0.26, 0.85), (0.36, 0.7)])
    return 'archer'


def skill_fireball(g):
    for k, (a, L, w) in enumerate(((-0.7, 0.62, 0.21), (-1.05, 0.5, 0.13), (-0.35, 0.48, 0.13))):
        flame(g, 0.4, 0.62, w, L, ang=math.radians(45) + a + 0.7, wav=0.8, seed=k)
    g.circle(0.4, 0.62, 0.24)
    g.circle(0.4, 0.62, 0.115, 0)
    g.circle(0.42, 0.6, 0.07)
    return 'fire'


def skill_firestorm(g):
    for k in range(3):
        a = TAU * k / 3 + 0.3
        cx, cy = 0.5 + 0.12 * math.cos(a), 0.56 + 0.12 * math.sin(a)
        flame(g, cx, cy, 0.11, 0.34, ang=a + math.pi * 0.95, wav=1.2, seed=k + 3)
    flame(g, 0.5, 0.7, 0.16, 0.55, ang=0.0, wav=1.0, seed=9)
    flame(g, 0.5, 0.7, 0.07, 0.3, ang=0.0, wav=1.0, seed=10, v=0)
    for (x, y, r) in ((0.2, 0.22, 0.02), (0.8, 0.28, 0.018), (0.78, 0.78, 0.015), (0.22, 0.8, 0.017)):
        g.circle(x, y, r)
    g.poly(crescent(0.5, 0.6, 0.36, math.radians(15), math.radians(165), 0.06))
    return 'fire'


def skill_focus(g):
    # crystal with facets
    c = [(0.5, 0.16), (0.68, 0.42), (0.5, 0.84), (0.32, 0.42)]
    g.poly(c)
    g.line([(0.32, 0.42), (0.68, 0.42)], 0.02, 0)
    g.line([(0.5, 0.16), (0.5, 0.84)], 0.018, 0)
    # converging rays + orbit ring
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        g.poly([(0.5 + math.cos(a) * 0.42, 0.5 + math.sin(a) * 0.42), (0.5 + math.cos(a + 0.05) * 0.3, 0.5 + math.sin(a + 0.05) * 0.3),
                (0.5 + math.cos(a) * 0.26, 0.5 + math.sin(a) * 0.26), (0.5 + math.cos(a - 0.05) * 0.3, 0.5 + math.sin(a - 0.05) * 0.3)])
    g.ring(0.5, 0.5, 0.4, 0.02)
    return 'arcane'


SKILLS = dict(skill_attack=skill_attack, skill_auto=skill_auto, skill_bash=skill_bash, skill_whirl=skill_whirl, skill_warcry=skill_warcry,
              skill_aim=skill_aim, skill_volley=skill_volley, skill_hawkeye=skill_hawkeye,
              skill_fireball=skill_fireball, skill_firestorm=skill_firestorm, skill_focus=skill_focus)


# ------------------------------------------------------------------ compositing
def noise(shape, scales, seed):
    rs = np.random.RandomState(seed)
    out = np.zeros(shape, np.float32)
    for s, w in scales:
        n = gaussian_filter(rs.rand(*shape).astype(np.float32), s)
        n = (n - n.mean()) / (n.std() + 1e-6)
        out += n * w
    return out


def tile(seed, glow):
    """Dark slate tile with mottled texture, faint coloured centre light and a bevelled rim."""
    y, x = np.mgrid[0:R, 0:R].astype(np.float32) / R
    n = noise((R, R), ((2, 0.25), (6, 0.5), (24, 0.6)), seed)
    base = np.array([34, 40, 48], np.float32) / 255
    img = base[None, None, :] * (1 + 0.16 * n[..., None])
    # painterly variation: directional brush strokes + warm/cool colour patches
    rs = np.random.RandomState(seed + 1)
    for sig in ((1.5, 12), (10, 1.5)):
        st = gaussian_filter(rs.rand(R, R).astype(np.float32), sig)
        st = (st - st.mean()) / (st.std() + 1e-6)
        img = img * (1 + 0.04 * st[..., None])
    wc = noise((R, R), ((40, 1.0),), seed + 2)
    img = img + np.array([0.018, 0.006, -0.012], np.float32) * wc[..., None]
    d = np.hypot(x - 0.5, y - 0.5)
    img = img * (1.05 - 0.55 * np.clip(d - 0.2, 0, 1)[..., None])
    gl = np.array(glow, np.float32) / 255
    img += gl * 0.10 * np.exp(-(d / 0.3) ** 2)[..., None]
    # bevel
    b = 0.035
    edge = np.minimum.reduce([x, y, 1 - x, 1 - y])
    rim = np.clip(1 - edge / b, 0, 1)
    light = np.where(x + y < 1, 1.0, -1.0)  # top/left rim bright, bottom/right dark
    img = img * (1 + 0.55 * rim[..., None] * light[..., None])
    img[edge < 0.008] = (0.02, 0.025, 0.03)
    inner = (edge > b) & (edge < b + 0.006)
    img[inner] *= 0.55
    return np.clip(img, 0, 1)


def render(name, out_dir):
    g = G()
    kind = SKILLS[name](g)
    glow, tint = (np.array(c, np.float32) / 255 for c in TINT[kind])
    m = g.mask()
    # slightly rough, brushed glyph edge
    rough = noise((R, R), ((1.2, 0.6), (4, 0.4)), 11)
    m = np.clip((gaussian_filter(m, 1.2) - 0.5 + 0.09 * rough) * 3.0 + 0.5, 0, 1)
    img = tile(sum(map(ord, name)), glow * 255)
    # soft outer glow
    gl = gaussian_filter(m, 16) * 1.0 + gaussian_filter(m, 5) * 0.35
    img = img + glow[None, None, :] * np.clip(gl, 0, 1.2)[..., None] * 0.6
    # dark contour behind the glyph
    sh = gaussian_filter(grey_dilation(m, size=(7, 7)), 1.5)
    img = img * (1 - 0.6 * sh[..., None] * (1 - m[..., None]))
    # glyph fill: white with tinted bevel shading + brushy texture
    hm = gaussian_filter(m, 4)
    lx, ly = sobel(hm, 1), sobel(hm, 0)
    shade = np.clip(0.5 + (-lx - ly) * 1.4, 0, 1)
    tex = noise((R, R), ((1.5, 0.4), (5, 0.6)), 7)
    yy = np.mgrid[0:R, 0:R][0].astype(np.float32) / R
    grey = (1.0 - 1.1 * np.clip(0.5 - shade, 0, 1) - 0.15 * yy)[..., None]
    fill = grey * (0.75 + 0.25 * tint[None, None, :])
    fill = fill * (1 + 0.05 * tex[..., None])
    if kind == 'fire':  # hot core: white -> yellow -> orange towards the edges
        core = gaussian_filter(m, 10)
        hot = np.array([1.0, 0.95, 0.75])
        warm = np.array([1.0, 0.55, 0.15])
        fill = fill * 0.3 + (warm + (hot - warm) * np.clip(core * 1.6 - 0.1, 0, 1)[..., None]) * 0.7
    img = img * (1 - m[..., None]) + np.clip(fill, 0, 1) * m[..., None]
    img = np.clip(img, 0, 1)
    im = Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGB').resize((128, 128), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=2))
    p = os.path.join(out_dir, name + '.webp')
    im.save(p, 'WEBP', quality=85, method=6)
    return p


def main():
    argv = sys.argv[1:]
    out = os.path.join(ROOT, 'rpg', 'icons')
    if '--out' in argv:
        i = argv.index('--out')
        out = argv[i + 1]
        del argv[i:i + 2]
    os.makedirs(out, exist_ok=True)
    for n in argv or list(SKILLS):
        p = render(n, out)
        print('ICON', n, os.path.getsize(p))


if __name__ == '__main__':
    main()

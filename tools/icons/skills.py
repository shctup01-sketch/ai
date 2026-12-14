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
    'mana': ((70, 150, 255), (150, 185, 255)),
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


# ---- design-doc skills (v192)
def shield(g, cx, cy, w, h, v=255):
    pts = []
    for i in range(21):
        t = i / 20
        pts.append((cx - w / 2 + w * t, cy - h / 2 + 0.04 * h * math.sin(math.pi * t)))
    for i in range(21):
        t = i / 20
        a = math.pi * t
        pts.append((cx + w / 2 * math.cos(a), cy + h * 0.1 + h * 0.4 * math.sin(a) ** 0.8))
    g.poly(pts, v)


def burst(g, cx, cy, r0, r1, n=10, wd=0.09, a0=0.0, span=TAU, v=255):
    for k in range(n):
        a = a0 + span * (k + 0.5) / n
        L = r1 * (0.75 + 0.25 * (k % 2))
        g.poly([(cx + math.cos(a + wd) * r0, cy + math.sin(a + wd) * r0), (cx + math.cos(a) * L, cy + math.sin(a) * L), (cx + math.cos(a - wd) * r0, cy + math.sin(a - wd) * r0)], v)


def bolt(g, pts, w, v=255):
    g.line(pts, w, v)


def snowflake(g, cx, cy, r, w=0.03, v=255):
    for k in range(6):
        a = TAU * k / 6 - math.pi / 2
        ex, ey = cx + math.cos(a) * r, cy + math.sin(a) * r
        g.line([(cx, cy), (ex, ey)], w, v)
        for f in (0.5, 0.75):
            bx, by = cx + math.cos(a) * r * f, cy + math.sin(a) * r * f
            for sg in (-1, 1):
                b = a + sg * 0.75
                g.line([(bx, by), (bx + math.cos(b) * r * 0.24, by + math.sin(b) * r * 0.24)], w * 0.8, v)


def skill_k_shove(g):
    shield(g, 0.42, 0.48, 0.42, 0.56)
    shield(g, 0.42, 0.48, 0.3, 0.42, 0)
    g.poly([(0.42, 0.32), (0.5, 0.48), (0.42, 0.66), (0.34, 0.48)])
    for k, y in enumerate((0.3, 0.48, 0.66)):
        g.line([(0.68, y), (0.86 - 0.04 * (k % 2), y)], 0.035)
    burst(g, 0.66, 0.48, 0.03, 0.12, n=5, a0=-0.9, span=1.8, wd=0.12)
    return 'knight'


def skill_k_taunt(g):
    # roaring helm face with shouting lines
    g.poly([(0.3, 0.3), (0.5, 0.18), (0.7, 0.3), (0.7, 0.62), (0.6, 0.8), (0.4, 0.8), (0.3, 0.62)])
    g.poly([(0.36, 0.42), (0.47, 0.45), (0.46, 0.5), (0.35, 0.47)], 0)
    g.poly([(0.64, 0.42), (0.53, 0.45), (0.54, 0.5), (0.65, 0.47)], 0)
    g.poly([(0.42, 0.6), (0.58, 0.6), (0.55, 0.74), (0.45, 0.74)], 0)
    g.line([(0.5, 0.2), (0.5, 0.36)], 0.02, 0)
    for sg in (-1, 1):
        for k, r in enumerate((0.3, 0.38)):
            a0, a1 = (math.radians(150), math.radians(210)) if sg < 0 else (math.radians(-30), math.radians(30))
            g.poly(crescent(0.5, 0.52, r + 0.06, a0, a1, 0.04 - 0.008 * k))
    return 'knight'


def skill_k_wall(g):
    # tower shield with stone rivets and a defensive arc
    g.poly([(0.28, 0.18), (0.72, 0.18), (0.74, 0.6), (0.5, 0.86), (0.26, 0.6)])
    g.poly([(0.33, 0.24), (0.67, 0.24), (0.68, 0.58), (0.5, 0.78), (0.32, 0.58)], 0)
    g.poly([(0.47, 0.24), (0.53, 0.24), (0.53, 0.76), (0.47, 0.76)])
    g.poly([(0.33, 0.43), (0.67, 0.43), (0.67, 0.49), (0.33, 0.49)])
    for x, y in ((0.4, 0.33), (0.6, 0.33), (0.4, 0.6), (0.6, 0.6)):
        g.circle(x, y, 0.025)
    g.poly(crescent(0.5, 0.52, 0.42, math.radians(200), math.radians(340), 0.05))
    return 'knight'


def skill_k_charge(g):
    # knight lunging along a sword with dash streaks, a star of impact at the tip
    sword(g, 0.18, 0.66, 0.74, 0.4, w=0.09, guard=0.22, cut=True)
    for k, (y, L) in enumerate(((0.52, 0.3), (0.64, 0.38), (0.76, 0.26))):
        g.line([(0.08, y + 0.06), (0.08 + L, y - 0.08)], 0.03)
    burst(g, 0.78, 0.38, 0.04, 0.17, n=8, wd=0.12)
    g.circle(0.78, 0.38, 0.05)
    for (x, y) in ((0.62, 0.17), (0.86, 0.66)):
        g.poly([(x, y - 0.05), (x + 0.015, y - 0.015), (x + 0.05, y), (x + 0.015, y + 0.015), (x, y + 0.05), (x - 0.015, y + 0.015), (x - 0.05, y), (x - 0.015, y - 0.015)])
    return 'knight'


def skill_k_thirst(g):
    sword(g, 0.5, 0.88, 0.5, 0.14, w=0.1, guard=0.28)
    # blood drops falling from the blade + droplet
    for (x, y, r) in ((0.36, 0.42, 0.04), (0.66, 0.56, 0.035), (0.34, 0.7, 0.03)):
        g.poly([(x, y - r * 2.4), (x + r, y), (x - r, y)])
        g.circle(x, y, r)
    g.poly(crescent(0.5, 0.5, 0.38, math.radians(110), math.radians(250), 0.05))
    g.poly(crescent(0.5, 0.5, 0.38, math.radians(-70), math.radians(70), 0.05))
    return 'fire'


def skill_k_cleave(g):
    # greatsword slamming down into cracked ground
    sword(g, 0.5, 0.1, 0.5, 0.62, w=0.13, guard=0.3, cut=True)
    g.poly([(0.08, 0.7), (0.92, 0.7), (0.92, 0.75), (0.08, 0.75)])
    for pts in (((0.5, 0.74), (0.42, 0.82), (0.36, 0.92)), ((0.5, 0.74), (0.6, 0.83), (0.66, 0.93)), ((0.44, 0.73), (0.26, 0.8), (0.14, 0.86)), ((0.56, 0.73), (0.74, 0.79), (0.88, 0.85))):
        g.line(list(pts), 0.025)
    for (x, y, r) in ((0.26, 0.6, 0.035), (0.74, 0.58, 0.03), (0.2, 0.5, 0.02), (0.8, 0.48, 0.022)):
        g.poly([(x, y - r), (x + r, y), (x, y + r * 0.8), (x - r, y)])
    return 'knight'


def skill_k_will(g):
    # clenched sword-heart: heart outline pierced by an upright blade
    pts = []
    for i in range(61):
        t = TAU * i / 60
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((0.5 + x * 0.019, 0.52 - y * 0.019))
    g.poly(pts)
    g.poly([(0.5 + (x - 0.5) * 0.74, 0.5 + (y - 0.52) * 0.74 + 0.02) for x, y in pts], 0)
    sword(g, 0.5, 0.9, 0.5, 0.1, w=0.08, guard=0.24)
    return 'knight'


def skill_k_berserk(g):
    # double-bitted war axe, head up, wreathed in rage: flames licking up either side of the haft
    for sg in (-1, 1):
        flame(g, 0.5 + sg * 0.27, 0.93, 0.15, 0.24, ang=sg * 0.25, seed=3 + sg)
    g.line([(0.5, 0.16), (0.5, 0.88)], 0.05)
    for sg in (-1, 1):
        edge = [(0.5 + sg * (0.27 + 0.11 * math.sin(math.pi * t)), 0.12 + 0.48 * t) for t in [i / 16 for i in range(17)]]
        g.poly([(0.5, 0.3), (0.5 + sg * 0.1, 0.275)] + edge + [(0.5 + sg * 0.1, 0.445), (0.5, 0.42)])
        g.line([(0.5 + sg * 0.2, 0.25), (0.5 + sg * 0.25, 0.36), (0.5 + sg * 0.2, 0.47)], 0.016, 0)
    g.poly([(0.5, 0.06), (0.54, 0.16), (0.46, 0.16)])
    g.circle(0.5, 0.36, 0.03, 0)
    return 'fire'


def skill_k_guard(g):
    # raised heater shield turning arrows aside: two shafts glance off its face
    shield(g, 0.58, 0.5, 0.5, 0.66)
    shield(g, 0.58, 0.5, 0.38, 0.52, 0)
    g.poly([(0.555, 0.26), (0.605, 0.26), (0.605, 0.76), (0.555, 0.76)])
    g.poly([(0.4, 0.4), (0.76, 0.4), (0.76, 0.45), (0.4, 0.45)])
    arrow(g, 0.06, 0.2, 0.33, 0.36, w=0.026, head=0.08)
    arrow(g, 0.05, 0.62, 0.32, 0.56, w=0.026, head=0.08)
    burst(g, 0.33, 0.37, 0.02, 0.09, n=4, a0=math.pi * 0.6, span=math.pi * 0.9, wd=0.14)
    burst(g, 0.32, 0.56, 0.02, 0.09, n=4, a0=math.pi * 0.55, span=math.pi * 0.9, wd=0.14)
    return 'knight'


def skill_k_def(g):
    # round shield, studded rim and boss, braced inside two guarding arcs
    g.circle(0.5, 0.5, 0.3)
    g.circle(0.5, 0.5, 0.235, 0)
    g.circle(0.5, 0.5, 0.2)
    g.circle(0.5, 0.5, 0.1, 0)
    g.circle(0.5, 0.5, 0.065)
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        g.circle(0.5 + math.cos(a) * 0.268, 0.5 + math.sin(a) * 0.268, 0.02, 0)
    for k in range(4):
        a = TAU * k / 4
        g.line([(0.5 + math.cos(a) * 0.11, 0.5 + math.sin(a) * 0.11), (0.5 + math.cos(a) * 0.19, 0.5 + math.sin(a) * 0.19)], 0.02, 0)
    g.poly(crescent(0.5, 0.5, 0.41, math.radians(125), math.radians(235), 0.05))
    g.poly(crescent(0.5, 0.5, 0.41, math.radians(-55), math.radians(55), 0.05))
    return 'ice'


def skill_a_trap(g):
    # bear trap with open serrated jaws
    g.ring(0.5, 0.62, 0.3, 0.045)
    g.poly([(0.2, 0.62), (0.8, 0.62), (0.8, 0.66), (0.2, 0.66)])
    for k in range(7):
        x = 0.26 + 0.08 * k
        g.poly([(x - 0.035, 0.6), (x, 0.44), (x + 0.035, 0.6)])
        g.poly([(x - 0.03, 0.68), (x + 0.0, 0.8), (x + 0.03, 0.68)])
    g.circle(0.5, 0.64, 0.05)
    g.line([(0.5, 0.64), (0.5, 0.2)], 0.025)
    g.ring(0.5, 0.17, 0.04, 0.02)
    return 'archer'


def skill_a_roll(g):
    # curled arrow loop rolling backwards with motion arcs
    g.poly(crescent(0.52, 0.5, 0.26, math.radians(-30), math.radians(250), 0.09))
    a1 = math.radians(250)
    hx, hy = 0.52 + 0.26 * math.cos(a1), 0.5 + 0.26 * math.sin(a1)
    g.poly([(hx - 0.12, hy + 0.02), (hx + 0.04, hy - 0.08), (hx + 0.04, hy + 0.1)])
    for k, y in enumerate((0.42, 0.56, 0.7)):
        g.line([(0.84 - 0.04 * k, y), (0.94, y)], 0.03)
    g.circle(0.52, 0.5, 0.07)
    return 'archer'


def skill_a_frost(g):
    # ice shard flung downward + arrow leaping back
    snowflake(g, 0.36, 0.64, 0.2, w=0.03)
    g.circle(0.36, 0.64, 0.05)
    arrow(g, 0.62, 0.5, 0.86, 0.16, w=0.035, head=0.1)
    for k, (x, y) in enumerate(((0.58, 0.42), (0.66, 0.6), (0.74, 0.5))):
        g.line([(x, y), (x + 0.1, y - 0.12)], 0.022)
    return 'ice'


def skill_a_rain(g):
    for k in range(7):
        x = 0.16 + 0.11 * k
        y = 0.16 + 0.1 * (k % 3)
        arrow(g, x - 0.06, y - 0.14, x + 0.06, y + 0.42, w=0.024, head=0.08, fl=(k % 2 == 0))
    g.poly([(0.06, 0.84), (0.94, 0.84), (0.94, 0.88), (0.06, 0.88)])
    return 'archer'


def skill_a_pierce(g):
    # fan volley: arrows bursting out of one point at the bottom, spread over a wide fan, with the fan's sweep arc behind them
    ox, oy = 0.5, 0.86
    for k in range(7):
        a = math.radians(-90 + (k - 3) * 17)
        r0, r1 = 0.22, (0.66 if k % 2 == 0 else 0.56) - 0.04 * abs(k - 3) ** 0.5
        arrow(g, ox + math.cos(a) * r0, oy + math.sin(a) * r0, ox + math.cos(a) * r1, oy + math.sin(a) * r1,
              w=0.026, head=0.1, fl=False)
    for r, w in ((0.76, 0.014),):
        pts = [(ox + math.cos(math.radians(-90 + t)) * r, oy + math.sin(math.radians(-90 + t)) * r) for t in range(-58, 59, 4)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            g.d.line([(x0 * W, y0 * W), (x1 * W, y1 * W)], fill=150 if r > 0.5 else 255, width=int(w * W))
    g.circle(ox, oy, 0.06)
    g.ring(ox, oy, 0.11, 0.02)
    return 'archer'


def skill_a_mark(g):
    # hunter's sigil: crosshair diamond with a claw mark
    g.poly([(0.5, 0.12), (0.88, 0.5), (0.5, 0.88), (0.12, 0.5)])
    g.poly([(0.5, 0.2), (0.8, 0.5), (0.5, 0.8), (0.2, 0.5)], 0)
    for k in range(3):
        x = 0.38 + 0.1 * k
        g.poly([(x + 0.06, 0.3), (x + 0.03, 0.3), (x - 0.05, 0.7), (x - 0.02, 0.7)])
    g.circle(0.5, 0.5, 0.03)
    return 'fire'


def skill_a_wind(g):
    # boot-shaped gust: swirling wind lines and a feather
    for k, (y, L, c) in enumerate(((0.3, 0.6, 0.1), (0.46, 0.7, 0.12), (0.62, 0.55, 0.1))):
        x0 = 0.14 + 0.06 * k
        g.line([(x0, y), (x0 + L, y)], 0.035)
        g.poly(crescent(x0 + L, y - c / 2 - 0.01, c / 2 + 0.01, math.radians(-90), math.radians(150), 0.035))
    # feather
    g.poly([(0.6, 0.84), (0.66, 0.74), (0.86, 0.62), (0.8, 0.74)])
    g.line([(0.56, 0.88), (0.84, 0.66)], 0.014, 0)
    return 'archer'


def skill_a_reaper(g):
    # skull-headed arrow with a scythe crescent
    g.poly(crescent(0.5, 0.5, 0.34, math.radians(200), math.radians(330), 0.09))
    arrow(g, 0.16, 0.86, 0.68, 0.34, w=0.04, head=0.13)
    g.circle(0.72, 0.28, 0.12)
    g.circle(0.68, 0.27, 0.03, 0)
    g.circle(0.77, 0.25, 0.03, 0)
    g.poly([(0.7, 0.36), (0.78, 0.33), (0.76, 0.4), (0.71, 0.42)])
    return 'arcane'


def drop(g, cx, cy, r, v=255):
    # a falling drop: round belly, pointed top
    g.circle(cx, cy, r, v)
    g.poly([(cx - r * 0.97, cy - r * 0.2), (cx, cy - r * 2.3), (cx + r * 0.97, cy - r * 0.2)], v)


def skill_a_steal(g):
    # steal arrow: an arrow driven through a mana drop, the drained mana running back along the shaft to the archer
    drop(g, 0.62, 0.42, 0.17)
    drop(g, 0.62, 0.42, 0.1, 0)
    arrow(g, 0.14, 0.86, 0.86, 0.14, w=0.04, head=0.13)
    for k, (x, y, r) in enumerate(((0.36, 0.5, 0.05), (0.26, 0.6, 0.038), (0.18, 0.69, 0.028))):
        drop(g, x - 0.06, y - 0.06, r)
    return 'mana'


def skill_m_mshield(g):
    # hexagonal mana barrier around a rune
    hexo = [(0.5 + 0.38 * math.cos(TAU * k / 6 + math.pi / 6), 0.5 + 0.38 * math.sin(TAU * k / 6 + math.pi / 6)) for k in range(6)]
    hexi = [(0.5 + 0.31 * math.cos(TAU * k / 6 + math.pi / 6), 0.5 + 0.31 * math.sin(TAU * k / 6 + math.pi / 6)) for k in range(6)]
    g.poly(hexo)
    g.poly(hexi, 0)
    shield(g, 0.5, 0.5, 0.3, 0.38)
    shield(g, 0.5, 0.5, 0.2, 0.27, 0)
    g.poly([(0.5, 0.36), (0.56, 0.5), (0.5, 0.62), (0.44, 0.5)])
    return 'arcane'


def skill_m_frost(g):
    # ice bolt: crystalline spear with frost trail
    g.poly([(0.84, 0.16), (0.62, 0.3), (0.32, 0.6), (0.4, 0.68), (0.7, 0.38)])
    g.line([(0.8, 0.2), (0.42, 0.58)], 0.012, 0)
    snowflake(g, 0.28, 0.72, 0.15, w=0.025)
    for (x, y) in ((0.6, 0.62), (0.3, 0.42), (0.7, 0.78)):
        g.circle(x, y, 0.02)
    return 'ice'


def skill_m_chain(g):
    # forked lightning arcing between three struck orbs
    bolt(g, [(0.2, 0.28), (0.34, 0.42), (0.28, 0.48), (0.44, 0.58), (0.5, 0.7)], 0.05)
    bolt(g, [(0.5, 0.7), (0.62, 0.52), (0.56, 0.48), (0.72, 0.38), (0.8, 0.24)], 0.05)
    bolt(g, [(0.8, 0.24), (0.84, 0.12)], 0.03)
    bolt(g, [(0.2, 0.28), (0.14, 0.14)], 0.03)
    for (x, y) in ((0.2, 0.28), (0.5, 0.7), (0.8, 0.24)):
        burst(g, x, y, 0.06, 0.13, n=8, wd=0.12)
        g.circle(x, y, 0.065)
    return 'ice'


def skill_m_blink(g):
    # hooded mage silhouette on the left, scattering into shards that reform on the right
    g.circle(0.3, 0.3, 0.075)
    g.poly([(0.22, 0.26), (0.3, 0.16), (0.38, 0.26), (0.4, 0.4), (0.44, 0.8), (0.16, 0.8), (0.2, 0.4)])
    g.circle(0.3, 0.31, 0.045, 0)
    for k in range(12):
        t = k / 11
        x = 0.46 + 0.34 * t + 0.03 * math.sin(k * 2.1)
        y = 0.28 + 0.48 * ((k * 7) % 11) / 10
        r = 0.032 * (1 - 0.55 * t)
        g.poly([(x, y - r * 1.7), (x + r, y), (x, y + r * 1.7), (x - r, y)])
    g.poly(crescent(0.52, 0.5, 0.4, math.radians(-40), math.radians(40), 0.05))
    return 'arcane'


def skill_m_tornado(g):
    # funnel of stacked crescents narrowing downwards
    for k in range(6):
        t = k / 5
        cy = 0.24 + 0.115 * k
        r = 0.3 - 0.22 * t
        cx = 0.5 + 0.05 * math.sin(k * 1.3)
        g.poly(crescent(cx, cy, r, math.radians(15), math.radians(325), 0.055 - 0.02 * t))
    g.poly(crescent(0.5, 0.88, 0.07, math.radians(180), math.radians(360), 0.03))
    for (x, y) in ((0.13, 0.5), (0.87, 0.58), (0.2, 0.74)):
        g.poly([(x - 0.03, y), (x, y - 0.03), (x + 0.03, y), (x, y + 0.03)])
    return 'arcane'


def skill_m_pillar(g):
    # column of fire erupting from a rune circle
    flame(g, 0.5, 0.78, 0.17, 0.66, ang=0.0, wav=0.6, seed=21)
    flame(g, 0.36, 0.8, 0.08, 0.3, ang=-0.25, wav=1.0, seed=22)
    flame(g, 0.64, 0.8, 0.08, 0.3, ang=0.25, wav=1.0, seed=23)
    flame(g, 0.5, 0.78, 0.07, 0.4, ang=0.0, wav=0.6, seed=24, v=0)
    g.poly(crescent(0.5, 0.78, 0.34, math.radians(10), math.radians(170), 0.05))
    return 'fire'


def skill_m_prison(g):
    # ice crystal cage
    for k, (x, h) in enumerate(((0.24, 0.42), (0.37, 0.58), (0.5, 0.7), (0.63, 0.58), (0.76, 0.42))):
        g.poly([(x - 0.05, 0.84), (x - 0.04, 0.84 - h * 0.8), (x, 0.84 - h), (x + 0.04, 0.84 - h * 0.8), (x + 0.05, 0.84)])
        g.line([(x, 0.82), (x, 0.84 - h * 0.85)], 0.01, 0)
    g.poly([(0.12, 0.84), (0.88, 0.84), (0.88, 0.89), (0.12, 0.89)])
    return 'ice'


def skill_m_meteor(g):
    # flaming rock diving from the top right with a long trail
    for k in range(3):
        flame(g, 0.38 + 0.02 * k, 0.64 - 0.02 * k, 0.17 - 0.035 * k, 0.6 - 0.1 * k, ang=math.radians(45), wav=0.8, seed=30 + k)
    g.circle(0.36, 0.66, 0.17)
    g.poly([(0.3, 0.6), (0.38, 0.56), (0.42, 0.62), (0.36, 0.7), (0.28, 0.68)], 0)
    g.circle(0.43, 0.72, 0.03, 0)
    return 'fire'


def skill_m_stop(g):
    # hourglass inside a clock ring with frozen hands
    g.ring(0.5, 0.5, 0.38, 0.04)
    for k in range(12):
        a = TAU * k / 12
        L = 0.06 if k % 3 == 0 else 0.03
        g.line([(0.5 + math.cos(a) * (0.33 - L), 0.5 + math.sin(a) * (0.33 - L)), (0.5 + math.cos(a) * 0.32, 0.5 + math.sin(a) * 0.32)], 0.02)
    g.poly([(0.36, 0.26), (0.64, 0.26), (0.53, 0.5), (0.64, 0.74), (0.36, 0.74), (0.47, 0.5)])
    g.poly([(0.41, 0.3), (0.59, 0.3), (0.5, 0.46)], 0)
    g.poly([(0.43, 0.7), (0.57, 0.7), (0.5, 0.6)], 0)
    g.poly([(0.33, 0.23), (0.67, 0.23), (0.67, 0.27), (0.33, 0.27)])
    g.poly([(0.33, 0.73), (0.67, 0.73), (0.67, 0.77), (0.33, 0.77)])
    return 'arcane'


def skill_m_haste(g):
    # haste: a boot with a swept-back wing at the heel and speed streaks trailing behind it
    g.poly([(0.42, 0.24), (0.6, 0.24), (0.6, 0.56), (0.8, 0.62), (0.86, 0.68), (0.86, 0.76), (0.42, 0.76), (0.4, 0.5)])   # boot
    g.poly([(0.4, 0.68), (0.87, 0.68), (0.87, 0.71), (0.4, 0.71)], 0)                                                       # sole seam
    g.line([(0.44, 0.32), (0.58, 0.32)], 0.02, 0)                                                                            # cuff
    for k in range(3):                                                                                                       # wing feathers
        y = 0.36 + 0.07 * k
        g.poly([(0.42, y), (0.42, y + 0.06), (0.24 - 0.05 * k, y - 0.05 + 0.02 * k), (0.2 - 0.05 * k, y - 0.1 + 0.02 * k)])
    for k, (y, L) in enumerate(((0.58, 0.28), (0.66, 0.36), (0.74, 0.24))):                                                 # speed streaks
        g.line([(0.36 - L, y), (0.34, y)], 0.03 - 0.006 * k)
    return 'arcane'


SKILLS.update({k: v for k, v in dict(globals()).items() if k.startswith(('skill_k_', 'skill_a_', 'skill_m_'))})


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

# 가장 나쁜 자리의 사진. 왼쪽은 게임에서 보이는 모습, 오른쪽은 위에서 본 그림.   python3 shots.py <rpg/world> <scenes.json> <폴더>
import json, math, os, sys
from collections import OrderedDict
from PIL import Image, ImageDraw, ImageFont
D, F, O = sys.argv[1:4]; SC = json.load(open(F, encoding='utf8')); P = json.load(open(D + '/props.json', encoding='utf8'))['props']; os.makedirs(O, exist_ok=True)
PPM = 39.6; SP = math.sin(0.5); W = 640; H = 600; TOP = 58; B = 256
def font(n):
    for f in ('malgun.ttf', 'C:/Windows/Fonts/malgun.ttf', '/usr/share/fonts/truetype/nanum/NanumGothic.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/System/Library/Fonts/AppleSDGothicNeo.ttc', 'DejaVuSans.ttf'):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()
F1, F2 = font(17), font(13); PG = OrderedDict(); GR = {}; DM = {}
def page(g):
    if g in PG: PG.move_to_end(g); return PG[g]
    f = '%s/p%d.webp' % (D, g); PG[g] = Image.open(f).convert('RGBA') if os.path.exists(f) else None
    if len(PG) > 24: PG.popitem(False)
    return PG[g]
def load(C, k, f, m):
    if k not in C: C[k] = Image.open(f).convert(m) if os.path.exists(f) else None
    return C[k]
def floor(x0, z0, x1, z1, w, h, name, C, mode, res):     # 땅 그림이나 막힌 칸 그림을 [x0..x1] x [z0..z1] 만큼 잘라 w x h 로 편다
    im = Image.new(mode, (w, h)); sx = w / (x1 - x0); sz = h / (z1 - z0)
    for i in range(math.floor(x0 / B), math.floor(x1 / B) + 1):
        for j in range(math.floor(z0 / B), math.floor(z1 / B) + 1):
            t = load(C, '%d_%d' % (i, j), '%s/%s_%d_%d.%s' % (D, name, i, j, 'webp' if name == 'g' else 'png'), mode)
            if t is None: continue
            a, c = max(x0, i * B), min(x1, (i + 1) * B); e, g = max(z0, j * B), min(z1, (j + 1) * B)
            if c <= a or g <= e: continue
            u, v = t.width / B, t.height / B; px = [round((a - x0) * sx), round((e - z0) * sz), round((c - x0) * sx), round((g - z0) * sz)]
            if px[2] <= px[0] or px[3] <= px[1]: continue
            im.paste(t.resize((px[2] - px[0], px[3] - px[1]), res, ((a - i * B) * u, (e - j * B) * v, (c - i * B) * u, (g - j * B) * v)), (px[0], px[1]))
    return im
def game(s):
    k = min(1.0, W / (2 * s['h'] * PPM)); m = PPM * k; cx, cy = W / 2, H * 0.6; zx = W / 2 / m; z0 = s['z'] - cy / (m * SP); z1 = s['z'] + (H - cy) / (m * SP)
    im = floor(s['x'] - zx, z0, s['x'] + zx, z1, W, H, 'g', GR, 'RGB', Image.BILINEAR).convert('RGBA'); at = lambda x, z: (cx + (x - s['x']) * m, cy + (z - s['z']) * m * SP)
    for t in sorted(s['items'], key=lambda t: (not t['flat'], t['z'])):
        p = P[t['n']]['s']; g = page(p[0]); f = t['f'] * k; w, h = max(1, round(p[3] * f)), max(1, round(p[4] * f)); X, Y = at(t['x'], t['z']); X += p[5] * f; Y += p[6] * f
        if g is None or X > W or Y > H or X + w < 0 or Y + h < 0: continue
        im.alpha_composite(q := g.crop((p[1], p[2], p[1] + p[3], p[2] + p[4])).resize((w, h), Image.BILINEAR), (max(0, round(X)), max(0, round(Y))), (max(0, -round(X)), max(0, -round(Y))))
    d = ImageDraw.Draw(im, 'RGBA')
    for t in s['items']:
        if t['hi']:
            for q in t['P']: d.line([at(*a) for a in q + q[:1]], fill=(255, 70, 60, 230), width=2)
    X, Y = at(s['x'], s['z']); d.line([(X - 9, Y), (X + 9, Y)], fill=(255, 235, 60), width=3); d.line([(X, Y - 9), (X, Y + 9)], fill=(255, 235, 60), width=3); return im
def plan(s):
    m = W / (2 * s['h']); hz = H / 2 / m; x0, z0 = s['x'] - s['h'], s['z'] - hz; at = lambda x, z: ((x - x0) * m, (z - z0) * m)
    r = floor(x0, z0, s['x'] + s['h'], s['z'] + hz, W, H, 'd', DM, 'RGB', Image.NEAREST).getchannel(0).point(lambda v: 255 if v & 1 else 0)
    im = Image.new('RGB', (W, H), (236, 232, 222)); im.paste((150, 156, 168), (0, 0), r); d = ImageDraw.Draw(im, 'RGBA'); e = m / 4
    for c in s['cells']: X, Y = at(*c); d.rectangle([X - e, Y - e, X + e, Y + e], fill=(235, 60, 50, 150))
    for t in sorted(s['items'], key=lambda t: t['hi']):
        if t['soft']: continue
        for q in t['P']:
            L = [at(*a) for a in q]
            if t['hi']: d.polygon(L, fill=(255, 140, 0, 90))
            d.line(L + L[:1], fill=(200, 40, 20) if t['hi'] else (40, 80, 150), width=3 if t['hi'] else 1)
    X, Y = at(s['x'], s['z']); d.line([(X - 9, Y), (X + 9, Y)], fill=(0, 0, 0), width=2); d.line([(X, Y - 9), (X, Y + 9)], fill=(0, 0, 0), width=2)
    n = 1 if m > 60 else 5; d.rectangle([14, H - 20, 14 + n * m, H - 15], fill=(0, 0, 0)); d.text((16 + n * m, H - 28), ' %d m' % n, fill=(0, 0, 0), font=F2); return im
for f in os.listdir(O):
    if f.endswith('.png') and f[:2].isdigit(): os.remove(os.path.join(O, f))
for n, s in enumerate(SC, 1):
    im = Image.new('RGB', (W * 2 + 6, H + TOP), (28, 30, 36)); d = ImageDraw.Draw(im); d.text((12, 7), '%d. %s   (%.1f, %.1f)' % (n, s['title'], s['x'], s['z']), fill=(255, 255, 255), font=F1); d.text((12, 33), s['text'], fill=(205, 210, 220), font=F2)
    d.text((W + 18, 9), '회색 막힌 칸 · 파란 선 물건이 땅에 닿는 자리 · 빨간색 문제가 있는 곳', fill=(205, 210, 220), font=F2); im.paste(game(s).convert('RGB'), (0, TOP)); im.paste(plan(s), (W + 6, TOP)); im.save('%s/%02d_%s.png' % (O, n, s['kind']))

# python3 tools/world/mkpack.py <forge dir> [prefix]  — APPENDS freshly forged props (default: the market's zz_mk_*) to rpg/world/props.json
# without repacking the world: their pages go after the existing ones, the existing props keep their indices (blocks' o_ files point at them).
# A rerun replaces what an earlier run of this script added (props.json remembers its first page as "mkp0").
import sys, json, os, glob, re
from PIL import Image, ImageFilter
import numpy as np
src = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else 'zz_mk_'; dst = 'rpg/world'
J = json.load(open(dst + '/props.json')); M = json.load(open(src + '/meta.json'))
p0 = J.get('mkp0', J['pages'])
OLDI = {k: i for i, k in enumerate(J['props']) if k.startswith(pre)}   # what was here before keeps its place (blocks' o_ files point at the index)
for k in [k for k in J['props'] if k.startswith(pre)]: del J['props'][k]
if any(v['s'][0] >= p0 or ('sh' in v and v['sh'][0] >= p0) for v in J['props'].values()): raise SystemExit('a prop outside %s* lives on the appended pages' % pre)
for f in glob.glob(dst + '/p*.webp'):
    if re.fullmatch(r'p\d+\.webp', os.path.basename(f)) and int(os.path.basename(f)[1:-5]) >= p0: os.remove(f)
J['ph'] = J['ph'][:p0]; J['pages'] = p0
items = []
for n, m in sorted(M.items(), key=lambda q: (OLDI.get(q[0], 1 << 30), q[0])):
    if not n.startswith(pre) or not os.path.exists(f'{src}/{n}.png'): continue
    im = Image.open(f'{src}/{n}.png').convert('RGBA'); im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
    a = np.array(im)[:, :, 3]; ys, xs = np.where(a > 8); x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; im = im.crop((x0, y0, x1, y1))
    it = dict(n=n, im=im, ox=m['x0'] + x0, oy=m['y0'] + y0, m=m); sp = f'{src}/{n}_s.png'
    if 's' in m and os.path.exists(sp):
        s = Image.open(sp).convert('RGBA').split()[3].filter(ImageFilter.GaussianBlur(1.2)); s = s.resize((max(1, s.width // 2), max(1, s.height // 2)), Image.LANCZOS)
        sa = np.array(s); ys, xs = np.where(sa > 6)
        if len(xs):
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; s = s.crop((x0, y0, x1, y1))
            sa = np.array(s, np.float32) / 255; t = np.clip((sa - 0.08) / 0.5, 0, 1); hard = t * t * (3 - 2 * t) * 112.0
            si = Image.new('RGBA', s.size, (8, 10, 6, 0)); si.putalpha(Image.fromarray(hard.astype(np.uint8))); it['sim'] = si; it['sox'] = m['s'][0] + x0 * 2; it['soy'] = m['s'][1] + y0 * 2
    items.append(it)
PW, HL = 2048, 640; pages = []
def newpage(lim=HL): p = dict(im=Image.new('RGBA', (PW, lim), (0, 0, 0, 0)), x=0, y=0, rh=0, lim=lim); pages.append(p); return p
rects = []
for it in items:
    rects.append((it['im'].height, it['im'].width, (it['n'], 'b'), it['im']))
    if 'sim' in it: rects.append((it['sim'].height, it['sim'].width, (it['n'], 's'), it['sim']))
rects.sort(key=lambda r: (-r[0], -r[1])); cur = newpage(); pos = {}
for h, w, key, img in rects:
    if cur['x'] + w + 2 > PW: cur['x'] = 0; cur['y'] += cur['rh'] + 2; cur['rh'] = 0
    if cur['y'] + h + 2 > cur['lim']: cur = newpage(max(HL, h + 2))
    cur['im'].paste(img, (cur['x'] + 1, cur['y'] + 1)); pos[key] = (p0 + len(pages) - 1, cur['x'] + 1, cur['y'] + 1, w, h); cur['x'] += w + 2; cur['rh'] = max(cur['rh'], h)
for it in items:
    m = it['m']; p, x, y, w, h = pos[(it['n'], 'b')]; o = dict(b=m['base'], c=m['cls'], s=[p, x, y, w, h, round(it['ox'], 1), round(it['oy'], 1)], t=m['top'])
    if (it['n'], 's') in pos: p, x, y, w, h = pos[(it['n'], 's')]; o['sh'] = [p, x, y, w, h, round(it['sox'], 1), round(it['soy'], 1)]
    for k in ('rad', 'poly', 'glow', 'flat'):
        if k in m: o[k] = m[k]
    J['props'][it['n']] = o
tot = 0
for i, p in enumerate(pages):
    im = p['im'].crop((0, 0, PW, min(p['lim'], p['y'] + p['rh'] + 2))); f = f'{dst}/p{p0 + i}.webp'; im.save(f, 'WEBP', quality=88, alpha_quality=92, method=6); J['ph'].append(im.height); tot += os.path.getsize(f)
NEWI = {k: i for i, k in enumerate(J['props'])}; bad = [k for k, i in OLDI.items() if NEWI.get(k) != i]
if bad: raise SystemExit('prop indices would move (%s...): nothing written to props.json' % bad[:3])
J['pages'] = p0 + len(pages); J['mkp0'] = p0
json.dump(J, open(dst + '/props.json', 'w'), separators=(',', ':'))
print(len(items), 'props on', len(pages), 'pages from p%d' % p0, round(tot / 1e6, 2), 'MB; prop index of', items[0]['n'], '=', list(J['props']).index(items[0]['n']))

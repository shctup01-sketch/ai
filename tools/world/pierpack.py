# python3 tools/world/pierpack.py <forge dir> [write]
# Corner piers for the built dungeons (crypt / tower / prison floors). Each wall piece is 5.6 m of masonry cut square at both ends, so where two
# pieces meet at a corner, a T, or where a tall wall steps down to the low front parapet, the cut ends and notches showed. This puts a squared
# pier of the same masonry (forge3 dunCorner: zz_pier_<kind>[low]_<v>) over every such joint: tall if any wall meeting there is tall.
# Props: the zz_pier_* renders are APPENDED to props.json after every existing prop (indices of existing props never move), on a page of their
# own after the last page; a rerun replaces them in place. Blocks: earlier piers are removed from o_ files, then placed again; the pier's
# square blocks its cells in d_ (R bit 0) — joints are inside walls already, so this only closes slivers.
import sys, json, os, glob, re, hashlib
import numpy as np
from PIL import Image, ImageFilter
src = sys.argv[1]; WRITE = 'write' in sys.argv; dst = 'rpg/world'; SEG = 5.6; HD = SEG / 2 / 2 ** 0.5   # dungeon floors are laid out on a grid turned 45 degrees in the world: an x piece runs along (1, 1), a z piece along (-1, 1)
J = json.load(open(dst + '/props.json')); M = json.load(open(src + '/meta.json')); P = J['props']
old = [k for k in P if k.startswith('zz_pier_')]
if old:
    names = list(P); i0 = names.index(old[0])
    if names[i0:] != old: raise SystemExit('zz_pier_ props are not the last ones')
    pg = {P[k]['s'][0] for k in old} | {P[k]['sh'][0] for k in old if 'sh' in P[k]}
    if min(pg) != J['pages'] - len(pg) or any(v['s'][0] in pg or v.get('sh', [-1])[0] in pg for k, v in P.items() if k not in old): raise SystemExit('pier pages are shared')
    for k in old: del P[k]
    J['pages'] -= len(pg); J['ph'] = J['ph'][:J['pages']]
base = len(P)
# ---- sprites (same treatment as mkpack.py) ----
items = []
for n in sorted(k for k in M if k.startswith('zz_pier_')):
    m = M[n]; im = Image.open(f'{src}/{n}.png').convert('RGBA'); im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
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
rects = sorted([(it['im'].height, it['im'].width, (it['n'], 'b'), it['im']) for it in items] + [(it['sim'].height, it['sim'].width, (it['n'], 's'), it['sim']) for it in items if 'sim' in it], key=lambda r: (-r[0], -r[1]))
PW = 1024; page = Image.new('RGBA', (PW, 1024)); x = y = rh = 0; pos = {}; pno = J['pages']
for h, w, key, img in rects:
    if x + w + 2 > PW: x = 0; y += rh + 2; rh = 0
    page.paste(img, (x + 1, y + 1)); pos[key] = (pno, x + 1, y + 1, w, h); x += w + 2; rh = max(rh, h)
page = page.crop((0, 0, PW, y + rh + 2))
for it in items:
    m = it['m']; p, x, y, w, h = pos[(it['n'], 'b')]; o = dict(b=m['base'], c=m['cls'], s=[p, x, y, w, h, round(it['ox'], 1), round(it['oy'], 1)], t=m['top'])
    if (it['n'], 's') in pos: p, x, y, w, h = pos[(it['n'], 's')]; o['sh'] = [p, x, y, w, h, round(it['sox'], 1), round(it['soy'], 1)]
    for k in ('rad', 'poly', 'glow', 'flat'):
        if k in m: o[k] = m[k]
    P[it['n']] = o
NAMES = list(P); IDX = {n: i for i, n in enumerate(NAMES)}; PIER = {n: i for n, i in IDX.items() if n.startswith('zz_pier_')}
# ---- joints ----
WR = re.compile(r'^wall_(crypt|dungeon|tower)(low)?(_torch)?_(x|z)(_\d+)?$')
blocks = {}
for f in glob.glob(dst + '/o_*.bin'):
    i, j = map(int, re.findall(r'o_(-?\d+)_(-?\d+)', f)[0]); a = np.fromfile(f, '<i2').reshape(-1, 3)
    keep = a[~np.isin(a[:, 0], list(PIER.values()))] if old else a
    blocks[(i, j)] = keep
V = {}
for (i, j), a in blocks.items():
    for pid, px, pz in a:
        if pid >= base: continue
        mm = WR.match(NAMES[pid])
        if not mm: continue
        kind, low, d = mm.group(1), bool(mm.group(2)), mm.group(4); X, Z = i * 256 + px / 16, j * 256 + pz / 16
        for e in (-1, 1):
            vx, vz = (X + e * HD, Z + e * HD) if d == 'x' else (X - e * HD, Z + e * HD); k = (round(vx * 2), round(vz * 2))
            V.setdefault(k, []).append((kind, low, d))
add = {}; nput = 0
for (kx, kz), es in V.items():
    dirs = {e[2] for e in es}; tall = any(not e[1] for e in es); mixed = tall and any(e[1] for e in es)
    if len(dirs) < 2 and not mixed and len(es) > 1: continue
    kind = max(set(e[0] for e in es), key=[e[0] for e in es].count); v = int(hashlib.md5(f'{kx},{kz}'.encode()).hexdigest(), 16) % 2
    n = f'zz_pier_{kind}{"" if tall else "low"}_{v}'; X, Z = kx / 2, kz / 2; ci, cj = int(X // 256), int(Z // 256)
    add.setdefault((ci, cj), []).append((PIER[n], round((X - ci * 256) * 16), round((Z - cj * 256) * 16))); nput += 1
import collections; print("incident counts", collections.Counter(len(e) for e in V.values())); print("joints", len(V), "piers", nput, "blocks", len(add))
if not WRITE: raise SystemExit('dry run (add "write")')
page.save(f'{dst}/p{pno}.webp', 'WEBP', quality=88, alpha_quality=92, method=6); J['ph'].append(page.height); J['pages'] = pno + 1
json.dump(J, open(dst + '/props.json', 'w'), separators=(',', ':'))
cells = 0
for k, a in blocks.items():
    new = add.get(k, [])
    if not new and not old: continue
    out = np.concatenate([a, np.array(new, np.int16).reshape(-1, 3)]) if new else a
    out.astype('<i2').tofile('%s/o_%d_%d.bin' % (dst, *k))
    if new:
        fp = '%s/d_%d_%d.png' % (dst, *k); im = np.array(Image.open(fp)); R = im[:, :, 0]; H, W = R.shape; c = 256 / W
        for _, px, pz in new:
            X, Z = px / 16, pz / 16
            for zz in range(max(0, int((Z - 0.8) / c)), min(H, int((Z + 0.8) / c) + 1)):
                for xx in range(max(0, int((X - 0.8) / c)), min(W, int((X + 0.8) / c) + 1)):
                    if not R[zz, xx] & 1: R[zz, xx] |= 1; cells += 1
        Image.fromarray(im).save(fp)
print('written page p%d' % pno, page.size, 'newly blocked cells', cells)

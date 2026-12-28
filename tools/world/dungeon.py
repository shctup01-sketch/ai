# A dungeon handed over as one floor picture, cut pieces and a table (던전 자료.json) becomes blocks of the game's world.
#   python tools/world/dungeon.py <config.json> <bundle folder>    writes into rpg/world (a rerun replaces what this dungeon wrote before)
#     --look a.png    also paints the whole of it flat, and once more with the shut cells over it (a_칸.png)
#     --art folder    where the game's own pictures are, if rpg/ of this checkout has not got them (the flame)
# The config is described in DUNGEON.md. Nothing here makes a way in: portals are written by hand, when the place is to be open.
import json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(os.path.join(HERE, '../../rpg/world'))
B, N, SP = 256, 512, math.sin(0.5)          # a block, its cells, the slant every picture is made at (the page: PITCH)
SHUT, OUT = 1, 3                            # red channel: shut; shut and outside the floor


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def save(f, j):
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(j, h, ensure_ascii=False, separators=(',', ':'))


def inside(poly, x, z):
    c = np.zeros(x.shape, bool); n = len(poly)
    for i in range(n):
        (x0, z0), (x1, z1) = poly[i], poly[i - 1]
        if z0 == z1: continue
        c ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0)
    return c


def grow(a, r):                              # a mask spread by r cells (a round brush)
    o = a.copy(); n = int(math.ceil(r))
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            if (i or j) and i * i + j * j <= r * r:
                s = np.zeros_like(a); s[max(0, j):a.shape[0] + min(0, j), max(0, i):a.shape[1] + min(0, i)] = a[max(0, -j):a.shape[0] + min(0, -j), max(0, -i):a.shape[1] + min(0, -i)]; o |= s
    return o


def flood(open_, seeds):
    seen = np.zeros_like(open_); st = [s for s in seeds if open_[s]]
    for s in st: seen[s] = 1
    while st:
        j, i = st.pop()
        for q in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= q[0] < open_.shape[0] and 0 <= q[1] < open_.shape[1] and open_[q] and not seen[q]: seen[q] = 1; st.append(q)
    return seen


def main():
    cf = sys.argv[1]; C = load(cf); src = sys.argv[2]; D = load(os.path.join(src, C.get('자료', '던전 자료.json'))); K = D['점_한미터']; ID = C['이름표']
    look = sys.argv[sys.argv.index('--look') + 1] if '--look' in sys.argv else None
    bi0, bj0 = C['블록']; ox, oz = bi0 * B + C.get('가운데', [128, 128])[0], bj0 * B + C.get('가운데', [128, 128])[1]
    pic = lambda n: Image.open(os.path.join(src, n)).convert('RGBA')
    # ---- where every picture lies, on whole points of the bundle (0, 0: the middle of the scene)
    L = []
    for p in D['조각']:
        im = pic(os.path.join('조각', p['그림'])); X, Y = p.get('왼쪽 위(점)') or (round(p['x'] * K + p['밀기'][0]), round(p['z'] * K * SP + p['밀기'][1] + C.get('세로 맞춤', 0.34)))
        L.append(dict(im=im, X=X, Y=Y, x=p['x'], z=p['z'], n=p['이름'], q=None if p['이름'] in C.get('막지 않음', []) else p.get('막는자리') or None, low=p.get('맨밑')))
    fl = D['바닥']; gore = D.get('핏자국(뺄 수 있음)'); floor = pic(gore['바닥'] if gore else fl['그림']); fX, fY = fl['왼쪽 위(점)']
    # ---- the pieces were cut out of one picture, so along the edge between two of them each has only a part of a point: the black below showed there as a dark hairline.
    # The one behind is carried on two points under the one in front (never where nothing stands in front of it)
    stand = sorted((p for p in L if not p['low']), key=lambda p: p['z'])
    x0, y0 = min(p['X'] for p in L) - 4, min(p['Y'] for p in L) - 4; w, h = max(p['X'] + p['im'].width for p in L) + 4 - x0, max(p['Y'] + p['im'].height for p in L) + 4 - y0
    front = np.zeros((h, w), np.uint8)
    for p in reversed(stand):
        a = np.pad(np.array(p['im']), ((3, 3), (3, 3), (0, 0))); p['X'] -= 3; p['Y'] -= 3; H, V = a.shape[:2]
        f = front[p['Y'] - y0:p['Y'] - y0 + H, p['X'] - x0:p['X'] - x0 + V]; keep = a[..., 3].copy(); c = a[..., :3].astype(float); al = a[..., 3] > 250
        for _ in range(3):
            s = np.zeros((H, V, 3)); k = np.zeros((H, V))
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                m = np.roll(al, (dj, di), (0, 1)); s += np.roll(c, (dj, di), (0, 1)) * m[..., None]; k += m
            new = ~al & (k > 0) & (f > 0); c[new] = s[new] / k[new][:, None]; al |= new
            a[..., :3][new] = np.clip(c[new] + 0.5, 0, 255); a[..., 3][new] = 255
        np.maximum(f, keep, out=f); p['a'] = a; ys, xs = np.nonzero(a[..., 3])
        if not len(ys): p['a'] = None; continue
        t, l = ys.min(), xs.min(); p['a'] = a[t:ys.max() + 1, l:xs.max() + 1]; p['X'] += int(l); p['Y'] += int(t)
    # ---- a wall cut into strips is one picture again, each strip with its own depth: no seams, and a fifth of the props
    runs, used = [], set()
    for i, p in enumerate(L):
        if i in used or p['low'] or p.get('a') is None: continue
        r = [p]; used.add(i); q = i + 1
        while q < len(L) and C.get('잇기', 1) and p['q'] is not None and L[q].get('a') is not None and L[q]['n'] == p['n'] and not L[q]['low'] and len(r) < 24 and L[q]['x'] > r[-1]['x'] and L[q]['x'] - r[-1]['x'] < 1.3 and abs(L[q]['z'] - r[-1]['z']) < 1.3 and p['n'] in C.get('벽', []) \
                and (len(r) < 2 or abs(L[q]['z'] - r[-1]['z']) < 0.05 or (L[q]['z'] > r[-1]['z']) == (r[-1]['z'] > r[0]['z'])):   # round a corner another one begins: its feet are told as one straight shape
            r.append(L[q]); used.add(q); q += 1
        runs.append(r)
    J = load(os.path.join(W, 'props.json')); old = [k for k, v in J['props'].items() if v.get('dg') == ID]; p0 = min((J['props'][k]['s'][0] for k in old), default=J['pages'])
    if old and max(v['s'][0] for v in J['props'].values() if v.get('dg') != ID) >= p0: sys.exit('다른 던전의 그림이 뒤에 있습니다. 뒤에 넣은 것부터 다시 넣으세요')
    if old and list(J['props'])[-len(old):] != old: sys.exit('이 던전의 물건이 맨 뒤에 있지 않습니다')
    for k in old: del J['props'][k]
    J['ph'] = J['ph'][:p0]; PR, PICS, PLACE = J['props'], [], []
    lt = C.get('불빛') or D.get('화로 lt 고침') or D.get('화로 lt')

    def add(name, a, X, Y, x, z, **o):       # X, Y: the picture's corner, points; x, z: where it stands, m. A place is kept to a sixteenth of a metre: what that loses goes into the picture's own offset
        x16, z16 = round((ox + x) * 16) / 16 - ox, round((oz + z) * 16) / 16 - oz; n = f'{ID}_{name}'
        PR[n] = dict(b=n if o.pop('own', 0) else f'{ID}_{name.split("_")[0]}', c=o.pop('c', 'stone'), s=[0, 0, 0, a.shape[1], a.shape[0], round(X - x16 * K, 2), round(Y - z16 * K * SP, 2)], t=round(o.pop('t', 0), 2), ppm=K, jit=0, dg=ID, **o)
        PICS.append((n, a)); return n, x16, z16

    def place(q): PLACE.append(q)
    far = min(p['z'] for p in L) - 4
    place(add('floor', np.array(floor), fX, fY, 0, max(far, -100), flat=1, c='floor'))
    for i, p in enumerate(p for p in L if p['low']): place(add(f'low_{i}', np.array(p['im']), p['X'], p['Y'], 0, max(far, -100) + 0.25 + i / 8, flat=1, c='floor'))
    for i, g in enumerate(gore['조각'] if gore else []): place(add(f'gore_{i}', np.array(pic(g['그림'])), *g['왼쪽 위(점)'], (g['왼쪽 위(점)'][0] + g['크기'][0] / 2) / K, max(far, -100) + 1 + i / 8, flat=1, c='floor', gore=1))
    fires = [tuple(q) for q in D.get('화로 자리', [])]; FL = C.get('불꽃'); done = 0; bowls = []
    for i, r in enumerate(runs):
        X, Y = min(p['X'] for p in r), min(p['Y'] for p in r); a = np.zeros((max(p['Y'] + p['a'].shape[0] for p in r) - Y, max(p['X'] + p['a'].shape[1] for p in r) - X, 4), np.uint8); z = max(p['z'] for p in r); x = r[0]['x']; st = []
        for m, p in enumerate(r):            # a strip reaches to where the next begins; what two of them share goes to the nearer one
            s = a[p['Y'] - Y:p['Y'] - Y + p['a'].shape[0], p['X'] - X:p['X'] - X + p['a'].shape[1]]; on = p['a'][..., 3] > s[..., 3]; s[on] = p['a'][on]
            e = r[m + 1]['X'] - X if m + 1 < len(r) else a.shape[1]; b = st[-1][1] if st else 0
            if e > b: st.append([b, e, round(p['z'] - z, 3)])
        o = dict(t=max(0.3, (z * K * SP - Y) / (K * math.cos(0.5))), c='gate' if r[0]['n'] == C.get('문', '문') else 'wall' if len(r) > 1 or r[0]['n'] in C.get('벽', []) else 'stone')
        if len(r) > 1: o['st'] = st
        q = [v for p in r if p['q'] for v in (p['q'] if p['n'] in C.get('벽', []) else snug(p['q'], C))]; kind = C.get('이름', {}).get(r[0]['n'], 'thing')
        near = [f for f in fires if math.hypot(f[0] - x, f[1] - z) < 0.9] if r[0]['n'] == C.get('화로', '화로') else []
        n, x16, z16 = add(f'{kind}_{i}', a, X, Y, x, z, **o); place((n, x16, z16))
        if q: PR[n]['poly'] = [[round(u - x16, 2), round(v - z16, 2)] for u, v in hull(q)]
        if near: PR[n]['lt'] = lt; done += 1; bowls.append((n, x, z, X, Y, a))
    if FL and bowls:                          # the flame that stands in the bowls: frames of a sheet the game already has
        sh = Image.open(os.path.join(sys.argv[sys.argv.index('--art') + 1] if '--art' in sys.argv else os.path.join(W, '..'), FL['그림'])).convert('RGBA'); fx, fy, fw, fh, col, cnt = FL['칸']; names = []
        k = FL['넓이'] * K / fw; tw, th = round(fw * k), round(fh * k)
        for m in range(cnt):
            f = np.array(sh.crop((fx + m % col * fw, fy + m // col * fh, fx + m % col * fw + fw, fy + m // col * fh + fh)).resize((tw, th), Image.LANCZOS))
            n = f'{ID}_flame_{m}'; names.append(n); PR[n] = dict(b=f'{ID}_flame', c='stone', s=[0, 0, 0, tw, th, round(-tw / 2, 2), round(-th * FL.get('밑', 0.98), 2)], t=0, ppm=K, jit=0, dg=ID); PICS.append((n, f))
        PR[names[0]]['an'] = names; PR[names[0]]['ant'] = FL.get('한 장', 80); PR[names[0]]['poly'] = None; del PR[names[0]]['poly']
        for n, x, z, X, Y, a in bowls:        # one prop a bowl, for each bowl hangs at its own height; the frames are shared
            cols = np.nonzero((a[..., 3] > 128)[:max(1, a.shape[0] // 3)].any(0))[0]; cx = X + (cols.min() + cols.max() + 1) / 2 if len(cols) else X + a.shape[1] / 2; top = Y + np.nonzero((a[..., 3] > 128).any(1))[0].min()
            x16, z16 = round((ox + cx / K) * 16) / 16 - ox, round((oz + z + 0.1) * 16) / 16 - oz; dx, dy = cx - x16 * K, top + FL.get('깊이', 0.16) * K - z16 * K * SP
            f0 = f'{n}_f0'; L2 = []
            for m, q in enumerate(names):
                e = json.loads(json.dumps(PR[q])); e.pop('an', None); e['s'][5] = round(e['s'][5] + dx, 2); e['s'][6] = round(e['s'][6] + dy, 2); e['of'] = q; PR[f'{n}_f{m}'] = e; L2.append(f'{n}_f{m}')
            PR[f0]['an'] = L2; place((f0, x16, z16))
        for q in names: PR[q].pop('an', None)
    # ---- pages: the floor and the low sheet each on their own, the rest on shelves
    pages = []; big = [q for q in PICS if q[1].shape[1] > 1400]; rest = sorted((q for q in PICS if q[1].shape[1] <= 1400), key=lambda q: -q[1].shape[0]); PW = 2048
    for n, a in big: PR[n]['s'][0] = p0 + len(pages); PR[n]['s'][1:3] = [0, 0]; pages.append((a, 1))
    cur = None
    for n, a in rest:
        hh, ww = a.shape[:2]
        if cur is None or (cur['x'] + ww > PW and cur['y'] + cur['h'] + 2 + hh > 2048): cur = dict(a=np.zeros((2048, PW, 4), np.uint8), x=0, y=0, h=0); pages.append((cur, 0))
        if cur['x'] + ww > PW: cur['y'] += cur['h'] + 2; cur['x'] = cur['h'] = 0
        cur['a'][cur['y']:cur['y'] + hh, cur['x']:cur['x'] + ww] = a; PR[n]['s'][0:3] = [p0 + len(pages) - 1, cur['x'], cur['y']]; cur['x'] += ww + 2; cur['h'] = max(cur['h'], hh); cur['e'] = cur['y'] + cur['h']
    for n in list(PR):
        e = PR[n]
        if e.get('dg') == ID and 'of' in e: e['s'][0:3] = PR[e.pop('of')]['s'][0:3]
    for n in [f'{ID}_flame_{m}' for m in range(99)]: PR.pop(n, None)
    size = 0
    for i, (a, one) in enumerate(pages):
        im = Image.fromarray(a if one else a['a'][:a['e']]); f = os.path.join(W, f'p{p0 + i}.webp'); im.save(f, 'WEBP', quality=C.get('화질', 92), method=6, alpha_quality=100); J['ph'].append(im.height); size += os.path.getsize(f)
    J['pages'] = p0 + len(pages); idx = {n: i for i, n in enumerate(PR)}
    # ---- the cells. Fine squares first (an eighth of a metre), then the half-metre cells of the game
    F = 8; x_, z_ = [q for p in L if p['q'] for q in [v[0] for v in p['q']]], [q for p in L if p['q'] for q in [v[1] for v in p['q']]]; m = 6
    gx0, gz0 = math.floor(ox + min(x_)) - m, math.floor(oz + min(z_)) - m; gw, gh = math.ceil(ox + max(x_)) + m - gx0, math.ceil(oz + max(z_)) + m - gz0
    gx, gz = np.meshgrid((np.arange(gw * F) + 0.5) / F + gx0 - ox, (np.arange(gh * F) + 0.5) / F + gz0 - oz); wall = np.zeros(gx.shape, bool); things = np.zeros(gx.shape, bool); doors = []
    small = []
    for r in runs:
        door = r[0]['n'] == C.get('문', '문')
        if door:                              # an arch: its two feet stand, the middle of it is open
            q = [v for p in r if p['q'] for v in p['q']]; lo, hi = min(v[0] for v in q), max(v[0] for v in q); g = C.get('문 트임', 0.6) / 2; a, b = lo + (hi - lo) * (0.5 - g), lo + (hi - lo) * (0.5 + g); doors.append((r, a, b))
        for p in r:
            if not p['q']: continue
            q = p['q'] if p['n'] in C.get('벽', []) or door else snug(p['q'], C)
            c = inside(q, gx, gz)
            if door: c &= (gx < a) | (gx > b)
            if p['n'] in C.get('벽', []) or door: wall |= c
            else: things |= c; small.append(c)
    # outside: whatever a body more than `새는 틈` wide can reach from the far edge. A narrower gap between two walls is a crack, and it is shut
    k = C.get('새는 틈', 1.5) / 2 * F; hall = wall.copy()
    for r, a, b in doors:                     # a doorway leads from floor to floor, never out
        for p in r:
            if p['q']: hall |= inside(p['q'], gx, gz)
    out = flood(~grow(hall, k), [(0, 0)]); out = grow(out, k) & ~hall
    c2 = lambda a: a.reshape(gh * 2, F // 2, gw * 2, F // 2).mean((1, 3)); full = c2(wall | things); outc = c2(out)
    shut = (full >= C.get('막는 몫', 0.4)) | (outc > 0.5)
    for c in small:                           # a thing too slight to fill any cell shuts the one it fills most
        f = c2(c)
        if f.any() and not (shut & (f > 0)).any(): shut[np.unravel_index(f.argmax(), f.shape)] = True
    outside = (outc > 0.5) & (full < 0.4)
    s = C['서는 자리']; at = lambda x, z: (int((oz + z - gz0) * 2), int((ox + x - gx0) * 2)); op = np.pad(~shut, 1)
    # a cell the game's own way-finding can use has its four neighbours open too (cellBD). What lies further than one step from those is a niche one walks into and is not led out of: shut
    nav = op & np.roll(op, 1, 0) & np.roll(op, -1, 0) & np.roll(op, 1, 1) & np.roll(op, -1, 1); j, i = at(*s); nav = flood(nav, [(j + 1, i + 1)])
    seen = nav | np.roll(nav, 1, 0) | np.roll(nav, -1, 0) | np.roll(nav, 1, 1) | np.roll(nav, -1, 1); seen = (seen & op)[1:-1, 1:-1]; lost = ~shut & ~seen; shut |= lost
    print(f'걷는 땅 {seen.sum() / 4:.0f} m2, 닿지 않아 막은 자리 {lost.sum() / 4:.1f} m2, 그림 {len(PICS)}장 {len(pages)}쪽 {size / 1e6:.1f} MB, 놓은 것 {len(PLACE)}개, 화로 {done}/{len(fires)}')
    if seen[0].any() or seen[-1].any() or seen[:, 0].any() or seen[:, -1].any(): sys.exit('바닥이 바깥으로 샙니다')
    # ---- the region, the blocks
    w = load(os.path.join(W, 'world.json')); zn = dict(C['구역']); clash = [z for z in w['zones'] if z['n'] == zn['n'] and z.get('dg') != ID]
    if clash: sys.exit('이미 있는 이름입니다: ' + zn['n'])
    zn['dg'] = ID; zn.setdefault('k', 4); zn.setdefault('t', 0); zn.setdefault('light', D.get('구역 light')); zi = next((i for i, z in enumerate(w['zones']) if z.get('dg') == ID), None)
    if zi is None: w['zones'].append(zn); zi = len(w['zones']) - 1
    else: w['zones'][zi] = zn
    if zi + 1 > 255: sys.exit('구역이 255개를 넘습니다')
    if any(PLACE) and len(PR) > 32767: sys.exit('물건 종류가 너무 많습니다')
    bs = {(bi, bj) for bi in range(gx0 // B, (gx0 + gw - 1) // B + 1) for bj in range(gz0 // B, (gz0 + gh - 1) // B + 1)}
    # the block's own ground picture: only the small map is made from it here (4 points a metre), so it is black but where the floor is whole
    fw, fh = floor.size; gp = Image.new('RGB', (fw, fh)); fa = np.array(floor); gp = Image.fromarray(np.where(fa[..., 3:] > 250, fa[..., :3], 0).astype(np.uint8)); sm = gp.resize((round(fw / K * 4), round(fh / K / SP * 2)), Image.BOX)
    for bi, bj in sorted(bs):
        k2 = f'{bi}_{bj}'; own = w['blocks'].get(k2)
        if own and (len(own) < 3 or own[2] != ID): sys.exit('이미 쓰는 블록입니다: ' + k2)
        d = np.zeros((N, N, 3), np.uint8); d[..., 0] = OUT; d[..., 2] = 15; X0, Z0 = (gx0 - bi * B) * 2, (gz0 - bj * B) * 2
        a0, a1, b0, b1 = max(0, Z0), min(N, Z0 + gh * 2), max(0, X0), min(N, X0 + gw * 2); s_ = (slice(a0 - Z0, a1 - Z0), slice(b0 - X0, b1 - X0)); v = d[a0:a1, b0:b1]
        v[..., 0] = np.where(seen[s_], 0, np.where(outside[s_], OUT, SHUT)); inn = seen[s_] | (shut[s_] & ~outside[s_]); v[..., 1] = np.where(inn, zi + 1, 0); v[..., 2] = np.where(inn, C.get('바닥 종류', 16), 15)
        Image.fromarray(d).save(os.path.join(W, f'd_{k2}.png'), optimize=True)
        g = Image.new('RGB', (1024, 512)); g.paste(sm, (round((ox - bi * B) * 4 + fX / K * 4), round((oz - bj * B) * 2 + fY / K / SP * 2))); g.save(os.path.join(W, f'g_{k2}.webp'), 'WEBP', quality=80, method=6)
        o = [(idx[n], round((ox + x - bi * B) * 16), round((oz + z - bj * B) * 16)) for n, x, z in PLACE if math.floor((ox + x) / B) == bi and math.floor((oz + z) / B) == bj]
        np.array(o, '<i2').reshape(-1).tofile(os.path.join(W, f'o_{k2}.bin')); w['blocks'][k2] = [len(o), [], ID]
    if gore and 'gore' not in w: w['gore'] = 1
    save(os.path.join(W, 'world.json'), w); save(os.path.join(W, 'props.json'), J)
    print('블록', sorted(bs), '구역 번호', zi + 1, '서는 자리', [ox + s[0], oz + s[1]], '문', [[round(ox + (a + b) / 2, 1), round(oz + float(np.mean([v[1] for p in r if p['q'] for v in p['q']])), 1)] for r, a, b in doors])
    if look:
        S = 2; cv = Image.new('RGBA', (fw // 1, fh // 1), (0, 0, 0, 255)); order = [q for q in PLACE if PR[q[0]].get('flat')] + sorted((q for q in PLACE if not PR[q[0]].get('flat')), key=lambda q: q[2]); P2 = dict(PICS); al = []
        for n, x, z in order:
            if '_f0' in n: continue
            e = PR[n]; X, Y = round(x * K + e['s'][5]) - fX, round(z * K * SP + e['s'][6]) - fY
            for q in (e.get('st') or [[0, e['s'][3], 0]]): al.append((-1e9 + z if e.get('flat') else z + q[2], X + q[0], Y, P2[n][:, q[0]:q[1]]))
        for z, X, Y, a in sorted(al, key=lambda q: q[0]): t = Image.new('RGBA', cv.size); t.paste(Image.fromarray(a), (X, Y)); cv.alpha_composite(t)
        cv.convert('RGB').save(look); r = np.array(cv.convert('RGB')).astype(float); yy, xx = np.mgrid[0:fh, 0:fw]; cx = ((ox + (xx + fX) / K - gx0) * 2).astype(int).clip(0, gw * 2 - 1); cz = ((oz + (yy + fY) / K / SP - gz0) * 2).astype(int).clip(0, gh * 2 - 1)
        r[..., 0] += np.where(shut[cz, cx] & ~outside[cz, cx], 70, 0); r[..., 1] += np.where(seen[cz, cx], 35, 0); Image.fromarray(r.clip(0, 255).astype(np.uint8)).save(look[:-4] + '_칸.png')


def snug(q, C):                              # the shape told of a thing is the box round it, a little larger than the thing: drawn in all round
    mx, mz = sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q); o = []
    if max(math.hypot(mx - x, mz - z) for x, z in q) < 0.5: return q
    for x, z in q: t = min(0.5, C.get('물건 줄이기', 0.25) / max(0.01, math.hypot(mx - x, mz - z))); o.append([x + (mx - x) * t, z + (mz - z) * t])
    return o


def hull(P):
    P = sorted(set(map(tuple, P))); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); r = []
    for S in (P, P[::-1]):
        h = []
        for p in S:
            while len(h) > 1 and cr(h[-2], h[-1], p) <= 0: h.pop()
            h.append(p)
        r += h[:-1]
    return r


main()

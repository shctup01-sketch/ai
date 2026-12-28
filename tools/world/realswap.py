# python3 tools/world/realswap.py <forge dir> '<regex>' [write]
# Swaps already-placed props for fresh renders IN PLACE: the props keep their names and indices (blocks' o_ files point at them),
# only their pictures, shadows and footprints change. <forge dir> holds run.js output (meta.json + <name>_s.png shadows, and the
# body <name>.png, which may be replaced by forgereal.py's path-traced render of the same box).
# Atlas pages: every page (below the appended zz_ pages) that held a swapped prop is rebuilt from its other sprites plus the new ones,
# packed by the same climate groups as pack.py so an area still loads only its own pages. Extra pages are inserted before the zz_
# pages (those shift up); pages left over become 4x4 blanks. Collision: in every block the cells the old footprints blocked are
# updated: cells only the old footprint covered open (unless another prop covers them), cells only the new one covers close.
import sys, json, os, re, glob
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src, rx = sys.argv[1], re.compile(sys.argv[2]); WRITE = len(sys.argv) > 3 and sys.argv[3] == 'write'; dst = 'rpg/world'
J = json.load(open(dst + '/props.json')); M = json.load(open(src + '/meta.json')); P = J['props']; NAMES = list(P)
p0 = J.get('mkp0', J['pages'])
GROUPS = [('dungeon', r'^(wall_(crypt|dungeon|tower|icew|sandw)|bars_|stairs_|pillar|chest|treasure|stalagmite|sarcoph|.*_cave_)'),
 ('ash', r'(_ash|_grey_|^tomb|^mausoleum|^coffin|^ironfence|^dead_\d|_orc|^totem|^barricade)'),
 ('mist', r'(_mist|willow|swamp|^reed|^lily|crystal|turtle|lighthouse|misttower|stilthut|house_lake|boat|shipwreck|_moss|^pier)'),
 ('sand', r'(_red|_sand|_dry|cactus|palm|mesa|obelisk|_salt|_ice|_snow|_frost|snowdrift|giantbones|royal|castles)'),
 ('dark', r'(_dark|blood|burnt|thorns|cocoon|^web|spidernest|_volc|_lava|_obsid|basalt|vent|eggs|dragonbones|witch|cauldron|cage|citadel|keep_black|shroom_glow|_ash_)'),
 ('temp', r'.')]
def group(n):
    for g, r in GROUPS:
        if re.search(r, n): return g
R = sorted(n for n in M if rx.search(n) and n in P and not n.startswith('zz_') and os.path.exists(f'{src}/{n}.png'))
if not R: raise SystemExit('nothing to swap')
print('swapping', len(R), 'props:', ' '.join(R[:12]), '...' if len(R) > 12 else '')
RS = set(R)
touched = sorted({P[n]['s'][0] for n in R} | {P[n]['sh'][0] for n in R if 'sh' in P[n]})
if any(t >= p0 for t in touched): raise SystemExit('a swapped prop lives on the appended zz_ pages')
# ---- sprites to pack: survivors cut from the touched pages, plus the new renders ----
pages = {t: Image.open(f'{dst}/p{t}.webp').convert('RGBA') for t in touched}
items = []   # (group, key, image)  key = (name, 'b'|'s')
for n, v in P.items():
    if n in RS: continue
    for kind, sl in (('b', v['s']), ('s', v.get('sh'))):
        if sl and sl[0] in pages: items.append((group(n), (n, kind), pages[sl[0]].crop((sl[1], sl[2], sl[1] + sl[3], sl[2] + sl[4]))))
NEW = {}
for n in R:
    m = M[n]; im = Image.open(f'{src}/{n}.png').convert('RGBA'); im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
    a = np.array(im)[:, :, 3]; ys, xs = np.where(a > 8); x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; im = im.crop((x0, y0, x1, y1))
    NEW[n] = dict(ox=m['x0'] + x0, oy=m['y0'] + y0); items.append((group(n), (n, 'b'), im))
    sp = f'{src}/{n}_s.png'
    if 's' in m and os.path.exists(sp):   # same soft-shadow bake as mkpack.py / pack.py
        s = Image.open(sp).convert('RGBA').split()[3].filter(ImageFilter.GaussianBlur(1.2)); s = s.resize((max(1, s.width // 2), max(1, s.height // 2)), Image.LANCZOS)
        sa = np.array(s); ys, xs = np.where(sa > 6)
        if len(xs):
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; s = s.crop((x0, y0, x1, y1))
            sa = np.array(s, np.float32) / 255; t = np.clip((sa - 0.08) / 0.5, 0, 1); hard = t * t * (3 - 2 * t) * 112.0
            si = Image.new('RGBA', s.size, (8, 10, 6, 0)); si.putalpha(Image.fromarray(hard.astype(np.uint8))); items.append((group(n), (n, 's'), si))
            NEW[n]['sox'] = m['s'][0] + x0 * 2; NEW[n]['soy'] = m['s'][1] + y0 * 2
# ---- pack, group by group ----
PW, HL = 2048, 640; out = []; pos = {}
for g in [g for g, _ in GROUPS]:
    rects = sorted([(im.height, im.width, key, im) for gg, key, im in items if gg == g], key=lambda r: (-r[0], -r[1]))
    if not rects: continue
    cur = None
    for h, w, key, img in rects:
        if cur is None: cur = dict(im=Image.new('RGBA', (PW, max(HL, h + 2)), (0, 0, 0, 0)), x=0, y=0, rh=0, lim=max(HL, h + 2)); out.append(cur)
        if cur['x'] + w + 2 > PW: cur['x'] = 0; cur['y'] += cur['rh'] + 2; cur['rh'] = 0
        if cur['y'] + h + 2 > cur['lim']: cur = dict(im=Image.new('RGBA', (PW, max(HL, h + 2)), (0, 0, 0, 0)), x=0, y=0, rh=0, lim=max(HL, h + 2)); out.append(cur)
        cur['im'].paste(img, (cur['x'] + 1, cur['y'] + 1)); pos[key] = (len(out) - 1, cur['x'] + 1, cur['y'] + 1, w, h); cur['x'] += w + 2; cur['rh'] = max(cur['rh'], h)
# page numbers: the touched ones first, then new ones inserted at p0 (the zz_ pages shift up)
extra = max(0, len(out) - len(touched)); nums = touched[:len(out)] + list(range(p0, p0 + extra)); spare = touched[len(out):]
print('pages: touched', len(touched), '-> rebuilt', len(out), '(inserted', extra, ', blanked', len(spare), ')')
NEWJ = json.loads(json.dumps(J)); NP = NEWJ['props']
if extra:
    for v in NP.values():
        for k in ('s', 'sh'):
            if k in v and v[k][0] >= p0: v[k][0] += extra
    NEWJ['ph'] = NEWJ['ph'][:p0] + [0] * extra + NEWJ['ph'][p0:]; NEWJ['mkp0'] = p0 + extra; NEWJ['pages'] += extra
for (n, kind), (pi, x, y, w, h) in pos.items():
    pn = nums[pi]; v = NP[n]
    if n in RS:
        e = NEW[n]
        if kind == 'b': v['s'] = [pn, x, y, w, h, round(e['ox'], 1), round(e['oy'], 1)]
        else: v['sh'] = [pn, x, y, w, h, round(e['sox'], 1), round(e['soy'], 1)]
    else:
        k = 's' if kind == 'b' else 'sh'; v[k] = [pn, x, y, w, h] + v[k][5:]
for n in R:   # footprint, height and glow from the new build
    m, v = M[n], NP[n]; v['t'] = m['top']
    for k in ('rad', 'poly', 'glow', 'flat'):
        if k in m: v[k] = m[k]
        else: v.pop(k, None)
    if (n, 's') not in pos: v.pop('sh', None)
if list(NP) != NAMES: raise SystemExit('prop order changed')
# ---- collision: re-derive the swapped props' cells in every block that places them ----
W = json.load(open(dst + '/world.json')); IDX = {n: i for i, n in enumerate(NAMES)}; RI = np.array([IDX[n] for n in R])
def mask(v, ox, oz):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im)
    if v.get('poly'): d.polygon([(ox + x * 2, oz + z * 2) for x, z in v['poly']], fill=255)
    elif v.get('rad'): r = v['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
KEEP = re.compile(os.environ['KEEPRX']) if os.environ.get('KEEPRX') else None   # props whose old blocked cells stay blocked
blk = {}; cells = [0, 0]
for k in W['blocks']:
    f = f'{dst}/o_{k}.bin'
    if not os.path.exists(f): continue
    o = np.fromfile(f, dtype=np.int16).reshape(-1, 3); hit = np.isin(o[:, 0], RI)
    if not hit.any(): continue
    a = np.array(Image.open(f'{dst}/d_{k}.png').convert('RGB')); bl = (a[..., 0] & 1) == 1
    old = np.zeros_like(bl); new = np.zeros_like(bl); oth = np.zeros_like(bl)
    for p, x, z in o:
        n = NAMES[p]; v = P[n]
        if n in RS and KEEP and KEEP.search(n): new |= mask(NP[n], x / 8, z / 8); oth |= mask(v, x / 8, z / 8)   # wall-forming rocks: never open what they blocked, only add
        elif n in RS: old |= mask(v, x / 8, z / 8); new |= mask(NP[n], x / 8, z / 8)
        elif v.get('poly') or v.get('rad'): oth |= mask(v, x / 8, z / 8)
    nb = (bl & ~(old & ~new & ~oth)) | (new & ~old)   # cells both footprints cover keep their state (later fix passes opened some)
    cells[0] += int((bl & ~nb).sum()); cells[1] += int((nb & ~bl).sum())
    a[..., 0] = (a[..., 0] & 0xFE) | nb.astype(np.uint8); blk[k] = a
print('blocks', len(blk), 'cells freed', cells[0], 'newly blocked', cells[1])
if not WRITE: print('dry run (add "write")'); raise SystemExit
# ---- write: shift zz_ pages, write rebuilt and blank pages, props.json, d_ files ----
if extra:
    for i in range(J['pages'] - 1, p0 - 1, -1): os.replace(f'{dst}/p{i}.webp', f'{dst}/p{i + extra}.webp')
tot = 0
for pi, pg in enumerate(out):
    im = pg['im'].crop((0, 0, PW, min(pg['lim'], pg['y'] + pg['rh'] + 2))); f = f'{dst}/p{nums[pi]}.webp'; im.save(f, 'WEBP', quality=88, alpha_quality=92, method=6); NEWJ['ph'][nums[pi]] = im.height; tot += os.path.getsize(f)
for t in spare: Image.new('RGBA', (4, 4), (0, 0, 0, 0)).save(f'{dst}/p{t}.webp', 'WEBP'); NEWJ['ph'][t] = 4
json.dump(NEWJ, open(dst + '/props.json', 'w'), separators=(',', ':'))
for k, a in blk.items(): Image.fromarray(a).save(f'{dst}/d_{k}.png', optimize=True)
print('written: pages', round(tot / 1e6, 2), 'MB')

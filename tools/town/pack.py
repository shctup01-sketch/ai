# python3 pack.py <expout dir>: raw 2x renders + normal passes + meta.json + grid.png -> <repo>/rpg/town/: ground tiles, sprite atlases, town.json, grid.png, minimap
import json, os, sys, math, numpy as np
from PIL import Image, ImageEnhance, ImageFilter
SRC = os.path.join(sys.argv[1] if len(sys.argv) > 1 else 'expout', ''); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'town', ''); os.makedirs(OUT, exist_ok=True)
M = json.load(open(SRC + 'meta.json')); TQ = M['TQ']; SW = M['SW']; TILE = M['TILE']
SAT, CON, OL = 0.85, 1.08, 0.62
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47

def grade(rgb): return ImageEnhance.Contrast(ImageEnhance.Color(rgb).enhance(SAT)).enhance(CON)

REAL = bool(os.environ.get('REAL'))   # realistic re-render (realrender.py): already at texture scale; no outline, palette or dither, soft alpha
HEAL = []
def post_real(name, pal=None):
    im = Image.open(SRC + name + '.png').convert('RGBA'); a = np.asarray(im).astype(np.float32)
    al = a[..., 3:4] / 255; a[..., 3] = np.where(a[..., 3] < 8, 0, a[..., 3])
    rgb = Image.fromarray(np.clip(a[..., :3], 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1, percent=25, threshold=2))
    A = a[..., 3]
    if name.startswith('t_'):
        # the ground is opaque; outside the town the render leaves a faint noisy veil (alpha ~0.2-0.8) that the old pipeline never had.
        # keep only solid ground (opened to drop speckles), plus its 1px antialiased rim
        from scipy import ndimage as ndi
        solid = ndi.binary_opening(A >= 250, np.ones((5, 5), bool)); rim = ndi.binary_dilation(solid, np.ones((3, 3), bool))
        A = np.where(solid, 255, np.where(rim, A, 0))
        # ground sealed under a closed footprint (a well, a house) got no light: realrender refilled it from the nearest ground, but that nearest
        # ground is the dark contact rim, so a prop smaller than its old footprint (the wells) still stood in a black hole. Refill from ground a
        # little further out, only lightly darkened: a soft contact shade
        rgbA = np.asarray(rgb).astype(np.float32); blk = (rgbA.max(-1) < 18) & (A > 0)
        if blk.any() and not blk.all():
            import groundheal   # real ground from close by instead of a blurred dark fill (that read as a rubbed-out smudge)
            rgb = Image.fromarray(np.clip(groundheal.heal(rgbA, A > 0, blk, HEAL), 0, 255).astype(np.uint8))
    if name.endswith('_walls') and os.path.exists(SRC + name[:-6] + '_roof.png'):
        # the walls pass sees the roof's own parts (chimney, gable boards) as unlit black stand-ins; the roof sprite covers them, but the game
        # repaints a wall run over the roof when someone walks past it, so they must not be there at all
        R = np.asarray(Image.open(SRC + name[:-6] + '_roof.png').convert('RGBA'))[..., 3]
        A = np.where((R > 128) & (a[..., :3].max(-1) < 14), 0, A)
    return Image.fromarray(np.dstack([np.asarray(rgb), A.astype(np.uint8)]), 'RGBA')
def post(name, pal=None):
    """grade, outline from the normal pass, box-downsample 2x (premultiplied), dither, quantize; alpha made binary"""
    im = Image.open(SRC + name + '.png').convert('RGBA'); w, h = im.width // 2, im.height // 2
    a0 = np.asarray(im).astype(np.float32); al = a0[..., 3:4] / 255
    rgb = grade(Image.fromarray(a0[..., :3].astype(np.uint8)))
    pm = np.concatenate([np.asarray(rgb).astype(np.float32) * al, al * 255], 2)
    try:
        n = np.asarray(Image.open(SRC + name + '_n.png').convert('RGBA')).astype(np.float32) / 255
        nn = n[..., :3] * n[..., 3:4]
        dx = np.abs(np.diff(nn, axis=1, append=nn[:, -1:])).sum(2); dy = np.abs(np.diff(nn, axis=0, append=nn[-1:])).sum(2)
        e = ((dx + dy) > 0.45).astype(np.uint8) * 255; E = np.asarray(Image.fromarray(e).resize((w, h), Image.BOX)) > 40
    except FileNotFoundError: E = None
    # premultiplied box downsample
    small = np.stack([np.asarray(Image.fromarray(pm[..., c]).resize((w, h), Image.BOX)) for c in range(4)], 2)
    A = small[..., 3:4]; col = np.where(A > 1, small[..., :3] / np.maximum(A, 1e-3) * 255, 0)
    if E is not None: col = np.where(E[..., None], col * np.array([OL, OL * 0.92, OL * 0.82]), col)
    col = col + np.tile(B4, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * 4
    rgbi = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1, percent=40, threshold=1))
    q = rgbi.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB') if pal is not None else rgbi
    alpha = (A[..., 0] > 127).astype(np.uint8) * 255
    out = Image.fromarray(np.dstack([np.asarray(q), alpha]), 'RGBA')
    return out

# ---- palette from a sample of tiles and sprites ----
names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith('.png') and not f.endswith('_n.png') and f != 'grid.png')
tiles = [n for n in names if n.startswith('t_')]; sprites = [n for n in names if not n.startswith('t_')]
print('tiles', len(tiles), 'sprites', len(sprites))
samp = []
for n in ([] if REAL else tiles[::3] + sprites[::25]):
    im = post(n); a = np.asarray(im); m = a[..., 3] > 0
    if m.sum(): samp.append(a[m][::7, :3])
S = np.concatenate(samp) if samp else np.zeros((1, 3), np.uint8); side = int(math.sqrt(len(S))) + 1; S = np.vstack([S, np.zeros((side * side - len(S), 3), np.uint8) + S[0]])
PAL = None if REAL else Image.fromarray(S.reshape(side, side, 3)).quantize(colors=128, method=Image.Quantize.MEDIANCUT)
if REAL: post = post_real
print('palette ok')

# ---- tiles ----
tl = []
for n in tiles:
    im = post(n, PAL)
    if not im.getbbox(): continue
    _, tx, ty = n.split('_'); tl.append([int(tx), int(ty)])
    im.save(OUT + f't_{tx}_{ty}.webp', quality=88 if REAL else 92, method=6)
print('tiles saved', len(tl))
if HEAL: print('ground holes', sum(h[0] for h in HEAL), 'healed', sum(h[1] for h in HEAL), 'soft-filled', sum(h[2] for h in HEAL))
if os.environ.get('TILES_ONLY'): raise SystemExit   # re-save the ground tiles only (the atlas and town.json stay as they are)

# ---- sprites: crop, pack ----
spr = {}  # name -> dict
jobs = {}
for u in M['units']: jobs[u['id']] = (u['x'], u['y'], u['w'], u['h'])
for b in M['blds']:
    for L in ['walls', 'roof', 'int', 'doorC', 'doorO']: jobs[f"{b['id']}_{L}"] = (b['x'], b['y'], b['w'], b['h'])
for n in sprites:
    if n not in jobs: continue
    im = post(n, PAL); bb = im.getbbox()
    if not bb: continue
    x, y, w, h = jobs[n]; sc = im.width / w  # atlas px per world px
    c = im.crop(bb); spr[n] = dict(img=c, x=x + bb[0] / sc, y=y + bb[1] / sc, sc=sc, ox=bb[0])
for n in [k for k in spr if spr[k]['img'].width > 2000]:
    s = spr.pop(n); im = s['img']; parts = (im.width + 1999) // 2000
    for i in range(parts):
        a, b = i * im.width // parts, (i + 1) * im.width // parts
        spr[f'{n}#{i}'] = dict(img=im.crop((a, 0, b, im.height)), x=s['x'] + a / s['sc'], y=s['y'], sc=s['sc'], ox=s['ox'] + a)
print('sprites', len(spr))
# pages are small and hold one patch of town each, so a view decodes only the pages of the sprites near it (phones run out of
# image memory when a page also carries far-off sprites); a sprite bigger than a page gets a page of its own size
CW, CH, PW = int(os.environ.get('TCW', 640)), int(os.environ.get('TCH', 400)), int(os.environ.get('TPW', 1024))
cell = lambda k: (int((spr[k]['y'] + spr[k]['img'].height / spr[k]['sc']) // CH), int(spr[k]['x'] // CW))
order = sorted(spr, key=lambda k: (cell(k), -spr[k]['img'].height)); pages = []; cur = None
def newpage(w=PW, h=PW):
    global cur; cur = dict(img=Image.new('RGBA', (w, h)), x=0, y=0, sh=0, c=None, i=len(pages)); pages.append(cur)   # i: the page's own number (the last page made is not always the one being filled: an oversize sprite gets a page of its own in between)
for k in order:
    s = spr[k]; iw, ih = s['img'].size; c = cell(k)
    if iw > PW or ih > PW:
        keep = cur; newpage(iw, ih); s['p'] = len(pages) - 1; s['ax'] = s['ay'] = 0; cur['img'].paste(s['img'], (0, 0)); cur['x'] = cur['y'] = 10 ** 6; cur = keep; continue
    if cur is None or (cur['c'] is not None and cur['c'] != c and cur['y'] + cur['sh'] > PW * 0.55): newpage()   # a new patch starts a new page unless this one is still mostly empty
    if cur['x'] + iw > PW: cur['x'] = 0; cur['y'] += cur['sh'] + 2; cur['sh'] = 0
    if cur['y'] + ih > PW: newpage()
    cur['c'] = c; s['p'] = cur['i']; s['ax'], s['ay'] = cur['x'], cur['y']; cur['img'].paste(s['img'], (cur['x'], cur['y'])); cur['x'] += iw + 2; cur['sh'] = max(cur['sh'], ih)
for i, p in enumerate(pages):
    bb = p['img'].getbbox(); im = p['img'].crop((0, 0, p['img'].width, bb[3] if bb else 4)) if p['x'] < 10 ** 6 else p['img']   # trim the empty bottom of a page
    im.save(OUT + f'a{i}.webp', quality=88, alpha_quality=95, method=6) if REAL else im.save(OUT + f'a{i}.webp', lossless=True, method=6)
idx = {k: i for i, k in enumerate(order)}
SPR = [[spr[k]['p'], spr[k]['ax'], spr[k]['ay'], spr[k]['img'].width, spr[k]['img'].height, round(spr[k]['x'], 2), round(spr[k]['y'], 2), round(spr[k]['sc'], 5)] for k in order]

def runs(name, jx, strips):
    """strip keys (one per SW world px from the job's x) -> merged runs in the cropped sprite's px: [sx0, sx1, key]"""
    s = spr[name]; sc = s['sc']; out = []
    for k, key in enumerate(strips):
        a = round((jx + k * SW - s['x']) * sc); b = round((jx + (k + 1) * SW - s['x']) * sc); a = max(0, a); b = min(s['img'].width, b)
        if b <= a: continue
        if out and abs(out[-1][2] - key) < 0.02 and out[-1][1] == a: out[-1][1] = b
        else: out.append([a, b, key])
    return out

units = []
for u in M['units']:
    for n in [u['id']] if u['id'] in spr else [k for k in spr if k.startswith(u['id'] + '#')]:
        units.append(dict(s=idx[n], k=u['kind'][0], r=runs(n, u['x'], u['strips'])))
blds = []
for b in M['blds']:
    e = dict(tag=b['tag'], inside=b['inside'], door=b['door'], back=b['back'])
    for L in ['walls', 'roof']:
        n = f"{b['id']}_{L}"
        if n in spr: e[L] = dict(s=idx[n], r=runs(n, b['x'], b['strips']))
    for L in ['int', 'doorC', 'doorO']:
        n = f"{b['id']}_{L}"
        # a door on the far side of the house (facing away from the camera) shows only its unlit back: an opaque black slab drawn over the roof
        if REAL and L != 'int' and b['door'] and b['door']['nz'] < 0: continue
        if n in spr: e[L] = idx[n]
    blds.append(e)

# ---- spawn points (town metres -> engine) ----
cY, sY, WS = math.cos(M['YAW']), math.sin(M['YAW']), M['WS']
E = lambda x, z: [round((x * cY - z * sY) * WS, 2), round((x * sY + z * cY) * WS, 2)]
NPC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'npcs.json')))  # NPC spots (town metres), shared with npcs.js
# 해안 모래밭: the shoreline function from zones.js (SHORE), points at d metres inland, in SPAWN_MIX 'coast' order
SHORE = lambda z: -106 + 3.5 * math.sin(z * 0.045 + 1) + 2.2 * math.sin(z * 0.11 + 0.4) - 7 * math.exp(-(((z + 28) / 7) ** 2)) + 4 * math.exp(-(((z - 34) / 11) ** 2))
CO = lambda z, d: E(SHORE(z) + d, z)
COAST = [CO(-44, 4), CO(-36, 9), CO(-22, 3), CO(50, 8), CO(21, 3), CO(-14, 6), CO(26, 7), CO(15, 10), CO(57, 6), CO(42, 3), CO(-30, 12), CO(8, 4), CO(46, 11), CO(31, 14)]
spawn = dict(hero=E(-3, 7), guard=E(*NPC['guard']), merchant=E(*NPC['merchant']),
             instructor=E(*NPC['instructor']), hunter=E(*NPC['hunter']), npc={k: E(*v) for k, v in NPC.items() if k not in ('guard', 'merchant', 'instructor', 'hunter')},
             scare=[E(x, z) for z in (56.3, 60.7) for x in (-21, -17.5, -14, -10.5)],
             young=[E(-20, 76), E(-8, 78.5), E(8, 75.5), E(20, 79), E(-14, 85), E(3, 86.5), E(15, 88), E(-25, 89), E(26, 85.5)],
             grey=[E(-15, 94), E(6, 96), E(18, 94.5), E(-12, 104), E(10, 106), E(22, 100), E(-17, 111), E(4, 113)],
             boss=E(25.5, 99.5),
             coast=COAST,
             # 언덕 목초지: flocks of sheep in threes, foxes by the walls and the copse, the old rams up by the tors (SPAWN_MIX 'hills' order)
             hills=[E(82, -22), E(85, -18.5), E(86.5, -24), E(79, 4), E(114, -27), E(88, 18), E(91.5, 22), E(93, 16.5), E(110, 47), E(111, 5), E(114.5, 9), E(117, 25), E(74, -33), E(72, 30)],
             # 풍차 들판: scarecrow golems out in the fields round the mill, crows over the grain, the grain-thief goblins round their camp at the old mill (SPAWN_MIX 'mill' order)
             mill=[E(-30, -76), E(-5, -97), E(-44, -84), E(-36, -97), E(12, -78), E(-22, -107), E(-12, -110), E(4, -104), E(6, -92), E(-46, -104),
                   E(31, -96), E(39, -102), E(27, -100.5), E(40, -94), E(24, -110), E(42, -109)],
             wolves=[E(-40, 119), E(38, 120), E(-48, 113), E(46, 115), E(-22, 117), E(-6, 119.5), E(12, 118), E(26, 117)])
# the jetty deck is flat ground paint: the live surf (index.html drawSea) is kept off it. Same numbers as the jetty in zones.js (LZ, x0, x1, Wd), a little wider for the piles
LZ = 1.5; LX = SHORE(LZ); JX0, JX1, JW = LX + 4.5, LX - 15, 2.4 + 0.5
NOSURF = [[E(JX0 + 0.6, LZ - JW / 2), E(JX1 - 0.5, LZ - JW / 2), E(JX1 - 0.5, LZ + JW / 2), E(JX0 + 0.6, LZ + JW / 2)]]
# ---- grid -> 1 bit, minimap ----
g = Image.open(SRC + 'grid.png').getchannel('A').point(lambda v: 255 if v > 100 else 0).convert('L'); g.save(OUT + 'grid.png', optimize=True)
W, H = M['W'], M['H']; mk = 0.25; mm = Image.new('RGBA', (round(W * mk), round(H * mk)), (26, 36, 16, 255))
for tx, ty in tl:
    im = Image.open(OUT + f't_{tx}_{ty}.webp').convert('RGBA'); a, b, c, d = (round(q * TILE * mk) for q in (tx, ty, tx + 1, ty + 1)); mm.alpha_composite(im.resize((c - a, d - b), Image.BOX), (a, b))   # up to where the next one starts (a fixed size left a bare line between; minimap.py makes this map again without the renders)
for k in sorted(spr, key=lambda k: spr[k]['y'] + spr[k]['img'].height / spr[k]['sc']):
    if k.endswith(('_int', '_doorO')): continue
    s = spr[k]; im = s['img'].resize((max(1, round(s['img'].width / s['sc'] * mk)), max(1, round(s['img'].height / s['sc'] * mk))), Image.BOX)
    mm.alpha_composite(im, (round(s['x'] * mk), round(s['y'] * mk))) if round(s['x'] * mk) >= 0 and round(s['y'] * mk) >= 0 else None
mm.convert('RGB').save(OUT + 'minimap.webp', quality=85); mm.convert('RGB').save(SRC + 'town_minimap_prev.png')
out = dict(W=W, H=H, PPM=M['PPM'], PITCH=M['PITCH'], X0=M['X0'], TOP=M['TOP'], tiles=dict(T=TILE, list=tl), pages=len(pages), spr=SPR, units=units, blds=blds,
           grid=dict(Xmin=M['Xmin'], Zmin=M['Zmin'], CELLM=M['CELLM'], GW=M['GW'], GH=M['GH']), spawn=spawn, mk=mk, yaw=M['YAW'], ws=M['WS'], shore=M.get('shore', []), mills=M.get('mills', []), nosurf=NOSURF)
json.dump(out, open(OUT + 'town.json', 'w'), separators=(',', ':'))
# drop atlas pages and tiles left over from an earlier, larger pack
keep = {f'a{i}.webp' for i in range(len(pages))} | {f't_{tx}_{ty}.webp' for tx, ty in tl}
for f in os.listdir(OUT):
    if (f.startswith('t_') or (f.startswith('a') and f[1:2].isdigit())) and f.endswith('.webp') and f not in keep: os.remove(OUT + f); print('removed stale', f)
tot = sum(os.path.getsize(OUT + f) for f in os.listdir(OUT))
print('pages', len(pages), 'units', len(units), 'blds', len(blds), 'MB', round(tot / 1e6, 1))

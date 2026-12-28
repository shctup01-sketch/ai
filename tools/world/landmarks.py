# landmarks.py [write] : a few hand-picked landmarks per hunting ground (the zz_lm_* Meshy props, forge6_landmarks.js), placed sparsely:
# on the zone's own open ground (its own floor materials, never a road or water), well inside the zone, clear of everything that
# already stands there and of blocked ground, far from each other so a hunting ground stays open. Each one's outline is stamped into
# the collision (d_ R bit0). Deterministic (seeded by zone name). A rerun first takes out what an earlier run put down.
import json, os, sys, math, random, re
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
D = 'rpg/world'; WRITE = 'write' in sys.argv
PJ = json.load(open(D + '/props.json'))['props']; NAMES = list(PJ); IDX = {n: i for i, n in enumerate(NAMES)}; W = json.load(open(D + '/world.json')); ZN = [z['n'] for z in W['zones']]
GRASS, SOIL, SAND, ROCK, COBBLE, DARK, WATER, LAVA, SNOW, FARM, SWAMP, ICE, LITTER, SALT = 1, 0, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14
# zone -> floor materials it may stand on, [(landmark, how many)]; a 'ring' is three of them a few metres apart (a broken stone circle)
PLAN = {
  '바람결 초원': ((GRASS,), [('menhir', 'ring'), ('shrine', 1), ('wagon', 1)]),
  '언덕 목초지': ((GRASS,), [('cairn', 2), ('menhir', 1), ('shrine', 1)]),
  '풍차 들판': ((GRASS, FARM), [('wagon', 1), ('shrine', 1)]),
  '해안 모래밭': ((SAND, GRASS), [('wreck', 2), ('cairn', 1)]),
  '버섯 골짜기': ((GRASS, LITTER, DARK), [('bigstump', 2), ('idol', 1)]),
  '회색 숲': ((GRASS, LITTER, DARK), [('woodcamp', 2), ('bigstump', 1)]),
  '거미 숲': ((GRASS, LITTER, DARK), [('bigstump', 1)]),
  '갈대 늪지': ((GRASS, SWAMP), [('idol', 2)]),
  '강변 갈대숲': ((GRASS, SWAMP, LITTER), [('idol', 1)]),
  '산적 야영지': ((GRASS, SOIL), [('wagon', 1)]),
  # region 2 (Lv16-40): mines, ruins, ash lands, graves, orc plains, giant hills, misty marsh
  '버려진 광산': ((GRASS, ROCK, SOIL), [('minecart', 2), ('signpost', 1)]),
  '폐허 마을': ((GRASS,), [('ruinwall', 2), ('watchfire', 1)]),
  '독수리 절벽': ((SOIL, ROCK), [('charred', 1), ('beastskull', 1)]),
  '재의 평원': ((SOIL, GRASS), [('charred', 2), ('beastskull', 1)]),
  '잿빛 협곡': ((SOIL, ROCK), [('beastskull', 1), ('charred', 1)]),
  '망자의 묘지': ((GRASS, LITTER), [('mourner', 1), ('gibbet', 1)]),
  '버려진 수도원': ((GRASS, LITTER), [('mourner', 2)]),
  '유령 마을': ((GRASS, COBBLE), [('gibbet', 1), ('ruinwall', 1), ('mourner', 1)]),
  '거인의 언덕': ((SOIL, GRASS), [('giantsword', 2), ('beastskull', 1)]),
  '굶주린 들판': ((GRASS, LITTER), [('ballista', 1), ('signpost', 1), ('beastskull', 1)]),
  '약탈자 요새': ((SOIL, GRASS), [('watchfire', 1), ('ballista', 1)]),
  '은빛 갈대밭': ((GRASS,), [('sunkstatue', 1), ('signpost', 1)]),
  '늑대 기수 평원': ((GRASS,), [('orctotem', 2), ('ballista', 1)]),
  '버려진 등대': ((GRASS, SAND), [('wreck', 1), ('watchfire', 1)]),
  '수몰된 숲': ((SWAMP, GRASS), [('sunkstatue', 2)]),
  '오크 보급로': ((SOIL, GRASS), [('orctotem', 1), ('wagon', 1)]),
  '오크 전초기지': ((SOIL, GRASS), [('orctotem', 2)]),
  # region 3+ (Lv41-66): misty coast and lakes, swamps, crystal fields, snow, red desert, salt, volcano, cursed woods, blight
  '세이렌 해안': ((GRASS, SAND, ROCK), [('searock', 2), ('anchor', 1)]),
  '거북 섬': ((GRASS, SAND), [('anchor', 1), ('wreck', 1)]),
  '리자드맨 습지': ((GRASS, SWAMP), [('lizardtotem', 3)]),
  '안개 호수': ((GRASS, LITTER, SAND), [('mistlantern', 2), ('sunkstatue', 1)]),
  '늪지 유적': ((GRASS, SWAMP, ROCK), [('sunkstatue', 1), ('lizardtotem', 1), ('ruinwall', 1)]),
  '안개 계곡': ((GRASS, ROCK), [('mistlantern', 2), ('crystal', 1)]),
  '운무 고원': ((GRASS, ROCK), [('mistlantern', 1), ('menhir', 'ring')]),
  '수정 들판': ((SOIL, GRASS, ROCK), [('crystal', 3)]),
  '얼어붙은 산맥': ((SNOW, ROCK), [('frozenknight', 1), ('iceshrine', 1)]),
  '설인 계곡': ((SNOW, ROCK), [('iceshrine', 1), ('beastskull', 1)]),
  '서리 요새 폐허': ((SNOW,), [('frozenknight', 2), ('warbanner', 1)]),
  '북풍 고개': ((SNOW, ROCK), [('iceshrine', 1), ('signpost', 1)]),
  '빙설 숲': ((SNOW, ICE), [('iceshrine', 1), ('frozenknight', 1)]),
  '거인 묘지': ((SNOW,), [('giantsword', 2), ('frozenknight', 1)]),
  '고대 왕의 계곡': ((SAND, ROCK), [('obelisk', 3)]),
  '전갈 협곡': ((SAND, ROCK), [('sandribs', 1), ('obelisk', 1)]),
  '오아시스 외곽': ((GRASS, SOIL, SAND), [('obelisk', 1), ('wagon', 1)]),
  '붉은 사막': ((SAND,), [('sandribs', 2), ('obelisk', 1)]),
  '모래 폭풍 평원': ((SAND,), [('sandribs', 2), ('obelisk', 1)]),
  '소금 호수': ((SAND, SALT), [('saltpillar', 3)]),
  '화산 분화구': ((ROCK, SOIL), [('lavaspire', 2)]),
  '불타는 협곡': ((ROCK, SOIL), [('lavaspire', 2)]),
  '용암 강': ((ROCK, SOIL), [('lavaspire', 1), ('charred', 1)]),
  '비룡 둥지 외곽': ((ROCK, SOIL), [('dragonskull', 1), ('lavaspire', 1)]),
  '용암 동굴': ((ROCK, SOIL), [('lavaspire', 2)]),
  '잿더미 마을': ((SOIL, DARK), [('burnthouse', 2), ('charred', 1)]),
  '피의 숲': ((GRASS, ROCK), [('thornarch', 2), ('gibbet', 1)]),
  '검은 가시밭': ((GRASS, SOIL, LITTER), [('thornarch', 2)]),
  '저주받은 늪': ((GRASS, SWAMP), [('witchaltar', 1), ('thornarch', 1)]),
  '마녀의 숲': ((GRASS, LITTER), [('witchaltar', 2)]),
  '성채 외성벽': ((SOIL, ROCK), [('warbanner', 2)]),
  '용의 무덤': ((SOIL, ROCK), [('dragonskull', 2)]),
  '드라엔 성채 폐허': ((SOIL, ROCK), [('warbanner', 2), ('ruinwall', 1)]),
  '망각의 섬': ((SOIL, SAND), [('menhir', 'ring'), ('dragonskull', 1)]),
  # dungeon floors: any floor, 3 m off the walls, one every ~24 m
  '고블린 동굴 1층': ((), [('goblinfire', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '고블린 동굴 2층': ((), [('goblinfire', 2), ('bonepile', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '코볼트 심층 굴 1층': ((), [('oreheap', 2), ('minecart', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '코볼트 심층 굴 2층': ((), [('oreheap', 2), ('minecart', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '코볼트 심층 굴 3층': ((), [('oreheap', 2), ('crystal', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '망자의 지하 묘실 1층': ((), [('sarcophagus', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '망자의 지하 묘실 2층': ((), [('sarcophagus', 2), ('mourner', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '망자의 지하 묘실 3층': ((), [('sarcophagus', 3)], {'edge': 6, 'wall': 6, 'gap': 24}),
  **{'물안개 탑 %d층' % i: ((), [('arcane', 2)], {'edge': 6, 'wall': 6, 'gap': 24}) for i in range(1, 11)},
  '빙하 동굴 1층': ((), [('frozenknight', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '빙하 동굴 2층': ((), [('frozenknight', 1), ('iceshrine', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '용의 심장 동굴 1층': ((), [('dragonegg', 1), ('lavaspire', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '용의 심장 동굴 2층': ((), [('dragonegg', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '용의 심장 동굴 3층': ((), [('dragonegg', 2), ('bonepile', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '성채 지하 감옥 1층': ((), [('cage', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '성채 지하 감옥 2층': ((), [('cage', 2)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '성채 지하 감옥 3층': ((), [('cage', 2), ('bonepile', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '흑룡의 둥지 1층': ((), [('bonepile', 2), ('darkaltar', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
  '흑룡의 둥지 2층': ((), [('darkaltar', 1), ('dragonskull', 1), ('bonepile', 1)], {'edge': 6, 'wall': 6, 'gap': 24}),
}
def variants(b): return [n for n in NAMES if re.fullmatch('zz_lm_%s_\\d+' % b, n)]
def rad(n):
    p = PJ[n]
    if p.get('rad'): return p['rad']
    if p.get('poly'): Q = np.array(p['poly']); return float(np.sqrt((Q ** 2).sum(1)).max())
    return p['s'][3] / 39.6 * 0.3
# how far a prop reaches on screen: a giant mushroom or a tree is a thin stem under a wide cap, and nothing may stand under it
def vrad(n): return max(rad(n), PJ[n]['s'][3] / 39.6 * 0.45)
ONLY = {'wreck': (SAND,), 'sunkstatue': (SWAMP, GRASS), 'sandribs': (SAND,)}
LM = set(i for i, n in enumerate(NAMES) if n.startswith('zz_lm_'))
blocks = {}
def blk(k):
    if k not in blocks:
        f = '%s/d_%s.png' % (D, k); of = '%s/o_%s.bin' % (D, k)
        if not os.path.exists(f) or not os.path.exists(of): blocks[k] = None
        else: blocks[k] = dict(a=np.array(Image.open(f).convert('RGB')), o=np.fromfile(of, dtype='<i2').reshape(-1, 3), dirty=False)
    return blocks[k]
for k in W['blocks']: blk(k)
# take out an earlier run's landmarks (and their stamps: the outline cells they blocked are opened again)
def stamp(a, n, ox, oz, val):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); p = PJ[n]
    if p.get('poly'): d.polygon([(ox + x * 2, oz + z * 2) for x, z in p['poly']], fill=255)
    else: r = rad(n) * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    m = np.asarray(im) > 0; a[..., 0] = np.where(m, (a[..., 0] & 0xFE) | val, a[..., 0]); return int(m.sum())
removed = 0
for k, b in blocks.items():
    if not b: continue
    m = np.isin(b['o'][:, 0], list(LM))
    if m.any():
        for p, x, z in b['o'][m]: stamp(b['a'], NAMES[p], x / 8, z / 8, 0)
        b['o'] = b['o'][~m]; b['dirty'] = True; removed += int(m.sum())
# everything standing, for clearance
pts = []; rr = []; SW = []; SH = []
for k, b in blocks.items():
    if not b: continue
    bi, bj = map(int, k.split('_'))
    for p, x, z in b['o']:
        n = NAMES[p]
        if PJ[n]['c'] in ('deco', 'floor'): continue
        pts.append((bi * 256 + x / 16, bj * 256 + z / 16)); rr.append(vrad(n)); SW.append(PJ[n]['s'][3] / 39.6); SH.append(PJ[n]['s'][4] / 39.6)
T = cKDTree(np.array(pts)); RR = np.array(rr); SW = np.array(SW); SH = np.array(SH)
# a tall picture standing in front (nearer the camera, +z) is drawn over whatever is behind it: keep that strip clear so the landmark shows
def hidden(g, n):
    w = PJ[n]['s'][3] / 39.6
    for j in T.query_ball_point(g, 26):
        dx, dz = T.data[j][0] - g[0], T.data[j][1] - g[1]
        if SH[j] > 2.2 and 0 < dz and dz * SP < SH[j] * 0.8 and abs(dx) < (SW[j] + w) * 0.42: return True
    return False
SP = math.sin(0.5)
placed = []; out = []
for zname, spec in PLAN.items():
    mats, want = spec[:2]; O = spec[2] if len(spec) > 2 else {}   # O: dungeon floors are narrower (edge / wall clearance in cells, gap in m)
    if zname not in ZN: print('no zone', zname); continue
    zid = ZN.index(zname); rnd = random.Random(sum(map(ord, zname)) * 7 + 3)
    # candidate cells: the zone's own open ground, 14 m inside its edge, 7 m off roads / water / blocked ground
    cand = []
    for k, b in blocks.items():
        if not b: continue
        a = b['a']; Z = a[..., 1] == zid + 1
        if not Z.any(): continue
        bi, bj = map(int, k.split('_')); M = a[..., 2]; B = (a[..., 0] & 1) > 0
        ok = ndi.binary_erosion(Z, iterations=O.get('edge', 28), border_value=1) & (np.isin(M, mats) if mats else True) & ~ndi.binary_dilation(B | (M == WATER) | (M == SOIL) * (bool(mats) and SOIL not in mats) | (M == LAVA), iterations=O.get('wall', 14))
        ok[:14] = ok[-14:] = False; ok[:, :14] = ok[:, -14:] = False   # 7 m off the block's own edge, so its outline stamps whole in this block
        jj, ii = np.nonzero(ok[::8, ::8]); cand += [(bi * 256 + i * 4 + 0.25, bj * 256 + j * 4 + 0.25, int(M[j * 8, i * 8])) for i, j in zip(ii, jj)]
    if not cand: print(zname, 'no room'); continue
    rnd.shuffle(cand); mine = []
    USED = globals().setdefault('USED_', {})   # cycle shapes so two stumps in one field differ
    for base, cnt in want:
        vs = variants(base)
        if not vs: print('no props for', base); continue
        n_need = 1 if cnt == 'ring' else cnt
        for c in cand:
            if n_need <= 0: break
            x, z, cm = c
            if base in ONLY and cm not in ONLY[base]: continue   # a wrecked boat lies on the sand, not out in a meadow
            if any(math.hypot(x - a, z - b2) < O.get('gap', 45) for a, b2 in mine + placed): continue   # sparse: one landmark every ~45 m at most
            group = [(x, z)] if cnt != 'ring' else [(x + 3.4 * math.cos(t), z + 3.4 * math.sin(t)) for t in (0.3, 2.4, 4.3)]
            r0 = USED.get(base, rnd.randrange(len(vs))); USED[base] = r0 + len(group); names = [vs[(i + r0) % len(vs)] for i in range(len(group))]   # a ring uses each shape once
            if not all(not T.query_ball_point(g, rad(n) + 3.5) for g, n in zip(group, names)): continue
            # nothing big standing near either (the clear ring is measured against each neighbour's own size)
            if any((RR[j] + rad(n) + 2.5) > math.hypot(*(np.array(g) - T.data[j])) for g, n in zip(group, names) for j in T.query_ball_point(g, vrad(n) + 14)): continue
            if any(hidden(g, n) for g, n in zip(group, names)): continue
            for g, n in zip(group, names): out.append((n, g[0], g[1]))
            mine.append((x, z)); n_need -= 1
    placed += mine; print(zname, len(mine), 'spots')
print('removed', removed, 'placing', len(out))
for n, x, z in out: print('  ', n, round(x, 1), round(z, 1))
if WRITE:
    for n, x, z in out:
        k = '%d_%d' % (math.floor(x / 256), math.floor(z / 256)); b = blocks[k]; lx, lz = x - math.floor(x / 256) * 256, z - math.floor(z / 256) * 256
        b['o'] = np.vstack([b['o'], np.array([[IDX[n], round(lx * 16), round(lz * 16)]], np.int16)]); b['dirty'] = True
        stamp(b['a'], n, lx * 2, lz * 2, 1)   # outline as collision (a landmark near a block edge only stamps its own block: they are kept 14 m inside zones)
    for k, b in blocks.items():
        if b and b['dirty']: b['o'].astype('<i2').tofile('%s/o_%s.bin' % (D, k)); Image.fromarray(b['a']).save('%s/d_%s.png' % (D, k), optimize=True)

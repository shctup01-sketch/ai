# The continent's plan, straight from the design doc (드라엔 게임 설계서 · 지역 구성): 5 territories around 드라엔의 땅, 망각의 섬 off the north-east
# coast. Every hunting field, town and castle is a "site" (a point); the land is the warped Voronoi diagram of the sites, so no border is a
# ruled line. Map frame: X east, Z south, metres. The game draws it turned 45 degrees (game x = (X-XT)c - (Z-ZT)s, z = (X-XT)s + (Z-ZT)c).
W, H = 4100, 3100
XT, ZT = 330.0, 2140.0          # 바람결 마을: the hand-built town keeps its place and art (350 m square around this point)
OLD = (XT - 182.0, XT + 179.2, ZT - 165.2, ZT + 173.6)   # ground of the old bake in the map frame

# theme = look of the ground, plants, rocks; feat = what stands in it; lv = first level of its 5-level monster band
def F(name, theme, lv, feat=(), **k): return dict(name=name, kind='field', theme=theme, lv=lv, feat=list(feat), **k)
def TOWN(name, theme, style, **k): return dict(name=name, kind='town', theme=theme, style=style, lv=0, feat=[], **k)
def CASTLE(name, theme, style, **k): return dict(name=name, kind='castle', theme=theme, style=style, lv=0, feat=[], **k)
M = dict(name='', kind='mount', theme='mount', lv=0, feat=[])
def MT_(theme): return dict(name='', kind='mount', theme=theme, lv=0, feat=[])

TERR = [
 dict(id=1, name='바람결 영지', x0=330, z0=1810, dx=350, dz=330, rows=[
  [F('버려진 광산', 'rocky', 16, ['mine', 'dungeon:kobold']), F('거미 숲', 'deepwood', 11, ['cocoons']), F('회색 숲', 'wood', 11), F('산적 야영지', 'wood', 11, ['camp:bandit'])],
  [TOWN('바람결 마을', 'meadow', 'old'), F('바람결 초원', 'meadow', 1), F('언덕 목초지', 'hills', 1, ['dungeon:goblin']), CASTLE('바람결 성', 'meadow', 'wind')],
  [F('해안 모래밭', 'beach', 1, ['wreck']), F('풍차 들판', 'farm', 1, ['mills']), F('버섯 골짜기', 'mushroom', 6), F('폐허 마을', 'ruinfield', 16, ['ruintown'])],
  [F('갈대 늪지', 'marsh', 6), F('강변 갈대숲', 'riverwood', 11, ['river']), MT_('mount'), MT_('mount')]]),
 dict(id=2, name='잿빛 영지', x0=330, z0=250, dx=350, dz=330, rows=[
  [F('독수리 절벽', 'ashcliff', 21, ['cliffs']), F('잿빛 협곡', 'ashcanyon', 21, ['canyon']), F('거인의 언덕', 'ashhills', 31, ['giantbones']), F('약탈자 요새', 'ashplain', 31, ['fort:bandit'])],
  [F('재의 평원', 'ashplain', 21), TOWN('잿빛 야영지', 'ashplain', 'camp'), F('굶주린 들판', 'drygrass', 31), F('오크 전초기지', 'ashplain', 36, ['fort:orc'])],
  [F('유령 마을', 'grave', 26, ['ghosttown']), F('망자의 묘지', 'grave', 26, ['graveyard', 'dungeon:crypt']), F('버려진 수도원', 'grave', 26, ['monastery']), F('늑대 기수 평원', 'drygrass', 36, ['camp:orc'])],
  [MT_('mount_ash'), MT_('mount_ash'), F('오크 보급로', 'ashplain', 36, ['camp:orc', 'carts']), MT_('mount_ash')]]),
 dict(id=3, name='안개 영지', x0=1730, z0=250, dx=350, dz=330, rows=[
  [F('세이렌 해안', 'mistcoast', 41, ['wreck']), F('버려진 등대', 'mistcoast', 36, ['lighthouse']), F('거북 섬', 'mistisle', 41, ['turtle']), F('은빛 갈대밭', 'silverreed', 31)],
  [F('리자드맨 습지', 'swamp', 41, ['stilts']), TOWN('안개 호수 마을', 'mistmeadow', 'lake'), F('안개 호수', 'mistlake', 41, ['lake', 'dungeon:tower']), F('수몰된 숲', 'drowned', 36)],
  [F('늪지 유적', 'swamp', 41, ['swampruins']), F('안개 계곡', 'mistcanyon', 46, ['canyon']), F('운무 고원', 'plateau', 46, ['cliffs']), F('수정 들판', 'crystal', 46, ['crystals'])]]),
 dict(id=4, name='붉은 모래 영지', x0=3000, z0=1300, dx=350, dz=330, rows=[
  [F('얼어붙은 산맥', 'snowrock', 51, ['cliffs', 'dungeon:glacier']), F('설인 계곡', 'snowcanyon', 51, ['canyon']), F('서리 요새 폐허', 'snow', 51, ['frostfort'])],
  [F('북풍 고개', 'snowrock', 51, ['cliffs']), F('빙설 숲', 'snowwood', 51), F('거인 묘지', 'snow', 51, ['giantbones'])],
  [F('고대 왕의 계곡', 'redcanyon', 46, ['canyon', 'tombs']), TOWN('왕도 세리아', 'oasis', 'royal'), CASTLE('세리아 왕성', 'reddesert', 'royal')],
  [F('전갈 협곡', 'redcanyon', 46, ['canyon']), F('오아시스 외곽', 'oasis', 46, ['oasis']), F('붉은 사막', 'reddesert', 46, ['obelisks'])],
  [F('모래 폭풍 평원', 'dunes', 46), F('소금 호수', 'salt', 46, ['saltlake']), MT_('mount_red')]]),
 dict(id=5, name='검은 숲 영지', x0=1730, z0=1900, dx=350, dz=320, rows=[
  [F('화산 분화구', 'volcano', 61, ['crater']), F('불타는 협곡', 'lavacanyon', 61, ['canyon', 'lavapools']), F('용암 강', 'volcano', 61, ['lavariver'])],
  [F('비룡 둥지 외곽', 'volcrock', 61, ['nests', 'cliffs']), F('용암 동굴', 'volcano', 61, ['lavapools', 'dungeon:dragonheart']), F('잿더미 마을', 'burnt', 56, ['burnttown'])],
  [F('피의 숲', 'bloodwood', 56), CASTLE('흑림성', 'darkwood', 'black'), F('검은 가시밭', 'thorn', 56)],
  [F('저주받은 늪', 'cursedswamp', 56), TOWN('마녀 사냥꾼 마을', 'darkwood', 'witch'), F('마녀의 숲', 'darkwood', 56, ['witchhuts'])]]),
 dict(id=6, name='드라엔의 땅', x0=2080, z0=1240, dx=350, dz=330, rows=[
  [TOWN('전초 기지', 'blight', 'outpost'), F('성채 외성벽', 'blight', 66, ['outerwall'])],
  [F('용의 무덤', 'blight', 66, ['dragonbones']), F('드라엔 성채 폐허', 'blight', 66, ['citadel', 'dungeon:prison', 'dungeon:nest'])]]),
 dict(id=7, name='망각의 섬', x0=3620, z0=420, dx=350, dz=330, rows=[[F('망각의 섬', 'isle', 65, ['lavapools', 'obelisks'], rad=215)]]),
]
# impassable mountain cells that fill the gaps between territories (the continent is one piece of land; ~2.4 km2 is sea, peaks and borders)
MOUNTS = [(330, 1525, 'mount'), (680, 1525, 'mount'), (1030, 1525, 'mount_ash'), (1380, 1525, 'mount_ash'), (1730, 1240, 'mount_ash'), (1730, 1570, 'mount_dark'),
          (2760, 1240, 'mount_snow'), (2750, 1570, 'mount_dark'), (2730, 1900, 'mount_red'), (2730, 2220, 'mount_red'), (2730, 2540, 'mount_dark'), (2730, 2860, 'mount_dark'),
          (3130, 910, 'mount_snow'), (3480, 1000, 'mount_snow')]
# gate roads between territories (site names); inside a territory neighbours are linked by the generator
LINKS = [('회색 숲', '오크 보급로'), ('약탈자 요새', '세이렌 해안'), ('오크 전초기지', '리자드맨 습지'),
         ('수정 들판', '얼어붙은 산맥'), ('안개 계곡', '전초 기지'), ('용의 무덤', '불타는 협곡'), ('용암 강', '고대 왕의 계곡'), ('폐허 마을', '피의 숲')]
# dungeons: floors are 150 m maps of their own, far off the continent; (key, name, kind, floors, first levels per floor)
DUNGEONS = [('goblin', '고블린 동굴', 'cave', [6, 6]), ('kobold', '코볼트 심층 굴', 'mine', [16, 16, 21]), ('crypt', '망자의 지하 묘실', 'crypt', [26, 31, 36]),
            ('tower', '물안개 탑', 'tower', [41, 41, 46, 46, 51, 51, 56, 61, 61, 66]), ('glacier', '빙하 동굴', 'ice', [51, 51]), ('dragonheart', '용의 심장 동굴', 'lava', [61, 61, 61]),
            ('prison', '성채 지하 감옥', 'prison', [61, 66, 66]), ('nest', '흑룡의 둥지', 'darkcave', [66, 66])]

def _j(a, b):
    n = (a * 374761393 + b * 668265263 + 1013904223) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffffff) / 16777216.0
def sites():
    S = []
    for T in TERR:
        for r, row in enumerate(T['rows']):
            for c, s in enumerate(row):
                s = dict(s); s['terr'] = T['id'] if s['kind'] != 'mount' else 0; s['X'] = T['x0'] + c * T['dx']; s['Z'] = T['z0'] + r * T['dz']; s['grid'] = (T['id'], r, c); S.append(s)
    for x, z, th in MOUNTS: S.append(dict(name='', kind='mount', theme=th, lv=0, feat=[], terr=0, X=x, Z=z, grid=None))
    for i, s in enumerate(S):
        s['id'] = i
        if s['kind'] in ('field', 'mount') and 'rad' not in s:      # fields are not ruled squares: every centre is nudged off the grid
            s['X'] += (_j(i, 1) - 0.5) * 96; s['Z'] += (_j(i, 2) - 0.5) * 96
    return S

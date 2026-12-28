#!/usr/bin/env python3
"""Builds the game's drop tables (the block between /*DROPS<*/ and /*>DROPS*/ in rpg/index.html).
  node tools/drops/dump1.js drop.json      (monster + item tables as the game has them)
  python3 tools/drops/build.py drop.json [--write]
Every monster has ONE trait (what it is worth hunting for) on top of a small common table:
  P potions  M wisdom potions (the one mana potion: MP regen)  C courage  H hunter  W wisdom  S haste  G gold  J jackpot  X weapons  A armour  R jewellery  T materials  Z scrolls
Gear is placed by level band (band b = levels 5b-4 .. 5b); an item named after a monster also drops from that monster (signature)."""
import sys, json, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from table40 import T40, NATIONAL, BANDOF, GEARP, LUXN, SCR, BOSS40
from potions import POT
D = json.load(open(sys.argv[1])); MT, IT = D['MT'], D['IT']

TRAIT = {  # by monster name
 '들쥐': 'J', '모래 게': 'A', '들양': 'P', '초원 토끼': 'P', '어린 늑대': 'H', '갈매기': 'S', '들여우': 'G', '풀숲 뱀': 'R', '떠돌이 들개': 'X', '성난 바다거북': 'A', '늙은 숫양': 'C', '허수아비 골렘': 'J',
 '새끼 멧돼지': 'C', '호넷': 'P', '갈대 거머리': 'M', '붉은갓 버섯지기': 'P', '풀숲 거미': 'T', '들판 까마귀': 'J', '늪 고블린': 'G', '배불뚝이 두꺼비족': 'A', '리자드맨': 'W', '보라포자 버섯지기': 'M', '곡식 도둑 고블린': 'G', '고블린 주술사': 'Z',
 '숲 멧돼지': 'C', '산적 졸개': 'G', '회색 늑대': 'H', '누더기 유랑 도적': 'X', '나무 정령': 'P', '숲 밀렵꾼': 'R', '호박무늬 독거미': 'T', '숲 거미': 'T', '늑대인간 정찰병': 'X', '녹독 그물거미': 'R',
 '광산 박쥐': 'S', '점박이 하이에나': 'H', '코볼트 광부': 'P', '쥐인간 척후': 'J', '해골 광부': 'T', '붉은갈기 하이에나': 'C', '돌 정령': 'A', '갑충 전사': 'A', '가시등 야수': 'P', '코볼트 대장장이': 'X', '바위등 암사자': 'R',
 '협곡 하피': 'S', '잿빛 하이에나': 'C', '바위 트롤': 'P', '협곡 도적': 'G', '잿빛 늑대': 'A',
 '좀비': 'P', '구울': 'P', '해골 병사': 'X', '역병 변이체': 'M', '묘지 망령': 'Z', '역병 아귀': 'P', '프랑켄슈타인': 'A', '해골 궁수': 'H', '역병 연금술사': 'P',
 '굶주린 들개': 'H', '들판 멧돼지': 'P', '쇠가죽 황소': 'A', '굶주린 곰': 'C', '엄니뿔 거수': 'J', '들판 약탈자': 'G', '굶주린 늑대': 'R', '돌뿔 미노타우로스': 'X',
 '오크 보병': 'P', '오크 궁수': 'H', '항구 주먹패': 'G', '줄무늬 해골 수부': 'P', '오크 늑대 기수': 'X', '붉은두건 해적': 'G', '해골 갑판병': 'A', '오크 주술사': 'W', '해적 갑판원': 'S', '해골 항해사': 'Z', '오크 전투대장': 'A', '검은돛 해적 선장': 'J', '해골 선장': 'J',
 '안개 정령': 'M', '청갑 수호병': 'A', '호수 리자드맨': 'P', '비취갑 파수병': 'R', '리자드맨 창병': 'X', '산호 골렘': 'J', '소라껍질 파수꾼': 'Z', '안개 세이렌': 'W', '집게갑 파수병': 'A', '바위등 거북 전사': 'C', '늪악어 전사': 'T', '어린 히드라': 'R', '철갑 거북 수호자': 'A',
 '사막 전갈': 'T', '모래 벌레': 'P', '사막 미라': 'Z', '자칼머리 무덤지기': 'X', '불꽃 정령': 'M', '강철 파수 골렘': 'A', '붉은 모래 골렘': 'J', '영면의 왕': 'J',
 '설원 늑대': 'H', '얼음 트롤': 'P', '서리 정령': 'M', '설인': 'A', '얼음 거인 전사': 'X',
 '마녀의 피조물': 'J', '저주받은 나무': 'W', '숲의 마녀': 'P', '은발 서큐버스': 'R', '그림자 늑대': 'H', '마녀의 기사': 'X', '뱀머리 여왕': 'J',
 '용암 도마뱀': 'P', '화염 골렘': 'A', '용암 사냥개': 'C', '화염 비룡 새끼': 'J', '불꽃 술사': 'W', '불의 수호자': 'X', '세 머리 지옥견': 'R',
 '타락한 기사': 'X', '인큐버스': 'A', '어둠 마법사': 'Z', '그림자 암살자': 'P', '뼈 폭군': 'J', '죽음의 기사': 'X', '잿빛 송곳니': 'J'}

BAND = {}   # gear id -> band (1..14)
def band(b, ids):
    for i in ids.split(): assert i in IT, i; assert i not in BAND, i; BAND[i] = b
band(1, 'dg_app bw_app st_app sw_app sw_wind bw_hunter st_oak ar_robe ar_tough ar_plate0 ar_sap hm_cap hm_iron ck_travel gl_leather bt_leather bt_dog sd_wood sd_big nk_tooth')
band(2, 'ax_wood dg_gob sw_miner st_skull ar_swamp ar_scale bt_swamp bt_iron rg_hunter er_bone bl_leather')
band(3, 'sw_bandit ar_web ar_wolf ar_ranger ck_ranger sh_ranger rg_claw er_sap')
band(4, 'sw_kobold st_crystal ar_chain hm_seal gl_smith')
band(5, 'dg_steel mc_troll bw_harpy ar_fur ck_wolf nk_str bl_troll')
band(6, 'gs_steel bw_bone sw_oath bw_silver st_silver gs_oath ar_bone ar_shroud hm_bone sh_linen sd_bone nk_dex rg_archer')
band(7, 'sw_seria ar_bear ar_oath hm_con hm_dex hm_int ck_guard sh_oath_s sh_oath_d sh_oath_i gl_bear nk_fang nk_con rg_guard bl_bear')
band(7, 'gl_mr bt_mr sd_mr')
band(8, 'ar_mrplate ar_mrchain sw_orc ax_orc bw_orc st_orc ar_orc ar_steel hm_orc hm_chief hm_steel gl_archer gl_steel bt_steel sd_orc sd_steel rg_orc bl_warrior bl_orc bl_chief')
band(9, 'sp_lizard st_spirit bw_siren ar_spirit ck_hydra sd_lizard nk_int rg_mana bl_water bl_wind')
band(10, 'sw_sand ck_star nk_wis rg_golem er_crystal bl_earth')
band(11, 'sw_frost dg_frost bw_frost st_frost gs_giant ar_frostrobe ar_fsilver ar_yeti hm_fsilver gl_fsilver gl_giant bt_yeti sd_fsilver rg_frost bl_yeti bl_giant')
band(12, 'sw_witch ar_witch ar_shadow ar_abyss hm_witch hm_wknight hm_shadow ck_shadow gl_witch bt_shadow nk_shadow er_curse')
band(13, 'gs_obsid sw_obsid bw_obsid st_obsid mc_fire st_flame ar_obsid bt_lava er_flame bl_fire')
band(14, 'ar_sage sp_garg st_dark sw_dk dg_shadow ar_fallen hm_fallen ck_dk gl_fallen bt_fallen sd_garg')
GEARK = ('wpn', 'armor', 'helm', 'cloak', 'shirt', 'gloves', 'boots', 'shield', 'neck', 'ring', 'ear', 'belt')
TEST = {'bl_test', 'sw_thunder'}   # test-only items (rpg ?allw=1), never dropped
miss = [i for i, t in IT.items() if t['k'] in GEARK and i not in BAND and i not in TEST]; assert not miss, miss
cat = lambda i: 'w' if IT[i]['k'] == 'wpn' else 'r' if IT[i]['k'] in ('neck', 'ring', 'ear', 'belt') else 'a'
# 로망 장비: 어떤 무작위 묶음에도, 이름이 닮은 몬스터의 시그니처에도 들지 않고 여기 적은 몬스터만 이 확률로 떨어뜨린다
# (20레벨 이상 몬스터의 완제 장비는 게임에서 다시 ×0.05 — 성좌의 로브: 어둠 마법사 1/25,000)
# 우두머리(물안개 탑의 주인 · 흑룡 드라엔)는 이 표가 아니라 게임의 XDROP으로 따로 굴린다
ROMAN = {'ar_sage': [('어둠 마법사', 0.0008)], 'st_dark': [('어둠 마법사', 0.0015)]}
# 드랍 전용 스킬북: 몬스터 한 종에 한 권씩, 겹치지 않게 (게임의 SKSRC에서 'drop'인 책). 20만 마리에 1번
BOOKDROP = {"bk_mage_m_chain": "x_beast_thorn", "bk_mage_m_shower": "x_stitched", "bk_archer_a_rain": "w34", "bk_archer_n_bear": "raider", "bk_archer_n_wild": "x_bone_mate", "bk_mage_m_pillar": "w39", "bk_archer_a_pierce": "x_croc_swamp", "bk_archer_n_grove": "x_shell_claw", "bk_knight_k_charge": "x_turtle_rock", "bk_mage_s3": "w44", "bk_archer_n_lion": "x_golem_iron", "bk_knight_k_berserk": "w49", "bk_mage_m_judge": "x_jackal_guard", "bk_archer_a_mark": "w54", "bk_knight_k_thirst": "w55", "bk_mage_m_prison": "w53", "bk_mage_m_hole": "w59", "bk_archer_a_wind": "w64", "bk_archer_n_roar": "w63", "bk_knight_k_cleave": "x_hound_three", "bk_mage_m_meteor": "w65", "bk_mage_m_blizzard": "w69", "bk_archer_a_reaper": "w70", "bk_archer_n_breath": "x_bone_tyrant", "bk_knight_k_will": "w67", "bk_mage_m_stop": "w68"}
POOL = {}   # w<b> / a<b> / r<b>: that band's gear and the band below it; g<b>: all three
for i, b in BAND.items():
    if i.endswith('_app') or i in ('ar_robe', 'hm_cap', 'sd_wood', 'bt_leather') or i in ROMAN: continue   # the starting kit never drops
    for bb in (b, b + 1):
        if bb <= 14: POOL.setdefault(cat(i) + str(bb), []).append(i); POOL.setdefault('g' + str(bb), []).append(i)

# signature: item-name keyword -> monster-name keyword (within one band of each other)
SIG = [('고블린', '고블린'), ('주술사의 해골|주술사의 뼈', '고블린 주술사'), ('거미줄', '거미'), ('늑대 가죽|발톱', '늑대인간'), ('도적', '도적|산적'), ('코볼트', '코볼트'), ('대장장이', '대장장이'), ('광부', '광부'),
       ('하피', '하피'), ('트롤', '트롤'), ('잿빛', '잿빛 늑대'), ('해골 궁수', '해골 궁수'), ('뼈 갑옷|해골 투구|뼈 방패', '해골'), ('망자', '좀비|구울|망령'), ('곰', '곰'), ('굶주림', '굶주린 늑대'), ('오크', '오크'),
       ('전투대장|족장|오크 대장', '오크 전투대장'), ('리자드', '리자드맨|악어'), ('히드라', '히드라'), ('세이렌', '세이렌'), ('정령의|물 정령', '안개 정령'), ('모래', '모래|사막'), ('골렘', '골렘'), ('수정 귀', '전갈|미라'),
       ('별무늬', '영면의 왕|무덤지기'), ('대지', '모래 골렘|모래 벌레'), ('서리', '서리|얼음|설원'), ('설인', '설인'), ('얼음 거인|거인의', '얼음 거인'), ('마녀', '마녀'), ('그림자', '그림자'), ('저주', '저주받은'), ('심연', '서큐버스|뱀머리'),
       ('흑요석', '화염|용암|불'), ('불의 수호자|수호자의 불꽃', '불의 수호자'), ('불꽃 술사', '불꽃 술사'), ('용암', '용암'), ('불꽃 정령', '화염 골렘|불의 수호자'), ('타락한', '타락한'), ('가고일', '가고일'),
       ('어둠 마법사', '어둠 마법사'), ('죽음의 기사', '죽음의 기사'), ('암살자', '암살자'), ('성채', '타락한|가고일'), ('들개', '들개'), ('이빨', '늑대'), ('수액', '나무 정령'), ('참나무', '나무 정령'), ('늪', '늪|두꺼비|거머리'),
       ('벌목', '멧돼지'), ('바람 정령', '하피|세이렌'), ('은빛|서약', '해골 병사|묘지 망령|좀비|구울'), ('사냥꾼', '늑대|여우'), ('비늘 갑옷', '뱀|두꺼비'), ('숲지기', '밀렵꾼|나무 정령'), ('체력|힘의', '곰|황소|미노타우로스|거수'),
       ('민첩', '해골 궁수|까마귀'), ('지능|지혜', '세이렌|안개 정령|미라'), ('수호의', '약탈자'), ('마나의', '안개 정령|세이렌')]
# materials by monster-name keyword (first three that match), on top of the level band's common material
MATK = [('하피', 'm_feather'), ('오크', 'm_charm'), ('오크', 'm_orc'), ('코볼트', 'm_tool'), ('코볼트|광부|돌 정령|박쥐', 'm_iron'), ('거미', 'm_thread'), ('나무 정령|밀렵꾼', 'm_wood'), ('나무 정령', 'm_sap'), ('곰', 'm_bear'),
        ('잿빛 늑대|잿빛 송곳니', 'm_fur'), ('늑대|들개|하이에나', 'm_fang'), ('해골|좀비|구울|망령|시체|뼈', 'm_ash'), ('미라|무덤지기|영면', 'm_wrap'), ('전갈|모래|사막', 'm_crystal'), ('안개 정령|세이렌', 'm_dew'), ('리자드|악어|히드라', 'm_lizard'),
        ('서리|얼음|설원', 'm_frost'), ('얼음 트롤|얼음 거인', 'm_fsilver'), ('설인', 'm_yeti'), ('마녀|저주받은', 'm_bark'), ('그림자|서큐버스|뱀머리', 'm_shadow'), ('화염|용암|불', 'm_lava'), ('화염 골렘|불의 수호자|지옥견', 'm_obsid'),
        ('타락한|가고일|죽음의 기사|폭군', 'm_asteel'), ('어둠 마법사|죽음의 기사|암살자', 'm_abyss'), ('도적|산적|약탈자|해적|주먹패', 'm_silver'), ('멧돼지|양|토끼|여우|황소|거수|암사자|야수', 'm_hide'), ('쥐|게|거북|갑충|수호병|파수', 'm_bone'),
        ('개구리|거머리|두꺼비|버섯', 'm_moss')]
RARE = {'m_heart': '화염 골렘|불의 수호자|지옥견|비룡', 'm_hstone': None, 'm_mstone': None}
bandmat = lambda lv: ['m_hide', 'm_bone'] if lv <= 5 else ['m_moss', 'm_bone'] if lv <= 10 else ['m_fang', 'm_sap'] if lv <= 15 else ['m_iron'] if lv <= 20 else ['m_fang'] if lv <= 25 else ['m_ash'] if lv <= 30 else ['m_bear'] if lv <= 35 else []
GONE = {'m_bone', 'm_asteel', 'm_abyss'}   # 쓰는 제작법이 없는 재료: 어떤 몬스터도 주지 않는다
MATDIV = 5   # every material (m_*) chance is divided by this
r4 = lambda p: float('%.4g' % p)

OUT = {}; BOSSOUT = {}; SKIP = set()
def low40(mid, T):
    """Lv1~40: 공통(체력 물약 조금 · 귀환/순간이동 2%) + 재료 한두 가지 + 핵심 득템 한두 가지 (table40.py).
    여섯째 칸: 주간 몫으로 서버가 확률을 다시 정하는 줄 — L 명품 · B 스킬북 · Z 방어구 강화 주문서 · D 무기 강화 주문서 (적힌 확률은 첫 주 · 혼자 하는 버전 값)"""
    n, lv = T['name'], T['lv']; mats, core = T40[n]; q = BANDOF(lv); hp = 'hp2' if lv >= 30 else 'hp1'
    L = [[hp, r4(min(0.1, T['pot'] * (0.5 if lv <= 10 else 0.2)))], ['@s', 0.02]]
    for m in mats.split(): assert m in IT, m; L.append([m, 0.05 if m in NATIONAL else 0.04, 1, 1])
    for c in core.split():
        if c == 'P': L[0] = [hp, 0.15, 1, 2]
        elif c == 'M': L.append(['pw', 0.05])
        elif c in 'CH': L.append(['p' + c.lower(), 0.09])
        elif c == 'S': L.append(['ps', 0.06])
        elif c == 'gold': L.append(['$', 0.05, 8, 12])
        elif c == 'jack': L.append(['$', 0.05, 30, 50])
        elif c == 'shard': L.append(['m_shard', 0.08, 1, 2])
        elif c in SCR: L.append([SCR[c][0], r4(1 / SCR[c][1][q]), 1, 1, 0, 'Z' if c == 'zel' else 'D'])
        else:
            k, i = c.split(':')
            if i not in IT: SKIP.add(i); continue      # 아직 만들지 않은 아이템 (주문 방어 방어구 5종)
            L.append([i, r4(GEARP[q]), 0, 0, 1] if k == 'g' else [i, r4(1 / 1500), 0, 0, 1] if k == 'mr' else [i, r4(1 / LUXN[q]), 0, 0, 1, 'L'] if k == 'lux' else [i, r4(2 / LUXN[q]), 0, 0, 1, 'B'])
    return [TRAIT.get(n, 'P'), 1, L]
for mid, T in MT.items():
    if mid == 'pet' or T.get('drop') or T['name'] not in TRAIT: continue   # the loot pet's look, summoned pets, bosses that borrow a table (drop: 'w65') or have their own loot (드라엔)
    n, lv = T['name'], T['lv']; b = (lv - 1) // 5 + 1; el = bool(T.get('elite')); boss = bool(T.get('boss')); tr = TRAIT[n]
    hp = 'hp3' if lv >= 55 else 'hp2' if lv >= 30 else 'hp1'
    L = []; gm = 1
    # --- what every monster carries (potions are a Ruen sink in the shop: monsters only drop a few)
    L.append([hp, r4(min(0.1, T['pot'] * (0.5 if lv <= 10 else 0.2)))]); L.append(['@s', 0.02]); L.append(['@g%d' % b, 0.03 if lv <= 10 else 0.004])
    # --- its trait
    if tr == 'P': L[0] = [hp, 0.15]
    if tr == 'M': L.append(['pw', 0.05])
    if tr in 'CHW': L.append(['p' + tr.lower(), 0.09])
    if tr == 'S': L.append(['ps', 0.06])
    if tr == 'G': gm = 2.2; L.append(['$', 0.05, 8, 12])
    if tr == 'J': L.append(['$', 0.015, 30, 50]); L.append(['@g%d' % min(14, b + 1), 0.012]); L.append(['m_mstone' if lv >= 20 else 'm_shard', 0.03]); L.append(['@e', 0.003])
    if tr == 'X': L.append(['@w%d' % b, 0.02])
    if tr == 'A': L.append(['@a%d' % b, 0.025])
    if tr == 'R': L.append(['@r%d' % b, 0.012])
    if tr == 'Z': L[1] = ['@s', 0.16]; L.append(['@z', 0.03]); L.append(['@e', 0.0015])
    # --- materials: its own (by name), else the band's
    own = []
    for kw, m in MATK:
        if re.search(kw, n) and m not in own: own.append(m)
    own = own[:3] or bandmat(lv); k = 2.2 if tr == 'T' else 1
    for i, m in enumerate(own): L.append([m, r4(min(0.7, (0.22 if i == 0 else 0.12) * k)), 1, 3 if tr == 'T' else 2])
    if tr == 'T': L.append(['m_shard', 0.06])
    if RARE['m_heart'] and re.search(RARE['m_heart'], n): L.append(['m_heart', 0.04 if el else 0.015])
    if el: L.append(['m_shard', 0.12]); L.append(['m_mstone', 0.04]) if lv >= 20 else None; L.append(['m_hstone', 0.02]) if lv >= 50 else None
    # --- signature gear (named after it)
    sig = []
    for ik, mk in SIG:
        if not re.search(mk, n): continue
        for i, ib in BAND.items():
            if abs(ib - b) <= 1 and re.search(ik, IT[i]['n']) and not i.endswith('_app') and i not in sig and i not in ROMAN: sig.append(i)
    for i in sig: L.append([i, r4(max(0.001, (0.016 if el else 0.008) / len(sig))), 0, 0, 1])
    for bk, bm in BOOKDROP.items():
        if bm == mid: L.append([bk, 0.000005, 0, 0, 1])
    for i, src in ROMAN.items():
        for mn, pc in src:
            if n == mn: L.append([i, pc, 0, 0, 1])   # 5th field: signature (shown first in the guide)
    if lv >= 30: L.append(['@e', 0.0006])
    if T.get('bp'): L.append(['@b', 1, T['bp'], T['bp']])
    if boss: L += [['hp2', 1, 2, 2], ['scrA', 1], ['scrW', 0.5], ['m_fur', 1, 3, 6], ['m_mstone', 1], ['ar_wolf', 0.4], ['rg_claw', 0.3], ['ck_wolf', 0.3], ['bl_troll', 0.05], ['bl_orc', 0.02]]
    L = [[e[0], r4(e[1] / MATDIV)] + e[2:] if e[0].startswith('m_') else e for e in L if e[0] not in GONE]   # materials drop 5× less (MATDIV); 쓰는 곳 없는 재료는 뺀다
    OUT[mid] = [tr, gm, L]

# --- named gear instead of a random pick: every monster but a boss drops chosen pieces, not "one of band N"
# each pool entry becomes 1 piece (weapon / armour / jewellery pool) or 2 (whole-band pool) with the chance split between them;
# a piece whose name fits the monster comes first, else the piece fewest monsters drop yet, so every piece of a band drops somewhere
THEME = [(kw, ik) for ik, kw in SIG]
from collections import Counter
used = Counter(); import zlib
SIGD = {e[0] for v in OUT.values() for e in v[2] if len(e) > 4}   # pieces that are already some monster's own named drop
for mid in sorted(OUT, key=lambda m: (MT[m]['lv'], m)):
    # 우두머리도 묶음(@w/@a/@r/@g) 대신 정해진 장비
    n = MT[mid]['name']; L = OUT[mid][2]; have = {e[0] for e in L}; NL = []
    for e in L:
        k = e[0]
        if not (k[0] == '@' and k[1] in 'warg'): NL.append(e); continue
        G = [i for i in POOL[k[1:]] if i not in have]; K = 2 if k[1] == 'g' else 1
        fit = lambda i: any(re.search(kw, n) and re.search(ik, IT[i]['n']) for kw, ik in THEME)
        G.sort(key=lambda i: (not fit(i), i in SIGD, used[i], zlib.crc32((mid + i).encode())))
        pick = G[:K]
        if not pick: continue
        if K == 2 and len(G) > 2 and cat(pick[0]) == cat(pick[1]):   # a whole-band pool: one weapon, one armour/jewellery where it can
            o = next((i for i in G[2:] if cat(i) != cat(pick[0])), None)
            if o: pick[1] = o
        for i in pick: used[i] += 1; have.add(i); NL.append([i, r4(e[1] / len(pick))])
    OUT[mid][2] = NL
# Lv1~40과 그 우두머리는 위에서 고른 것 대신 정해진 표로 바꾼다 (위 계산은 Lv41 이상의 장비 배정이 흔들리지 않게 그대로 둔다)
for mid, T in MT.items():
    if T['name'] in BOSS40: OUT.pop(mid, None); BOSSOUT[mid] = [[e[0], 1 if e[1] >= 1 else r4(e[1])] + e[2:] for e in BOSS40[T['name']]]
    elif T['name'] in T40: OUT[mid] = low40(mid, T)
# Lv41 이상은 이번 개편에서 손대지 않는다: 게임에 들어 있던 표(high41.json, v365)를 그대로 쓰되
# 쓰는 곳 없는 재료 줄만 빼고, 게임이 굴릴 때 곱하던 완제 장비 배율(×0.05)을 미리 곱해 둔다 (게임 쪽 배율은 없앴다)
HIGH = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'high41.json'), encoding='utf-8'))
for mid, v in HIGH.items():
    assert mid in MT and MT[mid]['lv'] > 40, mid
    L = [[e[0], r4(e[1] * 0.05)] + e[2:] if e[0] in BAND and e[1] < 1 else e for e in v[2] if e[0] not in GONE]
    # 강화 주문서(@e: 무기 40% · 방어구 60%)는 Lv41 이상에서도 주간 몫에 묶는다 (Z 방어구 · D 무기): 몬스터에게서는 귀하게, 우두머리에게서는 확정으로
    pe = sum(e[1] for e in L if e[0] == '@e'); L = [e for e in L if e[0] != '@e']
    if pe: L += [['scrA', r4(pe * 0.6), 1, 1, 0, 'Z'], ['scrW', r4(pe * 0.4), 1, 1, 0, 'D']]
    OUT[mid] = [v[0], v[1], L]
# Lv41 이상의 우두머리 넷: 남의 표(drop: 'w50' …)를 빌리지 않고 전용 표를 갖는다 - 확정 주문서 · 마력석 + 그 사냥터의 이름난 장비(마리당 1/14, 여덟 가지인 흑요석 장비는 1/20)
BOSS70 = {'boss_glacier': (2, 2, [['m_mstone', 1, 3, 5], ['m_hstone', 1, 1, 2]], 14, 'sw_sand rg_golem bl_earth'),
          'boss_heart': (3, 2, [['m_mstone', 1, 4, 6], ['m_hstone', 1, 2, 3]], 14, 'sw_witch ar_witch hm_witch hm_wknight gl_witch'),
          'boss_jailer': (3, 3, [['m_mstone', 1, 5, 7], ['m_hstone', 1, 2, 4]], 20, 'gs_obsid sw_obsid bw_obsid st_obsid ar_obsid mc_fire er_flame bl_fire'),
          'boss_tower': (3, 3, [['m_mstone', 1, 5, 7], ['m_hstone', 1, 2, 4]], 20, 'gs_obsid sw_obsid bw_obsid st_obsid ar_obsid mc_fire er_flame bl_fire')}
for mid, (za, zw, mats, den, gear) in BOSS70.items():
    assert mid in MT and MT[mid].get('boss') and all(i in IT for i in gear.split()) and all(m[0] in IT for m in mats), mid
    BOSSOUT[mid] = [['scrA', 1, za, za], ['scrW', 1, zw, zw]] + mats + [[i, r4(1 / den), 0, 0, 1] for i in gear.split()]
assert not [m for m in OUT if MT[m]['lv'] > 40 and m not in HIGH]
# 용기 · 신속 · 지혜 · 마나 물약: 위에서 정한 줄(특성 C M W S) 대신 potions.py의 표 하나로 정한다 (물약마다 30종, 상 · 중 · 하). 나머지 줄은 건드리지 않는다
assert not set(POT) - {MT[m]['name'] for m in OUT}, set(POT) - {MT[m]['name'] for m in OUT}
for mid, v in OUT.items():
    L = [e for e in v[2] if e[0] not in ('pc', 'ps', 'pw', 'pm')]; p = POT.get(MT[mid]['name'])
    if p: assert not MT[mid].get('boss') and p[0] in IT, mid; L.insert(2, [p[0], p[2]])   # 체력 물약 · 이동 주문서 다음 줄
    v[2] = L
ALLD = list(OUT.values()) + [[0, 1, v] for v in BOSSOUT.values()]
never = [i for i in BAND if not i.endswith('_app') and i not in ('ar_robe', 'hm_cap', 'sd_wood', 'bt_leather') and not any(e[0] == i for v in ALLD for e in v[2])]
print('gear no monster drops:', never); print('not made yet, left out:', sorted(SKIP))

js = '/*DROPS<*/\n// generated by tools/drops/build.py — edit the tables there, not here. DROP[monster] = [trait, gold multiplier, [[item | @pool | $, chance, min, max, named, weekly share L/B/Z/D], ...]]\n'
js += 'const DPOOL = ' + json.dumps(POOL, ensure_ascii=False, separators=(',', ':')) + ';\n'
js += 'const DROP = {\n' + ',\n'.join('  %s: %s' % (k, json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in OUT.items()) + ' };\n'
js += '// 우두머리 전용 표 (일반 표를 빌리지 않는다): 확정 보상 + 명품 · 스킬북\nconst BOSSDROP = {\n' + ',\n'.join('  %s: %s' % (k, json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in BOSSOUT.items()) + ' };\n/*>DROPS*/'
if '--write' in sys.argv:
    p = 'rpg/index.html'; s = open(p, encoding='utf-8').read(); a, z = s.index('/*DROPS<*/'), s.index('/*>DROPS*/') + len('/*>DROPS*/'); open(p, 'w', encoding='utf-8').write(s[:a] + js + s[z:])
from collections import Counter
print(len(js), 'bytes;', Counter(v[0] for v in OUT.values()))
for z in D['zones']:
    if z.get('m'): print(z['n'], ''.join(sorted(OUT[t][0] for t in set(z['m']) if t in OUT)))
if '-v' in sys.argv:
    for k in ('w01', 'w13', 'w40', 'w55', 'x_tomb_king', 'w70'): print(k, MT[k]['name'], [[IT[x[0]]['n'] if x[0] in IT else x[0]] + x[1:] for x in OUT[k][2]])
    print({k: len(v) for k, v in sorted(POOL.items())})

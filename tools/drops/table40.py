"""Lv1~40 일반 몬스터 드롭표 (드랍·아이템 구성안 2판). build.py가 읽는다.
한 몬스터 = 재료 한두 가지 + 핵심 득템 한두 가지. 이름이 같은 몬스터(id가 달라도)는 같은 표를 쓴다.
  g:id   쓰다 버릴 장비·중급 일반 장비 (Lv1~10 1/300 · 11~20 1/400 · 21~40 1/500)
  mr:id  마법 방어 장비 1/1,500
  lux:id 명품 — 서버 전체 주 1개 (첫 주·혼자 하는 버전은 구간 기본 확률)
  bk:id  스킬북 — 서버 전체 주 2권
  zel / day  방어구·무기 강화 주문서 — 구간 주간 목표를 그 구간의 지정 몬스터들이 나눠 가진다
  P M C H W S  물약 (지금 확률) · gold 루엔 주머니 5% · jack 큰 루엔 주머니 5% · shard 마력석 조각 많이"""
T40 = {
 '들쥐': ('m_hide', 'g:sw_wind'), '모래 게': ('m_shard', 'g:sd_big'), '들양': ('m_hide', 'g:ar_sap'), '초원 토끼': ('m_hide', 'g:gl_leather'),
 '어린 늑대': ('m_fang', 'g:nk_tooth'), '갈매기': ('m_hide', 'g:st_oak'), '들여우': ('m_hide', 'g:bw_hunter gold'), '풀숲 뱀': ('m_hide', 'g:ar_scale'),
 '떠돌이 들개': ('m_fang', 'g:bt_dog'), '성난 바다거북': ('m_shard', 'g:hm_iron zel'), '늙은 숫양': ('m_hide', 'g:ar_tough'), '허수아비 골렘': ('m_shard', 'day'),
 '새끼 멧돼지': ('m_hide', 'g:st_oak'), '호넷': ('m_moss', 'P'), '갈대 거머리': ('m_moss', 'M'), '붉은갓 버섯지기': ('m_moss', 'P'),
 '풀숲 거미': ('m_thread', ''), '들판 까마귀': ('m_shard', 'jack'), '늪 고블린': ('m_moss', 'g:bt_swamp gold'), '배불뚝이 두꺼비족': ('m_moss', 'zel'),
 '리자드맨': ('m_moss', 'g:ar_swamp'), '보라포자 버섯지기': ('m_moss', 'M'), '곡식 도둑 고블린': ('m_moss', 'g:dg_gob gold'), '고블린 주술사': ('m_shard', 'lux:st_skull'),
 '숲 멧돼지': ('m_hide', 'C'), '산적 졸개': ('m_silver', 'g:sw_bandit'), '회색 늑대': ('m_fang', 'g:rg_hunter'), '누더기 유랑 도적': ('m_silver', 'gold'),
 '나무 정령': ('m_wood m_sap', 'zel'), '숲 밀렵꾼': ('m_wood', 'gold'), '호박무늬 독거미': ('m_thread', ''), '숲 거미': ('m_thread', ''),
 '늑대인간 정찰병': ('m_fang', 'lux:rg_claw'), '녹독 그물거미': ('m_thread', 'zel'), '광산 박쥐': ('m_iron', 'S'), '점박이 하이에나': ('m_fang', 'H'),
 '코볼트 광부': ('m_iron m_tool', ''), '쥐인간 척후': ('m_shard', 'day'), '해골 광부': ('m_iron m_ash', ''), '붉은갈기 하이에나': ('m_fang', 'C'),
 '돌 정령': ('m_iron', 'zel'), '갑충 전사': ('m_iron', 'day'), '가시등 야수': ('m_hide', 'shard'), '코볼트 대장장이': ('m_tool', 'lux:gl_smith'),
 '바위등 암사자': ('m_hide', 'g:nk_str'), '협곡 하피': ('m_feather', ''), '잿빛 하이에나': ('m_fang', 'H'), '바위 트롤': ('m_fang', 'g:st_crystal zel'),
 '협곡 도적': ('m_silver', 'gold'), '잿빛 늑대': ('m_fur', 'lux:ck_wolf'), '좀비': ('m_ash', 'P'), '해골 병사': ('m_ash', 'g:hm_bone'),
 '역병 변이체': ('m_ash', 'M mr:gl_mr'), '묘지 망령': ('m_ash', 'bk:bk_mage_m_shower mr:sd_mr'), '역병 아귀': ('m_ash', 'P mr:bt_mr'), '구울': ('m_ash', 'g:hm_dex'),
 '프랑켄슈타인': ('m_ash', 'day'), '해골 궁수': ('m_ash', 'lux:bw_bone lux:rg_archer'), '역병 연금술사': ('m_mstone', 'day mr:hm_seal'),
 '굶주린 들개': ('m_fang', 'H'), '들판 멧돼지': ('m_hide', 'P'), '쇠가죽 황소': ('m_hide', 'g:hm_con zel'), '굶주린 곰': ('m_bear', 'g:gl_bear'),
 '엄니뿔 거수': ('m_hide', 'day'), '들판 약탈자': ('m_silver', 'bk:bk_archer_n_bear bk:bk_archer_a_rain'), '굶주린 늑대': ('m_fang', 'lux:nk_fang'),
 '돌뿔 미노타우로스': ('m_bear', 'g:nk_con'), '오크 보병': ('m_orc', 'g:hm_orc'), '오크 궁수': ('m_orc m_charm', 'H'), '항구 주먹패': ('m_silver', 'gold'),
 '줄무늬 해골 수부': ('m_ash', 'P mr:ck_star'), '오크 늑대 기수': ('m_orc', 'g:sd_orc'), '붉은두건 해적': ('m_silver', 'zel'), '해골 갑판병': ('m_ash', 'g:sd_bone'),
 '오크 주술사': ('m_charm', 'bk:bk_mage_m_pillar mr:ar_mrplate'), '해적 갑판원': ('m_silver', 'S'), '해골 항해사': ('m_ash', 'bk:bk_archer_n_wild mr:ar_mrchain'),
 '오크 전투대장': ('m_charm', 'lux:rg_orc lux:bl_chief'), '검은돛 해적 선장': ('m_silver', 'day jack'), '해골 선장': ('m_ash', 'day'),
}
NATIONAL = {'m_iron', 'm_tool', 'm_thread', 'm_fang', 'm_wood', 'm_feather', 'm_fur', 'm_bear', 'm_orc'}   # 국민템 재료: 5% × 1 (그 밖은 4% × 1)
BANDOF = lambda lv: 0 if lv <= 10 else 1 if lv <= 20 else 2 if lv <= 30 else 3
GEARP = [1 / 300, 1 / 400, 1 / 500, 1 / 500]
LUXN = [112000, 224000, 432000, 320000]          # 명품 첫 주 분모 (스킬북은 절반)
# 젤·데이: 구간 주간 목표와 첫 주 분모 (묘지의 군주를 만들지 않아 Lv21~30 목표는 14·14)
SCR = {'zel': ('scrA', [16000, 48000, 30000, 45000]), 'day': ('scrW', [8000, 32000, 60000, 70000])}
SCRQ = [14, 14, 14, 14]
# 우두머리 전용 표: 확정 보상 + 명품(마리당 1/14) + 스킬북(마리당 2/14). 묘지의 군주 몫은 크랙과 묘실의 사제가 나눠 가진다
BOSS40 = {
  '고블린 대장': [['scrA', 1, 1, 1], ['scrW', 1, 1, 1], ['st_skull', 1 / 14, 0, 0, 1]],
 '잿빛 송곳니': [['scrA', 1, 1, 1], ['scrW', 1, 1, 1], ['m_fur', 1, 3, 6], ['rg_claw', 1 / 14, 0, 0, 1], ['ck_wolf', 1 / 14, 0, 0, 1]],
 '코볼트 왕 크랙': [['scrA', 1, 1, 1], ['scrW', 1, 1, 1], ['m_mstone', 1, 2, 3], ['gl_smith', 1 / 14, 0, 0, 1], ['rg_orc', 1 / 14, 0, 0, 1], ['bw_bone', 1 / 14, 0, 0, 1],
              ['bk_mage_m_shower', 2 / 14, 0, 0, 1], ['bk_archer_n_bear', 2 / 14, 0, 0, 1]],
 '묘실의 사제': [['scrA', 1, 1, 1], ['scrW', 1, 1, 1], ['m_mstone', 1, 3, 5], ['nk_fang', 1 / 14, 0, 0, 1], ['bl_chief', 1 / 14, 0, 0, 1], ['rg_archer', 1 / 14, 0, 0, 1],
            ['bk_mage_m_pillar', 2 / 14, 0, 0, 1], ['bk_archer_n_wild', 2 / 14, 0, 0, 1], ['bk_archer_a_rain', 2 / 14, 0, 0, 1]],
}

// 백과사전 (encyclopedia): 시나리오 · 아이템 · 몬스터 · 보스 · 스킬 · 음악. Loaded by index.html the first time the window opens (cdxOpen),
// and reads the game's own tables (MT, DROP, DPOOL, XDROP, IT, SKD, WORLD), so what it shows is what the game does.
// Pictures: monsters rpg/mobs/<spr>/full.webp (tools/codex/mobfull.py), chapters rpg/codex/c1..c7.webp, banner codex/cov.webp.
window.CDX_MAKE = G => {   // G: the game's tables and helpers (index.html cdxLoad); G.WORLD / G.CID / G.UI are read live
const MDB = G.MDB || {}, DBF = G.DBF || {};
const { ELEM, elIcon, skEl, mobMag, nt, ntm, SHOP_USE, skTx, skSpk, AV, MT, DROP, BOSSDROP, GLVM, BOSS_HR, RCP, DUNG, cpRate, MARKP, markDrop, TWN, townOf, canGet, bossIn, FARLAND, DPOOL, XDROP, IT, SKD, GEARK, GOLDR, goldC, GOLDMAX, KNAME, JOBS, SKBOOK, SPAWN_MIX, iIcon, ICO, idesc, petInfo, esc, fmt, $, SND, openDlg } = G;
const CX = window.CX = { tab: 'story', sel: { bgm: 'title', story: 0, item: null, mob: null, boss: null, skill: null, craft: null }, cat: { item: 'all', mob: 'all', skill: null, craft: 'all' }, q: '' };
const OLD = { mill: '풍차 들판', hills: '언덕 목초지', coast: '해안 모래밭', young: '바람결 초원', grey: '초원 안쪽', wolves: '초원 남쪽 끝' };
const FLOOR = { boss: '바람결 초원 · 잿빛 송곳니의 굴', boss_goblin: '고블린 동굴 2층', boss_kobold: '코볼트 심층 굴 3층', boss_crypt: '망자의 지하 묘실 3층', boss_tower: '물안개 탑 10층',
  boss_glacier: '빙하 동굴 2층', boss_heart: '용의 심장 동굴 3층', boss_jailer: '성채 지하 감옥 3층', draen: '흑룡의 둥지 2층', boss_mantipus: '하르벤 지하 묘실 5층' };
const BLORE = {
  boss: '바람결 초원 동쪽 바위 굴의 주인. 보통 늑대의 두 배가 넘는 덩치에 잿빛 갈기를 세운 늙은 우두머리로, 초원의 짐승들이 마을까지 내려오는 것은 이 녀석이 무리를 몰아 대기 때문이다.',
  boss_goblin: '고블린 동굴 가장 깊은 곳에서 훔친 곡식과 장신구를 깔고 앉은 대장. 머리에 쓴 투구는 어느 순찰병에게서 빼앗은 것이라 한다. 졸개들이 쓰러지면 곧장 몽둥이를 들고 뛰어든다.',
  boss_kobold: '코볼트 심층 굴을 판 광부 부족의 왕. 무너진 갱도에서 캐낸 쇠로 손수 벼린 망치를 휘두르며, 굴 안의 광맥은 모두 제 것이라 믿는다.',
  boss_crypt: '망자의 지하 묘실에서 죽은 자들을 다시 일으키는 사제. 무너진 수도원의 마지막 성직자였다고 전해지나, 이제는 기도 대신 저주를 읊는다.',
  boss_tower: '안개 호수 위에 솟은 물안개 탑의 꼭대기에 사는 주인. 탑을 감싼 안개는 그가 흘리는 마력이며, 열 개의 층을 지키는 정령과 파수꾼들도 모두 그의 부름에 따른다.',
  boss_glacier: '빙하 동굴의 얼음 왕좌를 차지한 트롤 족장. 한 번 휘두른 뼈 몽둥이에 얼음벽이 갈라진다. 북방 산맥의 트롤과 설인 무리는 모두 그의 영역에서 산다.',
  boss_heart: '화산 깊은 곳, 용의 심장 동굴을 지키는 붉은 용. 흑룡 드라엔이 남긴 불씨를 품고 있다는 소문이 있어, 용암 동굴의 비룡들조차 그 곁을 피해 다닌다.',
  boss_jailer: '드라엔 성채 지하 감옥의 열쇠를 쥔 간수장. 성채가 무너진 뒤에도 감옥을 떠나지 않고, 지금도 옛 죄수들의 혼을 쇠사슬로 묶어 두고 있다.',
  draen: '드라엔 대륙의 이름이 된 흑룡. 오래전 성채를 불태우고 둥지를 틀었으며, 비늘 틈으로 새어 나오는 불빛만으로도 주변 땅을 재로 만든다. 물기·앞발 할퀴기·꼬리 휩쓸기·불뿜기·포효를 섞어 쓰는, 이 땅에서 가장 강한 존재.',
  boss_mantipus: '산 자와 죽은 자를 가리지 않고 베던 도살자. 사제들은 그를 죽이지 못해, 성소 끝의 방에 사슬로 가두었다. 근위병은 지금도 그 문을 지키지만, 봉인은 이미 끊어졌다.' };
/* what is told of a monster, and of the animals that live beside them ([where, what]): these are in the world for company and fight nobody (T.ani) */
const MLORE = {
  h_thief: '빈집을 턴다. 솥뚜껑이든 문고리든 손에 잡히는 대로 들고 나온다.',
  h_straw: '밭 주인은 떠났는데 저만 남아 고랑을 끝까지 갔다가 돌아온다. 까마귀는 이제 피하지도 않는다.',
  h_spider: '풀숲 거미의 새끼로, 마른 풀 사이에 줄을 친다. 다 자라면 사람 허리까지 오니 작을 때 잡아 두라고들 한다.',
  h_wreck: '부서진 배에 눌러앉아 산다. 뱃널을 뜯어 방패로 들고, 밀려온 것은 모두 제 것이라 우긴다.',
  h_lizard: '갯바위에 조개를 널어 말린다. 먼저 때리지 않으면 사람을 건드리지 않는다.',
  h_kelp: '밀물에 떠밀려 온 해초 더미가 일어섰다. 바다로 돌아가려는 모양인데 늘 반대쪽으로 걷는다.',
  h_barnacle: '부서진 배의 뱃머리를 뒤집어쓰고 산다. 가만히 있으면 떠밀려 온 땔감으로 보인다.',
  h_grunt: '큰 패거리에서 쫓겨난 뒤로 초원에 눌러앉았다. 솜씨는 서툴러도 쉽게 물러서지 않는다.',
  h_toad: '비가 오면 늪에서 올라온다. 배를 부풀리고 앉아 있을 때는 그냥 지나가도 된다.',
  h_golem: '비탈에 쌓은 돌담이었다. 어느 날 보니 담은 없고 이것이 서 있었다.',
  h_poacher: '양치기가 떠나자 목초지의 양을 다 제 것으로 여긴다. 건드리면 멀찍이서 활을 쏜다.',
  golem: '밀짚을 엮어 만든 커다란 허수아비다. 태워 버리자는 말이 해마다 나온다.',
  gspider: '키 큰 풀 속에 산다. 줄이 질겨서 재봉사들이 값을 쳐준다.',
  gob: '마을로 가는 수레를 노린다. 등에 진 자루가 제 몸보다 크고, 가득 차기 전에는 돌아가지 않는다.',
  w10: '어깨에 해골을 매달고 다닌다. 눈에 띄면 저쪽에서 먼저 주문을 던진다.',
  w11: '목초지를 온통 파헤쳐 놓는다. 가죽이 두꺼워 어설픈 칼은 튕겨 나온다.',
  w12: '양을 물어 가던 놈들이 이제는 사람에게도 먼저 덤빈다.',
  w13: '언덕 끝의 늙은 나무 가운데 몇은 어제와 선 자리가 다르다. 걸음은 느리지만 가지에 맞으면 뼈가 남아나지 않는다.',
  w15: '사람 말을 알아듣는다고도 하고, 알아듣는 척만 한다고도 한다. 늑대들은 길을 비킨다.',
  x_ratman: '혼자 와서 곳간 문을 재 보고 간다. 며칠 뒤에는 여럿이 온다.',
  w17: '농가 마루 밑에서 곡괭이 소리가 나면 이놈들이다. 이마에 등불을 달고 하루 종일 판다.',
  w18: '무너진 갱도에서 나오지 못한 사람들이다. 아직도 캐던 자리를 지키고, 다가가면 도둑인 줄 안다.',
  w20: '코볼트들의 연장을 벼린다. 달군 망치를 식히지 않고 휘둘러서, 맞으면 멍들고 덴다.',
  h_bandit: '길을 묻는 척 말을 건다. 대답하는 동안 하나가 뒤로 돈다.',
  x_beast_thorn: '등을 세우고 들이받는다. 가시 끝이 안으로 휘어 있어 한번 박히면 잘 빠지지 않는다.',
  w21: '바위틈에 둥지를 튼다. 깃털이 물에 젖지 않아 활 만드는 사람들이 비싸게 산다.',
  w22: '검문소 뒤에 버린 뼈를 먹고 산다. 도적들이 굶는 날은 이놈들도 굶는다.',
  w23: '칼이 들어가도 잘 모른다. 한참 지나서야 제 몸을 내려다본다.',
  w24: '병사들이 떠난 검문소에 들어앉아 지나는 사람에게 통행세를 받는다.',
  w25: '비탈 위에서 운다. 섬에서 이보다 사나운 짐승을 보았다는 사람은 아직 없다.',
  w16: '무너진 지붕과 묘실 천장에 거꾸로 매달려 사는 박쥐. 횃불이 다가오면 한꺼번에 날아올라 머리 위를 맴돈다.',
  w26: '제 무덤에서 스스로 걸어 나온 주검. 느리지만 지치지 않으며, 산 사람의 발소리를 따라 끝까지 쫓아온다.',
  w29: '파헤쳐진 무덤 곁을 떠나지 않는 굶주린 것. 네 발로 기어 다니다가, 피 냄새를 맡으면 갑자기 달려든다.',
  x_beetle_war: '납골당의 돌 틈에서 자란 큰 갑충. 등껍질이 방패보다 단단해, 배를 드러낼 때까지 기다리는 편이 낫다.',
  x_spider_venom: '관 사이에 푸른 줄을 치는 거미. 독이 천천히 퍼져서, 물린 것을 한참 뒤에야 알아차린다.',
  x_stitched: '여러 주검을 이어 붙여 만든 거인. 누가 꿰맸는지는 알려지지 않았고, 저도 제 이름을 모른다.',
  w27: '묘실에 함께 묻힌 병사의 뼈. 살아서 받은 명령을 아직도 지키며, 회랑을 줄지어 돈다.',
  w28: '이름을 잃은 망자의 혼. 벽을 등지고 서 있다가 불빛이 약해지면 소리 없이 다가온다.',
  w30: '회랑 끝에서 활을 당기는 해골. 시위는 오래전에 삭았는데도 화살은 빗나가지 않는다.',
  x_plague_mutant: '역병 실험실의 수조에서 기어 나온 것. 한때 사람이었던 흔적은 손가락 몇 개뿐이다.',
  x_plague_maw: '역병으로 부풀어 오른 아귀. 닥치는 대로 삼키며, 쓰러질 때 삼킨 것을 모두 쏟아 낸다.',
  x_plague_alch: '병을 고치러 내려왔다가 병에 홀린 연금술사. 지금도 유리병을 섞으며 다음 약을 시험할 몸을 찾는다.',
  c_acolyte: '성소에서 촛불을 지키던 시종. 사제가 무너진 뒤 기도문을 거꾸로 외우게 되었고, 그 말끝마다 불꽃이 검게 흔들린다.',
  c_guard: '도살자를 가둔 문을 지키는 근위병. 봉인이 끊어진 것을 모르는 채, 다가오는 모두를 막아선다.' };
const ALORE = {
  rat: ['헛간과 건초 더미, 부서진 수레 곁', '곡식 자루를 쏠아 먹는 작은 쥐.'],
  hare: ['트인 풀밭과 밭 가장자리', '귀를 세우고 풀을 뜯다가 작은 소리에도 달아난다.'],
  sheep: ['우리와 목초지', '주인을 잃고 들에 남은 양. 여러 마리가 모여 풀을 뜯는다.'],
  fox: ['덤불과 나무 밑', '토끼를 쫓아 들을 도는 여우. 사람 앞에는 좀처럼 나오지 않는다.'],
  snake: ['바위 밑과 돌담 틈, 마른 풀', '볕에 데워진 돌 곁에서 몸을 말린다. 독은 없다.'],
  gull: ['바다에 닿은 물가와 부서진 배', '배에 남은 것을 쪼러 서너 마리씩 모여든다.'],
  crab: ['젖은 모래와 갯바위', '물이 빠진 모래밭을 옆으로 기어 다닌다.'],
  turtle: ['젖은 모래와 갯바위', '바다에서 올라와 등을 말리는 거북. 등딱지에 마력석 조각이 박힌 것도 있다.'],
  wpig: ['고사리와 덤불, 숲 가장자리', '뿌리를 캐느라 덤불을 헤집는 멧돼지. 건드리면 콧김을 내뿜으며 달아난다.'] };
const CH0 = ['하르벤 마을은 드라엔 대륙 서쪽 끝, 바다와 초원이 맞닿는 곳에 자리한 작은 마을이다. 짐승들이 사나워지자 사람들은 들판의 집을 버리고 돌담을 둘러 마을을 새로 세웠다. 옛 마을이 있던 들에는 이제 짐승과 도둑 고블린만 남았고, 사람들은 그곳을 하르벤 옛터라 부른다.',
      '돌담 안에서는 상인과 대장장이가 새로 온 모험가를 맞고, 훈련장의 허수아비가 첫 상대가 되어 준다. 짐승들이 날뛰는 까닭은 옛터에 웅크린 늙은 우두머리, 잿빛 송곳니 때문이라고들 한다.',
      '네 문은 저마다 다른 땅으로 이어진다. 남문과 서문 너머에서 익힌 감각이 앞으로의 모든 여정을 버티게 해 줄 것이다.'];
/* a world that names its bosses (world.json "bosses") is one that opens region by region: the codex tells of the open land alone - its chapters, monsters, bosses - and of the rest only that it is not open yet */
const CHN = { '바람막이 해안': { t: '제1장 · 바람막이 해안', town: ['하르벤 마을'], boss: [], p: [
  '하르벤 마을은 섬 서쪽 끝, 바다와 풀밭이 만나는 곳에 있다. 짐승들이 사나워지자 사람들은 들판의 집을 버리고 돌담 안으로 들어왔다. 새로 온 사람은 훈련장 허수아비부터 때려 본다.',
  '문을 나서면 버려진 밭과 양 우리다. 바닷가에는 부서진 배와 그물이 밀려와 있다. 빈집에는 고블린이 들었고, 밭에는 저 혼자 걷는 허수아비가 있다. 문에서 멀어질수록 사나운 것이 나온다.',
  '언덕 너머에서는 풍차가 아직 돈다. 그 아래 농가는 주인이 바뀌었다. 쥐인간이 곳간을 털고, 코볼트들이 마루 밑으로 갱도를 판다. 돌아오지 못한 광부들까지 연장을 들고 일어섰다.',
  '들길의 길목은 도적들이 막고 있다. 그 너머 비탈의 옛 검문소에도 병사 대신 도적이 선다. 거기서부터는 잘 벼린 무기와 단단한 갑옷 없이는 버티지 못한다.',
  '섬 안쪽으로 가는 길은 모두 끊겼다. 무너진 돌과 쓰러진 나무 너머에 무엇이 있는지 아는 사람은 이제 마을에 없다.'] } }, SHUT = '아직 열리지 않은 땅';
let CHS = null;   /* the chapters that are told (places in CH) */
const CH = [
  { t: '제1장 · 바람이 머무는 땅', lv: '1 ~ 12', town: ['하르벤 마을', '하르벤 성'], z: ['바람결 초원', '언덕 목초지', '해안 모래밭', '풍차 들판'], old: 1, boss: ['boss'],
    p: ['하르벤 마을은 드라엔 대륙 서쪽 끝, 바다와 초원이 맞닿는 곳에 자리한 작은 마을이다. 풍차가 돌고 양 떼가 풀을 뜯는 평화로운 땅이었지만, 언제부턴가 초원의 짐승들이 사나워지기 시작했다.',
      '마을 경비병과 훈련 교관 하겐은 새로 온 모험가에게 검 쥐는 법부터 가르친다. 사냥꾼 에드릭은 짐승들이 날뛰는 까닭이 동쪽 바위 굴에 사는 늙은 우두머리, 잿빛 송곳니 때문이라고 말한다.',
      '초원의 들쥐와 토끼부터 풍차 들판의 도둑 고블린까지 — 이곳에서 익힌 감각이 앞으로의 모든 여정을 버티게 해 줄 것이다.'] },
  { t: '제2장 · 거미줄과 광맥', lv: '6 ~ 25', town: ['그라드 야영지'], z: ['버섯 골짜기', '갈대 늪지', '거미 숲', '회색 숲', '산적 야영지', '강변 갈대숲', '버려진 광산', '폐허 마을'], dg: ['고블린 동굴', '코볼트 심층 굴'], boss: ['boss_goblin', 'boss_kobold'],
    p: ['초원을 벗어나면 회색 숲이 길을 막는다. 나무 사이마다 거미줄이 드리우고, 그 안쪽 거미 숲에는 사람 몸만 한 고치가 매달려 있다. 숲 언저리에는 산적들이 야영지를 꾸리고 지나는 이들의 짐을 노린다.',
      '숲 너머의 버려진 광산은 한때 왕국의 쇠를 캐던 곳이었다. 광부들이 떠난 갱도에는 고블린이 동굴을 넓혀 소굴로 삼았고, 더 깊은 곳에서는 코볼트들이 저마다 곡괭이를 들고 새 광맥을 파 내려가고 있다.',
      '고블린 대장과 코볼트 왕 크랙 — 두 무리의 우두머리를 쓰러뜨리면 광산에 잠든 쇠와 보석이 다시 사람들의 손으로 돌아온다.'] },
  { t: '제3장 · 잠들지 못한 자들', lv: '21 ~ 40', town: ['그라드 야영지'], z: ['독수리 절벽', '잿빛 협곡', '재의 평원', '유령 마을', '망자의 묘지', '버려진 수도원', '거인의 언덕', '약탈자 요새', '굶주린 들판', '은빛 갈대밭'], dg: ['망자의 지하 묘실'], boss: ['boss_crypt'],
    p: ['잿빛 협곡을 지나면 재가 눈처럼 내려앉은 평원이 펼쳐진다. 그 끝의 마을은 이제 유령 마을이라 불린다. 밤이면 빈집마다 불이 켜지고, 아무도 없는 우물가에서 물 긷는 소리가 들린다.',
      '버려진 수도원 뒤편의 묘지에서는 무덤이 스스로 열린다. 해골 병사와 망령, 구울이 묘지를 떠돌고, 그 아래 지하 묘실에서는 묘실의 사제가 죽은 자들을 끝없이 다시 일으킨다.',
      '한편 굶주린 들판과 약탈자 요새에서는 살아 있는 자들이 더 사납다. 먹을 것을 잃은 짐승과 사람들이 서로를 노리는 땅 — 이 장의 적은 죽음과 굶주림 그 자체다.'] },
  { t: '제4장 · 안개 속의 탑', lv: '36 ~ 68', town: ['네벨 마을', '왕도 세리아', '세리아 성'], z: ['오크 전초기지', '늑대 기수 평원', '오크 보급로', '버려진 등대', '수몰된 숲', '세이렌 해안', '거북 섬', '리자드맨 습지', '안개 호수', '늪지 유적', '안개 계곡', '운무 고원', '수정 들판', '고대 왕의 계곡', '전갈 협곡', '오아시스 외곽', '붉은 사막', '모래 폭풍 평원', '소금 호수'], dg: ['물안개 탑'], boss: ['boss_tower'],
    p: ['왕도 세리아의 동쪽 국경은 오크 군대의 보급로가 되었다. 늑대를 탄 기수들이 평원을 달리고, 전초기지마다 주술사의 북소리가 울린다. 왕성은 성벽을 높였지만 국경 너머의 땅은 이미 그들의 것이다.',
      '남쪽의 안개 호수에는 언제나 짙은 안개가 걸려 있다. 호수 한가운데 솟은 물안개 탑은 열 개의 층마다 정령과 파수꾼이 지키며, 꼭대기의 주인이 흘리는 마력이 호수 전체를 안개로 덮는다.',
      '사막과 소금 호수, 고대 왕의 계곡까지 — 대륙의 가장 넓은 땅을 지나야 하는 긴 여정이다. 탑의 꼭대기에 닿는 자만이 안개 너머를 볼 수 있다.'] },
  { t: '제5장 · 서리의 왕좌', lv: '51 ~ 55', town: ['오르덴 성'], z: ['얼어붙은 산맥', '설인 계곡', '서리 요새 폐허', '북풍 고개', '빙설 숲', '거인 묘지'], dg: ['빙하 동굴'], boss: ['boss_glacier'],
    p: ['북풍 고개를 넘으면 숨결마저 얼어붙는다. 옛 왕국이 세운 서리 요새는 눈에 파묻혀 폐허가 되었고, 그 성벽 위를 설인과 서리 늑대가 오간다.',
      '거인 묘지에는 얼음에 갇힌 거인들의 뼈가 산처럼 쌓여 있다. 빙하 동굴 깊은 곳의 얼음 왕좌에는 트롤 족장이 앉아, 산맥의 모든 트롤을 거느린다.'] },
  { t: '제6장 · 재와 불의 심장', lv: '56 ~ 68', town: ['베스카 마을'], z: ['잿더미 마을', '피의 숲', '검은 가시밭', '저주받은 늪', '마녀의 숲', '화산 분화구', '불타는 협곡', '용암 강', '비룡 둥지 외곽', '용암 동굴'], dg: ['용의 심장 동굴', '성채 지하 감옥'], boss: ['boss_heart', 'boss_jailer'],
    p: ['마녀의 숲은 피처럼 붉은 잎을 떨군다. 숲의 마녀와 그 기사들이 마을을 불태운 뒤로 잿더미 마을이라 불리게 되었고, 살아남은 이들은 베스카 마을에 모여 칼을 간다.',
      '숲을 지나면 땅이 갈라지고 용암이 강처럼 흐른다. 화산 분화구의 비룡 둥지, 그리고 용의 심장 동굴 — 흑룡의 불씨를 품었다는 붉은 용이 그 안에서 잠들어 있다.',
      '드라엔 성채의 지하 감옥은 이 장의 끝에서 입을 벌린다. 간수장은 지금도 무너진 감옥의 문을 지키고 있다.'] },
  { t: '종장 · 흑룡 드라엔', lv: '65 ~ 70', town: ['타른 전초기지'], z: ['망각의 섬', '성채 외성벽', '용의 무덤', '드라엔 성채 폐허'], dg: ['흑룡의 둥지'], boss: ['draen'],
    p: ['대륙의 이름이 된 흑룡 드라엔. 오래전 그는 하늘에서 내려와 왕국의 성채를 불태우고, 무너진 탑 위에 둥지를 틀었다. 그 뒤로 대륙의 짐승은 사나워지고, 죽은 자는 잠들지 못하게 되었다.',
      '용의 무덤을 지나 성채의 외성벽에 오르면, 비늘 틈으로 새어 나오는 붉은 불빛이 보인다. 둥지 가장 깊은 곳에서 드라엔이 기다린다.',
      '하르벤 마을에서 시작된 여정은 여기서 끝난다 — 혹은, 여기서 비로소 시작된다.'] }];

const ST = document.createElement('style'); ST.textContent = `:where(.dlg.cxd) button { font-family: inherit; }
.dlg.cxd { width: min(980px, 96vw); height: min(780px, 94vh); max-height: none; padding: 0 14px 12px; overflow: hidden; display: flex; flex-direction: column; }
.cx-top { display: flex; align-items: center; margin: 4px -10px 8px; padding: 16px 54px 16px 18px; min-height: 86px; border-bottom: 1px solid rgba(212,183,122,.45);
  background: linear-gradient(90deg, rgba(8,6,5,.94) 0%, rgba(8,6,5,.6) 42%, rgba(8,6,5,.15) 70%, rgba(8,6,5,.6) 100%), url(${AV('codex/cov.webp')}) right 45% / cover; box-shadow: inset 0 -12px 18px -10px rgba(0,0,0,.9); }
.cx-ti b { display: block; font: 800 22px/1.2 "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: #f6e7c4; text-shadow: 0 0 12px rgba(232,197,106,.35), 0 2px 3px #000; } .cx-ti span { font-size: 12px; color: #d8ccb2; text-shadow: 0 1px 2px #000; }
.cx-tabs { display: flex; gap: 4px; margin-bottom: 8px; } .cx-tabs button { flex: 1; min-width: 0; height: 40px; display: flex; align-items: center; justify-content: center; gap: 7px; background: linear-gradient(#24201b, #100e0c); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(160,132,82,.3); color: #bfb39a; font: 700 13px "Noto Sans KR", sans-serif; cursor: pointer; padding: 0 6px; }
.cx-tabs button.on { color: #ffe6a8; box-shadow: inset 0 0 0 1px rgba(232,197,106,.85), inset 0 -3px 0 #c8a050, 0 0 10px rgba(232,197,106,.2); background: linear-gradient(#3a2e20, #17120d); }
.cx-tabs img, .cx-tabs .ico { width: 28px; height: 28px; object-fit: cover; border-radius: 3px; flex: none; } .cx-tabs b { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cx-body { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(220px, 300px) 1fr; gap: 10px; } .cx-body.cx-story { grid-template-columns: minmax(200px, 260px) 1fr; }
.cx-side { min-height: 0; display: flex; flex-direction: column; gap: 6px; } .cx-list { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 3px; padding-right: 3px; }
.cx-det { min-height: 0; overflow-y: auto; padding: 0 6px 8px 2px; } .cx-body:has(.cx-no) { grid-template-columns: 1fr; align-items: center; } .cx-body:has(.cx-no) .cx-side { display: none; } .dlg .cx-no { text-align: center; }
.cx-cats { display: flex; flex-wrap: wrap; gap: 2px; } .cx-cats button { height: 26px; padding: 0 8px; background: rgba(0,0,0,.45); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(160,132,82,.25); color: #bfb39a; font: 700 11.5px "Noto Sans KR", sans-serif; cursor: pointer; } .cx-cats button.on { color: #ffe6a8; box-shadow: inset 0 0 0 1px rgba(232,197,106,.8); background: rgba(80,60,30,.5); }
.cx-q { display: flex; align-items: center; gap: 6px; height: 30px; padding: 0 8px; background: rgba(0,0,0,.5); box-shadow: inset 0 0 0 1px rgba(160,132,82,.35); } .cx-q svg { width: 16px; height: 16px; flex: none; } .cx-q input { flex: 1; min-width: 0; background: none; border: 0; outline: 0; color: #f0e6cc; font: 500 13px "Noto Sans KR", sans-serif; }
.cx-card { display: flex; align-items: center; gap: 8px; padding: 4px 6px; min-height: 50px; text-align: left; background: linear-gradient(90deg, rgba(40,32,24,.7), rgba(16,13,10,.7)); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(160,132,82,.18); color: #d6ccb6; cursor: pointer; flex: none; }
.cx-card.on { box-shadow: inset 0 0 0 1px rgba(232,197,106,.9), inset 3px 0 0 #c8a050; background: linear-gradient(90deg, rgba(90,66,34,.65), rgba(30,22,14,.8)); }
.cx-card > span:last-child { min-width: 0; } .cx-card b { display: block; font: 700 13px "Noto Sans KR", sans-serif; color: #f0e6cc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .cx-card i { display: block; font-style: normal; font-size: 11px; color: #a89c84; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cx-th { width: 42px; height: 42px; flex: none; object-fit: cover; object-position: 50% 30%; background: radial-gradient(circle at 50% 40%, #3a3026, #0c0a08 75%); box-shadow: inset 0 0 0 1px rgba(160,132,82,.5), 0 0 0 1px #000; border-radius: 3px; }
.cx-lv { font-style: normal; font-weight: 800; color: #ffd36a; margin-right: 5px; } .cx-el, .cx-bs, .cx-tk { font-style: normal; font-size: 10.5px; font-weight: 800; padding: 0 5px; margin-right: 5px; border-radius: 2px; background: #5a3a12; color: #ffd890; } .cx-an { font-style: normal; font-size: 10.5px; font-weight: 800; padding: 0 5px; margin-right: 5px; border-radius: 2px; background: #2f4526; color: #cfe6b4; } .cx-bs { background: #6a1810; color: #ffb090; } .cx-tk { background: #23405a; color: #b8dcff; }
.cx-ch { min-height: 64px; } .cx-cht { width: 92px; height: 52px; flex: none; object-fit: cover; box-shadow: 0 0 0 1px #000, inset 0 0 0 1px rgba(160,132,82,.5); } .cx-ch b { white-space: normal; font-family: "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; font-size: 13.5px; }
.cx-di { width: 38px; height: 38px; flex: none; display: grid; place-items: center; background: radial-gradient(circle, #2c251c, #0c0a08 80%); box-shadow: inset 0 0 0 1px rgba(160,132,82,.45), 0 0 0 1px #000; } .cx-di .ico, .cx-di svg { width: 34px; height: 34px; }
.cx-hero { position: relative; height: 250px; margin-bottom: 8px; display: flex; justify-content: center; align-items: flex-end; overflow: hidden; background: radial-gradient(ellipse at 50% 70%, rgba(110,86,52,.45), rgba(10,8,6,0) 62%), linear-gradient(#1c1813, #0b0908); box-shadow: inset 0 0 0 1px rgba(160,132,82,.4), inset 0 -40px 50px -20px rgba(0,0,0,.8); }
.cx-hero.boss { background: radial-gradient(ellipse at 50% 75%, rgba(150,40,20,.45), rgba(10,6,5,0) 62%), linear-gradient(#1e110d, #0b0706); }
.cx-full { max-width: 92%; max-height: 92%; object-fit: contain; filter: drop-shadow(0 6px 10px rgba(0,0,0,.85)); margin-bottom: 6px; }
.cx-ht { position: absolute; left: 12px; top: 10px; } .cx-ht b { display: block; font: 800 21px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: #f6e7c4; text-shadow: 0 2px 4px #000; } .cx-ht span { font-size: 12px; }
.cx-det h5 { margin: 12px 0 6px; font: 800 14px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: var(--brass2); border-bottom: 1px solid rgba(160,132,82,.3); padding-bottom: 4px; } .cx-det h5 small { font: 500 11px "Noto Sans KR", sans-serif; color: var(--dim); margin-left: 6px; }
.dlg .cx-lore { margin: 6px 0; font-size: 13px; line-height: 1.75; color: #d8cdb4; }
.cx-raid { margin: 0 0 8px; padding: 7px 10px; font-size: 12.5px; line-height: 1.6; color: #e2c9a0; background: rgba(90,20,14,.28); box-shadow: inset 0 0 0 1px rgba(190,90,60,.4); }
.cx-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3px; margin: 8px 0; } .cx-stats span { padding: 5px 8px; background: rgba(0,0,0,.4); box-shadow: inset 0 0 0 1px rgba(160,132,82,.2); } .cx-stats small { display: block; font-size: 10.5px; color: var(--dim); } .cx-stats b { font: 800 14px "Noto Sans KR", sans-serif; color: #f0e6cc; }
.cx-chips { display: flex; flex-wrap: wrap; gap: 4px; } .cx-chips .cx-chip { padding: 3px 9px; font: 600 12px "Noto Sans KR", sans-serif; background: rgba(0,0,0,.35); border: 0; box-shadow: inset 0 0 0 1px rgba(200,160,90,.45); color: #f0e0b8; cursor: pointer; } .cx-chips .cx-chip:hover { box-shadow: inset 0 0 0 1px #ffd36a; } .dlg .cx-mk { flex-wrap: wrap; color: #d6ccb6; } .cx-mk .btn { padding: 2px 10px; font-size: 12px; } .cx-chips span { padding: 3px 9px; font-size: 12px; background: rgba(60,80,40,.35); box-shadow: inset 0 0 0 1px rgba(140,170,100,.4); color: #cfe0b8; } .cx-chips span.dg { background: rgba(90,40,30,.4); box-shadow: inset 0 0 0 1px rgba(200,110,80,.45); color: #f0c8b0; } .cx-chips span.tw { background: rgba(50,60,90,.4); box-shadow: inset 0 0 0 1px rgba(120,150,210,.45); color: #c8d8f8; } .cx-chips small { color: inherit; opacity: .7; }
.cx-elc { align-items: center; } .cx-elc span { padding: 4px 10px 4px 6px; font: 600 12.5px "Noto Sans KR", sans-serif; color: #e8dcc0; background: rgba(0,0,0,.4); box-shadow: inset 0 0 0 1px rgba(160,132,82,.25); } .cx-elc .eli { margin-right: 6px; }
.cx-ring { position: relative; width: 220px; height: 220px; margin: 10px auto 14px; } .cx-ring svg { position: absolute; inset: 0; width: 100%; height: 100%; } .cx-ring span { position: absolute; transform: translate(-50%, -50%); display: grid; justify-items: center; } .cx-ring b { font: 800 13px/1.2 "Noto Sans KR", sans-serif; color: #f0e6cc; text-shadow: 0 1px 3px #000; }
.cx-drops, .cx-src { display: flex; flex-direction: column; gap: 2px; }
.cx-dr, .cx-sr { position: relative; display: flex; align-items: center; gap: 8px; padding: 3px 8px 3px 3px; background: rgba(0,0,0,.35); border: 0; box-shadow: inset 0 0 0 1px rgba(160,132,82,.16); color: #d6ccb6; text-align: left; font: inherit; } button.cx-dr, .cx-sr { cursor: pointer; } button.cx-dr:hover, .cx-sr:hover { background: rgba(80,60,30,.35); }
.cx-dr > b, .cx-sr > span { flex: 1; min-width: 0; font: 700 13px "Noto Sans KR", sans-serif; color: #f0e6cc; } .cx-dr > b small, .cx-sr i { display: block; font: 500 11px "Noto Sans KR", sans-serif; font-style: normal; color: #a89c84; } .cx-sr b { font-weight: 700; }
.cx-dr > em, .cx-sr > em { font: 800 13px "Noto Sans KR", sans-serif; font-style: normal; color: #ffd36a; white-space: nowrap; }
.cx-pool { flex-wrap: wrap; } .cx-strip { flex-basis: 100%; display: flex; flex-wrap: wrap; gap: 2px; padding: 2px 0 2px 46px; } .cx-strip button { width: 30px; height: 30px; padding: 0; display: grid; place-items: center; background: rgba(0,0,0,.45); border: 0; box-shadow: inset 0 0 0 1px rgba(160,132,82,.3); cursor: pointer; } .cx-strip .no { cursor: default; } .cx-strip .ico, .cx-strip svg { width: 27px; height: 27px; }
.cx-ihd { display: flex; align-items: center; gap: 12px; padding: 10px; margin-bottom: 8px; background: radial-gradient(ellipse at 15% 50%, rgba(110,86,52,.35), rgba(0,0,0,0) 60%), rgba(0,0,0,.35); box-shadow: inset 0 0 0 1px rgba(160,132,82,.35); }
.cx-bico { width: 84px; height: 84px; flex: none; display: grid; place-items: center; background: radial-gradient(circle, #3a3024, #0c0a08 78%); box-shadow: inset 0 0 0 1px rgba(232,197,106,.55), 0 0 0 1px #000, 0 0 16px rgba(232,197,106,.12); } .cx-bico .ico, .cx-bico svg { width: 72px; height: 72px; }
.cx-skh { background-size: cover; background-position: right 22%; min-height: 104px; }
.cx-ihd b { display: block; font: 800 19px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: #f6e7c4; } .cx-ihd span { font-size: 12px; color: #bfb39a; }
.cx-desc { padding: 8px 10px; font-size: 13px; line-height: 1.7; color: #d6ccb6; background: rgba(0,0,0,.3); box-shadow: inset 0 0 0 1px rgba(160,132,82,.15); }
.dlg .cx-shop { margin: 6px 0 0; font-size: 12.5px; color: #ffe08a; display: flex; align-items: center; gap: 5px; } .cx-shop .ico { width: 18px; height: 18px; }
.dlg .cx-how { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.cx-art { position: relative; margin-bottom: 6px; box-shadow: 0 0 0 1px #000, inset 0 0 0 1px rgba(160,132,82,.5); } .cx-art img { display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; }
.cx-art > div { position: absolute; left: 0; right: 0; bottom: 0; padding: 26px 14px 10px; background: linear-gradient(transparent, rgba(6,5,4,.92)); } .cx-art small { color: #ffd36a; font-weight: 700; font-size: 12px; } .cx-art b { display: block; font: 800 22px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: #f6e7c4; text-shadow: 0 2px 4px #000; }
.cx-bossr { display: flex; flex-wrap: wrap; gap: 6px; } .cx-bc { width: 170px; padding: 4px 4px 8px; display: flex; flex-direction: column; align-items: center; background: radial-gradient(ellipse at 50% 60%, rgba(150,40,20,.35), rgba(0,0,0,0) 70%), rgba(0,0,0,.45); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(200,110,80,.4); color: #d6ccb6; cursor: pointer; }
.cx-bimg { height: 130px; max-width: 100%; object-fit: contain; filter: drop-shadow(0 4px 6px #000); } .cx-bc b { font: 800 13.5px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: #f6e7c4; } .cx-bc i { font-style: normal; font-size: 11px; color: #a89c84; text-align: center; }
.cx-mobs { display: grid; grid-template-columns: repeat(auto-fill, minmax(76px, 1fr)); gap: 4px; } .cx-mobs button { padding: 4px 2px; display: flex; flex-direction: column; align-items: center; gap: 2px; background: rgba(0,0,0,.35); border: 0; box-shadow: inset 0 0 0 1px rgba(160,132,82,.18); cursor: pointer; } .cx-mobs .cx-th { width: 54px; height: 54px; } .cx-mobs i { font-style: normal; font-size: 11px; color: #d6ccb6; max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cx-cls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 3px; } .cx-cls button { height: 36px; white-space: nowrap; display: flex; align-items: center; gap: 6px; padding: 0 6px; background: rgba(0,0,0,.45); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(160,132,82,.25); color: #bfb39a; font: 700 12.5px "Noto Sans KR", sans-serif; cursor: pointer; } .cx-cls button.on { color: #ffe6a8; box-shadow: inset 0 0 0 1px rgba(232,197,106,.85); background: rgba(80,60,30,.5); } .cx-cls img { width: 28px; height: 28px; object-fit: cover; border-radius: 50%; box-shadow: 0 0 0 1px rgba(160,132,82,.6); }
.cx-gh { margin: 6px 0 2px; font: 800 12.5px "Nanum Myeongjo", "Noto Sans KR", "Malgun Gothic", sans-serif; color: var(--brass2); } .cx-skg { display: grid; grid-template-columns: repeat(auto-fill, minmax(84px, 1fr)); gap: 3px; flex: none; }
.cx-sk { display: flex; flex-direction: column; align-items: center; padding: 5px 2px 4px; background: rgba(0,0,0,.4); border: 1px solid #000; box-shadow: inset 0 0 0 1px rgba(160,132,82,.18); color: #d6ccb6; cursor: pointer; } .cx-sk.on { box-shadow: inset 0 0 0 1px rgba(232,197,106,.9); background: rgba(80,60,30,.5); } .cx-sk .ico { width: 40px; height: 40px; } .cx-sk b { font-size: 11.5px; font-weight: 700; max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .cx-sk i { font-style: normal; font-size: 10.5px; color: #ffd36a; }
.cx-card.of .cx-di, .cx-ihd.of .cx-bico, .cx-ofg .of .cx-di { box-shadow: inset 0 0 0 2px #b08d4c, inset 0 0 0 3px #3a2a12, 0 0 0 1px #000; } .cx-ofl.of b { color: #d9b978; } .dlg .cx-ofd { margin: 6px 0 0; font-size: 12.5px; color: #c9a866; } .dlg .cx-ofr { margin: 8px 0 0; display: flex; align-items: center; gap: 10px; font-size: 12.5px; color: #d6ccb6; } .cx-ofr .btn { flex: none; } .cx-ofh { min-height: 0; }
.cx-ofg { display: grid; grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); gap: 4px; } .cx-ofg button { padding: 7px 3px 5px; display: flex; flex-direction: column; align-items: center; gap: 3px; background: rgba(0,0,0,.35); border: 0; box-shadow: inset 0 0 0 1px rgba(160,132,82,.18); color: #d6ccb6; cursor: pointer; } .cx-ofg button:hover { background: rgba(80,60,30,.35); } .cx-ofg .cx-di { width: 50px; height: 50px; } .cx-ofg .cx-di .ico { width: 44px; height: 44px; } .cx-ofg button:not(.of) .ico { opacity: .62; } .cx-ofg i { font-style: normal; font-size: 11.5px; max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .cx-ofg small { font-size: 10.5px; color: #a89c84; } .cx-ofg .of small { color: #c9a866; }
.cx-ask { position: absolute; inset: 0; z-index: 5; display: grid; place-items: center; background: rgba(4,3,2,.72); } .cx-ask > div { width: min(380px, 92%); padding: 14px; background: linear-gradient(#1d1813, #0e0b09); box-shadow: 0 0 0 1px #000, inset 0 0 0 1px rgba(160,132,82,.55), 0 12px 40px #000; } .cx-ask .kv { margin: 8px 0; } .cx-ask .no { color: #e07a62; }
.cx-jk { display: flex; align-items: center; gap: 12px; margin: 8px 0; padding: 8px 12px 8px 8px; background: rgba(0,0,0,.4); box-shadow: inset 0 0 0 1px rgba(160,132,82,.3); } .cx-jk .btn { flex: none; min-width: 84px; } .cx-jt { flex: 1; min-width: 0; height: 28px; display: flex; align-items: center; } .cx-jk.on .cx-jt { cursor: pointer; } .cx-jt u { display: block; width: 100%; height: 5px; background: #0a0807; box-shadow: 0 0 0 1px #000, inset 0 1px 2px #000, 0 1px 0 1px rgba(160,132,82,.18); text-decoration: none; } .cx-jt i { display: block; width: 0; height: 100%; background: linear-gradient(#c9793f, #8a3e1c); } .cx-jk em { flex: none; min-width: 84px; text-align: right; font: 600 12.5px "Noto Sans KR", sans-serif; font-style: normal; font-variant-numeric: tabular-nums; color: #d6ccb6; }
.cx-jh { display: flex; flex-wrap: wrap; gap: 2px 12px; } .cx-jh b { color: #e8d9b4; } .cx-song.air i { color: #ffb088; } .cx-song.far img, .cx-art.far img { filter: saturate(.45) brightness(.62); }
@media (max-width: 660px) { .cx-tabs img, .cx-tabs .ico { display: none; } .cx-tabs button { gap: 0; padding: 0 2px; } }
@media (max-height: 460px) {
  .dlg.cxd { width: 97vw; height: 96vh; padding: 0 10px 8px; } .cx-top { margin: 4px -6px 5px; padding: 6px 48px 6px 10px; min-height: 0; } .cx-ti b { font-size: 16px; } .cx-ti span { display: none; } .cx-cls button { gap: 4px; padding: 0 4px; }
  .cx-tabs { margin-bottom: 5px; } .cx-tabs button { height: 32px; font-size: 12px; gap: 5px; } .cx-tabs img, .cx-tabs .ico { width: 22px; height: 22px; }
  .cx-body, .cx-body.cx-story { grid-template-columns: 210px 1fr; gap: 7px; } .cx-card { min-height: 42px; padding: 3px 5px; } .cx-th { width: 34px; height: 34px; } .cx-ch { min-height: 50px; } .cx-cht { width: 66px; height: 38px; } .cx-ch b { font-size: 12px; }
  .cx-bgm .cx-art img { aspect-ratio: auto; height: 172px; object-position: 50% 55%; } .cx-jk { margin: 5px 0; padding: 4px 10px 4px 5px; } .cx-jk .btn { min-width: 72px; } .cx-bgm .cx-desc { padding: 5px 9px; font-size: 12.5px; line-height: 1.55; } .cx-bgm .cx-jh { margin: 4px 0 0; }
  .cx-hero { height: 170px; } .cx-ht b { font-size: 17px; } .cx-stats { grid-template-columns: repeat(4, 1fr); } .cx-stats span { padding: 3px 6px; } .cx-stats b { font-size: 12.5px; }
  .cx-bico { width: 62px; height: 62px; } .cx-bico .ico, .cx-bico svg { width: 52px; height: 52px; } .cx-art b { font-size: 17px; } .cx-bc { width: 140px; } .cx-bimg { height: 96px; }
  .cx-cls button { font-size: 11.5px; } .cx-skg { grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); } .cx-sk .ico { width: 32px; height: 32px; } .cx-sk b { font-size: 10.5px; } }
`; document.head.appendChild(ST);
// ---- data ----
const W = () => G.WORLD || null;
let MON = null, BOSSES = null, IDX = null, ZOF = null;
function build() {
  ZOF = {}; const w = W(); const byName = {};
  if (w && w.was) { const F = (w.zones.find(z => z.k === 0 && !z.m && z.hi) || {}).n || '옛터'; for (const k in OLD) OLD[k] = F; FLOOR.boss = F;   /* the first town stands elsewhere now ("was"): the grounds that lay round it are one field with a name of its own */
    CH[0].z = [...new Set(CH[0].z.filter(n => w.zones.some(z => z.n === n)).concat(F))]; CH[0].p = CH0; }
  CHS = null; if (w && w.bosses) { const Z = w.zones.filter(z => z.k === 0 && z.m && z.lv > 0 && !z.lk), rg = w.region, c = CHN[rg]; for (const k in FLOOR) { const b = w.bosses.find(b => b[0] === k), z = b && G.zoneAt && G.zoneAt(b[1], b[2]); if (b && w.nomark && REGION.noMark(w, b[1], b[2])) continue;   /* a floor of a region (region.js): its name is the one written above */
    FLOOR[k] = b ? (z && z.n) || rg || '' : SHUT; }
    if (c) { Object.assign(CH[0], c, { z: [...new Set(Z.map(z => z.n))], dg: [], old: 0, boss: w.bosses.map(b => b[0]).filter(k => MT[k]), lv: `${Math.min(...Z.map(z => z.lv))} ~ ${Math.max(...Z.map(z => z.hi || z.lv + 4))}` }); CHS = [0]; } }
  if (w) for (const z of w.zones) for (const k of z.m || []) (ZOF[k] = ZOF[k] || []).push(z);
  if (w) for (const f of w.fauna || []) if (MT[f[0]] && MT[f[0]].ani && !ZOF[f[0]]) ZOF[f[0]] = [];   /* the animals have places of their own, in no ground's list */
  const keys = Object.keys(ZOF); for (const k of keys) if (MT[k]) byName[MT[k].name] = k;
  for (const [mk, list] of Object.entries(G.OLDT ? SPAWN_MIX || {} : {})) for (const k of new Set(list)) if (MT[k] && !byName[MT[k].name]) { byName[MT[k].name] = k; (ZOF[k] = ZOF[k] || []).push({ n: OLD[mk] || '바람결 영지', lv: MT[k].lv, k: 0, old: 1 }); }
    else if (MT[k] && byName[MT[k].name] !== k && OLD[mk]) { const kk = byName[MT[k].name], L = ZOF[kk] || (ZOF[kk] = []); if (!L.some(z => z.n === OLD[mk])) L.push({ n: OLD[mk], lv: MT[k].lv, k: 0, old: 1 }); }
  MON = Object.values(byName).filter(k => MT[k] && !MT[k].boss).sort((a, b) => MT[a].lv - MT[b].lv || MT[a].name.localeCompare(MT[b].name));
  BOSSES = Object.keys(FLOOR).filter(k => MT[k] && (bossIn(k) || !(w && w.bosses) && G.bossLk && G.bossLk(k))   /* a world that says which bosses stand in it (world.json) shows no others */).sort((a, b) => MT[a].lv - MT[b].lv);
  IDX = {}; for (const k of MON.concat(BOSSES)) for (const r of rows(k)) if (r.ids) for (const id of r.ids) (IDX[id] = IDX[id] || []).push({ k, p: r.p / r.ids.length, n: r.n });
  for (const id in IDX) IDX[id].sort((a, b) => MT[a.k].lv - MT[b.k].lv);
  crBuild();
}
/* some monster of the game gives it, though perhaps none on the land that is open */
let AD = null; const anyDrop = id => { if (!AD) { AD = new Set(); for (const L of Object.values(DROP).map(d => d[2]).concat(Object.values(BOSSDROP))) for (const d of L) if (d && d[0]) { if (d[0][0] === '@') (DPOOL[d[0].slice(1)] || []).forEach(i => AD.add(i)); else AD.add(d[0]); } for (const L of Object.values(XDROP)) for (const d of L) AD.add(d[0]); for (const [k] of DUNG) AD.add('cp_' + k); } return AD.has(id); };
const dropT = k => BOSSDROP[k] ? [0, 1, BOSSDROP[k]] : DROP[k] || DROP[(MT[k] || {}).drop] || DROP.w01;
// one monster's table as the game rolls it (loot): chance as written; pools split evenly among their pieces
function rows(k) { const T = MT[k], D = dropT(k), R = [], put = (ids, p, n, lab, pool) => { ids = ids.filter(id => IT[id]); if (ids.length && p > 0) R.push({ ids, p: Math.min(1, p), n, lab, pool }); };
  for (const d of D[2]) { if (!d || !d[0]) continue; const key = d[0], p = d[1] >= 1 ? 1 : d[1], n = d[2] ? [d[2], d[3]] : [1, 1];
    if (key === '$') R.push({ gold: 1, p: Math.min(1, p), n: (n[0] >= 20 ? [150, 400] : [40, 200]).map(v => Math.round(v * (T.gd ? T.gd[4] : GLVM(T)))), lab: '루엔 주머니' });
    else if (key === '@s') put(['tp_home', 'tp_rand'], p, n, '주문서 (귀환 · 순간이동 중 하나)');
    else if (key === '@z') put(['bless', 'holy'], p, n, '주문서 (축복 · 신성한 갑옷 중 하나)');
    else if (key === '@e') put(['scrW', 'scrA'], p, n, '강화 주문서 (무기 · 방어구 중 하나)');
    else if (key === '@b') put(['pc', 'ph', 'pw'], p, n, '물약 (용기 · 사냥꾼 · 지혜 중)');
    else if (key[0] === '@') put(DPOOL[key.slice(1)] || [], p, n, '무작위 장비', key.slice(1));
    else put([key], p, n); }
  for (const [b, m] of G.LBF ? G.LBF.L : []) if (m === k || G.LBF.b.includes(k)) put([b], 1e-5, [1, 1]);   /* 전설 기술서: the week of the whole realm (server lbook.js); it stands with the rest, and like the rest without a number */
  for (const [id, c, n] of XDROP[k] || []) put([id], c, [n || 1, n || 1]);
  if (markDrop(T)) put(['tp_mark'], MARKP, [1, 1]); for (const [d, n] of DUNG) if ((FLOOR[k] || '').startsWith(n) || (ZOF[k] || []).some(z => z.n.startsWith(n))) put(['cp_' + d], cpRate(), [1, 1]);   /* 축순 · 그 던전의 나침반 부품 */
  // same single item twice (a table entry and a boss extra) → one row
  const out = []; for (const r of R) { const o = r.ids && r.ids.length === 1 && !r.lab && out.find(x => x.ids && x.ids.length === 1 && !x.lab && x.ids[0] === r.ids[0]); if (o) o.p = Math.min(1, o.p + r.p); else out.push(r); }
  return out.map((r, i) => (r.i = i, r)).sort((a, b) => (b.p >= 1) - (a.p >= 1) || a.i - b.i); }   /* 확정 보상이 먼저, 나머지는 표의 순서대로 (확률은 보여 주지 않는다) */
function goldOf(k) { const T = MT[k]; if (T.gd) return T.gd[0] > 0 ? { p: Math.min(1, T.gd[0]), a: T.gd[5], b: Math.round(Math.min(T.gd[3], T.gd[2])) } : null; const R = T.boss && goldC(T) ? [1, 250, 400] : GOLDR[goldC(T)]; const lm = GLVM(T); return R ? { p: R[0], a: Math.max(20, Math.round(R[1] * lm)), b: Math.round(Math.min(GOLDMAX, R[2]) * lm) } : null; }
const SURE = '<em class="cx-sure">확정</em>';
const nRng = n => n && (n[0] !== 1 || n[1] !== 1) ? (n[0] === n[1] ? ` ×${n[0]}` : ` ×${n[0]}~${n[1]}`) : '';
// where it lives: field zones as they are, dungeon floors folded into '<dungeon> 1~3층'
const ZLK = z => G.zLock && !z.old && G.zLock(z) ? 1 : 0;
function zonesOf(k) { const L = ZOF[k] || [], f = [], dg = {};
  for (const z of L) { const m = z.k === 4 && /^(.*) (\d+)층$/.exec(z.n); if (m) (dg[m[1]] = dg[m[1]] || []).push(+m[2]); else if (!f.some(x => x.n === z.n)) f.push({ n: z.n, lv: z.lv, old: z.old, lk: ZLK(z) }); if (m && ZLK(z)) (dg['!' + m[1]] = dg['!' + m[1]] || []).push(+m[2]); }
  return f.concat(Object.entries(dg).filter(([n]) => n[0] !== '!').map(([n, F]) => { const LK = dg['!' + n] || [], lk = LK.length >= new Set(F).size ? 1 : 0, part = !lk && LK.length ? ` (${Math.min(...LK)}층부터 준비 중)` : ''; F = [...new Set(F)].sort((a, b) => a - b); return { n: n + ' ' + (F.length > 1 && F[F.length - 1] - F[0] === F.length - 1 ? F[0] + '~' + F[F.length - 1] : F.join('·')) + '층' + part, dg: 1, lk }; })); }
const ITK = { all: '전체', wpn: '무기', arm: '방어구', acc: '장신구', book: '스킬북', use: '소모품', mat: '재료' };
let BK0 = null; const baseBk = () => BK0 || (BK0 = new Set(Object.values(SKD).flat().filter(s => s.bk && s.src === 'base').map(s => s.bk)));
let BK = null; const bookSet = () => BK || (BK = new Set(Object.values(SKD).flat().map(s => s.bk).filter(Boolean)));
const itCat = (id, it) => bookSet().has(id) ? 'book' : it.k === 'wpn' ? 'wpn' : it.acc ? 'acc' : KNAME[it.k] ? 'arm' : it.k === 'mat' ? 'mat' : 'use';
/* the 「아이템」 page shows what the owner put on it, in that order (control room: 백과사전). A thing that is not on it still has its name and picture where a monster drops it, and leads nowhere */
const items = () => G.BOOK.filter(id => IT[id] && IT[id].n), inBook = id => G.BOOK.includes(id);

// ---- pictures ----
// borrowed models (T.tint: another monster's model painted over) get the same paint as in the field: applied once on a canvas, kept as a blob URL
const TC = {};
function mimg(k, cls, kind) { const T = MT[k], src = AV(`mobs/${T.spr}/${kind || 'full'}.webp`); if (!T.tint) return `<img class="${cls}" src="${src}" alt="" loading="lazy" draggable="false">`;
  const tk = src + JSON.stringify(T.tint); if (TC[tk] && TC[tk] !== 1) return `<img class="${cls}" src="${TC[tk]}" alt="" draggable="false">`;
  return `<img class="${cls} cx-tn" data-tk="${esc(k)}|${kind || 'full'}" src="${src}" alt="" loading="lazy" draggable="false" style="visibility:hidden">`; }
function tintPass(root) { for (const im of root.querySelectorAll('img.cx-tn')) { const [k, kind] = im.dataset.tk.split('|'), T = MT[k], src = im.getAttribute('src'), tk = src + JSON.stringify(T.tint);
  const go = () => { if (!im.naturalWidth) return; const c = document.createElement('canvas'), w = c.width = im.naturalWidth, h = c.height = im.naturalHeight, x = c.getContext('2d'); for (let i = 0; i < 5; i++) x.drawImage(im, 0, 0);
    for (const [op, col, al] of T.tint) { x.globalCompositeOperation = op; x.globalAlpha = al; x.fillStyle = col; x.fillRect(0, 0, w, h); } x.globalAlpha = 1; x.globalCompositeOperation = 'destination-in'; x.drawImage(im, 0, 0);
    c.toBlob(b => { if (!b) { im.style.visibility = ''; return; } const u = URL.createObjectURL(b); TC[tk] = u; im.classList.remove('cx-tn'); im.removeAttribute('loading'); im.src = u; im.style.visibility = ''; }, 'image/webp', 0.9); };
  im.classList.remove('cx-tn'); if (im.complete && im.naturalWidth) go(); else im.addEventListener('load', go, { once: true }); } }
const art = n => AV(`codex/${n}.webp`);
// 음악: every piece of the game (rpg/snd/bgm, server/src/song.js), to be listened to in the book. [file, name, where it is heard, the town it belongs to, picture, seconds, what is told of it]
const SONG = [
  ['title', '잊힌 왕국', '시작 화면', '', 'm_title', 252, '문을 나서기 전에 흐르는 곡. 이 왕국의 이름을 기억하는 사람은 이제 얼마 남지 않았다.'],
  ['town_harben', '안개 걷힌 아침', '하르벤 마을', '하르벤 마을', 'm_harben', 163, '밤새 낀 안개가 물러가면 대장간에 불이 붙고, 우물가에 사람이 하나둘 모인다.'],
  ['field', '옛 숲의 속삭임', '사냥터와 들길', '', 'c1', 212, '바람이 불면 나무들이 먼저 안다. 길을 벗어난 사람은 그 소리를 듣고도 돌아보지 않는 편이 낫다.'],
  ['battle', '그림자 사냥', '싸우는 동안', '', 'm_battle', 199, '칼을 뽑는 순간부터 상대가 쓰러질 때까지 이어진다. 누가 누구를 쫓는지는 끝나 봐야 안다.'],
  ['dungeon', '묘실의 메아리', '지하 묘실 1층 ~ 5층', '', 'm_dungeon', 246, '내려간 발소리는 하나인데 돌아오는 소리는 여럿이다.'],
  ['town_grad', '모닥불 곁에서', '그라드 야영지', '그라드 야영지', 'c2', 181, '천막 사이로 장작 타는 소리가 들린다. 먼 길을 온 사람들은 여기서 서로 이름을 묻지 않는다.'],
  ['town_nebel', '호수에 뜬 등불', '네벨 마을', '네벨 마을', 'c4', 287, '물 위에 켜 둔 등불은 돌아오지 않은 배를 위한 것이다.'],
  ['town_seria', '왕의 길', '왕도 세리아', '왕도 세리아', 'cov', 247, '행렬이 지나던 큰길. 성벽은 해마다 높아지는데, 돌바닥의 바퀴 자국은 그대로 남아 있다.'],
  ['town_veska', '칼 가는 밤', '베스카 마을', '베스카 마을', 'c6', 172, '불탄 마을에서 살아남은 이들이 모였다. 해가 지면 집집마다 숫돌 소리가 들린다.'],
  ['town_tarn', '마지막 망루', '타른 전초기지', '타른 전초기지', 'c7', 158, '망루의 불이 꺼지면 다음은 이 땅의 차례다. 그래서 아무도 먼저 잠들지 않는다.']];
const JK = { n: null, at: -1e9, T: 0, h: 0, told: '', was: 0 }, mss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`, songShut = s => !!s[3] && !(((G.WORLD || {}).zones || []).some(z => z.n === s[3])), heardN = id => JK.n ? `조회수 ${fmt(JK.n[id] || 0)}` : '';
function jkSee() { if (!OFR.on() || performance.now() - JK.at < 20000) return; JK.at = performance.now(); OFR.op('bgsee', {}).then(r => { if (r && r.r) { JK.n = r.r.n; jkDraw(); } }, () => {}); }
const songCard = s => `<button class="cx-card cx-ch cx-song${s[0] === CX.sel.bgm ? ' on' : ''}${songShut(s) ? ' far' : ''}" data-a="cxs_${s[0]}" data-song="${s[0]}"><img class="cx-cht" src="${art(s[4])}" alt="" loading="lazy"><span><b>${esc(s[1])}</b><i></i></span></button>`;
const songDet = s => `<div class="cx-art${songShut(s) ? ' far' : ''}"><img src="${art(s[4])}" alt=""><div><small>${esc(s[2])}</small><b>${esc(s[1])}</b></div></div>
  <div class="cx-jk" data-jk="${s[0]}"><button class="btn pri" data-a="cxj_${s[0]}"></button><div class="cx-jt"><u><i></i></u></div><em></em></div>
  <div class="cx-desc">${esc(s[6])}</div>
  <p class="hint cx-jh"><b></b>${songShut(s) ? '<span>아직 길이 열리지 않은 곳의 곡입니다.</span>' : ''}${SND.bgmOff && SND.bgmOff() ? '<span>설정에서 배경 음악을 꺼 두었어도 여기서는 들립니다.</span>' : ''}</p>`;
/* what is heard now goes on the page without making it anew: the button, the line, the time, the mark in the list */
function jkDraw() { const a = SND.jukeAt && SND.jukeAt(), b = document.querySelector('.cx-jk'); for (const c of document.querySelectorAll('.cx-song')) { const s = SONG.find(q => q[0] === c.dataset.song), on = !!a && a.id === s[0], i = c.querySelector('i'), t = on ? '듣는 중' : [heardN(s[0]), s[2]].filter(Boolean).join(' · '); c.classList.toggle('air', on); if (i.textContent !== t) i.textContent = t; }
  if (!b) return; const s = SONG.find(q => q[0] === b.dataset.jk), on = !!a && a.id === s[0], d = on && a.d || s[5], t = on ? Math.min(a.t, d) : 0, B = b.querySelector('button'), say = !on ? '듣기' : '멈추기'; if (B.textContent !== say) B.textContent = say; b.classList.toggle('on', on); b.querySelector('.cx-jt i').style.width = (t / d * 100).toFixed(2) + '%'; b.querySelector('em').textContent = on && !a.on && !(a.t > 0) ? '불러오는 중' : mss(t) + ' / ' + mss(d); const h = document.querySelector('.cx-jh b'); if (h && h.textContent !== heardN(s[0])) h.textContent = heardN(s[0]); }
/* while a piece is on: every quarter of a second. Shut the book, and the music of the place comes back. Ten seconds of listening are told to the server, once */
function jkTick() { const a = SND.jukeAt(), open = $('modal').classList.contains('on') && !!document.querySelector('.cx-body'); if (a && !open) SND.juke(null); if (!a || !open) { clearInterval(JK.T); JK.T = 0; if (open) jkDraw(); return; }
  if (a.on) { const n = performance.now(); JK.h += Math.min(500, n - JK.was); JK.was = n; if (JK.h >= 10000 && !JK.told) { JK.told = a.id; if (OFR.on()) OFR.op('bgplay', { id: a.id }).then(r => { if (r && r.r) { JK.n = r.r.n; jkDraw(); } }, () => {}); } } else JK.was = performance.now(); jkDraw(); }
function jkPlay(id) { const a = SND.jukeAt && SND.jukeAt(); if (!SND.juke) return; if (a && a.id === id) { SND.juke(null); jkDraw(); return; } if (!SND.juke(id)) { OFR.toast('소리가 아직 켜지지 않았습니다. 화면을 한 번 누른 뒤 다시 눌러 주세요'); return; } JK.h = 0; JK.told = ''; JK.was = performance.now(); if (!JK.T) JK.T = setInterval(jkTick, 250); jkDraw(); }
const lzI = id => iIcon(id).replace('<img ', '<img loading="lazy" ');   /* the long lists fetch only the icons in sight */
const big = id => `<span class="cx-bico">${iIcon(id)}</span>`;

// ---- views ----
const lvTag = T => `<em class="cx-lv">Lv${T.lv}</em>`;
function mobCard(k, on) { const T = MT[k], z = zonesOf(k)[0]; return `<button class="cx-card${on ? ' on' : ''}" data-a="cxs_${k}" data-n="${esc(T.name)}">${mimg(k, 'cx-th', 'port')}<span><b>${esc(T.name)}</b><i>${lvTag(T)}${T.ani ? '<em class="cx-an">동물</em>' : ''}${T.ani && ALORE[k] ? esc(ALORE[k][0]) : z ? esc(z.n) : ''}</i></span></button>`; }
const rsp = re => { const s = Math.round(re * 3.3 + 6); return s >= 120 ? `약 ${Math.round(s / 60)}분` : `약 ${s}초`; };   /* how long it really takes on the average: the table's number x 3 x (0.8 ~ 1.4), and 6 seconds lying there */
function statsHtml(k) { const T = MT[k], rd = G.raidOf ? G.raidOf(k) : null, dk = rd ? rd.dm : 1, lo = (T.dmg[0] + T.dmg[2]) * dk, hi = (T.dmg[0] * T.dmg[1] + T.dmg[2]) * dk, g = goldOf(k);   /* rd: a boss is a fight for many (the server game's numbers) */
  return `<div class="cx-stats">${[['레벨', T.lv], ['HP', fmt(rd ? rd.hp : T.hp)]].concat(rd ? [['권장 인원', rd.n + '명 이상'], ['HP 회복', '초당 ' + fmt(rd.rg)]] : []).concat([['방어 (AC)', T.ac], ['마법 저항', Math.round(mobMag({ type: k }).mr)], ['공격', `${lo}~${hi}`], ['경험치', T.exp ? fmt(Math.round(T.exp * (T.tank || 1))) : '없음'], ['성향', T.ani ? '달아남' : T.aggro ? '선공' : '비선공'], ['루엔', g ? `${g.a}~${g.b}` : '없음'], [BOSS_HR[k] ? '출몰' : '재등장', BOSS_HR[k] ? `하루 ${BOSS_HR[k].length}번 · ${BOSS_HR[k].map(h => h + '시').join(' · ')} 무렵` : T.ani ? '약 3~5분' : rsp(T.re)]]).concat(MDB[k] ? [['디버프 마법', MDB[k].map(d => `${DBF[d].n} (${DBF[d].d} · ${DBF[d].dur}초)`).join(' · ')]] : []).map(([a, b]) => `<span><small>${a}</small><b>${b}</b></span>`).join('')}</div>${rd ? `<p class="cx-raid">혼자서는 잡을 수 없는 우두머리입니다. 한 사람이 입힐 수 있는 피해에는 한도가 있고(초당 ${rd.c}), 우두머리는 싸우는 내내 그보다 빠르게 회복합니다. ${rd.min}명보다 적게 덤비면 분노해 더 세게 치고, 넣는 피해보다 빠르게 회복해 절대 쓰러지지 않으며, ${(G.BTECH || {})[k] ? '' : '8초마다 둘레를 휩쓸고, '}${rd.enr / 60}분 안에 쓰러뜨리지 못하면 광폭화합니다.${(G.BTECH || {})[k] ? ' 멀리 선 사람은 사슬 갈고리로 끌어오고, 가까이 선 사람들은 도끼로 크게 내리찍습니다. 둘 다 바닥에 먼저 드러나니, 그때 비켜서면 맞지 않습니다.' : ''} 제자리에서 너무 멀어지면 돌아가며 체력을 되찾고, 우두머리가 닿을 수 없는 자리에서는 공격이 통하지 않습니다. 제 몫을 한 사람은 모두 경험치를 받습니다. 전리품과 루엔은 쓰러진 자리 바닥에 떨어지며, 혈맹원의 피해를 더해 가장 많이 준 혈맹이 30초 동안 먼저 주울 수 있고(혈맹이 없는 사람은 혼자 준 피해로 견줍니다) 그 뒤로는 누구나 주울 수 있습니다. 5분이 지나면 사라집니다.</p>` : ''}`; }
/* 속성: what this monster is, what beats it and what it bears well. EWHY: why, where it is not plain to see */
const EWHY = { h_barnacle: '돌처럼 굳은 껍질 덩어리라 땅 속성입니다.', x_ratman: '바람 부는 언덕을 누비는 발 빠른 척후라 바람 속성입니다.' }, eN = () => ELEM.N || {};
function elHtml(k) { const T = MT[k], d = T.elt | 0, N = eN(), up = d ? ELEM.BEATS.indexOf(d) : 0, dn = d ? ELEM.BEATS[d] : 0, L = []; const chip = (i, t) => `<span>${elIcon(i)}${t}</span>`;
  if (up && N.up) L.push(chip(up, `약점 · ${ELEM.NAME[up]} 마법 +${N.up}%`)); if (dn && N.down) L.push(chip(dn, `내성 · ${ELEM.NAME[dn]} 마법 −${N.down}%`)); if (T.sil && N.sil) L.push(chip(5, `약점 · 은 무기 +${N.sil}%`));
  return `<h5>속성</h5><div class="cx-chips cx-elc">${chip(d, d ? ELEM.NAME[d] + ' 속성' : '무속성')}${L.join('')}<span>${T.big ? '몸집 큼' : '몸집 작음'}</span></div>${EWHY[k] && d === ELEM.T0[k][0] ? `<p class="hint">${EWHY[k]}</p>` : ''}`; }
/* the four elements in their ring, each arrow from the one that wins to the one it beats, and the rules in words */
const ELRULE = () => { const N = eN(), P = [[2, 110, 34], [1, 196, 110], [4, 110, 186], [3, 24, 110]], arc = a => { const q = (a * Math.PI) / 180, p = b => [110 + 80 * Math.cos(b), 110 + 80 * Math.sin(b)].map(n => n.toFixed(1)).join(' '); return `<path d="M${p(q)}A80 80 0 0 1 ${p(q + 0.72)}" marker-end="url(#cxAr)"/>`; };
  return `<h5>속성</h5><div class="cx-ring"><svg viewBox="0 0 220 220"><defs><marker id="cxAr" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10L3 5z" fill="#c9a25e"/></marker></defs><g fill="none" stroke="#c9a25e" stroke-width="2.4">${[-69, 21, 111, 201].map(arc).join('')}</g></svg>${P.map(([i, x, y]) => `<span style="left:${x / 2.2}%;top:${y / 2.2}%">${elIcon(i, 'l')}<b>${ELEM.NAME[i]}</b></span>`).join('')}</div>
  <p class="hint">· 물은 불을, 불은 땅을, 땅은 바람을, 바람은 물을 이깁니다. 화살표가 가리키는 쪽이 지는 속성입니다.</p>
  <p class="hint">· 이기는 속성의 마법은 피해가 ${N.up}% 늘고 숫자에 「약점」이 붙습니다. 지는 속성의 마법은 ${N.down}% 줄고 「내성」이 붙습니다. 같은 속성과 무속성은 그대로입니다.</p>
  <p class="hint">· 속성은 마법에만 있습니다. 마법사의 모든 공격 마법과 지팡이 공격(불), 드루이드의 쏜 랜스와 루트 스파이크(땅), 검에 새긴 마법이 그렇습니다. 무기로 치거나 쏘는 공격과 소환수에는 속성이 없습니다.</p>
  <p class="hint">· 이름 오른쪽에 은빛 칼이 있는 몬스터는 은 무기에 약합니다. 은 무기로 치거나, 은 무기를 들고 마법을 쓰면 피해가 ${N.sil}% 늘어납니다. 속성과 은은 서로 더해집니다.</p>
  <p class="hint">· 속성 방어는 몬스터와 다른 모험가의 마법 피해를 한 단계에 ${N.def}%씩 줄입니다. 같은 속성은 ${ELEM.TOP}단계까지만 셉니다.</p>
  <p class="hint">· 훈련용 허수아비는 무속성입니다.</p>`; };
function dropHtml(k) { const R = rows(k), g = goldOf(k);
  const row = r => { if (r.gold) return `<div class="cx-dr"><span class="cx-di"><img class="ico" src="${AV('icons/gold.webp')}" alt=""></span><b>${r.lab}<small>${r.n[0]}~${r.n[1]} 루엔</small></b></div>`;
    if (r.ids.length === 1) { const id = r.ids[0]; const mt = IT[id].k === 'mat', go = mt || inBook(id); return `<${go ? 'button' : 'div'} class="cx-dr"${go ? ` data-a="${mt ? 'cxgo_craft_m:' : 'cxgo_item_'}${id}"` : ''}><span class="cx-di">${iIcon(id)}</span><b>${esc(IT[id].n)}${nRng(r.n)}<small>${esc(ITK[itCat(id, IT[id])])}${r.lab ? ' · ' + esc(r.lab) : ''}</small></b>${r.p >= 1 ? SURE : ''}</${go ? 'button' : 'div'}>`; }
    return `<div class="cx-dr cx-pool"><span class="cx-di">${iIcon(r.ids[0])}</span><b>${esc(r.lab)}${nRng(r.n)}<small>${r.ids.length}가지 중 하나</small></b><span class="cx-strip">${r.ids.map(id => `<button${inBook(id) ? ` data-a="cxgo_item_${id}"` : ' class="no"'} title="${esc(IT[id].n)}">${iIcon(id)}</button>`).join('')}</span></div>`; };
  return `<h5>주는 물건</h5><div class="cx-drops">${g ? `<div class="cx-dr"><span class="cx-di"><img class="ico" src="${AV('icons/gold.webp')}" alt=""></span><b>루엔<small>${g.a}~${g.b} 루엔</small></b>${g.p >= 1 ? SURE : ''}</div>` : ''}${R.map(row).join('') || '<p class="hint">떨어뜨리는 물건이 없습니다.</p>'}</div>`; }
const zoneChips = k => { const Z = zonesOf(k); return Z.length ? `<div class="cx-chips">${Z.map(z => `<span class="${z.dg ? 'dg' : ''}">${z.dg ? '던전 · ' : ''}${esc(z.n)}${z.lk ? ' <small>준비 중</small>' : z.lv ? ` <small>Lv${z.lv}~</small>` : ''}</span>`).join('')}</div>` : ''; };
function mobDet(k, boss) { const T = MT[k];
  return `<div class="cx-hero${boss ? ' boss' : ''}">${mimg(k, 'cx-full')}<div class="cx-ht"><b>${esc(T.name)}</b><span>${lvTag(T)}${boss ? '<em class="cx-bs">우두머리</em>' : T.ani ? '<em class="cx-an">동물</em>' : ''}${T.tank > 1 ? '<em class="cx-tk">거대</em>' : ''}</span></div></div>
    ${boss ? `<p class="cx-lore">${esc(ntm(BLORE[k]) || '')}</p><h5>출현 장소</h5><div class="cx-chips"><span class="dg">${esc(FLOOR[k])}${G.bossLk && G.bossLk(k) ? ' <small>준비 중</small>' : ''}</span></div>` : T.ani && ALORE[k] ? `<p class="cx-lore">${esc(ntm(nt(ALORE[k][1])))}</p><p class="hint">들짐승입니다. 맞아도 덤비지 않고 달아납니다. 재료만 주며, 자동 사냥에서는 건너뜁니다.</p><h5>사는 곳</h5><div class="cx-chips"><span>${esc(ALORE[k][0])}</span></div>` : `${MLORE[k] ? `<p class="cx-lore">${esc(ntm(MLORE[k]))}</p>` : ''}<h5>출몰 지역</h5>${zoneChips(k) || '<p class="hint">정해진 사냥터가 없습니다.</p>'}`}
    ${statsHtml(k)}${elHtml(k)}${dropHtml(k)}`; }
const srcHtml = (src, id) => `<div class="cx-src">${src.map(s => { const T = MT[s.k], z = T.boss ? FLOOR[s.k] : T.ani ? '동물 · ' + (ALORE[s.k] || [''])[0] : (zonesOf(s.k).map(z => z.n).filter((D => n => !D || n.startsWith(D[1]))(DUNG.find(d => 'cp_' + d[0] === id))).slice(0, 3).join(' · ')); return `<button class="cx-sr" data-a="cxgo_${T.boss ? 'boss' : 'mob'}_${s.k}">${mimg(s.k, 'cx-th', 'port')}<span><b>${esc(T.name)} ${lvTag(T)}</b><i>${esc(z || '')}</i></span></button>`; }).join('')}</div>`;
/* 전설급: where it comes from, said once; the monsters that have it among their usual spoils follow as for any other thing */
const lgSrc = id => { const F = G.LGF; if (!G.lgN(id) || IT[id].use === 'learn' || !F.f && !F.b.length) return ''; return `<h5>전설급</h5>${F.f ? '<p class="hint">하르벤 들길과 풀숲 비탈, 폐허 묘지와 지하 묘실의 몬스터가 아주 드물게 줍니다.</p>' : ''}${F.b.length ? `<p class="hint">우두머리도 이따금 떨어뜨립니다: ${F.b.map(k => esc(MT[k].name)).join(', ')}</p>` : ''}`; };
// ---- 사냥터 쪽과 바치기: one thing and some 루엔 are given to the book and its place turns gold (server/src/offer.js). The server says which things a ground has and what it costs; nothing here counts but what it answered
const OFR = G.OFR || { on: () => false, s: () => ({}), gold: () => 0, bag: () => [0, 0, false], say: {} };   /* a page opened before this file was renewed has none */
const OF = { P: null, c: 0, at: -1e9, busy: 0, ld: 0, bad: 0, ask: null, see: null }, ofHas = id => ((OFR.s() || {}).i || []).includes(id);
const ofCan = id => OFR.on() && IT[id] && ['wpn', 'arm', 'acc', 'mat'].includes(itCat(id, IT[id])) && !G.lgN(id) && !/^(c_|pet_|cp_|cmp_)/.test(id);
const ofAgain = () => { if (!$('modal').classList.contains('on') || !document.querySelector('.cx-body') || /^(INPUT|TEXTAREA)$/.test((document.activeElement || {}).nodeName)) return; const L = $('cxL'), D = $('cxD'), a = L && L.scrollTop, b = D && D.scrollTop; openDlg('codex'); if ($('cxL')) $('cxL').scrollTop = a || 0; if ($('cxD')) $('cxD').scrollTop = b || 0; };
function ofLoad(now) { if (!OFR.on() || OF.ld || !now && performance.now() - OF.at < (OF.bad ? 5000 : 20000)) return; OF.at = performance.now(); OF.ld = 1; const no = () => { OF.ld = 0; OF.bad = 1; if (!OF.P) ofAgain(); };
  OFR.op('ofsee', {}).then(r => { if (r.err) return no(); OF.ld = 0; const was = JSON.stringify([OF.P, OF.c, OF.bad]); OF.P = r.r.P; OF.c = r.r.c; OF.bad = 0; if (was !== JSON.stringify([OF.P, OF.c, 0])) ofAgain(); }, no); }
const ofN = p => p[2].filter(ofHas).length;
const ofBtn = id => { if (!ofCan(id)) return ''; if (ofHas(id)) return '<p class="cx-ofd">도감에 바쳤습니다</p>'; if (!OF.P) return ''; const [n, all, worn] = OFR.bag(id), why = n ? '' : all ? OFR.say.of_en : worn ? OFR.say.of_worn : OFR.say.of_none;
  return `<p class="cx-ofr"><button class="btn${n ? ' pri' : ' off'}" data-a="cxo_ask_${id}">바치기</button><span>${n ? `물건 하나와 ${fmt(OF.c)} 루엔 · 가방에 ${fmt(n)}개` : esc(why)}</span></p>`; };
const ofAsk = () => { const id = OF.ask; if (!id || !IT[id]) return ''; const g = OFR.gold(), left = g - OF.c, ok = left >= 0; return `<div class="cx-ask"><div><div class="cx-ihd">${big(id)}<div><b>${esc(IT[id].n)}</b><span>도감에 하나를 바칩니다</span></div></div>
  <div class="kv"><div><span>내는 루엔</span><b>${fmt(OF.c)}</b></div><div><span>${ok ? '바친 뒤 남는 루엔' : '가진 루엔'}</span><b${ok ? '' : ' class="no"'}>${fmt(ok ? left : g)}</b></div></div>
  <p class="hint">${ok ? '바친 물건과 루엔은 돌아오지 않습니다. 능력치는 오르지 않고, 이 물건의 칸이 금테로 남습니다.' : '루엔이 부족합니다.'}</p><div class="row">${ok ? `<button class="btn pri" data-a="cxo_yes_${id}">바친다</button>` : ''}<button class="btn" data-a="cxo_no">그만둔다</button></div></div></div>`; };
const ofPage = p => { const n = ofN(p), full = p[3] || n >= p[2].length; return `<div class="cx-ihd cx-ofh"><div><b>${esc(p[0])}</b><span>Lv ${p[1]}부터 · ${n} / ${p[2].length}${full ? ' · 채움' : ''}</span></div></div>
  <p class="hint">${full ? '이 쪽을 모두 채웠습니다. 내 정보의 「이름 테두리」에서 골라 두를 수 있습니다.' : '이 땅의 몬스터가 주는 물건입니다. 모두 바치면 이름 테두리 하나를 얻습니다.'}</p>
  <div class="cx-ofg">${p[2].filter(id => IT[id]).map(id => { const on = ofHas(id), h = OFR.bag(id)[0]; return `<button class="${on ? 'of' : ''}" data-a="cxo_see_${id}"><span class="cx-di">${iIcon(id)}</span><i>${esc(IT[id].n)}</i><small>${on ? '바침' : h ? '가방에 ' + fmt(h) : '&nbsp;'}</small></button>`; }).join('')}</div>${OF.see && p[2].includes(OF.see) ? `<div class="cx-ofs"><h5>${esc(IT[OF.see].n)}</h5>${ofBtn(OF.see)}${(IDX[OF.see] || []).length ? srcHtml(IDX[OF.see], OF.see) : ''}</div>` : ''}`; };
async function ofGive(id) { if (OF.busy) return; OF.busy = 1; const r = await OFR.op('offer', { id, c: OF.c }); OF.busy = 0; OF.ask = null; OF.cl = performance.now(); if (r.err) { if (r.err === 'price') ofLoad(1); OFR.err(r); ofAgain(); return; }
  SND.ui('open'); OFR.log(`[도감] ${IT[id].n}${IT[id].n ? ' 하나를' : ''} 바쳤습니다 · 루엔 ${fmt(r.r.c)}`); for (const n of r.r.full || []) { const p = (OF.P || []).find(p => p[0] === n); if (p) p[3] = 1; OFR.toast(`「${n}」 쪽을 모두 채웠습니다`); OFR.log(`[도감] 「${n}」 쪽을 모두 채웠습니다. 내 정보에서 이름 테두리를 고를 수 있습니다.`); } ofAgain(); }
function itemDet(id) { const it = IT[id], src = IDX[id] || [], rc = RC[id], use = USE[id];
  return `<div class="cx-ihd${ofHas(id) ? ' of' : ''}">${big(id)}<div><b class="${G.lgN(id)}">${esc(it.n)}</b><span>${G.lgN(id) ? '전설급 · ' : ''}${esc(ITK[itCat(id, it)])}${it.k && KNAME[it.k] && it.k !== 'wpn' ? ' · ' + KNAME[it.k] : ''}</span></div></div>
    <div class="cx-desc">${idesc(it)}</div>${ofBtn(id)}${it.pr && (SHOP_USE.includes(id) || it.use === 'learn' || !it.use && !it.st) ? `<p class="cx-shop"><img class="ico" src="${AV('icons/gold.webp')}" alt=""> 상점 판매 ${fmt(it.pr)} 루엔${it.tw ? ` · ${esc(townOf(it.tw, 'shop'))} 상인` : ' · 모든 마을 상인'}</p>` : ''}
    ${rc ? `<p class="cx-shop cx-mk">제작 · ${WHO[rc[0][0]]} · ${rc[0].slice(4).map(([m, n]) => esc(IT[m].n) + ' ×' + n).join(', ')} · 수수료 ${rc[0][3] ? fmt(rc[0][3]) + ' 루엔' : '없음'} <button class="btn" data-a="cxgo_craft_${id}">제작 탭에서 보기</button></p>` : ''}
    ${use ? `<h5>쓰는 곳 <small>${use.length}가지</small></h5><div class="cx-chips">${use.map(u => `<button class="cx-chip" data-a="cxgo_craft_${u}">${esc(IT[u].n)}</button>`).join('')}</div>` : ''}
    ${lgSrc(id)}${G.lgN(id) && IT[id].use !== 'learn' && !src.length ? '' : src.length ? `<h5>주는 몬스터 <small>${src.length}종</small></h5>` + srcHtml(src, id)
      : !canGet(id) && !baseBk().has(id) && anyDrop(id) ? `<h5>주는 몬스터</h5><p class="hint">이 물건은 ${FARLAND}.</p>` : `<p class="hint">${it.pr ? '몬스터는 떨어뜨리지 않고, 상점에서 살 수 있습니다.' : rc ? '몬스터가 떨어뜨리지 않고, 제작으로 만듭니다.' : baseBk().has(id) ? '처음부터 주어지는 스킬의 책이라 몬스터가 떨어뜨리지 않습니다.' : bookSet().has(id) || it.k === 'mat' ? '' : '몬스터가 떨어뜨리지 않는 물건입니다 (보상 · 상점 등).'}</p>`.replace('<p class="hint"></p>', '<h5>주는 몬스터</h5><p class="hint">아직 구할 수 없는 물건입니다.</p>')}`; }   /* a drop-only thing (a skill book, a material) no monster gives yet: 준비 중, never an empty place */
// ---- 제작 탭: 제작품 → 장인 · 수수료 · 재료, 재료를 누르면 얻는 곳과 쓰는 곳 (확률은 보여 주지 않는다). 게임의 제작 화면과 같은 RCP를 읽는다
const WHO = new Proxy({ smith: '대장장이', tailor: '재봉사', jeweler: '세공사' }, { get: (t, k) => t[k] || k !== 'off' && G.npcName(k) || '' }), CRK = { all: '전체', wpn: '무기', arm: '방어구', acc: '장신구', arr: '화살', mid: '재료 업그레이드', etc: '물약 · 도구' };
let RC = {}, USE = {};
function crBuild() { RC = {}; USE = {}; for (const r of RCP || []) { if (!WHO[r[0]] || !IT[r[2]]) continue; (RC[r[2]] = RC[r[2]] || []).push(r); for (const [m] of r.slice(4)) { const L = USE[m] = USE[m] || []; if (!L.includes(r[2])) L.push(r[2]); } } }
const crCat = id => { const c = itCat(id, IT[id]); return c === 'wpn' || c === 'arm' || c === 'acc' ? c : IT[id].ar ? 'arr' : c === 'mat' ? 'mid' : 'etc'; };
const crList = () => Object.keys(RC).sort((a, b) => Object.keys(CRK).indexOf(crCat(a)) - Object.keys(CRK).indexOf(crCat(b)) || RC[a][0][3] - RC[b][0][3] || IT[a].n.localeCompare(IT[b].n));
const isMid = m => RC[m] && !IDX[m];   /* 몬스터가 주지 않고 만들어야만 하는 재료 (주괴 · 무두질 가죽) */
function crRaw(id, n, acc, dep) { const r = RC[id][0]; n /= r.n; acc.fee += r[3] * n; for (const [m, q] of r.slice(4)) { if (isMid(m) && (dep || 0) < 4) crRaw(m, q * n, acc, (dep || 0) + 1); else acc.m[m] = (acc.m[m] || 0) + q * n; } return acc; }
const matRow = ([m, n]) => `<button class="cx-dr" data-a="cxgo_craft_m:${m}"><span class="cx-di">${iIcon(m)}</span><b>${esc(IT[m].n)}<small>${isMid(m) ? '중간 재료 · ' + RC[m][0].slice(4).map(([x, q]) => esc(IT[x].n) + ' ×' + q).join(', ') + ' · 수수료 ' + fmt(RC[m][0][3]) : IDX[m] ? '몬스터가 줍니다' : RC[m] ? '제작' : canGet(m) ? '재료' : FARLAND}</small></b><em>×${n}</em></button>`;
/* 제작품의 레벨대: Lv1~40 제작품은 구성안의 국민템 시기(Lv15~25 · Lv30~40) 그대로. 그 밖의 것(중간 재료, Lv41 이상 장비)은 재료를 주는 몬스터로 구한다 —
   재료마다 가장 낮은 레벨의 몬스터를 찾고, 그중 가장 높은 것이 속한 구간 (그 구간에 가야 재료가 다 모인다) */
const CRB = {}; for (const id of 'sw_kobold bw_harpy st_crystal ar_web ar_wolf ar_chain nk_tooth rg_hunter er_sap ar_fur'.split(' ')) CRB[id] = 'Lv 15~25';
for (const id of 'rg_guard ar_steel hm_steel gl_steel bt_steel sd_steel bw_orc ar_ranger ck_ranger sh_ranger st_silver ar_shroud rg_mana ar_bear bl_bear gl_bear bl_warrior sw_orc ax_orc st_orc'.split(' ')) CRB[id] = 'Lv 30~40';
function crBand(id) { let lv = 0; for (const m in crRaw(id, 1, { m: {}, fee: 0 }).m) { const src = IDX[m]; if (src && src.length) lv = Math.max(lv, MT[src[0].k].lv || 1); else if (!canGet(m)) return ''; }   /* a material from a land not open yet: no levels, the written ones neither */
  if (CRB[id] !== undefined) return CRB[id];
  return CRB[id] = !lv ? '' : lv > 60 ? 'Lv 61 이상' : `Lv ${Math.floor((lv - 1) / 10) * 10 + 1}~${Math.floor((lv - 1) / 10) * 10 + 10}`; }
function craftDet(id) { const it = IT[id], W2 = RC[id], raw = crRaw(id, W2[0].n, { m: {}, fee: 0 }), deep = W2[0].slice(4).some(([m]) => isMid(m));
  return `<div class="cx-ihd">${big(id)}<div><b class="${G.lgN(id)}">${esc(it.n)}</b><span>${CRK[crCat(id)]} · 제작${crBand(id) ? ' · ' + crBand(id) : ''}</span></div></div>
    ${W2.map((r, i) => `<h5>만드는 법${W2.length > 1 ? ' ' + (i + 1) : ''} <small>${WHO[r[0]]} · ${r[1] && TWN[r[1]] ? esc(townOf(TWN[r[1]], r[0])) : '모든 마을'}${r.n > 1 ? ` · 한 번에 ${fmt(r.n)}개` : ''}</small></h5><div class="cx-drops"><div class="cx-dr"><span class="cx-di"><img class="ico" src="${AV('icons/gold.webp')}" alt=""></span><b>수수료${r[3] ? `<small>${WHO[r[0]]}에게 냅니다</small></b><em>${fmt(r[3])} 루엔` : '</b><em>없음'}</em></div>${r.slice(4).map(matRow).join('')}</div>`).join('')}
    ${deep ? `<h5>처음부터 모으면 <small>중간 재료를 풀어서</small></h5><div class="cx-chips">${Object.entries(raw.m).map(([m, n]) => `<button class="cx-chip" data-a="cxgo_craft_m:${m}">${esc(IT[m].n)} ×${fmt(Math.ceil(n - 1e-9))}</button>`).join('')}<span class="tw">수수료 합계 ${fmt(Math.ceil(raw.fee - 1e-9))} 루엔</span></div>` : ''}
    ${it.pr ? `<p class="cx-shop"><img class="ico" src="${AV('icons/gold.webp')}" alt=""> 상점에서도 팝니다 · ${fmt(it.pr)} 루엔${it.tw ? ` · ${esc(townOf(it.tw, 'shop'))} 상인` : ''}</p>` : ''}
    ${inBook(id) ? `<div class="row"><button class="btn" data-a="cxgo_item_${id}">아이템 탭에서 보기</button></div>` : ''}`; }
function matDet(id) { const it = IT[id], src = IDX[id] || [], use = USE[id] || [];
  return `<div class="cx-ihd">${big(id)}<div><b>${esc(it.n)}</b><span>재료</span></div></div>
    <h5>얻는 곳 <small>${src.length ? '몬스터 ' + src.length + '종' : ''}</small></h5>${src.length ? srcHtml(src, id) : ''}
    ${RC[id] ? `<div class="cx-drops"><button class="cx-dr" data-a="cxgo_craft_${id}"><span class="cx-di">${iIcon(id)}</span><b>제작으로 만듭니다<small>${WHO[RC[id][0][0]]} · ${RC[id][0].slice(4).map(([x, q]) => esc(IT[x].n) + ' ×' + q).join(', ')}</small></b><em>만드는 법</em></button></div>` : ''}
    ${!src.length && !RC[id] ? canGet(id) ? '<p class="hint">지금은 얻을 수 없습니다.</p>' : `<p class="hint">이 재료는 ${FARLAND}.</p>` : ''}
    <h5>쓰는 곳 <small>${use.length ? use.length + '가지' : ''}</small></h5>${use.length ? `<div class="cx-drops">${use.map(u => `<button class="cx-dr" data-a="cxgo_craft_${u}"><span class="cx-di">${iIcon(u)}</span><b>${esc(IT[u].n)}<small>${CRK[crCat(u)]} · ${WHO[RC[u][0][0]]}</small></b><em>×${(RC[u].map(r => r.slice(4).find(([m]) => m === id)).find(Boolean) || [0, 1])[1]}</em></button>`).join('')}</div>` : '<p class="hint">이 재료를 쓰는 제작법이 없습니다.</p>'}`; }
const CLS3 = [['knight', '기사', 'knight_m'], ['archer', '레인저', 'archer_f'], ['druid', '드루이드', 'druid_m'], ['mage', '마법사', 'mage_f']];   /* the druid's skills lie in the archers' book of the code (job 'd') and have a page of their own here */
const clsK = s => s.job === 'd' ? 'druid' : s.cls, clsL = c => (SKD[c === 'druid' ? 'archer' : c] || []).filter(s => clsK(s) === c && !s.hold);
const DRUIDX = s => `<h5>드루이드의 소환과 치유</h5>
  <p class="hint">· 드루이드는 지팡이를 들고 싸우며 일반 공격이 없습니다. 쏜 랜스와 루트 스파이크, 그리고 소환수로 사냥합니다.</p>
  ${s.k !== '소환' ? `<p class="hint">· 함께 부를 수 있는 소환수: ${G.PETCAP.map(([lv, n]) => `Lv${lv}부터 ${n}마리`).join(', ')}. 같은 소환수는 한 마리만 부릅니다.</p>` : ''}
  <p class="hint">· 소환수는 곁의 다른 모험가에게도 보입니다.</p>
  <p class="hint">· 치유와 버프는 다른 모험가를 누르고 쓰면 그 사람에게 들어갑니다. 치유량은 레벨과 주문력을 따라 커집니다. 주문력은 WIS와 지팡이가 올려 줍니다.</p>
  <p class="hint">· 드루이드가 낀 장비의 INT는 WIS로 칩니다.</p>`;
const elOf = s => { const e = skEl(s); return e ? [['속성', elIcon(e) + ELEM.NAME[e]]] : []; };
const CXGR = s => (G.SKGR || [])[s.gr] || '일반';
function skFrom(s) { if (s.src === 'base') return `기본 스킬입니다. 책 없이 처음부터 가집니다.`; const bn = ((SKBOOK || {})[s.cls] || '스킬북');
  if (s.src === 'shop' && s.bk && IT[s.bk]) return `「${bn}: ${s.n}」 · 마을 상인이 ${fmt(IT[s.bk].pr || 0)} 루엔에 팝니다.`;
  if (s.bk && !s.auto && !IDX[s.bk] && !canGet(s.bk)) return `「${bn}: ${s.n}」 · 상점에는 없고 ${FARLAND}.`;
  const who = s.bk && IDX[s.bk] ? [...new Set(IDX[s.bk].map(x => MT[x.k].name))].slice(0, 4).join(', ') : ''; return s.auto ? `「${bn}: ${s.n}」 · 상점에는 없고 등급에 맞는 사냥터의 몬스터와 우두머리가 떨어뜨립니다.` : `「${bn}: ${s.n}」 · 상점에는 없고 ${who || '정해진 몬스터'}에게서 나옵니다.`; }
function skDet(s) { const ca = CLS3.find(c => c[0] === clsK(s)); return `<div class="cx-ihd cx-skh" style="background-image:linear-gradient(90deg, rgba(12,10,8,.96) 40%, rgba(12,10,8,.35)), url(${AV(`chars/art/${ca[2]}.webp`)})">${`<span class="cx-bico">${ICO(s.ic)}</span>`}<div><b>${esc(s.n)}${s.add ? ' <em class="cx-el">비전</em>' : ''}</b><span>${ca[1]} · ${esc(s.k)} · ${(G.SKGR || [])[s.gr] || '일반'} 등급${skSpk(s) ? ` · 주문력 1당 +${skSpk(s)}%` : ''}</span></div></div>
  <div class="cx-stats">${[['등급', CXGR(s)]].concat(elOf(s), [['소모', s.pas ? '없음' : s.hp ? 'HP ' + s.hp : 'MP ' + (s.mp != null ? s.mp : s.mp0)], ['재사용', s.pas ? '없음' : s.cd ? s.cd + '초' : '없음'], ['지속', s.pas ? '늘 적용' : s.sb ? s.sb + '초' : '없음']]).map(([a, b]) => `<span><small>${a}</small><b>${b}</b></span>`).join('')}</div>
  <div class="cx-desc">${esc(skTx(s.d))}</div>${petInfo ? petInfo(s.id) : ''}<h5>배우는 방법</h5><p class="cx-how">${s.bk && IT[s.bk] ? `<span class="cx-di">${iIcon(s.bk)}</span>` : ''}${esc(skFrom(s))}</p>${s.job === 'd' ? DRUIDX(s) : ''}`; }
function storyDet(i) { const c = CH[i], w = W(), mobs = [], seen = new Set();
  if (w) for (const z of w.zones) { const base = z.n.replace(/ \d+층$/, ''); if (c.z.includes(z.n) || (c.dg || []).includes(base)) for (const k of z.m || []) if (MT[k] && !seen.has(MT[k].name)) { seen.add(MT[k].name); mobs.push(k); } }
  if (c.old) for (const k of MON) if ((ZOF[k] || []).some(z => z.old) && !seen.has(MT[k].name)) { seen.add(MT[k].name); mobs.push(k); }
  mobs.sort((a, b) => MT[a].lv - MT[b].lv);
  return `<div class="cx-art"><img src="${art('c' + (i + 1))}" alt=""><div><small>권장 레벨 ${c.lv}</small><b>${esc(ntm(c.t))}</b></div></div>${c.p.map(t => `<p class="cx-lore">${esc(ntm(t))}</p>`).join('')}
    <h5>지역</h5><div class="cx-chips">${c.town.map(t => `<span class="tw">마을 · ${esc(t)}</span>`).join('')}${c.z.map(t => `<span>${esc(t)}</span>`).join('')}${(c.dg || []).map(t => `<span class="dg">던전 · ${esc(t)}</span>`).join('')}</div>
    ${c.boss.some(k => BOSSES.includes(k)) ? `<h5>우두머리</h5><div class="cx-bossr">${c.boss.filter(k => BOSSES.includes(k)).map(k => `<button class="cx-bc" data-a="cxgo_boss_${k}">${mimg(k, 'cx-bimg')}<b>${esc(MT[k].name)}</b><i>Lv${MT[k].lv} · ${esc(FLOOR[k])}</i></button>`).join('')}</div>` : ''}
    ${mobs.length ? `<h5>만나는 몬스터 <small>${mobs.length}종</small></h5><div class="cx-mobs">${mobs.map(k => `<button data-a="cxgo_mob_${k}" title="${esc(MT[k].name)}">${mimg(k, 'cx-th', 'port')}<i>${esc(MT[k].name)}</i></button>`).join('')}</div>` : ''}${i === 0 && MON.some(k => MT[k].ani) ? `<h5>들의 동물</h5><div class="cx-mobs">${MON.filter(k => MT[k].ani).map(k => `<button data-a="cxgo_mob_${k}" title="${esc(MT[k].name)}">${mimg(k, 'cx-th', 'port')}<i>${esc(MT[k].name)}</i></button>`).join('')}</div>` : ''}${i === 0 ? GROW() + ptRule() + PVRULE() : ''}`; }

window.cdxAgain = () => { MON = null; AD = null; BK0 = null; };   /* what drops or what the shop asks has changed: read anew when it is opened next */
window.cdxHtml = function () { if (!MON) build(); if (!$('modal').classList.contains('on') || !document.querySelector('.cx-body')) OF.ask = OF.see = null; ofLoad(); if (CX.tab === 'land' && !OFR.on()) CX.tab = 'item'; const t = CX.tab, q = CX.q;
  let list = '', det = '', bar = '';
  const search = ph => `<label class="cx-q"><svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6" fill="none" stroke="#a08452" stroke-width="2"/><path d="M15 15l5 5" stroke="#a08452" stroke-width="2.2" stroke-linecap="round"/></svg><input id="cxQ" placeholder="${ph}" value="${esc(q)}" autocomplete="off"></label>`;
  if (t === 'story') { if (CHS && !CHS.includes(CX.sel.story)) CX.sel.story = CHS[0]; list = CH.map((c, i) => CHS && !CHS.includes(i) ? '' : `<button class="cx-card cx-ch${i === CX.sel.story ? ' on' : ''}" data-a="cxs_${i}"><img class="cx-cht" src="${art('c' + (i + 1))}" alt="" loading="lazy"><span><b>${esc(ntm(c.t))}</b><i>Lv ${c.lv}</i></span></button>`).join(''); det = storyDet(CX.sel.story); }
  else if (t === 'mob') { const c = CX.cat.mob, L = MON.filter(k => c === 'all' || (c === 'an') === !!MT[k].ani && (c === 'an' || (c === 'dg') === zonesOf(k).some(z => z.dg))); if (!L.includes(CX.sel.mob)) CX.sel.mob = L[0];
    bar = `<div class="cx-cats">${[['all', '전체'], ['fd', '필드'], ['dg', '던전'], ['an', '동물'], ['el', '속성']].filter(([k]) => k !== 'an' && k !== 'dg' || MON.some(m => k === 'an' ? MT[m].ani : zonesOf(m).some(z => z.dg))).map(([k, n]) => `<button class="${c === k ? 'on' : ''}" data-a="cxc_${k}">${n}</button>`).join('')}</div>${c === 'el' ? '' : search('몬스터 이름')}`;
    list = L.map(k => mobCard(k, k === CX.sel.mob)).join(''); det = CX.sel.mob ? mobDet(CX.sel.mob) : '';
    if (c === 'el') { const G4 = [2, 1, 4, 3, 0], e = CX.sel.elt == null ? 2 : CX.sel.elt; list = G4.map(i => `<button class="cx-card${i === e ? ' on' : ''}" data-a="cxe_${i}"><span class="cx-di">${elIcon(i, 'l')}</span><span><b>${i ? ELEM.NAME[i] + ' 속성' : '무속성'}</b><i>몬스터 ${new Set(MON.filter(k => (MT[k].elt | 0) === i).map(k => MT[k].name)).size}종</i></span></button>`).join('');
      det = ELRULE() + `<h5>${e ? ELEM.NAME[e] + ' 속성' : '무속성'} 몬스터</h5><div class="cx-mobs">${MON.filter((k, i, A) => (MT[k].elt | 0) === e && A.findIndex(q => MT[q].name === MT[k].name) === i).map(k => `<button data-a="cxgo_mob_${k}" title="${esc(MT[k].name)}">${mimg(k, 'cx-th', 'port')}<i>${esc(MT[k].name)}</i></button>`).join('')}</div>`; } }
  else if (t === 'boss') { if (!BOSSES.includes(CX.sel.boss)) CX.sel.boss = BOSSES[0]; list = BOSSES.map(k => `<button class="cx-card cx-bcard${k === CX.sel.boss ? ' on' : ''}" data-a="cxs_${k}">${mimg(k, 'cx-th', 'port')}<span><b>${esc(MT[k].name)}</b><i>${lvTag(MT[k])}${esc(FLOOR[k])}</i></span></button>`).join(''); det = CX.sel.boss ? mobDet(CX.sel.boss, 1) : '<p class="hint">아직 열린 우두머리가 없습니다.</p>'; }
  else if (t === 'item') { const A = items(), has = new Set(A.map(id => itCat(id, IT[id]))); if (!has.has(CX.cat.item)) CX.cat.item = 'all'; const c = CX.cat.item, L = A.filter(id => c === 'all' || itCat(id, IT[id]) === c); if (!L.includes(CX.sel.item)) CX.sel.item = L[0];
    bar = A.length ? `<div class="cx-cats">${Object.entries(ITK).filter(([k]) => k === 'all' || has.has(k)).map(([k, n]) => `<button class="${c === k ? 'on' : ''}" data-a="cxc_${k}">${n}</button>`).join('')}</div>${search('아이템 이름')}` : '';
    list = L.map(id => `<button class="cx-card cx-it${id === CX.sel.item ? ' on' : ''}${ofHas(id) ? ' of' : ''}" data-a="cxs_${id}" data-n="${esc(IT[id].n)}"><span class="cx-di">${lzI(id)}</span><span><b class="${G.lgN(id)}">${esc(IT[id].n)}</b><i>${esc(ITK[itCat(id, IT[id])])}${IDX[id] ? ` · 주는 몬스터 ${IDX[id].length}종` : ''}</i></span></button>`).join(''); det = CX.sel.item ? itemDet(CX.sel.item) : '<p class="hint cx-no">아직 실린 아이템이 없습니다.</p>'; }
  else if (t === 'skill') { const c = CX.cat.skill || (G.DRU ? 'druid' : SKD[G.CID] ? G.CID : 'knight'); CX.cat.skill = c; const L = clsL(c); if (!L.some(s => s.id === CX.sel.skill)) CX.sel.skill = L[0].id;
    bar = `<div class="cx-cls">${CLS3.map(([k, n, a]) => `<button class="${c === k ? 'on' : ''}" data-a="cxc_${k}"><img src="${AV(`chars/art/${a}_face.webp`)}" alt="">${n}</button>`).join('')}</div>`;
    const grp = c === 'druid' ? [['공격', /공격/], ['치유', /치유/], ['강화와 방어', /강화|방어|생존/], ['소환', /소환/]].map(([n, r]) => [n, s => r.test(s.k)]) : [['', () => 1]];
    list = grp.map(([n, f]) => { const S1 = L.filter(f); return S1.length ? (n ? `<div class="cx-gh">${n}</div>` : '') + `<div class="cx-skg">${S1.map(s => `<button class="cx-sk${s.id === CX.sel.skill ? ' on' : ''}" data-a="cxs_${s.id}">${ICO(s.ic)}<b>${esc(s.n)}</b><i>${CXGR(s)}</i></button>`).join('')}</div>` : ''; }).join('');
    det = skDet(L.find(s => s.id === CX.sel.skill)); }
  else if (t === 'craft') { const c = CX.cat.craft || 'all', L = crList().filter(id => c === 'all' || crCat(id) === c), cur = CX.sel.craft; if (!cur || (cur.slice(0, 2) === 'm:' ? !IT[cur.slice(2)] : !L.includes(cur))) CX.sel.craft = L[0];
    bar = `<div class="cx-cats">${Object.entries(CRK).map(([k, n]) => `<button class="${c === k ? 'on' : ''}" data-a="cxc_${k}">${n}</button>`).join('')}</div>${search('제작품 · 재료 이름')}`;
    list = L.map(id => `<button class="cx-card cx-it${id === CX.sel.craft ? ' on' : ''}" data-a="cxs_${id}" data-n="${esc(IT[id].n + ' ' + RC[id].map(r => r.slice(4).map(([m]) => IT[m].n).join(' ')).join(' '))}"><span class="cx-di">${lzI(id)}</span><span><b class="${G.lgN(id)}">${esc(IT[id].n)}</b><i>${WHO[RC[id][0][0]]} · ${CRK[crCat(id)]}${crBand(id) ? ' · ' + crBand(id) : ''}</i></span></button>`).join('');
    det = CX.sel.craft ? (CX.sel.craft.slice(0, 2) === 'm:' ? matDet(CX.sel.craft.slice(2)) : craftDet(CX.sel.craft)) : ''; }
  else if (t === 'land') { const L = OF.P || []; if (!L.some(p => p[0] === CX.sel.land)) CX.sel.land = L.length ? L[0][0] : ''; list = L.map(p => { const n = ofN(p), full = p[3] || n >= p[2].length; return `<button class="cx-card cx-ofl${p[0] === CX.sel.land ? ' on' : ''}${full ? ' of' : ''}" data-a="cxs_${esc(p[0])}"><span><b>${esc(p[0])}</b><i>Lv ${p[1]}부터 · ${full ? '채움' : `${n} / ${p[2].length}`}</i></span></button>`; }).join(''); const p = L.find(p => p[0] === CX.sel.land); det = p ? ofPage(p) : `<p class="hint cx-no">${OF.P ? '아직 열린 사냥터가 없습니다.' : OF.bad && !OF.ld ? '불러오지 못했습니다. 잠시 뒤 다시 눌러 주세요.' : '불러오는 중입니다.'}</p>${!OF.P && OF.bad && !OF.ld ? '<div class="row"><button class="btn" data-a="cxo_load_">다시 불러오기</button></div>' : ''}`; }
  else if (t === 'bgm') { jkSee(); const s = SONG.find(q => q[0] === CX.sel.bgm) || SONG[0]; list = SONG.map(songCard).join(''); det = songDet(s); }
  CX.det = det;
  const TABS = [['story', '시나리오', art('cov')], ['item', '아이템', null, 'scrW'], ['land', '사냥터', null, 'm_hide'], ['craft', '제작', null, 'i_steel'], ['mob', '몬스터', null, null, 'wolf_grey'], ['boss', '우두머리', null, null, 'dreadfang'], ['skill', '스킬', null, null, null, 'skill_bash'], ['bgm', '음악', null, null, null, 'skill_warcry']];
  return `<div class="cx-top"><div class="cx-ti"><b>드라엔 백과사전</b><span>보고 들은 것을 적어 둔 책</span></div></div>
  <div class="cx-tabs">${TABS.filter(q => q[0] === 'land' ? OFR.on() : q[0] !== 'boss' || BOSSES.length).map(([k, n, im, it, mob, ic]) => `<button class="${k === t ? 'on' : ''}" data-a="cxt_${k}">${im ? `<img src="${im}" alt="">` : it ? iIcon(it) : mob ? `<img src="${AV(`mobs/${mob}/port.webp`)}" alt="">` : ICO(ic)}<b>${n}</b></button>`).join('')}</div>
  <div class="cx-body cx-${t}"><div class="cx-side">${bar}<div class="cx-list" id="cxL">${list}</div></div><div class="cx-det" id="cxD">${det}</div></div>${ofAsk()}
  <button class="x" data-a="close" aria-label="닫기">✕</button>`; };
// what a level gives besides HP and MP (index.html LVSP), and what the stronger grounds ask for
const GROW = () => { const [n, k, top] = G.LVSP || [10, 0.05, 7], p = Math.round(k * 100); return `<h5>레벨과 빠르기</h5>
  <p class="hint">· ${n}레벨마다 기사와 레인저는 공격이, 마법사와 드루이드는 스킬을 쓰는 동작이 ${p}%씩 빨라집니다. Lv${n * top}에 모두 ${p * top}%입니다.</p>
  <p class="hint">· 물약과 버프의 공격 속도는 여기에 더해집니다. 스킬을 쓰는 동작은 레벨로만 빨라집니다.</p>
  <p class="hint">· 마법사의 파이어볼과 드루이드의 쏜 랜스는 재사용 시간도 같은 만큼 짧아집니다. 다른 스킬의 재사용 시간은 그대로입니다.</p>
  <p class="hint">· Lv20부터의 사냥터는 무기 +7, 방어구 +4를 갖춘 모험가에게 알맞습니다.</p>`; };
// 파티 (서버 게임에서만; 수치는 서버가 알려 준 값: server/shared/party.json)
const ptRule = () => { const r = Object.assign({ max: 8, range: 40, expBonus: 0.04, graceSec: 120 }, G.ptRu ? G.ptRu() : {}), b = Math.round(r.expBonus * 100); return `<h5>파티</h5>
  <p class="hint">· 최대 ${r.max}명이 함께합니다. 왼쪽 위 「파티」를 누르거나 다른 모험가를 눌러 초대합니다. 채팅창에 <b>/초대 이름</b>을 적어도 됩니다. 초대한 사람이 파티장이 되고, 파티장만 초대하고 내보낼 수 있습니다.</p>
  <p class="hint">· 쓰러뜨린 몬스터에게서 ${r.range}m 안에 살아 있는 파티원끼리 경험치를 나눕니다. ${r.expPower === 0 ? '모두 똑같이 나눕니다.' : '레벨이 높을수록 더 많이 받습니다.'}${b > 0 ? ` 나누는 사람이 한 명 늘 때마다 전체 경험치가 ${b}%씩 더해집니다.` : ''}</p>
  <p class="hint">· 자동 분배: 루엔은 똑같이 나누고, 아이템은 무작위로 한 명에게 갑니다. 잡은 사람이 갖기: 가장 큰 피해를 준 사람이 모두 가집니다. 파티를 맺을 때 고르며, 맺은 뒤에는 바꿀 수 없습니다.</p>
  <p class="hint">· 우두머리는 파티와 상관없습니다. 저마다 입힌 피해로 경험치를 받고, 전리품은 혈맹원의 피해를 더해 가장 많이 준 혈맹이 먼저 줍습니다. 혈맹이 없는 사람은 혼자 준 피해로 견줍니다.</p>
  <p class="hint">· 같은 파티원은 서로 공격할 수 없습니다. 파티원끼리만 보는 말은 <b>/파티 할 말</b>로 보냅니다. 파티장이 떠나면 먼저 들어온 사람이 파티장이 되고, 접속이 끊겨도 ${Math.round(r.graceSec / 60)}분 안에 돌아오면 자리가 남아 있습니다.</p>`; };
// 모험가끼리의 싸움과 성향 (서버 게임에서만; 규칙과 수치는 서버가 판정한다: server/src/pvp.js). 첫 장 끝에 싣는다
const PVRULE = () => `<h5>모험가끼리의 싸움과 성향</h5>
  <p class="hint">· 마을과 안전 지역에서는 싸울 수 없습니다. Lv15 이하는 공격할 수도 공격받을 수도 없습니다. 같은 혈맹원과 파티원도 공격할 수 없습니다.</p>
${((W() || {}).towns || []).filter(T => T.duel).map(T => `  <p class="hint">· 대련장: ${esc(T.n)}에는 모험가끼리 겨루는 대련장이 있습니다. 둘 다 그 안에 있으면 레벨과 혈맹에 상관없이 겨룰 수 있고, 같은 파티원은 공격할 수 없습니다. 쓰러져도 경험치와 물건, 성향을 잃지 않으며, 잠시 뒤 대련장 밖에서 HP가 가득 찬 채 일어납니다.</p>\n`).join('')}  <p class="hint">· 다른 모험가는 직접 지정해야만 공격됩니다. 상대를 누른 뒤 「공격」을 누르거나(PC는 Ctrl + 클릭), 그 상태에서 스킬을 씁니다. 범위 스킬이 지정하지 않은 모험가에게 번지지 않습니다.</p>
  <p class="hint">· 성향은 0에서 시작합니다. 몬스터를 사냥하면 조금씩 오르고(라우풀), 먼저 공격하지 않은 모험가를 쓰러뜨리면 크게 내려가 0 아래(카오틱)가 됩니다.</p>
  <p class="hint">· 이름 색: 먼저 공격한 모험가는 한동안 <b style="color:#c98bff">보라색</b>, 카오틱은 <b style="color:#ff7463">붉은색</b>, 라우풀은 <b style="color:#83b8ff">푸른색</b>입니다. 붉은색과 푸른색은 성향이 0에서 멀어질수록 짙어집니다. 보라색·붉은색 이름은 누가 공격해도 성향이 내려가지 않습니다.</p>
  <p class="hint">· 쓰러지면(몬스터에게 쓰러져도) 가방이나 몸에 지닌 물건 하나를 그 자리에 떨어뜨릴 수 있습니다. 캐시 상점 물건처럼 남에게 넘길 수 없는 물건은 떨어지지 않습니다. 카오틱은 반드시 떨어뜨립니다. 성향이 0 이상이면 낮은 확률로 떨어뜨리며, 성향이 높을수록 확률이 줄어 최대(32767)에 이르면 떨어뜨리지 않습니다. Lv15 이하는 떨어뜨리지 않습니다.</p>
  <p class="hint">· 쓰러지면 경험치도 잃습니다(현재 레벨에 필요한 경험치 기준): 성향 0 이상 5%, 카오틱 10%, 성향이 바닥(-32767)이면 15%. 레벨이 내려가지는 않으며, Lv15 이하는 잃지 않습니다.</p>`;
window.cdxPost = function (d) { tintPass(d); if (CX.tab === 'bgm') jkDraw(); if (CX.q) filt(d); const on = d.querySelector('.cx-list .on'); if (on && CX.scroll) { on.scrollIntoView({ block: 'nearest' }); CX.scroll = 0; } };
function filt(d) { const q = CX.q.trim(); for (const c of d.querySelectorAll('.cx-list .cx-card')) c.style.display = !q || (c.dataset.n || '').indexOf(q) >= 0 ? '' : 'none'; }
window.cdxAct = function (k) { if (performance.now() - (OF.cl || -1e9) < 450) return;   /* a press too many on the question: nothing behind it takes it */
  if (k.startsWith('cxt_')) { CX.tab = k.slice(4); CX.q = ''; SND.ui('click'); const d = $('dlg').querySelector('.cx-list'); if (d) d.scrollTop = 0; }
  else if (k.startsWith('cxo_')) { const [, w, ...r] = k.split('_'), id = r.join('_'); SND.ui('click'); if (w === 'load') { ofLoad(1); ofAgain(); return; } if (w === 'yes') { if (OF.ask === id) ofGive(id); return; } if (w === 'see') { OF.see = id; } else if (w === 'no') { OF.ask = null; OF.cl = performance.now(); } else { if (ofHas(id)) return; if (!OFR.bag(id)[0]) { const [, a, e] = OFR.bag(id); OFR.toast(OFR.say[a ? 'of_en' : e ? 'of_worn' : 'of_none']); return; } OF.ask = id; } ofAgain(); if (w === 'see') { const s = document.querySelector('.cx-ofs'); if (s) s.scrollIntoView({ block: 'nearest' }); } return; }
  else if (k.startsWith('cxc_')) { const c = k.slice(4); if (CX.tab === 'skill') CX.cat.skill = c; else CX.cat[CX.tab] = c; SND.ui('click'); const d = $('dlg').querySelector('.cx-list'); if (d) d.scrollTop = 0; }
  else if (k.startsWith('cxj_')) { SND.ui('click'); jkPlay(k.slice(4)); return; }
  else if (k.startsWith('cxe_')) { CX.sel.elt = +k.slice(4); SND.ui('click'); }
  else if (k.startsWith('cxs_')) { const v = k.slice(4); CX.sel[CX.tab] = CX.tab === 'story' ? +v : v; SND.ui('click'); const dd = $('cxD'); if (dd) dd.scrollTop = 0; if (G.UI && !G.UI.pc) CX.scroll = 1; }
  else if (k.startsWith('cxgo_')) { const [, tab, ...r] = k.split('_'), v = r.join('_'); if (tab === 'item' && !inBook(v)) return; CX.tab = tab; CX.q = ''; if (tab === 'mob') CX.cat.mob = 'all'; if (tab === 'item') CX.cat.item = 'all'; if (tab === 'craft') CX.cat.craft = 'all'; CX.sel[tab] = v; CX.scroll = 1; SND.ui('click'); const dd = $('cxD'); if (dd) dd.scrollTop = 0; }
  /* a tap in the list changes the right side and the lit card only: the list itself (up to 1,900 elements) stays as it is */
  const L = $('cxL'), D = $('cxD'), at = k.startsWith('cxs_') && L && D && $('modal').classList.contains('on') && L.querySelector(`[data-a="${k}"]`);
  if (at) { SND.ui('open'); cdxHtml(); for (const e of L.querySelectorAll('.on')) e.classList.remove('on'); at.classList.add('on'); D.innerHTML = CX.det; tintPass(D); if (CX.tab === 'bgm') jkDraw(); if (CX.scroll) { at.scrollIntoView({ block: 'nearest' }); CX.scroll = 0; } return; }
  openDlg('codex'); };
$('dlg').addEventListener('click', e => { const t = e.target.closest && e.target.closest('.cx-jk.on .cx-jt'); if (!t) return; const b = t.getBoundingClientRect(); SND.jukeTo((e.clientX - b.left) / b.width); jkDraw(); });
$('dlg').addEventListener('input', e => { if (e.target.id !== 'cxQ') return; CX.q = e.target.value.slice(0, 20); filt($('dlg')); });
};

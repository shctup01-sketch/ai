# 새 지역이 지금 어느 사냥터의 몬스터를 물려받는지. 필드 몬스터가 하나라도 살 곳을 잃으면 여기서 걸린다.  python3 monsters.py > ../docs/지역과 몬스터.md
import json,os
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'../../..'); W=json.load(open(R+'/rpg/world/world.json')); G=json.load(open(R+'/server/shared/gamedata.json'))['MT']
F={z['n']:z['m'] for z in W['zones'] if z['k']==0}; nm=lambda q:(W['mt'].get(q) or G.get(q))['name']
low=['바람결 초원','언덕 목초지','해안 모래밭','풍차 들판']; marsh=['버섯 골짜기','갈대 늪지']; wood=['거미 숲','회색 숲','산적 야영지','강변 갈대숲']; mine=['버려진 광산','폐허 마을']; ash=['독수리 절벽','잿빛 협곡','재의 평원','유령 마을','망자의 묘지','버려진 수도원']
orc=['거인의 언덕','약탈자 요새','굶주린 들판','오크 전초기지','늑대 기수 평원','오크 보급로','은빛 갈대밭']; mist=['버려진 등대','수몰된 숲','세이렌 해안','거북 섬','리자드맨 습지','안개 호수','늪지 유적']; red=['고대 왕의 계곡','전갈 협곡','오아시스 외곽','붉은 사막','모래 폭풍 평원']; crys=['안개 계곡','운무 고원','수정 들판','소금 호수']
snow=['얼어붙은 산맥','설인 계곡','서리 요새 폐허','북풍 고개','빙설 숲','거인 묘지']; dark=['잿더미 마을','피의 숲','검은 가시밭','저주받은 늪','마녀의 숲']; fire=['화산 분화구','불타는 협곡','용암 강','비룡 둥지 외곽','용암 동굴']; end=['성채 외성벽','용의 무덤','드라엔 성채 폐허']; isle=['망각의 섬']
A={'소금바람 하구':low[2:3]+low[:1],'풍차 언덕':low,'버섯 늪':marsh,'거미 숲':wood,'버려진 광산 비탈':mine,'잿빛 고원':ash,'오크 초원':orc,'안개 호수':mist,'붉은 협곡':red,'수정 고원':crys,'얼음 어깨':snow,'검은 숲':dark,'불의 골짜기':fire,'용의 발원지':end,'망각의 섬':isle}
B={'바람막이 해안':low,'버섯 늪':marsh,'거미 숲':wood,'버려진 광산 골':mine,'잿빛 고원':ash,'오크 초원':orc,'안개 석호':mist,'붉은 사막':red,'수정 선반':crys,'얼음 선반':snow,'검은 숲 선반':dark,'불의 비탈':fire[:3],'재 덮인 갯벌':fire[3:],'용의 화구':end,'망각의 섬':isle}
C={'첫 섬 하르벤':low,'버섯 갈대섬':marsh,'거미 숲 섬':wood,'무너진 광산 섬':mine,'재와 무덤의 섬':ash,'오크 전쟁섬':orc,'안개 여울 섬들':mist,'붉은 사막 섬':red,'수정 섬':crys,'얼음 섬':snow,'검은 숲 섬':dark,'불의 섬':fire,'드라엔의 검은 바위':end,'망각의 섬':isle}
allm=set(sum(F.values(),[])); print('# 지역과 몬스터\n\n새 지역마다 지금 어느 사냥터의 몬스터를 물려받는지예요. `map/monsters.py`가 만들어요. 넓이는 4 m 격자로 잰 어림값이에요.\n\n물려받은 종류는 한곳에 섞지 않고, 지역 안의 작은 사냥터마다 3~4종씩 나눠요(폰 메모리 기준).')
for t,M,p in(('1안 용의 강',A,'planA'),('2안 무너진 화산',B,'planB'),('3안 가라앉은 왕국',C,'planC')):
    I=json.load(open(f'{H}/{p}.json')); got=set(q for f in sum(M.values(),[]) for q in F[f]); assert got==allm,(t,[nm(q) for q in allm-got]); assert [r['n'] for r in I['regions'] if r['n'] not in M]==[],t
    print(f'\n## {t}\n\n걷는 땅 {I["walk_km2"]} km2, 길 {I["road_km"]} km, 필드 몬스터 {len(got)}종이 모두 살 곳이 있음\n\n| 지역 | 레벨 | 걷는 넓이(ha) | 물려받는 사냥터 | 몬스터 종류 |\n|---|---|---|---|---|')
    for r in sorted(I['regions'],key=lambda r:int(r['lv'].split('~')[0])): k=M[r['n']]; print(f"| {r['n']} | {r['lv']} | {r['ha']} | {', '.join(k)} | {len(set(q for f in k for q in F[f]))} |")

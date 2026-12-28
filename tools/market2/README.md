# 드라엔 시장: 블렌더로 만든 광장 바닥과 짐 (2026-12-28)

시장 바닥은 19 m짜리 돌바닥 그림 한 장(`m_plaza.webp`)을 360번 넘게 되풀이해 깔아서 단조롭고 인위적으로 보였다. 이제 광장 전체(400 x 400 m)를
한 장면으로 만들어 Blender Cycles로 찍은 그림을 쓴다. 되풀이되는 무늬가 없고, 사람과 수레가 다니는 길을 따라 돌이 닳고 흙이 드러난다.
재료는 모두 여기 코드로 만들었다. 밖에서 받은 그림이나 모형은 없다.

## 만드는 순서
```
python3 traffic.py <traffic.npz>                          발길 1만여 번과 수레길을 실제로 막힌 칸 위에서 찾는다
python3 field.py   <traffic.npz> <field.npz>              닳은 정도, 발자국 자리, 수레 자국, 돌 58만 개의 자리
python3 fill.py    <traffic.npz> <fill.json> <field.npz>  새 짐의 자리 (막힌 것은 지금도 못 걷는 칸에만)
python3 render.py  props  - <fill.json> <props dir>       새 짐을 하나씩 찍는다
python3 render.py  data   <field.npz> <data dir> &        구역(50 m)마다 바닥 자료를 만든다
python3 render.py  ground <data dir> <fill.json> <ground dir>   구역 64곳을 찍는다 (4코어에서 한 곳에 45초쯤)
python3 pack.py    <ground dir> <props dir> <fill.json> <지금 rpg/world> <새 파일 폴더>
python3 check.py   <지금 rpg/world> <새 rpg/world> <props dir> <fill.json> <traffic.npz>
```
- `ground.py`: 바닥 한 구역. 무늬, 돌, 발자국은 모두 시장 전체 좌표에서 정해지므로 구역 사이에 이음매가 없다.
- `props.py`, `goods.py`: 통, 상자, 자루, 채소 진열, 건초, 장작, 항아리, 수레, 널어 파는 천 같은 짐을 씨앗마다 다르게 짓는다.
- 필요한 것: `bpy`, `numpy`, `scipy`, `numba`, `pillow`. 엔진(Godot)과 비교한 첫 시험은 `review/market-1`에 있다.

## 게임에 들어가는 것
- `world/k_<i>_<j>.webp`: 바닥 타일 (25 x 25 m 한 장). `world.json`의 `mkt.gt`가 자리와 목록이고, `index.html`의 `wMktGround`가 그린다.
  멀리 있는 타일은 40초 뒤 놓아 주고, 시장에 처음 갈 때 받는다(미리 받아 두지 않는다).
- `world/p185 ~ p187.webp`: 새 짐 그림 (서쪽, 북쪽, 동쪽). `props.json` 뒤에 붙고 `o_48_48 ~ o_49_49.bin`에 자리가 더해진다. 그림자는 바닥에 함께 찍혀 있다.
- `world/g_48_48 ~ g_49_49.webp`: 멀리서 보는 바닥과 작은 지도도 새 바닥 빛깔로.
- 뺀 것: `m_plaza.webp`, 광장 안에서 되풀이되던 풀과 자갈 그림. 지금 있는 가게, 수레, 등대, 화분, 분수, 집은 그대로다.
- 걸을 수 있는 칸(`d_*.png`), 자판대 자리, 상인, 문은 바이트까지 그대로다(`check.py`).

주의: `render.py ground`에서 `use_persistent_data`를 켜면 앞 구역의 그림이 남아 엉뚱한 바닥이 찍힐 때가 있다. 그래서 끄고, 찍을 때마다 자료와 견준다.

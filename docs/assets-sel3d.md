# 캐릭터 생성 3D 장면(rpg/sel3d) 재료와 출처

| 재료 | 파일 | 출처 | 라이선스 |
| --- | --- | --- | --- |
| 캐릭터(여기사, 레인저 남·녀, 마법사 남·녀) | `rpg/sel3d/m/*.glb` | 자체 제작(우리 Meshy 계정 생성물, `tools/autorig/models`에서 압축) | 자체 |
| 캐릭터 동작 일부(Idle_Loop 등) | 위 파일 안 | Universal Animation Library, Quaternius | CC0 |
| 성벽·성문·탑·계단 조각 | `e/modular_fort_01.glb` | Poly Haven `modular_fort_01` | CC0 |
| 성문 문짝, 조각상, 사자 머리, 나무통, 상자, 양동이, 보물 상자, 사다리, 방패, 등불 | `e/large_castle_door.glb` 등 | Poly Haven (같은 이름) | CC0 |
| 바위, 그루터기, 죽은 나무, 덤불, 풀, 고사리 | `e/rock_moss_set_01.glb` 등 | Poly Haven (같은 이름) | CC0 |
| 잡초, 쐐기풀, 덩굴풀, 나무뿌리, 마른 가지 | `e/weed_plant_02.glb`, `e/nettle_plant.glb`, `e/periwinkle_plant.glb`, `e/root_cluster_01.glb`, `e/dry_branches_medium_01.glb` | Poly Haven (같은 이름) | CC0 |
| 바닥 재질(돌길, 흙) | `t/cob_*.webp`, `t/soil_*.webp`, `t/gcob_*.webp` | Poly Haven `cobblestone_large_01`, `forrest_ground_01`, `grassy_cobblestone` | CC0 |
| 밤하늘 | `t/sky.webp` | Poly Haven `qwantani_moonrise_puresky` | CC0 |
| 화로, 벽 횃불, 불꽃, 연기, 불씨, 안개, 깃발, 서약의 돌, 달, 구름, 산 능선, 먼 성, 성벽 얼룩·이끼·금·창, 물웅덩이, 낙엽 | `scene.js` 안에서 직접 그림 | 자체 제작 | 자체 |
| 3D 엔진 | `lib/` | three.js r160 | MIT |

- Poly Haven(polyhaven.com) 자산은 모두 CC0(출처 표기 의무 없음, 상업 사용 가능)입니다. 받는 방법: `tools/sel3d/fetch.py`, 압축: `tools/sel3d/pack.sh`.
- 다른 게임의 자산은 쓰지 않았습니다.

## 동작(모션) 관련 메모

- 현재 캐릭터 동작: 자체 리깅 모델에 들어 있는 동작 + Universal Animation Library(CC0). 그 위에 코드로 발 고정·곡선 걷기·옷자락 흔들림·호흡·손가락 쥠을 얹음(`rpg/sel3d/scene.js`, 외부 자료 없음).
- Adobe Mixamo 동작: **레인저 남·녀에 사용.** `rpg/sel3d/m/mo_bow.glb` = 활 대기(Elf_Idle), 활 들고 걷기(Elf_Walk), 화살 뽑아 시위 걸고 쏘기(Elf_Atk). 사용자가 Mixamo에서 내려받아 올린 동작을 `tools/autorig/mixamo2ual.py`로 우리 뼈대용으로 옮긴 것(`tools/charsprite/c2/elf.glb`와 같은 파일, 게임 속 레인저 그림에도 이미 쓰는 동작). 원본 FBX는 저장소에 없음. 아래 원칙을 지킨다.
  - 게임 안에 넣어 쓰는 것은 허용, 원본 동작 파일(FBX 등)을 그대로 나눠 주는 것은 금지로 알려져 있음. (Adobe 공식 안내 페이지는 자동 열람이 막혀 직접 확인하지 못했고, Adobe 커뮤니티의 안내 글 기준임. 사용 전에 공식 약관을 다시 확인할 것.)
  - 원본 FBX는 저장소에 넣지 않는다. 게임용으로 변환·압축해 캐릭터 파일에 합친 것만 넣는다.
  - 사용한 동작 이름을 이 표에 적는다.

## 캐릭터 생성 화면 UI 재질 (`rpg/sel3d/ui/`)

- frame / edge / edge_on (청동 테, 리벳), slate (판), leather (가죽), enamel (붉은 칠), well (글 상자 바닥), boss (네 갈래 별 장식): **전부 직접 제작.** `tools/sel3d/ui_tex.py` 가 계산으로 만들어 냄(외부 그림·사진 없음). 다시 만들기: `python3 tools/sel3d/ui_tex.py rpg/sel3d/ui`

## 게임 화면·창 재질 (10차)

- 캐릭터 생성 화면에서 만든 재질을 로그인·서버 선택·캐릭터 선택 화면과 게임 안 화면(체력·마나 막대, 퀘스트 판, 미니맵, 채팅, 메뉴 단추, PC 단축칸 받침, 모든 창과 단추, 가방·장비 칸)에 같은 방식으로 입혔다.
- 새로 만든 질감: `rpg/sel3d/ui/band.webp` (중간 굵기 청동 테, 96px). 나머지는 기존 `frame / edge / edge_on / slate / leather / enamel / well / boss` 를 다시 썼다. 모두 `tools/sel3d/ui_tex.py` 로 직접 만든 것이며 외부 자료는 쓰지 않았다.
- 11차: 사용자 요청으로 판 바탕을 갈색 돌판에서 회색 돌판으로 바꾸고, 가죽·홈 색과 흐린 글씨 색을 거기에 맞췄다.
- 13차: 사용자가 고른 시안 1번대로 테 금속을 밝은 청동에서 무쇠(어두운 철, 은빛 모서리·리벳)로 바꿨다. `ui_tex.py <폴더> [bronze|iron|pewter|rust]` 로 금속을 고를 수 있고 기본값은 iron.
- 방식: CSS 9칸 테두리(border-image, 바깥으로 그려 배치는 그대로)와 작은 반복 무늬. 스크립트·배치·단축키·크기는 바꾸지 않았다.

## 장비 창 가운데 사람 모형 (14차)

- (15차에 사용자 의견으로 다시 바꿈: 주먹 쥐고 다리를 벌려 선 자세, 어두운 그림자 색에 윤곽선만 은은하게 — `tools/sel3d/doll_sil.py`)
- (18차: 한 발 내딛고 몸을 튼 자세로 확정. 머리가 투구 칸 아래 오도록 허리를 11.5도 세움 — 정확한 값은 `tools/sel3d/doll_render.html` 첫 줄)
- 도형을 이어 그린 SVG 실루엣을 빼고, 마네킹 3D 모델을 찍은 그림 `rpg/sel3d/ui/doll.webp` (320×640, 약 20KB)로 바꿨다.
- 모델: Quaternius Universal Animation Library 의 마네킹 (CC0, 저장소의 `tools/charsprite/c2/ual.glb`). 찍는 방법은 `tools/sel3d/doll_render.html` 첫 줄.

## App icon (rpg/icons/app512·app192·app180·app512m.png, draen.ico)
Self-made: the steel D is our own render (`tools/icons/app_icon.py`, drawn after the D of the game's logo); the dragon is taken from the game's own title picture (`rpg/loading.webp`) and put together by `tools/icons/app_icon_head.py <outdir> all`.
`rpg/icons/draen.ico` holds 256, 128, 64, 48, 32, 24 and 16 px and is the file for the desktop shortcut.

## 캐릭터 선택 화면 (생성 화면과 같은 3D 마당을 함께 씀)

- 계정의 캐릭터가 모두 마당에 서고, 고른 캐릭터가 서약의 돌로 걸어 나옵니다. 장면은 `rpg/sel3d/scene.js` 의 `roster / pickKey / turn / depart`, 화면 연결은 `rpg/index.html` 의 `g3Sel`.
- 손에 든 무기와 방패는 실제로 착용한 것입니다. `rpg/sel3d/w/*.glb` = 게임 무기 원본(`tools/autorig/weapons`)을 `tools/sel3d/pack_w.sh` 로 줄인 것. 착용한 것만 내려받습니다.
- 3D 모델이 아직 없는 캐릭터(남자 기사, 드루이드 남·녀)는 게임의 고화질 그림이 같은 자리에 대신 섭니다. `rpg/sel3d/m/<직업>_<성별>.glb` 를 넣고 `HEROES` 에 한 줄을 더하면 3D로 바뀝니다.
- 바위·뿌리·그루터기·통·사자 머리·석상은 화면에서 차이가 없을 만큼 삼각형 수를 더 줄였습니다(Poly Haven CC0 그대로).

### 주변 사물 실사화 (선택창·생성창 공용)
- Poly Haven(CC0) 모델 추가: antique_estoc, ornate_war_hammer, wooden_axe_03, wine_barrel_01 (tools/sel3d/fetch.py → pack.sh).
- Poly Haven(CC0) 재질 추가: rock_surface → `t/rock_*.webp`, rust_coarse_01 → `t/rust_*.webp` (1k → 512, WebP).
- 화로·벽 횃불·돌단·깃발·먼 산과 성은 scene.js 안에서 만든 자체 제작.

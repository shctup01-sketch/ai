# 캐릭터 생성 3D 장면(rpg/sel3d) 재료와 출처

| 재료 | 파일 | 출처 | 라이선스 |
| --- | --- | --- | --- |
| 캐릭터(네 직업 남·녀) | `rpg/chars/sel/*.webp` | 우리 모션팀의 완성 모델을 찍은 그림 (`tools/autorig/studio_sel.py`). 모델 파일은 비공개 보관소에만 있음 | 자체 |
| 캐릭터 동작 | 위 그림 안 | Adobe Mixamo 동작을 우리 모델에 입혀 찍은 그림. 원본 동작 파일은 이 저장소에 없음 | Mixamo 이용 약관(게임 안 사용 허용) |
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

- 캐릭터는 서 있는 동작(8방향 20장)과 직업 동작(1방향 28장)을 크게 찍은 그림으로 마당에 섭니다. 앞뒤 두 장을 섞어 그려 숨쉬는 움직임이 끊기지 않습니다.
- Adobe Mixamo 동작: 네 직업 모두 사용. 저장소에는 찍은 그림만 있습니다.
  - 게임 안에 넣어 쓰는 것은 허용, 원본 동작 파일(FBX 등)을 그대로 나눠 주는 것은 금지로 알려져 있음. (Adobe 공식 안내 페이지는 자동 열람이 막혀 직접 확인하지 못했고, Adobe 커뮤니티의 안내 글 기준임. 사용 전에 공식 약관을 다시 확인할 것.)
  - 원본 FBX, 동작이 들어 있는 GLB는 저장소에 넣지 않는다. 찍은 그림만 넣는다.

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

- 계정의 캐릭터가 모두 마당에 서고, 고른 캐릭터가 서약의 돌 위로 옮겨 섭니다. 장면은 `rpg/sel3d/scene.js` 의 `roster / pickKey / turn / depart`, 화면 연결은 `rpg/index.html` 의 `g3Sel`.
- 손에 든 무기와 방패는 실제로 착용한 것입니다(같은 그림 묶음의 무기 층). 착용한 것만 내려받습니다.
- 새 캐릭터는 `python3 tools/autorig/studio_sel.py bake <id> <폴더>` 다음 `pack <id> <폴더>` 로 넣습니다.
- 바위·뿌리·그루터기·통·사자 머리·석상은 화면에서 차이가 없을 만큼 삼각형 수를 더 줄였습니다(Poly Haven CC0 그대로).

### 주변 사물 실사화 (선택창·생성창 공용)
- Poly Haven(CC0) 모델 추가: antique_estoc, ornate_war_hammer, wooden_axe_03, wine_barrel_01 (tools/sel3d/fetch.py → pack.sh).
- Poly Haven(CC0) 재질 추가: rock_surface → `t/rock_*.webp`, rust_coarse_01 → `t/rust_*.webp` (1k → 512, WebP).
- 화로·벽 횃불·돌단·깃발·먼 산과 성은 scene.js 안에서 만든 자체 제작.

## 살아 있는 3D 연출 (선택창·생성창)

- 화면은 처음부터 끝까지 한 장면입니다. 다 받아 오기 전에는 그 마당의 첫 순간을 찍은 그림(`rpg/sel3d/veil.webp`, 우리 장면을 직접 찍은 것)이 같은 자리에 보이고, 준비되면 같은 구도에서 그대로 움직이기 시작합니다. 예전 제단 그림은 3D(WebGL)가 없는 기기에서만 씁니다.
- `actor.js`: 3D 캐릭터(몸·무기·활시위·칼 궤적·사라지고 나타나기). `show.js`: 이펙트, 카메라, 직업별 등장. `scene.js`: 마당, 첫 등장(`INTRO`), 성문으로 나가기(`depart`).
- 이펙트(충격 고리, 먼지, 갈라짐, 빛기둥, 빛 화살, 나뭇잎, 뿌리)는 모두 코드로 직접 만든 자체 제작입니다. 산 이펙트 묶음은 쓰지 않았습니다.
- 소리는 `rpg/audio.js` 의 `YARD`: 잡음과 두드린 재질로 직접 만든 소리. 녹음 파일 없음.
- **캐릭터 3D 파일은 이 저장소에 없습니다.** `rpg/index.html` 의 `G3M`(모델 폴더 주소)이 비어 있으면 찍은 그림이 같은 연출로 대신 섭니다. 내 컴퓨터에서 시험: `node tools/sel3d/hero.mjs <비공개 characters 폴더> <나갈 폴더>` 로 줄인 파일을 만들고 `?h3=<폴더 주소>`(localhost 에서만 동작).
- `tools/sel3d/thin.mjs`: 멀리 있거나 작은 사물(바위·등불·상자·통)의 삼각형 수를 줄임(Poly Haven CC0 그대로).
- `tools/sel3d/ranger/`: 여자 레인저 원본의 거친 얼굴을 우리 마법사 얼굴의 굴곡과 직접 그린 그림으로 다시 만들고 옷 표면을 이음(외부 자료·유료 생성 없음, 만든 모델은 비공개).
- `tools/sel3d/faces/`: 나머지 일곱 명의 얼굴 앞면을 직접 그린 그림 한 장으로 바꿈(외부 자료·유료 생성 없음). 여자 레인저 옷은 `ranger/cloth.py`로 얼룩과 각진 면을 정리. 지팡이의 둥근 돌은 `hero.mjs`에서 매끈하게.

### 블렌더로 만든 사실적 표현 (모두 자체 제작)
- 캐릭터 재질 `tools/sel3d/skin.py`: 접힌 곳의 그늘, 금속·가죽·천·살갗의 거칠기를 캐릭터 그림에 구워 넣음(결과는 비공개, 이 저장소에 없음).
- 먼 풍경 `far.py` → `farpack.py`: `t/far_clouds|far_hills|far_keep.webp`.
- 마당의 빛 `light.py`(`yard_dump.js` 로 뽑은 모양 사용) → `farpack.py`: `t/lit_ground|lit_wall.webp`, 휴대폰은 불빛까지 합친 `t/litp_*.webp`.
- 모닥불 `flame.py`: 직접 계산한 불꽃 40장, `t/fire.webp`.

### 얼굴 늘어남 고침
- 원인 1: 대기 그림 20장이 너무 듬성듬성해 두 장이 섞일 때 얼굴이 두 겹으로 보임 → `studio_sel.py` 의 `CALM` 으로 촘촘하게 구움(장수는 그대로). 재는 도구 `tools/autorig/calm.py`.
- 원인 2: 턱이 목뼈에 끌려감 → `tools/autorig/facefix.js` 가 얼굴을 머리뼈에 붙임(그림 굽기와 3D 캐릭터 둘 다).
- 원인 3(3D): 용량을 줄일 때 얼굴 면이 줄어 눈매가 밀림 → `hero.mjs` 가 얼굴은 줄이지 않음.

## 3D 캐릭터 파일을 로그인한 사람에게만 보내기

- 정환님 결정(2026-12-25): "로그인한 사람에게만". 캐릭터 파일에는 Mixamo에서 받은 움직임이 들어 있어, **이 공개 저장소에는 어떤 브랜치에도 넣지 않는다.** 원본은 비공개 보관함(draen-assets), 서버에 넣는 묶음은 그 안의 `bundles/draen-hero3d.h3`.
- 만드는 법: `tools/sel3d/hero.mjs`로 줄인 폴더 → `tools/sel3d/bundle.mjs <폴더> <이름>.h3` 한 파일.
- **게임에 딸려 들어가는 법 (정환님 결정 2026-12-25: "게임 자체에 내장되있어야할 기능")**: 게임의 각 버전은 자기 짝이 되는 묶음의 지문만 `server/shared/hero3d.json`에 적어 둔다(파일 자체는 저장소에 없음). 서버는 지문이 똑같은 묶음만 받는다(`POST /api/h3`). 비밀번호나 열쇠가 필요 없다: 지문이 같은 다른 파일은 만들 수 없다.
  1. 묶음이 바뀌면 `node tools/sel3d/push.mjs <묶음.h3> --name` 으로 지문을 적고 함께 커밋한다.
  2. 배포 뒤 서버가 새 버전으로 바뀌면 `node tools/sel3d/push.mjs <묶음.h3> https://<서버>` 를 한 번 실행한다. 이미 있으면 아무 일도 하지 않는다.
- 운영실 → 관리자와 보안 → "3D 캐릭터 파일"은 그대로 있다(주인만). 거기서 내리면 주인이 다시 올리거나 묶음이 바뀔 때까지 저절로 들어오지 않는다.
- 보내는 법: `GET /api/h3/<묶음 이름>/<파일>`, 로그인 표시(토큰)가 없으면 401. 동시에 40개(`H3_MAX`), 한 사람 6개까지, 넘으면 잠깐 뒤 다시 묻는다. 파일은 디스크에서 흘려보내 메모리를 거의 쓰지 않는다 (`server/src/hero3d.js`, 시험 `server/test/hero3d.test.js`).
- 게임: 로그인 답에 묶음 이름(`h3`)이 있으면 3D가 기본이다. 첫 캐릭터가 다 올 때까지 장막에 몇 %인지 보이고, 느려도 기다리고 끊기면 다시 받는다. 여섯 번 모두 못 받을 때와 WebGL이 없는 기기, 연습용(로그인 없음)에서만 그림이 대신 선다. 로그인해 둔 사이 묶음이 바뀌면 새 이름을 서버에 물어 이어 받는다.
- 장막에 가려진 동안에는 무대를 그리지 않는다 (약한 기기에서 그리기 일이 밀려 늦게 열리던 문제).

## 서 있는 자세

쉬는 동작 위에만 덧입힌다(`actor.js` 의 `REST`): 몸을 조금 틀고 고개는 보는 사람에게 돌려, 무기가 얼굴과 가슴을 가리지 않게 한다. 공격과 스킬 동작은 바꾸지 않는다.

## 드루이드 양손 무기 공격

정환님이 고른 한 손으로 크게 휘두르는 동작(draen-assets 9980717의 `atk`)을 쓴다. 지금 파일(11d860b)의 몸에 그 동작만 옮긴다: `tools/autorig/swapclip.mjs`. 때리는 순간은 동작의 41 %. 창과 활, 스킬 동작은 11d860b 그대로.

## 배포할 때와 되돌릴 때 (캐릭터 선택 화면)

올리기:
1. 배포 갈래에 새 버전을 올린다. 누리집은 바로, 실서버는 5분 안에 새 버전을 받는다.
2. 실서버가 새 버전이 된 것을 확인한 뒤 `node tools/sel3d/push.mjs <묶음.h3> <실서버 주소>` 를 한 번 돌린다. 묶음은 비공개 저장소 `draen-assets`의 `bundles/`에 있다.
3. 들어갔는지 확인: `GET /api/h3` 의 `want` 가 빈 글자면 이 버전의 짝이 다 들어간 것이다. 빈 글자가 아니면 아직 없는 것이고, 그동안 화면은 찍어 둔 그림으로 나온다(게임은 그대로 된다).
4. 같은 명령을 다시 돌려도 해가 없다. 서버는 지문이 맞는 묶음만 받는다.

되돌리기: 강제로 밀지 않는다. 이전 버전의 내용 전체를 담은 새 커밋을 더 높은 버전 번호로 배포 갈래에 올린다. V375로 돌아가려면 `git read-tree -u --reset 5ec98e7e` 후 버전 번호만 올려 커밋한다. 서버에 남은 3D 묶음은 V375도 그대로 읽어 쓴다(파일 형식이 같음). V375를 올렸던 때처럼 그림으로 되돌리려면 주인이 운영실 → 관리자와 보안 → "3D 캐릭터 파일"에서 내린다.

## 연출의 빠르기 (rpg/sel3d/scene.js: tick, BEAT)

- 연출은 화면이 초당 몇 장 나오든 실제 시간대로 간다. 한 장이 오래 걸리면 그 시간을 0.034초 이하로 나눠 차례로 계산하므로 타격, 빛, 소리가 빠지지 않는다. 한 장에 따라잡는 시간은 0.2초까지(초당 5장까지 제 속도). 1초 넘게 멈췄다 돌아오면 멈춘 자리에서 이어 간다.
- BEAT: 직업별 등장 연출의 빠르기를 구간마다 정한 표. 준비와 마무리는 1.3~1.8배, 내리치는 순간은 1.05~1.15배. 몸, 빛, 소리, 카메라가 같은 시계를 쓰므로 함께 빨라진다.
- 느린 화면(S.slow)은 0.7배 길이로 줄였다. 걷기 1.35 → 1.5배, 첫 입장 4.4 → 3.4초, 나가기 2.35 → 1.95초.
- 드루이드의 뿌리는 칼이 바닥에 닿을 때(동작의 0.68) 솟고, 기사는 착지할 때 내리친다(동작을 0.12부터 시작).
- 움직이지 않는 창(.gpanel)에 가린 곳은 그리지 않는다(g3Cover가 자리를 알려 준다). 창이 비치거나 움직이는 동안에는 모두 그린다.

## 마당에 서 있는 캐릭터 (scene.js: api.show, toMake, away, taken)

- 만들기 화면의 마당에는 직업마다 한 명만 있다. 다른 성별을 고르면 먼저 있던 쪽은 뒤에 서 있었든 돌 위에 있었든 그 자리에서 빛으로 사라진다(약 0.2초).
- 돌 위에는 한 명만 선다. 앞사람이 다 사라진 다음에 다음 사람이 나타난다. 고르자마자 다른 캐릭터를 골라도 돌 위에 남지 않고 제자리로 돌아간다.

## 폰에서 얼마나 또렷하게 그리나 (rpg/sel3d/pace.js)

- 폰은 화면 점 하나를 가로세로 2로 나눠 그리며 시작하고(그 전에는 1.5), 여유가 있으면 2.5까지 올린다. 느리면 1.65, 1.35, 1.1로 한 단계씩 낮춘다(그 전에는 0.7까지 낮추고 다시 올리지 않았다).
- 불러오는 동안과 화면이 열린 뒤 1.5초는 재지 않는다. 낮춰도 빨라지지 않으면(절전 모드처럼 폰이 스스로 30장으로 묶은 때) 되돌리고 그대로 둔다. 다시 빨라지면 올린다.
- 폰에서는 캐릭터 앞에 깔리던 옅은 안개를 뒤쪽 벽 가까이로만 옮겼고, 먼 안개도 줄였다. 캐릭터 옷과 얼굴 그림은 한 단계 또렷한 것을 쓴다(actor.js BIAS).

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

'use strict';
// 검사 기준. 숫자를 바꾸면 README 의 표도 함께 고친다.
const R = module.exports = {
  B: 256, N: 512, PPM: 39.6, SP: Math.sin(0.5),
  BODY: 0.3,                 // 사람 몸의 반지름 (rpg/index.html P.r). 막힌 칸 사이로 지나가려면 1 m 가 비어야 한다

  // ---- 발자리를 얼마나 믿나. 두 물건 가운데 덜 믿는 쪽의 값을 쓴다: [파고든 깊이 m, 겹친 넓이 m2] 를 둘 다 넘으면 겹침
  TOL: { exact: [0.10, 0.02], trunk: [0.10, 0.02], top: [0.25, 0.10], box: [0.50, 0.25], est: [0.50, 0.25] },
  TOP_SHRINK: 0.85,          // 바위의 poly 는 위에서 본 가장 넓은 테두리라서 땅에 닿는 자리는 이만큼 줄여 본다
  TRUNK: 0.72,               // 나무의 rad 는 줄기 반지름에 1.4 를 곱해 적어 둔 값이다
  WALL_JOINT: 0.35,          // 벽끼리 이어지는 자리: 벽 하나의 35 % 까지는 이음매
  WALL_IN: 0.85,             // 벽이 탑, 기둥, 집에 들어가 끝나는 자리: 벽의 15 % 는 밖으로 나와 있어야 한다
  ROCK_SUNK: 0.50,           // 바위끼리는 기대어 쌓인다. 작은 쪽의 절반 넘게 묻히면 파고든 것

  // ---- 막아야 하는 물건: 1 m 넘게 서 있거나, 0.6 m 넘고 폭이 1.1 m 넘는 것 (footfix.py, solidfix.py 와 같은 규칙)
  TALL: 1.0, LOW: 0.6, WIDE: 1.1,
  IN: 0.36,                  // 칸(0.5 m)의 가운데가 발자리 테두리에서 이만큼 안쪽이면 그 칸은 막혀야 한다 (칸 대각선의 절반)
  THIN: 0.6,                 // 가운데까지 0.6 m 가 안 되는 가는 물건은 칸 대신 "사람이 그 위에 설 수 있나"로 잰다

  DEEP: 0.15,                // 사람 가운데가 테두리에서 이만큼 안쪽에 설 수 있어야 '지나가짐'. 못 들어가면 '가장자리가 열림'

  // ---- 안 보이는 벽
  PIECE: 13,                 // 13칸 (3.25 m2, 지름 2 m) 넘는 덩어리만 하나씩 적고, 작은 것은 수만 센다
  TERRAIN: 3000,             // 바위 땅의 막힌 덩어리가 이보다 크면 산으로 본다
  TREE_GAP: 3, SOLID_GAP: 1.5, DARK: 0.5, BLACK: 0.25, SAME: 12,
  POCKET: 40,                // 걸어서 못 가는 빈 땅: 40자리 (약 10 m2) 넘는 것만 하나씩 적는다

  ROCK: /^(stone_|boulder|outcrop|crag|cliff|mesa|spire|basalt|stalagmite|zz_lm_(cairn|searock))/,
  MESHY_ROCK: /^(stone_|boulder|outcrop|crag|cliff|stalagmite)(?!.*_ash)/,
  WALL: /^(wall_|palis|fence|ironfence|bars|barricade|zz_mk_wall|zz_lm_ruinwall)/,
  JOIN: /^(zz_pier|gate|zz_mk_gate|arch|tower|keep|citadel|watchtower|stairs|cavegate|minegate|house|hall_royal|mausoleum)/,       // 벽이 이어져 들어가도 되는 것
  // 발자리 poly / rad 가 실제보다 큰 것: 그림이 덮는 자리만 믿고, 겹침은 0.5 m 넘을 때만 친다
  BOX: /^(zz_lm_|zz_lg_|zz_mk_|zn_|cavegate|minegate|ribcage|boat|cart|stall|board|watchtower|shipwreck|barricade|cage|brazier|signpost|weaponrack|cauldron|eggs|rubble|campfire|spidernest|cocoon|supplies|turtleshell|mesa|treasure|vent|bones|tent|coffin|crates?|barrels?)/,
  CLIFF: /(^|_)cliff_/,      // 땅 조각으로 깐 벼랑 그림. 그 아래 막힌 바위 땅은 보이는 벼랑과 그 앞의 바위다
  BUSH: /^wood_1[12]$/,      // 새 맵의 덤불. 막는 물건이라 나무처럼 센다 (통나무 wood_13, 14 는 아니다)
  CLOSED: 3,                 // d_*.png 의 파랑: 땅 자체가 막힌 자리 (숲 속, 벼랑). 물건 때문에 막힌 칸은 바닥의 번호 그대로다

  // ---- 사냥터의 막는 물건 (주의): 1 ha 에 덩어리 수, 좁은 틈, 3 m 트인 땅 %
  FIELD: { lumps: 20, gaps: 0, open: 85 }, FOREST: { lumps: 35, gaps: 0, open: 70 }, WOODS: /^(wood|deepwood|riverwood|bloodwood|darkwood)$/,      // 숲인지는 이름이 아니라 사냥터의 분위기(world.json 의 th)로 가린다. 늪은 들이다
  LOOSE: /^(rubble|campfire|bones|treasure|eggs|cocoon|spidernest)/,   // 흩어진 것: 막을 필요는 없다
};

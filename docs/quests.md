# 퀘스트

V387까지 있던 퀘스트 60개를 모두 뺐다 (2026-12-28). 구간별로 직업 아이템을 주는 새 퀘스트가 들어올 자리다.
옛 글과 값은 게임에 싣지 않는다. 필요하면 git 기록에서 본다: `git show ab77c637:rpg/index.html` (QROWS, QD), `git show ab77c637:tools/quests/build.py`, `git show ab77c637:server/src/ops.js` (op_quest, qk).

## 뺀 곳
- 화면 `rpg/index.html`: 왼쪽 위 퀘스트 탭, 마을 사람 대화의 수락 · 보상, 머리 위 느낌표, 작은 지도의 노란 점, 사냥터로 자동 이동, 자동 전투가 퀘스트 몬스터를 먼저 고르던 것, 시작할 때의 퀘스트 안내 한 줄
- 백과사전 `rpg/codex.js`: 이야기 장마다 있던 의뢰 목록
- 서버: 작업 `quest` · `train` (옛 화면이 보내도 `bad_op`, 아무것도 주지 않는다), 처치 세기, `gamedata.json`의 QD
- 도구: `tools/quests`

## 남긴 것
- 저장된 캐릭터의 `qi qa qn qv qGoal qDone`은 그대로 둔다 (`econ.js` OLDQ). 서버가 값을 얼려 두고 아무도 읽지 않는다. 되돌려도 옛 퀘스트를 처음부터 다시 해서 보상을 두 번 받을 수 없다. 새 캐릭터에는 없다.
- 붐비는 사냥터가 빨리 차는 것과 첫 사냥터의 덤 한 마리는 그대로다 (`wild.js` CROWD_T, MORE). 예전에는 퀘스트 표에서 뽑았고, 지금은 같은 87종을 목록으로 적어 두었다.
- 운영실 루엔 기록의 `quest+`는 "예전 퀘스트"로 보인다 (지난 날의 기록).

## 새 퀘스트를 넣을 때
1. 저장 칸은 새 이름으로 쓴다 (예: `jq: { id, n }`). 옛 `qi` 들을 다시 쓰면 예전 진행이 새 퀘스트로 읽힌다.
2. 표는 `rpg/index.html`에 한 번만 적고 `server/tools/gamedata.js`가 `gamedata.json`으로 옮기게 한다.
3. 처치는 서버가 센다: `ops.js` op_kill에서 표(ticket)를 확인한 뒤, 이긴 사람의 `d._sv` 안에. 보상도 서버 작업 하나가 주고, 센 수가 모자라면 거절한다.
4. 새 칸은 `api.js` GUARDED, `econ.js` guard, 화면의 SVK에 함께 넣는다. 화면이 보낸 값으로 늘거나 줄지 않아야 한다.
5. 직업 아이템은 캐릭터마다 한 번만. 캐릭터를 지우고 다시 만들어 모으는 길을 함께 막는다.
6. 대화는 `openDlg`의 guard · instructor · hunter · NPC_TALK 자리에 붙인다.

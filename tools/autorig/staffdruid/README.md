# 지팡이를 든 드루이드 뽑기 (브라우저 없이)

드루이드 몸에 마법사의 지팡이 동작을 얹어 게임 그림을 뽑는다. 모델과 동작은 비공개 보관함(draen-assets)에만 있고, 여기에는 계산과 그리는 방법만 있다.

- `retarget.js`: 두 뼈대의 같은 뼈끼리 방향을 맞춰 동작을 옮기고, 치마와 털 뼈는 다리에 부딪히며 흔들리게 계산한다.
- `retarget.js` 의 `hold`: 지팡이를 쥔 각도. 서 있을 때, 걸을 때, 맞을 때 지팡이 머리를 들고(팔꿈치와 손목이 나눠 돈다), 여자의 스킬 동작에서 몸을 가로질러 눕던 손목을 되돌린다.
- `patch.js`: `studio_bake.html` 의 자세 잡는 곳만 위 계산으로 바꾼다. 나머지 그리는 방법은 다른 직업과 같다.
- `env.js`, `bake.js`, `selbake.js`: 그 쪽을 node 안에서 그린다(headless gl + napi canvas). 마법사로 같은 그림이 나오는지 견줘 보았다(평균 차이 5.5/255).
- `clips.js m clips_m.json`: 같은 동작을 3D 선택창 묶음에 넣을 값으로 적는다. **공개 저장소에 넣지 않는다.** `tools/sel3d/druidstaff.mjs` 가 쓴다.

```
NODE_PATH=<three@0.133, gl, @napi-rs/canvas> MODELS=<draen-assets> tools/autorig/staffdruid/bake.sh <out>
python3 tools/autorig/studio_pack.py druid_m <out>/full_m
python3 tools/autorig/studio_sel.py pack druid_m <out>/sel
```

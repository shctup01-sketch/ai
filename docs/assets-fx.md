# 스킬 효과 그림의 출처

## 공통 그림 (rpg/fx/fx.webp)
27 white shapes used by most effects: circles, cracks, flashes, smoke and light. All self-made (`tools/fx/base.py`, numpy and Pillow). They replace the pictures packed from outside effect packs up to version 372, in the same places and sizes.

## 메테오 (rpg/fx/meteor.webp)
- 파인 땅(크레이터), 그 안의 용암 빛, 도는 운석 12장, 돌·흙덩이 8개. 모두 직접 만든 것(외부 그림·모델 없음).
- 만드는 법: `python tools/fx/meteor.py <폴더>` (bpy 필요. 땅을 3D로 파서 게임과 같은 카메라 각도·햇빛으로 렌더) → `python3 tools/fx/meteor_pack.py <폴더>`
- 게임은 메테오를 처음 쓸 때만 이 그림을 받는다. 아직 못 받았으면 예전 그을음 자국으로 대신 보인다.
- 범위(8m)·대미지·대기 시간은 `meteorAt`에 있고, 보이는 것만 `meteorLand` · `metHole` · `meteorImpact` · `metSmoke`가 그린다.

## 플레임 필라 (rpg/fx/pillar.webp)
All self-made. The fire is a 3D gas simulation of our own (`tools/fx/pillar_sim.py`, numpy/scipy, `Q=1.15`), the split ground a Cycles render (`tools/fx/pillar.py`), packed by `tools/fx/pillar_pack.py`. The game draws one stored picture a frame; the old drawing remains as the stand-in until the file has arrived.

## 체인 라이트닝 (rpg/fx/bolt.webp)
Self-made: forked bolts, crawling current, bursts and ground figures grown at random and lit by blurring (`tools/fx/bolt.py`).

## 블리자드 (rpg/fx/bliz.webp)
Self-made: ice clusters, lances and frost modelled and rendered with Cycles (`tools/fx/bliz.py`), packed with snow and gusts grown from noise (`tools/fx/bliz_pack.py`).

## 체인 바인드 (rpg/fx/kchain.webp)
Self-made: chain links, grapnel and stake modelled and rendered with Cycles (`tools/fx/kchain.py`); the torn ground is grown from noise (`tools/fx/kchain_pack.py`).

## 파이어볼 (rpg/fx/ball.webp)
Self-made: two 3D gas simulations of our own (`tools/fx/ball.py`, numpy/scipy; about a minute): the ball flying with its tail (16 frames, a loop) and the burst where it strikes (16 frames). Every fire bolt uses it (skill, plain attack, 파이어스톰's bolt, fire-throwing monsters), at its own size. Damage, reach, cost and speed are untouched; the drawn bolt stands in until the file has arrived.

## 프로스트 볼트 (rpg/fx/frost.webp)
Self-made (`tools/fx/frost.py`): a needle of ice, ice bursting up and breaking, and rings of ice for the feet, rendered with Cycles; cold mist from our own gas simulation (the one in `ball.py`). Also worn by whoever is chilled: monsters slowed by the spell (3 s), a player struck by it (1 s, looks only) and one's own character while 둔화 lasts. Damage, reach, cost, slowing and speed are untouched; the old look stands in until the file has arrived.

## 프로스트 블레이드
Drawn with the shared pictures (vortex, swirl, dust, smoke of `fx.webp`): the whirlwind it was before the blades of ice, which the owner preferred (2027-01-01). Keep it when other spells are redrawn.

## 파이어스톰
Drawn with the fire of 플레임 필라 (`pillar.webp`): several columns turning round one middle, soot and embers, and a burnt patch left on the ground. The older sheet of its own (storm.webp) is gone.

## 마나 샤워 (rpg/fx/mana.webp)
Self-made (`tools/fx/mana.py`, numpy only): a ray-marched cloud with mana glowing inside it, shining rain, splashes and threads winding up into the body. Other players' clouds are seen too now (fainter, twelve at most; not for the light tier). Looks only: 10 s, 6 % a second as before.

## 하늘의 심판 (rpg/fx/judge.webp)
Self-made. The blade is our own model (`tools/fx/judge/render.js` → `tools/fx/judge/sword.webp`); the plates of ground driven up round it, the stone and the soil are rendered with Cycles from scanned CC0 tiles (`tools/fx/judge2.py`, Poly Haven); `tools/fx/judge_pack.py` makes the white-hot blade and its breaking and packs them. One target, one blow, 0.9 s after the cast as before; looks only.

## 아이스 프리즌 (rpg/fx/prison.webp)
Self-made (`tools/fx/prison.py`): ice rendered with Cycles, rime and cold air by numpy. **Reach 3 m → 5 m** (PRR in index.html; the server lets one cast freeze up to 30 instead of 12). The prison of ice stands round anyone frozen, by 프로스트 트랩 and frost weapons too.

## 블랙홀 (rpg/fx/hole.webp)
Self-made (`tools/fx/hole.py`, numpy only): light rays bent round the mass (Schwarzschild), so the burning disk shows over the top and under the bottom of the hole; the ground runs in along a spiral. The wide foggy rings are thin lines now. Looks only: reach 20 m, 6 s, the pull as before.

## 기사 스킬 (rpg/fx/knight.webp)
Self-made. The tower shield, iron plates, horned helm, war banner and blood are modelled and rendered with Cycles (`tools/fx/knight.py`); the sword light, dust (a small ray-marched cloud), fire (our own gas simulation, the one in `ball.py`) and wings of light are computed (`tools/fx/knight_pack.py`, which also packs them). Used by 배쉬, 실드 쇼브, 워 크라이, 타운트, 디펜스, 아이언 월, 실드 워드, 차지, 버서커, 블러드 러시, 언일딩 윌. Looks only; the older drawings stand in until the file has arrived.

## 기사 평타 (rpg/fx/slash*.webp)
All self-made, numpy only. The path of the blade is measured from the sheets (`tools/fx/slash_blade.json`: hilt and point for every picture of the blow) and the surface it sweeps is painted for eight ways (`slash2.py`, then `slash_pack2.py 2`). `slash_m|f.webp`: a hair of light at the folds, hardly any shade. `slash_map_m|f.webp`: how far the picture behind is moved (red across, green down, blue where). The game copies the small box round the blade out of the screen, bends it by the map (`klnPut`) and lays it back before the body is drawn. Dust and blades of grass run into the gap as it shuts. What stands in front of the one who strikes is cut out of both (`kslFront`, `kslCut`): a wall hides the path as it hides the body. The pictures of a knight nobody has seen strike for 90 s are let go. When the pictures of the blow or their times change, the path has to be measured and painted again; the tail must end inside the blow.
`slash3.py` (iron out of the fire, cooling to dark scale) is not in the game; it is kept for a later sword.

## 마법사 보조 스킬 (rpg/fx/grace.webp)
Self-made. The lotus of light, violet crystals and great clock are modelled and rendered with Cycles (`tools/fx/grace.py`); the shell of force, shaft of light, rift and bands of wind are computed (`tools/fx/grace_pack.py`). Used by 마나 실드, 힐, 그레이터 힐, 매스 힐, 블링크, 헤이스트, 아케인 포커스, 타임 스톱 and the scrolls of blessing and holy armour. Looks only.

## 레인저 스킬 (rpg/fx/ranger.webp)
Self-made. Arrows, iron jaws, the frost trap, its crown of ice and feathers are modelled and rendered with Cycles (`tools/fx/ranger.py`); the hawk's eye, the brand of the hunt and the wind behind an arrow are computed (`tools/fx/ranger_pack.py`, which also packs the bands of wind of `grace_pack.py` and the blood of `knight.py`). Used by every arrow a ranger looses and by 에임드 샷, 트리플 샷, 피어싱 샷, 프로즌 애로우, 애로우 레인, 스네어 트랩, 프로스트 트랩 리프, 백 롤, 호크 아이, 윈드 가이드, 윈드 워크, 헌터즈 마크, 스틸 애로우. Looks only.

## 드루이드 스킬 (rpg/fx/nature.webp)
Self-made. Leaves, flowers, vines, roots and the sapling are modelled and rendered with Cycles (`tools/fx/nature.py`); the claws, the paw's print, the full moon and the roar are computed (`tools/fx/nature_pack.py`, which also packs the green wind of `grace_pack.py`). Used by all 13 druid skills: 네이처 힐, 리쥬브네이션, 바크 스킨, 야성의 축복, 생명의 숲, 포효 명령, 대지의 숨결, the two shapes and the four summons. Old drawings stand in until the file has loaded.

The pictures of the four class files (knight, grace, ranger, nature) that belong to another class are released after 90 s without use (`shFree`), so a phone does not keep them after a battle.
- The attacks (쏜 랜스, 루트 스파이크) are roots and soil rendered with Cycles from scanned CC0 bark and mud (`tools/fx/earth.py`, packed into `nature2.webp` by `tools/fx/earth_pack.py`).

## 땅과 몸에 어울리게 다시 칠한 것 (425)
The sheets used to be clean shapes on a dark, rough land. `tools/fx/worn/` paints them again, one script a sheet, from the sheets of version 424 (put them in a folder `orig/`, or as `in_<name>0.webp`, beside a folder `in/` for the results; each script says what it takes): ball2, bliz, circle and sign (ground signs become burnt or cracked ground), grace2, grade (ice, hole), hole2, knight2, leafhue, mana2, rough (shared shapes), soft2, worn (fire). Everything is our own drawing; nothing from outside effect packs.
Rules for new spells: no even ring, no painted emblem, no neon. A mark on the ground is soot, frost, soil or cracks and lies under what stands there; light falls on the ground and fades unevenly; an effect ends as smoke, dust or embers, not by turning transparent.

## 바람 스킬 (rpg/fx/wind.webp)
Used by the mage's two wind spells (`m_gale`, `m_tempest`; their names are written once, in SKD). Self-made by `tools/fx/wind.py` (numpy and PIL): strokes of lightning, the torn shadow of the cloud, scorches, gusts, drifts of dust, dry stalks, swept soil and flattened grass; the leaves are cut from photographs (ambientCG LeafSet017 and LeafSet029, CC0). Gusts, dust and swept soil are grey in the file and take the colour of the ground they blow over (`wndTint`). Over grass leaves and stalks fly, over bare stone grit (`wndGrass`). Dust gives no light of its own: by night less of it is seen, more where a pixie shines and while a stroke falls (`wndLit`). Both end as dust that slows, sinks and lies down (`wndSettle`), and leave swept soil and pressed grass under everything that stands there (`wndMark`).

## 어스퀘이크 (rpg/fx/quake.webp)
Used by the druid's spell `n_quake` (its name is written once, in SKD). Self-made: `tools/fx/quake.py` (Blender, Cycles) breaks a piece of ground into plates that heave up and sink back askew, and models blocks of bedrock and stones, from scanned CC0 rock and mud (Poly Haven `rocks_ground_02`, `brown_mud`); `tools/fx/quake_pack.py` draws the cracks and lays all on one sheet. The old top of the ground is left thin in the picture, so the grass, earth or paving that lies there shows on the lifted plates; what broke open and the blocks take the colour of the ground (`quTint`). The dust is the gusts of `wind.webp`. Another's quake is drawn with fewer pieces, a phone keeps the sheet at half size.

길잡이의 창(`rpg/ui/guide/`): 양피지, 가죽, 못은 ambientCG의 CC0 사진 Paper005, Leather014, Metal049A, SurfaceImperfections003으로 모양과 빛깔을 지어 Blender에서 구웠다.

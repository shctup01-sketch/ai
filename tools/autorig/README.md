# autorig — unrigged mesh to rigged, animated .glb

Turns a plain text-to-3D mesh (Meshy / Tripo: one textured mesh, `.glb`, `.fbx` or `.obj`) into a rigged `.glb` with the
six clips the sprite renderer uses (`idle walk atk skill hit death`), then into game sheets through the normal
`tools/charsprite` pipeline (`c2pack.py`, which also restyles to the knight's pixel strength).

Needs: `pip install bpy` (Blender 5.x as a Python module, headless), numpy, scipy, Node 22 + Playwright (already used by charsprite).

## From an uploaded model to the game

```
# 1. rig + animate (writes the .glb and registers <id> in tools/autorig/models.json)
python3 tools/autorig/autorig.py upload/model.fbx tools/autorig/models/<id>.glb --name <id> --kind auto [--height 1.7] [--style ...] [--props ...]

# 2. look at it (4 directions, close up), fix and repeat step 1 if needed
node tools/autorig/render.js "?ch=<id>&look=1&rows=idle,walk,atk&rk=0.6" look.png

# 3. render 8 directions x 6 clips: bare-handed body -> rpg/chars/<id>/0..5.webp + port.webp (c2pack.py),
#    plus one layer sheet per weapon item the character can hold -> rpg/chars/<id>/w_<item>_0..5.webp, and rpg/chars/weapons.json
python3 tools/autorig/wsheets.py <id>          # (sheets.sh <id> does the same)

# 4. player characters only: add/update the rpg/chars/chars.json entry (walk drift, frame timing, hit frames)
python3 tools/autorig/register.py <id> --cls knight|archer|mage --sex m|f --name 기사
python3 tools/autorig/wsheets.py --manifest     # after registering a new id (the manifest lists chars.json characters)
```

The current player characters (Meshy uploads, Dec 2026; knight_m = rpg/kn is the original hand-made knight scene):

```
python3 tools/autorig/autorig.py <knight_f.fbx> tools/autorig/models/knight_f.glb --name knight_f --height 1.7  --props sword,shield --sway skirt,hair --hip 0.6
python3 tools/autorig/autorig.py <archer_m.fbx> tools/autorig/models/archer_m.glb --name archer_m --height 1.72 --style bow   --sway none --hip 0.6
python3 tools/autorig/autorig.py <archer_f.fbx> tools/autorig/models/archer_f.glb --name archer_f --height 1.68 --style bow   --sway skirt --hip 0.6   # (no hair under the hood: "hair" would grab the quiver)
python3 tools/autorig/autorig.py <mage_m.fbx>   tools/autorig/models/mage_m.glb   --name mage_m   --height 1.72 --style staff --sway skirt,sleeve --hip 0.6 --legs-straight --robe-phys --walk sturdy
python3 tools/autorig/autorig.py <mage_f.fbx>   tools/autorig/models/mage_f.glb   --name mage_f   --height 1.68 --style staff --hip 0.6 --legs-straight --robe-phys --walk elegant   # sway: robe (cloth chains, pushed by the legs), braid
python3 tools/autorig/wsheets.py knight_f archer_m archer_f mage_m mage_f
# mages since v198 (Dec 13): the short-coat models 'Astral Vanguard' (mage_m) and 'Starlit Vanguard' (mage_f), Meshy OBJ uploads. models/mage_m.glb, mage_f.glb were
# re-rigged from those uploads on Dec 23 (the v198 rigs had not been committed):  --height 1.72 --style staff --hip 0.6 --sway skirt --walk sturdy --walk-src knight   (mage_f: --height 1.68 --walk elegant)
# The two lines above for mage_m / mage_f describe the older long-robe models. The game sheets in rpg/chars/mage_* are the v198 bake and were not re-baked from these files.
python3 tools/autorig/wsheets.py knight_m --no-body        # knight_m's body sheets are rpg/kn (already bare-handed); only its layers
python3 tools/autorig/register.py knight_f --cls knight --sex f --name 기사     # archer_m/archer_f 궁수, mage_m/mage_f 마법사 likewise
python3 tools/autorig/wsheets.py --manifest
```

## Render-time pose fixes (models.json options, applied by hero2.html after the clips)

- `"draw": 1` (archer_m, archer_f): a real bow draw instead of hero2's pistol-style aim (the shared `Pistol_Aim_Neutral` /
  `Pistol_Shoot` clips held the bow out in the right hand like a gun, the left hand floating at the face). With it the bow is held
  in the **left** fist (`"hand": "hand_l"`, fingers curled round the grip: hand bone turned so the knuckle line runs up the grip,
  finger bones curled) and placed in world space: top limb canted ~25° out to the right and leaning ~8° toward the target, back
  toward the target; carried (idle/walk/hit) low in the hanging hand, top limb forward-down (~43° below horizontal, a little out).
  While aiming, the torso turns side-on (pelvis/spine yaw, head turned back to the target), the bow arm goes straight out from the
  shoulder with the arrow line at jaw height, and the right hand (three-finger hook, back of the hand out, elbow high behind the arrow) pulls the string (V-shaped string + nocked arrow, both in the bow
  layer) to the jaw by frame 5; on the release frame (6, = chars.json `ka.atk.hit`) the string snaps straight, the arrow is gone
  and the draw hand follows through. `bowDraw()` in hero2.html; 2-bone IK, so any mannequin-named rig works.
  The render also reports where the arrow leaves (the arrowhead of the drawn arrow, `window.SHOT`, printed by render.js as `shot`):
  wsheets.py saves it to `c2out/raw/<id>_shot_<dir>.txt`, register.py writes it to chars.json `shot` (8 x `[x, y, depth]`, 256px-render
  px from the foot point) and rpg/index.html (`shotOrg`) starts the arrow exactly there.
- `"narrow": {"walk": k, "idle": k}` (knight_f, archers, mages): the UAL clips plant the feet about hip-width apart, and the auto-rig
  puts the hip joints wide (~0.18 m half-width), so these characters walked bow-legged next to knight_m, whose feet step almost on one
  line. Each foot's sideways offset from the walk line is scaled by k by leg IK (knee kept in its own bend plane, foot keeps its world
  rotation). `idle` also applies to the base of the bow/staff shots (faded out while aiming: archers keep a wide shooting stance).
  Values: walk 0.26 (mage_f 0.34), idle 0.36 (mage_m 0.35, mage_f 0.41) = about 5 cm (walk) / 10 cm (idle) mean foot offset.
- autorig.py keeps both options when it re-registers a model.

## Weapon layers

Body sheets are **bare-handed**; each weapon item is its own layer sheet on the same grid, drawn over the body:
`rpg/chars/<id>/w_<item>_<sheet>.webp` (knight_m: `rpg/kn/w_<item>_<sheet>.webp`), sheet 0..5, same size/frames/directions as
the body sheet. The clips are the same armed or not (a character without a weapon swings empty-handed).

- Layer pass (`?wl=<item>`, `weapons.js`): only that item is visible, every other mesh of the character is a **holdout** (depth
  only, drawn first), so the parts of the weapon behind the body are already cut out; the ground stays, so the layer carries the
  weapon's own shadow. `?wl=none` = the bare-handed body. Same pixel pass as the body (pix2), restyled with the *body's* stats
  (stylematch), lossless webp with alpha.
- Draw order: body, `off` (shield), `main` (sword/bow/staff). `rpg/chars/weapons.json` lists the items (name, type, slot, class,
  default), the file pattern and per character which layers exist and which item of each slot is the default.
- `weapons.json` (here) is the registry: `builtin` items are hero2's procedural bow/staff, `model` items are normalised .glb files
  in `weapons/`. Every type has a canonical frame (sword/club: grip at the origin, blade +Z; shield: centre at the origin, face +Z,
  top +Y; bow/staff: hero2's), so any item of a type mounts where the type's mount is: hero2's bow/staff hand group, or for
  auto-rigged knights the `mounts` matrices autorig stores in models.json (`--props sword,shield`: right hand / left forearm).
  knight_m mounts through `knight/render.html` (the original knight scene, copied from the scratchpad build with a `wl` hook).

Adding a weapon = one command (normalise + register + render the layer for every character of the class + manifest):

```
python3 tools/autorig/add_weapon.py <model.glb|fbx|obj> --id <id> --name <이름> --cls knight|archer|mage --kind sword|club|shield|bow|staff [--default] [--length m]
python3 tools/autorig/add_weapon.py sword.glb  --id sword_basic       --name "한손검"        --cls knight --kind sword  --default
python3 tools/autorig/add_weapon.py shield.glb --id shield_wood_round --name "나무 원형 방패" --cls knight --kind shield --default --length 0.6
```

It finds the grip itself: sword = the narrow part between the widest cross-section (guard) and the pommel; club = 11 % from the
thin end, thick end = head; shield = thinnest axis is the face, the side with the handle cluster is the back, longer extent is the
height with the narrow end down (round if the extents are within 8 %); staff/bow by length and thickness. `--face=-y --up=z`
override the shield test, `--length` the size (defaults: sword 0.97, club 0.8, staff 1.6, bow 1.24, shield 0.62 m).
Textures are shrunk to 512 px.

**Weapon attack motions** (`--mo`, `mosheets.py`): weapons that are not swung like the arming sword get their own attack sheet.
`tw` two-hand overhead chop (greatswords, great axes, mauls), `th` spear thrust with a lunge (spears; default for `--kind spear`),
`st` dagger stab, `xb` crossbow shot like a pistol (one straight arm, the hand on the grip under the tiller). The motions are keyed in `weapons.js`
(`WPN.mot`: the weapon leads, arms/trunk/hips/lead foot are solved onto it; `xb`: `render.js` patches of hero2's bowDraw). Only the
attack sheet differs (xb: attack + skill) and frame count/hit frame stay the character's, so the game logic is the same:
body `<ns>2<mo>.webp`, shields under the stab `w_<shield>_2st.webp`, and the item's own `w_<item>_<ns>2.webp` is rendered in its motion.
The camera scale per character/set is `wsheets.py MO_RK` (-> `rpg/chars/weapons.json chars.<id>.mo`, the game draws that sheet as much larger).
New item: `add_weapon.py ... --mo tw` -> `wsheets.py` (all sheets) -> `mosheets.py --items <id>` (its attack layer again, in its motion).
`python3 tools/autorig/mosheets.py` redoes every body, shield and item. `slimshaft.py <id> --head z` thins/lengthens a pole weapon's shaft.

**Weapon under shield** (`layerorder.py`): layers are cut out only against the body, so the game would always draw the weapon over the shield. `layerorder.py` renders the default sword and shield together (`?wl=sword_basic+shield_wood_round`), finds per sheet/direction/frame which one is in front, and writes `layerorder.json` -> `rpg/chars/weapons.json chars.<id>.under` (the game swaps the two layers in those cells). Rerun after re-rendering the knights' body sheets.

**Monster props** (not player equipment, no layers): `add_weapon.py <model> --prop --id <id> --name <이름> --kind club|shield|...
--hand right|left [--two-hand] [--for goblin,bandit] [--grip 0.22]` only normalises into `props/<id>.glb` (same canonical frames;
`axe` = club rules with the grip 22 % up the haft and the blade edge along X, 0.9 m; `spear` = club rules, 2.0 m, grip 55 % from the
tip; `crossbow` = lying flat, limbs found as the wide end of the stock axis -> +Z (aim), grip at the narrowest stock section behind
the trigger, 0.8 m) and lists it in `props.json`. Two-hand props also get `hand2` (the support hand, metres in the prop frame).
Now: `club_rough` 거친 몽둥이 (right), `shield_steel` 강철 방패 (Iron Bulwark heater, left arm), `axe_rusted` 녹슨 도끼 (right,
two-hand capable), `crossbow_ornate` 석궁 (right on the trigger grip + left under the fore-stock), `spear_crimson` 창 (2 m, two-hand thrust),
`dagger_crimson` 단검 (0.4 m, `--kind sword --length 0.4`, `reverse_grip` allowed for assassins), `hammer_forge` 대장장이 망치 (0.6 m,
`--kind club --grip 0.16`, blacksmith NPC / kobold smiths). Inputs: .glb/.gltf, .fbx (+ loose Meshy PNGs), .obj, .usd/.usdz.
Check a normalised item: `python3 tools/autorig/propview.py out.png [id ...]` (side and top vertex projections, +Z to the right,
grip origin red, hand2 blue).
Each new upload is one command, e.g.
`python3 tools/autorig/add_weapon.py spear.fbx --prop --id spear_crimson --name 창 --kind spear --hand right --two-hand --for 리자드맨`.

## Secondary motion (`--sway`, secondary.py)

Loose parts get bone chains and a damped-spring follow-through baked into every clip:
- `skirt`: 6 chains around the hips (2-3 bones, crotch to hem) for robes, skirts, tassets and capes below the hips;
- `hair`: one 4-bone chain down the back for a ponytail/braid/long hair (the longest separate strand behind the neck);
- `sleeve`: 2-bone chain per wide sleeve hanging below the forearm.
`--sway auto` (default) detects all three, `--sway none` turns it off, `--sway skirt,hair` picks. Each joint is a spring pulled
toward where the body would carry it (skin weights for the skirt, rigid on the parent bone for hair and sleeves), rest lengths
kept, swing limited (skirt 38, hair 60, sleeve 45 deg), thighs as capsules the skirt can't enter (spine capsule for hair).
Lag is amplified (x1.7-1.9) so it reads in 192 px sprites. Loops (idle/walk) are simulated over 3 cycles and the last is baked,
so they stay seamless. Only vertices of the loose part are re-weighted (hat functions along the chain), body and legs keep their weights.

## Town NPCs (`--style npc`, npcsheets.py)

NPC sheets: `rpg/npcs/<id>/0.webp` idle (16 frames, loop), `1.webp` walk (16, loop), `2.webp` talk (12, played once when the
player opens dialogue) + `port.webp`; same 192 px cells, 8 direction rows, camera, size and knight-matched pixel pass as the players.
`rpg/npcs/npcs.json`: `{id: {name, dir, port, ka: {idle|walk|talk: {r, n, ms, loop}}, walk: 8 x [dx, dy]}}` (ms from the baked clip
lengths at the players' pace; walk = drift per cycle against foot sliding, like chars.json).

```
python3 tools/autorig/autorig.py <npc.fbx> tools/autorig/models/<id>.glb --name <id> --height 1.75 --style npc --npc <preset> [--hold <prop>] [--sway skirt]
node tools/autorig/render.js "?ch=<id>&look=1&rows=idle,walk,talk&rk=0.6" look.png
python3 tools/autorig/npcsheets.py <id> --name "<이름>" [<id> --name ...]
```

| id | preset | hold | notes |
| --- | --- | --- | --- |
| guard 마을 경비병 | guard | spear_crimson | sentry: spear upright, butt on the ground; looks left/right; patrol walk carrying it upright; nods in talk |
| merchant 마을 상인 | merchant | - | rubs hands in front of the belly; waddling walk (upper body rocks over the stance leg); welcoming open arms |
| instructor 훈련 교관 하겐 | instructor | sword_basic | leans on the sword planted point-down at his right side; walk carries it point-down; talk points the blade |
| hunter 사냥꾼 에드릭 | hunter | bow (builtin) | bow hanging in the left hand (plane facing front so the curve reads); scans the distance |
| elder 장로 볼든 | elder | staff_walk | stooped, slow walk (46 frames), leans on a plain walking staff (made procedurally: props/staff_walk.glb); left-hand gesture |
| smith 대장장이 | smith | hammer_forge | hammer resting on the right shoulder (rides with the chest) |
| teleporter 순간이동 안내인 | tele | glow_cyan (builtin) | hands hover palms-up, a small cyan light above the right palm, slow float |
| peddler 떠돌이 상인 | peddler | - | leans under the pack, bouncy heavy walk, cheerful open-arm talk (`--kind humanoid`: the pack makes auto pick blob) |
| cartographer 지도 제작자 | carto | - | looks about; talk points out a direction with the right arm, then explains (talking clip); coat tails on the skirt chains |
| jeweler 세공사 | jeweler | - | glances about; talk raises the right hand to eye level, turning an (unseen, too small at 192 px) gem; tabard hem on the skirt chains |
| leatherworker 가죽공 | leather | - | plain idle/walk; talk holds both hands out at chest height presenting his work, firm nod; apron flaps on the skirt chains |
| tailor 재봉사 | tailor | - | light idle/walk; talk spreads her hands apart as if measuring a length of cloth; skirt + hair bun chains |
| spiritpriest 정령사제 | priest | - | serene idle, unhurried walk (40 frames); talk = calm palm-up blessing with the right hand; auto sway (robe, sleeves, cape) |
| irene 숲지기 족장 아이린 | chief | - | upright (the idle slouch taken out), measured walk (36 frames); talk = slow sweeping welcome of the right arm; auto sway (braids, mantle, skirt, sleeves); `--weights envelope` (heat put the big feather mantle on the arms and stretched the face) |
| seria 탑주 세리아 | seria | - | upright, regal; gliding walk (40 frames, hip bob damped: the gown hides the feet); talk = right palm rises and traces a slow arcane circle, left hand open low; auto sway (gown tiers, sleeves, cape); `--flip` (the long cape trailing behind fooled the facing test) |
| kael 카엘 | arcane (= seria) | - | same regal preset: upright, gliding robe walk, measured arcane palm circle in talk; auto sway (robe panels, sleeves, cape) |
| keeper 창고지기 | keeper | - | plain idle with a glance and walk, welcoming open-arm talk; key ring and apron on the skirt chains |

Holds (`--hold`, autorig.py): the arm is posed by direction targets or a small 2-bone IK (arm reach, elbow pole), carried by the
chest; for ground-touching poles (spear, staff, planted sword, hanging bow) the hand keeps its world orientation so the item stays
upright whatever the clip's chest does. The item is mounted on the hand bone (models.json `mounts.<kind>.item`), loaded by
weapons.js from props.json/weapons.json and baked into the NPC sheets (NPCs have no layer sheets).
Sway: `--sway skirt` for tabards/aprons (auto detection can read a backpack, vest back or cape as hair/sleeves: check the log);
elder and teleporter use auto (robe, sleeves, beard/cape or hair bun).
Faces (models.json, applied while drawing; the .glb stays as it is): the clips bow the head 14 to 17 degrees and the game looks down from 29, so a face under a high forehead of hair or a hat is lost.
`headUp` raises the head by that many degrees; `headSkin: 1` gives a head back to the head bone when the automatic rig hung it on the collar bones (teleporter 98 % of it, cartographer 43 %: it folds with the
shoulders and the face is pressed flat). Set on teleporter, tailor and cartographer. After a new rig look at the head from the game's angle first.

## Monsters (mobsheets.py)

Monster sheets: `rpg/mobs/<id>/0.webp` idle (12, loop), `1` walk (16, loop), `2` attack (12, `ka.atk.hit` = the frame the
bite/strike lands or the arrow/spell leaves), `3` hit (8), `4` death (12, hold the last frame) + `port.webp`; 192 px cells, 8
direction rows, same camera, metres-per-pixel and knight-matched pixel pass as the players (scale 1 = the rig's real size).
`rpg/mobs/mobs.json`: `{id: {name, dir, port, scale, [cell], size {len, height}, ka, walk, [speed], [fly], [cast], [ranged]}}`.

```
python3 tools/autorig/autorig.py <in.fbx|glb> tools/autorig/models/<id>.glb --name <id> --kind <kind> --height <m> [options]
node tools/autorig/render.js "?ch=<id>&look=1&rows=idle,atk,death&t=0.9&rk=1.2" look.png   # check (run from tools/charsprite)
python3 tools/autorig/mobsheets.py <id> --name "<이름>" [--speed 1.2] [--hit 5] [--rk 1.6] [<id> --name ...] [--cast|--ranged]
python3 tools/autorig/trimsheets.py [<id> ...]   # always last: cuts the empty margins out of the sheets (a phone holds them unpacked; 5x less memory)
```
`trimsheets.py` rewrites `rpg/mobs/<id>/N.webp` so each direction row keeps only the box its frames use and records it in mobs.json
`trim` (`{sheet: [x, y, w, h, Y] x 8}`: box inside the cell, row top in the new sheet, frame f at f*w); the game puts every frame back at its
place in the cell, so nothing moves on screen. A monster without `trim` is drawn from full cells as before. Already trimmed sheets are skipped;
mobsheets.py writes full sheets again (and drops `trim`), so run trimsheets.py after it.

A boss with its own sheet list (`"sheets"` in the joints file: more frames, more attacks - the dragon has 9 sheets of up to 30 frames) is too much
for a phone as whole sheets, so it is packed smaller and split by direction:

```
python3 tools/autorig/mobsheets.py draen --name "흑룡 드라엔" --rk 2.7 --colors 128 --cell 336   # --cell: pack into 336 px cells (the zoom alone would ask for 432)
python3 tools/autorig/trimsheets.py --q 95 draen      # --q: WebP quality of the rewritten sheets (high here: split re-encodes them)
python3 tools/autorig/splitsheets.py --q 74 draen     # one file per direction (<sheet>_<dir>.webp), mobs.json "split": 1; the game loads only what it faces
```
`mobsheets.py --q N` stores the sheets at a lower WebP quality when they are not going to be split.
`--name/--speed/--hit/--rk/--colors` belong to the id written before them (`--colors 64`: smaller palette for a big, busy monster over ~1.5 MB); `--cast`/`--ranged` mark every id of that call. `--rk 1.6`:
a large monster (bison, mushroom giant, treant, queen guard) is rendered zoomed out by rk at a higher resolution (render.js `cs`) and
packed into `cell` = round(192 x rk / 1.2) px cells; mobs.json `cell` (= image height / 8) and `scale` 1.2, so the game never
upscales by more than 1.2 (cell x scale = 192 x rk; walk drift is already in player-scale px). `--out assets/mobs` writes the
sheets and mobs.json there (monsters not in the game yet) instead of rpg/mobs.
`--no-render` repacks from the raw renders; `--drift` re-measures only the walk drift (walk strips re-rendered, entry otherwise kept).
Monster walk drift counts a foot as planted near its own lowest point (render.js `drel=1`), so small monsters that never lift a
foot 6 cm still get a drift. Hit frames: quad/snake/bird/spider clips land on 5 (goat 6); humanoid monsters: dagger stab and goblin
claw/jab 3, axe chop / brute slam / caster release 5, bow loose 6 (player `Sword_Attack` 3).

Kinds and motions (all procedural except the humanoid ones, which are the UAL library clips or hero2's bow/staff clips):

| kind | used for | options |
| --- | --- | --- |
| quad | wolves, rat, otter, hare, ram, sheep, goat, bison, boar, fox, hyenas, turtle, toad/frog, lizard | `--motion normal\|light\|fierce\|small\|heavy\|graze\|rear\|bison\|turtle\|toad\|lizard`, `--gait trot\|bound\|hop`, `--ears`, `--rigid-head`, `--no-turn` (squat toad wider than long), `--tail-straighten` (experimental) |
| snake | snake, leech | `--motion snake\|leech`; the coils are unrolled straight at rig time (raised front keeps its side profile), jaw from an open mouth. Snake: lies in a loose S, neck sways (idle); serpentine slither with a strong S wave running to the tail, head anchored steady (walk); coils back into a deep S with the neck drawn back and mouth gaping, snaps forward and down into the bite on frame 5; sharp recoil; writhes, front flops down, lies limp in an S with the head on its side. Leech: inchworm hump wave, lunge with the mouth |
| bird | gull, eagle, corpse crow (`--fly <hover m>`), field crow (ground) | `--motion gull\|eagle\|undead\|crow`, `--wing-open` (folded wings: keep <= 0.25 rad, more tears the feathers) |
| spider | forest spider, venomling, hunter, queen guard | 8 two-bone IK legs traced from the feet back to the cephalothorax (knee = farthest point from the foot-body chord, hip = end of the low femur run; a rear leg routed over the abdomen gets a hip one spacing behind its neighbour; a short contact such as a fang is a stub that barely steps), cephalothorax + abdomen (breathes by scale); `--motion spider\|twitchy\|pounce\|heavy`. Idle: a front leg lifts and feels the air, legs shuffle. Walk: alternating tetrapod, swing feet lift high (knee up) and arc forward, stance feet planted, body bobs and sways. Atk: rears up with the front legs raised high and spread, snaps forward into the fang strike on frame 5 (pounce: crouch, leap with the front legs reaching, land on 5; heavy: front legs stab down). Hit: knocked back, front legs fling up. Death: convulses, flips onto its back, legs curl |
| crab | sand crab | rigid parts, 8 legs, 2 claws, eye stalks |
| humanoid | goblins, bandits, scarecrow, mushrooms, treant | `--style brawler\|sneak\|brute\|puppet\|caster\|bow\|melee`, `--cap` (hat/mushroom cap rigid on the head), `--drop-poles` (delete a stray pole), `--props sword --item <props.json id>` (monster weapon baked into the sheets: dagger_crimson, axe_rusted) |

Humanoid monsters (`--style brute|brawler|sneak|puppet|caster`, or any style with `--item`) get a procedural layer, `mob_kit` in
autorig.py: poses built on the mesh's own rest pose, spine bends per bone, 2-bone leg IK onto planted feet (heel/toe roll), a walk
cycle with the stance feet sliding back at constant speed, arm IK onto world points and the held weapon's blade aimed by direction.
Also for monsters only: an ankle detected far behind the knee (heel roots, claws) is moved under the knee, and with `--style brute
--cap` the joints are found on the body below a cap much wider than the shoulders (mushroom giant: the arms were found inside the cap).
- `brute` (treant, mushroom giant), all procedural: heavy breathing idle with the weight rocking; walk (48 f) = slow heavy stomps
  (knee lifted, foot comes down late and hard, hips ride over the stance leg and dip on impact, trunk rolls side to side, arms swing
  with lag); atk (36 f) = steps in, rears back with both arms raised (with `--cap`: wide, clear of the cap), short strain, both
  fists hammer down forward with a stomp on sampled frame 5, follow-through, slow recovery; hit = rocked back, arms flung forward;
  death = treant: buckles and topples forward stiffly like a felled tree, bounces once (with `--cap`: Death01).
- `melee --item <weapon>` (bandits): idle/walk/hit/death stay the library clips, atk (37 f) is procedural instead of the knight's
  spinning `Sword_Attack`: dagger = guard, short draw to the hip, quick step-in stab at chest height, point forward (frame 3);
  axe/club/hammer = axe swung up over the right shoulder, held, diagonal overhead chop with a step in (frame 5).
- `brawler` / `sneak` (goblins): library idle/walk (half-crouch / sneaking crouch); atk procedural: brawler = claw cocked beside
  the head, raked down and across with a step in; sneak = darting low lunge, right hand stabbing forward, hop back (both frame 3).

Gallop (sheet 5, quads only, opt-in with `--run`; off by default since Dec 2026: the game's monsters walk even when chasing, at a
quicker cadence, the walk frame time may drop to 0.25 x its base): with `--run`, `rig_quad` also bakes a `run` clip (rotary gallop, 24 frames: duty 0.3, stride 1.4 x leg length, body 0.09 x leg length lower,
flight phase, spine gather/stretch; hop/bound gaits use their own pattern; turtle/toad/lizard have none). autorig registers it in
models.json `clips.run`; mobsheets.py then packs `5.webp` (12 frames, loop) and writes `ka.run` and `run` (drift per gallop cycle,
measured with render.js `rows=run`). The game plays it instead of the walk while the monster moves faster than `RUNV` (1.6 m/s:
chasing, running home), frame time matched to the speed from `run` like the walk.

Quad clips (Dec 2026 rework): walk strides 1.08 x leg length with a 0.42 lift (body 0.07 x leg length lower so the stance legs reach; at 0.78 the legs barely showed moving at sprite size), stance paws peel off at the end of the stance and swing paws fold up under the wrist/hock (`paw` = world paw pitch); the body bobs, rolls and sways with the diagonal pairs. Attack: weight back onto the hind legs (head low, tail up) -> spring, the front paws land a stride ahead and the hind feet hop after them -> bite on sampled frame 5 with a head shake -> step back. Hit: knocked back, front paws off the ground, head thrown up. Body translations (`body_t`) move the whole body: FK.run(off=) carries the pelvis offset to every child (before, only the hip bone moved, so lunges stretched the hind legs). Tail skin goes to the tail chain only where it is nearer the tail than the hind legs.

Gravity / physics pass (quads): death (54 f, 1.8 s) is staged like a real collapse: the killing blow throws the head up, the front legs buckle first, the body wobbles, then tips onto its flank with an accelerating (t^2) roll and drop, hits the ground with a small damped bounce, head and tail whip down a beat later, one last breath and hind-leg twitch, then still. The legs stay IK'd all the way (planted, then carried by the body, folded and limp, never through the ground; the legs on top droop toward the ground). Leg IK carries the body's roll (knee plane and leg twist follow `root_r`). Attack: the chest compresses when the weight lands on the front legs and rebounds. Hit: an impulse and a damped spring back (overshoots the stance once), the chest sinks as the front paws land again.

Skin check: Blender's heat solver sometimes "succeeds" on a voxel grid while giving whole limbs no weight (the furry wolves got 0 on every leg bone, so their legs rode on the spine and slid along with the body: "walking without moving the legs"). `skin()` now rejects a grid that leaves more than 30% of the bones, or any bone in `need` (quads: every upper/lower leg bone), without weight and tries the next grid size, then falls back to distance weights.

Standard straightening (every quad): a head/neck modelled turned to one side is yawed back onto the centre line and applied as the
rest pose. Flying monsters (`fly` in models.json/mobs.json) cast no body shadow; render.js draws a soft blob shadow at the foot point.

## Options

| option | meaning |
| --- | --- |
| `--kind auto\|humanoid\|quad\|blob\|crab\|snake\|bird\|spider` | auto prints what it picked and why (wide T/A silhouette or tall & narrow -> humanoid; long & low on 3-4 ground contacts -> quad; else blob) |
| `--height` | target height in m (default humanoid 1.8, quad 1.0, blob 0.9). Size to match `rpg/kn`: ~1.7 for a standing knight-sized figure |
| `--flip` | turn 180 deg after the automatic facing test (if the test got it wrong) |
| `--style melee\|caster\|bow\|staff` | humanoid attacks. `melee` (default): sword swing + spin slash, embedded. `caster`: spell cast + spinning big cast, embedded. `bow`/`staff`: hero2's own archer/mage clips and weapon (draw-and-shoot / fire orb), exactly like the current archers and mages |
| `--props sword,shield` | humanoid knight: stores sword (right fist) and shield (left forearm) mounts in models.json and holds the shield arm in a guard (forearm across the front) in every clip except death. The items themselves are weapon layers (above), not part of the body |
| `--sway auto\|none\|skirt,hair,sleeve` | secondary motion chains (below) |
| `--weights heat\|envelope` | skinning method (heat falls back to envelope by itself; try envelope when a big mantle/cape over the shoulders tears or drags the face) |
| `--hip F` | humanoid: hip joint height (x height). Coats, robes and tassets hide where the legs join, so the crotch falls back to 0.47 and the hips sat at 0.53: the thighs bent low under the coat and the legs looked short in motion next to knight_m. The player characters use 0.6 |
| `--sleeve-low F` | humanoid: wide hanging sleeves reach down to F x height above the crotch (default 0.18), keeping the torso off them |
| `--tex 1024` | shrink textures above this size (0 keeps them) |

## What it does

1. **Load + normalise.** Imports glb/gltf/fbx/obj, bakes any modifiers/transforms, joins all parts into one mesh. If the model has
   no image texture of its own, it builds a material from loose maps next to the file (`*_texture.png`, `_normal`, `_roughness`,
   `_metallic`, also `_basecolor/_albedo/_diffuse`). Scales to the target height, feet at y=0, centred (humanoids on the feet).
   Facing (front = glTF +Z, as hero2 expects): humanoid — toes stick out further than heels; quad — far more surface hangs past
   the front legs (head + neck) than past the hind legs. Quads standing along X are turned 90 deg.
2. **Humanoid skeleton** from slices of the T-pose (sampled evenly over the surface): crotch (legs join; short dresses/tassets
   that never split fall back to 0.47 x height), armpit (front half only, so capes and quivers don't fool it; clamped to sane values),
   arm centre line out to the finger tips (elbow 35 %, wrist 69 % of the arm), knees/ankles/toes/heels per leg, neck/head from the
   shoulder line. Bones and names are the Quaternius/UE mannequin rig (`root pelvis spine_01..03 neck_01 Head clavicle/upperarm/
   lowerarm/hand_l/r thigh/calf/foot/ball_l/r`, plus non-deforming fingers/leaf bones). Each bone gets the UAL library's bind
   frame, swung onto this mesh's limb, so the library's world rotations carry over 1:1: A-pose or drooping arms are corrected
   automatically, the rig also plays hero2's shared clips directly, and the hand frame matches hero2's bow/staff grip.
3. **Weights**: Blender's automatic (heat) weights on a watertight voxel copy (outer shell only; another voxel grid is tried if
   Blender's solver fails), copied back by nearest points (so UV-seam duplicates get identical weights: no tearing), with region
   rules (legs never on the arms/upper torso, left never on right, forearms never on the torso), 4 influences, normalised.
   Fallback: distance (envelope) weights.
4. **Clips**, embedded with the exact names:
   - humanoid: retargeted from `tools/charsprite/c2/ual.glb` (the same Quaternius library the archers/mages use) —
     idle `Idle_Loop`, walk `Walk_Loop`, atk `Sword_Attack`, skill = the same swing with a full turn and a hop, hit `Hit_Chest`,
     death `Death01`; pelvis motion scaled to this rig's hip height.
   - quad: procedural on an IK leg rig — idle (breathing, looking around, tail sway), walk (diagonal trot, stance feet planted and
     sliding back at constant speed, so hero2's stride measurement works), atk (crouch, lunge, head snaps into a bite),
     skill (rears up on the hind legs and howls), hit (recoil + head jerk), death (legs buckle, rolls onto its side).
   - blob: 3 stacked bones with height-band weights, squash & stretch by bone scale — idle (breathing), walk (hops),
     atk (wind back, lunge), skill (big spinning jump + slam), hit (squash + wobble), death (melts flat). Two hidden
     "feet" bones slide under it so the walk stride can be measured.
5. **Export** one .glb (mesh + armature + 6 animations), and with `--name` an entry in `models.json` that `render.js` injects into
   hero2.html's character list at serve time (hero2.html is never edited; a registered id overrides a built-in one).

## Files
- `autorig.py` — the tool. `secondary.py` — sway chains + spring sim. `render.js` — h2run.js + the models.json injection + weapons.js.
  `wsheets.py` — layered game sheets + rpg/chars/weapons.json (`sheets.sh` calls it). `add_weapon.py` — new weapon item / monster prop.
  `weapons.js`, `weapons.json`, `weapons/` — items. `props.json`, `props/` — monster props. `knight/` — knight_m's renderer (`kn.js`).
  `register.py` — chars.json entry. `models.json` — registry. `models/` — rigged outputs used by the game sheets.
- `tests/make_tests.py` — builds unrigged test inputs in `tests/in/` (Quaternius humanoids baked to static meshes, one in an A-pose,
  40x too big and facing backwards; the farm animals from `zombie/assets`; a primitive wolf; a slime). `out/` — test outputs.

## Timing (4-core container)
autorig: 1–10 s per model (FBX import of a 12 MB Meshy file ~1 s, heat weights 0.5–4 s, clip baking 1–3 s).
wsheets.py: ~1.5–2 min of rendering per pass (body or one item; 8 directions x 6 clips, SwiftShader, 4 jobs) + ~1.5 min of
c2pack for the body and ~0.5 min of pixel pass per layer. add_weapon.py for a knight item: ~5-8 min (2 knights).

## Known limits
- Humanoids must be in a T- or A-pose (arms clearly away from the body). Arms down / hands on hips will not rig correctly.
- Secondary motion is a per-joint spring, not cloth: no self-collision, the skirt is 6 strips (wide strides can show a gap
  between strips at close range; at 192 px it reads as a flaring hem). Hair that lies on the back (archer_f hood) is not found as a
  separate strand; detection can mistake tassets for sleeves, so knights/archers use an explicit `--sway skirt,hair`.
- Weapon layers: the body's shadow is not cast onto the weapon and the weapon's shadow is not cast onto the body (each pass has
  its own shadow on the ground only). Unarmed characters keep the armed clips (a knight without a sword swings an empty fist).
- Fingers are not skinned (mitten hands); weapons modelled into the mesh follow the hand they touch (check them in the look render).
- Quads: tails are found only when they stick out behind the rump (a tail hanging down the hind legs is left on the pelvis);
  wings, extra limbs, long necks (giraffe) and very short legs (lizards) are not handled specially; a jaw is not rigged (bite = head snap).
- Blobs: the whole body squashes; separate parts (arms of an elemental, a ghost's tail) are not animated on their own.
- `register.py` only accepts humanoids.

# Draen server

Authoritative multiplayer server for the village RPG in `../rpg/index.html`.
Node.js 20+ (tested on 22), one dependency (`ws`). Sized as a free test server (~30-40 players)
but split along the seams a large deployment (3,000+ CCU) needs.

```
npm install
npm start                    # http://localhost:8080/health , ws://localhost:8080/ws
npm test                     # node --test (rules, movement validation, AOI, codec, gateway e2e)
npm run bots -- --spawn --n 30 --dur 60      # load test against a child server
npm run grid                 # regenerate ../rpg/town/grid.bin after grid.png changes
```
Open the game against it: `rpg/index.html?server=ws://localhost:8080/ws` (once the client speaks the protocol).
Deploying for free: see [DEPLOY_KO.md](DEPLOY_KO.md). Wire format: [PROTOCOL.md](PROTOCOL.md).

## Layout
```
server/
  shared/rules.js      every gameplay number + shared formulas (UMD: require() or <script> -> window.DRAEN_RULES)
  shared/protocol.js   wire constants + reference snapshot applier (UMD -> window.DRAEN_PROTO)
  src/index.js         process entry: store -> bus -> world -> gateway
  src/config.js        env settings
  src/gateway.js       HTTP (/ and /health) + WebSocket (/ws): login, limits, routing to zones
  src/bus.js           message bus seam (LocalBus in-process)
  src/world.js         zone directory, channel sharding, fixed-step loop
  src/zone.js          one map instance: players, combat, events, AOI snapshots
  src/mob.js           mob spawn (elite roll) + AI (wander/chase/bite/leash/respawn)
  src/combat.js        hit/damage/gold rolls (pure)
  src/player.js        player entity + persisted profile
  src/aoi.js           uniform spatial grid
  src/map.js           collision grid (grid.bin) + spawn table from town.json
  src/codec.js         encode/decode (JSON v1; swap for binary here)
  src/store.js         Store interface, JsonFileStore (atomic), MemoryStore
  src/db.js            accounts, login tokens, characters in SQLite (node:sqlite, DATA_DIR/draen.db)
  src/api.js           HTTP JSON API /api/*: register, login, character create / save / delete
  src/live.js          WebSocket /live: everyone on a realm (all maps and dungeons), who sees whom, chat
  src/ratelimit.js     token bucket
  src/wild.js          the realm's monsters on /live: spawn sites, AI, hits, kill tickets (stage 3)
  src/terrain.js       world ground for them: town grid + world blocks, line of sight, A* paths, reach on foot
  src/png.js           small PNG reader (world blocks)
  src/tickets.js       kill tickets handed to the top damage dealer (in a party: a part for everyone near), taken once by the kill op
  src/party.js         parties (pty on /live): invite, leave, put out, what is shared of a kill; kin / bond / allies for skills on friends
  shared/party.json    every number of the party rules, sent to the client on entering
  tools/grid2bin.js    grid.png -> grid.bin (pure Node PNG decode; verified cell-for-cell against PIL)
  bots/bots.js         headless load-test clients
  test/*.test.js       node --test
  Dockerfile, Dockerfile.dockerignore, render.yaml, DEPLOY_KO.md
```
Map data is read from `MAP_DIR` (default `../rpg/town`): `town.json` (`grid` meta, `spawn`, `yaw`, `ws`)
and `grid.bin` (16-byte header `DGR1`, GW, GH, flags; then 1 bit per cell, LSB first, row-major,
1 = blocked). Remember to commit `rpg/town/grid.bin`.

## Configuration (env)
| var | default | meaning |
|---|---|---|
| `PORT` | 8080 | HTTP + WebSocket port (PaaS sets it) |
| `HOST` | 0.0.0.0 | bind address |
| `MAX_PLAYERS` | 40 | players in the world at once (`/live`; the control room's own limit counts too, the smaller holds) and connections on the old `/ws`, per process |
| `TICK_HZ` / `SNAP_HZ` | 20 / 10 | simulation / snapshot rate |
| `ZONE` | town | map players log into |
| `CHANNEL_CAP` / `MAX_CHANNELS` | 150 / 4 | players per channel, channels per map |
| `STORE` | json | `json` (files under `DATA_DIR/players`) or `memory` |
| `DATA_DIR` | ./data | JSON store and `draen.db` (accounts + characters) location |
| `DB_FILE` | DATA_DIR/draen.db | account database file |
| `MAP_DIR` | ../rpg/town | town.json + grid.bin |
| `SAVE_EVERY_S` | 60 | periodic save per player (staggered); also saved on logout and SIGTERM |
| `MAX_MSG_BYTES` | 2048 | max frame size |
| `MSG_RATE` / `MSG_BURST` | 30 / 60 | per-connection message token bucket |
| `MAX_CONN_PER_IP` | 8 | loopback exempt |
| `TRUST_PROXY` | 0 | 1 = take client IP from X-Forwarded-For, but only when the connection comes from a proxy in `TRUSTED_PROXIES` |
| `TRUSTED_PROXIES` | loopback | whose X-Forwarded-For is believed: `loopback` (Caddy/nginx on this machine), `private`, exact addresses, IPv4 ranges (`10.1.0.0/16`), or `*` (any — only behind a host edge that always rewrites the header, e.g. Render). The address used is the last one a trusted proxy wrote; what a client put in front is ignored. With `*` the game takes the first entry, but the control room (/admin) takes only the last one - the one the nearest proxy wrote - so a typed header cannot dodge its locks. Add `hops:N` (e.g. `*, hops:1`) when exactly N proxies stand in front: the Nth entry from the end is used everywhere |
| `IDLE_TIMEOUT_S` / `HELLO_TIMEOUT_S` | 90 / 10 | |
| `ORIGINS` | (any) | comma list of allowed `Origin`s, e.g. `https://shctup01-sketch.github.io` |

## What the server owns
Ported from the client (`MT`, `spawnMob`, `updateMobs`, `dmgRoll`, `hurtMob`, `pcHitChance`,
`mobHitChance`, `mobAttack`, `hurtPlayer`, `killMob`, `gainExp`, `need`, `stats`, `CLS`, `EQ`, `dice`)
with the design-doc table on top (all in `shared/rules.js`):

- **Mobs**: spawned from `town.json spawn` (wolves=`hungry`, `young`, `grey`, `boss`, scarecrows), `free()` jitter,
  idle/wander (0.9 m/s), aggro by type radius (young never aggro), chase 3.0/3.3 m/s, bite when within
  0.9 m + radii (cool 1.7-2.2 s, lands at 0.34 s if within 1.5 m + radii), hit stagger 0.44 s,
  leash 13/16 m or target dead/gone/in a safe region -> walk home with full heal, respawn after `re` s.
  Mobs with no player within 40 m sleep. Multiplayer: one target per mob (first in aggro range, else first attacker).
- **Elites**: `hungry` is a fixed elite type (stats already include it). 5% of `young`/`grey` spawns roll
  정예: HP x1.4, flat damage x1.15 (rounded), exp & gold x1.5, name prefix `정예 `, flag bit 1.
- **Combat**: hit chance, dice, 5% crit (max dice x1.5), skills s1/s2/s3, AC damage absorb, DR.
  Attack interval = 1.3 s / (1 + sum of attack-speed bonuses), no cap; all buffs stack (move: largest wins).
- **Rewards**: owner = top damage dealer still online; gold base x(0.7..1.3) (boss: 1500..2600),
  exp x level-difference rule, potion drop chance, boss: 5 potions + armour scroll + 50% weapon scroll
  + 10 random buff potions. Everything goes straight into the owner's inventory.
- **Items**: 하급 체력 물약 45-60 HP, 1.5 s shared cooldown; 용기/사냥꾼/지혜 (drop-only, class-bound, 10 min);
  신속 물약 (shop, 5 min). Shop at the merchant: potion 30, 신속 200 루엔.
- **Movement**: client-reported, validated by a distance budget (speed x 1.15, 0.3 m slack, <= 1 s banked) and the
  same collision grid (body check with 0.9 x radius + centre-line wall check); violations get `fix`.

Not (yet) server-side: entity-entity bumping, NPC dialogue,
enchanting (profiles store `en`; add an `en` message when needed), PvP, party exp share.

## Architecture and scaling path

```
browser --wss--> [gateway] --bus--> [zone town-1] [zone town-2] ...      store (JSON now)
                    |  login, limits, routing        sim 20 Hz, AOI, snapshots
                    +-- sess.<sid> <------------------ encoded strings
```
- **Gateway** holds sockets only. It looks a zone up in the directory (`world.assign`) and from then on
  speaks to it purely through bus topics: `zone.<id>` (join/leave/msg objects), `sess.<sid>` (already-encoded
  frames back), `chat.global`.
- **Zone** = one channel of one map. It never sees a socket; its only outputs are bus publishes and `store.save`.
- **Channels**: `world.assign` fills `<map>-1` up to `CHANNEL_CAP`, then opens `<map>-2` ... up to `MAX_CHANNELS`;
  empty extra channels close after 5 min.
- **Store** interface (`load/save/close`) with an atomic JSON-file default.

To go big (3,000+ CCU), nothing in the zone/gateway logic changes:
1. **Bus**: implement `publish/subscribe` over NATS (preferred: subject per zone/session, low latency) or
   Redis pub/sub; serialise `zone.*` payloads with the codec; select it in `index.js` by a new `BUS` env var.
2. **Zone processes**: a `zone-main.js` that creates `World` without a gateway and subscribes its zones;
   one process per core, each hosting a few channels (150-200 players each at the measured cost below).
3. **Directory**: zones heartbeat `{zoneId, map, players, host}` into a Redis hash; `assign()` reads it
   (fill-lowest-channel policy stays the same). Add a login lease (`SET player:<key> <gw> NX EX 30`) so a
   name cannot be online twice across gateways.
4. **Gateways**: N stateless processes behind a load balancer with WebSocket support and sticky sessions
   (cookie or IP hash) - a socket lives on one gateway; zones are reached via the bus.
5. **Store**: `PgStore` (jsonb row per character, upsert) with optional Redis cache/write-behind; select by `STORE`.
6. **Wire**: switch `codec.js` to a binary encoding (the snapshot rows are already flat numeric arrays);
   expect ~3-4x fewer bytes. Event fan-out can be bucketed per AOI cell if a channel gets much denser.

## Load test results
Run on the development container (bots and server on the same machine, so the server gets roughly half
the CPU; loopback network). `node bots/bots.js --spawn --n N --dur D`.

| bots | duration | tick avg | tick max | out per client | msgs/s per client | server out total | fixes | disconnects | RSS |
|---|---|---|---|---|---|---|---|---|---|
| 30 | 90 s | 0.47 ms | 7.5 ms | 3.2 KB/s | 10.5 | 97 KB/s | 2 | 0 | 66 MB |
| 150 | 60 s | 2.44 ms | 18.2 ms | 12.8 KB/s | 12.3 | 1.9 MB/s | 0 | 0 | 80 MB |
| 150 | 120 s | 2.54 ms | 22.1 ms | 10.5 KB/s | 11.8 | 1.57 MB/s | 2 | 0 | 70 MB |

All bots spawn in the village, so the first ~30 s every bot sees every other bot (the worst AOI case);
the 150-bot rows are dominated by that crowd. The tick budget at 20 Hz is 50 ms: 150 players in one
crowded channel use ~5% of it. Bandwidth, not CPU, is the first limit on a free host (150 x 12.8 KB/s
= 1.9 MB/s), which is why channels are capped and a binary codec is on the path above.
Errors seen were only gameplay refusals (`cd`, `no_target`: bot timing races), no protocol errors.

## Accounts and character saves

The game client talks to this server when it is opened with `?server=<host>` (for example
`index.html?server=localhost:8080`). Accounts (scrypt-hashed passwords), login tokens (30 days,
stored hashed) and each character's save live in `DATA_DIR/draen.db`; see `src/api.js` for the
endpoints. The client keeps a mirror of its characters in the browser and sends each save within a
few seconds; a save that could not be sent wins over the server copy at the next login and is sent
then. Without `?server=` the game stays fully offline as before. Node 22.5+ is needed (built-in SQLite).

## Live world and chat (`/live`)

In online play the client also opens `wss://<host>/live` and says hello with its login token and
character id. Each realm (드라엔 / 잿빛 장막 / 핏빛 달) is one room; the whole world, dungeons
included, is one coordinate space, and a 40 m grid sends each player the nearest 80 players within
about a screen (10 updates a second: who came into view, who moved, who left, with their look,
weapons, level, guild and title). Chat: nearby (30 m), whole realm (once per 5 s) and whisper by
name. One character per account is in the world at a time; a second login closes the first.
Player positions still come from the clients.

## Monsters and combat on the server (`/live`, stage 3)

Each realm runs its own monsters (`src/wild.js`) on the ground the client walks on (`src/terrain.js` reads
`rpg/world/world.json`, the town grid and the 0.5 m world blocks with `src/png.js`). Spawn sites are the offline game's
(town lists, bosses, the 16 m cells with the same hashes, zone density and ground richness), woken only near players.
The monster AI (idle, wander, chase, go home, attack on its sheet's hit frame, paths round rocks and walls) runs ten
times a second, and each player gets the monsters within about a screen in the same snapshot as the players
(`ma` new rows, `mu` moves / HP (a 7th value 1 while it is frozen stiff), `mr` gone). Monster stats, pace and attack timing come from `shared/gamedata.json`
(`node tools/gamedata.js` rebuilds it from the client).

- **Hits** (`h {L: [[id, damage, stun s, slow s]]}`): must reach (18 m + the monster's size from the player's server
  position), keep within the player's hit rate and a hit size from their level, class and weapon enchant; the server
  keeps the HP, and every player near sees it.
- **Monster attacks**: the server rolls them against the player's defence (`df {ac, ev, dr, mr}`, bounded by level) and
  sends `mh {id, v, k}` (melee, arrow or spell). Players marked down or in a safe area near a town (`mv` flag `f`) are
  left alone.
- **Summons** (`pt {L: [[index, x, z]]}`): a druid's pets are known to the server; a pet's blow (`h` with its index) is
  measured from the pet and draws the monster to it (unless its owner hit it in the last 3 s), which then bites the pet
  (`mh` with `pt`). Taunt sends a zero hit that turns a monster on the player; stun, slow and root are bounded (bosses less).
- **The dragon**: roars first, then bites, claws, sweeps its tail (everyone within 5.2 m) or breathes fire (from 5-12 m too;
  everyone in the sweeping cone burns every 0.28 s), timed from its own attack sheets; sent as anim codes 4-7.
- **Player HP**: the client reports HP with its moves (`mv` `h`, `hm`, max bounded by level); the server takes the monsters'
  blows off its own count and lets healing (potions, skills, regeneration, shields) back on only as fast as a bank of 1.5x
  max HP refilled at 30% of max + 40 a second. Below 0 by that count the player is down (`hp {v: 0}`): their hits are
  ignored and monsters leave them until their client shows them down and up again. `hp {v}` also caps a client that runs ahead.
- **Walls**: a walk (a move of under 20 m) into or through ground the server holds blocked is refused and the player is
  put back (`pos`); the server's ground matched the client's `blocked()` at every one of 39,000 sampled points (towns,
  fields, dungeons). A short hop is checked too: the landing must be reachable on foot from where the player stood
  (`Terrain.reach`, a small search round the wall). Walking speed is not limited.
- **Teleports** (a move of 20 m or more) pass only when the server can name them, otherwise the player is put back
  (`pos {x, z, j: 1}`, the client jumps there):
  - a portal or stairs: the player stood on its mouth (radius + 3 m) and lands within 4 m of where it leads;
  - a town arrival (teleporter NPC, return scroll, revive), the hero spawn, the market entrance and its exits;
  - blink and the random teleport scroll ask first (`tp {k: 'blink' | 'rand'}`): blink only for a mage (8.6 m), the
    scroll only if the saved bag holds one (41 m); the grant lasts 1.5-2 s and is used once;
  - logging back in more than 30 m from where the player left (not at a town) puts them back where they left
    (kept in memory, so a server restart forgets it).
- **Kills**: when a monster dies, the player who did the most damage gets `kill {id, tk, ty}`; the kill op takes that
  ticket once (`src/tickets.js`, 10 minutes) and rolls EXP and drops for that monster where it fell. With tickets on, a
  kill without one is refused (scarecrows excepted). `WILD=0` keeps the stage 2 rules (client monsters, checked kills).

## The economy is judged by the server (stage 3/4)

Everything that creates value is rolled on the server: `src/econ.js` (the rules, ported from the client) and `src/ops.js`
(the actions), served as `POST /api/op/:cid {op, a, data}`.

- **Kills** (`kill`): with the live world's monsters (above) the kill is a ticket the server handed out. Otherwise (`WILD=0`, or no live server) the client reports which monster died where; the server checks the type lives near that spot
  (`src/where.js`, from `rpg/world/world.json`), the player's live position (within 60 m, when connected to `/live`), a
  kill-rate and monster-HP-per-second budget, boss cooldowns per realm, and an elite budget. EXP (level gap, buffs, druid pet
  share, level-ups, base skills), 루엔 and item drops are rolled here; drops get server ids.
- **Pick-ups** (`pick`): only drops the server handed to this character, once, with bag room.
- **Shop** (`buy` / `sell`), **enchanting** (`enchant`), **a spell into a knight's sword** (`imbue`: uses up the spell book and writes the sword's `mg`), **crafting** (`craft`), **bag expansion** (`bagx`).
- **Cash**: the balance lives on the account (`accounts.cash`); `cbuy` spends it in the cash shop. `cpay` charges it with test
  payments only when `CASH_TEST=1` is set (off by default; the install script writes `CASH_TEST=0`).
- **Saves** (`PUT /api/char/:cid` and the `data` sent with every op) are guarded: level/EXP, 루엔, the item multiset (bag +
  equipment + counters), skills, bag size, cash purchases and buffs can only go down. The few gains made on the client by
  rule (reading a skill book, a base skill by level, a druid's gift skills, a buff scroll's time) are allowed when what pays
  for them is gone in the same save. Anything else that went up is clamped back and returned as `g`; a save older than the
  last op (`gs` behind) keeps the stored values.
- **캐시 거래소** (`src/exchange.js`, `dxls` / `dxsell` / `dxbuy` / `dxcan` / `dxcol`): the only exchange. Players sell 캐시
  (the account's cash) to each other for 루엔 at their own prices, in lots of 100; the seller pays a 5% fee in 캐시 (held
  with the order, given back for what does not sell); an account trades at most 20,000 캐시 a day and not at all in its
  first 7 days. The item market is closed: `src/legacy.js` hands every old listing back to its owner at start-up
  (`src/market.js` only keeps the bag helpers the stalls use). Items change hands at stalls and by 1:1 교환.
- **혈맹** (`src/guild.js`, `gls` / `gme` / `gmake` / `gjoin` / `gleave` / `gday` / `gdon` / `gnt` / `gput` / `gget` / `gbuy`):
  real guilds shared per realm. Founding (Lv20, 50,000 루엔), joining from the realm's list (up to the level's member cap),
  attendance and donations (contribution points per member, guild EXP and levels), the lord's notice, a shared warehouse
  (anyone can take out; leaving returns your own deposits, the lord leaving dissolves it), the shop paid in contribution.
  Members' kills feed the guild's EXP, and the guild level's EXP bonus is applied to kills by the server.
- **자판대** (`src/stall.js`, `vdls` / `vdinst` / `vdreg` / `vdsx` / `vdbreg` / `vdbx` / `vdcol` / `vdtake` / `vdnm` / `vdrm` /
  `vdbuy` / `vdss`): players' stands on the 드라엔 시장 lots, shared per realm. A permit (설치권, from the cash shop) puts up
  one stand per character on a free lot (near it) for its days, or extends the stand already up. The owner lays out goods
  (taken out of the save) and buy orders (their gold held on the stand); other players in the market buy from it and sell
  into it while the owner is away; sales and bought goods wait on the stand until collected. A stand whose time ran out keeps
  everything but nobody can trade with it; taking it down returns the goods, the sales and the held gold. Online there are no
  hired sellers or passing buyers: every stand is a player's.
- **1:1 교환** (`src/trade.js`, `trls` / `trpost` / `trunpost` / `trask` / `tracc` / `trno` / `trset` / `trlock` / `trok`): between
  two players online on the same realm. One puts up a request on the realm's board (with a note), another asks, the first
  accepts; both lay out goods (bag cells, checked against the save) and 루엔, press 확인 and then 교환. Any change to an offer
  takes both 확인 off. When both have pressed 교환 the server checks both saves again (goods, 루엔, bag room) and swaps them in
  one transaction; the other player's stored copy moves on a step, so a save they send from before the swap cannot undo it.
  Boards and sessions live in memory (a restart only cancels open trades).
- A new character starts from the server's starting state, whatever the client sent.

`shared/gamedata.json` is the client's own tables (monsters, drop tables, items, skills, recipes, cash shop), dumped
by `node tools/gamedata.js` (Playwright). Re-run it after changing those tables in `rpg/index.html`.

Not on the server yet: monster HP, movement and damage still run on the client (the server bounds what a kill can be worth,
not whether the fight happened). Every economy action (shop, enchant, craft, cash, 거래소, 혈맹, 자판대, 1:1 교환) is a
server op online; offline play keeps its single-player simulation (hired sellers, NPC traders).

## 시험 운영 (베타 테스트)

- 운영실의 **시험 운영** 화면에서 기간, 신청 등급, 14세 미만 허용, 참여 인원 상한(기본 20,000), 동시 접속 상한, 기록 보관 기간, 캐시 상점을 정해요. 비워 둔 값은 아무도 막지 않아요. 다만 동시 접속은 비워 두어도 `MAX_PLAYERS`가 걸리고, 14세 미만은 허용을 고르기 전까지 새로 가입할 수 없어요.
- `GET /api/trial` 첫 화면이 읽는 시험 정보 (누구나), `POST /api/leave {id, pw, ok:1}` 회원 탈퇴, `POST /api/register`에는 `by`(출생 연도)와 `ok:1`이 필요해요. 예전 계정에는 묻지 않아요.
- 실제 게임(`/live`)은 `MAX_PLAYERS`와 시험 운영의 동시 접속 상한 가운데 작은 값에서 막혀요. 이미 들어와 있는 사람, 끊긴 지 3분 안에 돌아오는 사람, 운영자 계정은 막지 않아서 잠깐 몇 명 넘을 수 있어요. 옛 접속 통로(`/ws`)는 `MAX_PLAYERS`만 따로 세요.
- 정식 오픈 때 시험 자료 지우기: `docs/opening-reset.md`, `tools/reset.js`

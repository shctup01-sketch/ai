# Draen server

Multiplayer server for the RPG in `../rpg/index.html`. Node.js 22.5+, one dependency (`ws`).

```
npm install
npm start                    # http://localhost:8080/health , ws://localhost:8080/live
npm test                     # node --test
```
Open the game against it: `rpg/index.html?server=localhost:8080`.
Deploying for free: see [DEPLOY_KO.md](DEPLOY_KO.md). Wire format: [PROTOCOL.md](PROTOCOL.md).

## Layout
```
server/
  shared/rules.js      the old town's safe boxes (goes with that town)
  src/index.js         process entry: database, live world, API, control room -> gateway
  src/config.js        env settings
  src/gateway.js       HTTP (/ and /health) + WebSocket (/live): who may connect, how many from one address
  src/codec.js         encode/decode (JSON; swap for binary here)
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
  test/ground.js       the small ground the tests of the rules stand on (no real map)
  test/*.test.js       node --test
  Dockerfile, Dockerfile.dockerignore, render.yaml, DEPLOY_KO.md
```
The ground is read from `../rpg/world` (`world.json` and the block pictures) and, while `world.json` names the old town (`old`), `../rpg/town/town.json` and `grid.png`.

## Configuration (env)
| var | default | meaning |
|---|---|---|
| `PORT` | 8080 | HTTP + WebSocket port (PaaS sets it) |
| `HOST` | 0.0.0.0 | bind address |
| `MAX_PLAYERS` | 40 | players in the world at once (`/live`; the control room's own limit counts too, the smaller holds) |
| `DATA_DIR` | ./data | `draen.db` (accounts + characters) location |
| `DB_FILE` | DATA_DIR/draen.db | account database file |
| `MAX_MSG_BYTES` | 2048 | max frame size |
| `MSG_RATE` / `MSG_BURST` | 30 / 60 | per-connection message token bucket |
| `MAX_CONN_PER_IP` | 8 | loopback exempt |
| `TRUST_PROXY` | 0 | 1 = take client IP from X-Forwarded-For, but only when the connection comes from a proxy in `TRUSTED_PROXIES` |
| `TRUSTED_PROXIES` | loopback | whose X-Forwarded-For is believed: `loopback` (Caddy/nginx on this machine), `private`, exact addresses, IPv4 ranges (`10.1.0.0/16`), or `*` (any — only behind a host edge that always rewrites the header, e.g. Render). The address used is the last one a trusted proxy wrote; what a client put in front is ignored. With `*` the game takes the first entry, but the control room (/admin) takes only the last one - the one the nearest proxy wrote - so a typed header cannot dodge its locks. Add `hops:N` (e.g. `*, hops:1`) when exactly N proxies stand in front: the Nth entry from the end is used everywhere |
| `IDLE_TIMEOUT_S` / `HELLO_TIMEOUT_S` | 90 / 10 | |
| `ORIGINS` | (any) | comma list of allowed `Origin`s, e.g. `https://shctup01-sketch.github.io` |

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
Who stands on a place of a hunting ground is drawn each time one is born there (`src/regen.js`): the kinds of a ground are in
three classes with 70, 20 and 10 % of the draw (`RGN` in the client, `ownregen.js` for what the control room sets). Monsters are
there within 42 x 54 m of a player and come back only out of everybody's screen (26 x 31 m); beyond 52 x 64 m of everybody they go after
three minutes. The animals of `world.json` `fauna` are apart: back after 3 to 5 minutes near their flock, gone after 20 seconds with nobody near.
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
- **The HP count** (`src/vital.js`): a second count by class, level, worn gear, potions (`qf {k}`), skills, lifesteal (`h`
  `w`: the whole of the player's own blows) and arrows that did no harm (`mv` `q`). The control room (이상 징후, 체력 셈)
  sets which of the two decides: *look* (the first value) only notes by hour, class and cause how much the second would
  have differed, kept 7 days without names; *on* lets it decide, and pages that do not send `hv: 1` with `hi` are asked to
  load anew (`err version`). A difference alone is told after 8 s (20 s for the maximum) and never fells; blows do.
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

- **Kills** (`kill`): with the live world's monsters (above) the kill is a ticket the server handed out. Otherwise (`WILD=0`, or no live server) the client reports which monster died where; the server checks that the zone of that spot, or one
  within 30 m of it, is one the type lives in (`src/where.js`, from the world blocks; the old town by its rectangle, bosses within 160 m of their lairs), the player's live position (within 60 m, when connected to `/live`), a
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
- 실제 게임(`/live`)은 `MAX_PLAYERS`와 시험 운영의 동시 접속 상한 가운데 작은 값에서 막혀요. 이미 들어와 있는 사람, 끊긴 지 3분 안에 돌아오는 사람, 운영자 계정은 막지 않아서 잠깐 몇 명 넘을 수 있어요.
- 정식 오픈 때 시험 자료 지우기: `docs/opening-reset.md`, `tools/reset.js`

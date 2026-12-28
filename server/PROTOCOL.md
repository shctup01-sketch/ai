# Draen wire protocol (v1)

- Transport: WebSocket at `wss://<host>/ws`, text frames, one JSON object per frame.
  Encoding lives only in `src/codec.js` (server) so a binary codec can replace it later.
- Every message has a string `t` (type). Unknown fields are ignored.
- Constants shared with the client: `shared/protocol.js` (`window.DRAEN_PROTO`) and
  `shared/rules.js` (`window.DRAEN_RULES`). `welcome.pv` / `welcome.rv` carry their versions.
- Units: world metres. **Positions on the wire are integers = metres x 100** (`x: -990` is -9.90 m).
  Directions `d` are the client's 8 sprite directions 0..7 (`dirOf`).
- Limits: frame <= 2048 bytes (bigger closes the socket with 1009), ~30 msgs/s sustained, burst 60
  (excess is dropped; persistent flooding closes with 4008). Chat: 80 chars, 4 burst, 1 per 2 s.

## Client -> server

| t | fields | notes |
|---|---|---|
| `hello` | `name, ch, cls?, ver` | First message, within 10 s. `ch` = character id (`knight_m`, `archer_m`, `archer_f`, `mage_m`, `mage_f`); `cls` optional, must match. `ver` = `DRAEN_PROTO.version` (1). Name 1-12 chars of `0-9A-Za-z가-힣_`. Save key is `name:ch`, so one name can own one character of each id. |
| `mv` | `x, z, d, a` | Own position (x100 ints), facing 0..7 and anim code 0..7 (`PC_ANIM`: 0 idle, 1 walk, 2 atk, 3 skill, 4 hit, 5 death). Send at most 10 Hz while moving (and once on stop). Validated against speed (`me.spd`, 15% tolerance + 0.3 m slack, up to 1 s of banked movement) and the collision grid; invalid -> `fix`. After a `fix`, moves are ignored for 250 ms. |
| `atk` | `id` | One basic swing / shot at entity `id`. Send when your swing starts. Must be within reach (melee 2.6 m + target radius, ranged class range + 1 m + target radius, +0.6 m tolerance) and not faster than `me.aint` seconds (0.15 s early is tolerated). Server resolves the hit after the wind-up (0.38 s / (1 + atk speed)) plus projectile flight for archer (17 m/s) and mage (11 m/s). |
| `sk` | `id, k?` | Skill `s1` / `s2` / `s3`, optional target `k`. `s1` single target, never misses, + 2d12+10. `s2`: knight whirl (2 hits at 0.2 s / 0.5 s, 2.7 m around you, no target needed), archer volley (target + 2 wolves within 4 m), mage fire storm (2.6 m around the target); +1d10 each, no miss roll. Without `k`, the nearest target within class range + 1 m is used. `s3` = 10 s buff (+5 hit, +5 damage). MP and cooldowns from `rules.classes[cls].sk`. |
| `use` | `item` | `pot` (하급 체력 물약: heals 45..60, 1.5 s cooldown shared by the `hp` group, refused at full HP), or a buff potion: `courage` (knight), `hunter` (archer), `wisdom` (mage), `haste` (anyone). Drinking a buff again refreshes its duration. |
| `buy` | `item, n?` | Shop (merchant, within 4 m of `spawn.merchant`): `pot` 30 루엔, `haste` 200 루엔. `n` 1..100, default 1. |
| `rv` | | Revive after death: full HP/MP at the village spawn (server answers with `fix`). |
| `chat` | `m, g?` | `g: 1` = global (every player on the server), otherwise local (within 30 m). Duplicate of your previous line or too fast -> `err flood`. |
| `ping` | `c` | Any value; echoed in `pong`. |

Examples
```json
{"t":"hello","name":"김기사","ch":"knight_m","cls":"knight","ver":1}
{"t":"mv","x":-990,"z":396,"d":3,"a":1}
{"t":"atk","id":12}
{"t":"sk","id":"s2"}
{"t":"use","item":"pot"}
{"t":"buy","item":"haste","n":2}
{"t":"chat","m":"안녕하세요","g":0}
{"t":"ping","c":1733400000000}
```

## Server -> client

### `welcome`
Sent once after a valid `hello`.
```json
{"t":"welcome","id":35,
 "you":{"name":"김기사","ch":"knight_m","cls":"knight","x":-9.9,"z":3.96,"lv":45,"exp":0,"need":3200,"gold":1000,
        "hp":825,"mp":320,"mhp":825,"mmp":320,"inv":{"pot":25},"bf":{},
        "st":{"str":18,"dex":12,"con":18,"int":9,"wis":11,"cha":10},
        "en":{"wpn":7,"helm":5,"armor":5,"shield":5,"cloak":5,"gloves":5,"boots":5},
        "stats":{"hit":50,"dmg":10,"ac":-41,"dr":2},"spd":3.5,"aint":1.3,"kills":0},
 "map":"town","zone":"town-1","ch":1,"rv":3,"pv":1,"tick":20,"snap":10,"aoi":24}
```
`id` is your own entity id (you also appear in snapshots). `you.x/z` here are plain metres
(not x100). `bf` = active buff potions `{itemId: secondsLeft}`. `spd` = your allowed move
speed (m/s, includes buffs), `aint` = seconds between basic attacks (includes buffs).
NPCs (guard, merchant, ...) are not server entities; keep drawing them from map data.

### `snap` (10 Hz, only when something changed for you)
```json
{"t":"snap","tk":1234,
 "a":[[12,2,"grey","정예 회색 늑대",-10790,7821,3,0,85,85,1,12]],
 "u":[[12,11,-10750,7840,1],[35,16,700]],
 "r":[9,10],
 "ev":[["h",35,12,22,1],["gold",31]],
 "me":{"hp":700,"gold":1031}}
```
Every key except `t` and `tk` (server tick number) is optional.

**Entity fields** (`DRAEN_PROTO.F`, index: name):
`0 x`(x100) `1 z`(x100) `2 d`(0..7) `3 a`(anim) `4 hp` `5 mhp` `6 fl`(flags) `7 lv`

- `a` = **added** (entered your view, radius 24 m): `[id, kind, type, name, x, z, d, a, hp, mhp, fl, lv]`
  - `kind`: 1 player, 2 mob, 3 scarecrow
  - `type`: player -> character id (`knight_m` ...); mob -> `young|grey|hungry|boss`; scarecrow -> `scare`
  - `name`: display name (random elites already carry the `정예 ` prefix)
- `u` = **updated**: `[id, mask, ...values]`, `mask` bit `i` set = field `i` follows, values in field order.
  Example `[12, 11, -10750, 7840, 1]`: mask 11 = 0b1011 -> x, z, a.
- `r` = **removed** ids (moved beyond view radius + 4 m, player logged out, dead mob replaced by its respawn).
- Apply in order `r`, `a`, `u` (reference: `DRAEN_PROTO.applySnap`).
- `fl` bits: `1` elite (`hungry` always, 5% of `young`/`grey`), `2` dead, `4` boss, `8` battle-cry buff (s3), `16` any buff potion.
- Mob `a`: 0 idle, 1 walk, 2 bite (hit lands 0.34 s in), 3 hit-stagger, 4 die.
  Player `a`: whatever that client sent in `mv.a`, forced to 5 (death) when dead.
- A killed mob stays (flag dead, `a` 4) until it respawns `re` seconds later as a **new id**
  (old id arrives in `r`).

**Events** `ev` (public ones only within your view; private ones only to you):

| row | meaning |
|---|---|
| `["a", pid, targetId, 0]` | player started a basic swing/shot (animate others, spawn projectile) |
| `["s", pid, targetId\|0, k]` | player cast skill `k` (1 = s1, 2 = s2, 3 = s3) |
| `["h", src, dst, dmg, fl]` | hit; `fl` bit 1 crit, bit 2 skill. Works for player->mob and mob->player |
| `["m", src, dst]` | miss |
| `["k", id, killerId]` | death of a mob (killerId = owner of the drops) or of a player (killerId = mob) |
| `["l", pid, lv]` | level up (play the effect) |
| `["hl", pid, amount]` | potion heal |
| `["bf", pid, itemId]` | drank a buff potion |
| `["sp", mobId]` | the boss (잿빛 송곳니) respawned |
| `["gold", n]` | *private*: 루엔 gained (auto-pickup) |
| `["exp", n]` | *private*: exp gained (after level-difference scaling) |
| `["item", itemId, n]` | *private*: item into your inventory (`pot`, `scrA`, `scrW`, `courage`, `hunter`, `wisdom`, `haste`) |
| `["kill", mobType]` | *private*: you own a kill of this type |
| `["buy", itemId, n, cost]` | *private*: purchase done |

**`me`**: your private values that changed: `hp mp mhp mmp lv exp need gold spd aint` (numbers),
`inv` (whole inventory object), `bf` (whole buff map `{itemId: secondsLeft}`, sent when the set changes; count down locally).

### `fix`
`{"t":"fix","x":-990,"z":396}` - authoritative position (x100). Snap your character there and
continue from it. Sent on invalid moves and on revive.

### `chat`
`{"t":"chat","id":35,"n":"김기사","m":"안녕하세요","g":0}` - `g` 1 = global.

### `pong`
`{"t":"pong","c":<your c>,"st":<server ms epoch>}`

### `err`
`{"t":"err","c":"<code>"}`

| code | when |
|---|---|
| `hello_first` | anything before a successful `hello` |
| `version` | `ver` mismatch: reload the client |
| `bad_name`, `bad_char`, `name_taken` | login refused |
| `full` | server at MAX_PLAYERS (socket then closes with 4003) or all channels full |
| `store` | profile could not be loaded |
| `bad_msg`, `bad_type`, `bad_args` | malformed message |
| `no_target`, `range`, `cd`, `mp` | attack/skill refused (no living target, too far, on cooldown, not enough MP) |
| `no_item`, `hp_full`, `class` | potion refused (none left, already at full HP, other class's potion) |
| `gold` | not enough 루엔 |
| `flood` | chat repeated or too fast |

### Close codes
`4001` no hello in time, `4003` server full, `4008` rate limit, `1001` server shutdown, `1009` frame too large.

## Heals and wards on others (`server/src/support.js`)

The druid's heals and buffs that land on another player are judged by the server: skill learned, mana, cooldown, distance, and for area heals party or clan (`party.kin`).

- client `{"t":"sp","k":1,"to":35}` - `k` the skill: its place in `NAMES` (support.js), `to` the one it is for (left out: area skills). The mana and the place are the ones the server knows.
- server to the one helped: `{"t":"fh","k":1,"v":120,"nm":"이름"}` HP given back (`q` 1: a tick of a running heal) and `{"t":"fb","k":6,"s":30,"nm":"이름"}` a buff for `s` seconds.
- server to the druid: `{"t":"fr","k":1,"id":35,"nm":"이름","v":120,"h":540,"m":900}` done (`h`/`m` the other's HP now, `n` how many for an area heal), or `{"t":"fn","k":1,"c":"far"}` refused.
- server to anyone who gave or took a blow in a fight between players, only while the setting `PVP_HEAL` is below 1: `{"t":"pv","k":0.5,"s":9}`. For `s` seconds a druid's heals on them are worth `k`. What the server gives (`fh`) is cut already; the client cuts by `k` what it fills by itself: a druid's heals on itself and on its summons. "Fighting a player" is: struck one, or was struck by one, within the last 8 seconds, by the one healed and not by the healer.
- `ap.su` (looks): the summons walking with a druid, two signs each, kind `w e b l g m` (wolf, eagle, bear, lion, wolf man, bear man) and growth `0-2`, e.g. `"b2e2w1"`. The server lets through only learned kinds, each once, and no more than the level allows (`GD.PETCAP`). They are drawn by whoever sees the druid; nobody can hit them.

## Client integration checklist
1. `?server=wss://host/ws` present -> online mode; connect, send `hello` with the saved character id.
2. On `welcome`: take level/exp/gold/inventory/HP/MP from `you` (ignore the local save), set your entity id.
3. Every 100 ms while moving (and once when stopping) send `mv`. On `fix`, snap to it.
4. Replace local mob spawning with snapshot entities; interpolate positions between snapshots (100 ms).
5. When a swing/skill starts send `atk` / `sk`; show damage numbers from `ev` `h`/`m` instead of local rolls.
6. Potions: send `use`; HP comes back via `me`.

# Draen wire protocol

- Transport: WebSocket at `wss://<host>/live`, text frames, one JSON object per frame with a string `t` (type). Encoding lives only in `src/codec.js`.
- The messages of the live world (signing in, moves, who is in view, chat, monsters, hits) are listed at the head of `src/live.js`, the party's in `src/party.js`,
  fights between players in `src/pvp.js`. A frame is 2048 bytes at most.
- Accounts, saves and everything of worth go over HTTP: `src/api.js`, `src/ops.js`.

## Heals and wards on others (`server/src/support.js`)

The druid's heals and buffs that land on another player are judged by the server: skill learned, mana, cooldown, distance, and for area heals party or clan (`party.kin`).

- client `{"t":"sp","k":1,"to":35}` - `k` the skill: its place in `NAMES` (support.js), `to` the one it is for (left out: area skills). The mana and the place are the ones the server knows.
- server to the one helped: `{"t":"fh","k":1,"v":120,"nm":"이름"}` HP given back (`q` 1: a tick of a running heal) and `{"t":"fb","k":6,"s":30,"nm":"이름"}` a buff for `s` seconds.
- server to the druid: `{"t":"fr","k":1,"id":35,"nm":"이름","v":120,"h":540,"m":900}` done (`h`/`m` the other's HP now, `n` how many for an area heal), or `{"t":"fn","k":1,"c":"far"}` refused.
- server to anyone who gave or took a blow in a fight between players, only while the setting `PVP_HEAL` is below 1: `{"t":"pv","k":0.5,"s":9}`. For `s` seconds a druid's heals on them are worth `k`. What the server gives (`fh`) is cut already; the client cuts by `k` what it fills by itself: a druid's heals on itself and on its summons. "Fighting a player" is: struck one, or was struck by one, within the last 8 seconds, by the one healed and not by the healer.
- `ap.su` (looks): the summons walking with a druid, two signs each, kind `w e b l g m` (wolf, eagle, bear, lion, wolf man, bear man) and growth `0-2`, e.g. `"b2e2w1"`. The server lets through only learned kinds, each once, and no more than the level allows (`GD.PETCAP`). They are drawn by whoever sees the druid; nobody can hit them.

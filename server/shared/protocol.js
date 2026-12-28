/* Wire constants and the reference snapshot applier, shared by server, bots, tests and
 * (later) the browser client. Same loading pattern as rules.js:
 *   Node: require('./shared/protocol.js')      Browser: <script> -> window.DRAEN_PROTO
 * See PROTOCOL.md for the full message list.
 */
(function (root, make) {
  const P = make();
  if (typeof module === 'object' && module.exports) module.exports = P;
  root.DRAEN_PROTO = P;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const P = { version: 1 };

  P.KIND = { player: 1, mob: 2, scare: 3 };
  // dynamic entity fields, in wire order. Positions are metres x100 (ints).
  P.F = { x: 0, z: 1, d: 2, a: 3, hp: 4, mhp: 5, fl: 6, lv: 7 };
  P.NF = 8;
  P.FIELDS = ['x', 'z', 'd', 'a', 'hp', 'mhp', 'fl', 'lv'];
  // add row:    [id, kind, type, name, x, z, d, a, hp, mhp, fl, lv]
  // update row: [id, mask, ...values of the fields whose bit (1 << F.*) is set, in F order]
  P.ADD_HDR = 4;

  P.FL = { elite: 1, dead: 2, boss: 4, cry: 8, potion: 16 };
  // anim codes. Mobs: set by the server. Players: whatever the client sends in mv.a (0..7), forced to death when dead.
  P.MOB_ANIM = { idle: 0, walk: 1, atk: 2, hit: 3, die: 4 };
  P.PC_ANIM = { idle: 0, walk: 1, atk: 2, skill: 3, hit: 4, death: 5 };
  P.Q = 100;   // position quantisation

  // Reference client-side applier: state = { ents: Map<id, {id, kind, type, name, f: number[]}> }
  P.applySnap = (state, s) => {
    if (s.r) for (const id of s.r) state.ents.delete(id);
    if (s.a) for (const row of s.a) state.ents.set(row[0], { id: row[0], kind: row[1], type: row[2], name: row[3], f: row.slice(P.ADD_HDR, P.ADD_HDR + P.NF) });
    if (s.u) for (const row of s.u) {
      const e = state.ents.get(row[0]); if (!e) continue;
      let k = 2; const mask = row[1];
      for (let i = 0; i < P.NF; i++) if (mask & (1 << i)) e.f[i] = row[k++];
    }
    return state;
  };
  return P;
});

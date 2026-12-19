'use strict';
// Player entity: the persisted profile plus live combat state. A profile is the plain JSON the
// Store keeps; everything else is rebuilt on login.
const R = require('../shared/rules');
const { KIND } = require('../shared/protocol');

const PROFILE_V = 1;

function newProfile(name, ch) {
  const cls = R.chars[ch], C = R.classes[cls], s = R.start;
  return { v: PROFILE_V, name, ch, cls, lv: s.lv, exp: s.exp, gold: s.gold, inv: Object.assign({}, s.inv), st: Object.assign({}, C.st),
    en: Object.assign({}, s.en), off: [], bf: {}, kills: 0, x: null, z: null, hp: null, mp: null };
}

class Player {
  constructor(id, sid, prof) {
    this.id = id; this.sid = sid; this.kind = KIND.player;
    this.name = prof.name; this.ch = prof.ch; this.cls = prof.cls; this.type = prof.ch;
    this.lv = prof.lv; this.exp = prof.exp; this.gold = prof.gold; this.kills = prof.kills || 0;
    this.inv = Object.assign({}, prof.inv); this.st = prof.st; this.en = prof.en; this.off = Array.isArray(prof.off) ? prof.off.filter(k => Object.hasOwn(R.classes[prof.cls].eq, k)) : []; this.bf = Object.assign({}, prof.bf);
    this.x = prof.x; this.z = prof.z; this.d = 0; this.a = 0;
    this.r = R.move.radius; this.size = 'small';
    this.recalc();
    this.hp = prof.hp > 0 ? Math.min(prof.hp, this.stats.maxHp) : this.stats.maxHp;
    this.mp = prof.mp >= 0 && prof.mp !== null ? Math.min(prof.mp, this.stats.maxMp) : this.stats.maxMp;
    this.max = this.stats.maxHp;
    this.dead = false; this.gone = false; this.safe = true; this.hurtT = 0;
    this.cryT = 0;                        // s3 buff time left
    this.nextAtk = 0;                     // zone time when the next swing is allowed
    this.cd = { s1: 0, s2: 0, s3: 0 };    // zone time when each skill is ready
    this.potCd = {};                      // cdGroup -> zone time ready
    this.mvBudget = 0; this.mvT = 0; this.fixes = 0; this.fixUntil = 0;   // movement validation (wall-clock seconds)
    this.known = new Map();               // entity -> snapshot stamp (AOI membership)
    this.sent = {};                       // last private values sent in snap.me
    this.invV = 1; this.bfV = 1;          // bumped when inv / buff set changes
    this._cell = -1; this._slot = 0; this.net = null; this.mask = 0; this.uRow = null;
  }
  // derived stats + buff totals; call after level, gear or buff set changes
  recalc() {
    this.stats = R.stats(this);
    this.buffs = R.buffTotals(this.bf, this.cls);
    this.spell = this.cls === 'mage' ? this.buffs.spell : 0;
    this.max = this.stats.maxHp;
  }
  get speed() { return R.move.speed * (1 + this.buffs.move); }
  get atkInterval() { return R.combat.atkInterval / (1 + this.buffs.atkSpd); }
  profile() {
    return { v: PROFILE_V, name: this.name, ch: this.ch, cls: this.cls, lv: this.lv, exp: this.exp, gold: this.gold, inv: this.inv, st: this.st, en: this.en, off: this.off,
      bf: this.bf, kills: this.kills, x: Math.round(this.x * 100) / 100, z: Math.round(this.z * 100) / 100, hp: Math.round(this.hp), mp: Math.round(this.mp) };
  }
  // full private state for welcome
  full() {
    const s = this.stats;
    return { name: this.name, ch: this.ch, cls: this.cls, x: this.x, z: this.z, lv: this.lv, exp: this.exp, need: R.need(this.lv), gold: this.gold,
      hp: Math.round(this.hp), mp: Math.round(this.mp), mhp: s.maxHp, mmp: s.maxMp, inv: this.inv, bf: this.bfOut(), st: this.st, en: this.en, off: this.off,
      stats: { hit: s.hit, dmg: s.dmg, ac: s.ac, dr: s.dr }, spd: this.speed, aint: this.atkInterval, kills: this.kills };
  }
  bfOut() { const o = {}; for (const k in this.bf) o[k] = Math.ceil(this.bf[k]); return o; }
}

module.exports = { Player, newProfile, PROFILE_V };

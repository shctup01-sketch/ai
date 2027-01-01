'use strict';
// The HP bar of a monster on the screen of one who keeps striking it follows the server's word (rpg/index.html: svmUpd, svmHit).
const test = require('node:test'), assert = require('node:assert');

test('the HP on the screen of one who keeps striking: what the server says less the last second\'s blows, also of a boss that heals in the fight; of another monster as it was', () => {
  const src = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r/g, ''), cut = n => { const i = src.indexOf('\nfunction ' + n + '('); return src.slice(i, src.indexOf('\n/*', i + 1) < 0 ? undefined : Math.min(...['\n/*', '\nfunction ', '\n//'].map(e => src.indexOf(e, i + 1)).filter(k => k > 0))); };
  const play = (heal, dps, sec) => { const E = new Function(`let clock = 0; const AF = {}, SVM = { ids: new Map(), hq: new Map() }, P = {}, MT = {}, svmDie = m => { m.dead = true; }; ${cut('fkBack')}\n${cut('svmUpd')}\n${cut('svmHit')}\nreturn { SVM, svmUpd, svmHit, at: t => { clock = t; } };`)(),
    max = 16800, m = { sv: 1, hp: max, lhp: max, sentT: -9, anim: 'walk' }, out = [], wire = []; E.SVM.ids.set(1, m); let hp = max, low = 0, fell = 0, sent = 0;
    for (let i = 0; i < sec * 20 && hp > 0; i++) { const t = i / 20; E.at(t); if (i % 10 === 0) { m.hp = Math.max(0, m.hp - dps / 2); if (m.hp <= 0 && hp > dps * 1.3) fell++; }
      if (i % 2 === 0) { E.svmHit(m); for (const q of E.SVM.hq.values()) { wire.push([t + 0.15, q[1]]); sent += q[1]; } E.SVM.hq.clear(); }
      while (wire.length && wire[0][0] <= t) hp = Math.max(0, hp - wire.shift()[1]); if (i % 20 === 0) hp = Math.min(max, hp + heal);
      if (i % 4 === 0) { out.push([t + 0.1, hp]); } while (out.length && out[0][0] <= t) { const h = out.shift()[1]; E.svmUpd([1, 0, 0, 0, h > 0 ? 1 : 3, h]); if (h > 0) low = Math.max(low, h - m.hp); } }
    return { low, fell, hp, sent }; };
  const boss = play(84, 280, 80); assert.equal(boss.fell, 0, 'never down before its time'); assert.ok(boss.low <= 280 * 1.3, 'never more than the last second\'s blows under: ' + boss.low);
  const all = play(16800, 280, 60); assert.ok(all.low <= 280 * 1.3 && all.fell === 0); const wolf = play(0, 280, 80); assert.equal(wolf.hp, 0); assert.ok(wolf.sent >= 16800 && wolf.low <= 280 * 0.6, 'the bar does not jump: ' + wolf.low);
});

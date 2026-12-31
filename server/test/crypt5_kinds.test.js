'use strict';
// Who stands on a place of the five floors is drawn from all of the floor each time, and a kind that brings a coin of its own (crypt5.json "gd") is shown with it in the control room.
const test = require('node:test'), assert = require('node:assert'), { execFileSync } = require('child_process'), path = require('path');
const R = require('../shared/crypt5.json');

test('every kind of a floor is in one of its three classes, and its places name none', () => { const F = R.zones.filter(z => z.at && z.k === 4); assert.equal(F.length, 5); for (const z of F) { assert.ok(!z.rk && z.at.every(a => a.length === 2), z.n); assert.deepEqual(R.rgn[z.n].flat().sort(), z.m.slice().sort(), z.n); assert.ok(R.rgn[z.n][0].length, z.n); } });
test('its own coin: what it drops on the average, and what the control room says it drops', () => { const k = 'c_acolyte', gd = R.mt[k].gd; assert.ok(Array.isArray(gd) && gd.length === 6);
  const say = execFileSync(process.execPath, ['-e', `const fs = require('fs'), rd = fs.readFileSync; fs.readFileSync = (f, ...a) => { const b = rd(f, ...a); if (!/shared[\\\\/]crypt5\\.json$/.test(String(f))) return b; const o = JSON.parse(b); o.wait = []; return JSON.stringify(o); };
    const E = require('./src/econ'), { OwnMob } = require('./src/ownmob'), T = E.GD.MT, m = k => { let q = 99991, a = 0; const r = () => (q = q * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 2e5; i++) a += E.goldRoll({ type: k }, T[k], 0, 1, r)[0]; return a / 2e5; };
    const d = new OwnMob({}).def('${k}'); console.log(JSON.stringify([m('${k}'), m('c_guard'), d.gp, d.g0, d.g1]));`], { cwd: path.join(__dirname, '..'), env: { ...process.env, WORLD_OPEN: 'crypt5' }, encoding: 'utf8' });
  const [a, g, gp, g0, g1] = JSON.parse(say); assert.ok(Math.abs(a / g - 0.2) < 0.02, `${a} ${g}`); assert.deepEqual([gp, g0, g1], [gd[0] * 100, gd[5], gd[2]]); });

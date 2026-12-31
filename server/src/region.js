'use strict';
// The world's table as the server reads it: world.json with every region laid over it that is open (shared/region.js and shared/<key>.json, copies of rpg/region.js and rpg/world/<key>.json, byte for byte - test/files.test.js: world.json "add"; WORLD_OPEN=key,key opens one here whatever the file says and WORLD_SHUT=key,key leaves it out, for tests).
// terrain.js (the ground), where.js (what lives where) and econ.js (the monsters' numbers) all have it from here, so they stand on one world.
const fs = require('fs'), path = require('path'), REGION = require('../shared/region.js');
const FILE = path.join(__dirname, '../../rpg/world/world.json'), list = n => (process.env[n] || '').split(',').map(s => s.trim()).filter(Boolean);
const read = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const each = (w, file) => REGION.open(w, list('WORLD_OPEN')).filter(k => !list('WORLD_SHUT').includes(k)).map(k => [k, read(file === FILE ? path.join(__dirname, '../shared', k + '.json') : path.join(path.dirname(file), k + '.json'))]);
function world(file = FILE) { const w = read(file); for (const [k, R] of each(w, file)) REGION.lay(w, k, R); return w; }
function rules(GD, file = FILE) { let w; try { w = read(file); } catch (e) { return; }   /* no world beside the server: nothing to lay over it */ for (const [, R] of each(w, file)) REGION.rules(R, GD.MT, GD.RGN, GD.DROP, GD.BOSS_AT); }
module.exports = { REGION, world, rules, FILE };

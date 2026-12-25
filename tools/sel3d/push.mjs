// node tools/sel3d/push.mjs <bundle.h3> [https://server | --name]: brings the living figures to the game server (server/src/hero3d.js, bring).
// --name writes the bundle's fingerprint to server/shared/hero3d.json: the next version of the game then belongs with exactly these files.
// Part of putting a version online: after the server has taken the new version, run it once with the server's address. No password, no key. THE BUNDLE ITSELF STAYS OUT OF THIS REPOSITORY.
import fs from 'fs'; import crypto from 'crypto'; import { Readable } from 'stream';
const [file, to] = process.argv.slice(2), fd = fs.openSync(file, 'r'), a = Buffer.alloc(12); fs.readSync(fd, a, 0, 12, 0); if (a.toString('latin1', 0, 8) !== 'DRAENH3\n') throw new Error('not a bundle');
const h = Buffer.alloc(a.readUInt32LE(8)); fs.readSync(fd, h, 0, h.length, 12); fs.closeSync(fd);
const sum = crypto.createHash('sha256').update(JSON.stringify(JSON.parse(h).files.map(f => ({ n: f.n, s: f.s, h: f.h })))).digest('hex'), pin = new URL('../../server/shared/hero3d.json', import.meta.url);
if (to === '--name') { fs.writeFileSync(pin, JSON.stringify({ sum }) + '\n'); console.log('named', sum); }
else if (to) { const at = to.replace(/\/$/, '') + '/api/h3', w = await (await fetch(at)).json(); if (!w.want) console.log('the server has its figures already'); else if (w.want !== sum) { console.error('the server wants another set:', w.want); process.exit(1); }
  else { const r = await fetch(at, { method: 'POST', body: Readable.toWeb(fs.createReadStream(file)), duplex: 'half', headers: { 'content-type': 'application/octet-stream', 'content-length': String(fs.statSync(file).size) } }); console.log(r.status, await r.text()); if (!r.ok) process.exit(1); const q = await (await fetch(at)).json(); console.log(q.want ? 'STILL WANTED' : 'the server has them'); } }
else console.log(sum);

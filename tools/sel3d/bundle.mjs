// node tools/sel3d/bundle.mjs <folder of hero.mjs> <out.h3> : the living figures as one file for the owner to put on the game server (control room, server/src/hero3d.js).
// KEEP IT OUT OF THIS PUBLIC REPOSITORY.
import fs from 'fs'; import path from 'path'; import crypto from 'crypto';
const [dir, out] = process.argv.slice(2), L = [...fs.readdirSync(dir).filter(f => /\.glb$|^grips\.json$/.test(f)), ...fs.readdirSync(path.join(dir, 'w')).filter(f => f.endsWith('.glb')).map(f => 'w/' + f)].sort(), files = [], data = [];
for (const n of L) { const b = fs.readFileSync(path.join(dir, n)); files.push({ n, s: b.length, h: crypto.createHash('sha256').update(b).digest('hex') }); data.push(b); }
const h = Buffer.from(JSON.stringify({ files })), z = Buffer.alloc(4); z.writeUInt32LE(h.length); fs.writeFileSync(out, Buffer.concat([Buffer.from('DRAENH3\n'), z, h, ...data])); console.log(files.length, 'files', (fs.statSync(out).size / 1e6).toFixed(1), 'MB');

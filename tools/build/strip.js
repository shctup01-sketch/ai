'use strict';
// Takes the comments out of the published copy (run by rpgpack.py on the assembled site, never on the repo). They are a sixth of what a player downloads to open the page.
//   node --expose-internals tools/build/strip.js <file> ...
// The files are read with a real parser (acorn, the one inside node), never with patterns: a comment sign inside a text or a pattern is left alone. The line breaks of a
// comment stay, so an error report still names the right line. A file is written back only when the program reads exactly the same without its comments; otherwise it stays
// as it was. Comments naming a licence are kept.
const fs = require('fs'), acorn = require('internal/deps/acorn/acorn/dist/acorn');
const KEEP = /licen[sc]e|copyright|\(c\)\s*\d{4}|SPDX|@preserve/i, OPT = { ecmaVersion: 'latest', allowHashBang: true };
const lines = s => '\n'.repeat((s.match(/\n/g) || []).length);
const tree = (s, sourceType) => JSON.stringify(acorn.parse(s, { ...OPT, sourceType }), (k, v) => k === 'start' || k === 'end' ? undefined : typeof v === 'bigint' ? String(v) : v);
function js(s, sourceType) { const C = []; acorn.parse(s, { ...OPT, sourceType, onComment: (block, text, a, e) => C.push([block, a, e, text]) }); let o = '', p = 0;
  for (const [block, a, e, text] of C) { if (KEEP.test(text) || s.startsWith('#!', a)) continue; o += s.slice(p, a); const n = lines(s.slice(a, e)); o += n || (block ? ' ' : ''); p = e; }
  o = (o + s.slice(p)); if (tree(s, sourceType) !== tree(o, sourceType) || lines(s) !== lines(o)) throw new Error('not the same without comments'); return o; }
const css = s => /["'(][^"')]*\/\*/.test(s.replace(/\/\*[\s\S]*?\*\//g, '')) ? s : s.replace(/\/\*[\s\S]*?\*\//g, m => KEEP.test(m) ? m : lines(m));
for (const f of process.argv.slice(2)) { try { const s = fs.readFileSync(f, 'utf8'); let o;
  if (f.endsWith('.html')) o = s.replace(/<style>([\s\S]*?)<\/style>/g, (m, t) => '<style>' + css(t) + '</style>').replace(/(<script>)([\s\S]*?)(<\/script>)/g, (m, a, t, z) => a + js(t, 'script') + z);
  else if (f.endsWith('.css')) o = css(s);
  else { let type = 'script'; try { acorn.parse(s, { ...OPT, sourceType: type }); } catch (e) { type = 'module'; } o = js(s, type); }
  fs.writeFileSync(f, o); console.log('comments out: %s %d -> %d KB', f.split('/').pop(), Buffer.byteLength(s) >> 10, Buffer.byteLength(o) >> 10); } catch (e) { console.log('::warning::%s keeps its comments: %s', f, e.message); } }

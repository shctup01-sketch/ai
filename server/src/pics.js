'use strict';
// The pictures of items and monsters in the control room. They are the game's own files: the browser takes them from where the game's page is served (the first of ORIGINS, then GAME_PATH); this server has none.
// shared/pics.json: which picture is whose (tools/pics.js)
const P = require('../shared/pics.json');
// '' when it is not known where the page is
function origin(cfg) { const a = String(cfg && cfg.ORIGINS || '').split(',')[0].trim(); try { const u = new URL(a); return /^https?:$/.test(u.protocol) ? u.origin : ''; } catch (e) { return ''; } }
function view(cfg) { const o = origin(cfg), p = String(cfg && cfg.GAME_PATH || '/'); return { base: o && o + (p[0] === '/' ? '' : '/') + p + (p.endsWith('/') ? '' : '/'), i: P.i, m: P.m }; }
module.exports = { origin, view };

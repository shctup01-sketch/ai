'use strict';
// Process entry: opens the database, wires the live world, the API and the control room to the gateway and starts listening.
const cfg = require('./config');
const { Gateway } = require('./gateway');
const { Hero3d } = require('./hero3d');
const { Db } = require('./db');
const { Api } = require('./api');
const { Live } = require('./live');
const MapCopy = require('./mapcopy');
const { Hold } = require('./hold');
const { Tickets } = require('./tickets');
const { Admin } = require('./admin');
const { Stats } = require('./stats');
const { Tune } = require('./tune');
const { SkillCfg } = require('./skillcfg');
const { ownAll } = require('./ownall'), { Align } = require('./align'), { codexFill } = require('./codexfill');
const { Control } = require('./control');
const { Invite } = require('./invite');
const { Trial } = require('./trial');
const { farewell, inTime } = require('./farewell');
const path = require('path');

async function main() {
  const file = process.env.DB_FILE || path.join(cfg.DATA_DIR, 'draen.db'), gw = new Gateway({ cfg }); let stopping = false, going = false, shut = () => {};
  const open = async (copied, hold) => {
  let db; try { db = new Db(file); MapCopy.note(db, copied); if (hold) hold.carry(db); } catch (e) { if (db) db.close(); if (copied && copied.n && copied.file) e.hold = 1; throw e; }
  gw.live = new Live({ cfg, db, tickets: cfg.WILD === '0' ? null : new Tickets() });
  const stats = new Stats({ db }); gw.live.rec = stats; stats.census = () => gw.live.census();
  /* the settings file may hold the control room's first password: say so when others on the machine can read it */
  try { const st = require('fs').statSync('/etc/draen.env'); if (st.mode & 0o077) console.warn('[admin] /etc/draen.env can be read by other users of this machine. Run: sudo chown root:root /etc/draen.env && sudo chmod 600 /etc/draen.env'); } catch (e) { }
  gw.admin = new Admin({ cfg, db, ipOf: req => gw.ipOf(req, true) }); if (hold) hold.hand(gw.admin); if (gw.admin.boot) await gw.admin.boot;
  const tune = new Tune({ db, audit: (...x) => gw.admin.audit(...x) });
  const skc = new SkillCfg({ db, audit: (...x) => gw.admin.audit(...x) });
  const own = ownAll({ db, audit: (...x) => gw.admin.audit(...x), tune, skc, stats, live: gw.live });
  const align = new Align({ db, own, tune, skc, audit: (...x) => gw.admin.audit(...x) }); { const n = align.run(); if (n) console.log(`[align] ${n} lines set by the owner were moved aside, the first values hold`); }
  try { const n = codexFill({ db, own }); if (n) console.log(`[codex] ${n} things put on the empty leaf`); } catch (e) { console.error('[codex]', e.message); }
  gw.api = new Api({ cfg, db, ipOf: req => gw.ipOf(req), live: gw.live, stats, tune, skc, own }); own.K.drop.weekly = own.K.week.weekly = gw.api.weekly;
  { const h3 = gw.api.h3 = new Hero3d({ dir: path.join(cfg.DATA_DIR, 'hero3d'), max: cfg.H3_MAX, pin: require('../shared/hero3d.json').sum }), A = gw.admin;
    h3.put1 = i => A.audit('game', 'hero3d.put', i.tag, '', i.tag, `이 버전에 딸린 3D 캐릭터 파일 ${i.n}개가 들어옴`);
    A.route('GET', 'hero3d', 'viewer', () => h3.info());
    A.route('POST', 'hero3d', 'owner', async (a, req) => { const was = h3.tag, i = await h3.put(req, () => { const t = A.auth(req); return !!t && t.id === a.id && t.role === 'owner'; }); A.audit(a.id, 'hero3d.put', i.tag, was, i.tag, `3D 캐릭터 파일 ${i.n}개`); return i; }, 1);
    A.route('POST', 'hero3d/clear', 'owner', a => { const was = h3.tag, i = h3.clear(); A.audit(a.id, 'hero3d.clear', '', was, '', '3D 캐릭터 대신 그림으로'); return i; }); }
  gw.api.invite = new Invite({ cfg, db, admin: gw.admin, live: gw.live });
  const trial = gw.api.trial = new Trial({ db, admin: gw.admin, live: gw.live, stats, invite: gw.api.invite }); trial.weekly = gw.api.weekly;
  const control = new Control({ cfg, db, admin: gw.admin, stats, tune, skc, weekly: gw.api.weekly, live: gw.live, trial, own, align, legend: gw.api.legend, lbook: gw.api.lbook }); control.mapcopy = copied;
  const ctlT = setInterval(() => { try { control.tick(); } catch (e) { console.error('[control]', e); } try { trial.tick(); } catch (e) { console.error('[trial]', e); } }, 60e3); ctlT.unref();
  gw.hold = null; shut = () => { gw.api.close(); stats.close(); db.close(); };
  /* the ground of the whole world, a block at a time between the ticks, so that nobody walks onto one that has to be read first */
  if (gw.live.terrain) { const T = gw.live.terrain, w = () => { if (!stopping && T.warm()) setTimeout(w, 10).unref(); }; setTimeout(w, 10).unref(); }
  };

  const copied = MapCopy.make(file, MapCopy.mapOf());   /* first of all: a copy of the saves, once for each new map. Without it the game stays shut (hold.js) */
  let ok = !copied || copied.ok; if (ok) try { await open(copied); } catch (e) { if (!e.hold) throw e; ok = 0; copied.err = MapCopy.say(e); console.error('[mapcopy]', e.message); }
  if (!ok) { new Hold({ cfg, gw, file, copy: copied, open }); console.error('[hold] the game stays shut until the copy of the saves is made'); }
  gw.startHeartbeat();
  await gw.listen();
  console.log(`[draen] listening on ${cfg.HOST}:${cfg.PORT} (ws path /live), data ${cfg.DATA_DIR}`);

  const stop = async sig => {
    if (going) return; going = true;
    if (sig === 'SIGTERM') { const n = gw.live && !gw.hold ? gw.live.inWorld() : 0; if (n) console.log(`[draen] ${sig}: telling ${n} players, ${cfg.RESTART_NOTICE_S} s`); await farewell(gw.live, n ? cfg.RESTART_NOTICE_S : 0).catch(e => console.error('[farewell]', e)); }   /* a new version (systemctl restart): the players are told first */
    stopping = true; console.log(`[draen] ${sig}: saving and shutting down`);
    if (!await inTime(gw.close(), 8000)) { if (gw.live) gw.live.cut(); await inTime(new Promise(r => setTimeout(r, 200)), 500); }
    if (gw.hold) gw.hold.stop(); shut();
    process.exit(0);
  };
  process.on('SIGTERM', () => stop('SIGTERM'));
  process.on('SIGINT', () => stop('SIGINT'));
}

main().catch(e => { console.error(e); process.exit(1); });

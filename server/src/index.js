'use strict';
// Process entry: wires store -> bus -> world (zones) -> gateway and starts listening.
// Today everything runs in one process; see README "Scaling" for the split.
const cfg = require('./config');
const { LocalBus } = require('./bus');
const { JsonFileStore, MemoryStore } = require('./store');
const { World } = require('./world');
const { Gateway } = require('./gateway');
const { Hero3d } = require('./hero3d');
const { Db } = require('./db');
const { Api } = require('./api');
const { Live } = require('./live');
const { Tickets } = require('./tickets');
const { Admin } = require('./admin');
const { Stats } = require('./stats');
const { Tune } = require('./tune');
const { SkillCfg } = require('./skillcfg');
const { Control } = require('./control');
const { Invite } = require('./invite');
const { Trial } = require('./trial');
const path = require('path');

function makeStore() {
  const kind = process.env.STORE || 'json';
  if (kind === 'memory') return new MemoryStore();
  if (kind === 'json') return new JsonFileStore(cfg.DATA_DIR);
  throw new Error(`unknown STORE=${kind} (json | memory; add pg/redis adapters in src/store.js)`);
}

async function main() {
  const store = makeStore(), bus = new LocalBus();
  const world = new World({ cfg, bus, store });
  world.assign(cfg.ZONE);                 // open channel 1 now so mobs are already roaming
  world.start();
  const db = new Db(process.env.DB_FILE || path.join(cfg.DATA_DIR, 'draen.db'));
  const gw = new Gateway({ cfg, bus, store, world });
  gw.live = new Live({ cfg, db, tickets: cfg.WILD === '0' ? null : new Tickets() });
  const stats = new Stats({ db }); gw.live.rec = stats; stats.census = () => gw.live.census();
  /* the settings file may hold the control room's first password: say so when others on the machine can read it */
  try { const st = require('fs').statSync('/etc/draen.env'); if (st.mode & 0o077) console.warn('[admin] /etc/draen.env can be read by other users of this machine. Run: sudo chown root:root /etc/draen.env && sudo chmod 600 /etc/draen.env'); } catch (e) { }
  gw.admin = new Admin({ cfg, db, ipOf: req => gw.ipOf(req, true) }); if (gw.admin.boot) await gw.admin.boot;
  const tune = new Tune({ db, audit: (...x) => gw.admin.audit(...x) });
  const skc = new SkillCfg({ db, audit: (...x) => gw.admin.audit(...x) });
  gw.api = new Api({ cfg, db, ipOf: req => gw.ipOf(req), live: gw.live, stats, tune, skc });
  { const h3 = gw.api.h3 = new Hero3d({ dir: path.join(cfg.DATA_DIR, 'hero3d'), max: cfg.H3_MAX, pin: require('../shared/hero3d.json').sum }), A = gw.admin;
    h3.put1 = i => A.audit('game', 'hero3d.put', i.tag, '', i.tag, `이 버전에 딸린 3D 캐릭터 파일 ${i.n}개가 들어옴`);
    A.route('GET', 'hero3d', 'viewer', () => h3.info());
    A.route('POST', 'hero3d', 'owner', async (a, req) => { const was = h3.tag, i = await h3.put(req, () => { const t = A.auth(req); return !!t && t.id === a.id && t.role === 'owner'; }); A.audit(a.id, 'hero3d.put', i.tag, was, i.tag, `3D 캐릭터 파일 ${i.n}개`); return i; }, 1);
    A.route('POST', 'hero3d/clear', 'owner', a => { const was = h3.tag, i = h3.clear(); A.audit(a.id, 'hero3d.clear', '', was, '', '3D 캐릭터 대신 그림으로'); return i; }); }
  gw.api.invite = new Invite({ cfg, db, admin: gw.admin, live: gw.live });
  const trial = gw.api.trial = new Trial({ db, admin: gw.admin, live: gw.live, stats, invite: gw.api.invite });
  const control = new Control({ cfg, db, admin: gw.admin, stats, tune, skc, weekly: gw.api.weekly, live: gw.live, world, trial });
  const ctlT = setInterval(() => { try { control.tick(); } catch (e) { console.error('[control]', e); } try { trial.tick(); } catch (e) { console.error('[trial]', e); } }, 60e3); ctlT.unref();
  gw.startHeartbeat();
  await gw.listen();
  console.log(`[draen] listening on ${cfg.HOST}:${cfg.PORT} (ws path /ws) tick ${cfg.TICK_HZ} Hz, snap ${cfg.SNAP_HZ} Hz, max ${cfg.MAX_PLAYERS} players, data ${cfg.DATA_DIR}`);

  /* the ground of the whole world, a block at a time between the ticks, so that nobody walks onto one that has to be read first */
  if (gw.live.terrain) { const T = gw.live.terrain, w = () => { if (!stopping && T.warm()) setTimeout(w, 10).unref(); }; setTimeout(w, 10).unref(); }

  let stopping = false;
  const stop = async sig => {
    if (stopping) return; stopping = true;
    console.log(`[draen] ${sig}: saving and shutting down`);
    world.stop(); world.saveAll();
    await gw.close().catch(() => {});
    await store.close();
    gw.api.close(); stats.close(); db.close();
    process.exit(0);
  };
  process.on('SIGTERM', () => stop('SIGTERM'));
  process.on('SIGINT', () => stop('SIGINT'));
}

main().catch(e => { console.error(e); process.exit(1); });

// A whole early play-through by a bot that plays like a careful player: hunts monsters of its own level with auto-hunt, goes "to town" every few minutes
// (buys potions with its gold, puts on better gear it found), revives and walks back after a death. The world runs TS steps per frame.
// node play1.js <card> <target level> <max sim minutes>   -> one line per level: sim time, kills, deaths, potions bought, gold, gear
const { chromium } = require('playwright');
const card = +process.argv[2] || 0, LV = +process.argv[3] || 10, MAXM = +process.argv[4] || 120, TS = 8;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 833, height: 388 }, hasTouch: true }); const p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto('http://localhost:8765/?ui=mobile&v=' + Date.now()); await p.waitForSelector('#pick .card'); await (await p.$$('#pick .card'))[card].click();
  await p.waitForFunction(() => window.__rpg && window.__rpg.world && window.__rpg.world(), null, { timeout: 30000 }); await p.waitForTimeout(2500);
  await p.evaluate(TS => {
    const R = window.__rpg, B = window.__bot = { t0: R.clock(), deaths: 0, pots: 0, spot: null, spotLv: 0, log: [], lastLv: 1, lastTown: R.clock(), minHp: 1, worn: [], stuckK: 0, stuckT: R.clock() };
    window.__ts = TS;
    const score = b => { const it = R.IT[b.id]; return it.k === 'wpn' ? (it.ws[1] + 1) / 2 + it.add + (b.en || 0) + it.hit * 0.5 : (it.ac || 0) + (b.en || 0) + (it.acc ? 1 : 0); };
    B.town = () => { B.lastTown = R.clock();
      for (let pass = 0; pass < 12; pass++) { let done = 1; for (let i = 0; i < R.S.bag.length; i++) { const bg = R.S.bag[i], it = R.IT[bg.id]; if (!it || it.st || !it.k || it.k === 'mat' || it.k === 'use' || !R.canWear(it) || (bg.bl || 0) < 0 || bg.tried) continue;
          let slot = it.k === 'ring' ? 'ring1' : it.k; const cur = R.S.eq[slot]; if (it.k === 'shield' && R.S.eq.wpn && R.IT[R.S.eq.wpn.id].two) { bg.tried = 1; continue; } if (it.two && R.S.eq.shield && cur && score(bg) <= score(cur) + (R.IT[R.S.eq.shield.id].ac || 0)) { bg.tried = 1; continue; }
          if (!cur || score(bg) > score(cur)) { bg.tried = 1; const id = bg.id; R.equip(i); if (R.S.eq[slot] && R.S.eq[slot].id === id) B.worn.push('L' + R.S.lv + ':' + R.IT[id].n); done = 0; break; } bg.tried = 1; } if (done) break; }
      const want = 12 + R.S.lv * 2, have = R.S.pot || 0, n = Math.max(0, Math.min(want - have, Math.floor(R.S.gold / 30))); if (n > 0 && R.give('hp1', n)) { R.S.gold -= n * 30; B.pots += n; } };
    B.go = () => { const lv = R.S.lv, F = R.SF.fixed.filter(f => R.MT[f.type] && !R.MT[f.type].boss), best = Math.max(...F.map(f => R.MT[f.type].lv).filter(l => l <= lv));
      const C = F.filter(f => R.MT[f.type].lv === best && !R.MT[f.type].elite); const L = C.length ? C : F.filter(f => R.MT[f.type].lv === best); const f = L[Math.random() * L.length | 0]; B.spot = f; B.spotLv = best; R.teleport(f.x + 3, f.z, 't'); R.P.auto = false; setTimeout(() => { R.P.auto = true; }, 1500); };
    B.go(); B.town();
    setInterval(() => { const st = R.st(); B.minHp = Math.min(B.minHp, R.P.hp / st.maxHp);
      if (R.P.dead) { if (!B.reviving) { B.reviving = 1; B.deaths++; setTimeout(() => { document.getElementById('revive').click(); setTimeout(() => { B.reviving = 0; B.town(); B.go(); }, 600); }, 1700); } return; }
      if (R.S.lv !== B.lastLv) { B.log.push({ lv: R.S.lv, min: +((R.clock() - B.t0) / 60).toFixed(1), kills: R.S.kills, deaths: B.deaths, pots: B.pots, gold: R.S.gold, hp: st.maxHp, ac: st.ac, low: Math.round(B.minHp * 100), spot: B.spotLv }); B.lastLv = R.S.lv; B.minHp = 1; B.town(); B.go(); return; }
      if (R.clock() - B.lastTown > 240 || (R.S.pot || 0) < 2 && R.S.gold >= 90) B.town();
      if (R.S.kills !== B.stuckK) { B.stuckK = R.S.kills; B.stuckT = R.clock(); } else if (R.clock() - B.stuckT > 45) { B.stuckT = R.clock(); B.go(); }   // nothing to fight here: another spot
      // the bot picks up what its kills dropped (auto-hunt does not): between fights, whatever lies within a few steps
      if (!R.P.pick && R.P.anim !== 'pick' && !R.P.dead && (!R.P.target || R.P.target.dead || R.P.target.hp >= R.P.target.max) && R.drops.some(d => d.t > 0.5 && d.no == null && Math.hypot(d.tx - R.P.x, d.tz - R.P.z) < 6)) { R.lootBtn(); B.picks = (B.picks || 0) + 1; }
      if (!R.P.auto && !B.reviving) R.P.auto = true; }, 250);
  }, TS);
  let last = 0;
  for (;;) { await p.waitForTimeout(5000); const s = await p.evaluate(() => { const R = window.__rpg, B = window.__bot; return { log: B.log, min: (R.clock() - B.t0) / 60, lv: R.S.lv, worn: B.worn, deaths: B.deaths, exp: R.S.exp, need: R.need(R.S.lv), kills: R.S.kills }; });
    for (; last < s.log.length; last++) console.log(JSON.stringify(s.log[last]));
    if (s.lv >= LV || s.min > MAXM) { console.log('END card', card, 'lv', s.lv, 'exp', s.exp + '/' + s.need, 'min', s.min.toFixed(1), 'kills', s.kills, 'deaths', s.deaths, 'worn', s.worn.join(', '), 'ERRS', errs.slice(0, 3)); break; } }
  await b.close();
})();

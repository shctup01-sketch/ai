'use strict';
// Before the server goes down for a new version: everyone in the world is told, with the seconds left, and where each of them stands is written down.
// systemd sends SIGTERM and waits 90 s (TimeoutStopSec) before it pulls the plug, so the countdown and the closing together must stay well under that.
//   server to all: { t: 'dn', s: seconds left }        again at 30, 10 and 5 s, and to whoever comes in meanwhile
// Nobody in the world: no wait at all.
const MAX = 70, AGAIN = [30, 10, 5];
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function farewell(live, secs, wait = sleep) {
  const n = Math.min(MAX, Math.max(0, +secs || 0)); if (!live || !n || !live.inWorld()) return 0;
  const t0 = Date.now(), end = t0 + n * 1000; live.downAt = end; live.downSay();
  let left = AGAIN.filter(s => s < n);
  while (Date.now() < end) { await wait(Math.min(250, Math.max(1, end - Date.now()))); if (!live.inWorld()) break; const s = (end - Date.now()) / 1000; if (left.length && s <= left[0]) { while (left.length && s <= left[0]) left.shift(); live.downSay(); } }
  live.saveAll(); return Math.round((Date.now() - t0) / 1000);
}
// what is left open when the clients do not answer the goodbye (a phone asleep) is cut, so that the saves are closed in time
const inTime = (job, ms) => Promise.race([job.then(() => true, () => true), sleep(ms).then(() => false)]);
module.exports = { farewell, inTime, MAX };

'use strict';
// Message bus between gateways and zones. Topics in use:
//   zone.<zoneId>   gateway -> zone   {op:'join'|'leave'|'msg', sid, ...}   (objects)
//   sess.<sid>      zone -> gateway   encoded string, forwarded to that socket as-is
//   chat.global     zone -> gateways  encoded string, broadcast to every local socket
//
// LocalBus delivers synchronously in-process. A networked bus (Redis pub/sub, NATS) implements
// the same two methods; zone.* payloads then need JSON/binary serialisation, sess.* and
// chat.global already are strings. See README "Scaling".
class LocalBus {
  constructor() { this.subs = new Map(); }
  publish(topic, msg) {
    const fns = this.subs.get(topic);
    if (fns) for (let i = 0; i < fns.length; i++) fns[i](msg);
  }
  // returns an unsubscribe function
  subscribe(topic, fn) {
    let fns = this.subs.get(topic);
    if (!fns) this.subs.set(topic, fns = []);
    fns.push(fn);
    return () => { const i = fns.indexOf(fn); if (i >= 0) fns.splice(i, 1); if (!fns.length) this.subs.delete(topic); };
  }
}

module.exports = { LocalBus };

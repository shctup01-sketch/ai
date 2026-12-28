'use strict';
// Token bucket: `rate` tokens per second up to `burst`. take() returns false when empty.
class Bucket {
  constructor(rate, burst, now) { this.rate = rate; this.burst = burst; this.tokens = burst; this.t = now; }
  take(now, n = 1) {
    this.tokens = Math.min(this.burst, this.tokens + (now - this.t) * this.rate); this.t = now;
    if (this.tokens < n) return false;
    this.tokens -= n; return true;
  }
  // refilled to the top by now: safe to forget
  full(now) { return this.tokens + (now - this.t) * this.rate >= this.burst; }
}
module.exports = { Bucket };

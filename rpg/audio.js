// ================= sound: ambience and effects, synthesised in the browser; the music (snd/bgm), voice clips and samples are files =================
// Music: the owner's recorded pieces, see the music section at the end.
// Ambience: sea swash synced to the drawn waves, wind with
// gusts, birds, gulls, the windmill's wooden creak. Effects: steel swings, impacts, bow release, fire, footsteps per ground,
// coins, potion, war horn, bells. Everything goes through one shared hall reverb. The context starts on the first touch.
(() => {
  const SND = window.SND = {}; let A = null, OUT, MUS, SFX, AMB, REV, NZ, started = false;
  const LV = [0, 0.35, 0.7, 1], LVN = ['꺼짐', '작게', '보통', '크게'];
  let pref = { bgm: 2, sfx: 2 }; try { Object.assign(pref, JSON.parse(localStorage.getItem('rpg-audio') || '{}')); } catch (e) { }
  SND.label = k => LVN[pref[k]]; SND.cycle = k => { pref[k] = (pref[k] + 1) % 4; if (k === 'bgm' && A) bgSwap(); try { localStorage.setItem('rpg-audio', JSON.stringify(pref)); } catch (e) { } gains(); if (k === 'sfx' && pref.sfx) SND.ui('click'); };
  const rnd = (a, b) => a + Math.random() * (b - a), pick = L => L[Math.random() * L.length | 0], mtof = m => 440 * Math.pow(2, (m - 69) / 12);
  function gains() { if (!A) return; const t = A.currentTime; MUS.gain.setTargetAtTime(LV[pref.bgm] * 0.38, t, 0.3); if (BG) BG.gain.setTargetAtTime(bgLv(), t, 0.3); SFX.gain.setTargetAtTime(LV[pref.sfx], t, 0.1); }

  function init() {
    if (started) { if (A && A.state === 'suspended') A.resume(); if (BG) bgWake(); return; } started = true;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return; A = new AC(); const sr = A.sampleRate;
    const comp = A.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.25; const lim = A.createDynamicsCompressor(); lim.threshold.value = -2; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.002; lim.release.value = 0.1; comp.connect(lim);
    /* the last step: a blow quicker than the limiter still came out above full scale, where it is cut off flat. Up to 0.85 nothing is touched; what is louder bends over and never passes 0.98 */
    const half = A.createGain(), cap = A.createWaveShaper(), cv0 = new Float32Array(8193); half.gain.value = 0.5; for (let i = 0; i < 8193; i++) { const y = (i / 4096 - 1) * 2, q = Math.abs(y); cv0[i] = q <= 0.85 ? y : Math.sign(y) * (0.85 + 0.13 * Math.tanh((q - 0.85) / 0.13)); } cap.curve = cv0; lim.connect(half); half.connect(cap); cap.connect(A.destination);
    OUT = A.createGain(); OUT.gain.value = 2.6; OUT.connect(comp);
    // hall reverb: a decaying stereo noise impulse, darker as it fades. Made right after the tap that starts the sound, one ear at a time, not within it (the tap itself waited for all of it)
    const n = Math.floor(sr * 3.2), ir = A.createBuffer(2, n, sr);
    const ear = c => { const d = ir.getChannelData(c); let lp = 0; for (let i = 0; i < n; i++) { const t = i / n, k = 0.55 - 0.45 * t; lp += k * ((Math.random() * 2 - 1) - lp); d[i] = lp * Math.pow(1 - t, 2.6) * (i < sr * 0.012 ? i / (sr * 0.012) : 1); } };
    const cv = A.createConvolver(); setTimeout(() => { ear(0); setTimeout(() => { ear(1); setTimeout(() => { cv.buffer = ir; }, 16); }, 16); }, 16); REV = A.createGain(); REV.gain.value = 0.5; REV.connect(cv); cv.connect(OUT);
    MUS = A.createGain(); MUS.gain.value = 0; MUS.connect(OUT); SFX = A.createGain(); SFX.gain.value = 0; SFX.connect(OUT);
    AMB = A.createGain(); AMB.gain.value = 1; AMB.connect(SFX);
    NZ = A.createBuffer(1, sr * 2, sr); { const d = NZ.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
    MUS.gain.value = LV[pref.bgm] * 0.38; SFX.gain.value = LV[pref.sfx]; ambInit(); if (YD.want) SND.yardAmb(1); bgInit(); smpLoad(); SND.need(BFQ);
    document.addEventListener('visibilitychange', () => { if (!A) return; document.hidden ? A.suspend() : A.resume(); });
  }
  ['pointerdown', 'touchend', 'keydown'].forEach(e => addEventListener(e, init, { capture: true, passive: true }));
  addEventListener('pointerdown', e => { const b = e.target.closest && e.target.closest('.btn,.ib,.tap,button'); if (b && started) SND.ui('click'); }, { capture: true, passive: true });

  // ---------- building blocks ----------
  const now = () => A.currentTime;
  function chain(dst, pan, rev) { const g = A.createGain(); let head = g; if (pan) { const p = A.createStereoPanner(); p.pan.value = Math.max(-1, Math.min(1, pan)); g.connect(p); head = p; } head.connect(dst); if (rev) { const s = A.createGain(); s.gain.value = rev; head.connect(s); s.connect(REV); } return g; }
  // a burst of filtered noise: f [start, end] Hz sweep, a/d attack/decay seconds, v peak
  function noise(o) { const t = o.t || now(), s = A.createBufferSource(); s.buffer = NZ; s.loop = true; s.playbackRate.value = o.rate || 1; const f = A.createBiquadFilter(); f.type = o.type || 'bandpass'; f.Q.value = o.q == null ? 1 : o.q;
    f.frequency.setValueAtTime(o.f[0], t); if (o.f[1]) f.frequency.exponentialRampToValueAtTime(o.f[1], t + (o.fs || o.a + o.d)); if (o.f[2]) f.frequency.exponentialRampToValueAtTime(o.f[2], t + o.a + o.d);
    const g = chain(o.dst || SFX, o.pan, o.rev); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(o.v, t + o.a); g.gain.exponentialRampToValueAtTime(0.0001, t + o.a + o.d);
    s.connect(f); f.connect(g); s.start(t, Math.random() * 1.8); s.stop(t + o.a + o.d + 0.05); }
  // a pitched tone with a pitch glide: f [start, end]
  function tone(o) { const t = o.t || now(), s = A.createOscillator(); s.type = o.w || 'sine'; s.frequency.setValueAtTime(o.f[0], t); if (o.f[1]) s.frequency.exponentialRampToValueAtTime(o.f[1], t + (o.fs || o.a + o.d));
    const g = chain(o.dst || SFX, o.pan, o.rev); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(o.v, t + o.a); g.gain.exponentialRampToValueAtTime(0.0001, t + o.a + o.d);
    let last = s; if (o.lp) { const f = A.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = o.lp; s.connect(f); last = f; } last.connect(g); s.start(t); s.stop(t + o.a + o.d + 0.05); }
  // struck metal / bell: inharmonic partials with their own decays
  function bell(o) { const t = o.t || now(), P = o.p || [[1, 1, 1], [2.76, 0.5, 0.6], [5.4, 0.25, 0.35], [8.93, 0.12, 0.2]];
    for (const [r, a, dk] of P) tone({ t, f: [o.f * r], a: 0.003, d: o.d * dk, v: o.v * a, pan: o.pan, rev: o.rev, dst: o.dst }); }

  // Karplus-Strong plucked string, rendered once per pitch/timbre and cached (integer delay -> retuned by playbackRate)
  // (a high string has died away long before the end: the note stops where it falls 90 dB under its loudest, too faint for any ear, instead of keeping seconds of silence)
  const KS = {}; let KSO = null;
  function ksBuf(m, kind) { const key = kind + m; if (KS[key]) return KS[key]; const sr = A.sampleRate, f = mtof(m), N = Math.max(2, Math.round(sr / f)), real = sr / N;
    const harp = kind === 'h', dur = harp ? 4.2 : 2.6, b = new Float32Array(N), out = KSO && KSO.length >= sr * 4.2 ? KSO : (KSO = new Float32Array(Math.ceil(sr * 4.2))); let len = Math.floor(sr * dur);
    const br = harp ? 0.55 : 0.38; let lp = 0; for (let i = 0; i < N; i++) { lp += br * ((Math.random() * 2 - 1) - lp); b[i] = lp; }   // softer excitation = warmer (gut strings, fingers)
    const damp = harp ? 0.9985 : 0.9962 - Math.max(0, m - 60) * 0.0001, dh = damp * 0.5; let pk = 0, dc = 0, prev = 0;
    for (let i = 0; i < len;) { let top = 0; for (let j = 0; j < N && i < len; j++, i++) { const a = b[j]; b[j] = dh * (a + b[j + 1 < N ? j + 1 : 0]); dc = a - prev + 0.995 * dc; prev = a; out[i] = dc; const q = dc < 0 ? -dc : dc; if (q > top) top = q; } if (top > pk) pk = top; else if (top < pk * 3e-5) len = i; }
    const buf = A.createBuffer(1, len, sr), d = buf.getChannelData(0); for (let i = 0; i < len; i++) d[i] = out[i] / (pk || 1) * (i < 40 ? i / 40 : 1);
    return (KS[key] = { buf, rate: f / real }); }
  function pluck(m, t, v, kind, dst, pan) { const K = ksBuf(m, kind || 'l'), s = A.createBufferSource(); s.buffer = K.buf; s.playbackRate.value = K.rate;
    const body = A.createBiquadFilter(); body.type = 'peaking'; body.frequency.value = kind === 'h' ? 380 : 240; body.Q.value = 1.2; body.gain.value = 5;
    const top = A.createBiquadFilter(); top.type = 'lowpass'; top.frequency.value = kind === 'h' ? 4200 : 2600;
    const g = chain(dst || MUS, pan, 0.55); g.gain.value = v; s.connect(body); body.connect(top); top.connect(g); s.start(t); }

  // ---------- recorded samples (snd/*.mp3, tools/fx/snd.py; CC0 packs from opengameart.org) ----------
  const SMP = {}, SMPN = ['a1', 'a2', 'a3', 'm1', 'm2', 'm3', 's1', 's2', 's3', 'k1', 'r1', 'b1', 'b2', 'b3', 'p1', 'ch1', 'ch2', 'ch3', 'ch4', 'cn1', 'cn2', 'cn3', 'cd1', 'cd2', 'cd3'];   /* p1: drinking a potion */   // recordings the owner supplied: k1 the knight's sword slash, r1 many arrows flying by (arrow rain), b1-b3 shield impacts (block, one at random)
  SND.smpN = () => Object.keys(SMP).length;
  // SND.addr (index.html): the address the published game keeps a sound under, so the copy on the device is used
  const snd = p => (SND.addr ? SND.addr(p) : Promise.resolve(p)).then(u => SND.net ? SND.net(u).then(b => ({ arrayBuffer: () => b })) : fetch(u));   /* SND.net (index.html): asks again after a moment without signal */
  function smpLoad() { for (const n of SMPN) snd('snd/' + n + '.mp3').then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { SMP[n] = b; }).catch(() => { }); }
  // buff recordings (snd/bf_<key>.mp3, one per buff; supplied by the owner): fetched when first wanted, SND.need(keys) asks for a class's set ahead of time
  const BFW = {}, bfLoad = k => { const n = 'bf_' + k; if (BFW[n] || !A) return; BFW[n] = 1; snd('snd/' + n + '.mp3').then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { SMP[n] = b; }).catch(() => { BFW[n] = 0; }); };
  let BFQ = []; SND.need = ks => { if (!A) { BFQ = ks; return; } for (const k of ks) bfLoad(k); };
  // sample(name | [names], {v, rate, pan, rev, t, lp}) -> false if none of them is loaded yet
  function sample(n, o) { if (Array.isArray(n)) n = pick(n.filter(q => SMP[q])); const b = SMP[n]; if (!b) return false; const src = A.createBufferSource(); src.buffer = b; src.playbackRate.value = (o.rate || 1) * rnd(0.94, 1.06);
    let last = src; if (o.lp) { const f = A.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = o.lp; src.connect(f); last = f; } const g = chain(SFX, o.pan, o.rev); g.gain.value = o.v; last.connect(g); src.start(o.t || now()); return true; }

  // ---------- positional helper (game metres, the hero is the listener) ----------
  let LX = 0, LZ = 0; const near = (x, z) => { if (x == null) return { v: 1, pan: 0 }; const d = Math.hypot(x - LX, z - LZ); return { v: d < 4 ? 1 : Math.max(0, 1 - (d - 4) / 16), pan: (x - LX) / 14 }; };

  // ---------- a blade, heard as it is seen ----------
  // The recording k1 is quiet for its first 0.09 s and loudest 0.225 s after its start. dt: in how many seconds the blade will be at its quickest;
  // the recording is laid so that its loudest moment falls there (with too little time left its quiet beginning is left out), and the way from here to
  // the loudspeaker is allowed for. The tail of the cut before gives way to the next. -> { t, stop(all) }: stop() takes back a cut that has not come yet, stop(1) also one still ringing
  const K1 = 0.225, late = () => Math.max(0, Math.min(0.15, (A.outputLatency || A.baseLatency || 0) - 0.02)); let BL = null;
  const hush = (g, src, at) => all => { const q = now(); if (!all && q > at - 0.02) return; g.gain.cancelScheduledValues(q); g.gain.setTargetAtTime(0, q, 0.02); if (src) src.stop(q + 0.2); };
  function blade(o, a) { const b = SMP.k1; if (!b) return null; const t = now(), r = (a.rate || 1) * rnd(0.96, 1.04), at = Math.max(t, t + a.dt - late()), v = a.v * o.v * rnd(0.88, 1.06); let s = at - K1 / r, off = 0; if (s < t) { off = Math.min(K1 - 0.02, (t - s) * r); s = t; }
    const src = A.createBufferSource(), g = chain(SFX, o.pan); src.buffer = b; src.playbackRate.value = r; src.connect(g); if (off) { g.gain.setValueAtTime(0.0001, s); g.gain.linearRampToValueAtTime(v, s + 0.012); } else g.gain.setValueAtTime(v, s);
    if (BL && t - BL.t < 1) BL.g.gain.setTargetAtTime(0, Math.max(t, at - 0.08, BL.t + 0.04), 0.035); src.start(s, off); return BL = { t: at, g, stop: hush(g, src, at) }; }

  // ================= effects =================
  const FX = {
    swing(o, a) { a = typeof a === 'object' && a ? a : { heavy: a }; const heavy = a.heavy, k = heavy ? 1.35 : 1, B = blade(o, { dt: a.dt == null ? K1 : a.dt, v: a.v || (heavy ? 1.0 : 0.85), rate: a.rate || (heavy ? 0.82 : 1) }); if (B) return B; const t = now() + Math.max(0, (a.dt || 0) - 0.06); if (sample(['s1', 's2', 's3'], { t, v: 0.9 * o.v, rate: heavy ? 0.72 : 1, pan: o.pan })) { noise({ t, type: 'lowpass', q: 0.5, f: [900, 260], a: 0.05, d: 0.2 * k, v: 0.3 * o.v, pan: o.pan }); return; } noise({ t, type: 'bandpass', q: 1.6, f: [500 * rnd(0.9, 1.1), 2600 / k, 700], a: 0.07 * k, d: 0.17 * k, v: 1.0 * o.v, pan: o.pan });
      noise({ t, type: 'lowpass', q: 0.5, f: [900, 260], a: 0.05, d: 0.22 * k, v: 0.5 * o.v, pan: o.pan }); noise({ t, type: 'highpass', q: 0.8, f: [5200, 3000], a: 0.05 * k, d: 0.1, v: 0.16 * o.v, pan: o.pan }); },   // the blade's edge in the air
    // a hit that lands: a chest thump under everything, a sharp crack on top, then what the weapon is made of
    // (SND.cls: knight = steel bite and a ring, archer = the arrow driving in, mage = a burst of fire). big = critical or skill.
    hit(o, big) { o = { ...o, v: o.v * rnd(0.86, 1.08) }; const p = rnd(0.9, 1.1), t = now(), c = SND.cls || 'knight', V = o.v * (big ? 1.25 : 1);   /* no two blows quite as loud or as high */
      const S = c === 'archer' ? ['a1', 'a2', 'a3'] : ['m1', 'm2'];
      if (c === 'knight') {   // a blade biting in: a heavy thud, the body taking it and a short dull cut (no ringing or scraping steel)
        tone({ t, f: [150 * p, 44], a: 0.003, d: big ? 0.24 : 0.15, v: 1.0 * V, pan: o.pan });
        tone({ t, f: [92 * p, 38], a: 0.004, d: big ? 0.3 : 0.2, v: 0.55 * V, pan: o.pan });
        noise({ t, type: 'bandpass', q: 0.8, f: [640 * p, 230], a: 0.002, d: 0.11, v: 0.8 * V, pan: o.pan });
        noise({ t, type: 'bandpass', q: 1.1, f: [2100 * p, 800], a: 0.001, d: 0.06, v: 0.5 * V, pan: o.pan, rev: 0.12 });
        noise({ t, type: 'lowpass', q: 0.7, f: [3200, 900], a: 0.001, d: 0.022, v: 0.4 * V, pan: o.pan });
        if (big) { tone({ t, f: [76, 30], a: 0.004, d: 0.42, v: 0.85 * o.v, pan: o.pan }); noise({ t: t + 0.02, type: 'bandpass', q: 0.9, f: [1300 * p, 420], a: 0.002, d: 0.14, v: 0.55 * V, pan: o.pan, rev: 0.4 }); }
        return; }
      if (sample(S, { t, v: (c === 'mage' ? 0.8 : 1.0) * V, pan: o.pan, rev: big ? 0.35 : 0.12 })) {
        tone({ t, f: [150 * p, 46], a: 0.003, d: big ? 0.22 : 0.13, v: (c === 'archer' ? 0.6 : 0.85) * V, pan: o.pan });                 // weight under the strike
        noise({ t, type: 'bandpass', q: 0.8, f: [700 * p, 260], a: 0.002, d: 0.09, v: 0.45 * V, pan: o.pan });                        // the body taking it
        if (c === 'mage') sample('m3', { t, v: (big ? 0.75 : 0.5) * V, pan: o.pan, rev: 0.3 });                                     // the flame washing over
        if (big) { sample(S, { t: t + 0.015, v: 0.7 * V, rate: 0.7, pan: o.pan, rev: 0.5 }); tone({ t, f: [78, 30], a: 0.004, d: 0.4, v: 0.8 * o.v, pan: o.pan }); }
        return; }
      tone({ t, f: [165 * p, 44], a: 0.003, d: big ? 0.26 : 0.17, v: 1.0 * V, pan: o.pan });                                   // thump
      noise({ t, type: 'highpass', q: 0.7, f: [4200], a: 0.001, d: 0.028, v: 0.75 * V, pan: o.pan });                           // crack
      noise({ t, type: 'bandpass', q: 0.8, f: [950 * p, 340], a: 0.002, d: 0.12, v: 0.75 * V, pan: o.pan });                    // body
      if (c === 'knight') { noise({ t, type: 'bandpass', q: 2.2, f: [3400 * p, 1500], a: 0.001, d: 0.09, v: 0.6 * V, pan: o.pan });
        bell({ t, f: rnd(1700, 2300), d: big ? 0.42 : 0.2, v: (big ? 0.15 : 0.085) * o.v, pan: o.pan, rev: big ? 0.5 : 0.2, p: [[1, 1, 1], [2.32, 0.6, 0.7], [3.9, 0.35, 0.45], [6.1, 0.2, 0.3]] }); }
      else if (c === 'archer') { tone({ t, f: [340 * p, 120], a: 0.002, d: 0.07, v: 0.85 * V, pan: o.pan }); noise({ t, type: 'bandpass', q: 3.2, f: [1700 * p, 900], a: 0.001, d: 0.05, v: 0.7 * V, pan: o.pan });
        noise({ t: t + 0.03, type: 'bandpass', q: 18, f: [rnd(170, 220)], a: 0.004, d: 0.16, v: 1.4 * V, pan: o.pan }); }                                                                             // the shaft still humming
      else { noise({ t, type: 'lowpass', q: 1.1, f: [3200, 220], a: 0.004, d: big ? 0.42 : 0.28, v: 0.62 * V, pan: o.pan, rev: 0.3 }); tone({ t, f: [95, 40], a: 0.004, d: 0.24, v: 0.5 * V, pan: o.pan }); crackle(o, big ? 0.45 : 0.25, big ? 9 : 5); }
      if (big) { tone({ t, f: [72, 30], a: 0.004, d: 0.42, v: 0.75 * o.v, pan: o.pan }); noise({ t, type: 'highpass', q: 0.7, f: [3200], a: 0.002, d: 0.16, v: 0.3 * o.v, pan: o.pan, rev: 0.6 });
        noise({ t: t + 0.07, type: 'bandpass', q: 0.9, f: [800, 300], a: 0.004, d: 0.14, v: 0.28 * o.v, pan: o.pan, rev: 0.5 }); } },
    // a struck / dying monster: the body taking the blow (a dull flesh thud and hide or fur), sized by the monster; no voice of any kind
    yelp(o, a) { const size = (a && a.size) || 0, die = a && a.die, t = now() + 0.01, k = [0.7, 0.9, 1.15][size] * (die ? 1.25 : 1), v = (die ? 0.34 : 0.22) * o.v * rnd(0.84, 1.1), p = rnd(0.9, 1.1);
      tone({ t, f: [[170, 120, 85][size] * p, [60, 45, 34][size]], a: 0.003, d: 0.12 * k, v: v * 1.1, pan: o.pan });
      noise({ t, type: 'lowpass', q: 1.2, f: [[1400, 1000, 700][size] * p, 250], a: 0.002, d: 0.08 * k, v: v * 1.2, pan: o.pan });
      noise({ t: t + 0.01, type: 'bandpass', q: 0.9, f: [2600, 1200], a: 0.006, d: 0.07 * k, v: v * 0.45, pan: o.pan });
      if (die) noise({ t: t + 0.05, type: 'bandpass', q: 1.4, f: [900, 300], a: 0.02, d: 0.25 * k, v: v * 0.45, pan: o.pan, rev: 0.3 }); },
    arrow(o) { noise({ type: 'bandpass', q: 2.5, f: [3800, 2000], a: 0.02, d: 0.05, v: 0.3 * o.v, pan: o.pan }); },   // the arrow's last hiss; the strike itself is 'hit'
    bow(o, big) { const t = now(), f = rnd(88, 100);
      tone({ t, f: [f * 2, f * 1.6], w: 'triangle', lp: 1100, a: 0.002, d: 0.34, v: 0.42 * o.v, pan: o.pan }); tone({ t, f: [f, f * 0.94], w: 'sawtooth', lp: 600, a: 0.002, d: 0.24, v: 0.3 * o.v, pan: o.pan });
      noise({ t, type: 'highpass', q: 0.6, f: [2500], a: 0.001, d: 0.035, v: 0.55 * o.v, pan: o.pan }); tone({ t, f: [150, 70], a: 0.002, d: 0.07, v: 0.4 * o.v, pan: o.pan });   // the string's snap and the limbs' knock
      noise({ t: t + 0.02, type: 'bandpass', q: 2.5, f: [3600, 1300], a: 0.04, d: big ? 0.3 : 0.2, v: 0.26 * o.v, pan: o.pan }); },
    cast(o, big) { noise({ type: 'lowpass', q: 1.5, f: [250, 2600], a: 0.18, d: 0.25, v: (big ? 0.8 : 0.58) * o.v, pan: o.pan, rev: 0.3 }); tone({ f: [70, 150], a: 0.16, d: 0.2, v: (big ? 0.4 : 0.28) * o.v, pan: o.pan }); crackle(o, 0.35, 8); },
    boom(o, big) { noise({ type: 'lowpass', q: 0.8, f: [2200, 160], a: 0.01, d: big ? 0.9 : 0.5, v: (big ? 0.42 : 0.27) * o.v, pan: o.pan, rev: 0.35 }); tone({ f: [80, 38], a: 0.005, d: big ? 0.6 : 0.35, v: (big ? 0.48 : 0.3) * o.v, pan: o.pan }); crackle(o, big ? 0.9 : 0.5, big ? 14 : 7); },
    whiff(o) { noise({ type: 'bandpass', q: 1.8, f: [1600, 3200], a: 0.03, d: 0.09, v: 0.45 * o.v, pan: o.pan }); },
    hurt(o) { o = { ...o, v: o.v * rnd(0.86, 1.08) }; const p = rnd(0.9, 1.1); tone({ f: [95 * p, 45], a: 0.004, d: 0.18, v: 0.6 * o.v }); noise({ type: 'lowpass', q: 0.6, f: [900 * p, 250], a: 0.003, d: 0.15, v: 0.3 * o.v });
      for (let i = 0; i < 5; i++) noise({ t: now() + i * rnd(0.015, 0.03), type: 'bandpass', q: 6, f: [rnd(4200, 6800)], a: 0.001, d: 0.04, v: 0.07 * o.v }); },   // mail rings
    fall(o) { const t = now() + 0.28; tone({ t, f: [80, 36], a: 0.006, d: 0.34, v: 0.5 * o.v, pan: o.pan }); noise({ t, type: 'lowpass', q: 0.6, f: [800, 180], a: 0.01, d: 0.38, v: 0.34 * o.v, pan: o.pan }); noise({ t: t + 0.02, type: 'bandpass', q: 1.2, f: [1800, 700], a: 0.01, d: 0.12, v: 0.14 * o.v, pan: o.pan }); },   // the body coming down
    // picking something up: a hand into a leather pouch — two rustles and the soft pat of it landing; coins add a short close jingle
    pickup(o, kind) { const t = now() + 0.02; if (kind === 'gold' && sample(['cn1', 'cn2', 'cn3'], { v: 0.62 * o.v, pan: o.pan, rev: 0.06 })) return;   /* 루엔: real coins (snd/cn*, tools/fx/coin.py) gathered into a pouch */
      noise({ t, type: 'bandpass', q: 0.8, f: [2600, 900], a: 0.012, d: 0.09, v: 0.2 * o.v, pan: o.pan }); noise({ t: t + 0.075, type: 'bandpass', q: 0.9, f: [1700, 650], a: 0.012, d: 0.07, v: 0.15 * o.v, pan: o.pan });
      noise({ t: t + 0.13, type: 'lowpass', q: 0.6, f: [520, 170], a: 0.004, d: 0.08, v: 0.26 * o.v, pan: o.pan }); tone({ t: t + 0.13, f: [130, 68], a: 0.004, d: 0.09, v: 0.2 * o.v, pan: o.pan, lp: 380 });
      if (kind === 'gold') for (let i = 0; i < 4; i++) bell({ t: t + 0.11 + i * rnd(0.025, 0.045), f: rnd(3300, 5200), d: rnd(0.06, 0.11), v: 0.03 * o.v, pan: o.pan, p: [[1, 1, 1], [2.4, 0.6, 0.7], [4.1, 0.3, 0.4]] }); },
    coins(o, n) { const t = now() + 0.35, big = n > 8; if (sample(['cd1', 'cd2', 'cd3'], { t, v: (n < 5 ? 0.4 : big ? 0.62 : 0.5) * o.v, pan: o.pan, rev: 0.1 })) { if (big) { sample(['cd1', 'cd2', 'cd3'], { t: t + 0.09, v: 0.5 * o.v, rate: 0.9, pan: o.pan, rev: 0.12 }); sample(['cn1', 'cn2', 'cn3'], { t: t + 0.2, v: 0.4 * o.v, rate: 0.92, pan: o.pan, rev: 0.12 }); } return; }   /* they fall on the earth and knock against each other */
      for (let i = 0; i < (n || 5); i++) bell({ t: t + rnd(0, 0.45) + i * 0.05, f: rnd(2900, 4300), d: rnd(0.12, 0.25), v: 0.028 * o.v, pan: o.pan, p: [[1, 1, 1], [2.4, 0.6, 0.7], [4.1, 0.3, 0.4]] }); },
    // a buff taking hold: its own recording (key = the buff), or the older synthesized sound while the file is still on its way
    buf(o, k) { if (SMP['bf_' + k]) { const src = A.createBufferSource(); src.buffer = SMP['bf_' + k]; const g = chain(SFX, o.pan, 0.18); g.gain.value = 0.85 * o.v; src.connect(g); src.start(now()); return; } if (!/^n_/.test(k)) bfLoad(k);
      const f = { cry: 'warcry', k_def: 'wall', k_wall: 'wall', k_guard: 'wall', k_berserk: 'warcry', k_will: 'will', hawk: 'hawk', a_wind: 'wind', a_reaper: 'mark', m_mshield: 'mshield', m_haste: 'haste', focus: 'focus', m_stop: 'stop', bless: 'gulp0', holy: 'gulp0', n_ward: 'nward', n_guard: 'nguard', n_mend: 'nmend' }[k]; if (FX[f]) FX[f](o); },
    gulp(o) { if (!sample('p1', { v: 1.0 * o.v, pan: o.pan })) FX.gulp0(o); },   // potions: the supplied recording
    gulp0(o) { const t = now(); for (let i = 0; i < 3; i++) { const tt = t + i * rnd(0.2, 0.26); noise({ t: tt, type: 'bandpass', q: 5, f: [rnd(380, 480), 260], a: 0.02, d: 0.09, v: 0.08 * o.v }); tone({ t: tt, f: [rnd(200, 240), 150], a: 0.01, d: 0.06, v: 0.025 * o.v, lp: 500 }); }   // swallows
      noise({ t: t + 0.45, type: 'bandpass', q: 0.9, f: [300, 2200, 800], a: 0.35, d: 0.6, v: 0.06 * o.v, rev: 0.7 }); noise({ t: t + 0.55, type: 'highpass', q: 0.7, f: [4500, 7000], a: 0.25, d: 0.6, v: 0.025 * o.v, rev: 0.8 }); },   // warmth spreading
    horn(o) { const t = now(); tone({ t, f: [62, 46], a: 0.004, d: 0.5, v: 0.28 * o.v, pan: o.pan }); noise({ t, type: 'lowpass', q: 0.8, f: [500, 120], a: 0.004, d: 0.3, v: 0.12 * o.v, pan: o.pan });
      for (const [f, v] of [[110, 0.08], [165, 0.05], [220, 0.025]]) { const s = A.createOscillator(), lp = A.createBiquadFilter(), g = chain(SFX, o.pan, 0.6); s.type = 'sawtooth'; s.frequency.setValueAtTime(f * 0.97, t + 0.1); s.frequency.linearRampToValueAtTime(f, t + 0.3);
        lp.type = 'lowpass'; lp.Q.value = 2; lp.frequency.setValueAtTime(250, t + 0.1); lp.frequency.exponentialRampToValueAtTime(1300, t + 0.45); lp.frequency.exponentialRampToValueAtTime(400, t + 1.3);
        g.gain.setValueAtTime(0.0001, t + 0.1); g.gain.exponentialRampToValueAtTime(v * o.v, t + 0.35); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.5); s.connect(lp); lp.connect(g); s.start(t + 0.1); s.stop(t + 1.6); } },
    slash(o) { FX.swing(o, true); noise({ t: now() + 0.08, type: 'highpass', q: 0.8, f: [2800], a: 0.003, d: 0.25, v: 0.12 * o.v, pan: o.pan, rev: 0.5 }); },
    spin(o) { for (let i = 0; i < 2; i++) noise({ t: now() + i * 0.17, type: 'bandpass', q: 1.3, f: [600, 2000, 600], a: 0.08, d: 0.14, v: 0.45 * o.v, pan: o.pan }); },
    // level up: a great bronze gong struck once, a rush of air rising round the hero, a fine glitter of dust (no fanfare)
    lvup() { const t = now(); bell({ t, f: 98, d: 3.6, v: 0.09, rev: 1, p: [[1, 1, 1], [1.52, 0.7, 0.9], [2.31, 0.5, 0.7], [3.17, 0.35, 0.5], [4.07, 0.2, 0.4], [5.43, 0.12, 0.3]] }); tone({ t, f: [70, 40], a: 0.004, d: 0.6, v: 0.45 });
      noise({ t, type: 'bandpass', q: 0.9, f: [250, 2200, 900], a: 0.7, d: 0.9, v: 0.12, rev: 0.8 }); noise({ t: t + 0.2, type: 'highpass', q: 0.7, f: [5000, 8000], a: 0.4, d: 1.6, v: 0.05, rev: 0.9 }); },
    death() { const t = now(); bell({ t, f: 55, d: 5, v: 0.08, rev: 1, p: [[1, 1, 1], [1.48, 0.5, 0.8], [2.31, 0.3, 0.6], [3.62, 0.2, 0.4], [4.9, 0.1, 0.3]] }); noise({ t: t + 0.2, type: 'lowpass', q: 0.7, f: [420, 110], a: 1.4, d: 3.6, v: 0.08, rev: 0.8 }); },
    step(o, ground) { const t = now(), p = rnd(0.85, 1.15), v = 0.15 * o.v * rnd(0.8, 1.1);   // soft: heard, never ticking over the music
      if (ground === 'sand') noise({ t, type: 'lowpass', q: 0.4, f: [1800 * p, 700], a: 0.035, d: 0.13, v: v });
      else if (ground === 'stone') { tone({ t, f: [140 * p, 70], a: 0.006, d: 0.06, v: v * 1.2, lp: 400 }); noise({ t, type: 'bandpass', q: 1.2, f: [1500 * p], a: 0.005, d: 0.035, v: v * 0.45 }); }
      else { noise({ t, type: 'bandpass', q: 0.8, f: [1300 * p, 800], a: 0.018, d: 0.09, v: v * 1.6 }); tone({ t, f: [110, 60], a: 0.006, d: 0.05, v: v * 0.9 }); } },
  };
  function crackle(o, len, n) { for (let i = 0; i < n; i++) noise({ t: now() + rnd(0, len), type: 'bandpass', q: 3, f: [rnd(1500, 5000)], a: 0.001, d: rnd(0.008, 0.03), v: rnd(0.05, 0.14) * o.v, pan: o.pan }); }
  // ================= skill sounds =================
  // Every skill has its own voice, built from layers the way a foley artist would: a body (the low weight under it), the
  // material (steel, wood, ice, fire, lightning), the air it moves, and a tail into the hall. Each layer has its own envelope
  // and filter sweep; durations follow what is on screen (a 3 s pillar roars for 3 s, a 1 s meteor screams for 1 s).
  // building blocks with point envelopes: pts = [[seconds from start, value], ...]
  const pts = (p, P, t, ex) => { p.cancelScheduledValues(t); p.setValueAtTime(ex ? Math.max(1e-4, P[0][1]) : P[0][1], t + P[0][0]); for (let i = 1; i < P.length; i++) ex ? p.exponentialRampToValueAtTime(Math.max(1e-4, P[i][1]), t + P[i][0]) : p.linearRampToValueAtTime(P[i][1], t + P[i][0]); };
  const WSC = {}; const shaper = k => WSC[k] || (WSC[k] = (() => { const n = 1024, c = new Float32Array(n); for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1; c[i] = Math.tanh(x * k) / Math.tanh(k); } return c; })());
  // output stage with an optional moving pan: o.pan (fixed) or o.pp [[t, pan], ...]
  // the layers of one sound that lie in the same place and send as much into the hall go through one panner and one send (they add up to just the same;
  // a shower of ice had a hundred of each, and a phone has to work every one of them through)
  // a grain of a scatter lands in one of seven places across its width w, so grains that land together share the way out too
  const spot = w => (Math.floor(Math.random() * 7) - 3) / 3 * w;
  let WAY = new Map(), wayT = -1; const way = (pan, rev) => { if (wayT !== A.currentTime) { wayT = A.currentTime; WAY = new Map(); } const k = pan + '|' + (rev || 0); let p = WAY.get(k); if (p) return p;
    p = A.createStereoPanner(); p.pan.value = pan; p.connect(SFX); if (rev) { const s = A.createGain(); s.gain.value = rev; p.connect(s); s.connect(REV); } WAY.set(k, p); return p; };
  function out2(o, t, end) { const g = A.createGain(); if (!o.pp && !o.dst) { g.connect(way(Math.max(-1, Math.min(1, o.pan || 0)), o.rev)); pts(g.gain, o.g.map(([a, b]) => [a, b * o.v]), t, 1); return g; }
    const p = A.createStereoPanner(); g.connect(p); p.connect(o.dst || SFX); if (o.pp) pts(p.pan, o.pp.map(([a, b]) => [a, Math.max(-1, Math.min(1, b + (o.pan || 0)))]), t); else p.pan.value = Math.max(-1, Math.min(1, o.pan || 0));
    if (o.rev) { const s = A.createGain(); s.gain.value = o.rev; p.connect(s); s.connect(REV); } pts(g.gain, o.g.map(([a, b]) => [a, b * o.v]), t, 1); return g; }
  // noise through a moving filter: {t, type, q, fp, g, v, pan|pp, rev, ws, rate, am:[hz, depth]}
  function nz(o) { const t = o.t || now(), end = o.g[o.g.length - 1][0], s = A.createBufferSource(); s.buffer = NZ; s.loop = true; s.playbackRate.value = o.rate || 1;
    const f = A.createBiquadFilter(); f.type = o.type || 'bandpass'; f.Q.value = o.q == null ? 1 : o.q; pts(f.frequency, o.fp, t, 1); let last = s;
    if (o.ws) { const w = A.createWaveShaper(); w.curve = shaper(o.ws); last.connect(w); last = w; } last.connect(f); last = f;
    if (o.am) { const m = A.createGain(), l = A.createOscillator(), lg = A.createGain(); m.gain.value = 1 - o.am[1]; l.frequency.value = o.am[0]; lg.gain.value = o.am[1]; l.connect(lg); lg.connect(m.gain); last.connect(m); last = m; l.start(t); l.stop(t + end + 0.05); }
    last.connect(out2(o, t, end)); s.start(t, Math.random() * 1.8); s.stop(t + end + 0.05); }
  // oscillator with a moving pitch: {t, w, fp, g, v, pan|pp, rev, lp, lpp, vib:[hz, cents], det}
  function os(o) { const t = o.t || now(), end = o.g[o.g.length - 1][0], s = A.createOscillator(); s.type = o.w || 'sine'; pts(s.frequency, o.fp, t, 1); if (o.det) s.detune.value = o.det;
    if (o.vib) { const l = A.createOscillator(), lg = A.createGain(); l.frequency.value = o.vib[0]; lg.gain.value = o.vib[1]; l.connect(lg); lg.connect(s.detune); l.start(t); l.stop(t + end + 0.05); }
    let last = s; if (o.lp || o.lpp) { const f = A.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = o.q || 0.8; if (o.lpp) pts(f.frequency, o.lpp, t, 1); else f.frequency.value = o.lp; s.connect(f); last = f; }
    last.connect(out2(o, t, end)); s.start(t); s.stop(t + end + 0.05); }
  const sub = (o, t, f0, f1, d, v) => os({ t, fp: [[0, f0], [d, f1]], g: [[0, 0], [0.004, v], [d, 0]], v: o.v, pan: o.pan });   // the weight under a blow
  // struck material: inharmonic partials, each with its own decay
  const ring = (o, t, f, d, v, P, rev) => { for (const [r, a, k] of P || [[1, 1, 1], [2.76, 0.5, 0.6], [5.4, 0.25, 0.35], [8.93, 0.12, 0.2]]) os({ t, fp: [[0, f * r]], g: [[0, 0], [0.002, v * a], [d * k, 0]], v: o.v, pan: o.pan, rev: rev == null ? 0.3 : rev }); };
  // ice / glass: a scatter of tiny high rings
  const shards = (o, t, n, spread, lo, hi, v, rev) => { for (let i = 0; i < n; i++) { const tt = t + Math.pow(Math.random(), 1.6) * spread, f = rnd(lo, hi); ring(o, tt, f, rnd(0.06, 0.28), v * rnd(0.5, 1), [[1, 1, 1], [2.41, 0.4, 0.6], [3.93, 0.2, 0.4]], rev == null ? 0.5 : rev); } };
  // grit: short dry clicks (gravel, splinters, crackling fire)
  const grit = (o, t, n, spread, lo, hi, v, rev) => { for (let i = 0; i < n; i++) { const tt = t + Math.random() * spread, d = rnd(0.006, 0.03); nz({ t: tt, type: 'bandpass', q: rnd(2, 5), fp: [[0, rnd(lo, hi)]], g: [[0, 0], [0.001, v * rnd(0.4, 1)], [d, 0]], v: o.v, pan: o.pan + spot(0.15), rev: rev || 0 }); } };
  // air moved: a band of noise sweeping f0 -> f1 -> f2
  const air = (o, t, d, f0, f1, f2, v, q, rev, pp) => nz({ t, type: 'bandpass', q: q || 1.2, fp: [[0, f0], [d * 0.45, f1], [d, f2]], g: [[0, 0], [d * 0.45, v], [d, 0]], v: o.v, pan: o.pan, pp, rev: rev || 0.15 });
  // lightning: an electric arc is noise chopped into hundreds of tiny clipped bursts, over a hiss and the air cracking
  function zap(o, t, d, v) { for (let k = 0; k < d; k += rnd(0.004, 0.014)) nz({ t: t + k, type: 'bandpass', q: rnd(0.6, 1.4), ws: 6, fp: [[0, rnd(1200, 5500)]], g: [[0, 0], [0.0005, v * rnd(0.5, 1.3)], [rnd(0.002, 0.008), 0]], v: o.v, pan: o.pan + spot(0.12), rev: 0.2 });
    nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3000]], g: [[0, 0], [0.002, v * 0.8], [d, 0]], v: o.v, pan: o.pan, am: [rnd(40, 70), 0.8] }); nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 900]], g: [[0, 0], [0.002, v * 0.7], [d * 0.6, 0]], v: o.v, pan: o.pan }); grit(o, t, 10, d, 2500, 8000, v * 0.6); }
  // fire: a roaring body (clipped low noise with flutter) and crackles; d seconds, held at v
  function roar(o, t, d, v, lo, rev) { nz({ t, type: 'lowpass', q: 0.9, ws: 2.5, fp: [[0, lo || 700], [0.12, (lo || 700) * 2.2], [d, (lo || 700) * 0.7]], g: [[0, 0], [0.1, v], [d * 0.8, v * 0.8], [d, 0]], v: o.v, pan: o.pan, rev: rev == null ? 0.3 : rev, am: [rnd(7, 11), 0.35] });
    nz({ t, type: 'bandpass', q: 0.7, fp: [[0, 1400], [d, 900]], g: [[0, 0], [0.15, v * 0.35], [d, 0]], v: o.v, pan: o.pan, am: [rnd(13, 17), 0.5] }); grit(o, t, Math.round(d * 26), d, 1800, 6000, v * 0.45); }
  // No clean oscillator tones, sweeps or tuned runs here (they read as arcade bleeps): pitch only ever comes from noise rung through a
  // narrow band (a pipe, a glass rim, a taut wire), from struck-metal partials, or from a plucked string.
  // resonance: noise through a narrow band, the gain made up for how little of the noise gets through; f -> f1 over d
  const res = (o, t, f, d, v, q, rev, f1) => { q = q || 30; nz({ t, type: 'bandpass', q, fp: [[0, f], [d, f1 || f]], g: [[0, 0], [Math.min(0.02, d * 0.1), v * Math.min(60, Math.sqrt(q * 9000 / f))], [d, 0]], v: o.v, pan: o.pan, rev: rev == null ? 0.4 : rev }); };
  // glints of light / ice dust: a scatter of very short glass-rim resonances at random heights (never a tune)
  const twinkle = (o, t, ms, step, v, rev) => ms.forEach((m, i) => res(o, t + i * step * rnd(0.5, 1.5), rnd(2800, 7500), rnd(0.08, 0.25), v * 0.9, 60, rev == null ? 0.8 : rev));
  // a held resonance (magic shields, buffs): air singing in a few narrow bands at unrelated heights, slowly breathing
  const hum = (o, t, fs, d, v, rev) => fs.forEach(f => nz({ t, type: 'bandpass', q: 24, fp: [[0, f], [d, f * 0.985]], g: [[0, 0], [d * 0.25, v * 1.8 * Math.sqrt(24 * 9000 / f)], [d * 0.6, v * 1.26 * Math.sqrt(24 * 9000 / f)], [d, 0]], v: o.v, pan: o.pan, rev: rev == null ? 0.7 : rev, am: [rnd(2.5, 5), 0.3] }));
  // arrow / blade whistle: air through a narrow gap, a thin band of noise sliding f0 -> f1
  const whistle = (o, t, d, f0, f1, v, pan, rev) => nz({ t, type: 'bandpass', q: 9, fp: [[0, f0], [d, f1]], g: [[0, 0], [d * 0.15, v], [d, 0]], v: o.v, pan: pan == null ? o.pan : pan, rev: rev == null ? 0.25 : rev });
  // a bowstring let go: a real plucked string (Karplus-Strong, as the lute) through a dark filter, and the knock of the limbs
  const pluckS = (f, t, v, pan) => { const m = Math.round(69 + 12 * Math.log2(f / 440)), K = ksBuf(m, 'l'), s = A.createBufferSource(); s.buffer = K.buf; s.playbackRate.value = K.rate * f / mtof(m);
    const lp = A.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1900; const e = A.createGain(); e.gain.setValueAtTime(v, t); e.gain.exponentialRampToValueAtTime(0.0001, t + 0.42); s.connect(lp); lp.connect(e); e.connect(chain(SFX, pan, 0.2)); s.start(t); s.stop(t + 0.45); };
  const twang = (o, t, f, v) => { os({ t, w: 'triangle', lp: 1100, fp: [[0, f * 2], [0.34, f * 1.6]], g: [[0, 0], [0.002, v * 0.7], [0.34, 0]], v: o.v, pan: o.pan }); os({ t, w: 'sawtooth', lp: 600, fp: [[0, f], [0.24, f * 0.94]], g: [[0, 0], [0.002, v * 0.5], [0.24, 0]], v: o.v, pan: o.pan });   // the bowstring as it was (the user preferred it to the plucked string)
    nz({ t, type: 'highpass', q: 0.6, fp: [[0, 2600]], g: [[0, 0], [0.001, v * 0.6], [0.03, 0]], v: o.v, pan: o.pan }); sub(o, t, 150, 70, 0.07, v * 0.6); };
  // debris falling back: pebbles bouncing
  const clinks = (o, t, n, spread, v) => { for (let i = 0; i < n; i++) { const tt = t + (i + Math.random() * 0.7) / n * spread, f = rnd(1300, 2900); ring({ v: o.v, pan: o.pan + spot(0.15) }, tt, f, rnd(0.035, 0.08), v * rnd(0.45, 1), [[1, 1, 1], [1.59, 0.6, 0.7], [2.83, 0.4, 0.5], [4.3, 0.2, 0.3]], 0.12); nz({ t: tt, type: 'highpass', q: 0.7, fp: [[0, 4200]], g: [[0, 0], [0.001, v * 0.7], [0.014, 0]], v: o.v, pan: o.pan }); } };   // links of a chain knocking together
  const debris = (o, t, n, spread, v) => { for (let i = 0; i < n; i++) { const tt = t + Math.pow(Math.random(), 0.7) * spread, f = rnd(700, 2600); nz({ t: tt, type: 'bandpass', q: 3, fp: [[0, f]], g: [[0, 0], [0.002, v * rnd(0.3, 1)], [rnd(0.02, 0.06), 0]], v: o.v, pan: o.pan + spot(0.3) }); if (Math.random() < 0.4) os({ t: tt, fp: [[0, rnd(140, 260)], [0.05, 90]], g: [[0, 0], [0.002, v * 0.5], [0.06, 0]], v: o.v, pan: o.pan }); } };

  Object.assign(FX, {
    // ---- knight ----
    // 강타: the blade comes down; a crushing thud, bone-deep crunch, the edge ringing off and grit kicked up
    bash(o) { const t = now(); sub(o, t, 130, 34, 0.38, 1.15); sub(o, t, 70, 30, 0.5, 0.6);
      nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 3000], [0.22, 280]], g: [[0, 0], [0.002, 0.85], [0.26, 0]], v: o.v, pan: o.pan });
      nz({ t, type: 'bandpass', q: 1.4, fp: [[0, 1500], [0.08, 600]], g: [[0, 0], [0.001, 0.7], [0.1, 0]], v: o.v, pan: o.pan });
      nz({ t, type: 'highpass', q: 0.7, fp: [[0, 4500]], g: [[0, 0], [0.001, 0.6], [0.03, 0]], v: o.v, pan: o.pan });
      ring(o, t + 0.005, rnd(1050, 1250), 0.8, 0.07, [[1, 1, 1], [2.32, 0.6, 0.7], [3.9, 0.35, 0.45], [6.1, 0.2, 0.3]], 0.6); debris(o, t + 0.04, 7, 0.35, 0.18);
      nz({ t: t + 0.03, type: 'highpass', q: 0.6, fp: [[0, 2600]], g: [[0, 0], [0.01, 0.12], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.7 }); },
    // 방패 밀치기: oak-and-iron boss slamming into a body: a hollow wooden boom, the iron rim's clang, a grunt of air
    shove(o) { const t = now(); sub(o, t, 160, 50, 0.3, 1.0); nz({ t, type: 'lowpass', q: 5, fp: [[0, 240], [0.15, 150]], g: [[0, 0], [0.002, 1.6], [0.22, 0]], v: o.v, pan: o.pan, rev: 0.3 });
      nz({ t, type: 'bandpass', q: 2.2, fp: [[0, 950], [0.12, 420]], g: [[0, 0], [0.002, 0.75], [0.16, 0]], v: o.v, pan: o.pan });
      ring(o, t + 0.004, 640, 0.7, 0.08, [[1, 1, 1], [2.13, 0.6, 0.6], [3.31, 0.4, 0.4], [4.9, 0.2, 0.25]], 0.5);
      nz({ t, type: 'lowpass', q: 0.6, fp: [[0, 600]], g: [[0, 0], [0.004, 0.5], [0.12, 0]], v: o.v, pan: o.pan }); air(o, t - 0.02, 0.18, 400, 1200, 500, 0.3); },
    // 휠윈드: a heavy blade hauled round the body. Each turn = the weight of the swing (low body of air), the air torn open in front of the edge
    // (a wide band that opens and closes as the blade passes the ear, circling left-right), the edge itself hissing, cloth and mail dragged after it,
    // and the boot planting at the end. All of it noise: no oscillator runs.
    spin(o) { const t = now(); for (let i = 0; i < 2; i++) { const tt = t + i * 0.2, s = i ? -1 : 1, d = 0.3, up = i ? 1.12 : 1;
        nz({ t: tt, type: 'lowpass', q: 1.1, ws: 2.5, fp: [[0, 160], [d * 0.5, 620 * up], [d, 180]], g: [[0, 0], [d * 0.45, 0.95], [d, 0]], v: o.v, pan: o.pan, pp: [[0, -0.5 * s], [d, 0.5 * s]], rev: 0.15 });
        nz({ t: tt + 0.01, type: 'bandpass', q: 0.9, fp: [[0, 380], [d * 0.5, 2400 * up], [d, 520]], g: [[0, 0], [d * 0.5, 0.8], [d, 0]], v: o.v, pan: o.pan, pp: [[0, -0.85 * s], [d * 0.5, 0], [d, 0.85 * s]], rev: 0.22, am: [rnd(31, 39), 0.35] });
        nz({ t: tt + 0.04, type: 'bandpass', q: 2.2, fp: [[0, 1500], [d * 0.45, 4600 * up], [d * 0.85, 1900]], g: [[0, 0], [d * 0.4, 0.42], [d * 0.85, 0]], v: o.v, pan: o.pan, pp: [[0, -0.7 * s], [d * 0.85, 0.7 * s]], rev: 0.3 });
        nz({ t: tt + 0.07, type: 'highpass', q: 0.9, fp: [[0, 6500], [0.16, 4200]], g: [[0, 0], [0.05, 0.2], [0.17, 0]], v: o.v, pan: o.pan, pp: [[0, -0.6 * s], [0.17, 0.6 * s]] });
        res(o, tt + 0.09, rnd(3900, 4300) * up, 0.16, 0.016, 34, 0.5, rnd(5200, 5600) * up); res(o, tt + 0.1, rnd(6400, 7000), 0.12, 0.009, 40, 0.5);
        grit(o, tt + 0.05, 7, 0.2, 900, 2600, 0.1, 0.1); }
      nz({ t: t + 0.44, type: 'lowpass', q: 2.5, ws: 2, fp: [[0, 190], [0.12, 80]], g: [[0, 0], [0.003, 0.9], [0.14, 0]], v: o.v, pan: o.pan });
      nz({ t: t + 0.44, type: 'bandpass', q: 1.2, fp: [[0, 900], [0.06, 400]], g: [[0, 0], [0.002, 0.3], [0.07, 0]], v: o.v, pan: o.pan }); grit(o, t + 0.45, 5, 0.12, 1200, 3200, 0.12);
      nz({ t: t + 0.1, type: 'bandpass', q: 0.7, fp: [[0, 700], [0.6, 300]], g: [[0, 0], [0.25, 0.1], [0.75, 0]], v: o.v, pan: o.pan, rev: 0.8 }); },
    // 방패 막기: a blow turned aside on the shield's iron face. A hard bright crack, the plate clanging (noise rung through many narrow bands at
    // unrelated heights, the high ones dying first), the weapon glancing off up the face a moment later with a second, thinner clank, a short dull
    // push in the arm behind it. No board knock: it must read as steel thrown off steel.
    block(o) { if (sample(['b1', 'b2', 'b3'], { v: 1.0 * o.v, pan: o.pan })) return; o = { v: o.v * 1.8, pan: o.pan }; const t = now(), k = rnd(0.93, 1.08), t2 = t + rnd(0.034, 0.046);
      nz({ t, type: 'highpass', q: 0.7, ws: 5, fp: [[0, 3200]], g: [[0, 0], [0.0006, 1.1], [0.012, 0]], v: o.v, pan: o.pan });
      nz({ t, type: 'bandpass', q: 1.2, ws: 4, fp: [[0, 3400 * k], [0.04, 1500]], g: [[0, 0], [0.0008, 1.0], [0.05, 0]], v: o.v, pan: o.pan });
      for (const [f, d, v, q] of [[640, 0.3, 0.2, 30], [1090, 0.5, 0.34, 55], [1730, 0.62, 0.36, 70], [2410, 0.5, 0.3, 75], [3260, 0.4, 0.24, 80], [4480, 0.3, 0.18, 80], [5930, 0.2, 0.12, 80], [7700, 0.13, 0.08, 70]]) res(o, t + 0.001, f * k, d, v, q, 0.5, f * k * 0.996);
      nz({ t: t + 0.006, type: 'bandpass', q: 4.5, fp: [[0, 2300], [0.07, 8200]], g: [[0, 0], [0.012, 0.5], [0.085, 0]], v: o.v, pan: o.pan, pp: [[0, 0], [0.09, rnd(-0.8, 0.8)]], rev: 0.3 });
      nz({ t: t2, type: 'highpass', q: 0.7, ws: 4, fp: [[0, 4500]], g: [[0, 0], [0.0006, 0.6], [0.008, 0]], v: o.v, pan: o.pan });
      for (const [f, d, v, q] of [[2050, 0.34, 0.2, 75], [3580, 0.3, 0.17, 80], [5210, 0.2, 0.12, 80], [6900, 0.14, 0.08, 75]]) res(o, t2, f * k * 1.03, d, v, q, 0.55, f * k * 1.03 * 0.997);
      nz({ t, type: 'lowpass', q: 1.2, ws: 2.5, fp: [[0, 210], [0.08, 80]], g: [[0, 0], [0.003, 0.7], [0.1, 0]], v: o.v, pan: o.pan });
      grit(o, t + 0.008, 5, 0.07, 3200, 7800, 0.18, 0.12);
      nz({ t: t + 0.03, type: 'bandpass', q: 0.9, fp: [[0, 2600], [0.35, 1300]], g: [[0, 0], [0.02, 0.07], [0.45, 0]], v: o.v, pan: o.pan, rev: 0.9 }); },
    // 전투의 함성: a roared war cry over a drum hit, the horn answering behind it
    warcry(o) { const t = now(); sub(o, t, 90, 40, 0.5, 0.9); nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 700], [0.3, 150]], g: [[0, 0], [0.004, 0.45], [0.35, 0]], v: o.v, pan: o.pan, rev: 0.4 });
      for (const k of [0.18, 0.3, 0.42]) { sub(o, t + k, 85, 38, 0.3, 0.7); nz({ t: t + k, type: 'lowpass', q: 0.7, fp: [[0, 600], [0.2, 160]], g: [[0, 0], [0.004, 0.35], [0.25, 0]], v: o.v, pan: o.pan, rev: 0.4 }); }
      ring(o, t + 0.02, 420, 1.4, 0.06, [[1, 1, 1], [2.02, 0.6, 0.7], [3.4, 0.35, 0.5], [5.1, 0.2, 0.3]], 0.7); FX.horn(o); },
    // 도발: a short barked 'ha!' and the blade beaten twice on the shield
    taunt(o) { const t = now(); air(o, t, 0.2, 400, 1600, 600, 0.4, 1.2, 0.1);
      for (const k of [0.12, 0.32, 0.5]) { sub(o, t + k, 180, 70, 0.14, 0.6); ring(o, t + k, rnd(820, 900), 0.6, 0.09, [[1, 1, 1], [2.13, 0.6, 0.6], [3.31, 0.4, 0.4], [5.2, 0.2, 0.3]], 0.55); nz({ t: t + k, type: 'bandpass', q: 2, fp: [[0, 2200], [0.06, 900]], g: [[0, 0], [0.001, 0.4], [0.07, 0]], v: o.v, pan: o.pan }); } },
    // 철벽: plate clamping shut, two heavy clanks, then the shield's low protective hum
    wall(o) { const t = now(); for (const [k, f] of [[0, 310], [0.13, 260]]) { sub(o, t + k, 120, 45, 0.22, 0.8); ring(o, t + k, f, 0.9, 0.09, [[1, 1, 1], [2.02, 0.7, 0.7], [3.4, 0.4, 0.5], [5.1, 0.25, 0.3]], 0.5); nz({ t: t + k, type: 'bandpass', q: 1.5, fp: [[0, 1600], [0.1, 600]], g: [[0, 0], [0.001, 0.5], [0.12, 0]], v: o.v, pan: o.pan }); }
      hum(o, t + 0.2, [96, 151, 233], 1.4, 0.05, 0.6); nz({ t: t + 0.2, type: 'highpass', q: 0.8, fp: [[0, 3500], [1.2, 6000]], g: [[0, 0], [0.3, 0.06], [1.3, 0]], v: o.v, pan: o.pan, rev: 0.7 }); },
    // 불굴의 의지: two heartbeats, then a dark chord rising behind a bright struck bell
    will(o) { const t = now(); for (const k of [0, 0.24, 0.62, 0.86]) sub(o, t + k, k % 0.62 ? 60 : 72, 32, 0.16, k % 0.62 ? 0.6 : 0.9);
      hum(o, t + 0.5, [68, 107, 171], 1.8, 0.045, 0.8); ring(o, t + 0.95, 233, 2.0, 0.05, [[1, 1, 1], [2.32, 0.6, 0.7], [3.9, 0.35, 0.5], [6.1, 0.2, 0.3]], 0.9);
      nz({ t: t + 0.5, type: 'bandpass', q: 0.8, fp: [[0, 300], [1.0, 2400]], g: [[0, 0], [0.9, 0.12], [1.1, 0]], v: o.v, pan: o.pan, rev: 0.6 }); },
    // 돌진 (start): a stamp, gravel spat back and the rush of the run with mail rattling
    rush(o, d) { const t = now(); d = Math.max(0.25, d || 0.4); sub(o, t, 95, 34, 0.2, 0.9); grit(o, t, 12, 0.12, 900, 3500, 0.25); nz({ t, type: 'lowpass', q: 0.6, fp: [[0, 1600], [0.15, 300]], g: [[0, 0], [0.004, 0.4], [0.18, 0]], v: o.v, pan: o.pan });
      air(o, t + 0.02, d + 0.1, 300, 1700, 900, 0.7, 0.9, 0.15); for (let i = 0; i < 8; i++) ring(o, t + 0.05 + i * d / 8 + rnd(0, 0.02), rnd(4200, 6500), 0.05, 0.02, [[1, 1, 1], [2.4, 0.5, 0.6]], 0.1); },
    // 체인 바인드: recordings of real chain (ch1-ch4, tools/fx/chain.py). Nothing here has a pitch; until they are loaded only the blow is heard
    // 만티푸스: the same recordings, a third slower and heavier. raise: the hook is swung up · throw · bite: it takes hold · stick: it digs into the floor · axe: lifted · slam: it comes down
    mraise(o) { sample('ch3', { v: 0.55 * o.v, rate: 0.6, pan: o.pan, rev: 0.25, lp: 2600 }); }, mthrow(o) { const t = now(); air(o, t, 0.35, 180, 800, 300, 0.6, 0.8, 0.2); sample('ch1', { v: 0.95 * o.v, rate: 0.64, pan: o.pan, rev: 0.2 }); },
    mbite(o) { const t = now(); sub(o, t, 105, 34, 0.35, 0.9); sample('ch2', { v: 1.05 * o.v, rate: 0.66, pan: o.pan, rev: 0.25 }); sample('ch3', { v: 0.8 * o.v, rate: 0.68, pan: o.pan, rev: 0.15 }); },
    mstick(o) { const t = now(); sub(o, t, 90, 30, 0.4, 0.8); grit(o, t, 16, 0.3, 700, 3200, 0.3); sample('ch4', { v: 0.95 * o.v, rate: 0.64, pan: o.pan, rev: 0.3 }); },
    maxe(o) { const t = now(); air(o, t + 0.05, 0.7, 120, 420, 260, 0.5, 0.8, 0.3); sample('ch4', { v: 0.35 * o.v, rate: 0.55, pan: o.pan, rev: 0.3, lp: 1800 }); },
    mslam(o) { const t = now(); sub(o, t, 120, 25, 0.8, 1.35); sub(o, t, 56, 24, 1.1, 0.8); nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 3000], [0.4, 180]], g: [[0, 0], [0.002, 1.0], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.45 }); grit(o, t + 0.03, 34, 0.7, 500, 3000, 0.4); sample('ch2', { v: 0.7 * o.v, rate: 0.5, pan: o.pan, rev: 0.4 }); },
    chainthrow(o) { const t = now(); o = { ...o, v: o.v * 1.585 }; air(o, t, 0.3, 300, 1100, 500, 0.3, 0.8, 0.1); sample('ch1', { v: 0.65 * o.v, pan: o.pan, rev: 0.08 }); },
    chainhit(o) { if (!sample('ch2', { v: 0.82 * o.v, pan: o.pan, rev: 0.14 })) nz({ t: now(), type: 'lowpass', q: 0.6, fp: [[0, 900], [0.1, 160]], g: [[0, 0], [0.002, 0.8], [0.14, 0]], v: o.v, pan: o.pan }); },
    chainpull(o) { sample('ch3', { v: 0.7 * o.v, pan: o.pan, rev: 0.1 }); },
    chainbind(o) { sample('ch4', { v: 0.78 * o.v, pan: o.pan, rev: 0.16 }); },
    // 돌진 (impact): a full-weight collision: a deep crash, crunch, armour clang and the dust settling
    crash(o) { const t = now(); sub(o, t, 110, 26, 0.6, 1.3); sub(o, t, 55, 25, 0.9, 0.7);
      nz({ t, type: 'lowpass', q: 0.8, ws: 4, fp: [[0, 3200], [0.5, 150]], g: [[0, 0], [0.002, 1.0], [0.55, 0]], v: o.v, pan: o.pan, rev: 0.3 });
      nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3800]], g: [[0, 0], [0.001, 0.7], [0.05, 0]], v: o.v, pan: o.pan });
      ring(o, t + 0.01, rnd(700, 800), 1.0, 0.09, [[1, 1, 1], [2.32, 0.6, 0.7], [3.9, 0.35, 0.45], [6.1, 0.2, 0.3]], 0.6); debris(o, t + 0.05, 14, 0.7, 0.2);
      nz({ t: t + 0.05, type: 'lowpass', q: 0.5, fp: [[0, 900], [1.2, 200]], g: [[0, 0], [0.1, 0.25], [1.3, 0]], v: o.v, pan: o.pan, rev: 0.5 }); },
    // 대지 가르기: the ground splitting along the swing: a rolling rumble, rock cracking away in sequence, stones raining
    cleave(o) { const t = now(); sub(o, t, 80, 28, 0.9, 1.1); nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 900], [0.9, 120]], g: [[0, 0], [0.02, 0.7], [1.0, 0]], v: o.v, pan: o.pan, rev: 0.4 });
      for (let i = 0; i < 6; i++) { const tt = t + i * 0.045 + rnd(0, 0.02); nz({ t: tt, type: 'bandpass', q: 1.6, ws: 3, fp: [[0, rnd(1400, 2600)], [0.08, 500]], g: [[0, 0], [0.001, 0.55 - i * 0.05], [0.1, 0]], v: o.v, pan: o.pan + (i - 2.5) * 0.06 }); }
      debris(o, t + 0.1, 18, 0.9, 0.22); },
    // ---- archer ----
    // 조준 사격: a fully drawn shot: the heavier string, then the arrow's whistle away
    aimshot(o) { const t = now() + 0.01; whistle(o, t + 0.02, 0.3, 3400, 1900, 0.3); air(o, t, 0.28, 2800, 4200, 2000, 0.28, 3, 0.1); },
    // 덫 설치: iron jaws spread on the spring, a catch clicks, chain links settle, soil patted down
    trapset(o) { const t = now(); nz({ t, type: 'bandpass', q: 12, fp: [[0, 900], [0.1, 1300]], g: [[0, 0], [0.01, 0.5], [0.11, 0]], v: o.v, pan: o.pan, am: [38, 0.7] });   // the spring creaking open
      for (const k of [0.1, 0.17]) nz({ t: t + k, type: 'highpass', q: 1, fp: [[0, 3500]], g: [[0, 0], [0.001, 0.4], [0.012, 0]], v: o.v, pan: o.pan });
      for (let i = 0; i < 7; i++) ring(o, t + 0.2 + i * rnd(0.025, 0.05), rnd(3000, 5200), 0.08, 0.03, [[1, 1, 1], [2.4, 0.6, 0.6], [4.1, 0.3, 0.4]], 0.15);
      nz({ t: t + 0.42, type: 'lowpass', q: 0.6, fp: [[0, 500]], g: [[0, 0], [0.005, 0.3], [0.08, 0]], v: o.v, pan: o.pan }); },
    // 덫 발동: the jaws slam shut, the chain snaps taut
    snap(o) { const t = now(); nz({ t, type: 'bandpass', q: 2.5, ws: 4, fp: [[0, 2600], [0.05, 1200]], g: [[0, 0], [0.001, 0.9], [0.06, 0]], v: o.v, pan: o.pan }); sub(o, t, 200, 70, 0.12, 0.7);
      ring(o, t, 1800, 0.35, 0.06, [[1, 1, 1], [2.6, 0.6, 0.6], [4.4, 0.3, 0.4]], 0.3); for (let i = 0; i < 6; i++) ring(o, t + 0.05 + i * 0.03, rnd(3200, 5000), 0.07, 0.03, [[1, 1, 1], [2.4, 0.6, 0.6]], 0.15); },
    // 매의 눈: a hawk's scream far overhead, then the wind it rides
    hawk(o) { const t = now(); for (let i = 0; i < 4; i++) { const k = i * 0.16; nz({ t: t + k, type: 'bandpass', q: 0.9, fp: [[0, 500], [0.06, 1500], [0.12, 700]], g: [[0, 0], [0.04, 0.35 - i * 0.05], [0.13, 0]], v: o.v, pan: o.pan, rev: 0.2 }); sub(o, t + k, 90, 50, 0.08, 0.25); }
      air(o, t + 0.3, 1.1, 300, 1100, 500, 0.25, 0.8, 0.5); },
    // 뒤로 구르기: cloth and leather tumbling, a shoulder meeting the ground, boots catching
    roll(o) { const t = now(); air(o, t, 0.32, 900, 2600, 1200, 0.35, 0.8, 0.05); for (let i = 0; i < 3; i++) nz({ t: t + 0.06 + i * 0.09, type: 'bandpass', q: 0.9, fp: [[0, rnd(1500, 2600)], [0.06, 900]], g: [[0, 0], [0.01, 0.22], [0.07, 0]], v: o.v, pan: o.pan });
      sub(o, t + 0.16, 110, 50, 0.12, 0.45); nz({ t: t + 0.33, type: 'lowpass', q: 0.6, fp: [[0, 1300], [0.1, 400]], g: [[0, 0], [0.004, 0.3], [0.12, 0]], v: o.v, pan: o.pan }); grit(o, t + 0.33, 6, 0.1, 1200, 3000, 0.15); },
    // 서리 덫 (thrown): frost crystallising out of the air as the trap leaves the hand
    frostset(o) { const t = now(); air(o, t, 0.25, 1500, 3800, 2200, 0.3, 2, 0.3); shards(o, t + 0.05, 12, 0.35, 2600, 6800, 0.035, 0.6);
      nz({ t, type: 'highpass', q: 0.8, fp: [[0, 6000], [0.5, 3500]], g: [[0, 0], [0.05, 0.12], [0.55, 0]], v: o.v, pan: o.pan, rev: 0.6 }); },
    // 서리 덫 (burst) / 얼음 폭발: ice detonating: a cracking crunch, a burst of shattering crystal, a cold wind exhaled after
    iceboom(o, big) { const t = now(), k = big ? 1 : 0.7; sub(o, t, 120, 40, 0.3, 0.9 * k); nz({ t, type: 'highpass', q: 0.8, ws: 3, fp: [[0, 2500], [0.2, 1200]], g: [[0, 0], [0.001, 0.8 * k], [0.22, 0]], v: o.v, pan: o.pan });
      grit(o, t, 16, 0.12, 2500, 7000, 0.5 * k); shards(o, t + 0.01, big ? 28 : 16, 0.55, 1900, 7400, 0.05 * k, 0.6);
      nz({ t: t + 0.08, type: 'bandpass', q: 1.2, fp: [[0, 1800], [1.1, 500]], g: [[0, 0], [0.15, 0.18 * k], [1.2, 0]], v: o.v, pan: o.pan, rev: 0.6 }); },
    // 화살비: arrows loosed high, their whistle coming back down over the target, then a patter of shafts striking for 3 s
    volleyup(o) { const t = now(); for (let i = 0; i < 4; i++) whistle(o, t + 0.03 + i * 0.03, 0.42, rnd(1800, 2300), rnd(3000, 3600), 0.16, o.pan + rnd(-0.2, 0.2), 0.4); air(o, t, 0.4, 1500, 3500, 4500, 0.25, 2, 0.3); },
    rain(o) { if (sample('r1', { v: 0.9 * o.v, pan: o.pan })) return; const t = now(); for (let i = 0; i < 6; i++) whistle(o, t + i * 0.04, 0.33, rnd(3600, 4200), rnd(1300, 1700), 0.2, o.pan + rnd(-0.2, 0.2), 0.3);
      air(o, t, 0.34, 4500, 2500, 1500, 0.35, 1.5, 0.3);
      for (let i = 0; i < 34; i++) { const tt = t + 0.2 + i * 0.088 + rnd(-0.03, 0.03), d = rnd(0.11, 0.17), p = o.pan + rnd(-0.4, 0.4);   // 슉 슉 슉: each arrow tearing down through the air, a short airy sweep falling in pitch (noise only, no tone)
        nz({ t: tt, type: 'bandpass', q: rnd(2.2, 3.2), fp: [[0, rnd(5200, 6400)], [d, rnd(1500, 2100)]], g: [[0, 0], [d * 0.7, rnd(0.1, 0.17)], [d, 0]], v: o.v, pan: p, rev: 0.12 }); }
      for (let i = 0; i < 46; i++) { const tt = t + 0.28 + Math.random() * 3.0, p = o.pan + rnd(-0.35, 0.35); nz({ t: tt, type: 'bandpass', q: 2, fp: [[0, rnd(900, 1800)], [0.03, 400]], g: [[0, 0], [0.001, rnd(0.1, 0.3)], [0.04, 0]], v: o.v, pan: p });
        if (Math.random() < 0.5) os({ t: tt, fp: [[0, rnd(150, 230)], [0.05, 80]], g: [[0, 0], [0.002, 0.18], [0.07, 0]], v: o.v, pan: p });
        if (Math.random() < 0.35) nz({ t: tt + 0.004, type: 'bandpass', q: 16, fp: [[0, rnd(150, 210)]], g: [[0, 0], [0.003, 0.9], [0.14, 0]], v: o.v, pan: p }); } },   // the shaft quivering in the ground
    // 관통 사격: fifteen strings let go at once (a ragged chorus of twangs) and a sheet of arrows tearing the air in a fan
    pierce(o) { const t = now(); air(o, t + 0.02, 0.45, 1400, 4200, 2600, 0.6, 1.1, 0.2, [[0, -0.5], [0.45, 0.5]]); for (let i = 0; i < 4; i++) whistle(o, t + 0.03 + i * 0.02, 0.42, rnd(3000, 3800), rnd(1600, 2200), 0.16, o.pan + (i - 1.5) * 0.25, 0.25); },
    // 사냥꾼의 표식: a low omen bell and a breath drawn in
    mark(o) { const t = now(); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 1800], [0.4, 4200]], g: [[0, 0], [0.38, 0.14], [0.42, 0]], v: o.v, pan: o.pan, rev: 0.5 });
      ring(o, t + 0.4, 196, 2.4, 0.08, [[1, 1, 1], [2.76, 0.45, 0.6], [5.4, 0.2, 0.35], [8.9, 0.1, 0.2]], 0.9); ring(o, t + 0.41, 1568, 0.9, 0.03, null, 0.8); },
    // 바람의 발걸음: a gust swirling round the archer, leaves skittering in it
    wind(o) { const t = now(); nz({ t, type: 'bandpass', q: 3, fp: [[0, 400], [0.4, 1500], [0.8, 700], [1.3, 1200], [1.6, 600]], g: [[0, 0], [0.3, 0.4], [1.2, 0.3], [1.7, 0]], v: o.v, pp: [[0, -0.6], [0.5, 0.6], [1.0, -0.4], [1.6, 0.3]], pan: o.pan, rev: 0.4 });
      nz({ t: t + 0.1, type: 'bandpass', q: 2, fp: [[0, 2600], [0.7, 4800], [1.4, 2200]], g: [[0, 0], [0.4, 0.12], [1.4, 0]], v: o.v, pp: [[0, 0.5], [0.7, -0.5], [1.4, 0.4]], pan: o.pan, rev: 0.4 }); grit(o, t + 0.2, 18, 1.2, 1800, 4500, 0.12); },
    // 사신의 화살 (aiming, 1.5 s): the bow creaking to full draw, a heartbeat speeding up, the air going still
    reaperaim(o) { const t = now(); nz({ t, type: 'bandpass', q: 9, fp: [[0, 520], [1.45, 820]], g: [[0, 0], [0.2, 0.18], [1.45, 0.3], [1.5, 0]], v: o.v, pan: o.pan, am: [9, 0.7] });
      nz({ t, type: 'lowpass', q: 2, ws: 2, fp: [[0, 70], [1.5, 110]], g: [[0, 0], [0.6, 0.3], [1.45, 0.5], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.3, am: [7, 0.4] }); for (const k of [0.1, 0.55, 0.9, 1.15, 1.33]) sub(o, t + k, 64, 32, 0.14, 0.55);
      nz({ t: t + 1.05, type: 'highpass', q: 0.7, fp: [[0, 1500], [0.42, 5000]], g: [[0, 0], [0.42, 0.18], [0.45, 0]], v: o.v, pan: o.pan, rev: 0.4 }); },
    // 사신의 화살 (release): a bowstring like a whip-crack and the arrow splitting the air
    reaperfire(o) { const t = now(); nz({ t, type: 'highpass', q: 0.8, fp: [[0, 3000]], g: [[0, 0], [0.001, 1.0], [0.04, 0]], v: o.v, pan: o.pan }); sub(o, t, 140, 50, 0.2, 0.8);
      air(o, t + 0.01, 0.3, 900, 3200, 1500, 0.7, 1.5, 0.3); whistle(o, t + 0.01, 0.28, 3400, 900, 0.35, null, 0.3); },
    reaperhit(o) { FX.crash(o); },
    // ---- mage ----
    // 화염구 (launch): a breath of flame igniting in the palm and thrown
    fireball(o) { const t = now(); nz({ t, type: 'lowpass', q: 1, ws: 2.5, fp: [[0, 300], [0.09, 3000], [0.4, 700]], g: [[0, 0], [0.06, 0.6], [0.42, 0]], v: o.v, pan: o.pan, rev: 0.25 });
      sub(o, t, 70, 160, 0.14, 0.3); air(o, t + 0.05, 0.35, 900, 1800, 600, 0.3, 1, 0.2); grit(o, t, 9, 0.35, 2000, 6000, 0.12); },
    // 마나 방패: a glassy bubble closing round the body and an arcane chord holding
    mshield(o) { const t = now(); air(o, t, 0.25, 300, 1600, 900, 0.35, 1.5, 0.4); hum(o, t + 0.05, [410, 655, 1030], 1.5, 0.02, 0.8);
      twinkle(o, t + 0.08, [0, 0, 0, 0], 0.06, 0.02); nz({ t, type: 'highpass', q: 0.8, fp: [[0, 4000], [1.2, 7000]], g: [[0, 0], [0.3, 0.07], [1.3, 0]], v: o.v, pan: o.pan, rev: 0.8 }); },
    // 냉기 화살 (cast) and its hit
    frostcast(o) { const t = now(); air(o, t, 0.3, 1800, 4200, 2500, 0.35, 2, 0.3); shards(o, t, 8, 0.3, 3000, 7000, 0.03, 0.5); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 5000]], g: [[0, 0], [0.05, 0.1], [0.4, 0]], v: o.v, pan: o.pan, rev: 0.5 }); },
    frosthit(o) { const t = now(); sub(o, t, 150, 60, 0.12, 0.5); nz({ t, type: 'highpass', q: 0.8, ws: 3, fp: [[0, 3000], [0.1, 1500]], g: [[0, 0], [0.001, 0.55], [0.12, 0]], v: o.v, pan: o.pan }); shards(o, t, 10, 0.25, 2200, 6800, 0.04, 0.5); },
    // 체인 라이트닝: the charge snapping off the fingers, then thunder rolling after; each hop is its own crack (zap)
    chain(o, n) { const t = now(); zap(o, t, 0.12, 0.35); nz({ t: t + 0.1, type: 'lowpass', q: 0.6, ws: 2, fp: [[0, 400], [1.4, 90]], g: [[0, 0], [0.08, 0.5], [0.5, 0.3], [1.6, 0]], v: o.v, pan: o.pan, rev: 0.7, am: [5, 0.4] }); sub(o, t + 0.1, 70, 30, 0.8, 0.6); },
    zap(o) { const t = now(); zap(o, t, rnd(0.09, 0.13), 0.6); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 2500]], g: [[0, 0], [0.002, 0.25], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.6 }); },
    // 점멸: the body pulled out of the air (a reverse swell), a bright pop where it lands
    blink(o) { const t = now(); nz({ t, type: 'highpass', q: 0.8, fp: [[0, 1200], [0.14, 6000]], g: [[0, 0], [0.13, 0.3], [0.15, 0]], v: o.v, pan: o.pan }); nz({ t, type: 'bandpass', q: 5, fp: [[0, 400], [0.14, 2600]], g: [[0, 0], [0.12, 0.35], [0.15, 0]], v: o.v, pan: o.pan });
      nz({ t: t + 0.15, type: 'lowpass', q: 0.8, fp: [[0, 3000], [0.1, 300]], g: [[0, 0], [0.002, 0.55], [0.12, 0]], v: o.v, pan: o.pan, rev: 0.4 }); air(o, t + 0.15, 0.3, 2600, 900, 300, 0.3, 1.2, 0.4); sub(o, t + 0.15, 120, 50, 0.1, 0.4); twinkle(o, t + 0.16, [0, 0, 0, 0], 0.03, 0.02, 0.9); },
    // 가속: wind wrapping the legs, a rising shimmer of quick bells and a sprinting whoosh away
    haste(o) { const t = now(); nz({ t, type: 'bandpass', q: 2.5, fp: [[0, 500], [0.5, 2400], [0.8, 1200]], g: [[0, 0], [0.35, 0.3], [0.85, 0]], v: o.v, pp: [[0, -0.5], [0.4, 0.5], [0.8, -0.2]], pan: o.pan, rev: 0.4 });
      nz({ t: t + 0.05, type: 'bandpass', q: 7, fp: [[0, 400], [0.45, 1600]], g: [[0, 0], [0.3, 0.22], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.5 }); grit(o, t + 0.1, 10, 0.5, 1500, 4000, 0.1); air(o, t + 0.45, 0.3, 700, 2600, 1800, 0.3, 1.2, 0.2); },
    // 서리 칼날: a howling ice vortex for its whole flight, blades swishing round on every cut, crystals tinkling in it
    tornado(o, d) { const t = now(); d = d || 2.3; const P = [[0, 500]]; for (let k = 0.15; k < d; k += 0.15) P.push([k, rnd(500, 1500)]); P.push([d, 400]);
      nz({ t, type: 'bandpass', q: 4, fp: P, g: [[0, 0], [0.2, 0.45], [d - 0.3, 0.4], [d, 0]], v: o.v, pan: o.pan, rev: 0.3, am: [6, 0.3] }); nz({ t, type: 'highpass', q: 0.8, fp: [[0, 3500], [d, 5500]], g: [[0, 0], [0.3, 0.12], [d, 0]], v: o.v, pan: o.pan, rev: 0.4 });
      nz({ t, type: 'lowpass', q: 0.6, fp: [[0, 260]], g: [[0, 0], [0.3, 0.3], [d, 0]], v: o.v, pan: o.pan }); for (let k = 0.1; k < d - 0.1; k += 0.4) air(o, t + k, 0.2, 1200, 4200, 1800, 0.25, 1.6, 0.15, [[0, -0.4], [0.2, 0.4]]); shards(o, t, Math.round(d * 10), d, 3000, 7500, 0.02, 0.6); },
    // 화염 폭풍 (launch): a larger fire throw
    // a sheet of paper takes fire in the hand: one soft breath, then it curls and ticks away
    paper(o) { const t = now(); nz({ t, type: 'bandpass', q: 0.8, ws: 2, fp: [[0, 420], [0.12, 1300], [1.1, 700]], g: [[0, 0], [0.1, 0.34], [0.35, 0.16], [1.15, 0]], v: o.v, pan: o.pan, rev: 0.12 }); grit(o, t + 0.08, 16, 1.0, 2200, 6800, 0.2); },
    firestorm(o) { FX.fireball(o); roar(o, now(), 0.6, 0.35, 500, 0.3); },
    // explosion (fire storm landing, mob fireballs; big = large): the blast, the fireball rolling and burning debris
    boom(o, big) { const t = now(), k = big ? 1 : 0.6; sub(o, t, 90, 28, big ? 0.7 : 0.4, 1.1 * k); nz({ t, type: 'lowpass', q: 0.8, ws: 3, fp: [[0, 3400], [big ? 0.8 : 0.45, 180]], g: [[0, 0], [0.003, 0.8 * k], [big ? 0.9 : 0.5, 0]], v: o.v, pan: o.pan, rev: 0.35 });
      nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3200]], g: [[0, 0], [0.001, 0.5 * k], [0.04, 0]], v: o.v, pan: o.pan }); roar(o, t + 0.03, big ? 0.9 : 0.5, 0.3 * k, 600, 0.35); if (big) debris(o, t + 0.1, 10, 0.6, 0.15); },
    // 불기둥: heat being drawn into the circle (0.45 s), the column erupting, and a 3 s roar of standing flame
    pilcharge(o) { const t = now(); nz({ t, type: 'bandpass', q: 1.5, fp: [[0, 200], [0.45, 1800]], g: [[0, 0], [0.43, 0.4], [0.46, 0]], v: o.v, pan: o.pan, rev: 0.3 }); nz({ t, type: 'lowpass', q: 3, ws: 2.5, fp: [[0, 70], [0.45, 260]], g: [[0, 0], [0.4, 0.45], [0.46, 0]], v: o.v, pan: o.pan });
      for (let i = 0; i < 12; i++) { const tt = t + 0.45 * Math.sqrt(i / 12); nz({ t: tt, type: 'bandpass', q: 3, fp: [[0, rnd(2000, 5000)]], g: [[0, 0], [0.001, 0.12], [0.02, 0]], v: o.v, pan: o.pan }); } },
    // 흑룡 드라엔: 불뿜기 (d초 동안 타오르는 불길) / 포효 (거친 숨이 터져 나오는 낮은 울부짖음 — 음이 아니라 잡음으로만 만든다)
    dbreath(o, d) { const t = now(); d = d || 0.9; air(o, t, 0.35, 300, 2600, 1500, 0.5, 0.9, 0.3); roar(o, t + 0.03, d + 0.2, 0.5, 560, 0.35); nz({ t, type: 'lowpass', q: 0.5, fp: [[0, 170]], g: [[0, 0], [0.2, 0.45], [d, 0.35], [d + 0.25, 0]], v: o.v, pan: o.pan, am: [3, 0.4] }); },
    droar(o) { const t = now(); nz({ t, type: 'bandpass', q: 2.2, ws: 4, fp: [[0, 230], [0.25, 430], [1.4, 160]], g: [[0, 0], [0.12, 0.9], [0.95, 0.7], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.5, am: [27, 0.55] });
      nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 150], [1.5, 85]], g: [[0, 0], [0.15, 0.75], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.4, am: [13, 0.4] }); },
    pillar(o, d) { const t = now(); d = d || 3; sub(o, t, 80, 30, 0.6, 1.2); nz({ t, type: 'lowpass', q: 0.8, ws: 3.5, fp: [[0, 4200], [0.5, 500]], g: [[0, 0], [0.004, 0.9], [0.55, 0]], v: o.v, pan: o.pan, rev: 0.35 });
      air(o, t, 0.6, 300, 2800, 1600, 0.5, 0.9, 0.3); roar(o, t + 0.05, d, 0.42, 520, 0.35); nz({ t: t + 0.1, type: 'lowpass', q: 0.5, fp: [[0, 160]], g: [[0, 0], [0.3, 0.4], [d - 0.4, 0.3], [d, 0]], v: o.v, pan: o.pan, am: [3, 0.4] }); },
    // 얼음 감옥: ice growing up fast all round (rising crystal cascade, groaning), then locking with a heavy crack
    prison(o) { const t = now(); for (let i = 0; i < 22; i++) { const u = i / 22; ring(o, t + u * 0.42 + rnd(0, 0.02), 1500 + u * 4500 + rnd(-300, 300), 0.25, 0.04, [[1, 1, 1], [2.41, 0.4, 0.6], [3.93, 0.2, 0.4]], 0.5); }
      nz({ t, type: 'bandpass', q: 6, fp: [[0, 300], [0.42, 700]], g: [[0, 0], [0.3, 0.2], [0.44, 0]], v: o.v, pan: o.pan, am: [23, 0.6] }); grit(o, t, 24, 0.44, 2500, 7000, 0.3);
      sub(o, t + 0.44, 110, 40, 0.3, 0.9); nz({ t: t + 0.44, type: 'highpass', q: 0.8, ws: 3, fp: [[0, 2200], [0.2, 1100]], g: [[0, 0], [0.001, 0.7], [0.22, 0]], v: o.v, pan: o.pan }); ring(o, t + 0.44, 900, 1.2, 0.05, null, 0.7);
      nz({ t: t + 0.5, type: 'bandpass', q: 1, fp: [[0, 1400], [1.2, 400]], g: [[0, 0], [0.1, 0.12], [1.3, 0]], v: o.v, pan: o.pan, rev: 0.7 }); },
    // 유성: a screaming descent for the full second (rising roar, falling pitch), then the earth-shaking strike
    meteorfall(o) { const t = now(); nz({ t, type: 'bandpass', q: 1.2, fp: [[0, 3500], [1.0, 500]], g: [[0, 0], [0.9, 0.55], [1.0, 0]], v: o.v, pan: o.pan, rev: 0.3, ws: 2 }); nz({ t, type: 'lowpass', q: 2.5, ws: 3, fp: [[0, 700], [1.0, 140]], g: [[0, 0], [0.9, 0.4], [1.0, 0]], v: o.v, pan: o.pan, rev: 0.3, am: [rnd(17, 23), 0.35] });
      nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 300], [1.0, 600]], g: [[0, 0], [0.95, 0.4], [1.0, 0]], v: o.v, pan: o.pan, am: [12, 0.3] }); grit(o, t + 0.3, 30, 0.7, 2000, 6000, 0.2); },
    // m_gale: one short, dry cut of air; the three of a cast are each a little higher
    gale(o, i) { const t = now(), k = 1 + (+i || 0) * 0.16 + rnd(-0.05, 0.05); nz({ t, type: 'bandpass', q: 2.2, fp: [[0, 700 * k], [0.06, 4300 * k], [0.2, 1100 * k]], g: [[0, 0], [0.03, 0.5], [0.075, 0.34], [0.22, 0]], v: o.v, pan: o.pan }); nz({ t: t + 0.03, type: 'highpass', q: 0.7, fp: [[0, 5200], [0.12, 3200]], g: [[0, 0], [0.008, 0.2], [0.12, 0]], v: o.v, pan: o.pan }); },
    // m_tempest: thunder far off as the cloud comes, and a stroke near by: a crack, then its own short roll. Never twice the same length or pitch
    thunder(o) { const t = now(), k = rnd(0.85, 1.15); nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 160 * k], [0.7, 240 * k], [2.6, 70]], g: [[0, 0], [0.35, 0.55], [0.8, 0.3], [1.3, 0.48], [2.8, 0]], v: o.v, pan: o.pan, rev: 0.5 }); sub(o, t + 0.3, 46 * k, 26, 1.8, 0.5); },
    // the wind of the storm: a low rush that swells three times in its five and a half seconds, and a thin whistle over it
    tgust(o) { const t = now(), k = rnd(0.92, 1.08); for (const [d, f, q, v] of [[0, 400, 0.9, 0.5], [0.2, 820, 3.6, 0.2]]) nz({ t: t + d, type: 'bandpass', q, fp: [[0, f * 0.6], [0.9, f * 1.5 * k], [1.7, f * 0.9], [2.7, f * 1.8 * k], [3.6, f], [4.4, f * 1.55], [5.4, f * 0.5]], g: [[0, 0], [0.9, v], [1.7, v * 0.5], [2.7, v * 0.95], [3.6, v * 0.5], [4.4, v * 0.8], [5.4, 0]], v: o.v, pan: o.pan }); },
    tstrike(o) { const t = now(), k = rnd(0.8, 1.25), L = rnd(0.5, 0.95); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 2600 * k], [0.05, 1200 * k]], g: [[0, 0], [0.001, 0.55], [0.02, 0.2], [0.035, 0.42], [0.09, 0]], v: o.v, pan: o.pan }); nz({ t: t + 0.012, type: 'lowpass', q: 0.8, fp: [[0, 2400 * k], [L, 130]], g: [[0, 0], [0.006, 0.6], [0.12, 0.26], [0.12 + L * 0.3, 0.32], [L, 0]], v: o.v, pan: o.pan, rev: 0.3 }); sub(o, t, 88 * k, 34, 0.35, 0.55); },
    meteorhit(o) { const t = now(); sub(o, t, 72, 22, 1.6, 1.4); sub(o, t, 40, 20, 2.0, 0.8); nz({ t, type: 'lowpass', q: 0.8, ws: 4, fp: [[0, 3800], [1.4, 120]], g: [[0, 0], [0.003, 1.0], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.4 });
      nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3500]], g: [[0, 0], [0.001, 0.8], [0.06, 0]], v: o.v, pan: o.pan }); roar(o, t + 0.05, 1.6, 0.35, 500, 0.5); debris(o, t + 0.2, 34, 1.8, 0.22);
      nz({ t: t + 0.1, type: 'lowpass', q: 0.5, fp: [[0, 200], [2.5, 60]], g: [[0, 0], [0.3, 0.45], [2.6, 0]], v: o.v, pan: o.pan, rev: 0.6 }); },
    // 마력 집중: a rising arpeggio and a low resonance gathering
    focus(o) { const t = now(); twinkle(o, t, [0, 0, 0, 0, 0, 0], 0.07, 0.03, 0.8); hum(o, t + 0.1, [120, 187, 301], 1.6, 0.03, 0.8); nz({ t, type: 'bandpass', q: 1, fp: [[0, 300], [0.8, 2400]], g: [[0, 0], [0.7, 0.14], [0.9, 0]], v: o.v, pan: o.pan, rev: 0.7 }); },
    // 시간 정지: a reversed bell drawing in, the clock's ticks stretching apart, the world's sound sinking into a held drone
    stop(o) { const t = now(); nz({ t, type: 'bandpass', q: 1.5, fp: [[0, 800], [0.35, 3000]], g: [[0, 0], [0.33, 0.25], [0.36, 0]], v: o.v, pan: o.pan }); ring(o, t + 0.36, 392, 3.5, 0.07, [[1, 1, 1], [1.48, 0.5, 0.8], [2.31, 0.3, 0.6], [3.62, 0.2, 0.4]], 1);
      let k = 0.36; for (let i = 0; i < 8; i++, k += 0.1 + i * 0.06) { nz({ t: t + k, type: 'bandpass', q: 4, fp: [[0, 2600 - i * 150]], g: [[0, 0], [0.001, 0.25], [0.025, 0]], v: o.v, pan: o.pan, rev: 0.5 }); ring(o, t + k, 3200 - i * 200, 0.08, 0.02, [[1, 1, 1], [2.4, 0.5, 0.6]], 0.5); }
      nz({ t: t + 0.36, type: 'bandpass', q: 6, fp: [[0, 1400], [1.4, 80]], g: [[0, 0], [0.05, 0.3], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.6 }); hum(o, t + 0.5, [90, 141, 212], 2.8, 0.03, 0.9); },
    resume(o) { const t = now(); nz({ t, type: 'bandpass', q: 6, fp: [[0, 80], [0.5, 1400]], g: [[0, 0], [0.45, 0.1], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.5 }); nz({ t, type: 'bandpass', q: 1.5, fp: [[0, 400], [0.5, 3000]], g: [[0, 0], [0.48, 0.2], [0.5, 0]], v: o.v, pan: o.pan });
      sub(o, t + 0.5, 110, 45, 0.25, 0.25); air(o, t + 0.5, 0.6, 2600, 900, 300, 0.3, 1, 0.6); },
  });
  // ---- the druid of the staff (self-made, no recordings) ----
  Object.assign(FX, {
    thorn(o) { const t = now(); nz({ t, type: 'bandpass', q: 1.4, fp: [[0, 500], [0.10, 2600], [0.42, 900]], g: [[0, 0], [0.05, 0.42], [0.40, 0]], v: o.v, pan: o.pan }); os({ t, w: 'triangle', fp: [[0, 170], [0.12, 88]], g: [[0, 0], [0.004, 0.42], [0.16, 0]], v: o.v, pan: o.pan }); grit(o, t, 9, 0.16, 700, 2600, 0.30, 0.1); for (let i = 0; i < 5; i++) nz({ t: t + 0.05 + i * 0.05, type: 'highpass', q: 0.7, fp: [[0, rnd(3500, 6500)]], g: [[0, 0], [0.012, 0.07], [0.09, 0]], v: o.v, pan: o.pan + spot(0.2) }); },   // green wood torn loose, leaves in the wind of it
    thornhit(o) { const t = now(); sub(o, t, 150, 44, 0.24, 0.75); nz({ t, type: 'bandpass', q: 1.1, fp: [[0, 1500], [0.09, 420]], g: [[0, 0], [0.002, 0.75], [0.13, 0]], v: o.v, pan: o.pan, rev: 0.15 }); grit(o, t, 16, 0.12, 900, 4200, 0.55, 0.15); ring(o, t, rnd(300, 350), 0.16, 0.16, [[1, 1, 1], [2.7, 0.5, 0.5], [4.9, 0.25, 0.3]], 0.15); },   // a stake driven in, the shaft splitting
    rootcast(o) { const t = now(); nz({ t, type: 'lowpass', q: 0.9, fp: [[0, 90], [0.36, 420]], g: [[0, 0], [0.30, 0.75], [0.42, 0]], v: o.v, pan: o.pan, ws: 2 }); os({ t, fp: [[0, 38], [0.36, 74]], g: [[0, 0], [0.28, 0.5], [0.42, 0]], v: o.v, pan: o.pan }); grit(o, t + 0.05, 14, 0.34, 300, 1500, 0.32, 0.1); },   // the ground swelling
    roothit(o) { const t = now(); sub(o, t, 110, 30, 0.55, 1.05); nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 2600], [0.10, 700], [0.55, 160]], g: [[0, 0], [0.004, 0.85], [0.55, 0]], v: o.v, pan: o.pan, rev: 0.25, ws: 2 }); for (let i = 0; i < 4; i++) { const q = t + i * 0.055; nz({ t: q, type: 'bandpass', q: 3.5, fp: [[0, rnd(500, 900)], [0.10, rnd(240, 380)]], g: [[0, 0], [0.002, 0.8], [0.12, 0]], v: o.v, pan: o.pan + spot(0.2), rev: 0.2 }); } grit(o, t, 30, 0.5, 500, 3600, 0.42, 0.2); os({ t: t + 0.12, w: 'sawtooth', lp: 420, fp: [[0, 96], [0.7, 62]], vib: [17, 90], g: [[0, 0], [0.10, 0.12], [0.75, 0]], v: o.v, pan: o.pan }); },   // roots breaking out, wood groaning as they close
    nstorm(o) { const t = now(); for (const s of [-1, 1]) nz({ t, type: 'bandpass', q: 0.9, fp: [[0, 260], [0.7, 1500], [1.6, 800], [2.8, 320]], g: [[0, 0], [0.35, 0.42], [1.7, 0.30], [2.8, 0]], v: o.v, pp: [[0, s * 0.8], [1.4, -s * 0.8], [2.8, s * 0.6]], rev: 0.35 }); for (let i = 0; i < 46; i++) nz({ t: t + 0.1 + Math.random() * 2.2, type: 'highpass', q: 0.8, fp: [[0, rnd(3200, 7600)]], g: [[0, 0], [0.01, rnd(0.04, 0.11)], [rnd(0.05, 0.14), 0]], v: o.v, pan: spot(0.9) });
      [196, 246.9, 293.7, 392, 493.9].forEach((f, i) => os({ t: t + 0.12 + i * 0.13, w: 'triangle', lp: 2400, fp: [[0, f], [2.4, f]], vib: [4.5, 8], g: [[0, 0], [0.25, 0.085], [1.3, 0.05], [2.5, 0]], v: o.v, pan: (i - 2) * 0.25, rev: 0.7 })); sub(o, t, 70, 34, 0.7, 0.55); },   // the wind rises, thousands of leaves, a warm chord under them
    nward(o) { const t = now(); sub(o, t, 88, 32, 0.9, 0.8); nz({ t, type: 'lowpass', q: 0.9, fp: [[0, 140], [0.6, 700], [1.5, 200]], g: [[0, 0], [0.4, 0.45], [1.5, 0]], v: o.v, pan: o.pan, rev: 0.3 }); grit(o, t, 14, 0.6, 260, 1100, 0.26, 0.2); [98, 146.8, 196, 293.7].forEach((f, i) => os({ t: t + i * 0.06, w: 'triangle', lp: 1500, fp: [[0, f * 0.98], [0.5, f], [2.2, f]], g: [[0, 0], [0.5, 0.12 / (1 + i * 0.3)], [2.4, 0]], v: o.v, pan: o.pan, rev: 0.7 })); ring(o, t + 0.72, 523, 1.1, 0.07, [[1, 1, 1], [1.5, 0.7, 0.8], [2.01, 0.5, 0.6], [3.02, 0.25, 0.4]], 0.8); },   // a great tree standing up, one clear bell as its leaves close
    nguard(o) { const t = now(); sub(o, t, 120, 40, 0.4, 0.8); nz({ t, type: 'bandpass', q: 2.4, fp: [[0, 520], [0.3, 240]], g: [[0, 0], [0.01, 0.6], [0.34, 0]], v: o.v, pan: o.pan, rev: 0.25 }); grit(o, t, 10, 0.3, 300, 1400, 0.3, 0.15); os({ t, w: 'sawtooth', lp: 380, fp: [[0, 74], [0.6, 52]], vib: [21, 120], g: [[0, 0], [0.06, 0.22], [0.7, 0]], v: o.v, pan: o.pan }); },
    nmend(o) { const t = now(); [587.3, 784, 1174.7].forEach((f, i) => ring(o, t + i * 0.06, f, 0.5, 0.04, [[1, 1, 1], [2, 0.4, 0.6]], 0.6)); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3000], [0.4, 6000]], g: [[0, 0], [0.12, 0.05], [0.5, 0]], v: o.v, pan: o.pan, rev: 0.4 }); },
  });
  FX.slash = FX.bash; FX.cast = FX.fireball;
  // a crowd hit or killed by one spell asked for dozens of the same sound in one frame (each its own set of audio nodes): the stack
  // is heard as one louder sound anyway, so at most 3 of one name start within 80 ms and at most 14 sounds in all
  const RL = { t: {}, n: {}, all: 0, t0: 0 };
  SND.play = (name, x, z, a) => { if (!A || document.hidden || !pref.sfx || !FX[name]) return; const tn = performance.now();
    if (tn - RL.t0 > 80) { RL.t0 = tn; RL.all = 0; } if (RL.all >= 14) return; if (tn - (RL.t[name] || 0) > 80) { RL.t[name] = tn; RL.n[name] = 0; } if (RL.n[name] >= 3) return;
    const o = near(x, z); if (o.v <= 0.01) return; RL.n[name]++; RL.all++; return FX[name](o, a); };
  // ---------- each monster's own voice: snd/mob/<sheet id of mobs.json>/<kind><n>.mp3 ----------
  // kinds: a noticing the hero, k attack, h hurt, d death; the black dragon also c claw, t tail, b breath, s roar. The attack and death files start with
  // the animation: the blow and the falling body are already in their place inside them, so they are not pitched up or down as other samples are.
  // SND.mobNeed(id) fetches a kind's files (a pack of ten, about 180 KB) when one is near; they are let go 90 s after the last call.
  // Four files at a time at most, the attacks first: a hero who runs into a field of many kinds must not hold up its pictures.
  let moR = 0; const MOQ = [], moGo = () => { while (moR < 4 && MOQ.length) { const [o, k, f] = MOQ.shift(); if (o.out) continue; moR++; snd(f).then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { (o.b[k] = o.b[k] || []).push(b); }).catch(() => { o.bad = performance.now(); }).then(() => { moR--; moGo(); }); } };
  const MOVA = { kelp_tangle: 'leech_bog', hull_barnacle: 'crab_sand' };   // these two have no voice of their own yet: whose they borrow
  const MOV = {}, MOVN = { k: 3, h: 3, d: 2, a: 2 }, MOVD = { ...MOVN, c: 2, t: 2, b: 2, s: 2 }, MOVV = 0.8, MOVG = {}, MOVX = { boss_mantipus: { ...MOVN, g: 2 }, door_drag: { c: 3 } };   // MOVX: g a skill begins; door_drag: what is heard before the door of its room
  SND.mobNeed = id => { if (!A || !pref.sfx) return; const t = performance.now(); let o = MOV[id];
    if (!o) { o = MOV[id] = { at: t, b: {}, last: {} }; const N = id === 'draen' ? MOVD : MOVX[id] || MOVN; for (const k in N) for (let i = 1; i <= N[k]; i++) MOQ.push([o, k, 'snd/mob/' + (MOVA[id] || id) + '/' + k + i + '.mp3']); moGo(); }
    o.at = t; for (const k in MOV) if (t - MOV[k].at > 90000 || MOV[k].bad && t - MOV[k].bad > 20000) { MOV[k].out = 1; delete MOV[k]; } };
  // -> false if that voice is not here (yet): the caller plays the old common sound instead. true also when it is left out in a crowd
  SND.mob = (id, k, x, z) => { if (!A || document.hidden || !pref.sfx) return true; const o = MOV[id], L = o && o.b[k]; if (!L || !L.length) return false;
    const p = near(x, z), t = performance.now(), gap = k === 'a' ? 900 : k === 'h' ? 90 : 60; if (p.v <= 0.01) return true; const g = MOVG[k] || (MOVG[k] = []); while (g.length && t - g[0] > 500) g.shift(); if (g.length >= 4 || g.length && t - g[g.length - 1] < gap || k === 'a' && t - (MOVG.at || -9e3) < gap) return true; g.push(t); if (k === 'a') MOVG.at = t;
    let b = pick(L); if (L.length > 1 && b === o.last[k]) b = L[(L.indexOf(b) + 1) % L.length]; o.last[k] = b;   // never the same take twice running
    const src = A.createBufferSource(); src.buffer = b; if (k === 'a' || k === 'h') src.playbackRate.value = rnd(0.97, 1.03); const c = chain(SFX, p.pan, 0.1); c.gain.value = MOVV * p.v; src.connect(c); src.start(now()); return true; };
  SND.ui = k => { if (!A || !pref.sfx) return; if (k === 'open') { for (let i = 0; i < 3; i++) noise({ t: now() + i * 0.04, type: 'bandpass', q: 0.8, f: [rnd(3000, 5500)], a: 0.008, d: 0.05, v: 0.08 }); }
    else { tone({ f: [260, 190], a: 0.002, d: 0.04, v: 0.22, lp: 900 }); noise({ type: 'bandpass', q: 1.5, f: [1300], a: 0.001, d: 0.025, v: 0.18 }); } };   // a soft leather/wood tap

  // ---------- footsteps on the new ground: snd/step/<what>.mp3, recorded; chosen by the owner, sound and loudness both ----------
  // A file holds its takes 0.8 s apart, each 0.03 s in; grounds and reeds have eight, the even ones for the left foot. Only the grounds close by are fetched (nothing is heard until it is here), and let go
  // three minutes after they were last near. No take comes back within four steps; loudness +-1.2 dB a step, pitch +-4 % a sound. The hall of the reverb is in them already.
  // STB makes them as loud beside the music as the owner heard them. Wet feet for three steps out of the water; the gear at every second or third step.
  const STB = 0.549, STN = { grass: 8, dirt: 8, leaves: 8, stone: 8, water: 8, dry: 8, mud: 8, gravel: 8, sand: 8, wood: 8, snow: 8, ice: 8, ash: 8, lava: 8, reeds: 8, wet: 4, gear_metal: 4, gear_leather: 4, gear_cloth: 4 }, STW = [0.126, 0.224, 0.355], STS = {}, STL = {};
  const stGet = n => { const t = performance.now(); let o = STS[n]; if (!o || o.bad && t - o.bad > 20000) { o = STS[n] = { b: null, bad: 0 }; const q = o; snd('snd/step/' + n + '.mp3').then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { q.b = b; }).catch(() => { q.bad = performance.now(); }); }
    o.at = t; for (const k in STS) if (t - STS[k].at > 180000) delete STS[k]; return o.b; };
  const stTake = (n, side) => { const two = STN[n] === 8, K = n + (two ? side : ''), L = STL[K] || (STL[K] = []), All = []; for (let i = two ? side : 0; i < STN[n]; i += two ? 2 : 1) All.push(i); const C = All.filter(i => !L.includes(i)), i = pick(C.length ? C : All); L.push(i); if (L.length > 2) L.shift(); return i; };
  const stOne = (n, side, v, dt, rate, pan) => { const b = stGet(n); if (!b) return; const s = A.createBufferSource(), g = chain(SFX, pan); s.buffer = b; s.playbackRate.value = rnd(0.96, 1.04) * rate; g.gain.value = STB * v; s.connect(g); s.start(now() + dt, stTake(n, side) * 0.8 + 0.03, 0.77); };
  let stWet = 0, stGear = 2;
  // the grounds close by (index.html: footNear): six at the most, so that the first step on them is heard. Nobody who turned the sounds off fetches anything
  SND.stepNear = L => { if (!A || document.hidden || !pref.sfx) return; let n = 0; for (const m of L) if (STN[m] && n++ < 6) stGet(m); };
  // o: m the ground, side 0 left 1 right, reed; me with gear (metal, leather, cloth), or x, z of somebody else, who is softer
  SND.step = o => { if (!A || document.hidden || !pref.sfx) return; const m = o.m; if (!STN[m]) return; const q = o.me ? { v: 1, pan: 0 } : near(o.x, o.z); if (!o.me) q.v *= 0.45; if (q.v <= 0.01) return;
    const v = q.v * Math.pow(10, rnd(-1.2, 1.2) / 20); stOne(m, o.side, v * (o.reed ? 0.794 : 1), 0, o.reed ? 0.95 : 1, q.pan); if (o.reed) stOne('reeds', o.side, v * 0.562, 0, 1, q.pan); if (!o.me) return;
    if (m === 'water') { stWet = 3; stGet('wet'); } else if (stWet) stOne('wet', 0, v * STW[--stWet], 0.004, 1, 0);
    if (--stGear <= 0) { stGear = 2 + (Math.random() * 2 | 0); stOne('gear_' + o.gear, 0, v * 0.126, 0.03, 1, 0); } };

  // ================= the yard of the character screens =================
  // the same foley as the skills: stone, iron, wood, air and fire; no tunes and no beeps. k = what the sound is of (see rpg/sel3d/show.js)
  const YD = { fire: null };
  const YARD = {
    // the eye comes down over the wall: a long soft body of night air
    crane(o) { const t = now(); nz({ t, type: 'lowpass', q: 0.6, fp: [[0, 180], [1.4, 520], [3.6, 200]], g: [[0, 0], [1.2, 0.34], [2.4, 0.2], [3.8, 0]], v: o.v, pan: 0, pp: [[0, -0.5], [3.6, 0.3]], rev: 0.5 }); nz({ t, type: 'bandpass', q: 0.8, fp: [[0, 500], [1.6, 1300], [3.4, 600]], g: [[0, 0], [1.4, 0.08], [3.4, 0]], v: o.v, pan: 0, rev: 0.6 }); },
    // a brazier catches: the gasp of the flame, then its roar settling and splinters
    light(o, k) { const t = now(), v = o.v * (k || 1); o = { v, pan: rnd(-0.6, 0.6) }; nz({ t, type: 'lowpass', q: 0.8, ws: 2, fp: [[0, 160], [0.09, 1500], [0.5, 420]], g: [[0, 0], [0.07, 0.85], [0.22, 0.4], [0.75, 0]], v, pan: o.pan, rev: 0.35 }); sub(o, t + 0.03, 88, 40, 0.3, 0.5); grit(o, t + 0.05, 12, 0.7, 1800, 6000, 0.22); },
    step(o, k) { const t = now(), p = rnd(0.88, 1.12); sub(o, t, 120 * p, 62, 0.07, k ? 0.34 : 0.26); nz({ t, type: 'bandpass', q: 1.1, fp: [[0, 1500 * p], [0.05, 700]], g: [[0, 0], [0.003, k ? 0.3 : 0.2], [0.06, 0]], v: o.v, pan: o.pan, rev: k ? 0.35 : 0.2 }); grit(o, t + 0.02, 3, 0.07, 1500, 4200, 0.1); },
    // something heavy comes down through the air
    fall(o) { const t = now(); nz({ t, type: 'bandpass', q: 1.6, fp: [[0, 2600], [0.42, 420]], g: [[0, 0], [0.12, 0.3], [0.4, 0.7], [0.46, 0]], v: o.v, pan: 0, pp: [[0, -0.4], [0.44, 0]], rev: 0.3 }); nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 240], [0.44, 700]], g: [[0, 0], [0.4, 0.7], [0.47, 0]], v: o.v, pan: 0 }); },
    slam(o) { const t = now(); sub(o, t, 120, 27, 0.75, 1.3); sub(o, t, 58, 24, 1.0, 0.7); nz({ t, type: 'lowpass', q: 0.7, ws: 3, fp: [[0, 3600], [0.3, 240]], g: [[0, 0], [0.002, 1.0], [0.4, 0]], v: o.v, pan: 0, rev: 0.4 }); nz({ t, type: 'highpass', q: 0.7, fp: [[0, 3800]], g: [[0, 0], [0.001, 0.7], [0.04, 0]], v: o.v, pan: 0 });
      ring(o, t + 0.006, rnd(820, 940), 1.5, 0.08, [[1, 1, 1], [2.32, 0.6, 0.7], [3.9, 0.35, 0.45], [6.1, 0.2, 0.3]], 0.8); debris(o, t + 0.07, 16, 0.9, 0.24); grit(o, t + 0.05, 16, 0.6, 700, 2600, 0.2, 0.3); nz({ t: t + 0.05, type: 'lowpass', q: 0.5, fp: [[0, 700], [1.6, 140]], g: [[0, 0], [0.05, 0.3], [1.7, 0]], v: o.v, pan: 0, rev: 0.7 }); },
    // k: { c class, dt seconds until the weapon is at its quickest, v, rate }
    swing(o, k) { const c = k.c; if (c === 'knight') return FX.swing(o, k); const n = now(), at = Math.max(n + 0.03, n + k.dt - late()), p = Math.min(0.16, at - n), t = at - p, s = rnd(0, 1) < 0.5 ? -1 : 1, d = p + 0.16, w = c === 'druid' ? 0.72 : 1, dst = chain(SFX, 0); dst.gain.value = k.v || 1; const rv = A.createGain(); rv.gain.value = 0.2; dst.connect(rv); rv.connect(REV); nz({ t, dst, type: 'bandpass', q: 0.9, fp: [[0, 320 * w], [p, 1700 * w], [d, 420 * w]], g: [[0, 0], [p, 0.6], [d, 0]], v: o.v, pan: 0, pp: [[0, -0.6 * s], [d, 0.6 * s]] }); if (c === 'druid') nz({ t, dst, type: 'lowpass', q: 1, ws: 2, fp: [[0, 130], [p, 480], [d, 150]], g: [[0, 0], [p, 0.7], [d, 0]], v: o.v, pan: 0 }); return { t: at, stop: hush(dst, null, at) }; },
    edge(o) { const t = now(); air(o, t, 0.4, 700, 3200, 900, 0.4, 1, 0.4); sub(o, t + 0.05, 95, 40, 0.3, 0.5); res(o, t + 0.05, 3300, 0.9, 0.02, 40, 0.8, 3150); },
    // leaves and wind going round
    whirl(o) { const t = now(); for (let i = 0; i < 3; i++) { const s = i % 2 ? 1 : -1, tt = t + i * 0.24; nz({ t: tt, type: 'bandpass', q: 0.9, fp: [[0, 380], [0.22, 1500 - i * 260], [0.5, 460]], g: [[0, 0], [0.22, 0.42 - i * 0.08], [0.55, 0]], v: o.v, pan: 0, pp: [[0, -0.8 * s], [0.5, 0.8 * s]], rev: 0.35 }); } nz({ t, type: 'lowpass', q: 0.6, fp: [[0, 160], [0.4, 480], [1.2, 160]], g: [[0, 0], [0.35, 0.4], [1.3, 0]], v: o.v, pan: 0 }); for (let i = 0; i < 26; i++) { const q = t + rnd(0.05, 1.7); nz({ t: q, type: 'bandpass', q: 1.4, fp: [[0, rnd(2600, 6500)]], g: [[0, 0], [0.01, rnd(0.03, 0.11)], [rnd(0.03, 0.09), 0]], v: o.v, pan: rnd(-0.8, 0.8), rev: 0.2 }); } },
    draw(o) { const t = now(); nz({ t, type: 'bandpass', q: 5, fp: [[0, 520], [0.36, 900]], g: [[0, 0], [0.1, 0.12], [0.34, 0.2], [0.4, 0]], v: o.v, pan: -0.1, am: [rnd(26, 34), 0.7] }); },
    draw2(o) { const t = now(); nz({ t: t + 0.35, type: 'bandpass', q: 5, fp: [[0, 420], [0.7, 860]], g: [[0, 0], [0.2, 0.14], [0.68, 0.26], [0.74, 0]], v: o.v, pan: -0.1, am: [rnd(22, 28), 0.7] }); nz({ t: t + 0.4, type: 'bandpass', q: 1, fp: [[0, 420], [0.72, 2600]], g: [[0, 0], [0.7, 0.3], [0.76, 0]], v: o.v, pan: 0, rev: 0.4 }); },
    loose(o) { FX.bow(o, 0); },
    loose2(o) { const t = now(); FX.bow({ v: o.v * 1.2, pan: o.pan }, 1); sub(o, t, 105, 34, 0.45, 0.9); whistle(o, t + 0.02, 0.75, 3400, 1000, 0.4, 0.2, 0.6); nz({ t, type: 'bandpass', q: 0.8, fp: [[0, 2400], [0.5, 500]], g: [[0, 0], [0.004, 0.6], [0.5, 0]], v: o.v, pan: 0, rev: 0.6 }); },
    hit(o, i) { const t = now(), p = ((i || 0) % 5 - 2) * 0.3, q = { v: o.v, pan: p }; whistle(q, t - 0.0, 0.05, 3600, 2200, 0.2, p, 0.1); nz({ t, type: 'bandpass', q: 1.4, fp: [[0, rnd(1500, 2300)], [0.05, 600]], g: [[0, 0], [0.001, 0.4], [0.07, 0]], v: o.v, pan: p, rev: 0.25 }); sub(q, t, 170, 70, 0.07, 0.35); grit(q, t + 0.01, 3, 0.1, 1400, 3800, 0.12); },
    // the circle wakes: stone humming, air drawn in from all sides
    portal(o) { const t = now(); nz({ t, type: 'lowpass', q: 0.8, fp: [[0, 130], [1.2, 260]], g: [[0, 0], [0.4, 0.4], [1.3, 0]], v: o.v, pan: 0, am: [19, 0.6], rev: 0.4 }); grit(o, t + 0.1, 14, 1.1, 500, 1900, 0.1, 0.3); nz({ t, type: 'bandpass', q: 0.8, fp: [[0, 240], [1.25, 2600]], g: [[0, 0], [1.0, 0.3], [1.26, 0.42], [1.32, 0]], v: o.v, pan: 0, rev: 0.6 }); nz({ t, type: 'lowpass', q: 0.8, ws: 2, fp: [[0, 90], [1.2, 330]], g: [[0, 0], [0.3, 0.45], [1.25, 0.55], [1.34, 0]], v: o.v, pan: 0 }); shards(o, t + 0.15, 8, 1.0, 2600, 5600, 0.012, 0.9); },
    nova(o) { const t = now(); sub(o, t, 130, 28, 0.8, 1.15); nz({ t, type: 'lowpass', q: 0.8, ws: 3, fp: [[0, 4200], [0.5, 260]], g: [[0, 0], [0.003, 0.85], [0.6, 0]], v: o.v, pan: 0, rev: 0.6 }); nz({ t, type: 'bandpass', q: 0.8, fp: [[0, 900], [0.12, 3200], [1.1, 700]], g: [[0, 0], [0.02, 0.4], [1.2, 0]], v: o.v, pan: 0, pp: [[0, -0.5], [1.1, 0.5]], rev: 0.8 }); shards(o, t + 0.02, 16, 0.9, 2300, 6400, 0.026, 0.9); },
    // roots break the paving
    roots(o) { YARD.slam({ v: o.v * 0.85, pan: 0 }); const t = now(); for (let i = 0; i < 9; i++) { const q = t + rnd(0.02, 0.4); nz({ t: q, type: 'bandpass', q: 4, fp: [[0, rnd(260, 620)], [0.12, rnd(160, 300)]], g: [[0, 0], [0.004, rnd(0.4, 0.9)], [rnd(0.07, 0.16), 0]], v: o.v, pan: rnd(-0.6, 0.6), rev: 0.25, am: [rnd(30, 60), 0.6] }); } },
    rune(o) { const t = now(); sub(o, t, 74, 44, 0.7, 0.55); nz({ t, type: 'lowpass', q: 0.7, fp: [[0, 420], [0.9, 140]], g: [[0, 0], [0.05, 0.45], [1.1, 0]], v: o.v, pan: 0, am: [16, 0.55], rev: 0.5 }); grit(o, t + 0.04, 10, 0.6, 600, 2200, 0.12, 0.3); air(o, t, 0.8, 300, 1200, 400, 0.14, 0.9, 0.6); },
    // the gate: bolts thrown, the great leaves groaning on their hinges, then the rush of air out into the world
    gate(o) { const t = now(); for (const [q, v] of [[0, 1], [0.13, 0.7]]) { sub(o, t + q, 150, 52, 0.16, 0.9 * v); nz({ t: t + q, type: 'bandpass', q: 2, fp: [[0, 1100], [0.06, 420]], g: [[0, 0], [0.002, 0.7 * v], [0.09, 0]], v: o.v, pan: 0, rev: 0.6 }); ring(o, t + q, 520, 0.5, 0.05 * v, [[1, 1, 1], [2.13, 0.6, 0.6], [3.31, 0.4, 0.4]], 0.7); }
      nz({ t: t + 0.2, type: 'lowpass', q: 0.9, ws: 2.5, fp: [[0, 90], [0.8, 210], [1.7, 110]], g: [[0, 0], [0.2, 0.7], [1.3, 0.6], [1.8, 0]], v: o.v, pan: 0, rev: 0.5 }); for (const [q, f, d] of [[0.28, 210, 0.7], [0.75, 265, 0.8], [0.5, 390, 0.5]]) nz({ t: t + q, type: 'bandpass', q: 9, fp: [[0, f], [d * 0.6, f * 1.35], [d, f * 1.1]], g: [[0, 0], [0.1, 0.9], [d * 0.8, 0.6], [d, 0]], v: o.v, pan: q < 0.6 ? -0.3 : 0.3, rev: 0.6, am: [rnd(17, 27), 0.85] });
      nz({ t: t + 0.9, type: 'bandpass', q: 0.7, fp: [[0, 260], [1.35, 1900], [1.75, 700]], g: [[0, 0], [1.25, 0.75], [1.8, 0]], v: o.v, pan: 0, rev: 0.5 }); sub(o, t + 2.1, 70, 30, 0.6, 0.7); } };
  SND.yard = (n, k) => { if (!A || document.hidden || !pref.sfx || !YARD[n]) return; return YARD[n]({ v: 0.62, pan: 0 }, k); };
  // the fires of the yard and the night wind, as long as one of the character screens is open
  SND.yardAmb = on => { YD.want = on; if (!A || !AM.wind) return; if (on && !YD.fire) { YD.fire = loopNoise('lowpass', 420, 0.6, 0); YD.hiss = loopNoise('bandpass', 1500, 0.5, 0); YD.n = setInterval(() => { if (!A || A.state !== 'running' || !YD.want || !pref.sfx) return; const t = now(), o = { v: 1, pan: rnd(-0.6, 0.6) }; YD.fire.g.gain.setTargetAtTime(0.05 * rnd(0.7, 1.2), t, 0.2); YD.hiss.g.gain.setTargetAtTime(0.006 * rnd(0.4, 1.3), t, 0.2); AM.wind.g.gain.setTargetAtTime(0.035 * rnd(0.4, 1.3), t, 1.4); if (Math.random() < 0.55) grit(o, t, 1 + Math.random() * 4 | 0, 0.25, 1600, 5200, 0.05, 0.1); }, 260); }
    if (!on && YD.fire) { const t = now(); clearInterval(YD.n); for (const x of [YD.fire, YD.hiss]) { x.g.gain.setTargetAtTime(0, t, 0.25); setTimeout(() => x.s.stop(), 1500); } AM.wind.g.gain.setTargetAtTime(0, t, 0.4); YD.fire = null; } };

  // ================= ambience =================
  const AM = {}; let birdT = 3, gullT = 6, creakT = 2;
  function loopNoise(type, f, q, v) { const s = A.createBufferSource(); s.buffer = NZ; s.loop = true; const fl = A.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = q; const g = A.createGain(); g.gain.value = v; s.connect(fl); fl.connect(g); g.connect(AMB); s.start(0, Math.random() * 1.9); return { s, f: fl, g }; }
  function ambInit() { AM.sea = loopNoise('lowpass', 420, 0.5, 0); AM.swash = loopNoise('lowpass', 1200, 0.7, 0); AM.wind = loopNoise('bandpass', 520, 0.8, 0); AM.windHi = loopNoise('highpass', 3000, 0.5, 0); }
  function chirp(t, pan, v) { const base = rnd(2600, 4200), n = 3 + (Math.random() * 5 | 0), fast = Math.random() < 0.5;
    for (let i = 0; i < n; i++) { const tt = t + i * (fast ? 0.085 : 0.16) + rnd(0, 0.02), f0 = base * rnd(0.85, 1.2), f1 = f0 * rnd(0.7, 1.35); tone({ t: tt, f: [f0, f1], a: 0.008, d: fast ? 0.05 : 0.09, v, pan, rev: 0.5, dst: AMB }); } }
  function gull(t, pan, v) { for (let i = 0; i < 2 + (Math.random() * 3 | 0); i++) { const tt = t + i * rnd(0.32, 0.45), s = A.createOscillator(), bp = A.createBiquadFilter(), g = chain(AMB, pan, 0.7); s.type = 'sawtooth';
    s.frequency.setValueAtTime(rnd(850, 1000), tt); s.frequency.exponentialRampToValueAtTime(rnd(1300, 1450), tt + 0.06); s.frequency.exponentialRampToValueAtTime(rnd(700, 800), tt + 0.3); bp.type = 'bandpass'; bp.frequency.value = 1700; bp.Q.value = 1.6;
    g.gain.setValueAtTime(0.0001, tt); g.gain.exponentialRampToValueAtTime(v, tt + 0.05); g.gain.exponentialRampToValueAtTime(0.0001, tt + 0.33); s.connect(bp); bp.connect(g); s.start(tt); s.stop(tt + 0.36); } }
  function creak(t, pan, v) { const s = A.createOscillator(), bp = A.createBiquadFilter(), g = chain(AMB, pan, 0.4), d = rnd(0.5, 0.9); s.type = 'sawtooth'; s.frequency.setValueAtTime(rnd(26, 34), t); s.frequency.linearRampToValueAtTime(rnd(40, 55), t + d);
    bp.type = 'bandpass'; bp.Q.value = 7; bp.frequency.setValueAtTime(rnd(600, 800), t); bp.frequency.linearRampToValueAtTime(rnd(900, 1200), t + d);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + 0.12); g.gain.setValueAtTime(v, t + d - 0.15); g.gain.exponentialRampToValueAtTime(0.0001, t + d); s.connect(bp); bp.connect(g); s.start(t); s.stop(t + d + 0.05); }
  // env: { sea: 0..1 closeness, u: wave phase 0..1, amp, wind: 0..1, birds: 0..1, gulls: 0..1, mill: 0..1 }, set from the game every frame
  let gust = 0, gustT = 0;
  // ten times a second: every value set here is approached over 0.15 to 1.5 s, and nothing of it is heard with the effects off
  let ambT = 0;
  function ambTick(dt, e) { if (!pref.sfx) return; ambT += dt; if (ambT < 0.095) return; dt = ambT; ambT = 0; const t = now(), k = 0.25;
    const sea = e.sea || 0, u = e.u || 0, amp = e.amp || 1, run = u < 0.36 ? Math.sin(u / 0.36 * Math.PI / 2) : Math.max(0, 1 - (u - 0.36) / 0.5), back = u > 0.3 ? Math.max(0, Math.sin((u - 0.3) / 0.7 * Math.PI)) : 0;
    AM.sea.g.gain.setTargetAtTime(sea * (0.06 + 0.05 * run * amp / 2.2), t, k); AM.sea.f.frequency.setTargetAtTime(280 + 420 * run, t, k);
    AM.swash.g.gain.setTargetAtTime(sea * (0.03 * run * amp / 2.2 + 0.02 * back), t, k * 0.6); AM.swash.f.frequency.setTargetAtTime(600 + 1300 * run + 1100 * back, t, k);
    gustT -= dt; if (gustT <= 0) { gustT = rnd(2, 6); gust = Math.random(); }
    const w = e.wind || 0; AM.wind.g.gain.setTargetAtTime(w * (0.05 + 0.07 * gust), t, 1.2); AM.wind.f.frequency.setTargetAtTime(380 + 420 * gust, t, 1.5); AM.windHi.g.gain.setTargetAtTime(w * 0.005 * gust, t, 1.5);
    if (e.birds > 0 && (birdT -= dt) <= 0) { birdT = rnd(2.5, 8) / e.birds; chirp(t + 0.05, rnd(-0.8, 0.8), 0.018 * e.birds); }
    if (e.gulls > 0 && (gullT -= dt) <= 0) { gullT = rnd(6, 16) / e.gulls; gull(t + 0.05, rnd(-0.8, 0.8), 0.022 * e.gulls); }
    if (e.mill > 0 && (creakT -= dt) <= 0) { creakT = rnd(2.2, 4.2); creak(t + 0.02, e.millPan || 0, 0.05 * e.mill); } }

  // ================= music: the owner's recorded pieces, one per place (snd/bgm/*.mp3) =================
  // title: from the loading screen to the character screen · one piece for each town (its castle shares it) · dungeon: under the ground · field: everywhere else · battle: while fighting.
  // JK: the piece chosen in the book (codex.js, 음악). It goes before all of these until it is over, or the book is closed; it is heard too where the music is switched off in the settings.
  // The files are played as streams through <audio> elements (a 6-minute piece decoded into memory would take 140 MB). Pieces cross-fade; a piece left
  // for a moment (a fight, a step out of the gate) goes on where it was, so nobody hears the same first bars all day.
  const TOWN = { '하르벤 마을': 'town_harben', '하르벤 훈련장': 'town_harben', '사냥꾼 야영지': 'town_harben', '하르벤 성': 'town_harben', '드라엔 시장': 'town_harben', '그라드 야영지': 'town_grad', '네벨 마을': 'town_nebel',
    '왕도 세리아': 'town_seria', '세리아 성': 'town_seria', '베스카 마을': 'town_veska', '오르덴 성': 'town_veska', '타른 전초기지': 'town_tarn' };
  const BGL = 0.36, URLS = {}, POS = {}, KEEPT = { battle: 60, title: 30 }; let BG = null, PL = [], reg = 'title', fight = false, aim = null, regT = 0, JK = null;
  const bgLv = () => LV[pref.bgm || (JK ? 2 : 0)] * BGL;
  const HUSH = 'data:audio/wav;base64,UklGRiwAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQgAAACAgICAgICAgA==';   // 1 ms of silence: iOS lets an element play later only if a touch has started it once
  try { const j = JSON.parse(sessionStorage.getItem('rpg-bgm') || 'null'); if (j) Object.assign(POS, j); } catch (e) { }   // choosing a character reloads the page: the title piece goes on
  const bgUrl = id => { const u = URLS[id] || (URLS[id] = { p: (SND.later ? SND.later('snd/bgm/' + id + '.mp3') : snd('snd/bgm/' + id + '.mp3').then(r => { if (!r.ok) throw r.status; return r.blob(); })).then(b => URL.createObjectURL(b.type.startsWith('audio') ? b : new Blob([b], { type: 'audio/mpeg' }))) }); u.at = Date.now(); u.p.catch(() => { if (URLS[id] === u) delete URLS[id]; }); return u.p; };
  const bgTrim = () => { const L = Object.keys(URLS).filter(k => k !== 'battle' && k !== aim && k !== reg && !PL.some(p => p.id === k)).sort((a, b) => URLS[a].at - URLS[b].at); while (L.length > 2) { const k = L.shift(), p = URLS[k].p; delete URLS[k]; p.then(u => URL.revokeObjectURL(u)).catch(() => { }); } };
  /* the place has changed: a piece still waiting for its download that is not this place's is not asked for, and the title's (3.9 MB) is called off even on its way: choosing a character opens the page anew,
     so in the game it has always just begun, and on a slow line it held back the ground for half a minute */
  const bgDrop = () => { if (SND.unask) for (const k in URLS) if (k !== reg && k !== aim && k !== 'battle') SND.unask('snd/bgm/' + k + '.mp3', k === 'title'); };
  const bgKeep = p => { if (p.id && isFinite(p.el.currentTime)) POS[p.id] = { t: p.el.currentTime, at: Date.now() }; };
  const bgPlay = p => { const r = p.el.play(); if (r && r.catch) r.catch(() => { }); };   // refused before the first touch: tried again at every touch (bgWake)
  const bgWake = () => { if (document.hidden) return; for (const p of PL) if (p.id && !p.out && p.el.paused && !p.gap) bgPlay(p); };
  function bgInit() {
    BG = A.createGain(); BG.gain.value = bgLv(); BG.connect(OUT);
    for (let i = 0; i < 3; i++) { const el = new Audio(), g = A.createGain(), p = { el, g, id: null, out: 0, gap: 0, tm: 0 }; el.preload = 'auto'; el.src = HUSH; g.gain.value = 0; A.createMediaElementSource(el).connect(g); g.connect(BG); bgPlay(p);
      el.addEventListener('ended', () => { if (!p.id || p.out) return; if (JK && p.id === JK) { SND.juke(null); return; } p.gap = setTimeout(() => { p.gap = 0; if (p.id && !p.out) { el.currentTime = 0; if (!document.hidden) bgPlay(p); } }, 1500); });   // a breath, then again from the top
      PL.push(p); }
    document.addEventListener('visibilitychange', () => { if (document.hidden) PL.forEach(p => p.id && p.el.pause()); else bgWake(); });
    bgSwap();
  }
  function bgOut(p, tc) { if (p.out) return; bgKeep(p); p.out = Date.now(); clearTimeout(p.gap); p.gap = 0; const t = now(); p.g.gain.cancelScheduledValues(t); p.g.gain.setTargetAtTime(0, t, tc); p.tm = setTimeout(() => bgStop(p), tc * 5000); }
  function bgStop(p) { clearTimeout(p.tm); clearTimeout(p.gap); p.gap = 0; p.el.pause(); p.g.gain.cancelScheduledValues(now()); p.g.gain.value = 0; p.id = null; p.out = 0; bgTrim(); }
  function bgSwap() { if (!A || !BG) return; const id = JK || (!pref.bgm ? null : fight ? 'battle' : reg); if (id === aim) return; aim = id; if (!id) { PL.forEach(p => p.id && bgOut(p, 0.15)); return; }
    bgUrl(id).then(u => { if (aim === id) bgStart(id, u); }).catch(() => { setTimeout(() => { if (aim === id) { aim = null; bgSwap(); } }, 8000); }); }   // the old piece plays on until the new one is here
  function bgStart(id, u) { const quick = id === 'battle', t = now(); for (const p of PL) if (p.id && p.id !== id) bgOut(p, quick ? 0.22 : 0.8);
    let p = PL.find(q => q.id === id); if (p) { clearTimeout(p.tm); p.out = 0; }
    else { p = PL.find(q => !q.id); if (!p) { p = PL.slice().sort((a, b) => a.out - b.out)[0]; bgStop(p); } p.id = id; p.out = 0; const k = JK === id ? null : POS[id], el = p.el, at = k && Date.now() - k.at < (KEEPT[id] || 240) * 1000 ? k.t : 0; el.src = u; if (at > 1) el.addEventListener('loadedmetadata', () => { if (p.id === id && at < el.duration - 8) el.currentTime = at; }, { once: true }); }
    p.g.gain.cancelScheduledValues(t); p.g.gain.setTargetAtTime(1, t + (quick ? 0 : 0.35), quick ? 0.1 : 0.7); if (!document.hidden) bgPlay(p); }
  // the game says where the player is: m = the zone's kind ('title' at the gate), n = its name. A step over a border and back changes nothing
  SND.mood = (m, n) => { const id = m === 'title' ? 'title' : m === 'dungeon' ? 'dungeon' : TOWN[n] || (m === 'town' || m === 'camp' ? 'town_harben' : 'field'); clearTimeout(regT); if (id === reg) return;
    regT = setTimeout(() => { reg = id; bgSwap(); bgDrop(); if ((id === 'field' || id === 'dungeon') && pref.bgm) setTimeout(() => { if (reg === id && pref.bgm) bgUrl('battle').catch(() => { }); }, 4000); }, reg === 'title' || id === 'title' ? 0 : 900); };
  /* the book of music: id: this piece from its beginning, null: back to the music of the place. jukeAt: what is heard of it, { id, t, d, on } (on: it sounds; not yet while it is being fetched), or null */
  SND.juke = id => { if (!A || !BG) return false; id = id || null; if (!id && !JK) return true; const was = aim; JK = id; BG.gain.setTargetAtTime(bgLv(), now(), 0.1); if (id && was === id) { const p = PL.find(q => q.id === id && !q.out); if (p) { clearTimeout(p.gap); p.gap = 0; p.el.currentTime = 0; bgPlay(p); } return true; } bgSwap(); if (id && SND.soon) setTimeout(() => SND.soon('snd/bgm/' + id + '.mp3'), 60); return true; };
  SND.jukeAt = () => { if (!JK) return null; const p = PL.find(q => q.id === JK && !q.out); return { id: JK, t: p ? p.el.currentTime : 0, d: p && isFinite(p.el.duration) ? p.el.duration : 0, on: !!p && !p.el.paused && p.el.readyState > 2 }; };
  SND.jukeTo = k => { const p = JK && PL.find(q => q.id === JK && !q.out); if (p && isFinite(p.el.duration)) p.el.currentTime = Math.max(0, Math.min(0.995, k)) * p.el.duration; };
  SND.bgmOff = () => !pref.bgm;
  SND.battle = on => { on = !!on; if (on === fight) return; fight = on; bgSwap(); };
  addEventListener('pagehide', () => { PL.forEach(p => p.id && !p.out && bgKeep(p)); try { sessionStorage.setItem('rpg-bgm', JSON.stringify(POS)); } catch (e) { } });
  // the loading screen: the piece is fetched early, and starts by itself where the browser allows sound before a touch (a returning player, the installed app); otherwise with the first touch
  addEventListener('load', () => { if (pref.bgm) bgUrl('title').catch(() => { }); const AC = window.AudioContext || window.webkitAudioContext; if (!AC || started || !pref.bgm) return; try { const c = new AC(); setTimeout(() => { const ok = c.state === 'running'; c.close(); if (ok && !started) init(); }, 300); } catch (e) { } });
  SND._dbg = () => ({ A, OUT, MUS, FX, pluck, near, bgm: { aim, reg, fight, now: PL.map(p => ({ id: p.id, out: !!p.out, t: +p.el.currentTime.toFixed(1), paused: p.el.paused, g: +p.g.gain.value.toFixed(2) })), vol: BG && BG.gain.value, ctx: A && A.state } });   // for automated checks

  // ================= per-frame update from the game =================
  SND.tick = (dt, x, z, env) => { LX = x; LZ = z; if (!A || A.state !== 'running') return; ambTick(dt, env || {}); };
})();

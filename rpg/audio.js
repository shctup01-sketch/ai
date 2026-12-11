// ================= sound: music, ambience and effects, synthesised in the browser (voice clips and the battle theme are files) =================
// Music: slow generative pieces per region (plucked lute/harp by Karplus-Strong, bowed-string pads, wooden flute, drones),
// in modal scales, with long rests so it stays in the background. Ambience: sea swash synced to the drawn waves, wind with
// gusts, birds, gulls, the windmill's wooden creak. Effects: steel swings, impacts, bow release, fire, footsteps per ground,
// coins, potion, war horn, bells. Everything goes through one shared hall reverb. The context starts on the first touch.
(() => {
  const SND = window.SND = {}; let A = null, OUT, MUS, SFX, AMB, REV, NZ, started = false;
  const LV = [0, 0.35, 0.7, 1], LVN = ['꺼짐', '작게', '보통', '크게'];
  let pref = { bgm: 2, sfx: 2 }; try { Object.assign(pref, JSON.parse(localStorage.getItem('rpg-audio') || '{}')); } catch (e) { }
  SND.label = k => LVN[pref[k]]; SND.cycle = k => { pref[k] = (pref[k] + 1) % 4; try { localStorage.setItem('rpg-audio', JSON.stringify(pref)); } catch (e) { } gains(); if (k === 'sfx' && pref.sfx) SND.ui('click'); };
  const rnd = (a, b) => a + Math.random() * (b - a), pick = L => L[Math.random() * L.length | 0], mtof = m => 440 * Math.pow(2, (m - 69) / 12);
  function gains() { if (!A) return; const t = A.currentTime; MUS.gain.setTargetAtTime(bat.duck ? 0.0001 : LV[pref.bgm] * 0.38, t, bat.duck ? 0.12 : 1.3); if (bat.out) bat.out.gain.setTargetAtTime(LV[pref.bgm] * 0.26, t, 0.3); SFX.gain.setTargetAtTime(LV[pref.sfx], t, 0.1); }

  function init() {
    if (started) { if (A && A.state === 'suspended') A.resume(); return; } started = true;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return; A = new AC(); const sr = A.sampleRate;
    const comp = A.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.25; const lim = A.createDynamicsCompressor(); lim.threshold.value = -2; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.002; lim.release.value = 0.1; comp.connect(lim); lim.connect(A.destination);
    OUT = A.createGain(); OUT.gain.value = 2.6; OUT.connect(comp);
    // hall reverb: a decaying stereo noise impulse, darker as it fades
    const n = Math.floor(sr * 3.2), ir = A.createBuffer(2, n, sr);
    for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); let lp = 0; for (let i = 0; i < n; i++) { const t = i / n, k = 0.55 - 0.45 * t; lp += k * ((Math.random() * 2 - 1) - lp); d[i] = lp * Math.pow(1 - t, 2.6) * (i < sr * 0.012 ? i / (sr * 0.012) : 1); } }
    const cv = A.createConvolver(); cv.buffer = ir; REV = A.createGain(); REV.gain.value = 0.5; REV.connect(cv); cv.connect(OUT);
    MUS = A.createGain(); MUS.gain.value = 0; MUS.connect(OUT); SFX = A.createGain(); SFX.gain.value = 0; SFX.connect(OUT);
    AMB = A.createGain(); AMB.gain.value = 1; AMB.connect(SFX);
    NZ = A.createBuffer(1, sr * 2, sr); { const d = NZ.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
    MUS.gain.value = LV[pref.bgm] * 0.38; SFX.gain.value = LV[pref.sfx]; ambInit(); musStart(); smpLoad(); setTimeout(batLoad, 3000);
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
  const KS = {};
  function ksBuf(m, kind) { const key = kind + m; if (KS[key]) return KS[key]; const sr = A.sampleRate, f = mtof(m), N = Math.max(2, Math.round(sr / f)), real = sr / N;
    const harp = kind === 'h', dur = harp ? 4.2 : 2.6, len = Math.floor(sr * dur), out = new Float32Array(len), b = new Float32Array(N);
    const br = harp ? 0.55 : 0.38; let lp = 0; for (let i = 0; i < N; i++) { lp += br * ((Math.random() * 2 - 1) - lp); b[i] = lp; }   // softer excitation = warmer (gut strings, fingers)
    const damp = harp ? 0.9985 : 0.9962 - Math.max(0, m - 60) * 0.0001; let j = 0, pk = 0, dc = 0, prev = 0;
    for (let i = 0; i < len; i++) { const a = b[j], c = b[(j + 1) % N]; b[j] = damp * 0.5 * (a + c); j = (j + 1) % N; dc = a - prev + 0.995 * dc; prev = a; out[i] = dc; pk = Math.max(pk, Math.abs(dc)); }
    const buf = A.createBuffer(1, len, sr); const d = buf.getChannelData(0); for (let i = 0; i < len; i++) d[i] = out[i] / (pk || 1) * (i < 40 ? i / 40 : 1);
    return (KS[key] = { buf, rate: f / real }); }
  function pluck(m, t, v, kind, dst, pan) { const K = ksBuf(m, kind || 'l'), s = A.createBufferSource(); s.buffer = K.buf; s.playbackRate.value = K.rate;
    const body = A.createBiquadFilter(); body.type = 'peaking'; body.frequency.value = kind === 'h' ? 380 : 240; body.Q.value = 1.2; body.gain.value = 5;
    const top = A.createBiquadFilter(); top.type = 'lowpass'; top.frequency.value = kind === 'h' ? 4200 : 2600;
    const g = chain(dst || MUS, pan, 0.55); g.gain.value = v; s.connect(body); body.connect(top); top.connect(g); s.start(t); }

  // ---------- recorded samples (snd/*.mp3, tools/fx/snd.py; CC0 packs from opengameart.org) ----------
  const SMP = {}, SMPN = ['a1', 'a2', 'a3', 'm1', 'm2', 'm3', 's1', 's2', 's3'];
  SND.smpN = () => Object.keys(SMP).length;
  function smpLoad() { for (const n of SMPN) fetch('snd/' + n + '.mp3?v=94').then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { SMP[n] = b; }).catch(() => { }); }
  // sample(name | [names], {v, rate, pan, rev, t, lp}) -> false if none of them is loaded yet
  function sample(n, o) { if (Array.isArray(n)) n = pick(n.filter(q => SMP[q])); const b = SMP[n]; if (!b) return false; const src = A.createBufferSource(); src.buffer = b; src.playbackRate.value = (o.rate || 1) * rnd(0.94, 1.06);
    let last = src; if (o.lp) { const f = A.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = o.lp; src.connect(f); last = f; } const g = chain(SFX, o.pan, o.rev); g.gain.value = o.v; last.connect(g); src.start(o.t || now()); return true; }

  // ---------- positional helper (game metres, the hero is the listener) ----------
  let LX = 0, LZ = 0; const near = (x, z) => { if (x == null) return { v: 1, pan: 0 }; const d = Math.hypot(x - LX, z - LZ); return { v: d < 4 ? 1 : Math.max(0, 1 - (d - 4) / 16), pan: (x - LX) / 14 }; };

  // ================= effects =================
  const FX = {
    swing(o, heavy) { const k = heavy ? 1.35 : 1; if (sample(['s1', 's2', 's3'], { v: 0.9 * o.v, rate: heavy ? 0.72 : 1, pan: o.pan })) { noise({ type: 'lowpass', q: 0.5, f: [900, 260], a: 0.05, d: 0.2 * k, v: 0.3 * o.v, pan: o.pan }); return; } noise({ type: 'bandpass', q: 1.6, f: [500 * rnd(0.9, 1.1), 2600 / k, 700], a: 0.07 * k, d: 0.17 * k, v: 1.0 * o.v, pan: o.pan });
      noise({ type: 'lowpass', q: 0.5, f: [900, 260], a: 0.05, d: 0.22 * k, v: 0.5 * o.v, pan: o.pan }); noise({ type: 'highpass', q: 0.8, f: [5200, 3000], a: 0.05 * k, d: 0.1, v: 0.16 * o.v, pan: o.pan }); },   // the blade's edge in the air
    // a hit that lands: a chest thump under everything, a sharp crack on top, then what the weapon is made of
    // (SND.cls: knight = steel bite and a ring, archer = the arrow driving in, mage = a burst of fire). big = critical or skill.
    hit(o, big) { const p = rnd(0.9, 1.1), t = now(), c = SND.cls || 'knight', V = o.v * (big ? 1.25 : 1);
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
        tone({ t: t + 0.03, f: [95 * p, 80], w: 'triangle', lp: 600, a: 0.004, d: 0.16, v: 0.22 * V, pan: o.pan }); }                                                                             // the shaft still humming
      else { noise({ t, type: 'lowpass', q: 1.1, f: [3200, 220], a: 0.004, d: big ? 0.42 : 0.28, v: 0.62 * V, pan: o.pan, rev: 0.3 }); tone({ t, f: [95, 40], a: 0.004, d: 0.24, v: 0.5 * V, pan: o.pan }); crackle(o, big ? 0.45 : 0.25, big ? 9 : 5); }
      if (big) { tone({ t, f: [72, 30], a: 0.004, d: 0.42, v: 0.75 * o.v, pan: o.pan }); noise({ t, type: 'highpass', q: 0.7, f: [3200], a: 0.002, d: 0.16, v: 0.3 * o.v, pan: o.pan, rev: 0.6 });
        noise({ t: t + 0.07, type: 'bandpass', q: 0.9, f: [800, 300], a: 0.004, d: 0.14, v: 0.28 * o.v, pan: o.pan, rev: 0.5 }); } },
    // the struck monster's voice: size 0 small (a yelp), 1 middling (a snarl), 2 large (a roar); die = the last one, longer and falling
    // struck / dying monsters: a synthesised animal voice pitched by size (the recorded creature voices sounded human on beasts and were dropped)
    yelp(o, a) {
      const size = (a && a.size) || 0, die = a && a.die, t = now() + 0.03, f0 = [rnd(520, 680), rnd(250, 330), rnd(120, 160)][size], len = (die ? [0.34, 0.5, 0.75] : [0.11, 0.16, 0.24])[size], v = (die ? 0.34 : 0.22) * o.v;
      const sw = A.createOscillator(), bp = A.createBiquadFilter(), g = chain(SFX, o.pan, die ? 0.35 : 0.15); sw.type = 'sawtooth'; sw.frequency.setValueAtTime(f0 * 0.8, t); sw.frequency.exponentialRampToValueAtTime(f0 * 1.15, t + len * 0.18); sw.frequency.exponentialRampToValueAtTime(f0 * (die ? 0.38 : 0.6), t + len);
      bp.type = 'bandpass'; bp.Q.value = 2.2; bp.frequency.setValueAtTime(f0 * 2.6, t); bp.frequency.exponentialRampToValueAtTime(f0 * 1.3, t + len);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + len); sw.connect(bp); bp.connect(g); sw.start(t); sw.stop(t + len + 0.05);
      noise({ t, type: 'bandpass', q: 1.6, f: [f0 * 3.2, f0 * 1.6], a: 0.01, d: len * 0.8, v: v * 0.55, pan: o.pan }); },                                                                           // breath / rasp
    arrow(o) { noise({ type: 'bandpass', q: 2.5, f: [3800, 2000], a: 0.02, d: 0.05, v: 0.3 * o.v, pan: o.pan }); },   // the arrow's last hiss; the strike itself is 'hit'
    bow(o, big) { const t = now(), f = rnd(88, 100);
      tone({ t, f: [f * 2, f * 1.6], w: 'triangle', lp: 1100, a: 0.002, d: 0.34, v: 0.42 * o.v, pan: o.pan }); tone({ t, f: [f, f * 0.94], w: 'sawtooth', lp: 600, a: 0.002, d: 0.24, v: 0.3 * o.v, pan: o.pan });
      noise({ t, type: 'highpass', q: 0.6, f: [2500], a: 0.001, d: 0.035, v: 0.55 * o.v, pan: o.pan }); tone({ t, f: [150, 70], a: 0.002, d: 0.07, v: 0.4 * o.v, pan: o.pan });   // the string's snap and the limbs' knock
      noise({ t: t + 0.02, type: 'bandpass', q: 2.5, f: [3600, 1300], a: 0.04, d: big ? 0.3 : 0.2, v: 0.26 * o.v, pan: o.pan }); },
    cast(o, big) { noise({ type: 'lowpass', q: 1.5, f: [250, 2600], a: 0.18, d: 0.25, v: (big ? 0.8 : 0.58) * o.v, pan: o.pan, rev: 0.3 }); tone({ f: [70, 150], a: 0.16, d: 0.2, v: (big ? 0.4 : 0.28) * o.v, pan: o.pan }); crackle(o, 0.35, 8); },
    boom(o, big) { noise({ type: 'lowpass', q: 0.8, f: [2200, 160], a: 0.01, d: big ? 0.9 : 0.5, v: (big ? 0.42 : 0.27) * o.v, pan: o.pan, rev: 0.35 }); tone({ f: [80, 38], a: 0.005, d: big ? 0.6 : 0.35, v: (big ? 0.48 : 0.3) * o.v, pan: o.pan }); crackle(o, big ? 0.9 : 0.5, big ? 14 : 7); },
    whiff(o) { noise({ type: 'bandpass', q: 1.8, f: [1600, 3200], a: 0.03, d: 0.09, v: 0.45 * o.v, pan: o.pan }); },
    hurt(o) { tone({ f: [95, 45], a: 0.004, d: 0.18, v: 0.6 * o.v }); noise({ type: 'lowpass', q: 0.6, f: [900, 250], a: 0.003, d: 0.15, v: 0.3 * o.v });
      for (let i = 0; i < 5; i++) noise({ t: now() + i * rnd(0.015, 0.03), type: 'bandpass', q: 6, f: [rnd(4200, 6800)], a: 0.001, d: 0.04, v: 0.07 * o.v }); },   // mail rings
    fall(o) { const t = now() + 0.28; tone({ t, f: [80, 36], a: 0.006, d: 0.34, v: 0.5 * o.v, pan: o.pan }); noise({ t, type: 'lowpass', q: 0.6, f: [800, 180], a: 0.01, d: 0.38, v: 0.34 * o.v, pan: o.pan }); noise({ t: t + 0.02, type: 'bandpass', q: 1.2, f: [1800, 700], a: 0.01, d: 0.12, v: 0.14 * o.v, pan: o.pan }); },   // the body coming down
    // picking something up: a hand into a leather pouch — two rustles and the soft pat of it landing; coins add a short close jingle
    pickup(o, kind) { const t = now() + 0.02;
      noise({ t, type: 'bandpass', q: 0.8, f: [2600, 900], a: 0.012, d: 0.09, v: 0.2 * o.v, pan: o.pan }); noise({ t: t + 0.075, type: 'bandpass', q: 0.9, f: [1700, 650], a: 0.012, d: 0.07, v: 0.15 * o.v, pan: o.pan });
      noise({ t: t + 0.13, type: 'lowpass', q: 0.6, f: [520, 170], a: 0.004, d: 0.08, v: 0.26 * o.v, pan: o.pan }); tone({ t: t + 0.13, f: [130, 68], a: 0.004, d: 0.09, v: 0.2 * o.v, pan: o.pan, lp: 380 });
      if (kind === 'gold') for (let i = 0; i < 4; i++) bell({ t: t + 0.11 + i * rnd(0.025, 0.045), f: rnd(3300, 5200), d: rnd(0.06, 0.11), v: 0.03 * o.v, pan: o.pan, p: [[1, 1, 1], [2.4, 0.6, 0.7], [4.1, 0.3, 0.4]] }); },
    coins(o, n) { const t = now() + 0.35; for (let i = 0; i < (n || 5); i++) bell({ t: t + rnd(0, 0.45) + i * 0.05, f: rnd(2900, 4300), d: rnd(0.12, 0.25), v: 0.028 * o.v, pan: o.pan, p: [[1, 1, 1], [2.4, 0.6, 0.7], [4.1, 0.3, 0.4]] }); },
    gulp(o) { const t = now(); for (let i = 0; i < 3; i++) { const tt = t + i * rnd(0.2, 0.26); noise({ t: tt, type: 'bandpass', q: 5, f: [rnd(380, 480), 260], a: 0.02, d: 0.09, v: 0.08 * o.v }); tone({ t: tt, f: [rnd(200, 240), 150], a: 0.01, d: 0.06, v: 0.025 * o.v, lp: 500 }); }   // swallows
      [76, 83, 88].forEach((m, i) => bell({ t: t + 0.45 + i * 0.07, f: mtof(m), d: 1.2, v: 0.022 * o.v, rev: 0.8, p: [[1, 1, 1], [2.0, 0.3, 0.6], [3.0, 0.12, 0.4]] })); },
    horn(o) { const t = now(); tone({ t, f: [62, 46], a: 0.004, d: 0.5, v: 0.28 * o.v, pan: o.pan }); noise({ t, type: 'lowpass', q: 0.8, f: [500, 120], a: 0.004, d: 0.3, v: 0.12 * o.v, pan: o.pan });
      for (const [f, v] of [[110, 0.08], [165, 0.05], [220, 0.025]]) { const s = A.createOscillator(), lp = A.createBiquadFilter(), g = chain(SFX, o.pan, 0.6); s.type = 'sawtooth'; s.frequency.setValueAtTime(f * 0.97, t + 0.1); s.frequency.linearRampToValueAtTime(f, t + 0.3);
        lp.type = 'lowpass'; lp.Q.value = 2; lp.frequency.setValueAtTime(250, t + 0.1); lp.frequency.exponentialRampToValueAtTime(1300, t + 0.45); lp.frequency.exponentialRampToValueAtTime(400, t + 1.3);
        g.gain.setValueAtTime(0.0001, t + 0.1); g.gain.exponentialRampToValueAtTime(v * o.v, t + 0.35); g.gain.exponentialRampToValueAtTime(0.0001, t + 1.5); s.connect(lp); lp.connect(g); s.start(t + 0.1); s.stop(t + 1.6); } },
    slash(o) { FX.swing(o, true); noise({ t: now() + 0.08, type: 'highpass', q: 0.8, f: [2800], a: 0.003, d: 0.25, v: 0.12 * o.v, pan: o.pan, rev: 0.5 }); },
    spin(o) { for (let i = 0; i < 2; i++) noise({ t: now() + i * 0.17, type: 'bandpass', q: 1.3, f: [600, 2000, 600], a: 0.08, d: 0.14, v: 0.45 * o.v, pan: o.pan }); },
    lvup() { const t = now(); [62, 69, 74, 78, 81].forEach((m, i) => bell({ t: t + i * 0.05 + rnd(0, 0.02), f: mtof(m), d: 3.2, v: 0.035, rev: 1, p: [[1, 1, 1], [2.0, 0.35, 0.7], [3.0, 0.18, 0.5], [4.2, 0.1, 0.3]] }));
      for (const m of [50, 57, 62, 66]) pad([m], t + 0.1, 3.2, 0.018, SFX); },
    death() { const t = now(); bell({ t, f: 55, d: 5, v: 0.08, rev: 1, p: [[1, 1, 1], [1.48, 0.5, 0.8], [2.31, 0.3, 0.6], [3.62, 0.2, 0.4], [4.9, 0.1, 0.3]] }); pad([38, 45, 53], t + 0.2, 5, 0.02, SFX); },
    step(o, ground) { const t = now(), p = rnd(0.85, 1.15), v = 0.15 * o.v * rnd(0.8, 1.1);   // soft: heard, never ticking over the music
      if (ground === 'sand') noise({ t, type: 'lowpass', q: 0.4, f: [1800 * p, 700], a: 0.035, d: 0.13, v: v });
      else if (ground === 'stone') { tone({ t, f: [140 * p, 70], a: 0.006, d: 0.06, v: v * 1.2, lp: 400 }); noise({ t, type: 'bandpass', q: 1.2, f: [1500 * p], a: 0.005, d: 0.035, v: v * 0.45 }); }
      else { noise({ t, type: 'bandpass', q: 0.8, f: [1300 * p, 800], a: 0.018, d: 0.09, v: v * 1.6 }); tone({ t, f: [110, 60], a: 0.006, d: 0.05, v: v * 0.9 }); } },
  };
  function crackle(o, len, n) { for (let i = 0; i < n; i++) noise({ t: now() + rnd(0, len), type: 'bandpass', q: 3, f: [rnd(1500, 5000)], a: 0.001, d: rnd(0.008, 0.03), v: rnd(0.05, 0.14) * o.v, pan: o.pan }); }
  SND.play = (name, x, z, a) => { if (!A || !pref.sfx || !FX[name]) return; const o = near(x, z); if (o.v <= 0.01) return; FX[name](o, a); };
  SND.ui = k => { if (!A || !pref.sfx) return; if (k === 'open') { for (let i = 0; i < 3; i++) noise({ t: now() + i * 0.04, type: 'bandpass', q: 0.8, f: [rnd(3000, 5500)], a: 0.008, d: 0.05, v: 0.08 }); }
    else { tone({ f: [260, 190], a: 0.002, d: 0.04, v: 0.22, lp: 900 }); noise({ type: 'bandpass', q: 1.5, f: [1300], a: 0.001, d: 0.025, v: 0.18 }); } };   // a soft leather/wood tap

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
  function ambTick(dt, e) { const t = now(), k = 0.25;
    const sea = e.sea || 0, u = e.u || 0, amp = e.amp || 1, run = u < 0.36 ? Math.sin(u / 0.36 * Math.PI / 2) : Math.max(0, 1 - (u - 0.36) / 0.5), back = u > 0.3 ? Math.max(0, Math.sin((u - 0.3) / 0.7 * Math.PI)) : 0;
    AM.sea.g.gain.setTargetAtTime(sea * (0.06 + 0.05 * run * amp / 2.2), t, k); AM.sea.f.frequency.setTargetAtTime(280 + 420 * run, t, k);
    AM.swash.g.gain.setTargetAtTime(sea * (0.03 * run * amp / 2.2 + 0.02 * back), t, k * 0.6); AM.swash.f.frequency.setTargetAtTime(600 + 1300 * run + 1100 * back, t, k);
    gustT -= dt; if (gustT <= 0) { gustT = rnd(2, 6); gust = Math.random(); }
    const w = e.wind || 0; AM.wind.g.gain.setTargetAtTime(w * (0.05 + 0.07 * gust), t, 1.2); AM.wind.f.frequency.setTargetAtTime(380 + 420 * gust, t, 1.5); AM.windHi.g.gain.setTargetAtTime(w * 0.005 * gust, t, 1.5);
    if (e.birds > 0 && (birdT -= dt) <= 0) { birdT = rnd(2.5, 8) / e.birds; chirp(t + 0.05, rnd(-0.8, 0.8), 0.018 * e.birds); }
    if (e.gulls > 0 && (gullT -= dt) <= 0) { gullT = rnd(6, 16) / e.gulls; gull(t + 0.05, rnd(-0.8, 0.8), 0.022 * e.gulls); }
    if (e.mill > 0 && (creakT -= dt) <= 0) { creakT = rnd(2.2, 4.2); creak(t + 0.02, e.millPan || 0, 0.05 * e.mill); } }

  // ================= music =================
  // pad: bowed strings (detuned saws through a soft low-pass), slow swell
  function pad(ms, t, dur, v, dst) { for (const m of ms) for (const det of [-7, 6]) { const s = A.createOscillator(), lp = A.createBiquadFilter(), g = chain(dst || MUS, 0, 0.8), vib = A.createOscillator(), vg = A.createGain();
    s.type = 'sawtooth'; s.frequency.value = mtof(m); s.detune.value = det; vib.frequency.value = rnd(4.3, 5.2); vg.gain.value = 5; vib.connect(vg); vg.connect(s.detune);
    lp.type = 'lowpass'; lp.frequency.value = 650 + m * 4; lp.Q.value = 0.4; const at = Math.min(2.2, dur * 0.4);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + at); g.gain.setValueAtTime(v, t + dur - Math.min(2, dur * 0.4)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.6);
    s.connect(lp); lp.connect(g); s.start(t); vib.start(t); s.stop(t + dur + 0.7); vib.stop(t + dur + 0.7); } }
  // wooden flute: sine + soft overtone, breath noise, delayed vibrato
  function flute(m, t, dur, v) { const f = mtof(m), s = A.createOscillator(), s2 = A.createOscillator(), g = chain(MUS, 0.15, 0.9), g2 = A.createGain(), vib = A.createOscillator(), vg = A.createGain();
    s.frequency.value = f; s2.frequency.value = f * 2; g2.gain.value = 0.12; vib.frequency.value = 5; vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(f * 0.006, t + Math.min(0.6, dur * 0.6)); vib.connect(vg); vg.connect(s.frequency); vg.connect(s2.frequency);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + 0.09); g.gain.setValueAtTime(v * 0.85, t + dur * 0.7); g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.25);
    s.connect(g); s2.connect(g2); g2.connect(g); s.start(t); s2.start(t); vib.start(t); [s, s2, vib].forEach(o => o.stop(t + dur + 0.3));
    noise({ t, type: 'bandpass', q: 4, f: [f * 2], a: 0.06, d: dur * 0.8, v: v * 0.12, dst: MUS, pan: 0.15, rev: 0.5 }); }
  function drum(t, v, low) { tone({ t, f: [low ? 62 : 90, low ? 42 : 60], a: 0.004, d: low ? 0.6 : 0.3, v, dst: MUS, rev: 0.5 }); noise({ t, type: 'lowpass', q: 0.7, f: [low ? 450 : 900, 150], a: 0.003, d: 0.12, v: v * 0.35, dst: MUS }); }
  let droneN = null; function drone(ms, v) { const t = now(); if (droneN) { const d = droneN; d.g.gain.setTargetAtTime(0.0001, t, 1.5); setTimeout(() => d.os.forEach(o => o.stop()), 6000); droneN = null; } if (!ms) return;
    const g = chain(MUS, 0, 0.6), lp = A.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 320; lp.Q.value = 0.6; lp.connect(g); g.gain.setValueAtTime(0.0001, t); g.gain.setTargetAtTime(v, t, 3);
    const os = []; for (const m of ms) for (const det of [-5, 5]) { const o = A.createOscillator(); o.type = 'sawtooth'; o.frequency.value = mtof(m); o.detune.value = det; o.connect(lp); o.start(t); os.push(o); } droneN = { g, os }; }

  // moods: root (MIDI), scale, chord progression (scale degrees), beats per minute, instruments, density
  const SC = { dor: [0, 2, 3, 5, 7, 9, 10], aeo: [0, 2, 3, 5, 7, 8, 10], mix: [0, 2, 4, 5, 7, 9, 10], ion: [0, 2, 4, 5, 7, 9, 11], phr: [0, 1, 3, 5, 7, 8, 10] };
  const MOOD = {
    town: { root: 50, sc: 'dor', prog: [[0, 4, 3, 0], [0, 6, 3, 4], [0, 3, 6, 0]], bpm: 74, lute: 0.8, harp: 0, flute: 0.5, pad: 0.016, drone: 0, rest: 0.25 },
    camp: { root: 48, sc: 'mix', prog: [[0, 6, 3, 0], [0, 3, 4, 0]], bpm: 70, lute: 0.7, harp: 0, flute: 0.4, pad: 0.014, drone: 0, rest: 0.3 },
    field: { root: 45, sc: 'aeo', prog: [[0, 5, 6, 0], [0, 3, 4, 0], [0, 6, 5, 4]], bpm: 62, lute: 0, harp: 0.6, flute: 0.25, pad: 0.02, drone: 0.03, rest: 0.4 },
    coast: { root: 52, sc: 'aeo', prog: [[0, 5, 3, 4], [0, 6, 5, 6]], bpm: 56, lute: 0, harp: 0.5, flute: 0.2, pad: 0.018, drone: 0.02, rest: 0.45 },
    mill: { root: 43, sc: 'mix', prog: [[0, 3, 6, 0], [0, 4, 3, 0], [0, 6, 3, 4]], bpm: 68, lute: 0.55, harp: 0.3, flute: 0.55, pad: 0.015, drone: 0.015, rest: 0.3 },
    title: { root: 41, sc: 'aeo', prog: [[0, 5, 3, 4], [0, 6, 5, 4], [0, 3, 6, 0]], bpm: 48, lute: 0, harp: 0.5, flute: 0.18, pad: 0.03, drone: 0.05, rest: 0.4 },
    danger: { root: 38, sc: 'phr', prog: [[0, 1, 0, 6], [0, 5, 1, 0]], bpm: 54, lute: 0, harp: 0.35, flute: 0, pad: 0.024, drone: 0.045, rest: 0.3, drum: 1 },
  };
  let cur = null, want = 'town', fadeEnd = 0, nextBar = 0, bar = 0, phrase = null, prog = null, timer = 0;
  const deg = (M, d, oct) => { const s = SC[M.sc], n = s.length, o = Math.floor(d / n), i = ((d % n) + n) % n; return M.root + s[i] + 12 * (o + (oct || 0)); };
  const chordOf = (M, d) => [deg(M, d), deg(M, d + 2), deg(M, d + 4)];
  function musStart() { timer = setInterval(musTick, 120); }
  function musTick() { if (!A || A.state !== 'running') return; const t = now();
    if (cur !== want) {   // region change: fade the old piece out (~2.5 s), then start the new one
      if (cur && !fadeEnd) { fadeEnd = t + 2.6; MUS.gain.setTargetAtTime(0.0001, t, 0.7); drone(null); }
      if (cur && t < fadeEnd) return; fadeEnd = 0; cur = want; const M = MOOD[cur]; drone(M.drone ? [M.root - 12, M.root - 5] : null, M.drone); gains(); bar = 0; nextBar = t + 0.5; prog = pick(M.prog); phrase = 'arp'; }
    if (!pref.bgm) return; const M = MOOD[cur], beat = 60 / M.bpm;
    while (nextBar < t + 0.6) { const T0 = nextBar, ci = bar % 4; if (ci === 0 && bar > 0) { prog = pick(M.prog); phrase = Math.random() < 0.55 ? 'mel' : Math.random() < M.rest ? 'rest' : 'arp'; }
      const d = prog[ci], ch = chordOf(M, d), rest = phrase === 'rest';
      if (!rest || ci === 0) pad(ch.map(m => m + 12), T0, beat * 4 * (rest ? 2 : 1), M.pad);
      if (!rest) {
        if (M.lute) { const pat = pick([[0, 1, 2, 1, 0, 2, 1, 2], [0, 2, 1, 2, 0, 2, 1, -1], [0, -1, 2, 1, -1, 2, 1, -1]]); pat.forEach((k, i) => { if (k < 0 || Math.random() > 0.92) return; const m = k === 0 ? ch[0] - 12 : ch[k]; pluck(m, T0 + i * beat / 2 + rnd(-0.012, 0.012), M.lute * (i % 2 ? 0.16 : 0.22) * rnd(0.85, 1.1), 'l'); }); }
        if (M.harp) { const up = [ch[0] - 12, ch[0], ch[1], ch[2], ch[0] + 12]; up.forEach((m, i) => { if (Math.random() < 0.18) return; pluck(m, T0 + i * beat * 0.33 + rnd(0, 0.02), M.harp * 0.2 * rnd(0.8, 1.1), 'h', MUS, -0.2 + i * 0.1); }); }
        if (phrase === 'mel' && M.flute) { let tt = T0 + (Math.random() < 0.5 ? beat : 0), dd = d + 7 + pick([0, 2, 4]); while (tt < T0 + beat * 3.6) { const len = pick([1, 1, 1.5, 2]) * beat; flute(deg(M, dd), tt, len * 0.95, M.flute * 0.06); tt += len; dd += pick([-1, -1, 1, 1, 2, -2, 0]); } }
        else if (phrase === 'mel' && (M.harp || M.lute)) { let tt = T0 + beat * 2; for (let i = 0; i < 4; i++) { pluck(deg(M, d + 7 + pick([0, 1, 2, 4])), tt, 0.16, M.harp ? 'h' : 'l'); tt += beat * pick([0.5, 1]); } }
        if (M.drum) { drum(T0, 0.25, 1); if (Math.random() < 0.6) drum(T0 + beat * 2.5, 0.12, 0); }
      }
      nextBar += beat * 4; bar++; } }
  SND.mood = m => { if (MOOD[m]) want = m; };
  // battle theme: a recorded orchestral piece (tools/music/battle.py -> snd/battle.mp3), fetched a few seconds after the sound starts. One file, two
  // parts played by offset: the theme (looped over [0.25 s, 0.25 s + BLOOP), where the audio is periodic) and a closing chord. The theme opens on a
  // full hit and starts the instant the game calls for it (the blow that lands), the region's music dropping under it; when the fight is over the
  // theme is cut on its next bar line and the closing chord rings out there, the region's music coming back up under the ring
  const bat = { on: false, buf: null, load: 0, src: null, g: null, out: null, tS: 0, duck: false, tok: 0 }, BBAR = 4 * 60 / 152, BLOOP = 32 * BBAR, BOUT = 53;
  const batPart = (t, off, dur, v) => { const s = A.createBufferSource(), g = A.createGain(); s.buffer = bat.buf; g.gain.value = v == null ? 1 : v; s.connect(g); g.connect(bat.out); s.start(t, off, dur); s.onended = () => { try { s.disconnect(); g.disconnect(); } catch (e) { } }; return [s, g]; };
  SND.battle = on => { on = !!on; if (on === bat.on && (!on || bat.src || !bat.buf)) { if (on && !bat.buf) batLoad(); return; } bat.on = on; if (!A) return; const t = now() + 0.01;
    if (on) { if (!bat.buf) { batLoad(); return; } if (!pref.bgm) return;
      if (!bat.out) { bat.out = A.createGain(); bat.out.gain.value = LV[pref.bgm] * 0.26; bat.out.connect(OUT); }
      const src = A.createBufferSource(), g = A.createGain(); src.buffer = bat.buf; src.loop = true; src.loopStart = 0.25; src.loopEnd = 0.25 + BLOOP; src.connect(g); g.connect(bat.out); src.start(t, 0);
      bat.src = src; bat.g = g; bat.tS = t; bat.duck = true; bat.tok++; }
    else if (bat.src) { const src = bat.src, g = bat.g, tok = ++bat.tok; bat.src = bat.g = null; let tE;
      { tE = bat.tS + Math.ceil((t + 0.06 - bat.tS) / BBAR) * BBAR; g.gain.setValueAtTime(1, tE - 0.03); g.gain.linearRampToValueAtTime(0.0001, tE + 0.12); try { src.stop(tE + 0.2); } catch (e) { } batPart(tE, BOUT, 6.6); }
      setTimeout(() => { if (tok === bat.tok) { bat.duck = false; gains(); } }, Math.max(0, (tE - now()) * 1000 + 900)); return; }
    gains(); };
  function batLoad() { if (bat.load || !A) return; bat.load = 1; fetch('snd/battle.mp3?v=114').then(r => r.arrayBuffer()).then(b => new Promise((ok, no) => A.decodeAudioData(b, ok, no))).then(b => { bat.buf = b; if (bat.on) { bat.on = false; SND.battle(true); } }).catch(() => { bat.load = 0; }); }
  SND._dbg = () => ({ A, OUT, MUS, FX, pad, pluck, flute, near, bat });   // for automated checks

  // ================= per-frame update from the game =================
  SND.tick = (dt, x, z, env) => { LX = x; LZ = z; if (!A || A.state !== 'running') return; ambTick(dt, env || {}); };
})();

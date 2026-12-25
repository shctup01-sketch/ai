// A living figure for the yard: one of our own character models with the weapon and shield it really holds, its motions, the bow's string and arrow,
// the light a blade leaves in the air, and the way it comes out of (or goes into) glowing motes.
// The models come from a folder the game names (opt.models); without one, scene.js stands the drawn figures (rpg/chars/sel) in the same places.
import * as THREE from './lib/three.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), WP = (o, v = V()) => o.getWorldPosition(v), sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
const BOWS = { bw_app: 'wood-bow', bw_hunter: 'moonwood-bow', bow: 'moonwood-bow', bw_orc: 'shadow-thorn-bow', bw_harpy: 'dragon-fang-bow', bw_frost: 'frost-fang-bow', bw_silver: 'sky-dragon-bow', bw_obsid: 'void-crystal-bow', bw_siren: 'jade-crescent-bow' };
const itemFile = (body, k) => k === 'staff' ? 'st-app' : /^archer/.test(body) && BOWS[k] ? BOWS[k] : k === 'bow' ? 'bw-hunter' : k.replace(/_/g, '-');
// metres a second of each walk (measured on the planted foot), so nobody skates; how dark the materials are set (as in tools/autorig/studio_jobs.py)
const WALK = { knight_m: 1.56, knight_f: 1.61, archer_m: 1.65, archer_f: 1.71, mage_m: 1.84, mage_f: 1.88, druid_m: 1.85, druid_f: 1.49 }, DARK = { knight: 0.95, archer: 0.86, mage: 0.88, druid: 0.88 };

const NOISE = `float dH(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); } float dN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(dH(i), dH(i+vec3(1,0,0)), f.x), mix(dH(i+vec3(0,1,0)), dH(i+vec3(1,1,0)), f.x), f.y), mix(mix(dH(i+vec3(0,0,1)), dH(i+vec3(1,0,1)), f.x), mix(dH(i+vec3(0,1,1)), dH(i+vec3(1,1,1)), f.x), f.y), f.z); }`;
// uD: 0 = there, 1 = gone (burnt away from the feet up in grains with a glowing edge); uR: moonlight on the outline; uF: a flash over everything
const live = (m, U) => { m.onBeforeCompile = s => { Object.assign(s.uniforms, U);
    s.vertexShader = 'varying vec3 vWp;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = `varying vec3 vWp; uniform float uD, uR, uF, uY; uniform vec3 uE, uL;\n${NOISE}\n` + s.fragmentShader.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      float dE = 0.; if (uD > 0.001) { float h = (dN(vWp * 11.) * .6 + dN(vWp * 31.) * .4) * .55 + clamp((vWp.y - uY) / 2., 0., 1.) * .45 - uD * 1.06 + .03; if (h < 0.) discard; dE = 1. - smoothstep(0., .075, h); }`)
      .replace('#include <opaque_fragment>', `vec3 rN = normalize(nonPerturbedNormal); float rF = pow(1. - clamp(dot(rN, normalize(vViewPosition)), 0., 1.), 3.6); outgoingLight += uL * rF * uR * (.12 + diffuseColor.rgb) * smoothstep(-.1, .8, dot(rN, vec3(-.62, .62, -.48))) + uE * (dE * 3.2 + uF * (pow(1. - clamp(dot(rN, normalize(vViewPosition)), 0., 1.), 1.6) * 2.4 + dot(diffuseColor.rgb, vec3(.5))));\n #include <opaque_fragment>`); };
  m.customProgramCacheKey = () => 'draen-live'; return m; };

export function cast(ctx) { const { GL, base, aniso, small } = ctx, sfx = small ? '_s.glb' : '.glb', buf = {}, GR = { p: null };
  const get = f => buf[f] || (buf[f] = fetch(base + f).then(r => { if (!r.ok) throw new Error(f + ' ' + r.status); return r.arrayBuffer(); }).catch(e => { delete buf[f]; throw e; }));
  const read = f => get(f).then(b => GL.parseAsync(b.slice(0), ''));
  const grips = () => GR.p || (GR.p = fetch(base + 'grips.json').then(r => { if (!r.ok) throw new Error('grips ' + r.status); return r.json(); }));
  const plan = d => { const body = d.id.replace('druidt', 'druid'), its = (d.items || []).map(k => itemFile(body, k)), sp = its.some(k => /^sp-/.test(k)), bw = its.some(k => /bow$|^bw/.test(k)); return { body, its, bow: bw, set: /^druid/.test(body) ? sp ? 'spear' : bw ? 'bow' : '' : '' }; };
  const files = d => { const p = plan(d); return [p.body + sfx, p.set && `${p.body}_${p.set}.glb`, ...p.its.map(k => `w/${k}.glb`)].filter(Boolean); };
  const make = async d => { const p = plan(d), [gr, g, mo, ...ws] = await Promise.all([grips(), read(p.body + sfx), p.set ? read(`${p.body}_${p.set}.glb`) : null, ...p.its.map(k => read(`w/${k}.glb`))]);
    const root = new THREE.Group(), inner = new THREE.Group(), B = {}, mats = [], meshes = [], dk = DARK[p.body.split('_')[0]] || 0.9; root.add(inner); inner.add(g.scene);
    const U = { uD: { value: 0 }, uR: { value: 0 }, uF: { value: 0 }, uY: { value: 0 }, uE: { value: new THREE.Color(1, 0.7, 0.3) }, uL: { value: new THREE.Color(0.62, 0.74, 1.1) } };
    const dress = (n, k) => { n.castShadow = n.receiveShadow = true; n.frustumCulled = false; const m = n.material; if (!mats.includes(m)) { m.color.multiplyScalar(k); m.envMapIntensity = 1.15; for (const t of ['map', 'normalMap', 'roughnessMap', 'metalnessMap']) if (m[t]) m[t].anisotropy = aniso; live(m, U); mats.push(m); } meshes.push(n); };
    g.scene.traverse(n => { B[n.name.replace(':', '')] = n; if (n.isMesh) dress(n, dk); });
    const bone = k => B['mixamorig_' + k] || B['mixamorig' + k];
    // what is held
    let main = null, bowO = null; ws.forEach((w, i) => { const k = p.its[i], e = gr[p.body][k]; if (!e) return; const o = new THREE.Group(); o.matrixAutoUpdate = false; o.matrix.fromArray(e[1]); o.add(w.scene); (B[e[0]] || bone(e[0].replace('mixamorig_', ''))).add(o); w.scene.traverse(n => { if (n.isMesh) dress(n, 1); }); if (/^s[dh]/.test(k)) return; if (/bow$|^bw/.test(k)) bowO = { o: w.scene, k }; else main = o; });
    root.updateMatrixWorld(true);
    // the renderer brings a skeleton up to date only once a frame, and misses frames in which the shadows rest: we do it ourselves, so body and weapon never part
    const SK = []; g.scene.traverse(n => { if (n.isSkinnedMesh && !SK.includes(n.skeleton)) SK.push(n.skeleton); }); const skin = SK.map(k => { const f = k.update.bind(k); k.update = () => {}; return f; }); for (const f of skin) f();
    // blade and tip of the weapon, in its own space: the far end from the hand along its longest side
    let tip = null, heel = null; if (main) { const b = new THREE.Box3(), inv = main.matrixWorld.clone().invert(), q = new THREE.Matrix4(); main.traverse(n => { if (n.isMesh) { n.geometry.computeBoundingBox(); b.union(n.geometry.boundingBox.clone().applyMatrix4(q.multiplyMatrices(inv, n.matrixWorld))); } });
      const c = b.getCenter(V()), s = b.getSize(V()), ax = s.x > s.y && s.x > s.z ? 'x' : s.y > s.z ? 'y' : 'z', h = WP(bone('RightHand')).applyMatrix4(inv), e1 = c.clone(), e2 = c.clone(); e1[ax] = b.min[ax]; e2[ax] = b.max[ax]; tip = e1.distanceTo(h) > e2.distanceTo(h) ? e1 : e2; heel = c.clone(); heel[ax] = h[ax] + (tip[ax] - h[ax]) * 0.3; }
    // the bow: a string from tip to tip, pulled to the fingers while the arrow is on it (as in tools/autorig/studio_bake.html)
    let BW = null; if (bowO) { const P = [], inv = bowO.o.matrixWorld.clone().invert(), q = new THREE.Matrix4(); bowO.o.traverse(n => { if (!n.isMesh) return; const a = n.geometry.attributes.position, m = q.multiplyMatrices(inv, n.matrixWorld).clone();
        for (let i = 0; i < a.count; i += 2) P.push(V().fromBufferAttribute(a, i).applyMatrix4(m)); });
      const lo = Math.min(...P.map(v => v.y)), hi = Math.max(...P.map(v => v.y)), H = hi - lo, end = f => { const q2 = P.filter(f), c = V(); q2.forEach(v => c.add(v)); return c.divideScalar(q2.length || 1); }, T = bowO.k === 'bw-bone' ? [V(-0.13, -0.5, 0), V(-0.11, 0.555, 0)] : [end(v => v.y < lo + H * 0.05), end(v => v.y > hi - H * 0.05)];
      if (bowO.k === 'bw-bone') bowO.o.traverse(n => { if (!n.isMesh) return; const ge = n.geometry, a = ge.attributes.position, m = q.multiplyMatrices(inv, n.matrixWorld).clone(), ix = ge.index.array, k = [], v = V(); for (let i = 0; i < ix.length; i += 3) { const w = [0, 1, 2].map(j => { v.fromBufferAttribute(a, ix[i + j]).applyMatrix4(m); return [v.x, v.y]; }), y = w.map(z => z[1]); if (Math.max(...y) - Math.min(...y) > 0.3 || w.every(z => z[0] < -0.06 && Math.abs(z[1]) < 0.12)) continue; k.push(ix[i], ix[i + 1], ix[i + 2]); } ge.setIndex(k); });
      const M = (c, r, me = 0) => live(new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: me }), U), cyl = (r, m) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1, 6), m); c.frustumCulled = false; return c; }, sM = M(0xd9cfb4, 0.7), s1 = cyl(0.0035, sM), s2 = cyl(0.0035, sM), ar = new THREE.Group(), sh = cyl(0.0075, M(0x8a6236, 0.7)); sh.scale.y = 0.84; sh.position.y = 0.42;
      const hd = new THREE.Mesh(new THREE.ConeGeometry(0.018, 0.09, 4), M(0xb9c0c8, 0.35, 0.7)); hd.position.y = 0.88; ar.add(sh, hd); const fM = M(0xe6e0d2, 0.9); fM.side = THREE.DoubleSide; for (let i = 0; i < 3; i++) { const f = new THREE.Mesh(new THREE.PlaneGeometry(0.035, 0.13), fM), t = new THREE.Group(); f.position.set(0.02, 0.1, 0); t.rotation.y = i * 2.094; t.add(f); ar.add(t); }
      ar.visible = false; const w = new THREE.Group(); w.add(s1, s2, ar); BW = { T, s1, s2, ar, w, o: bowO.o }; }
    const span = (m, a, b) => { const d = b.clone().sub(a), l = d.length() || 1; m.position.copy(a).addScaledVector(d, 0.5); m.scale.set(1, l, 1); m.quaternion.setFromUnitVectors(UP, d.divideScalar(l)); };
    // motions
    const mx = new THREE.AnimationMixer(g.scene), A = {}; for (const c of [...g.animations, ...(mo ? mo.animations : [])]) A[c.name] = mx.clipAction(c); let cur = null, once = null, dt0 = 0;
    const X = { root, p, U, meshes, main, tip, heel, bow: BW, set: p.set, bone, dur: n => A[n] ? A[n].getClip().duration : 0, has: n => !!A[n], walkV: WALK[p.body] || 1.35,
      play(n, o = {}) { const a = A[n]; if (!a) return 0; const c = a.getClip(), old = cur; a.reset(); a.enabled = true; a.setEffectiveTimeScale(o.speed || 1); a.setEffectiveWeight(1); if (o.once) { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; } else a.setLoop(THREE.LoopRepeat, Infinity); a.time = (o.from || 0) * c.duration; a.play(); if (old && old !== a) a.crossFadeFrom(old, o.fade == null ? 0.25 : o.fade, false); cur = a; once = o.once ? { a, n, f: o.then, sp: o.speed || 1 } : null; return (1 - (o.from || 0)) * c.duration / (o.speed || 1); },
      at: () => cur ? [cur.getClip().name, cur.time / cur.getClip().duration] : ['', 0],
      update(dt) { mx.update(dt); if (once && once.a.time >= once.a.getClip().duration * 0.985 - 0.02) { const f = once.f; once = null; X.play('idle', { fade: 0.4 }); if (f) f(); }
        U.uY.value = root.getWorldPosition(_q).y; if (BW) string(); const sh = U.uD.value < 0.5 && !X.plain; if (X.shade !== sh) { X.shade = sh; for (const m of meshes) m.castShadow = X.shade; }
        (root.parent || root).updateMatrixWorld(true); for (const f of skin) f(); },
      ends(a, b) { main.updateWorldMatrix(true, false); a.copy(heel).applyMatrix4(main.matrixWorld); b.copy(tip).applyMatrix4(main.matrixWorld); },
      free() { mx.stopAllAction(); if (BW) BW.w.removeFromParent(); root.traverse(n => { if (n.isMesh) { n.geometry.dispose(); for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) if (n.material[k]) n.material[k].dispose(); n.material.dispose(); if (n.skeleton) n.skeleton.dispose(); } }); } };
    const _q = V();
    // arrow: out of the quiver at s[0], on the string at s[1], gone at s[2]; X.loosed is called once with where from and which way
    const S1 = { atk: [0.2, 0.33, 0.69], skill: [0.175, 0.24, 0.72] }, RM = bone('RightHandMiddle1') || bone('RightHand'), RI = bone('RightHandIndex2') || RM, LM = bone('LeftHandMiddle1') || bone('LeftHand'), HP = bone('Hips'); let was = false;
    const string = () => { root.updateMatrixWorld(true); const [n, u] = X.at(), s = S1[n], mw = BW.o.matrixWorld, a = BW.T[0].clone().applyMatrix4(mw), c = BW.T[1].clone().applyMatrix4(mw), rh = WP(RM).lerp(WP(RI), 0.4), lh = WP(LM), on = s && u >= s[1] && u < s[2], has = s && u >= s[0] && u < s[2], m = on ? rh : a.clone().lerp(c, 0.5); span(BW.s1, a, m); span(BW.s2, m, c); BW.ar.visible = !!has && U.uD.value < 0.5; BW.s1.visible = BW.s2.visible = U.uD.value < 0.5;
      const to = lh.clone().add(V(0, 0.035, 0)).sub(rh).normalize(); if (has) { const q = new THREE.Quaternion().setFromUnitVectors(UP, to), t = sm(s[0], s[1], u); if (t < 1) { const e = WP(HP).add(V(0, 0.1, -0.25)).sub(rh).normalize(); q.copy(new THREE.Quaternion().setFromUnitVectors(UP, e).slerp(q, t)); } BW.ar.position.copy(rh); BW.ar.quaternion.copy(q); X.nock = u >= s[1] ? rh.clone().addScaledVector(to, 0.85) : null; }
      else { X.nock = null; if (was && s && u >= s[2] && u < s[2] + 0.12 && X.loosed) X.loosed(lh.clone(), to); } was = has; };
    X.play('idle', { fade: 0 }); mx.update(Math.random() * 1.5); return X; };
  return { make, files, get, grips }; }

// the light a fast blade leaves behind: a strip between where heel and tip have been, bright at the edge, gone in a fifth of a second
export function trail(sc, N = 72) { const P = new Float32Array(N * 6), U = new Float32Array(N * 4), ix = []; for (let i = 0; i < N; i++) { U[i * 4] = U[i * 4 + 2] = i / (N - 1); U[i * 4 + 3] = 1; if (i < N - 1) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); const al = new Float32Array(N * 2); g.setAttribute('al', new THREE.BufferAttribute(al, 1)); g.setIndex(ix);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(1, 0.8, 0.5) } }, vertexShader: 'attribute float al; varying vec2 u; varying float a; void main(){ u = uv; a = al; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 u; varying float a; uniform vec3 c; void main(){ float e = pow(u.y, 1.5), s = .72 + .28 * sin(u.y * 41. + u.x * 7.); float k = a * (e * 1.15 * s + smoothstep(.86, .97, u.y) * (1. - smoothstep(.97, 1., u.y)) * .55); gl_FragColor = vec4(mix(c, vec3(1.), smoothstep(.8, 1., u.y) * .6) * k, k); }' })); m.frustumCulled = false; m.renderOrder = 7; m.visible = false; sc.add(m);
  const Q = [], a = V(), b = V(), pb = V(); let had = null;
  return { m, sp: 0, step(X, dt, on) { if (had !== X) { Q.length = 0; had = X; pb.set(0, -99, 0); } if (X && X.main && dt > 0) { X.ends(a, b); const v = pb.y < -90 ? 0 : b.distanceTo(pb) / dt; pb.copy(b); this.sp = this.sp * 0.4 + v * 0.6; const k = on ? sm(3.2, 8.5, this.sp) : 0; Q.unshift([a.clone(), b.clone(), k, 0]); } else this.sp = 0;
      for (const q of Q) q[3] += dt; while (Q.length > N || (Q.length && Q[Q.length - 1][3] > 0.24)) Q.pop(); let s = 0; const n = Q.length; for (let i = 0; i < N; i++) { if (n < 2) { al[i * 2] = al[i * 2 + 1] = 0; continue; } const f = i / (N - 1) * (n - 1), j = Math.min(n - 2, f | 0), u = f - j, q0 = Q[Math.max(0, j - 1)], q1 = Q[j], q2 = Q[j + 1], q3 = Q[Math.min(n - 1, j + 2)];   /* a smooth curve through where the blade was, so a fast cut is an arc and not a row of corners */
        for (let e = 0; e < 2; e++) for (let c = 0; c < 3; c++) { const A = 'xyz'[c], p0 = q0[e][A], p1 = q1[e][A], p2 = q2[e][A], p3 = q3[e][A]; P[i * 6 + e * 3 + c] = p1 + 0.5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0))); }
        const age = q1[3] + (q2[3] - q1[3]) * u, w = (q1[2] + (q2[2] - q1[2]) * u) * Math.pow(Math.max(0, 1 - age / 0.24), 1.3); al[i * 2] = al[i * 2 + 1] = w; s += w; }
      m.visible = s > 0.02; if (m.visible) for (const k of ['position', 'al']) g.attributes[k].needsUpdate = true; } }; }

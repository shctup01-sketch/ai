/* 프런티어 커맨드 — online-style lobby: profile, 3D hero stage, matchmaking, results, heroes, shop, records, pass.
   There is no game server yet: the opponent is an AI commander and progress is kept on this device. */
var GST = { tw: 0 }, resultShown = 0;
let deck = SIM.DECK_DEFAULT, diff = 1;
const FAMN = { barracks: '지상병 생산소', factory: '메카닉 생산소', airfield: '공중 생산소' };
const TIERS = [{ n: '브론즈', c: '#d39a6a', min: 0 }, { n: '실버', c: '#cfdbe6', min: 300 }, { n: '골드', c: '#ffd36a', min: 700 }, { n: '플래티넘', c: '#7fe8d8', min: 1200 }, { n: '다이아', c: '#8ec4ff', min: 1800 }, { n: '마스터', c: '#d89aff', min: 2600 }];
const PRICE = { h_sniper: 600, h_eye: 700, h_frog: 900, h_flamech: 900, h_george: 1500, h_carrier: 1500 };
const START_OWN = ['h_chief', 'h_medic', 'h_bee', 'h_redmech', 'h_blade'];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const today = () => { const d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); };
const xpNeed = lv => 100 + lv * 50;

/* ---------- the player's profile, kept on this device ---------- */
let P = null;
function loadProf() { try { P = JSON.parse(localStorage.getItem('fc-prof') || 'null'); } catch (e) { P = null; }
  if (!P) P = { name: '지휘관' + Math.floor(1000 + Math.random() * 9000), lv: 1, xp: 0, gold: 300, gems: 0, rp: 0, best: 0, w: 0, l: 0, own: START_OWN.slice(), mode: 'rank', day: '', mis: null, box: '' };
  for (const h of START_OWN) if (!P.own.includes(h)) P.own.push(h);
  if (P.day !== today()) { P.day = today(); P.mis = { play: 0, win: 0, tower: 0, got: {} }; }
  try { const d = JSON.parse(localStorage.getItem('fc-deck') || 'null'); if (d && !SIM.deckOk(d)) deck = d; diff = +(localStorage.getItem('fc-diff') || 1); } catch (e) { }
  for (const b in deck) deck[b] = (deck[b] || []).filter(h => P.own.includes(h)); }
function saveProf() { try { localStorage.setItem('fc-prof', JSON.stringify(P)); localStorage.setItem('fc-deck', JSON.stringify(deck)); localStorage.setItem('fc-diff', String(diff)); } catch (e) { } }
function tierOf(rp) { let i = 0; while (i + 1 < TIERS.length && rp >= TIERS[i + 1].min) i++; const T = TIERS[i], nx = TIERS[i + 1]; if (!nx) return { i, T, div: '', k: 1, name: T.n }; const span = (nx.min - T.min) / 3, d = Math.min(2, Math.floor((rp - T.min) / span)); return { i, T, div: ['III', 'II', 'I'][d], k: (rp - T.min - d * span) / span, name: T.n + ' ' + ['III', 'II', 'I'][d], next: T.min + (d + 1) * span }; }
const badge = (rp, big) => { const t = tierOf(rp); return `<span class="tb${big ? ' big' : ''}" style="--tc:${t.T.c}"><i>${['🥉', '🥈', '🥇', '💠', '💎', '👑'][t.i]}</i>${t.name}</span>`; };
const MIS = [{ k: 'play', n: '대전 1판 하기', need: 1, g: 100 }, { k: 'win', n: '대전에서 1번 이기기', need: 1, g: 150 }, { k: 'tower', n: '통신탑 4개 동시에 차지하기', need: 1, g: 120 }];

/* ---------- 3D stage: the deck's heroes on a lit platform ---------- */
let LS = null, LCAM = null, stageG = null, stageV = [], lobbyOn = false, lt = 0, lLast = 0, spin = 0, spinV = 0, dragX = null, ringM = null;
function buildStage() {
  if (!LS) { LS = new THREE.Scene(); const cv = document.createElement('canvas'); cv.width = 4; cv.height = 256; const g = cv.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, '#060b14'); gr.addColorStop(0.5, '#173052'); gr.addColorStop(0.75, '#0f1b2c'); gr.addColorStop(1, '#070b12'); g.fillStyle = gr; g.fillRect(0, 0, 4, 256); LS.background = new THREE.CanvasTexture(cv); LS.environment = scene.environment; LS.userData.envI = 0.35; LS.fog = new THREE.Fog(0x0c1522, 34, 80);
    LS.add(new THREE.HemisphereLight(0xcfe0ff, 0x30283a, 0.4)); const d = new THREE.DirectionalLight(0xfff0dd, 1.35); d.position.set(7, 14, 9); d.castShadow = true; d.shadow.mapSize.set(1024, 1024); Object.assign(d.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 50 }); d.shadow.bias = -0.0005; LS.add(d); const rim = new THREE.DirectionalLight(0x5aa8ff, 1.1); rim.position.set(-9, 7, -12); LS.add(rim);
    const fl = new THREE.Mesh(new THREE.CircleGeometry(70, 64), new THREE.MeshStandardMaterial({ color: 0x070a0f, roughness: 0.92, metalness: 0.1 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; LS.add(fl);
    const grid = new THREE.GridHelper(80, 40, 0x24476e, 0x1a2c44); grid.position.y = 0.01; grid.material.transparent = true; grid.material.opacity = 0.35; LS.add(grid);
    const pl = new THREE.Mesh(new THREE.CylinderGeometry(8.6, 9.2, 0.6, 72), new THREE.MeshStandardMaterial({ color: 0x161b22, roughness: 0.45, metalness: 0.55 })); pl.position.y = 0.3; pl.receiveShadow = pl.castShadow = true; LS.add(pl);
    const top = new THREE.Mesh(new THREE.CircleGeometry(7.7, 72), new THREE.MeshStandardMaterial({ color: 0x0b0f15, roughness: 0.6, metalness: 0.4 })); top.rotation.x = -Math.PI / 2; top.position.y = 0.61; top.receiveShadow = true; LS.add(top);
    ringM = new THREE.MeshBasicMaterial({ color: 0x3aa0ff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }); for (const [a, b] of [[7.75, 8.05], [8.9, 9.05]]) { const r = new THREE.Mesh(new THREE.RingGeometry(a, b, 96), ringM); r.rotation.x = -Math.PI / 2; r.position.y = a > 8.5 ? 0.04 : 0.62; LS.add(r); }
    const props = new THREE.Group(); LS.add(props); [['Prop_Crate_Large', -12, -5, 0.5], ['Prop_Crate4', -10.5, -8, 0.2], ['Prop_Barrel_Large', 11.5, -6, 0], ['Prop_Barrel1', 12.6, -4.2, 0], ['Prop_SatelliteDish', 13, -11, -0.6], ['Column_Round', -14, -12, 0], ['Column_Round', 15, -14, 0], ['Prop_Crate_Tarp_Large', 10.5, -10, -0.3], ['Prop_AccessPoint', -12.5, -1.5, 0.9]].forEach(([n, x, z, r]) => kit(n, x, 0, z, r, props, 0, 1.3));
    props.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); LS.traverse(o => { if (o.material && o.material.isMeshStandardMaterial) { o.material = o.material.clone(); o.material.envMapIntensity = 0.3; } });
    LCAM = new THREE.PerspectiveCamera(40, 1, 0.5, 220); stageG = new THREE.Group(); stageG.position.y = 0.6; LS.add(stageG); }
  for (const v of stageV) stageG.remove(v.root); stageV = [];
  let L = ['barracks', 'factory', 'airfield'].flatMap(b => deck[b] || []); if (!L.length) L = ['rifleman', 'raptor', 'fighter'];
  const gr = L.filter(k => !SIM.UNITS[k].air), air = L.filter(k => SIM.UNITS[k].air);
  const add = (k, x, y, z, ry) => { const v = makeUnit({ type: k, team: 0, x: 0, z: 0, a: 0, y: 0, id: 0 }); scene.remove(v.root); v.ring.visible = false; v.carry.visible = false; v.flash.visible = false; if (v.star) v.star.visible = false; v.root.position.set(x, 0, z); v.root.rotation.y = ry; if (v.mixer) { play(v, CLIP[k].idle, 0); v.mixer.update(Math.random() * 2); } v.root.traverse(o => { if (o.material && o.material.isMeshStandardMaterial) o.material.envMapIntensity = 0.6; if (o.isMesh) o.castShadow = true; }); v.k = k; v.bx = x; v.by = y; v.fl = 2 + Math.random() * 5; stageG.add(v.root); stageV.push(v); };
  gr.forEach((k, i) => { const c = i - (gr.length - 1) / 2, sp = gr.length > 4 ? 2.7 : 3.4; add(k, c * sp, 0, 1.6 - Math.abs(c) * 1.3, -c * 0.12); });
  air.forEach((k, i) => { const c = i - (air.length - 1) / 2; add(k, c * 7, 5.4 + (i % 2) * 0.8, -2.5, c * 0.25); });
  $('lPow').innerHTML = `영웅 ${L.filter(k => SIM.UNITS[k].hero).length}명 · 덱 코스트 <b>${SIM.deckCost(deck)}</b>/${SIM.DECK_MAX}`; }
function lobbyLoop(now) { if (!lobbyOn) return; requestAnimationFrame(lobbyLoop); const dt = Math.min(0.05, (now - (lLast || now)) / 1000); lLast = now; lt += dt;
  for (const v of stageV) { if (v.mixer) v.mixer.update(dt); if (v.ship) { v.body.position.y = v.by + Math.sin(lt * 1.3 + v.bx) * 0.35; v.body.rotation.z = Math.sin(lt * 0.8 + v.bx) * 0.07; } else if ((v.fl -= dt) < 0) { if (v.cur === v.acts[CLIP[v.k].idle] || !v.cur) { play(v, CLIP[v.k].aim, 0.25); v.fl = 1.6; } else { play(v, CLIP[v.k].idle, 0.35); v.fl = 5 + Math.random() * 6; } } }
  if (dragX === null) { spinV *= Math.pow(0.05, dt); spin += spinV * dt; } stageG.rotation.y = spin + Math.sin(lt * 0.3) * 0.1; ringM.opacity = 0.65 + Math.sin(lt * 2.2) * 0.25;
  const s = renderer.getSize(new THREE.Vector2()), port = s.x < s.y; LCAM.aspect = s.x / s.y; const far = port ? Math.max(26, 8.2 / Math.tan(Math.atan(Math.tan(23 * Math.PI / 180) * LCAM.aspect))) : 22; LCAM.fov = port ? 46 : 32; LCAM.position.set(Math.sin(lt * 0.12) * 2, far * 0.3, far); LCAM.lookAt(0, 2.4, 0); LCAM.setViewOffset(s.x, s.y, 0, port ? s.y * 0.1 : s.y * 0.05, s.x, s.y); LCAM.updateProjectionMatrix();
  renderer.render(LS, LCAM); }

/* ---------- lobby HTML ---------- */
function lobbyHTML() { $('lobby').innerHTML = `
  <div class="ltop"><button class="prof" data-a="name"><span class="av">${esc(P.name.slice(0, 1))}</span><span class="pn"><b id="lName"></b><small id="lLv"></small><i class="xpb"><b id="lXp"></b></i></span></button><span id="lTier"></span><span class="cur"><span>💰 <b id="lGold"></b></span><span>💎 <b id="lGems"></b></span></span></div>
  <div id="lStage"><div class="ltitle">FRONTIER<b>COMMAND</b></div><div id="lPow"></div><div class="lhint">← 끌어서 돌려 보기 →</div></div>
  <div class="lpage on" data-p="home"><div id="lMis"></div><div class="mode"><button data-m="rank">🏆 랭크전</button><button data-m="prac">🎯 연습전</button></div><div id="lDiff" class="dv"><button data-dv="0">쉬움</button><button data-dv="1">보통</button><button data-dv="2">어려움</button></div><button class="battle" data-a="go"><b>⚔ 대전 시작</b><small id="lGoS"></small></button></div>
  <div class="lpage scroll" data-p="hero"><h2>영웅 덱 <small id="lCost"></small></h2><div id="lDeck"></div></div>
  <div class="lpage scroll" data-p="shop"><h2>상점</h2><div id="lShop"></div></div>
  <div class="lpage scroll" data-p="rank"><h2>내 기록</h2><div id="lRank"></div></div>
  <div class="lpage scroll" data-p="pass"><h2>시즌 패스 <small>시즌 1 · 개척의 시작</small></h2><div id="lPass"></div></div>
  <nav class="lnav"><button data-t="home" class="on"><i>🏠</i>로비</button><button data-t="hero"><i>🦾</i>영웅</button><button data-t="shop"><i>🛒</i>상점</button><button data-t="rank"><i>🏆</i>기록</button><button data-t="pass"><i>🎟</i>패스</button></nav>`;
  $('mm').innerHTML = '<div class="mmbox" id="mmBox"></div>'; }
let tab = 'home';
function drawTop() { $('lName').textContent = P.name; $('lLv').textContent = 'Lv.' + P.lv; $('lXp').style.width = Math.round(P.xp / xpNeed(P.lv) * 100) + '%'; $('lTier').innerHTML = badge(P.rp); $('lGold').textContent = P.gold.toLocaleString(); $('lGems').textContent = P.gems; document.querySelector('#lobby .av').textContent = P.name.slice(0, 1); }
function drawHome() { const m = P.mis; $('lMis').innerHTML = `<div class="mis"><h4>오늘의 임무 <small>${MIS.filter(x => m.got[x.k]).length}/${MIS.length} 받음</small></h4>` + MIS.map(x => { const v = Math.min(x.need, m[x.k] || 0), done = v >= x.need, got = m.got[x.k]; return `<div class="mi${got ? ' got' : ''}"><span>${got ? '✅' : done ? '🎁' : '▫️'} ${x.n}</span><span class="mr">${got ? '받음' : done ? `<button data-c="${x.k}">💰${x.g} 받기</button>` : `${v}/${x.need} · 💰${x.g}`}</span></div>`; }).join('') + '</div>';
  document.querySelectorAll('#lobby [data-m]').forEach(b => b.classList.toggle('on', b.dataset.m === P.mode)); $('lDiff').style.display = P.mode === 'prac' ? 'flex' : 'none'; document.querySelectorAll('#lobby [data-dv]').forEach(b => b.classList.toggle('on', +b.dataset.dv === diff));
  $('lGoS').textContent = P.mode === 'rank' ? `랭크전 · ${tierOf(P.rp).name} · 이기면 RP와 골드` : `연습전 · ${['쉬움', '보통', '어려움'][diff]} · RP 변동 없음`; }
function drawDeck() { const pts = SIM.deckCost(deck); $('lCost').innerHTML = `코스트 <b style="color:${pts > SIM.DECK_MAX ? '#ff8a7a' : '#ffd36a'}">${pts}</b>/${SIM.DECK_MAX}`;
  $('lDeck').innerHTML = Object.entries(FAMN).map(([b, n]) => `<div class="sec"><h4>${thumb(b, 'si')}${n}<small>${(deck[b] || []).length}/${SIM.DECK_SLOTS}명</small></h4><div class="hl">` + SIM.HEROES.filter(h => SIM.UNITS[h].from === b).map(h => { const U = SIM.UNITS[h], own = P.own.includes(h), on = (deck[b] || []).includes(h);
    return `<button class="hb${on ? ' on' : ''}${own ? '' : ' lock'}" data-hh="${h}" data-hb="${b}">${thumb(h, 'lbi')}<em>${U.hero.pt}</em>${U.n}<small>${U.ds}</small><small>스킬 · ${U.skill.n} (${U.skill.cd}초)</small>${own ? (on ? '<span class="st">출전</span>' : '') : `<span class="st buy">🔒 💰${PRICE[h]}</span>`}</button>`; }).join('') + '</div></div>').join(''); }
function drawShop() { const locked = SIM.HEROES.filter(h => !P.own.includes(h)), free = P.box !== today();
  $('lShop').innerHTML = `<div class="sec"><h4>🎁 매일 보급 상자</h4><div class="shopr"><span>하루 한 번 무료 골드</span><button class="sb" data-a="box"${free ? '' : ' disabled'}>${free ? '💰150 받기' : '내일 다시'}</button></div></div>
    <div class="sec"><h4>🦾 영웅 영입 <small>골드로 바로 영입</small></h4>${locked.length ? '<div class="hl">' + locked.map(h => { const U = SIM.UNITS[h]; return `<button class="hb shop" data-buy="${h}">${thumb(h, 'lbi')}<em>${U.hero.pt}</em>${U.n}<small>${FAMN[U.from]}</small><small>${U.ds}</small><span class="st buy">💰${PRICE[h]}</span></button>`; }).join('') + '</div>' : '<div class="empty">모든 영웅을 영입했어요!</div>'}</div>
    <div class="sec"><h4>🎨 스킨 <small>곧 출시</small></h4><div class="hl">${[['h_chief', '황금 대장'], ['h_frog', '정글 위장'], ['h_blade', '심홍 날개']].map(([h, n]) => `<div class="hb soon">${thumb(h, 'lbi')}${n}<small>${SIM.UNITS[h].n} 스킨</small><span class="st">준비 중</span></div>`).join('')}</div></div>
    <div class="sec"><h4>💎 젬 상점</h4><div class="empty">결제는 정식 출시 때 열려요 · 지금은 골드로 모든 영웅을 얻을 수 있어요</div></div>`; }
function drawRank() { const t = tierOf(P.rp), n = P.w + P.l;
  $('lRank').innerHTML = `<div class="sec tier"><div class="em" style="--tc:${t.T.c}">${['🥉', '🥈', '🥇', '💠', '💎', '👑'][t.i]}</div><div class="tn" style="color:${t.T.c}">${t.name}</div><div class="rp">${P.rp} RP${t.next ? ` · 다음 단계까지 ${Math.ceil(t.next - P.rp)} RP` : ''}</div><i class="bar"><b style="width:${Math.round(t.k * 100)}%;background:${t.T.c}"></b></i></div>
    <div class="sec"><div class="stats"><div><b>${n}</b><small>전체</small></div><div><b style="color:#7cd4ff">${P.w}</b><small>승리</small></div><div><b style="color:#ff8a7a">${P.l}</b><small>패배</small></div><div><b>${n ? Math.round(P.w / n * 100) : 0}%</b><small>승률</small></div></div><div class="empty">최고 기록 · ${tierOf(P.best).name}</div></div>
    <div class="sec"><h4>티어 단계</h4>${TIERS.slice().reverse().map((T, j) => { const i = TIERS.length - 1 - j; return `<div class="ladder${i === t.i ? ' me' : ''}" style="--tc:${T.c}"><span>${['🥉', '🥈', '🥇', '💠', '💎', '👑'][i]} ${T.n}</span><small>${T.min} RP~</small>${i === t.i ? '<b>여기</b>' : ''}</div>`; }).join('')}</div>
    <div class="empty">랭크전 상대는 지금 AI 지휘관이에요 · 온라인 서버가 열리면 실제 순위표가 여기에 떠요</div>`; }
function passReward(lv) { return 100 + lv * 25; }
function drawPass() { let h = `<div class="sec"><div class="pl">Lv.${P.lv} <i class="bar"><b style="width:${Math.round(P.xp / xpNeed(P.lv) * 100)}%"></b></i><small>${P.xp}/${xpNeed(P.lv)} XP</small></div><div class="empty">대전마다 XP를 얻어요 · 레벨이 오르면 무료 보상은 바로 들어와요</div></div><div class="pass"><div class="ph"><span>레벨</span><span>무료</span><span>프리미엄</span></div>`;
  for (let lv = 2; lv <= 20; lv++) h += `<div class="pr${P.lv >= lv ? ' got' : P.lv + 1 === lv ? ' nx' : ''}"><span>${lv}</span><span>${P.lv >= lv ? '✅' : '💰'}${passReward(lv)}</span><span class="pm">🔒 ${lv % 5 ? '💎' + lv * 2 : '스킨 상자'}</span></div>`;
  $('lPass').innerHTML = h + '</div><div class="empty">프리미엄 패스는 정식 출시 때 열려요</div>'; }
function drawAll() { drawTop(); drawHome(); drawDeck(); drawShop(); drawRank(); drawPass(); }
function setTab(t) { tab = t; document.querySelectorAll('#lobby .lpage').forEach(p => p.classList.toggle('on', p.dataset.p === t)); document.querySelectorAll('#lobby .lnav button').forEach(b => b.classList.toggle('on', b.dataset.t === t)); $('lStage').style.visibility = t === 'home' ? 'visible' : 'hidden'; if (t === 'home') buildStage(); }
function toastLobby(t, good) { const d = document.createElement('div'); d.className = 'ltoast' + (good ? ' good' : ''); d.textContent = t; document.body.appendChild(d); setTimeout(() => d.remove(), 1900); }

function onLobbyTap(e) { const b = e.target.closest('button'); if (!b || b.disabled) return; const d = b.dataset;
  if (d.t) setTab(d.t);
  else if (d.m) { P.mode = d.m; saveProf(); drawHome(); }
  else if (d.dv !== undefined) { diff = +d.dv; saveProf(); drawHome(); }
  else if (d.c) { const x = MIS.find(x => x.k === d.c); if (x && !P.mis.got[x.k] && (P.mis[x.k] || 0) >= x.need) { P.mis.got[x.k] = 1; P.gold += x.g; saveProf(); drawTop(); drawHome(); toastLobby(`임무 완료 · 💰${x.g}`, 1); } }
  else if (d.a === 'go') startMatch();
  else if (d.a === 'name') { const n = prompt('지휘관 이름 (2~10자)', P.name); if (n && n.trim().length >= 2) { P.name = n.trim().slice(0, 10); saveProf(); drawTop(); } }
  else if (d.a === 'box') { if (P.box !== today()) { P.box = today(); P.gold += 150; saveProf(); drawTop(); drawShop(); toastLobby('보급 상자 · 💰150', 1); } }
  else if (d.buy || (d.hh && !P.own.includes(d.hh))) { const h = d.buy || d.hh, c = PRICE[h]; if (P.gold < c) { toastLobby(`골드가 ${c - P.gold} 모자라요`); return; } if (!confirm(`${SIM.UNITS[h].n}을(를) 💰${c}에 영입할까요?`)) return; P.gold -= c; P.own.push(h); saveProf(); drawAll(); toastLobby(`${SIM.UNITS[h].n} 영입 완료!`, 1); }
  else if (d.hh) { const h = d.hh, k = d.hb, L = (deck[k] || []).slice(), i = L.indexOf(h), nd = Object.assign({}, deck); if (i >= 0) L.splice(i, 1); else L.push(h); nd[k] = L; const why = SIM.deckOk(nd); if (why && i < 0) { toastLobby(why); return; } deck = nd; saveProf(); drawDeck(); drawHome(); } }

/* ---------- matchmaking → VS → battle ---------- */
const NM1 = ['철벽', '강철', '붉은', '푸른', '은빛', '폭풍', '그림자', '번개', '황혼', '새벽', '얼음', '불꽃'], NM2 = ['늑대', '매', '독수리', '전갈', '곰', '여우', '사령관', '기사', '유령', '망치', '방패', '창'];
let mmTimer = 0, foe = null;
function startMatch() { if (SIM.deckOk(deck)) { toastLobby(SIM.deckOk(deck)); return; } saveProf(); const rank = P.mode === 'rank', ti = tierOf(P.rp).i; if (rank) diff = [0, 1, 1, 2, 2, 2][ti];
  foe = { name: NM1[Math.random() * NM1.length | 0] + NM2[Math.random() * NM2.length | 0] + (Math.random() * 99 | 0), rp: Math.max(0, P.rp + Math.round((Math.random() - 0.5) * 140)) };
  $('mm').style.display = 'flex'; const t0 = performance.now(), wait = 2400 + Math.random() * 2200;
  $('mmBox').innerHTML = `<div class="radar"><i></i><b>⚔</b></div><h3>상대를 찾는 중…</h3><div class="mmt" id="mmTime">0:00</div><small>${rank ? '랭크전 · ' + tierOf(P.rp).name : '연습전 · ' + ['쉬움', '보통', '어려움'][diff]}</small><button class="sb ghost" id="mmCancel">취소</button>`;
  $('mmCancel').onclick = () => { clearInterval(mmTimer); $('mm').style.display = 'none'; };
  clearInterval(mmTimer); mmTimer = setInterval(() => { const s = (performance.now() - t0) / 1000; $('mmTime').textContent = '0:' + String(Math.floor(s)).padStart(2, '0'); if (performance.now() - t0 > wait) { clearInterval(mmTimer); showVS(); } }, 200); }
function showVS() { S = SIM.create(+(Q.get('seed') || Math.floor(Math.random() * 1e6)), { diff, deck }); logSeen = 0; GST = { tw: 0, mode: P.mode, diff, rp0: P.rp }; resultShown = 0;
  const heroes = D => ['barracks', 'factory', 'airfield'].flatMap(b => D[b] || []).map(h => thumb(h, 'vh')).join('');
  $('mmBox').innerHTML = `<div class="found">매칭 완료!</div><div class="vs"><div class="vc me"><span class="av">${esc(P.name.slice(0, 1))}</span><b>${esc(P.name)}</b>${badge(P.rp)}<small>Lv.${P.lv}</small><div class="vhs">${heroes(deck)}</div></div><div class="vsx">VS</div><div class="vc foe"><span class="av">${esc(foe.name.slice(0, 1))}</span><b>${esc(foe.name)}</b>${P.mode === 'rank' ? badge(foe.rp) : '<span class="tb">연습 상대</span>'}<small>🤖 AI 지휘관 · ${['쉬움', '보통', '어려움'][diff]}</small><div class="vhs">${heroes(S.deck[1])}</div></div></div><div class="cd" id="mmCd">3</div>`;
  let n = 3; mmTimer = setInterval(() => { n--; if (n > 0) $('mmCd').textContent = n; else if (n === 0) { $('mmCd').textContent = '전투 시작!'; $('mmCd').classList.add('go'); } else { clearInterval(mmTimer); launch(); } }, 900); }
function launch() { lobbyOn = false; document.body.classList.remove('lob'); $('mm').style.display = 'none'; $('lobby').style.display = 'none'; begin(); }
function startGame() { GST = { tw: 0, mode: 'prac', diff, rp0: P ? P.rp : 0 }; resultShown = 0; S = SIM.create(+(Q.get('seed') || Math.floor(Math.random() * 1e6)), { diff, deck }); logSeen = 0; $('lobby').style.display = 'none'; begin(); }
function openLobby() { document.body.classList.add('lob'); loadProf(); saveProf(); lobbyHTML(); drawAll(); $('lobby').style.display = 'flex'; $('lobby').addEventListener('click', onLobbyTap);
  const st = $('lStage'); st.addEventListener('pointerdown', e => { dragX = e.clientX; spinV = 0; st.setPointerCapture(e.pointerId); }); st.addEventListener('pointermove', e => { if (dragX === null) return; const dx = e.clientX - dragX; dragX = e.clientX; spin += dx * 0.01; spinV = dx * 0.6; }); const up = () => { dragX = null; }; st.addEventListener('pointerup', up); st.addEventListener('pointercancel', up);
  setTab('home'); lobbyOn = true; requestAnimationFrame(lobbyLoop); if (location.hash === '#again') { history.replaceState(null, '', location.pathname + location.search); startMatch(); } }

/* ---------- results ---------- */
function showResult(over) { if (!P) loadProf(); const win = over.win === 0, rank = GST.mode === 'rank', mins = Math.floor(over.t / 60);
  const t0 = tierOf(P.rp), drp = rank ? (win ? 22 + Math.round(Math.random() * 6) : -Math.min(P.rp, 14 + Math.round(Math.random() * 4))) : 0;
  let gold = (win ? 200 : 80) + mins * 5, xp = (win ? 120 : 60) + mins * 4; if (!rank) { gold = Math.round(gold * [0.4, 0.6, 0.8][GST.diff]); xp = Math.round(xp * 0.7); }
  P.rp += drp; P.best = Math.max(P.best, P.rp); if (rank) { if (win) P.w++; else P.l++; } P.gold += gold;
  if (P.day !== today()) { P.day = today(); P.mis = { play: 0, win: 0, tower: 0, got: {} }; } P.mis.play++; if (win) P.mis.win++; if (GST.tw >= 4) P.mis.tower++;
  const lv0 = P.lv; let bonus = 0; P.xp += xp; while (P.xp >= xpNeed(P.lv)) { P.xp -= xpNeed(P.lv); P.lv++; bonus += passReward(P.lv); } P.gold += bonus; saveProf();
  const t1 = tierOf(P.rp), ready = MIS.filter(x => !P.mis.got[x.k] && (P.mis[x.k] || 0) >= x.need);
  $('over').innerHTML = `<div class="res ${win ? 'win' : 'lose'}"><div class="rb">${win ? 'VICTORY' : 'DEFEAT'}</div><h1>${win ? '승리' : '패배'}</h1><div class="rw">${esc(over.why)} · ${mins}분 ${Math.floor(over.t % 60)}초</div>
    ${rank ? `<div class="rr">${badge(P.rp, 1)}<div class="rd ${drp >= 0 ? 'up' : 'dn'}">${drp >= 0 ? '+' : ''}${drp} RP</div>${t1.i > t0.i || (t1.i === t0.i && t1.div !== t0.div && drp > 0) ? '<div class="promo">⬆ 승급!</div>' : t1.name !== t0.name ? '<div class="promo dn">⬇ 강등</div>' : ''}<i class="bar"><b id="rBar" style="width:${Math.round(t0.k * 100)}%;background:${t1.T.c}"></b></i></div>` : '<div class="rr"><span class="tb">연습전 · RP 변동 없음</span></div>'}
    <div class="rg"><div><small>골드</small><b>💰 +${gold + bonus}</b></div><div><small>경험치</small><b>⭐ +${xp}</b></div><div><small>레벨</small><b>${P.lv > lv0 ? `Lv.${lv0} → <span style="color:#ffd36a">Lv.${P.lv}</span>` : 'Lv.' + P.lv}</b></div></div>
    ${ready.length ? `<div class="rm">🎁 받을 수 있는 임무 보상 ${ready.length}개 · 로비에서 받으세요</div>` : ''}
    <div class="rbtn"><button class="sb ghost" id="toLobby">로비로</button><button class="sb" id="again2">⚔ 바로 다시</button></div></div>`;
  $('over').style.display = 'flex'; setTimeout(() => { const b = document.getElementById('rBar'); if (b) b.style.width = Math.round(t1.k * 100) + '%'; }, 400);
  $('toLobby').onclick = () => location.reload(); $('again2').onclick = () => { location.hash = 'again'; location.reload(); }; }

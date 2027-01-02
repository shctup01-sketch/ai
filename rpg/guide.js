/* 길잡이 로렌 (2027-01-02: 시스템 글이 아니라 사람이 일러 주는 길잡이. 지금 할 일을 정확히, 땅에 남는 발자국으로 그 자리까지).
   처음 온 사람에게 시장 안내인 로렌이 말을 걸고, 할 일 한 가지를 늘 화면에 적어 두며, 작은 불빛이 앞서 날고 땅에는 불씨 밴 발자국이 이어진다.
   20레벨이 되면 물러난다. 설정의 "길잡이"로 끄고 켠다. 게임은 멈추지 않는다.
   이 파일은 21레벨 아래에서만 읽는다 (index.html guTick). A: 게임의 것들을 꺼내 보는 손잡이 */
window.GU_MAKE = A => {
  'use strict';
  const LAST = 20, FACE = 'ui/guide/loren.webp', { P, IT, MT, PPM, SP, CP, sx, sy, have, esc, fmt, josa2, snap, AV, UI } = A, $ = id => document.getElementById(id);
  const hyp = Math.hypot, cl = (v, a, b) => v < a ? a : v > b ? b : v;
  // ---- 기억: 한 캐릭터가 들은 말(s)과 마친 일(d). 이 기기에 적는다
  const KEY = 'draen-guide'; let M = null, MC = null, k0 = null;
  const mem = () => { const c = A.S.cid || '0'; if (MC === c && M) return M; MC = c; k0 = null; M = { s: {}, d: {} }; try { const o = JSON.parse(localStorage.getItem(KEY) || '{}')[c]; if (o) { for (const k of o.s || []) M.s[k] = 1; for (const k of o.d || []) M.d[k] = 1; if (o.no) M.no = 1; } } catch (e) {} return M; };
  const keep = () => { try { const o = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; o[MC] = { s: Object.keys(M.s), d: Object.keys(M.d), no: M.no || 0 }; localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} };
  const done = k => { if (!mem().d[k]) { M.d[k] = 1; keep(); } };
  // ---- 로렌의 말. 한 번 한 말은 다시 하지 않는다 (할 일 칸을 누르면 그 일의 말을 다시 한다)
  const SAY = {
    hi: '처음 보는 얼굴이구려. 나는 로렌이오. 이 마을에서 길을 일러 주는 사람이오.',
    hi2: '싸울 줄 몰라도 되오. 무엇을 잡고 어디로 갈지, 내가 하나씩 일러 드리리다.',
    hi3: '나는 길을 일러 주는 로렌이오. 지금 할 일을 위에 적어 둘 터이니, 막히거든 보시오.',
    no: '그러시오. 마음이 바뀌면 설정에서 길잡이를 켜시오. 나는 늘 여기 있소.',
    tele: '첫 사냥터는 하르벤 앞들이오. 순간이동사에게 말을 걸면 거저 보내 준다오. 땅에 남은 불씨 발자국을 따라가시오.',
    fight: '저기 보이시오? 그놈부터 누르시오. 칼은 몸이 알아서 휘두르오.', fightR: '저기 보이시오? 그놈부터 누르시오. 화살은 몸이 알아서 쏘오.', fightM: '저기 보이시오? 그놈을 먼저 누르고, 아래 첫 번째 기술을 누르시오.',
    loot: '잘하셨소. 떨어진 것은 ‘줍기’를 누르면 줍는다오. 남이 집어 가기 전에 챙기시오.',
    auto: '팔이 아프거든 ‘자동’을 누르시오. 혼자서도 싸우고 줍는다오. 다시 누르면 멈추오.',
    hunt: '이제 됐소. 당분간은 여기서 힘을 기르시오. 때가 되면 내가 다음 사냥터를 일러 드리리다.',
    wear: '쓸 만한 것을 얻었구려. 입지 않으면 짐일 뿐이오. 가방을 열어 입으시오.',
    pot: '물약이 얼마 없구려. 마을 상인에게 들르시오. 쉰 개쯤은 늘 지니고 다니시오.',
    hurt: '많이 다쳤구려. 어서 물약을 누르시오.',
    buy: '루엔이 제법 모였구려. 마을 상인에게 그대가 입을 만한 것이 있소.',
    ench: '강화 주문서가 있구려. 무기는 +6, 방어구는 대개 +4까지 깨지지 않소. 거기까지만 바르시오.',
    heavy: '짐이 너무 무겁소. 더 무거우면 칼도 못 드오. 필요 없는 것은 마을 상인에게 파시오.',
    swbuy: '신속 물약을 하나 사 두시오. 마시면 5분 동안 몸이 빨라진다오. 마을 상인이 파오.',
    swift: '신속 물약을 마셔 보시오. 5분 동안 손도 발도 빨라진다오. 가방에서 물약을 누르고 마시면 되오.', swiftM: '신속 물약을 마셔 보시오. 5분 동안 걸음이 빨라진다오. 가방에서 물약을 누르고 마시면 되오.',
    swift2: '몸이 한결 가볍지 않소? 단축 칸에 끌어다 놓으면 싸우다가도 바로 마실 수 있소.',
    pxbuy: '밤에는 들판이 캄캄하오. 마을 상인에게서 빛나는 픽시요정을 하나 데려가시오.',
    pixie: '많이 어둡구려. 가방을 열어 픽시요정을 불러내시오. 곁을 날며 앞을 환히 비춰 준다오.',
    pixie2: '수명은 모두 두 시간이오. 쉬는 동안에는 줄지 않으니, 날이 밝거든 가방에서 다시 눌러 쉬게 하시오.',
    pxrest: '날이 밝았구려. 픽시는 이제 쉬게 하시오. 그래야 다음 밤에 또 쓸 수 있소.',
    early: '거기 몬스터는 아직 이르오. 지금은 이쪽이 그대에게 맞소.',
    dead: '괜찮소. 15레벨까지는 쓰러져도 잃는 것이 없소. 다시 일어나시오.',
    pvp: '하나 일러두겠소. 16레벨부터는 다른 사람도 그대에게 칼을 겨눌 수 있소.', pvp2: '이제부터는 다른 사람이 덤빌 수 있소. 쓰러지면 지닌 물건을 떨어뜨릴 수도 있으니 조심하시오.',
    bye: '이제 그대가 나보다 길을 잘 알겠소. 내 할 일은 여기까지요. 몸 성히 다니시오.'
  };
  /* 다음 사냥터로 보낼 때의 말 (사냥터 이름으로). 이름이 바뀌었거나 새 사냥터면 아래 한 줄로 */
  const GO = {
    '하르벤 앞들': '지금 그대에게는 하르벤 앞들이 맞소. 누더기 고블린과 꼬마 허수아비부터 잡으시오.',
    '해안 모래밭': '이제 앞들은 싱겁겠소. 다음은 바닷가 모래밭이오. 해초 괴물과 따개비 괴물부터 잡으시오.',
    '바람결 초원': '모래밭도 손에 익었구려. 바람결 초원으로 가시오. 두꺼비족은 무르지만 산적 졸개는 질기오.',
    '언덕 목초지': '언덕 목초지로 갈 때가 되었소. 밀렵꾼과 회색 늑대부터 잡고, 늑대인간은 나중에 잡으시오.',
    '풍차 들판': '풍차 들판이 다음이오. 쥐인간과 코볼트가 들끓소. 코볼트 대장장이는 혼자서는 버겁소.' };
  const goSay = n => GO[n] || `이제 ${josa2(n, '으로')} 갈 때가 되었소. 그곳이 그대에게 맞소.`;
  const line = k => k.startsWith('go:') ? goSay(k.slice(3)) : SAY[k];

  // ---- 화면의 두 칸: 말(#gub)과 지금 할 일(#gug)
  const sty = document.createElement('style'); sty.textContent = `
#gub { position: fixed; z-index: 5; left: 50%; top: 74px; width: max-content; max-width: min(92vw, 600px); transform: translate(-50%, 6px); opacity: 0; transition: opacity .35s, transform .35s; pointer-events: none; display: flex; align-items: center; padding: 25px 48px 27px 116px; min-height: 122px; box-sizing: border-box; border: 0 solid transparent; border-image: url("${AV('ui/guide/paper.webp')}") 152 fill / 76px / 16px stretch; font-family: "Nanum Myeongjo", "Noto Sans KR", serif; color: #1c1007; }
#gub.on { opacity: 1; transform: translate(-50%, 0); } #gub.on.ask, #gub.on .r { pointer-events: auto; }
#gub.up::after { content: ''; position: absolute; left: 50%; bottom: -37px; width: 142px; height: 87px; margin-left: -71px; z-index: -1; background: url("${AV('ui/guide/tail.webp')}") 50% 50% / 100% 100% no-repeat; }
#gub img { position: absolute; left: 8px; bottom: 12px; width: 112px; height: 112px; }
#gub b { display: block; font: 800 14px/18px "Nanum Myeongjo", serif; color: #5a1606; } #gub p { margin: 3px 0 0; font-size: 16.5px; font-weight: 800; line-height: 1.5; word-break: keep-all; text-wrap: balance; }
#gub .r { display: flex; gap: 6px; margin: 8px 0 0 -4px; } #gub .r:empty { display: none; } #gub .r button, #gub .r button.p { white-space: nowrap; min-height: 40px; padding: 9px 20px 10px; font: 800 15px/20px "Nanum Myeongjo", "Noto Sans KR", serif; color: #e9d8b8; text-shadow: 0 1px 1px #120a05, 0 0 3px #120a05; background: none; border: 0 solid transparent; border-image: url("${AV('ui/guide/tag.webp')}") 44 fill / 16px / 4px stretch; cursor: pointer; } #gub .r button.p { color: #f6dfb4; border-image-source: url("${AV('ui/guide/tagr.webp')}"); } #gub .r button:hover { filter: brightness(1.18); } #gub .r button:active { transform: translateY(1px); filter: brightness(.86); }
#gug { position: fixed; z-index: 4; left: 50%; top: 10px; transform: translateX(-50%); display: none; align-items: center; gap: 8px; max-width: min(62vw, 560px); min-height: 54px; padding: 8px 40px 9px 78px; box-sizing: border-box; border: 0 solid transparent; border-image: url("${AV('ui/guide/strap.webp')}") 74 124 fill / 37px 62px / 12px stretch; font-family: "Nanum Myeongjo", "Noto Sans KR", serif; cursor: pointer; text-align: left; transform-origin: 50% 0; }
#gug.on { display: flex; } #gug img { position: absolute; left: 30px; bottom: 7px; width: 48px; height: 48px; } #gug small { display: block; font-size: 11.5px; line-height: 14px; color: #c08a52; } #gug p { margin: 0; font-size: 15px; font-weight: 800; line-height: 19px; color: #ead9b9; word-break: keep-all; } #gug small, #gug p, #gug i { text-shadow: 0 1px 1px #120a05, 0 0 3px #120a05; } #gug i { font: 800 13px/16px "Nanum Myeongjo", serif; color: #e39a55; white-space: nowrap; margin-left: 4px; } #gug i:empty { display: none; }
#gub.gone { display: none; } #gug.new { animation: guNew 1.5s ease-out; } @keyframes guNew { 0% { transform: translateX(-50%) rotate(-1.6deg); filter: brightness(1.7); } 30% { transform: translateX(-50%) rotate(1deg); } 60% { transform: translateX(-50%) rotate(-.5deg); filter: brightness(1.15); } 100% { transform: translateX(-50%); filter: none; } }
body:not(.pc) #gug { top: 3px; left: 44.3%; max-width: 39.4vw; min-height: 36px; padding: 5px 21px 6px 46px; gap: 5px; border-image: url("${AV('ui/guide/strap_s.webp')}") 46 78 fill / 23px 39px / 8px stretch; } body:not(.pc) #gug img { left: 15px; bottom: 4px; width: 32px; height: 32px; } body:not(.pc) #gug small { display: none; } body:not(.pc) #gug p { font-size: 12.5px; line-height: 16px; letter-spacing: -.02em; } body:not(.pc) #gug i { font-size: 12px; }
#gub.on:not(.up) ~ .zban { opacity: 0; } #gub.on:not(.up) ~ .toast { top: calc(24% + 70px); }
body:not(.pc) #gub { top: 47px; left: 46.5%; max-width: 54vw; min-height: 92px; padding: 15px 32px 17px 84px; border-image: url("${AV('ui/guide/paper_s.webp')}") 95 fill / 48px / 10px stretch; } body:not(.pc) #gub img { left: 4px; bottom: 7px; width: 82px; height: 82px; } body:not(.pc) #gub.up::after { bottom: -24px; width: 94px; height: 58px; margin-left: -47px; } body:not(.pc) #gub b { font-size: 12.5px; line-height: 16px; } body:not(.pc) #gub p { margin-top: 1px; font-size: 14.5px; line-height: 1.42; } body:not(.pc) #gub .r { margin-top: 5px; } body:not(.pc) #gub.lone { top: 37px; min-height: 84px; padding-top: 11px; padding-bottom: 12px; } body:not(.pc) #gub.lone.ask { top: 31px; }
/* 작은 휴대폰: 창을 넓고 낮게 두어 내 이름과 머리를 덮지 않는다 */
@media (max-width: 760px) { body:not(.pc):has(#gub.on.lone:not(.up)) .cur { opacity: 0; } body:not(.pc) #gub { left: 52%; max-width: 61vw; padding-right: 24px; } body:not(.pc) #gub p { font-size: 13.5px; line-height: 1.36; } body:not(.pc) #gub .r { margin-top: 3px; } }
.gu-hi::after { box-shadow: none; } .gu-hi { animation: guHi 1.5s ease-in-out infinite !important; } @keyframes guHi { 0%, 100% { outline: 2px solid rgba(255,190,110,.95); outline-offset: 2px; } 50% { outline: 2px solid rgba(255,150,60,.25); outline-offset: 6px; } }`;
  document.head.append(sty);
  const mk = (id, h) => { const e = document.createElement('div'); e.id = id; e.innerHTML = h; $('toast').before(e); return e; };
  const bub = mk('gub', `<img src="${AV(FACE)}" alt=""><div><b>시장 안내인 로렌</b><p></p><div class="r"></div></div>`), gl = mk('gug', `<img src="${AV(FACE)}" alt=""><div><small>지금 할 일</small><p></p></div><i></i>`);
  bub.classList.add('gone'); const Q = []; let talk = null, hiEl = null, G = null, tk = 0;
  const loren = () => A.npcs.find(n => n.id === 'mkguide');
  const tell = (k, o) => { const t = line(k); if (!t) return; if (!(o && o.again)) { if (mem().s[k]) return; M.s[k] = 1; keep(); } Q.push({ k, t, b: o && o.b, on: o && o.on }); if (Q.length > 3) Q.splice(0, Q.length - 3); };
  function show(q) { talk = q; q.x = P.x; q.z = P.z; talk.end = A.clock + (q.b ? 18 : 0) + 2.4 + q.t.length * 0.085; bub.querySelector('p').textContent = q.t; const r = bub.querySelector('.r'); r.textContent = ''; for (const [t, fn, p] of q.b || []) { const e = document.createElement('button'); e.textContent = t; if (p) e.className = 'p'; e.addEventListener('pointerdown', ev => { ev.stopPropagation(); ev.preventDefault(); talk.end = 0; fn(); }); r.append(e); } bub.classList.toggle('ask', !!q.b); bub.classList.remove('gone'); void bub.offsetWidth; bub.classList.add('on'); fitW(); place(); const n = loren(); if (n && n.tk == null) n.tk = n.t; }   /* 곁에 있으면 몸짓도 한다 */
  /* 칸을 글줄의 폭에 맞춘다: 줄이 바뀐 글 오른쪽에 빈자리가 남지 않게 */
  function fitW() { const p = bub.querySelector('p'), g = document.createRange(); p.style.width = ''; g.selectNodeContents(p); const R = g.getClientRects ? [...g.getClientRects()] : []; if (R.length > 1) p.style.width = Math.ceil(Math.max(...R.map(r => r.right)) - Math.min(...R.map(r => r.left)) + 2) + 'px'; }
  const hush = () => { if (talk) { talk = null; bub.classList.remove('on', 'ask'); setTimeout(() => { if (!talk) bub.classList.add('gone'); }, 400); } };   /* 사라진 뒤에는 화면에서 아주 뺀다: 투명하기만 하면 양피지 그림이 풀린 채 남는다 */
  /* 로렌이 화면에 서 있으면 그 머리 위에, 아니면 위쪽 할 일 칸 아래에 (캐릭터와 땅을 가리지 않게) */
  function place() { if (!talk) return; const n = loren(); let up = 0; if (n && hyp(n.x - P.x, n.z - P.z) < 13) { const r = A.scr(n.x, n.z, 2.15), w = bub.offsetWidth / 2 + 10, h = bub.offsetHeight + (document.body.classList.contains('pc') ? 62 : 48); if (r[0] > w && r[0] < innerWidth - w - (document.body.classList.contains('pc') ? 0 : 98) && r[1] > h + 24 && r[1] < innerHeight * 0.72) { up = 1; bub.style.left = r[0].toFixed(0) + 'px'; bub.style.top = (r[1] - h).toFixed(0) + 'px'; } }
    if (!up) { bub.style.left = bub.style.top = ''; } bub.classList.toggle('up', !!up); bub.classList.toggle('lone', !G);   /* never by where it stands: its height decides that, and the class changes the height */ }
  const light = el => { if (el === hiEl) return; if (hiEl) hiEl.classList.remove('gu-hi'); hiEl = el || null; if (hiEl) hiEl.classList.add('gu-hi'); };
  gl.addEventListener('pointerdown', e => { e.stopPropagation(); e.preventDefault(); if (!G) return; Q.length = 0; if (G.k && line(G.k)) tell(G.k, { again: 1 }); else Q.push({ t: G.t + '.' }); hush(); L.at = -9; });

  // ---- 지금 할 일
  const lvOf = m => MT[m.type] ? MT[m.type].lv : 99, want = () => { let w = null; for (const z of A.tpFields()) if (z.lv <= A.S.lv) w = z; return w; };
  const kinds = z => [...new Set(z.m || [])].filter(t => MT[t]).sort((a, b) => MT[a].lv - MT[b].lv);
  /* 이 땅에서 지금 레벨에 맞는 몬스터: 제 레벨보다 하나 위까지, 하나도 없으면 가장 약한 것 */
  const fit = z => { const K = kinds(z), F = K.filter(t => MT[t].lv <= A.S.lv + 1 && MT[t].lv >= A.S.lv - 6); return F.length ? F : K.slice(0, 1); };
  /* 가장 가까운 것. 보던 것이 아직 살아 있고 크게 멀지 않으면 그대로 둔다 (글과 불빛이 이리저리 바뀌지 않게) */
  /* one that stands behind a tower or a house counts as nine metres farther: "do you see it?" is said of one that can be seen */
  const unseen = m => { const c = m.gcv; if (c && A.clock < c[1] && A.clock > c[1] - 1) return c[0]; const v = A.covered(m.x, m.z, 0.6) ? 9 : 0; m.gcv = [v, A.clock + 0.5]; return v; };
  function near(types, r) { let b = null, d = r; const o = G && G.to && G.to.m; for (const m of A.mobs) { if (m.dead || m.kind !== 'wolf' || !types.includes(m.type) || m.sum || m.sv && m.hp < m.max && !m.mine) continue; const q = hyp(m.x - P.x, m.z - P.z) - (m === o ? 7 : 0); if (q >= d) continue; const u = q + unseen(m); if (u < d) { d = u; b = m; } } return b; }
  const npc = id => { const n = A.npcs.find(n => n.id === id); if (n) return { x: n.x, z: n.z, h: 2.3 }; for (const T of A.WORLD.towns) for (const q of T.npcs || []) if (q[0] === id) return { x: q[1], z: q[2], h: 2.3 }; return null; };
  const SLOT = { wpn: 1, shield: 1, helm: 1, armor: 1, shirt: 1, cloak: 1, gloves: 1, boots: 1 }, worth = it => !it ? -1 : it.k === 'wpn' ? ((it.ws ? it.ws[0] + it.ws[1] : 0) + (it.wl ? it.wl[0] + it.wl[1] : 0)) / 4 + (it.add || 0) : it.ac || 0;
  const worn = k => { const e = A.S.eq && A.S.eq[k]; return e && IT[e.id] ? worth(IT[e.id]) + (e.en || 0) * (k === 'wpn' ? 1 : 1) : -1; }, two = it => it.k === 'shield' && A.S.eq && A.S.eq.wpn && IT[A.S.eq.wpn.id] && IT[A.S.eq.wpn.id].two;
  const better = (it, en) => !!it && SLOT[it.k] && !it.st && A.canWear(it) && !A.wearLv(it) && !two(it) && worth(it) + (en || 0) > worn(it.k) + 0.01;
  const wearI = () => A.S.bag.findIndex(b => b && better(IT[b.id], b.en));
  /* what he tells one to buy must be light enough to carry home and, once worn (the old one goes into the bag), must not stop the wounds from closing (half the load) */
  const room = it => { const C = A.WT, o = A.S.eq && A.S.eq[it.k], w = o && IT[o.id] ? IT[o.id].w : 0; return C.r + it.w / C.cap <= 0.7 && C.r + (it.w + w) / 2 / C.cap <= 0.5; };
  function buyId() { let b = null, v = 0; for (const id in IT) { const it = IT[id]; if (!it.pr || it.pr * 1.25 + 600 > A.S.gold || !better(it) || !room(it)) continue; const g = (worth(it) - Math.max(0, worn(it.k))) / Math.sqrt(it.pr); if (g > v) { v = g; b = id; } } return b; }
  const bagEl = () => document.querySelector('#hud [data-open="bag"]');
  const inDlg = () => $('modal').classList.contains('on'), btn = q => inDlg() ? document.querySelector('#dlg ' + q) : null;
  const pct = () => { const n = A.need(A.S.lv); return n > 0 ? Math.floor(cl(A.S.exp / n, 0, 0.99) * 100) : 0; };
  /* 한 번 권하고, 하지 않으면 잠시 뒤 물러난다: 다음 할 일을 막지 않게 */
  const OFD = {}, offer = (k, sec) => { const q = MC + k; if (OFD[q] == null) OFD[q] = A.clock; return A.clock - OFD[q] < sec; }, on = k => !!G && G.k === k; let dayAt = -1;
  /* 가방 속 물건 하나를 쓰기까지: 가방 단추 → 그 물건 → 쓰는 단추 */
  const useEl = id => { const i = A.S.bag.findIndex(b => b && b.id === id); return btn(`[data-a="use_${id}"]`) || btn(`[data-a="sel_${i < 0 ? 'c_' + id : 'b' + i}"]`) || (inDlg() ? null : bagEl()); };
  /* 돌려주는 것: k 말, t 적어 둘 글, to 길 끝(x, z, h 높이, m 몬스터), el 빛낼 단추, q 조용히(길 없이) */
  function goal() { const S = A.S, D = mem().d, Z = A.ZN, safe = !!(Z && Z.safe), lv = S.lv, pots = A.potN(), fight = A.fighting(), caster = A.NOATK();
    if (P.dead) return lv < 16 ? { k: 'dead', t: '마을에서 다시 일어나기' } : null;
    if (pots > 0 && P.hp < A.ST.maxHp * 0.42 && lv < 16) return { k: 'hurt', t: '물약 마시기', el: $('qHp'), q: 1 };
    if (P.x > 30000 || Math.abs(P.x) > 9000) return null;
    const w = want(); if (!w) return null; const heavy = A.WT.r >= 0.72, gz = A.zoneAt(P.x, P.z), here = gz && gz.k === 0 ? gz : null;
    const shop = k => { const m = npc('merchant'); return safe ? { to: m, el: btn(k) } : { to: m }; }, home = !safe && have('tp_home') > 0 ? ' (귀환 주문서를 쓰면 바로 갑니다)' : '';
    const wear = () => { const i = fight || lv < 2 && !D.fight ? -1 : wearI(); if (i < 0) return null; const it = IT[S.bag[i].id]; return { k: 'wear', t: `가방을 열어 ${josa2(`‘${it.n}’`, '을')} 입기`, el: btn(`[data-a="eq_${i}"]`) || btn(`[data-a="sel_b${i}"]`) || (inDlg() ? null : bagEl()), q: 1 }; };
    if (heavy) { const g = wear(); if (g) return g; }
    if (heavy) return { k: 'heavy', t: '마을 상인에게 필요 없는 물건 팔기' + home, ...shop('[data-a="st_sell"]') };
    if (pots < 15 && S.gold >= 600) return { k: 'pot', t: `마을 상인에게서 체력 물약 사기${home}`, ...shop('[data-a="sb_hp1_10"]') };
    { const g = wear(); if (g) return g; }
    if (safe) { const id = D.fight || lv > 2 ? buyId() : null; if (id) { const m = npc('merchant'); return { k: 'buy', t: `마을 상인에게서 ${josa2(`‘${IT[id].n}’`, '을')} 사기 (${fmt(IT[id].pr)} 루엔)`, to: m, el: btn(`[data-a="sb_${id}_1"]`) || btn(`[data-a="st_${IT[id].k === 'wpn' ? 'wpn' : 'arm'}"]`) }; } }
    /* 밤의 픽시: 부르는 법, 쉬게 하는 법 */
    const pxo = !!(S.pixie && S.pixie.on && have('pixie1') > 0), px = have('pixie1') > 0 ? 'pixie1' : have('pixie') > 0 ? 'pixie' : '', dark = A.NL > 0.6; dayAt = A.NL >= 0.04 ? -1 : dayAt < 0 ? A.clock : dayAt;
    if (pxo && !D.pixie) { done('pixie'); tell('pixie2'); } else if (!pxo && D.pixie) done('pxrest');
    if (!D.pixie && dark && px && !safe && (!fight || on('pixie')) && offer('pixie', 60)) return { k: 'pixie', t: `가방을 열어 ${josa2(`‘${IT.pixie.n}’`, '을')} 불러내기`, el: useEl(px), q: 1 };
    if (pxo && !D.pxrest && dayAt >= 0 && A.clock - dayAt > 3 && offer('pxrest', 60)) return { k: 'pxrest', t: '가방을 열어 픽시 쉬게 하기', el: useEl('pixie1'), q: 1 };
    if (!D.pixie && dark && !px && safe && lv >= 3 && S.gold >= IT.pixie.pr * 1.25 + 600 && offer('pxbuy', 90)) return { k: 'pxbuy', t: `마을 상인에게서 ${josa2(`‘${IT.pixie.n}’`, '을')} 사기 (${fmt(IT.pixie.pr)} 루엔)`, to: npc('merchant'), el: btn('[data-a="sb_pixie_1"]') || btn('[data-a="st_use"]') };
    /* 신속 물약: 사는 법, 마시는 법 */
    if (!D.swift && S.bf && S.bf.s > 0) { done('swift'); tell('swift2'); }
    if (!D.swift && D.fight && lv >= 3) { const k = caster ? 'swiftM' : 'swift', n = IT.ps.n;
      if (have('ps') > 0) { if (D.auto && !safe && (!fight || on(k)) && offer('swift', 60)) return { k, t: `가방을 열어 ${josa2(`‘${n}’`, '을')} 마시기`, el: useEl('ps'), q: 1 }; }
      else if (safe && S.gold >= IT.ps.pr * 1.25 + 600 && offer('swbuy', 90)) return { k: 'swbuy', t: `마을 상인에게서 ${josa2(`‘${n}’`, '을')} 사기 (${fmt(IT.ps.pr)} 루엔)`, to: npc('merchant'), el: btn('[data-a="sb_ps_1"]') || btn('[data-a="st_use"]') }; }
    if (!D.ench && lv >= 3 && !fight && (have('scrW') > 0 || S.scrW > 0)) { if (S.eq && S.eq.wpn && (S.eq.wpn.en || 0) > 0) done('ench'); else return { k: 'ench', t: '무기에 강화 주문서 바르기', el: inDlg() ? null : bagEl(), q: 1 }; }
    // 어느 땅으로
    const at = here && here.n, okHere = here && (here.n === w.n || here.lv <= lv && lv <= (here.hi || here.lv + 4) && w.lv > lv);
    if (!okHere && !(here && here.lv <= lv && lv < 3)) { const fee = safe ? A.tpFee(w) : 0, tp = safe && fee <= S.gold * 0.2, k = lv < 3 && w.lv === 1 ? 'tele' : here && here.lv > lv + 2 ? 'early' : 'go:' + w.n;
      if (tp) return { k, t: inDlg() && btn(`[data-a="tf:${w.n}"]`) ? `‘${w.n}’ 고르기` : `순간이동사에게 말 걸어 ${josa2(w.n, '으로')} 가기`, to: npc('teleporter'), el: btn(`[data-a="tf:${w.n}"]`) };
      return { k, t: `${josa2(w.n, '으로')} 가기 (Lv ${w.lv}~${w.hi || w.lv + 4})`, to: { x: w.tp[0], z: w.tp[1], far: 1 } }; }
    const F = fit(here || w), m = near(F, 46), nm = t => MT[t].name, T = m ? m.type : F[0], to = m ? { x: m.x, z: m.z, h: 2.2, m } : { x: w.tp[0], z: w.tp[1], far: 1 };
    if (!D.loot) { const d = fight ? null : A.nearDrop(8); if (P.pick || P.auto) done('loot'); else if (d) return { k: 'loot', t: '떨어진 것 줍기', el: $('bLoot'), to: { x: d.tx, z: d.tz, h: 1 } }; }
    if (!D.fight) { if (k0 == null) k0 = S.kills || 0; const n = (S.kills || 0) - k0; if (n >= 3) { done('fight'); } else return { k: caster ? 'fightM' : A.CID === 'archer' ? 'fightR' : 'fight', t: caster && P.target && !P.target.dead ? `아래 첫 번째 기술로 ${josa2(nm(T), '을')} 쓰러뜨리기 ${n}/3` : `${josa2(nm(T), '을')} 눌러 쓰러뜨리기 ${n}/3`, to, el: caster && P.target && !P.target.dead ? $('q0') : null }; }
    if (!D.auto) { if (P.auto) done('auto'); else return { k: 'auto', t: '‘자동’ 단추 눌러 보기', el: $('bAuto'), q: 1 }; }
    const nx = A.tpFields().find(z => z.lv > lv && z.lv <= LAST - 4), goalLv = nx ? nx.lv : LAST, nmz = (here || w).n;
    return { k: 'hunt', t: `${nmz}에서 ${goalLv}레벨까지 사냥`, s: `${F.slice(0, 2).map(nm).join(', ')} · 지금 ${lv}레벨 ${pct()}%`, to: P.auto ? null : to }; }

  // ---- 길: 가까우면 게임의 길 찾기, 멀면 온 땅의 길 그물(world/ways.bin, tools/world/ways.py)을 따라 다음 마디까지
  const W = { b: null, st: 0, key: '', d: null, nx: null }, D8 = [[0, 1], [1, 1], [1, 0], [1, -1], [0, -1], [-1, -1], [-1, 0], [-1, 1]];
  function wSet(a) { const h = new Int16Array(a, 0, 6); W.ox = h[0]; W.oz = h[1]; W.nx_ = h[2]; W.nz = h[3]; W.T = h[4]; W.b = new Uint8Array(a, 12); W.key = ''; W.st = 2; L.at = -9; L.no = 0; }
  function wLoad() { if (W.st) return; W.st = 1; fetch(AV('world/ways.bin')).then(r => r.ok ? r.arrayBuffer() : Promise.reject()).then(wSet).catch(() => { W.st = 3; }); }
  const wi = (x, z) => { const a = Math.floor((x - W.ox) / W.T), b = Math.floor((z - W.oz) / W.T); return a < 0 || b < 0 || a >= W.nx_ || b >= W.nz ? -1 : b * W.nx_ + a; };
  const wAt = i => { const v = W.b[i * 3]; return [W.ox + i % W.nx_ * W.T + (v & 15) + 0.5, W.oz + Math.floor(i / W.nx_) * W.T + (v >> 4) + 0.5]; }, wOn = i => i >= 0 && W.b[i * 3 + 1] > 0;
  const wNear = (x, z, by) => { let b = -1, d = 1e9; const c = wi(x, z); if (c < 0) return -1; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const k = c + j * W.nx_ + i; if (k < 0 || k >= W.nx_ * W.nz || !wOn(k)) continue; const q = wAt(k), e = hyp(q[0] - x, q[1] - z) + (by ? by[k] : 0); if (e < d) { d = e; b = k; } } return b; };
  /* 끝에서 온 땅으로 거꾸로 잰 거리 (한 끝에 한 번). 아직 이른 땅을 지나는 길은 더 멀게 친다 */
  const wKey = (tx, tz) => { const e = wNear(tx, tz); return e < 0 ? '' : e + ':' + A.S.lv; };
  function* wFrom(tx, tz) { const key = wKey(tx, tz); if (!key) return 0; const e = parseInt(key), lv = A.S.lv; if (W.key === key) return 1; const n = W.nx_ * W.nz, D = new Float64Array(n).fill(1e9), N = new Int32Array(n).fill(-1), Z = A.WORLD.zones, hard = Z.map(z => z.k === 0 && z.lv > lv + 2 ? 2.2 : 1), H = [[0, e]]; D[e] = 0;
    const up = v => { H.push(v); let i = H.length - 1; while (i) { const p = i - 1 >> 1; if (H[p][0] <= H[i][0]) break; [H[p], H[i]] = [H[i], H[p]]; i = p; } }, pop = () => { const r = H[0], l = H.pop(); if (H.length) { H[0] = l; let i = 0; for (;;) { let c = i * 2 + 1; if (c >= H.length) break; if (c + 1 < H.length && H[c + 1][0] < H[c][0]) c++; if (H[i][0] <= H[c][0]) break; [H[c], H[i]] = [H[i], H[c]]; i = c; } } return r; };
    let it = 0; while (H.length) { if (!(++it & 31)) yield; const [c, i] = pop(); if (c > D[i]) continue; const a = wAt(i), m = W.b[i * 3 + 1]; for (let k = 0; k < 8; k++) if (m >> k & 1) { const j = i + D8[k][1] * W.nx_ + D8[k][0], b = wAt(j), q = c + hyp(a[0] - b[0], a[1] - b[1]) * (hard[W.b[j * 3 + 2] - 1] || 1); if (q < D[j]) { D[j] = q; N[j] = i; up([q, j]); } } }
    W.key = key; W.d = D; W.nx = N; return 1; }
  /* 여기서 끝까지: [점들, 끝까지 닿았나]. 길 찾기는 느린 폰에서 수십 ms가 걸려 그동안 화면이 멈칫했다. 그래서 조금씩 나누어 찾는다 (yield 한 번에 한 조각) */
  const NG = {}; let till = Infinity; function* find(x, z) { const go = A.pathJob(P.x, P.z, x, z, NG); if (!go) return null; for (let p; ;) { p = go(till); if (p !== undefined) return p; yield; } }
  function* seek(to) { const d = hyp(to.x - P.x, to.z - P.z); if (d < 44) { if (A.clearLine(P.x, P.z, to.x, to.z)) return [[[to.x, to.z]], 1]; const p = yield* find(to.x, to.z); if (p && p.length) return [p, 1]; yield; }
    if (W.st < 2) { wLoad(); return null; } if (W.st === 3 || !(yield* wFrom(to.x, to.z))) return null; let i = wNear(P.x, P.z, W.d); if (i < 0 || W.d[i] > 1e8) return null; const O = []; let x = P.x, z = P.z, s = 0, end = 0;
    for (let n = 0; n < 9; n++) { const q = wAt(i); s += hyp(q[0] - x, q[1] - z); [x, z] = q; O.push(i); if (W.nx[i] < 0) { end = 1; break; } if (s > 34) break; i = W.nx[i]; }
    for (let n = O.length - 1; n >= 0; n--) { yield; const q = wAt(O[n]), p = A.clearLine(P.x, P.z, q[0], q[1]) ? [q] : yield* find(q[0], q[1]); if (p && p.length) return [end && n === O.length - 1 && hyp(q[0] - to.x, q[1] - to.z) < 24 ? [...p, [to.x, to.z]] : p, 0]; } return null; }
  const way = to => { till = Infinity; for (const g = seek(to); ;) { const r = g.next(); if (r.done) return r.value; } };   /* 한 번에 끝까지 (시험) */
  /* 찾는 중인 것 하나 (J). 한 장에 SLICE ms까지만. 아직이면 undefined */
  const SLICE = 4; let J = null, jg = null; const job = (g, key) => { if (!J || J.key !== key) J = { g, key }; };
  function step() { const t0 = performance.now(); till = t0 + SLICE; do { const r = J.g.next(); if (r.done) { const v = r.value; J = null; return v || null; } } while (performance.now() < till); return undefined; }
  /* 떨어진 거리: 길 그물이 있으면 걸어야 하는 거리. 그물의 셈이 아직이면 곧게 잰 거리를 적고, 쉬는 사이에 셈한다 (jg) */
  const farOf = to => { const d = hyp(to.x - P.x, to.z - P.z); if (d > 44 && W.st === 2) { const k = wKey(to.x, to.z); if (k && W.key !== k) jg = to; else if (k) { const i = wNear(P.x, P.z, W.d); if (i >= 0 && W.d[i] < 1e8) { const q = wAt(i); return Math.max(d, W.d[i] + hyp(q[0] - P.x, q[1] - P.z)); } } } return d; };

  // ---- 땅에 놓이는 불빛. 선 하나는 {p: [[x, z, s] …], n 길이, h 지금 어디까지 왔나, a 밝기, off 사라지는 중}
  let jt = null; const L = { on: [], at: -9, k: 0, no: 0 }, GAP = 0.82, FAR = () => UI.pc ? 15 : 11;
  function round(pts) { let p = [[P.x, P.z], ...pts]; for (let n = 0; n < 2; n++) { if (p.length < 3) break; const o = [p[0]]; for (let i = 0; i < p.length - 1; i++) { const a = p[i], b = p[i + 1], d = hyp(a[0] - b[0], a[1] - b[1]), c = Math.min(0.25, 0.9 / (d || 1)); if (i) o.push([a[0] + (b[0] - a[0]) * c, a[1] + (b[1] - a[1]) * c]); if (i < p.length - 2) o.push([b[0] + (a[0] - b[0]) * c, b[1] + (a[1] - b[1]) * c]); } o.push(p[p.length - 1]); p = o; }
    let s = 0; return p.map((q, i) => { if (i) s += hyp(q[0] - p[i - 1][0], q[1] - p[i - 1][1]); return [q[0], q[1], s]; }); }
  const along = (l, s) => { const p = l.p; let i = l.i || 0; if (i >= p.length || p[i][2] > s) i = 0; while (i < p.length - 2 && p[i + 1][2] < s) i++; l.i = i; const a = p[i], b = p[Math.min(i + 1, p.length - 1)], k = b[2] > a[2] ? cl((s - a[2]) / (b[2] - a[2]), 0, 1) : 0; return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; };
  const wisp = { x: 0, z: 0, h: 1, a: 0, tr: [], on: 0, t: 0 };
  /* 찾는 일을 잇는다. 다 찾을 때까지 앞의 점선은 그대로 둔다. 길이 없으면 잠시 뒤에 다시 */
  function draft(to) { const w = step(); if (w === undefined) return; L.at = A.clock; if (!w) { L.no = W.st < 2 ? 0 : A.clock + 3; return; } const p = round(w[0]), n = p[p.length - 1][2]; const t0 = L.on.length ? null : A.clock; for (const l of L.on) l.off = 1; if (n > 0.5) L.on.push({ p, n, h: 0, a: 0, e: w[1], to: [to.x, to.z], t0 }); }
  /* 잡을 것이 조금 비켜섰으면 길을 새로 찾지 않고 점선의 끝만 옮긴다 */
  function bend(l, to) { const p = l.p, a = p[p.length - 2], e = p[p.length - 1]; if (!l.e || !a || hyp(e[0] - to.x, e[1] - to.z) > 8 || l.h > a[2] && hyp(a[0] - P.x, a[1] - P.z) > 8 || !A.clearLine(a[0], a[1], to.x, to.z)) return 0; l.n = a[2] + hyp(to.x - a[0], to.z - a[1]); p[p.length - 1] = [to.x, to.z, l.n]; l.to = [to.x, to.z]; if (l.h > l.n) l.h = l.n; if (l.cv) l.cv.clear(); return 1; }
  const quiet = () => { for (const l of L.on) l.off = 1; };
  function follow(dt) { const c = A.clock, to = G && !G.q ? G.to : null, far = to ? hyp(to.x - P.x, to.z - P.z) : 0, hide = !to || A.fighting() && !(G.k === 'tele') || P.auto || far < (to.m ? 2.6 : 2.2) || hid();
    let l = L.on.find(l => !l.off); if (hide) { quiet(); l = null; J = null; } else {
      if (l) { /* 온 만큼 지운다 */ let b = l.h, d = 1e9; for (let s = Math.max(0, l.h - 1); s < Math.min(l.n, l.h + 5); s += 0.25) { const q = along(l, s), e = hyp(q[0] - P.x, q[1] - P.z); if (e < d - 0.01) { d = e; b = s; } } l.h = b; l.d = d; }
      let mv = l ? hyp(l.to[0] - to.x, l.to[1] - to.z) : 0; if (to.m && mv > 1.2 && l.d < 6 && !J && c - L.at > 0.35) { L.at = c; if (bend(l, to)) mv = 0; }
      /* 새로 찾는 때: 갈 곳이 바뀌었거나, 점선에서 6m 넘게 벗어났거나, 점선이 다 되어 갈 때만 */
      if (!J && c - L.at > (l ? 0.7 : 0.35) && (c > L.no || !jt || hyp(jt.x - to.x, jt.z - to.z) > 4) && (!l || l.d > 6 || mv > (to.m ? 2.5 : 1) || !l.e && l.n - l.h < FAR() + 2 || l.n - l.h < 0.6)) { L.at = c; jt = to; job(seek(to), 'way'); }
      if (J) { if (J.key === 'way' && hyp(jt.x - to.x, jt.z - to.z) > 4) J = null; else if (J.key === 'way') draft(jt); } l = L.on.find(l => !l.off); }
    for (const q of L.on) q.a = q.off ? q.a - dt * 2.4 : Math.min(1, q.a + dt * 1.8); for (let i = L.on.length; i--;) if (L.on[i].off && L.on[i].a <= 0) L.on.splice(i, 1);
    /* 앞서 나는 불씨: 일곱 걸음 앞에서 기다리고, 다 오면 그 위에서 맴돈다 */
    if (!J && jg) { job(wFrom(jg.x, jg.z), 'net'); jg = null; } if (J && J.key === 'net') step();
    const w = wisp, on = l && !hide; w.a = cl(w.a + (on ? dt * 1.6 : -dt * 2.2), 0, 1); if (on) { const left = l.n - l.h, s = Math.min(l.n, l.h + 6.5), q = along(l, s), over = l.e && left < 6.5, o = c * 1.7, r = over ? 0.45 : 0.22, tx = (over ? to.x : q[0]) + Math.cos(o) * r, tz = (over ? to.z : q[1]) + Math.sin(o) * r, th = (over ? to.h || 1.6 : 1.15) + 0.13 * Math.sin(c * 2.3); if (!w.on || hyp(w.x - tx, w.z - tz) > 26) { const g = loren(); const near = g && hyp(g.x - P.x, g.z - P.z) < 14; w.x = near ? g.x : P.x; w.z = near ? g.z : P.z; w.h = 1.5; w.tr.length = 0; w.on = 1; }
      const k = 1 - Math.exp(-dt * 2.6); w.x += (tx - w.x) * k; w.z += (tz - w.z) * k; w.h += (th - w.h) * k; } else if (!w.a) w.on = 0;
    if ((w.t += dt) > 0.045) { w.t = 0; if (w.a) w.tr.unshift([w.x, w.z, w.h]); if (w.tr.length > 12 || !w.a) w.tr.length = Math.min(w.tr.length, w.a ? 12 : 0); } }
  let SPR = null; const sprites = () => SPR || (SPR = [snap(48, 48, y => { const g = y.createRadialGradient(24, 24, 0, 24, 24, 24); for (const [o, v] of [[0, 'rgba(255,208,140,.62)'], [0.22, 'rgba(255,176,92,.34)'], [0.55, 'rgba(226,120,44,.10)'], [1, 'rgba(190,80,20,0)']]) g.addColorStop(o, v); y.fillStyle = g; y.fillRect(0, 0, 48, 48); }), snap(24, 24, y => { const g = y.createRadialGradient(12, 12, 0, 12, 12, 12); for (const [o, v] of [[0, 'rgba(255,246,222,1)'], [0.3, 'rgba(255,214,146,.8)'], [1, 'rgba(240,140,56,0)']]) g.addColorStop(o, v); y.fillStyle = g; y.fillRect(0, 0, 24, 24); })]);
  const rnd = n => { const v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };
  /* 발자국 하나하나 (tools/ui/trail.py): 재로 찍힌 장화 자국이 왼발, 오른발로 이어진다. 보이지 않는 이가 앞서 걷는다: 발이 닿는 순간 달아올랐다가 식어 불씨만 남고,
     일곱 걸음 반마다 다음 이가 온다. 처음 길이 놓일 때는 그 첫걸음을 따라 하나씩 찍힌다. fn(x, z, 밝기, 번호, 길, 거리, 열 0~1, 발 ±1, 딛은 뒤 몇 초) */
  const WV = 3.3, WP = 9.02, heat = t => t < 0.09 ? t / 0.09 : Math.exp(-(t - 0.09) / 0.62);
  function dots(fn) { const c = A.clock, R = FAR(); for (const l of L.on) { if (l.a <= 0) continue; const end = l.n - (l.e ? 0.75 : 0), last = Math.floor(end / GAP); for (let i = Math.max(1, Math.ceil((l.h + 0.7) / GAP)), e = Math.min(last, Math.floor((l.h + R) / GAP)); i <= e; i++) { const s0 = i * GAP, s = l.e && i === last && i > 1 ? s0 - GAP * 0.93 : s0, u = s0 - l.h, up = l.t0 == null ? 9 : c - l.t0 - u / 7; if (up <= 0) continue;
      const q = along(l, s), p = along(l, Math.max(0, s - 0.35)), n = along(l, Math.min(l.n, s + 0.35)), dx = n[0] - p[0], dz = n[1] - p[1], d = hyp(dx, dz) || 1, o = i % 2 ? 1 : -1, w = o * (0.155 + 0.03 * rnd(i)), t = Math.min(((c * WV - s0) % WP + WP) % WP / WV, up), f = Math.min(1, (u - 0.5) / 0.9) * Math.min(1, (l.h + R - s0) / 3.5);
      fn(q[0] - dz / d * w + (rnd(i + 60) - 0.5) * 0.06, q[1] + dx / d * w + (rnd(i + 90) - 0.5) * 0.06, l.a * cl(f, 0, 1), i, l, Math.atan2(dz, dx) + o * 0.11 + (rnd(i + 30) - 0.5) * 0.12, heat(t), o, t); } } }
  /* 지붕이나 담 뒤로 지나는 점은 희미하게. 한 점에 한 번 묻고 2초 뒤에 다시 묻는다 (그림이 늦게 올 때) */
  const behind = (l, i, x, z) => { const M = l.cv || (l.cv = new Map()), q = M.get(i); if (q && A.clock < q[1]) return q[0]; const v = A.covered(x, z) ? 1 : 0; M.set(i, [v, A.clock + 2 + rnd(i)]); return v; };
  const off = (X, Y, r) => X < A.cam.x - r || X > A.cam.x + A.VW + r || Y < A.cam.y - r || Y > A.cam.y + A.VH + r;
  /* 땅 위, 사람들 발밑 (g 는 게임 점 단위). 재는 그대로 덮고, 불씨와 열은 빛으로 더한다. 달아오른 발은 둘레의 땅을 잠깐 비추고 불티가 두엇 오른다 */
  const TR = { n: 24, w: 74, h: 38, px: 64, im: null }; const trail = () => { if (!TR.im) { TR.im = new Image(); TR.im.src = AV('ui/guide/trail.webp'); } return TR.im.complete && TR.im.naturalWidth ? TR.im : null; };
  function ground(g) { if (!L.on.length) return; const im = trail(); if (!im) return; const [H, C] = sprites(), nl = A.NL, dw = TR.w / TR.px * PPM, dh = TR.h / TR.px * PPM, hot = []; g.save(); g.imageSmoothingEnabled = true;
    dots((x, z, a, i, l, an, h, o, t) => { const X = sx(x), Y = sy(z); if (off(X, Y, dw)) return; if (behind(l, i, x, z)) a *= 0.2; const k = (Math.round(an / 6.28319 * TR.n) % TR.n + TR.n) % TR.n * TR.w, r = (o > 0 ? 0 : 1) + (i % 4 > 1 ? 2 : 0); hot.push([X, Y, a, k, r, h, i, t]); g.globalAlpha = a * 0.9; g.drawImage(im, k, r * TR.h, TR.w, TR.h, X - dw / 2, Y - dh / 2, dw, dh); });
    g.globalCompositeOperation = 'lighter'; for (const [X, Y, a, k, r, h, i, t] of hot) { const m = 0.82 + 0.12 * Math.sin(A.clock * 2.3 + i * 1.9) + 0.2 * h; { const q = 0.62 * PPM; g.globalAlpha = a * (0.13 + 0.3 * h) * (1 - 0.35 * nl); g.drawImage(H, X - q, Y - q * SP, 2 * q, 2 * q * SP); } g.globalAlpha = cl(a * m, 0, 1); g.drawImage(im, k, (r + 4) * TR.h, TR.w, TR.h, X - dw / 2, Y - dh / 2, dw, dh); if (h < 0.03) continue;
      g.globalAlpha = cl(a * h * 0.9, 0, 1); g.drawImage(im, k, (r + 8) * TR.h, TR.w, TR.h, X - dw / 2, Y - dh / 2, dw, dh);
      for (let n = 0; n < 3; n++) { const v = (t - 0.05 * n) / (0.7 + 0.5 * rnd(i * 3 + n)); if (v <= 0 || v >= 1) continue; const b = rnd(i * 5 + n * 7), q = (0.022 + 0.016 * rnd(i + n * 11)) * PPM * (1 - 0.5 * v); g.globalAlpha = a * (1 - v) * 0.9; g.drawImage(C, X + ((b - 0.5) * 0.34 + 0.07 * Math.sin(v * 5 + b * 6)) * PPM - q, Y - (0.05 + 0.5 * v * (0.6 + 0.6 * b)) * PPM - q, 2 * q, 2 * q); } }
    g.restore(); }
  /* 사람과 나무 앞: 앞서 나는 불씨 */
  function top(g) { const w = wisp; if (w.a <= 0) return; const X = sx(w.x), Y = sy(w.z, w.h); if (off(X, Y, 60)) return; const [H, C] = sprites(), f = 0.9 + 0.1 * Math.sin(A.clock * 9.3) * Math.sin(A.clock * 5.1); g.save(); g.globalCompositeOperation = 'lighter'; g.imageSmoothingEnabled = true;
    for (let i = w.tr.length; i--;) { const q = w.tr[i], k = 1 - i / 12, r = 0.07 * k * PPM; g.globalAlpha = w.a * k * k * 0.5; const x = sx(q[0]), y = sy(q[1], q[2]); g.drawImage(C, x - r, y - r, 2 * r, 2 * r); }
    { const r = 0.55 * PPM, y = sy(w.z, 0); g.globalAlpha = w.a * 0.35; g.drawImage(H, X - r, y - r * SP, 2 * r, 2 * r * SP); } let r = 0.36 * PPM * f; g.globalAlpha = w.a * 0.9; g.drawImage(H, X - r, Y - r, 2 * r, 2 * r); r = 0.115 * PPM; g.globalAlpha = w.a; g.drawImage(C, X - r, Y - r, 2 * r, 2 * r); g.restore(); }
  /* 밤에는 불빛이 어둠을 조금씩 걷는다 */
  function lit(push) { let n = 0; dots((x, z, a, i, l, an, h) => { if (a > 0.05 && i % 2 && n < 14) { n++; push([sx(x), sy(z), (0.95 + 0.35 * h) * PPM, 3, (0.72 + 0.28 * h) * a]); } }); if (wisp.a > 0.02) push([sx(wisp.x), sy(wisp.z), 1.9 * PPM, 0.001, 0.62 * wisp.a]); }

  // ---- 때마다
  const hid = () => A.hidden() || A.WM.on, clear = () => { hush(); Q.length = 0; quiet(); light(null); gl.classList.remove('on'); G = null; };
  function hello() { const m = mem(); if (m.s.hi || m.s.hi3) return; const S = A.S; if (S.lv >= 2) { for (const k of S.lv > 4 ? ['fight', 'loot', 'auto'] : S.lv > 2 ? ['fight', 'loot'] : []) m.d[k] = 1; tell('hi3'); return; } m.s.hi = m.s.hi2 = 1; keep(); Q.push({ k: 'hi', t: SAY.hi }, { k: 'hi2', t: SAY.hi2, b: [['길을 일러 주시오', () => { m.ok = 1; }, 1], ['혼자 해 보겠소', () => { m.no = 1; keep(); Q.length = 0; A.setOff(1); Q.push({ k: 'no', t: SAY.no }); }]] }); }
  // 양피지보다 글이 먼저 뜨지 않게, 창에 쓰는 그림이 모두 온 뒤에 말을 꺼낸다. 오지 않는 그림은 6초까지만 기다린다
  let pap = null; const ready = () => { if (!pap) { const s = document.body.classList.contains('pc') ? '' : '_s'; pap = { t: performance.now(), L: ['paper' + s, 'strap' + s, 'tail', 'tag', 'tagr', 'loren'].map(n => { const i = new Image(); i.src = AV('ui/guide/' + n + '.webp'); return i; }) }; }
    if (pap.ok) return true; if (pap.L.some(i => i.complete === false) && performance.now() - pap.t < 6000) return false; pap.ok = 1; setTimeout(() => { pap.L = null; }, 9000); return true; };
  function tick(dt) { const S = A.S; if (!S.ch) return; if (S.lv >= LAST) { if (mem().s.hi || mem().s.hi3) tell('bye'); }
    const stop = A.off || S.lv >= LAST; follow(dt); if (talk) { if (A.clock > talk.end || hid() || inDlg() || talk.b && hyp(P.x - talk.x, P.z - talk.z) > 9) hush(); else place(); }   /* 창이 열려 있는 동안에는 말하지 않는다: 창을 가린다. 묻는 말에 답하지 않고 갈 길을 가면 길을 일러 달라는 것으로 친다 */
    if (hid()) { gl.classList.remove('on'); light(null); return; }
    if (!ready()) return;
    if (stop) { quiet(); light(null); gl.classList.remove('on'); G = null; if (!talk && Q.length) show(Q.shift()); return; }
    if ((tk += dt) >= 0.35) { tk = 0; hello();
      const wait = talk && talk.b || Q.some(q => q.b) || Q.some(q => q.k === 'hi'), n = wait ? null : goal(); if (S.lv === 14 || S.lv === 15) tell('pvp'); if (S.lv >= 16 && S.lv < 18) tell('pvp2');
      if (!n) { G = null; gl.classList.remove('on'); light(null); } else { const nu = !G || G.k !== n.k; G = n; if (nu) { gl.classList.remove('new'); void gl.offsetWidth; gl.classList.add('new'); if (n.k) tell(n.k); }
        gl.classList.add('on'); const sm = gl.querySelector('small'), t = n.s ? `지금 할 일 · ${n.s}` : '지금 할 일', p = gl.querySelector('p'); if (sm.textContent !== t) sm.textContent = t; if (p.textContent !== n.t) p.textContent = n.t; light(n.el || null);
        const f = n.to && !n.q && !A.fighting() && !P.auto ? farOf(n.to) : 0, e = gl.querySelector('i'), ft = f > 3 ? Math.round(f) + ' m' : ''; if (e.textContent !== ft) e.textContent = ft; } }
    if (!talk && Q.length && !inDlg() && !$('zban').classList.contains('on')) show(Q.shift()); }
  window.GU = { tick, ground, top, lit, clear, get goal() { return G; }, get lines() { return L.on; }, SAY, GO, W, wSet, tell, wisp, look: goal, way, mem, get said() { return talk ? [talk, ...Q] : Q; } };
};

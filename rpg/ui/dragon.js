/* The interface "흑룡의 비늘": arranges the pieces of the HUD for dragon.css. Loaded only when UI_DRAGON is 1 (index.html).
   Every button keeps its own element and handler; pieces are moved, not made anew. The page lends a few values through window.DGB. */
(function () { 'use strict';
const D = document, B = D.body, q = (s, r) => (r || D).querySelector(s), qa = (s, r) => [...(r || D).querySelectorAll(s)], el = (c, h, t) => { const e = D.createElement(t || 'div'); e.className = c; if (h) e.innerHTML = h; return e; };
D.documentElement.classList.add('dg');   /* off when the sheet or this script had to be asked for twice */
const pc = () => B.classList.contains('pc'), hud = q('#hud'), bars = q('.bars', hud), act = q('.act', hud);

// ---- the hero's name above the armour line
const nm = el('dgn stroke', '', 'span'); bars.prepend(nm);
const name = () => { const n = window.DGB ? DGB.nm() : ''; if (n && nm.textContent !== n) nm.textContent = n; }; setInterval(name, 1500); setTimeout(name, 60);

// ---- health and mana. The filled part slides under the mask of the groove and its picture slides back by as much, so the flame stands still while its end moves
const wing = el('dgwing'); act.append(wing);
const FL = ['hp', 'mp'].map(k => { const b = q('.bar.' + k, bars), src = b.firstElementChild, G = el('dgv', '<div class="dgc"><div class="dgi"><div class="dgw2"></div></div><i class="dge"></i><i class="dge fl"></i></div>'), F = el('dgf'); b.prepend(F, G); return { k, b, src, c: q('.dgc', G), i: q('.dgi', G), e: q('.dge.fl', G), v: -1, r: 0 }; });
/* on a phone the left end of the groove lies behind the portrait's ring: what is left of the health is laid out over the part that can be seen, so the last drop still shows */
const HID = { hp: 9, mp: 6 }, shown = (v, k, p) => p || v < 0.2 ? v : HID[k] + v * (100 - HID[k]) / 100;
function fill(o, force) { const v = Math.max(0, Math.min(100, parseFloat(o.src.style.width) || 0)), r = pc() && o.k === 'hp' ? -1 : 1; if (v === o.v && r === o.r && !force) return;
  if (o.v - v > 0.7 && r === o.r && o.e.animate) o.e.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 700, easing: 'ease-out' });
  o.v = v; o.r = r; const d = r * (100 - shown(v, o.k, pc())); o.c.style.transform = 'translateX(' + -d + '%)'; o.i.style.transform = 'translateX(' + d + '%)'; o.b.classList.toggle('full', v > 99.6); o.b.classList.toggle('none', v < 0.2); o.b.classList.toggle('least', v < 40); }
FL.forEach(o => { new MutationObserver(() => fill(o)).observe(o.src, { attributes: true, attributeFilter: ['style'] }); });

// ---- the row of menus: on the phone four stand at the top, the others in the fold the last one opens
const menu = q('.menu', hud), fold = el('dgm'), ib = qa('.ib', menu), burger = q('.burger', menu), KEY = { bag: 'I', settings: 'O', skills: 'K' };
ib.forEach((b, i) => { b.style.order = i; if (KEY[b.dataset.open]) b.dataset.k = KEY[b.dataset.open]; }); burger.style.order = 20;
menu.insertBefore(fold, burger); ib.filter(b => !/^(guild|bag|skills)$/.test(b.dataset.open)).forEach(b => fold.append(b)); burger.setAttribute('aria-label', '메뉴 더 보기');
burger.addEventListener('click', e => { if (pc()) return; e.stopImmediatePropagation(); fold.classList.toggle('on'); }, true); fold.addEventListener('click', () => fold.classList.remove('on'));
D.addEventListener('pointerdown', e => { if (fold.classList.contains('on') && !menu.contains(e.target)) fold.classList.remove('on'); }, true);

// ---- the hour stands beside the name of the place
{ const h = q('.mini header', hud), t = q('#todT'); if (h && t) h.insertBefore(t, h.lastElementChild); }

// ---- PC and phone: the bars belong to the dragon at the foot of the screen or to the portrait
function place() { const p = pc(); if (p) wing.append(FL[0].b, FL[1].b); else nm.after(FL[0].b, FL[1].b); FL.forEach(o => { o.b.classList.toggle('rev', p && o.k === 'hp'); fill(o, 1); }); fold.classList.remove('on'); dlg(); }
let was = pc(); new MutationObserver(() => { if (pc() !== was) { was = pc(); place(); } }).observe(B, { attributes: true, attributeFilter: ['class'] });

// ---- the bag of the PC: tabs, purse and weight, and the facts of an item in lines
const TABS = [['', '전체'], ['eq', '장비'], ['use', '소비'], ['mat', '재료']], box = q('#dlg'), fmt = n => Math.floor(n).toLocaleString('en-US'); let tab = '';
const sidOf = c => (c.dataset.a || '').slice(4);
function sift(bs) { qa('.dgt button', bs).forEach(b => b.classList.toggle('on', b.dataset.t === tab)); for (const c of qa('.grid .cell', bs)) { const it = tab && c.dataset.a ? DGB.item(sidOf(c)) : null; c.classList.toggle('dgx', !!tab && !(it && it.g === tab)); } }
function facts(pp) { const b = q('b', pp), h = q('p.hint', pp), sel = DGB.sel(), it = DGB.item(sel); if (!b || !h || !it || q('.dgh', pp)) return;
  const kind = [], rows = [], text = [], esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;'), row = (a, v) => rows.push('<div class="dgr"><span>' + esc(a) + '</span><b>' + esc(v) + '</b></div>');
  if (it.g !== 'eq') { const m = h.innerHTML.match(/^(?:([\s\S]*)(?: · |<br>))?무게 ([\d.]+)$/); kind.push(it.k); if (m) { if (m[1]) text.push(m[1]); row('무게', m[2]); } else text.push(h.innerHTML); }
  else for (const line of h.innerHTML.split(/<br\s*\/?>/)) { const w = el('', line); for (const t of w.textContent.split(' · ')) { const s = t.trim(), m = s.match(/^(\D{1,14}?)\s?((?:Lv)?[+−-]?\d[\d.,~]*%?)$/) || s.match(/^(재질) (.+)$/); if (!s) continue;
      if (m && !/[(（]/.test(s)) for (const u of [m]) row(u[1] === '안전' ? '안전 강화' : u[1], u[2]); else if (/직업|전용$/.test(s) || !kind.length && !/\d/.test(s)) kind.push(s); else if (/, /.test(s) && !/[(（]/.test(s)) s.split(', ').forEach(x => { const y = x.match(/^(.+?)\s?([+−-]?\d[\d.,]*%?)$/); y ? row(y[1], y[2]) : text.push(esc(x)); }); else text.push(esc(s)); } }
  const H = el('dgh', it.ic + '<span></span>'), S = q('span', H), sm = el('', '', 'small'); sm.textContent = kind.join(' · '); b.before(H); S.append(b, sm); H.after(el('dgl')); if (rows.length) h.before(el('dgrs', rows.join(''))); if (text.length) h.innerHTML = text.join('<br>'); else h.remove(); }
// the list of values and the bag show whole rows only: every row is a multiple of one height, the part in view ends where a row ends, and an arrow below tells of rows further on
function whole(cw) { const k = q('.kv', cw), G = q('.bs .grid', cw); if (k && k.firstElementChild && !q('.dgd', cw) && k.scrollHeight > k.clientHeight + 1) { const H = k.clientHeight, h = k.firstElementChild.offsetHeight, n = Math.floor((H - 13) / h), R = [...k.children].map(r => r.classList.contains('s6') ? 2 : Math.max(1, Math.round(r.offsetHeight / h)));
    if (h && n > 1) { [...k.children].forEach((r, i) => { r.style.height = R[i] * h + 'px'; }); k.dataset.whole = 1; if (R.reduce((a, b) => a + b) * h > H) { const cut = () => { let y = 0, a = 0; for (const r of R) { if (y + 1 >= k.scrollTop) { if (a + r > n) break; a += r; } y += r * h; } k.style.maxHeight = a * h + 'px'; }; let tm = 0; cut(); const d = el('dgd', '', 'i'); k.after(d); const s = () => { clearTimeout(tm); tm = setTimeout(cut, 140); d.classList.toggle('up', k.scrollTop + k.clientHeight > k.scrollHeight - h / 2); }; k.addEventListener('scroll', s, { passive: true }); s(); d.addEventListener('click', () => { k.scrollTop = d.classList.contains('up') ? 0 : k.scrollTop + k.clientHeight; }); } } }
  if (G && !pc() && G.scrollHeight > G.clientHeight + 1) { const c = G.firstElementChild, h = c ? c.offsetHeight + 3 : 0, n = h ? Math.floor((G.clientHeight + 3) / h) : 0; if (n > 1) G.style.maxHeight = n * h - 3 + 'px'; } }
// a window too low for the whole bag: it keeps as many full rows as stand above the lower edge of the screen, and above the dock and the mana bar where it reaches over them (five rows, never under three; the others are
// scrolled to). When three are still too tall it moves up by what is missing. Where all five have their room nothing is set
let gy = 0;   /* how far the bag is scrolled: the page puts a redrawn grid back while it still has five rows, which can be too little */
function low(bs, y0) { const G = q('.grid', bs); if (y0 == null) y0 = G.scrollTop; delete bs.dataset.rows; bs.style.top = ''; const r = bs.getBoundingClientRect(), k = r.width / bs.offsetWidth; if (!k) return; let y = innerHeight, top = r.top;
  for (const e of [act, FL[1].b]) { const a = e.getBoundingClientRect(); if (a.height && a.left < r.right && a.right > r.left + 6) y = Math.min(y, a.top - 4); }
  const need = (r.bottom - y) / k; if (need > 0) { const n = Math.max(3, 5 - Math.ceil(need / 53)), over = need - (5 - n) * 53; bs.dataset.rows = n; bs.style.setProperty('--rows', n); if (over > 0) { top = Math.max(4, r.top - over * k); bs.style.top = top + 'px'; } G.scrollTop = y0; }
  if (!G.dataset.gy) { G.dataset.gy = 1; G.addEventListener('scroll', () => { gy = G.scrollTop; }, { passive: true }); }
  bs.style.setProperty('--ipm', Math.max(150, Math.min(420, (innerHeight - 6 - top) / k - 96)) + 'px'); }
const again = () => { const bs = pc() && q('.modal.clear.on .bs'); if (bs) low(bs); }; addEventListener('resize', () => setTimeout(again, 60)); new MutationObserver(again).observe(D.documentElement, { attributes: true, attributeFilter: ['style'] });
function dlg() { const cw = q('.cw', box); if (!cw || !window.DGB) return; const bs = q('.bs', cw), x = q('.x', cw), pp = q('.ipop', bs); if (!bs) return;
  if (!pc()) { if (x.parentNode !== cw) cw.append(x); whole(cw); return; }
  const y = q('.grid', bs).scrollTop, y0 = y > 0 ? Math.max(y, gy) : 0;
  if (!q('.dgt', bs)) { bs.append(x); const n = q('header span', bs); n.textContent = n.textContent.split(' · ')[0];
    const T = el('dgt', TABS.map(t => '<button type="button" data-t="' + t[0] + '"><span>' + t[1] + '</span></button>').join('')); T.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; tab = b.dataset.t; sift(bs); q('.grid', bs).scrollTop = 0; }); q('.grid', bs).before(T);
    const v = DGB.purse(), F = el('dgft', '<img src="' + (q('.cur .pcoin', hud) || {}).src + '" alt="루엔" title="루엔" draggable="false"><b>' + fmt(v.gold) + '</b>' + (v.wt ? '<span class="w' + v.wt[2] + '" title="소지 무게">무게 <b>' + fmt(v.wt[0]) + ' / ' + fmt(v.wt[1]) + '</b></span>' : '')); bs.append(F); }
  sift(bs); low(bs, y0); whole(cw); if (pp) facts(pp); }
new MutationObserver(dlg).observe(box, { childList: true });

// ---- the phone's party: columns and rows for the room between the effects, the stick and the hero. Members who find none are counted in the last cell, which opens and closes the list
const qb = q('#qBody', hud), qp = q('.qp', hud), pets = q('#petHud', hud), joy = q('#joy'), root = D.documentElement; let wide = false;
const uOf = k => parseFloat(root.style.getPropertyValue(k)) || 1, WID = [0, 170, 226, 326, 372];
function party() { const l = q('.pt-l', qb); if (!l) return; const M = qa('.pt-m', l), n = M.length, old = q('.dgmore', l); if (old) old.remove(); M.forEach(m => m.classList.remove('dgx')); l.classList.remove('low'); l.style.width = l.style.gridTemplateColumns = ''; if (pc() || !n) return;
  const t = uOf('--ut') * 1.3333, u = uOf('--uj'), top = parseFloat(qp.style.top) || 0, foot = Math.min(innerHeight - 22 - 136 * u, Math.max(innerHeight / 2 - 8, top + 118 * t)),   /* the quarter of the stick stays free where three rows fit above it */ room = (foot - top) / t - 25 + (pets.childElementCount ? 3 : 0), far = (innerWidth / 2 - 24) / t - 12;
  const fits = c => c < 3 || far >= c * 94 - 5, rows = h => Math.max(1, Math.floor((room + 3) / (h + 3))); let c = n < 3 ? 1 : n < 7 ? 2 : 3, low = n > 4; while (c > 2 && !fits(c)) c--;
  while (c * rows(low ? 25 : 28) < n && c < 4 && fits(c + 1)) c++; if (!low && c * rows(28) < n) low = true;
  const cap = c * rows(low ? 25 : 28), more = n > cap; if (!more) wide = false; if (more && wide) c = 4;
  if (more) { const b = el('dgmore tap', wide ? '<b>−</b>접기' : '<b>+' + (n - cap + 1) + '명</b>펴기', 'button'); b.type = 'button'; b.addEventListener('click', e => { e.stopPropagation(); wide = !wide; party(); }); l.append(b); if (!wide) M.slice(cap - 1).forEach(m => m.classList.add('dgx')); }
  l.classList.toggle('low', low); l.style.width = (c < 3 ? WID[c] : Math.min(WID[c], far)) + 'px'; l.style.gridTemplateColumns = 'repeat(' + c + ', minmax(0, 1fr))'; }
new MutationObserver(party).observe(qb, { childList: true }); new MutationObserver(party).observe(qp, { attributes: true, attributeFilter: ['style'] }); new MutationObserver(party).observe(root, { attributes: true, attributeFilter: ['style'] }); addEventListener('resize', () => setTimeout(party, 60));

// ---- the phone at rest: the ground behind the chat goes six seconds after the last line and is back with the next one; the stick is pale while no finger is on it
{ const lg = q('#log'), ch = lg.closest('.chat'), kn = q('#knob'); let h = 0; const wake = () => { ch.classList.remove('rest'); clearTimeout(h); h = setTimeout(() => ch.classList.add('rest'), 6000); }; new MutationObserver(wake).observe(lg, { childList: true }); wake();
  const st = () => joy.classList.toggle('rest', !kn.style.transform); new MutationObserver(st).observe(kn, { attributes: true, attributeFilter: ['style'] }); st(); }

// ---- the cells of the dock: each canvas holds as many pixels as the screen shows of it, and is painted again when that number changes (window, 인터페이스 크기, PC or phone)
// The auto and loot cells show a painted picture on a canvas of their own (dgp)
const ver = (D.currentScript && D.currentScript.src.split('?')[1]) || ''; for (const [id, f] of [['bAuto', 'skill_auto'], ['bLoot', 'a_c_gold']]) { const b = q('#' + id), c = el('dgp', '', 'canvas'), im = new Image(); c.width = c.height = 1; q('canvas', b).after(c); im.onload = () => { c.pic = im; c.width = c.height = 1; fitSoon(); }; im.src = 'icons/' + f + '.webp?' + ver; }
let fitN = 0; const cvs = qa('button.rb > canvas', act);
function fit() { fitN = 0; const W = cvs.map(c => Math.round(c.getBoundingClientRect().width * (devicePixelRatio || 1))); let n = 0; cvs.forEach((c, i) => { const w = W[i]; if (!w || w === c.width) return; c.width = c.height = w; n++; if (c.pic) DGB.pic(c.getContext('2d'), c.pic, w); }); if (n) DGB.paint(); }
const fitSoon = () => { if (!fitN) fitN = setTimeout(fit, 90); }; addEventListener('resize', fitSoon); new MutationObserver(fitSoon).observe(root, { attributes: true, attributeFilter: ['style'] }); new MutationObserver(fitSoon).observe(B, { attributes: true, attributeFilter: ['class'] }); new MutationObserver(fit).observe(q('#bLoot'), { attributes: true, attributeFilter: ['class'] }); fitSoon();

place(); party(); window.DGU = { place, dlg, fill: () => FL.forEach(o => fill(o, 1)) };
})();

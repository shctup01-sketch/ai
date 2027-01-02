'use strict';
/* The control room's screen. It only shows what /admin/api says and sends the few changes an owner may make. */
(() => {
const $ = i => document.getElementById(i);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = n => Math.round(n || 0).toLocaleString('en-US');
/* big 루엔 amounts in the units people say: 만 · 억 */
const won = n => { const a = Math.abs(n || 0), s = n < 0 ? '-' : ''; return a >= 1e8 ? s + (a / 1e8).toFixed(a >= 1e9 ? 1 : 2) + '억' : a >= 1e4 ? s + num(a / 1e4) + '만' : s + num(a); };
const KST = 9 * 3600e3, DAY = 86400e3, WD = ['일', '월', '화', '수', '목', '금', '토'];
const p2 = n => String(n).padStart(2, '0');
const kst = t => new Date(t + KST);   /* read with getUTC*: the server keeps Korean time */
const hm = t => { const d = kst(t); return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()); };
const when = t => { if (!t) return '-'; const d = kst(t); return `${d.getUTCMonth() + 1}/${d.getUTCDate()} (${WD[d.getUTCDay()]}) ${hm(t)}`; };
const dayLabel = day => { const d = new Date(day * DAY); return `${d.getUTCMonth() + 1}/${d.getUTCDate()} (${WD[d.getUTCDay()]})`; };
const SC = ['g', 'y', 'r'], SN = ['정상', '주의', '위험'];
const pill = (s, t) => `<span class="pill ${s}">${esc(t)}</span>`;
const TABS = [['home', '한눈에'], ['drop', '드랍 현황', 'drops'], ['odrop', '몬스터 드랍'], ['oregen', '사냥터 몬스터'], ['olegend', '전설급'], ['olbook', '전설 기술서'], ['oshop', '상점 값'], ['ocraft', '제작'], ['oitem', '아이템 능력치'], ['omob', '몬스터 능력치'], ['ocodex', '백과사전'], ['ochg', '바꾼 것'], ['boss', '보스', 'boss'], ['skill', '스킬'], ['econ', '경제', 'economy'], ['people', '접속자', 'people'], ['watch', '이상 징후', 'alerts'], ['invite', '초대 코드'], ['trial', '시험 운영'], ['pay', '결제·설정', 'pay'], ['access', '관리자']];
/* the pages by what one comes for: each group has its own row */
const GROUPS = [['드랍과 상점', ['drop', 'odrop', 'olegend', 'olbook', 'oregen', 'oshop', 'ocraft']], ['아이템과 몬스터', ['oitem', 'omob', 'skill', 'ocodex', 'boss']], ['사람과 경제', ['home', 'people', 'econ', 'watch', 'invite']], ['설정', ['ochg', 'trial', 'pay', 'access']]], last = {};
const GO = { pay: 'pay', drops: 'drop', alerts: 'watch', boss: 'boss', economy: 'econ', people: 'people', server: 'people' };
const ROLE = { owner: '총괄', operator: '운영자', viewer: '보기 전용' };
const ERR = { bad_login: '아이디, 비밀번호 또는 인증 숫자가 맞지 않아요.', locked: '여러 번 틀려서 잠시 잠겼어요. 1분 뒤에 다시 해 주세요.', slow_down: '너무 빨리 여러 번 시도했어요. 잠시 뒤에 다시 해 주세요.', need_code: '인증 앱의 숫자 6자리를 넣어 주세요.', role: '이 일을 할 권한이 없어요.', bad_input: '입력한 값을 다시 확인해 주세요.', id_taken: '이미 있는 아이디예요.', event_exists: '이미 예약됐거나 진행 중인 이벤트가 있어요. 먼저 끄고 다시 해 주세요.', forbidden: '요청이 막혔어요. 화면을 새로 고쳐 주세요.', off: '운영실이 꺼져 있어요.' };
Object.assign(ERR, { no_acc: '그런 게임 계정이 없어요.', last_owner: '마지막 남은 주인 계정은 지울 수 없어요.', bad_pw: '지금 비밀번호가 맞지 않아요. (5번 틀리면 모든 기기에서 로그아웃돼요)', self: '자기 자신은 지울 수 없어요.', no_admin: '그런 관리자가 없어요.', locked: '여러 번 틀려서 잠시 잠겼어요. 조금 뒤에 다시 해 주세요.' });
Object.assign(ERR, { off: '이 서버에서는 스킬 설정을 쓸 수 없어요.', lbook: '전설 기술서 목록에 있는 책이에요. 전설 기술서 화면에서 먼저 빼 주세요.' });
const say = e => ERR[e] || '잘 안 됐어요. 잠시 뒤에 다시 해 주세요.';

let me = null, lights = {}, D = null, pendAdj = {}, dur = 'week', evMult = 1.5, evHours = 48, timer = 0, dlgDo = null;

async function api(m, p, body) {
  const r = await fetch('/admin/api/' + p, { method: m, credentials: 'same-origin', headers: m === 'GET' ? {} : { 'content-type': 'application/json', 'x-requested-with': 'draen-admin' }, body: body ? JSON.stringify(body) : undefined });
  let j = null; try { j = await r.json(); } catch (e) { }
  if (r.status === 401 && p !== 'login') { showLogin(); throw new Error('login'); }
  if (!r.ok) { const e = new Error((j && j.err) || 'server'); e.wait = j && j.wait; e.more = j; throw e; }
  return j || {};
}
let tt; const toast = m => { const t = $('toast'); t.textContent = m; t.hidden = false; clearTimeout(tt); tt = setTimeout(() => { t.hidden = true; }, 4000); };
const confirmBox = (title, lines, note, yes, fn) => { $('dlgh').textContent = title; $('dlglist').innerHTML = lines.map(l => `<li>${esc(l)}</li>`).join(''); $('dlgnote').textContent = note || ''; $('yes').textContent = yes || '적용하기'; dlgDo = fn; $('dlg').showModal(); };

/* ---- login */
function showLogin() { clearInterval(timer); me = null; $('app').hidden = true; $('login').hidden = false; $('lpw').value = ''; $('lcode').value = ''; $('enroll').hidden = true; $('lcl').hidden = true; $('lerr').textContent = ''; }
$('lf').addEventListener('submit', async ev => {
  ev.preventDefault(); $('lerr').textContent = ''; const b = { id: $('lid').value.trim().toLowerCase(), pw: $('lpw').value, code: $('lcode').value.trim() };
  try { const r = await api('POST', 'login', b);
    if (r.enroll) { $('ekey').textContent = r.enroll.secret.replace(/(.{4})/g, '$1 ').trim(); $('enroll').hidden = false; $('lcl').hidden = false; $('lcode').focus(); return; }
    $('login').hidden = true; start();
  } catch (e) { if (e.message === 'need_code') { $('lcl').hidden = false; $('lcode').focus(); } $('lerr').textContent = e.message === 'bad_login' && $('lcl').hidden ? '아이디 또는 비밀번호가 맞지 않아요.' : say(e.message); }
});
$('out').addEventListener('click', async () => { try { await api('POST', 'logout', {}); } catch (e) { } showLogin(); });

/* ---- the control room as an app, on the phone's home screen or on a PC. Chrome hands over its install prompt; elsewhere the card says where the menu is */
{ const app = matchMedia('(display-mode: standalone)').matches || navigator.standalone, ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1); let ev = null;
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
  const ph = ios || /Android/.test(navigator.userAgent); $('inst').hidden = app; if (!ph) $('instgo').textContent = 'PC에 어플로 설치하기';
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); ev = e; $('inst').hidden = false; });
  addEventListener('appinstalled', () => { ev = null; $('inst').hidden = true; toast(ph ? '설치했어요. 홈 화면의 "드라엔 운영실"을 누르면 바로 열려요.' : '설치했어요. 시작 메뉴의 "드라엔 운영실"을 누르면 바로 열려요.'); });
  $('instgo').addEventListener('click', async () => { if (ev) { const e = ev; ev = null; e.prompt(); await e.userChoice; return; }
    $('insth').textContent = ios ? '사파리 아래쪽의 공유 단추를 누르고 "홈 화면에 추가"를 고르세요.' : !ph ? '크롬이나 엣지로 열고, 주소 칸 오른쪽 끝의 설치 그림을 누르세요. 보이지 않으면 이미 설치되어 있는 거예요. 시작 메뉴에서 "드라엔 운영실"을 찾아보세요.' : '브라우저 오른쪽 위(또는 아래)의 메뉴를 열고 "홈 화면에 추가" 또는 "앱 설치"를 누르세요.'; $('insth').hidden = false; }); }

/* ---- tabs */
const lit = s => s != null ? `<s style="background:var(--${SC[s]})" title="${SN[s]}"></s>` : '', lightOf = k => { const l = (TABS.find(t => t[0] === k) || [])[2]; return l && lights[l] != null ? lights[l] : null; };
function tabs() { const k = cur(), G = GROUPS.find(g => g[1].includes(k)) || GROUPS[0]; last[G[0]] = k;
  $('grp').innerHTML = GROUPS.map(g => { const L = g[1].map(lightOf).filter(s => s != null), s = L.length ? Math.max(...L) : 0; return `<a href="#${last[g[0]] || g[1][0]}"${g === G ? ' aria-current="true"' : ''}>${s ? lit(s) : ''}${g[0]}</a>`; }).join('');   /* a group shows a light only when something in it wants looking at */
  $('tabs').innerHTML = G[1].map(k => `<a href="#${k}" data-k="${k}">${lit(lightOf(k))}${TABS.find(t => t[0] === k)[1]}</a>`).join(''); mark(); }
const cur = () => { const k = location.hash.slice(1); return TABS.some(t => t[0] === k) ? k : 'home'; };
function mark() { const k = cur(); document.querySelectorAll('#tabs a').forEach(a => a.dataset.k === k ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); const c = document.querySelector('#tabs a[aria-current]'); if (c) { const t = $('tabs'); t.scrollLeft += c.getBoundingClientRect().left - t.getBoundingClientRect().left - 16; } }
function show() { const k = cur(); for (const [t] of TABS) $(t).hidden = t !== k; tabs(); $('pend').hidden = k !== 'drop' || !changes().length; OW.bar(); load(k); }
addEventListener('hashchange', () => { if (me && me.hold) return; show(); scrollTo(0, 0); });
const OW = window.DRAEN_OWN({ $, esc, num, won, pill, api, confirmBox, toast, say, when, isOwner: () => !!me && me.role === 'owner' });
const dropWk = async () => { await drop(); await OW.oweek(); };
const skillAll = async () => { await skill(); await OW.omage(); };
const LOAD = { odrop: OW.odrop, oregen: OW.oregen, oshop: OW.oshop, ocraft: OW.ocraft, oitem: OW.oitem, omob: OW.omob, ocodex: OW.ocodex, ochg: OW.ochg, olegend: OW.olegend, olbook: OW.olbook, home, drop: dropWk, boss, skill: skillAll, econ, people, watch, pay, access, invite, trial };
async function load(k) { try { await LOAD[k](); } catch (e) { if (e.message !== 'login') toast(say(e.message)); } }

/* ---- 한눈에 */
async function home() {
  const S = await api('GET', 'summary'); lights = {}; for (const l of S.lights) lights[l.k] = l.s; lights.pay = lights.pay;
  const red = S.lights.filter(l => l.s === 2).length, yel = S.lights.filter(l => l.s === 1).length;
  $('headline').textContent = red ? `바로 손볼 것 ${red}개${yel ? `, 오늘 볼 것 ${yel}개` : ''}가 있어요` : yel ? `대체로 괜찮아요. 오늘 볼 것 ${yel}개` : '오늘 드라엔은 모두 정상이에요';
  $('asof').textContent = when(S.now) + ' 기준 · 1분마다 새로 불러와요';
  $('lamps').innerHTML = S.lights.map(l => `<a class="lamp ${SC[l.s]}" href="#${GO[l.k] || 'home'}"><span class="dot ${SC[l.s]}">${SN[l.s]}</span><span><b>${esc(l.name)}</b><small>${esc(l.say)}</small></span></a>`).join('');
  $('big').innerHTML = S.big.map(b => `<div>${esc(b.name)}<b>${b.unit === '루엔' ? (b.v > 0 ? '+' : '') + won(b.v) : num(b.v) + esc(b.unit)}</b></div>`).join('');
  tabs();
}

/* ---- 드랍 */
const oneIn = r => { if (r.fixed) return '보스를 잡으면 반드시 나와요'; if (!r.one_in) return '지금은 나오는 곳이 없어요'; const [a, b] = r.one_in, boss = /_boss$/.test(r.key), u = boss ? '번 잡으면' : '마리 잡으면';
  return a === b ? `약 ${num(a)}${u} 1개` : `약 ${num(a)}~${num(b)}${u} 1개 (몬스터마다 달라요)`; };
const rowLight = (r, early) => { if (!r.goal || early || r.few) return null; const x = r.forecast / r.goal; return x > 2 ? 2 : x > 1.3 || x < 0.5 && !r.cap ? 1 : 0; };
const lvIdx = m => D.levels.findIndex(l => l.mult === m);
const setOf = r => r.scheduled ? r.scheduled.mult : r.active ? r.active.mult : 1;   /* what is already chosen for this row */
const changes = () => D ? D.rows.filter(r => r.can && pendAdj[r.key] != null && pendAdj[r.key] !== setOf(r)) : [];
async function drop() { D = await api('GET', 'drops'); drawDrop(); }
function drawDrop() {
  const own = me.role === 'owner';
  $('dweek').textContent = `이번 주: ${when(D.week_start)} ~ ${when(D.week_end)}` + (D.early ? ' · 이번 주가 시작된 지 하루가 안 되어 아직 색으로 판단하지 않아요.' : '');
  const on = D.rows.filter(r => r.active || r.scheduled);
  $('onlist').innerHTML = on.length ? on.map(r => { const a = r.scheduled || r.active, sch = !!r.scheduled;
    return `<div class="row line"><div><b>${esc(r.name)}</b><br><span class="sample">${esc(a.name)} ×${a.mult} · ${a.dur === 'week' ? '이번 주만 (월요일 0시에 끝)' : '끌 때까지'} · ${sch ? when(a.start_at) + '부터 적용 예정' : when(a.start_at) + '부터 적용 중'} · ${esc(a.by)}</span></div>${own ? `<button type="button" data-rev="${esc(r.key)}">되돌리기</button>` : ''}</div>`; }).join('')
    : '<p class="sample">적용 중인 조정이 없어요. 모든 확률이 자동 값 그대로예요.</p>';
  $('dur').innerHTML = [['week', '이번 주만'], ['keep', '끌 때까지']].map(([k, n]) => `<button type="button" aria-pressed="${dur === k}" data-d="${k}">${n}</button>`).join('');
  $('drops').innerHTML = D.rows.map(r => { const s = rowLight(r, D.early), max = Math.max(r.goal || 0, r.forecast, r.sofar, 1) * 1.15, col = `var(--${SC[s || 0]})`, base = setOf(r), a = pendAdj[r.key] != null ? pendAdj[r.key] : base, L = D.levels[lvIdx(a)];
    const exp = Math.round(r.sofar + (r.forecast - r.sofar) * (a / (r.mult || 1)));
    return `<div class="card"><div class="row"><div><h3>${esc(r.name)}</h3><span class="sample">지금 확률: ${oneIn(r)}</span></div>${s == null ? pill('n', r.goal ? '판단 전' : '목표 없음') : pill(SC[s], SN[s])}</div>
<div class="bar" aria-hidden="true"><span style="width:${r.forecast / max * 100}%;background:${col};opacity:.3"></span><span style="width:${r.sofar / max * 100}%;background:${col}"></span>${r.goal ? `<i style="left:${r.goal / max * 100}%"></i>` : ''}</div>
<div class="cap"><span>지금까지 <b>${num(r.sofar)}</b></span><span>이대로면 일요일까지 <b>${num(r.forecast)}</b></span>${r.goal ? `<span>${r.cap ? '한 주 몫' : '목표'} <b>${num(r.goal)}</b>${r.goal0 && r.goal0 !== r.goal ? ` (기본 ${num(r.goal0)} × 조정 ${r.mult})` : ''}</span>` : ''}</div>
${r.few && !D.early ? '<p class="sample top8">잡은 수가 적어 아직 판단하기 일러요.</p>' : ''}${r.fixed ? '<p class="sample top8">보스가 반드시 주는 것은 조정하지 않아요.</p>' : !r.can ? '' : own ? `<label for="r-${r.key}" class="effect own">조정: <b>${esc(L.name)}</b>${a !== base ? ` → 일요일까지 약 ${num(exp)}${r.goal ? ` (${r.cap ? '한 주 몫' : '목표'} ${num(r.goal)})` : ''} · 아직 적용 안 됨` : ''}<input type="range" id="r-${r.key}" min="0" max="${D.levels.length - 1}" step="1" value="${lvIdx(a)}" data-id="${r.key}" aria-valuetext="${esc(L.name)}"></label>` : `<p class="effect">조정: <b>${esc(D.levels[lvIdx(r.mult)].name)}</b></p>`}</div>`; }).join('');
  const e = D.event;
  $('evnow').innerHTML = e ? `${e.state === 'active' ? '지금 진행 중' : '예약됨'}: <b>${e.mult}배</b> · ${when(e.start_at)} ~ ${when(e.end_at)}${e.exclude_rare ? ' · 귀한 물건은 빼고' : ' · 귀한 물건도 함께'} ${own ? '<button type="button" id="evoff" class="small">이벤트 끄기</button>' : ''}` : '지금은 이벤트가 없어요.';
  $('evform').hidden = !!e;
  $('evm').innerHTML = [[1.5, '1.5배 (주말)'], [2, '2배 (명절)']].map(([v, n]) => `<button type="button" aria-pressed="${evMult === v}" data-v="${v}">${n}</button>`).join('');
  $('evh').innerHTML = [24, 48, 72].map(h => `<button type="button" aria-pressed="${evHours === h}" data-h="${h}">${h}시간</button>`).join('');
  pend();
}
function pend() { const ch = changes(); $('pend').hidden = cur() !== 'drop' || !ch.length; $('pendtxt').textContent = `바꾼 것 ${ch.length}개, 아직 적용 안 됨`; }
$('drops').addEventListener('input', e => { const id = e.target.dataset.id; if (!id) return; pendAdj[id] = D.levels[+e.target.value].mult; drawDrop(); const r = $('r-' + id); if (r) r.focus(); });
$('dur').addEventListener('click', e => { const k = e.target.dataset.d; if (k) { dur = k; drawDrop(); } });
$('undo').addEventListener('click', () => { pendAdj = {}; drawDrop(); });
$('apply').addEventListener('click', () => { const ch = changes(); if (!ch.length) return;
  confirmBox('이렇게 바꿀까요?', ch.map(r => { const m = pendAdj[r.key], L = D.levels[lvIdx(m)]; return `${r.name}: ${L.name} ×${m}` + (m === 1 ? ' (자동 값으로, 바로)' : ` · ${dur === 'week' ? '이번 주만' : '끌 때까지'}`); }),
    '다음 정각부터 적용되고 작업 기록에 남아요. 언제든 되돌리기로 바로 자동 값으로 돌아갈 수 있어요.', '적용하기', async () => {
      for (const r of ch) { const m = pendAdj[r.key]; if (m === 1) await api('POST', 'drops/revert', { key: r.key }); else await api('POST', 'drops/override', { key: r.key, mult: m, dur }); }
      pendAdj = {}; await drop(); toast('기록했어요. 다음 정각부터 적용돼요.'); }); });
$('onlist').addEventListener('click', e => { const k = e.target.dataset.rev; if (!k) return; const r = D.rows.find(x => x.key === k);
  confirmBox('자동 값으로 되돌릴까요?', [r.name + ': 지금 바로 자동 값으로'], '되돌리기는 기다리지 않고 바로 적용되고 작업 기록에 남아요.', '되돌리기', async () => { await api('POST', 'drops/revert', { key: k }); delete pendAdj[k]; await drop(); toast('자동 값으로 바로 돌아갔어요.'); }); });
$('evm').addEventListener('click', e => { const v = e.target.dataset.v; if (v) { evMult = +v; drawDrop(); } });
$('evh').addEventListener('click', e => { const h = e.target.dataset.h; if (h) { evHours = +h; drawDrop(); } });
$('evgo').addEventListener('click', () => { const x = $('evx').checked;
  confirmBox('전체 드랍 이벤트를 예약할까요?', [`모든 몬스터의 드랍 ${evMult}배`, `${evHours}시간 동안, 다음 정각부터`, x ? '젤·데이·명품·스킬북은 빼고' : '젤·데이·명품·스킬북도 함께 늘어나요'], '끝나는 시각이 되면 저절로 꺼져요. 작업 기록에 남아요.', '예약하기', async () => { await api('POST', 'drops/event', { mult: evMult, hours: evHours, exclude_rare: x }); await drop(); toast('이벤트를 예약했어요.'); }); });
$('evnow').addEventListener('click', e => { if (e.target.id !== 'evoff') return; confirmBox('이벤트를 끌까요?', ['전체 드랍 이벤트를 지금 바로 끕니다'], '작업 기록에 남아요.', '끄기', async () => { await api('DELETE', 'drops/event'); await drop(); toast('이벤트를 껐어요.'); }); });

/* ---- 보스 */
const BST = { down: ['처치됨', 'g'], up: ['나와 있음', 'y'], late: ['오래 안 잡힘', 'r'], none: ['아직 안 나옴', 'n'] };
async function boss() {
  const B = await api('GET', 'bosses'), now = B.now, d = kst(now), nowMin = d.getUTCHours() * 60 + d.getUTCMinutes(), hNow = d.getUTCHours();
  $('day').innerHTML = [0, 6, 12, 18, 24].map(h => `<span class="tk${h === 24 ? ' end' : ''}" style="left:${h / 24 * 100}%">${h}시</span>`).join('')
    + B.rows.flatMap(r => r.hours.map(h => { const last = Math.max(...r.hours.filter(x => x <= hNow), -1), c = h > hNow ? 'var(--mute)' : h === last && r.state !== 'down' ? (r.state === 'late' ? 'var(--r)' : 'var(--y)') : 'var(--g)'; return `<span class="m" title="${esc(r.name)} ${h}시" style="left:${(h + 0.25) / 24 * 100}%;background:${c}"></span>`; })).join('')
    + `<span class="now" style="left:${nowMin / 1440 * 100}%"></span>`;
  $('bosses').innerHTML = B.rows.map(r => { const k = r.last_kill, st = BST[r.state] || BST.none;
    return `<tr><td><b>${esc(r.name)}</b> <span class="sample">Lv${r.lv}</span></td><td>${r.hours.map(h => h + '시대').join(', ')}</td><td>${pill(st[1], st[0])}</td>
<td>${k ? `${esc(k.by || '?')}${k.guild ? ` · ${esc(k.guild)}` : ''} · ${when(k.t)}${k.drops.length ? `<br><span class="sample">${esc(k.drops.join(', '))}</span>` : ''}` : '기록 없음'}</td>
<td>${num(r.kills7)}번${r.top_guild ? `<br><span class="sample">${esc(r.top_guild.name)} 혈맹이 ${Math.round(r.top_guild.share * 100)}%</span>` : ''}</td></tr>`; }).join('');
  stack();
}

/* ---- 경제 */
async function econ() {
  const E = await api('GET', 'economy?days=7'), T = E.total, mx = Math.max(...T.map(r => r.sum), 1), mn = Math.min(...T.map(r => r.sum), mx) * 0.9;
  $('money').className = 'cols' + (T.length ? '' : ' none'); $('money').innerHTML = T.length ? T.map((r, i) => `<div class="${i === T.length - 1 ? 'hi' : ''}" style="height:${Math.max(3, (r.sum - mn) / Math.max(1, mx - mn) * 100)}%" title="${dayLabel(r.day)} ${won(r.sum)}"></div>`).join('') : '아직 잰 값이 없어요. 한 시간 안에 첫 값이 생겨요.';
  $('moneyax').innerHTML = T.length ? `<span>${dayLabel(T[0].day)}</span><span>${dayLabel(T[T.length - 1].day)} · ${won(T[T.length - 1].sum)}</span>` : '';
  $('grow').textContent = E.growth7 == null ? '일주일 전과 비교할 값이 아직 없어요.' : `일주일 전보다 ${E.growth7 >= 0 ? '+' : ''}${(E.growth7 * 100).toFixed(1)}% · 10%를 넘으면 노랑, 25%를 넘으면 빨강이 돼요.`;
  const today = E.days[E.days.length - 1] || { kinds: {}, in: 0, out: 0 }, K = Object.entries(today.kinds).sort((a, b) => b[1] - a[1]), top = Math.max(...K.map(k => Math.abs(k[1])), 1);
  $('flow').innerHTML = (K.length ? K.map(([n, v]) => `<div class="hbar"><span>${esc(n)}</span><div class="bar"><span style="width:${Math.abs(v) / top * 100}%;background:var(--${v >= 0 ? 'g' : 'r'})"></span></div><b>${v >= 0 ? '+' : ''}${won(v)}</b></div>`).join('') : '<p class="sample">오늘은 아직 기록이 없어요.</p>')
    + `<p class="effect">오늘 ${today.in - today.out >= 0 ? '늘어난' : '줄어든'} 양: <b>${won(Math.abs(today.in - today.out))} 루엔</b>. 초록은 생긴 것, 빨강은 사라진 것이에요.</p>`;
  $('prices').innerHTML = E.prices.length ? E.prices.map(p => { const c = p.change, s = c == null ? 'n' : c <= -0.3 ? 'y' : 'g'; return `<tr><td><b>${esc(p.name)}</b></td><td>${num(p.avg)} 루엔</td><td>${num(p.sold)}개</td><td>${pill(s, c == null ? '지난주 기록 없음' : (c >= 0 ? '+' : '') + Math.round(c * 100) + '%')}${c != null && c <= -0.3 ? ' <span class="sample">많이 풀려서 값이 내려가요</span>' : ''}</td></tr>`; }).join('') : '<tr><td colspan="4" class="sample">최근 7일 동안 거래소나 좌판에서 팔린 것이 없어요.</td></tr>';
  stack();
}

/* ---- 접속자 */
const CLS = { knight: '기사', archer: '궁수', mage: '마법사', druid: '드루이드' }, LVB = ['Lv1~10', 'Lv11~20', 'Lv21~30', 'Lv31~40', 'Lv41 이상'];
async function people() {
  const P = await api('GET', 'people');
  $('pbig').innerHTML = [['지금 접속', num(P.online) + '명'], ['오늘 새로 가입', num(P.new_today) + '명'], ['가입한 사람', num(P.accounts) + '명'], ['7일 넘게 안 들어온 사람', Math.round(P.idle7 * 100) + '%']].concat(P.tick ? [['서버 처리 시간', (P.tick.ms || 0).toFixed(1) + 'ms']] : []).map(([n, v]) => `<div>${n}<b>${v}</b></div>`).join('');
  const H = new Array(24).fill(0); for (const r of P.series) { const i = 23 - Math.min(23, Math.floor((P.now - r.t) / 3600e3)); if (r.n > H[i]) H[i] = r.n; }
  const mx = Math.max(...H, 1), hi = H.indexOf(Math.max(...H));
  $('hours').className = 'cols' + (P.series.length ? '' : ' none'); $('hours').innerHTML = P.series.length ? H.map((v, i) => `<div class="${i === hi ? 'hi' : ''}" style="height:${v / mx * 100}%" title="${23 - i}시간 전 최고 ${v}명"></div>`).join('') : '아직 기록이 없어요. 5분마다 한 번씩 쌓여요.';
  $('peak').textContent = `최근 24시간 최고 ${num(P.peak)}명` + (P.cap ? ` · 서버 한도 ${num(P.cap)}명의 ${Math.round(P.peak / P.cap * 100)}%예요. 90%를 넘으면 노랑이 돼요.` : '');
  const tot = P.levels.reduce((a, b) => a + b, 0) || 1, lm = Math.max(...P.levels, 1);
  $('levels').innerHTML = P.levels.map((v, i) => `<div class="hbar"><span>${LVB[i]}</span><div class="bar"><span style="width:${v / lm * 100}%;background:var(--ink)"></span></div><b>${num(v)}명 · ${Math.round(v / tot * 100)}%</b></div>`).join('');
  const C = Object.entries(P.classes).sort((a, b) => b[1] - a[1]), cm = Math.max(...C.map(c => c[1]), 1);
  $('classes').innerHTML = C.length ? C.map(([k, v]) => `<div class="hbar"><span>${esc(CLS[k] || k)}</span><div class="bar"><span style="width:${v / cm * 100}%;background:var(--mute)"></span></div><b>${num(v)}명 · ${Math.round(v / tot * 100)}%</b></div>`).join('') : '<p class="sample">아직 캐릭터가 없어요.</p>';
  $('pdev').innerHTML = (P.devices || []).length ? P.devices.map(d => devRow(d, P.now)).join('') : '<p class="sample">지금 들어와 있는 사람이 없어요.</p>'; $('pdied').innerHTML = diedBox(P.died);
}

/* how it runs for each: what is wrong comes first, in plain words, and what to do about it */
const CHIPLESS = /SwiftShader|llvmpipe|softpipe|Basic Render|Software|없음/i;
function devRow(d, now) { const v = d.dv; let c = 'g', say = '매끄러워요'; if (!v) return `<div class="dev"><div class="row"><b>${esc(d.n)}</b>${pill('n', '재는 중')}</div></div>`;
  /* 까닭은 한 줄만: 가장 큰 것 하나. 화면이 막히면 연결 시간도 부풀어 보이므로, 30장 아래인 사람에게는 연결 탓을 하지 않고 가장 짧았던 시간(rm)으로 본다 */
  const net = v.rm || v.r, more = v.u || v.x || v.c, stall = v.x >= 500 || v.n >= 5, sec = ms => (ms / 1000).toFixed(1) + '초', low = v.pc ? '게임 설정에서 화질을 낮추면 나아져요.' : '게임 설정에서 화질을 낮추고, 다른 앱을 닫고, 절전 모드를 꺼 보게 해 주세요.';
  if (v.f < 45) { c = 'y'; say = '조금 끊겨요'; } if (v.f < 30) { c = 'r'; say = '많이 끊겨요'; } if (c === 'g' && (v.l < 25 || stall)) { c = 'y'; say = '가끔 끊겨요'; } if (c === 'g' && net > 300) { c = 'y'; say = '연결이 느려요'; }
  let why = ''; if (CHIPLESS.test(v.g)) why = '그래픽 장치를 쓰지 않고 있어요. 브라우저 설정에서 그래픽 가속(하드웨어 가속)을 켜면 크게 빨라져요.';
  else if (v.f < 45) why = (!more ? `이 ${v.pc ? '컴퓨터가' : '휴대폰이'} 버거워해요. ` : v.c * v.f > 600 ? '게임 계산이 밀려 있어요. ' : '그림 그리기가 밀려 있어요. ') + low;
  else if (v.f >= 30 && net > 300) why = '연결이 느려요. 와이파이와 LTE를 바꿔 보게 해 주세요.';
  else if (stall) why = '평소에는 괜찮은데 가끔 뚝 멈춰요. 새 땅에 들어설 때라면 잠깐이에요.'; else if (/ 안$/.test(v.b)) why = '다른 앱 안의 창으로 열었어요. 크롬이나 삼성 인터넷으로 열면 더 빨라요.';
  const ago = m => m < 60 ? `${num(m)}분 전` : `${Math.floor(m / 60)}시간 전`, died = v.k ? `<p class="effect"><b>게임이 갑자기 꺼졌어요.</b> 하루 동안 ${num(v.k)}번, 마지막은 ${ago(v.kt)}에 켠 지 ${num(v.ku)}분 만에${v.kz ? ` ${esc(v.kz)}에서` : ''}.${v.lt ? ' 지금은 메모리를 아끼는 방식으로 돌고 있어요.' : ''}</p>` : '';
  return `<div class="dev"><div class="row"><span><b>${esc(d.n)}</b> ${pill(c, say)}${v.k ? ' ' + pill('r', `꺼짐 ${num(v.k)}번`) : ''}</span><span class="sample">${d.on ? '접속 중' : when(d.t * 1000) + '에 나감'}</span></div>${died}${why ? `<p class="effect">${why}</p>` : ''}<p>1초에 <b>${num(v.f)}장</b> · 느릴 때 ${num(v.l)}장${more ? ` · 끊김 ${num(v.n)}번${v.x ? ', 가장 길게 ' + sec(v.x) : ''} · 계산 ${num(v.c)}ms` : ''} · 연결 ${net ? num(net) + 'ms' : '아직 모름'}</p><p class="sample">${esc([v.pc ? 'PC' : '휴대폰', v.m, v.o, v.b, v.rg ? `램 ${v.rg}GB${v.rg >= 8 ? ' 이상' : ''}` : '', v.g].filter(Boolean).join(' · '))} · 그림 크기 ${v.w}×${v.h}, 화질 ${v.q}%${more ? esc(`, 화면 ${v.d / 100}배 · 켠 지 ${num(v.u)}분${v.z ? ' · ' + v.z : ''}`) : ''}</p></div>`; }
/* games that died on somebody's device (kept 30 days): which devices most, then one by one */
function diedBox(D) { if (!D || !D.k) return '<p class="sample">최근 30일 동안 꺼진 기록이 없어요.</p>'; const ram = r => r ? ` · 램 ${r}GB${r >= 8 ? ' 이상' : ''}` : '';
  return `<p>최근 30일에 <b>${num(D.k)}번</b>, ${num(D.who)}명에게서 꺼졌어요.</p><h3 class="top">많이 꺼진 기기</h3>` + D.by.map(r => `<div class="row"><span><b>${esc(r.m)}</b><span class="sample">${ram(r.rg)}</span></span><span>${num(r.k)}번 · ${num(r.who)}명</span></div>`).join('') + '<h3 class="top">최근 기록</h3>'
    + D.last.map(r => `<div class="dev"><div class="row"><span><b>${esc(r.n || '지운 캐릭터')}</b> ${esc(r.m)}<span class="sample">${ram(r.rg)}</span></span><span class="sample">${when(r.t)}</span></div><p>켠 지 <b>${num(r.u)}분</b> 만에${r.z ? ' ' + esc(r.z) + '에서' : ''} 꺼졌어요.</p></div>`).join(''); }
/* ---- 이상 징후 */
const AK = { macro: ['쉬지 않고 접속 중 (매크로 의심)', '사람은 보통 서너 시간마다 쉬어요. 12시간 넘게 거의 쉬지 않으면 자동 프로그램일 수 있어요.'], same_ip: ['한 주소에서 여러 캐릭터', '같은 인터넷 주소에서 캐릭터 여러 개가 한꺼번에 들어와 있어요. PC방일 수도, 작업장일 수도 있어요.'], mob_rush: ['한 몬스터에 사냥이 몰림', '귀한 것을 주는 몬스터라면 작업장이 몰렸을 수 있어요. 다음 주 자동 조정이 확률을 낮춰요.'], big_trade: ['큰 루엔을 1:1로 넘김', '현금 거래나 작업장 물건 넘기기일 수 있어요. 같은 혈맹 지원처럼 정상인 경우도 많아요.'] };
const AST = { new: '새로 뜸', watch: '지켜보는 중', done: '확인 끝남' };
async function watch() {
  const A = await api('GET', 'alerts'), can = me.role !== 'viewer';
  $('alerts').innerHTML = A.rows.length ? A.rows.map(a => { const k = AK[a.kind] || [a.kind, ''], done = a.state === 'done';
    return `<div class="alert ${done ? 'n' : a.sev >= 2 ? 'r' : ''}"><div class="row"><h3>${esc(k[0])}</h3>${pill(done ? 'n' : a.sev >= 2 ? 'r' : 'y', AST[a.state] || a.state)}</div><p><b>${esc(a.detail)}</b></p><p class="sample">${esc(k[1])}</p><p class="sample">처음 보인 때 ${when(a.t)} · 마지막으로 보인 때 ${when(a.seen)}</p>${a.memo ? `<p class="effect">메모: ${esc(a.memo)}</p>` : ''}${a.hist && a.hist.length > 1 ? `<details class="top8"><summary>지난 기록 ${a.hist.length - 1}개</summary><ul class="sample">${a.hist.slice(1).map(h => `<li>${when(h.t)} · ${esc(h.admin === 'system' ? '자동' : h.admin)} · ${esc(AST[h.state] || h.state)}${h.memo ? ' · ' + esc(h.memo) : ''}</li>`).join('')}</ul></details>` : ''}
${can ? `<label class="top8">메모 (선택)<textarea data-memo="${a.n}" rows="1" maxlength="300">${esc(a.memo || '')}</textarea></label><div class="btns"><button type="button" data-n="${a.n}" data-st="${a.state}">메모만 저장</button>${done ? `<button type="button" data-n="${a.n}" data-st="watch">다시 지켜보기</button>` : `${a.state !== 'watch' ? `<button type="button" data-n="${a.n}" data-st="watch">지켜보기</button>` : ''}<button type="button" class="main" data-n="${a.n}" data-st="done">확인 끝남</button>`}</div>` : ''}</div>`; }).join('')
    : '<div class="card"><h3>살펴볼 일이 없어요</h3><p class="sample">10분마다 한 번씩 살펴봐요. 오래 쉬지 않는 접속, 한 주소의 여러 캐릭터, 한 몬스터에 몰린 사냥, 큰 루엔 거래를 찾아요.</p></div>';
  await hpcount();
}
/* the server's own count of the HP: the notes of the last days and the switch */
let HPC = null; const HPCL = { knight: '기사', archer: '레인저', druid: '드루이드', mage: '마법사' };
async function hpcount(R) { HPC = R || await api('GET', 'hpcount'); $('hpc').hidden = !!HPC.off; if (HPC.off) return;
  $('hpon').innerHTML = pill(HPC.on ? 'g' : 'n', HPC.on ? '켜짐' : '보기만'); $('hpsw').textContent = HPC.on ? '끄기 (보기만)' : '켜기'; $('hpsw').className = HPC.on ? '' : 'main';
  $('hprows').innerHTML = HPC.rows.length ? HPC.rows.map(r => `<tr><td>${esc(HPCL[r.cls] || r.cls)}</td><td>${esc(r.name)}</td><td><b>${num(r.n)}</b></td><td>${num(r.top)}</td><td>${r.n ? num(Math.round(r.sum / r.n)) : '-'}</td><td>${num(r.soft)}</td></tr>`).join('') : `<tr><td colspan="6">지난 ${HPC.days}일 동안 적힌 것이 없어요.</td></tr>`; stack(); }
$('hpsw').addEventListener('click', () => { const on = HPC.on ? 0 : 1, n = HPC.rows.reduce((a, r) => a + r.n, 0);
  confirmBox(on ? '체력 셈을 켤까요?' : '체력 셈을 끌까요?', on ? [`지난 ${HPC.days}일 동안 어긋난 횟수: ${num(n)}번`, '켜면 서버가 셈한 체력을 따라요. 0이 되면 화면과 상관없이 쓰러져요.', '오래된 화면으로 접속 중인 사람은 새로 고치라는 안내를 봐요.'] : ['끄면 예전 방식으로 돌아가고, 보기만 해요.'], '바로 적용되고 작업 기록에 남아요.', on ? '켜기' : '끄기',
    async () => { try { await hpcount(await api('POST', 'hpcount', { on })); toast('바꿨어요.'); } catch (x) { if (x.message !== 'login') toast(say(x.message)); } }); });
$('alerts').addEventListener('click', async e => { const n = e.target.dataset.n; if (!n) return; const m = document.querySelector(`[data-memo="${n}"]`);
  try { await api('POST', 'alerts/state', { n: +n, state: e.target.dataset.st, memo: m ? m.value : '' }); toast('기록했어요.'); await watch(); } catch (x) { if (x.message !== 'login') toast(say(x.message)); } });


/* ---- 스킬: 등급 · 기본 제공 · 상점 판매 · 가격 */
let SK = null, skCls = 'knight', skEd = {};
const SKC = [['knight', '기사', null], ['archer', '레인저', 'r'], ['archer', '드루이드', 'd'], ['mage', '마법사', null]];
const skHow = v => v.base ? 'base' : v.shop ? 'shop' : 'drop', HOWN = { base: '기본 제공', shop: '상점 판매', drop: '드랍 전용' };
const skNow = k => skEd[k] || (() => { const o = SK.skills.find(x => x.key === k); return { grade: o.grade, base: o.base, shop: o.shop, price: o.price }; })();
const skSay = v => `${SK.grades[v.grade].n} 등급 · ${HOWN[skHow(v)]}${v.shop && !v.base ? ' ' + num(v.price) + ' 루엔' : ''}`;
const skDiff = o => { const e = skEd[o.key]; return !!e && (e.grade !== o.grade || !!e.base !== !!o.base || !!e.shop !== !!o.shop || (e.shop && +e.price !== o.price)); };
async function skill() { SK = await api('GET', 'skills'); if (SK.err) throw new Error(SK.err); drawSkill(); }
function drawSkill() { if (!SK) return; const own = me.role === 'owner', [c, , j] = SKC.find(x => x[0] + (x[2] || '') === skCls) || SKC[0];
  $('skgr').innerHTML = SK.grades.map(g => `<tr><td><b>${esc(g.n)}</b></td><td>${num(g.mob)}마리에 1권</td><td>${num(g.boss)}번에 1권</td><td>한 주 ${g.week}권</td></tr>`).join('');
  $('skcls').innerHTML = SKC.map(x => `<button type="button" data-c="${x[0] + (x[2] || '')}" aria-pressed="${x[0] + (x[2] || '') === skCls}">${x[1]}</button>`).join('');
  const L = SK.skills.filter(o => o.cls === c && (!j || o.job === j)).sort((a, b) => a.lv - b.lv);
  $('skills').innerHTML = L.map(o => { const v = skNow(o.key), how = skHow(v), ch = skDiff(o), dis = own && !o.lock && !o.far ? '' : ' disabled';
    /* what it will be once applied is said of a book that is only now made to drop; one that is by drop already and has no place left, all of them set to 0, comes from nowhere */
    const pl = o.places.map(p => esc(p.n) + (p.boss ? ' (우두머리)' : p.one ? ` <i>${num(p.one)}마리에 하나</i>` : p.wk ? ' <i>주간</i>' : p.lb ? ' <i>한 주 몫</i>' : '')).concat(how !== 'drop' || !o.places.every(p => p.own) ? [] : o.wait ? (o.places.length ? [] : '아직 열리지 않은 땅의 책이라 나오는 곳이 없어요. 몬스터 드랍 화면에서 몬스터를 정하면 그때부터 나와요') : skHow(o) !== 'drop' ? `적용하면 ${SK.bands[v.grade]}` : []).join(', ') || '-';
    return `<div class="card sk${ch ? ' ch' : ''}" data-k="${esc(o.key)}"><h3>${esc(o.n)} ${pill('n', SK.grades[o.grade].n)} ${pill(o.base ? 'g' : 'n', HOWN[skHow(o)] + (o.shop && !o.base ? ' ' + num(o.price) : ''))}${o.changed ? ' ' + pill('y', '바꿈 · ' + esc(o.changed.by)) : ''}</h3>
      ${o.lock ? '<p class="sample">처음부터 가지고 시작하는 스킬이라 바꿀 수 없어요.</p>' : `<div class="skrow"><label>등급 <select data-f="grade"${dis}>${SK.grades.map(g => `<option value="${g.k}"${g.k === v.grade ? ' selected' : ''}>${esc(g.n)}</option>`).join('')}</select></label>
      <label>얻는 방법 <select data-f="how"${dis}>${Object.keys(HOWN).map(h => `<option value="${h}"${h === how ? ' selected' : ''}>${HOWN[h]}</option>`).join('')}</select></label>
      <label${how === 'shop' ? '' : ' hidden'}>상점 값 (루엔) <input data-f="price" type="number" inputmode="numeric" min="1" step="1000" value="${v.price || o.def.price || 100000}"${dis}></label></div>
      ${o.far ? '<p class="sample">전설 기술서 목록에 있는 책이라 늘 전설이고, 한 주에 정해진 권수만 나와요. 바꾸려면 전설 기술서 화면에서 먼저 빼 주세요.</p>' : ''}<p class="sample">책이 나오는 곳: ${pl}</p>
      <div class="btns own">${ch ? `<button type="button" class="main" data-do="set">적용하기</button><button type="button" class="small" data-do="undo">고친 것 지우기</button>` : ''}${o.changed && !ch ? `<button type="button" class="small" data-do="reset">처음 값으로</button>` : ''}</div>`}</div>`; }).join('') || '<p class="sample">스킬이 없어요.</p>';
}
$('skcls').addEventListener('click', e => { const c = e.target.dataset.c; if (c) { skCls = c; drawSkill(); } });
$('skills').addEventListener('change', e => { const f = e.target.dataset.f, card = e.target.closest('.sk'); if (!f || !card) return; const k = card.dataset.k, v = Object.assign({}, skNow(k)), o = SK.skills.find(x => x.key === k);
  if (f === 'grade') v.grade = +e.target.value; else if (f === 'how') { v.base = e.target.value === 'base' ? 1 : 0; v.shop = e.target.value === 'shop' ? 1 : 0; if (v.shop && !v.price) v.price = o.def.price || 100000; } else v.price = Math.round(+e.target.value) || 0;
  skEd[k] = v; drawSkill(); });
$('skills').addEventListener('click', e => { const d = e.target.dataset.do, card = e.target.closest('.sk'); if (!d || !card) return; const k = card.dataset.k, o = SK.skills.find(x => x.key === k);
  if (d === 'undo') { delete skEd[k]; return drawSkill(); }
  const v = d === 'reset' ? o.def : skNow(k); if (v.shop && !v.base && !(v.price >= 1)) return toast('상점 값을 1 루엔 이상으로 넣어 주세요.');
  confirmBox(`${o.n} 을(를) 이렇게 바꿀까요?`, ['지금: ' + skSay(o), '바꾼 뒤: ' + skSay(v), v.base ? '이 스킬의 책은 더 나오지도, 상점에서 팔지도 않아요.' : skHow(v) === 'drop' && skHow(o) !== 'drop' ? o.wait && !o.places.length ? '상점에서 사라져요. 아직 나오는 곳이 없는 책이라, 몬스터를 정하기 전에는 얻을 수 없어요.' : '상점에서 사라지고 사냥으로만 얻게 돼요.' : '책이 나올 확률은 등급 표를 따라요.'], '바로 적용되고 기록에 남아요.', '적용하기',
    async () => { await api('POST', d === 'reset' ? 'skills/reset' : 'skills/set', Object.assign({ key: k }, v)); delete skEd[k]; toast('바꿨어요.'); await skill(); await OW.omagen(); }); });

/* ---- 결제·설정 + 작업 기록 */
const ACT = { 'hp.count': '체력 셈 바꿈', 'copy.hold': '사본이 없어 게임을 열지 않음', 'copy.fail': '사본 만들기 실패', 'copy.open': '사본을 만들고 게임을 엶', 'server.reset': '시험 자료 초기화', 'trial.set': '시험 운영 설정 바꿈', 'account.delete': '게임 계정 지움', 'account.leave': '이용자 탈퇴', 'hero3d.put': '3D 캐릭터 파일 올림', 'hero3d.clear': '3D 캐릭터 파일 내림', 'account.password': '게임 계정 비밀번호 바꿈', login: '들어옴', 'login.fail': '로그인 실패', logout: '나감', 'admin.create': '관리자 추가', 'skill.set': '스킬 설정 바꿈', 'own.drop': '장비 드랍 직접 지정', 'own.shop': '상점 값 직접 지정', 'own.ruen': '루엔 쓰는 곳 바꿈', 'own.item': '아이템 능력치 직접 지정', 'own.iname': '아이템 이름 바꾸기', 'own.craft': '제작 직접 지정', 'own.mob': '몬스터 능력치 직접 지정', 'own.mname': '몬스터 이름 바꾸기', 'own.elem': '속성과 몸집 직접 지정', 'own.regen': '사냥터 몬스터 직접 지정', 'own.codex': '백과사전 바꿈', 'own.crit': '강화 치명타 직접 지정', 'own.mage': '마법사 마법과 MP 바꿈', 'own.legend': '전설급 바꿈', 'own.lbook': '전설 기술서 바꿈', 'own.aton': '속죄의 두루마리 바꿈', 'own.week': '한 사람 몫 바꿈', 'own.plan': '처음 값 맞추기', 'own.back': '전 값 되살리기', 'own.keep': '직접 정한 값 그대로 둠', 'drop.schedule': '드랍 조정 예약', 'drop.apply': '드랍 조정 적용', 'drop.end': '드랍 조정 끝남', 'drop.revert': '드랍 조정 되돌림', 'event.schedule': '이벤트 예약', 'event.apply': '이벤트 시작', 'event.end': '이벤트 끝남', 'event.off': '이벤트 끔', 'alert.state': '이상 징후 처리', 'totp.enroll': '휴대폰 인증 연결', 'otp.off': '휴대폰 인증 끔', 'otp.on': '휴대폰 인증 켬', 'totp.reset': '휴대폰 인증 다시 연결하게 함', 'admin.delete': '관리자 삭제', 'admin.logout_all': '모든 기기에서 로그아웃', 'admin.password': '비밀번호 바꿈', 'admin.password.fail': '비밀번호 바꾸기 실패', 'alert.memo': '이상 징후 메모 고침', 'alert.reopen': '이상 징후 다시 열림' };
async function pay() {
  const [S, A] = await Promise.all([api('GET', 'settings'), api('GET', 'audit')]), bad = S.rows.filter(r => r.bad);
  $('setwarn').innerHTML = bad.map(r => `<div class="alert r"><h3>${esc(r.name)}: ${esc(r.v)}</h3><p>${esc(r.why)}</p></div>`).join('');
  $('sets').innerHTML = S.rows.map(r => `<tr><td>${esc(r.name)}</td><td>${pill(r.bad ? 'r' : 'n', r.v)}</td><td>${esc(r.why)}</td></tr>`).join('');
  $('log').innerHTML = A.rows.length ? A.rows.map(r => `<li><time>${when(r.t)} · ${esc(r.admin === 'system' ? '자동' : r.admin)}</time><b>${esc(ACT[r.action] || r.action)}</b>${r.note ? ' · ' + esc(r.note) : ''}</li>`).join('') : '<li class="sample">아직 기록이 없어요.</li>';
  stack();
}

/* ---- 관리자 */
/* invitation codes of the closed test: make, see who used each, switch off (with or without the accounts made with it) */
let invGame = ''; const invBtns = c => invGame ? `<button type="button" class="main" data-inv="send" data-code="${esc(c)}">링크 보내기</button><button type="button" data-inv="copy" data-code="${esc(c)}">링크 복사</button>` : '';
async function invite() {
  if (me.role === 'viewer') { $('invstate').innerHTML = ''; $('invf').hidden = true; $('invlist').innerHTML = '<p class="sample">초대 코드는 운영자와 총괄만 볼 수 있어요.</p>'; return; }
  const I = await api('GET', 'invites'), own = me.role === 'owner'; $('invf').hidden = !own; invGame = I.game || '';
  $('invstate').innerHTML = I.on ? '<div class="alert g"><h3>초대 코드가 있어야 가입할 수 있어요 (켜짐)</h3><p>코드 없이 가입하려는 사람은 서버가 거절해요. 이 스위치는 서버 설정(INVITE_ONLY)에 있어요.</p></div>' : '<div class="alert y"><h3>지금은 누구나 가입할 수 있어요 (초대 전용 꺼짐)</h3><p>서버 설정의 INVITE_ONLY가 0이에요. 비공개 테스트 중이라면 개발 담당에게 1로 바꿔 달라고 말해 주세요.</p></div>';
  const st = r => !r.on ? (r.block ? pill('r', '꺼짐 · 계정도 막음') : pill('y', '꺼짐')) : r.expires && r.expires <= I.now ? pill('y', '기한 지남') : r.used >= r.max ? pill('y', '다 씀') : pill('g', '쓸 수 있음');
  $('invlist').innerHTML = I.rows.length ? `<table class="stack"><thead><tr><th>코드</th><th>상태</th><th>사용</th><th>기한</th><th>가입한 계정</th><th>메모</th><th>관리</th></tr></thead><tbody>${I.rows.map(r => `<tr><td><b>${esc(r.code)}</b></td><td>${st(r)}</td><td>${r.used} / ${r.max}명</td><td>${r.expires ? when(r.expires) : '없음'}</td><td>${r.users.length ? r.users.map(u => `${esc(u.acc)} <span class="sample">${when(u.t)}</span>`).join('<br>') : '-'}</td><td>${esc(r.note)}<br><span class="sample">${esc(r.by)} · ${when(r.created)}</span></td><td>${own ? `<div class="btns flat">${r.on && r.used < r.max && !(r.expires && r.expires <= I.now) ? invBtns(r.code) : ''}${r.on ? `<button type="button" data-inv="off" data-code="${esc(r.code)}">끄기</button><button type="button" data-inv="shut" data-code="${esc(r.code)}">끄고 계정도 막기</button>` : `<button type="button" data-inv="on" data-code="${esc(r.code)}">다시 켜기</button>${r.block ? '' : `<button type="button" data-inv="shut" data-code="${esc(r.code)}">계정도 막기</button>`}`}</div>` : ''}</td></tr>`).join('')}</tbody></table>` : '<p class="sample">아직 만든 코드가 없어요.</p>'; stack();
}
$('invf').addEventListener('submit', async e => { e.preventDefault(); $('inverr').textContent = '';
  try { const r = await api('POST', 'invites', { max: $('invmax').value, days: $('invdays').value, n: $('invn').value, note: $('invnote').value.trim() }); $('invnew').innerHTML = `<div class="alert g"><h3>초대 링크 ${r.codes.length}개</h3>${r.codes.map(c => `<p><b>${esc(c)}</b></p><div class="btns">${invBtns(c)}</div>`).join('')}<p class="top8">초대할 분에게만 보내 주세요. 링크를 가진 사람은 정한 사람 수까지 누구나 가입할 수 있어요.</p></div>`; toast('초대 링크를 만들었어요.'); await invite(); } catch (x) { if (x.message !== 'login') $('inverr').textContent = say(x.message); } });
const INV = { off: ['코드 끄기', c => [`${c} 코드로는 더 가입할 수 없어요.`, '이미 이 코드로 가입한 계정은 그대로 들어와요.'], { on: 0 }, '코드를 껐어요.'], shut: ['코드 끄고 계정도 막기', c => [`${c} 코드로는 더 가입할 수 없어요.`, '이 코드로 가입한 계정은 로그인이 안 되고, 지금 접속 중이면 바로 끊겨요.', '캐릭터와 아이템은 지워지지 않아요. 코드를 다시 켜면 다시 들어올 수 있어요.'], { on: 0, block: 1 }, '코드를 끄고 계정 접속을 막았어요.'], on: ['코드 다시 켜기', c => [`${c} 코드를 다시 쓸 수 있어요 (남은 자리와 기한 안에서).`, '막혀 있던 계정도 다시 들어올 수 있어요.'], { on: 1 }, '코드를 다시 켰어요.'] };
/* a link that brings the code along: handed to the phone's own share sheet (카카오톡, 문자), or copied */
async function invSend(c, copy) { const url = invGame + '?inv=' + c, text = '드라엔 비공개 테스트에 초대합니다. 아래 링크로 들어와 가입하면 됩니다.';
  if (!copy && navigator.share) { try { await navigator.share({ title: '드라엔', text, url }); } catch (e) { if (e.name !== 'AbortError') return invSend(c, 1); } return; }
  try { await navigator.clipboard.writeText(text + '\n' + url); toast('링크를 복사했어요. 대화창에 붙여 넣으세요.'); } catch (e) { prompt('아래 주소를 복사하세요.', url); } }
const invPress = e => { const k = e.target.dataset.inv; if (k !== 'send' && k !== 'copy') return false; invSend(e.target.dataset.code, k === 'copy'); return true; };
$('invnew').addEventListener('click', invPress);
$('invlist').addEventListener('click', e => { if (invPress(e)) return; const k = e.target.dataset.inv, c = e.target.dataset.code, A = INV[k]; if (!A) return;
  confirmBox(`${A[0]}: ${c}`, A[1](c), '작업 기록에 남아요.', A[0], async () => { await api('POST', 'invites/state', Object.assign({ code: c }, A[2])); toast(A[3]); await invite(); }); });

/* the test run: dates, ages, head counts, how long records stay; and erasing one account */
Object.assign(ERR, { bad_dates: '끝나는 날이 시작일보다 빨라요.', bad_input: '넣은 값을 다시 확인해 주세요.', master: '이 계정은 지울 수 없어요. 지우면 다시 만들 수 없는 아이디예요.' });
const TF = ['on', 'start', 'end', 'grade', 'under14', 'max', 'cap', 'keep', 'shop', 'free', 'tpk', 'cpk']; let TC = null;
const TN = { on: '시험용 표시', start: '시작일', end: '끝나는 날', grade: '신청 등급', under14: '14세 미만 가입', max: '전체 참여 인원 상한', cap: '동시 접속 상한', keep: '기록 보관 기간(일)', shop: '캐시 상점', free: '시험 기간 캐시 무료', tpk: '사냥터 순간이동 값(100m마다 루엔)', cpk: '던전 나침반 부품(몇 마리에 하나)' };
const TV = (k, v) => v === '' ? '정하지 않음' : k === 'on' ? (+v ? '시험 중' : '끔 (정식 오픈)') : k === 'shop' ? (+v ? '열기' : '닫기') : k === 'free' ? (+v ? '무료로 열기' : '끔') : k === 'tpk' ? (+v ? num(v) + ' 루엔' : '모두 무료') : k === 'cpk' ? (+v ? num(v) + '마리에 하나' : '나오지 않음') : k === 'under14' ? (+v ? '허용' : '받지 않음') : k === 'grade' ? (v === '19' ? '청소년이용불가' : v + '세이용가') : String(v);
function trialShow(T) { TC = T.cfg; for (const k of TF) $('t_' + k).value = String(T.cfg[k]); const own = me.role === 'owner'; for (const k of TF) $('t_' + k).disabled = !own;
  $('tstate').innerHTML = (T.over ? '<div class="alert r"><h3>시험 기간이 끝났어요</h3><p>지금은 아무도 가입하거나 접속할 수 없어요. 다시 열려면 끝나는 날을 바꾸거나 비워 주세요.</p></div>' : '')
    + (T.todo.length ? `<div class="alert y"><h3>아직 정하지 않은 값이 ${T.todo.length}개 있어요</h3><p>${T.todo.map(esc).join(' · ')}</p></div>` : '') + (T.long ? `<div class="alert y"><h3>시험 기간이 ${T.long}일을 넘어요</h3><p>자료에는 ${T.long}일 이내로 적혀 있어요. 신청 조건을 확인해 주세요.</p></div>` : '');
  TG = T.far || []; fares(); parts();
  $('tnow').innerHTML = `<tr><td>지금까지 참여</td><td><b>${num(T.taken)}명</b> / ${num(T.cfg.max)}명</td><td>탈퇴한 ${num(T.left)}명도 세요.</td></tr><tr><td>지금 접속</td><td><b>${num(T.online)}명</b>${T.lim ? ' / ' + num(T.lim) + '명' : ''}</td><td>${T.lim ? (T.cfg.cap && +T.cfg.cap === T.lim ? '여기서 정한 상한이에요.' : `서버 한도(${num(T.srv)}명)예요.` + (T.cfg.cap ? ' 여기서 정한 상한보다 작아서 이 수를 따라요.' : '')) : '상한이 없어서 막지 않아요.'}</td></tr>`; stack(); }
/* what each ground costs by the number in the box, before it is saved (the same sum as region.js fare) */
let TG = []; function fares() { const k = +$('t_tpk').value || 0; $('tfare').textContent = TG.length ? '이 값이면: ' + TG.map(g => `${g[0]} ${g[1] && k > 0 ? num(Math.max(10, Math.round(g[1] * k / 1000) * 10)) : '무료'}`).join(' · ') : ''; }
$('t_tpk').addEventListener('input', fares);
/* what the number means: fifty parts make a compass */
function parts() { const k = +$('t_cpk').value || 0; $('tpart').textContent = k > 0 ? `나침반 부품: ${num(k)}마리에 하나. 쉰 개를 모으려면 평균 ${num(k * 50)}마리를 잡아야 해요. 부품은 사람끼리 사고팔 수 있어요.` : '나침반 부품: 나오지 않아요.'; }
$('t_cpk').addEventListener('input', parts);
async function trial() { trialShow(await api('GET', 'trial')); }
$('tf').addEventListener('submit', e => { e.preventDefault(); $('terr').textContent = ''; const b = {}, L = []; for (const k of TF) { const v = $('t_' + k).value.trim(); if (v !== String(TC[k])) { b[k] = v === '' || /^(start|end|grade|under14)$/.test(k) ? v : +v; L.push(`${TN[k]}: ${TV(k, TC[k])} → ${TV(k, v)}`); } }
  if (!L.length) { $('terr').textContent = '바꾼 값이 없어요.'; return; }
  if ('end' in b && b.end) L.push('끝나는 날이 지나면 접속 중인 사람도 모두 나가고, 아무도 들어올 수 없어요.'); if ('keep' in b && b.keep) L.push(`${b.keep}일이 지난 드랍·보스·거래·이상 징후 기록은 바로 지워지고 되살릴 수 없어요.`);
  confirmBox('시험 운영 설정을 바꿀까요?', L, '바로 적용되고 작업 기록에 남아요.', '적용하기', async () => { try { trialShow(await api('POST', 'trial', b)); toast('바꿨어요.'); } catch (x) { if (x.message !== 'login') $('terr').textContent = say(x.message); } }); });
$('df').addEventListener('submit', async e => { e.preventDefault(); $('derr').textContent = ''; const id = $('did').value.trim().toLowerCase(); let A; try { A = await api('GET', 'accounts/look?id=' + encodeURIComponent(id)); } catch (x) { if (x.message !== 'login') $('derr').textContent = say(x.message); return; }
  if (A.master) { $('derr').textContent = ERR.master; return; }
  confirmBox(`계정 지우기: ${id}`, [`만든 날: ${when(A.created)}`, A.chars.length ? '캐릭터: ' + A.chars.map(c => `${c.nm} (Lv ${c.lv})`).join(', ') : '캐릭터가 없어요.', '아이템, 캐시, 좌판 물건까지 모두 지워지고 되살릴 수 없어요.'], '지운 사실만 작업 기록에 남아요. 아이디는 남지 않아요.', '지우기',
    async () => { try { await api('POST', 'accounts/delete', { id }); $('df').reset(); toast('계정을 지웠어요.'); await trial(); } catch (x) { if (x.message !== 'login') $('derr').textContent = say(x.message); } }); });

async function access() {
  const no = !!me.otp_off; $('otpnew').hidden = no; $('otpli').textContent = no ? '휴대폰 인증은 지금 꺼져 있어요. 아이디와 비밀번호만으로 열려요.' : '비밀번호와 휴대폰 인증 숫자를 둘 다 넣어야 열려요.'; await hero3d();
  $('bootwarn').innerHTML = me.boot_left ? '<div class="alert r"><h3>처음 비밀번호가 서버 설정 파일에 아직 적혀 있어요</h3><p>지금은 아무 일도 하지 않지만, 남겨 둘 이유가 없어요. 아래에서 비밀번호를 바꾸고, 서버 설정 파일(/etc/draen.env)에서 ADMIN_BOOTSTRAP 줄을 지워 달라고 개발 담당에게 말해 주세요.</p></div>' : '';
  if (me.role !== 'owner') { $('admins').innerHTML = `<p>지금 들어온 사람: <b>${esc(me.id)}</b> (${ROLE[me.role]})</p><p class="sample">관리자 목록은 총괄만 볼 수 있어요.</p>`; return; }
  const A = await api('GET', 'admins');
  $('admins').innerHTML = `<table class="stack"><thead><tr><th>아이디</th><th>역할</th><th>휴대폰 인증</th><th>마지막 접속</th><th>관리</th></tr></thead><tbody>${A.rows.map(r => `<tr><td><b>${esc(r.id)}</b></td><td>${ROLE[r.role] || esc(r.role)}</td><td>${no ? pill('y', '꺼짐') : r.totp_ok ? pill('g', '연결됨') : pill('y', '아직 안 함')}</td><td>${when(r.last_login)}</td><td><div class="btns flat"><button type="button" class="small" data-adm="logout" data-id="${esc(r.id)}">로그아웃시키기</button>${no ? '' : `<button type="button" class="small" data-adm="otp" data-id="${esc(r.id)}">휴대폰 인증 다시</button>`}${r.id !== me.id ? `<button type="button" class="small" data-adm="remove" data-id="${esc(r.id)}">삭제</button>` : ''}</div></td></tr>`).join('')}</tbody></table>`; stack();
}
/* the 3D figures of the character screens: one bundle file, sent as it is (server/src/hero3d.js) */
async function hero3d() { const r = await api('GET', 'hero3d'), own = me.role === 'owner'; $('h3i').innerHTML = `<p>${r.tag ? pill('g', '3D로 나와요') + ` 파일 ${r.n}개 · ${(r.bytes / 1e6).toFixed(1)}MB · ${when(r.at)}에 올림` : pill('n', '그림으로 나와요') + ' 아직 올린 파일이 없어요.'}</p>` + (own ? `<div class="btns"><button type="button" id="h3up">파일 올리기</button>${r.tag ? '<button type="button" class="small" id="h3no">내리고 그림으로</button>' : ''}</div><input type="file" id="h3f" accept=".h3" hidden><p id="h3m" role="status"></p>` : ''); }
document.addEventListener('click', e => { if (e.target.id === 'h3up') $('h3f').click();
  if (e.target.id === 'h3no') confirmBox('3D 캐릭터를 내릴까요?', ['선택창에 그림 캐릭터가 나와요.', '다시 쓰려면 파일을 한 번 더 올려야 해요.'], '', '내리기', async () => { try { await api('POST', 'hero3d/clear', {}); toast('내렸어요. 이제 그림으로 나와요.'); await hero3d(); } catch (x) { if (x.message !== 'login') toast(say(x.message)); } }); });
document.addEventListener('change', async e => { if (e.target.id !== 'h3f' || !e.target.files[0]) return; const f = e.target.files[0], b = $('h3up'); b.disabled = true; $('h3m').textContent = '올리는 중이에요. 이 화면을 닫지 마세요.';
  try { const r = await fetch('/admin/api/hero3d', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/octet-stream', 'x-requested-with': 'draen-admin' }, body: f }), j = await r.json().catch(() => ({})); if (r.status === 401) { showLogin(); return; } if (!r.ok) throw new Error(j.err || 'server'); toast(`올렸어요. 3D 캐릭터 파일 ${j.n}개`); await hero3d(); }
  catch (x) { b.disabled = false; e.target.value = ''; $('h3m').textContent = x.message === 'bad_file' ? '3D 캐릭터 파일이 아니거나 도중에 깨졌어요. 지금 쓰던 것은 그대로예요.' : say(x.message); } });
$('af').addEventListener('submit', async e => { e.preventDefault(); $('aerr').textContent = '';
  try { await api('POST', 'admins', { id: $('aid').value.trim().toLowerCase(), pw: $('apw').value, role: $('arole').value }); $('af').reset(); toast('관리자를 추가했어요.'); await access(); } catch (x) { if (x.message !== 'login') $('aerr').textContent = say(x.message); } });

const ADM = { logout: ['로그아웃시키기', id => [`${id}의 모든 기기 로그인이 바로 끊겨요.`, me.otp_off ? '비밀번호는 그대로예요.' : '비밀번호와 휴대폰 인증은 그대로예요.'], '로그아웃시켰어요.'], otp: ['휴대폰 인증 다시 연결', id => [`${id}의 휴대폰 인증이 지워지고 로그인이 모두 끊겨요.`, '다음에 들어올 때 인증 앱을 처음부터 다시 연결해야 해요.', '휴대폰을 잃어버렸거나 바꿨을 때 써요.'], '다음 로그인 때 다시 연결하게 했어요.'], remove: ['관리자 삭제', id => [`${id}는 더 이상 들어올 수 없어요.`, '그 사람이 한 일의 기록은 그대로 남아요.'], '삭제했어요.'] };
$('admins').addEventListener('click', e => { const k = e.target.dataset.adm, id = e.target.dataset.id, A = ADM[k]; if (!A) return;
  confirmBox(`${A[0]}: ${id}`, A[1](id), '', A[0], async () => { await api('POST', 'admins/' + k, { id }); toast(A[2]); if (k !== 'remove' && id === me.id) return showLogin(); await access(); }); });
$('pf').addEventListener('submit', async e => { e.preventDefault(); $('perr').textContent = ''; if ($('pnpw').value !== $('pnpw2').value) { $('perr').textContent = '새 비밀번호 두 칸이 서로 달라요.'; return; }
  try { await api('POST', 'me/password', { pw: $('ppw').value, npw: $('pnpw').value }); $('pf').reset(); toast('비밀번호를 바꿨어요.'); } catch (x) { if (x.message !== 'login') $('perr').textContent = say(x.message); } });
$('gf').addEventListener('submit', e => { e.preventDefault(); $('gerr').textContent = ''; const id = $('gid').value.trim().toLowerCase(), pw = $('gpw').value, no = t => { $('gerr').textContent = t; };
  if (pw !== $('gpw2').value) return no('새 비밀번호 두 칸이 서로 달라요.'); if (pw.length < 6 || !/[A-Za-z]/.test(pw) || !/[0-9]/.test(pw)) return no('비밀번호는 영어와 숫자를 섞어 6자 이상이어야 해요.');
  confirmBox(`게임 계정 비밀번호 바꾸기: ${id}`, ['이 계정의 로그인이 모든 기기에서 바로 끊겨요.', '캐릭터와 아이템은 그대로예요.'], '바꾼 사실만 작업 기록에 남아요. 비밀번호는 남지 않아요.', '바꾸기',
    async () => { try { const r = await api('POST', 'accounts/password', { id, pw }); $('gf').reset(); toast(`비밀번호를 바꿨어요. (캐릭터 ${r.chars}명은 그대로)`); } catch (x) { if (x.message !== 'login') no(say(x.message)); } }); });
$('outall').addEventListener('click', () => confirmBox('모든 기기에서 로그아웃', ['이 기기를 포함해 내 로그인이 모두 끊겨요.', me.otp_off ? '다시 들어오려면 비밀번호가 필요해요.' : '다시 들어오려면 비밀번호와 인증 숫자가 필요해요.'], '', '로그아웃', async () => { await api('POST', 'me/logout_all', {}); showLogin(); }));

/* narrow screens: each cell says which column it is */
function stack() { for (const c of document.querySelectorAll('.stack td:not([data-l])')) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; const h = c.closest('table').rows[0].cells[i]; c.dataset.l = h ? h.textContent : ''; } }

$('no').addEventListener('click', () => $('dlg').close());
$('yes').addEventListener('click', async () => { const fn = dlgDo; dlgDo = null; $('dlg').close(); if (!fn) return; try { await fn(); } catch (e) { if (e.message !== 'login') toast(say(e.message)); } });

/* the game is not open yet: there is no copy of the saves (server/src/hold.js). Only this is shown, until it is */
async function hold(H) { H = H || await api('GET', 'hold'); $('holdi').innerHTML = `<div class="alert r"><h3>사본을 만들지 못했어요</h3><p>${esc(H.why)}</p></div><p>마지막으로 해 본 때: ${when(H.t)} · 저장된 캐릭터 ${num(H.chars)}명</p>`;
  $('holdn').textContent = `스스로도 5분마다 다시 해 봐요. 다음은 ${hm(H.next)}쯤이에요. 사본이 만들어지면 서버를 다시 켜지 않아도 바로 열려요. 여기서 들어오고 나간 기록은 게임이 열릴 때 저장돼요.`; }
$('holdgo').addEventListener('click', async () => { const b = $('holdgo'); b.disabled = true; try { const r = await api('POST', 'hold/retry', {}); toast(r.ok ? '사본을 만들었어요. 이제 게임에 들어올 수 있어요.' : '아직 만들지 못했어요.'); if (r.ok) await start(); else await hold(r); } catch (e) { if (e.message === 'not_found') await start(); else if (e.message !== 'login') toast(say(e.message)); } b.disabled = false; });

async function start() {
  try { me = await api('GET', 'me'); } catch (e) { return; }
  $('tabs').hidden = !!me.hold; $('hold').hidden = !me.hold;
  if (me.hold) { $('login').hidden = true; $('app').hidden = false; $('who').textContent = `${me.id} · ${ROLE[me.role] || me.role}`; for (const [t] of TABS) $(t).hidden = true; $('holdgo').hidden = me.role === 'viewer'; try { await hold(); } catch (e) { }
    clearInterval(timer); timer = setInterval(async () => { if (document.hidden || $('holdgo').disabled) return; try { const m = await api('GET', 'me'); if (m.hold) await hold(); else await start(); } catch (e) { } }, 15000); return; }
  $('login').hidden = true; $('app').hidden = false; document.body.classList.toggle('view', me.role !== 'owner'); $('who').textContent = `${me.id} · ${ROLE[me.role] || me.role}`;
  tabs(); if (cur() !== 'home') { try { await home(); } catch (e) { } } show();
  clearInterval(timer); timer = setInterval(async () => { if (document.hidden) return; try { if ((await api('GET', 'me')).hold) { if ($('dlg').open) $('dlg').close(); return start(); } } catch (e) { if (e.message === 'login') return; } if ($('dlg').open) return; const k = cur(); if (k === 'drop' && (changes().length || OW.typed())) return; if (k === 'watch' && document.activeElement && document.activeElement.tagName === 'TEXTAREA') return; if (k === 'access' || k === 'trial' || /^o(drop|shop|chg|legend|lbook)$/.test(k)) return; if (k === 'skill' && (Object.keys(skEd).length || OW.typed())) return; load(k); if (k !== 'home') home().catch(() => { }); }, 60000);
}
start();
})();

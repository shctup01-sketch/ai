#!/usr/bin/env python3
"""Drop guide page: python3 dropgen.py <drop.json from dump1.js> <fixed.json from dump2.js> <template.html> <out.html>
Mirrors loot() / killMob() in rpg/index.html (offline rules) and writes the data the page renders."""
import sys, json
D = json.load(open(sys.argv[1])); FX = json.load(open(sys.argv[2])); MT, IT, DROPX, EARLY = D['MT'], D['IT'], D['DROPX'], D['EARLY']
EL = D['RULE']['eliteP']
KIND = {'wpn': '무기', 'armor': '갑옷', 'helm': '투구', 'cloak': '망토', 'shirt': '셔츠', 'gloves': '장갑', 'boots': '장화', 'shield': '방패', 'neck': '목걸이', 'ring': '반지', 'ear': '귀걸이', 'belt': '벨트'}
def who(it):   # which classes can wear it (canWear in the game)
    if it['k'] == 'wpn': wt = it['wt']; return '궁' if 'bow' in wt else '마' if wt == 'staff' else '기'
    c = it.get('cls'); return '기궁마' if not c else ''.join(n for k, n in (('k', '기'), ('a', '궁'), ('m', '마')) if k in c)
def gear(i):
    it = IT[i]; s = ''
    if it['k'] == 'wpn': s = '공격 1~%d%s' % (it['ws'][1], ' +%d' % it['add'] if it['add'] else '')
    elif it.get('ac') is not None: s = '방어 %d' % it['ac']
    o = it.get('o') or {}; ex = [('%s +%s' % (n, o[k])) for k, n in (('hp', 'HP'), ('mp', 'MP'), ('str', '힘'), ('dex', '민첩'), ('int', '지능'), ('dmg', '추가 피해'), ('hit', '명중'), ('mv', '이동'), ('dr', '피해 감소'), ('ev', '회피'), ('mr', '마법 저항'), ('mpr', 'MP 회복'), ('crit', '치명')) if o.get(k)]
    return {'n': it['n'], 'k': KIND.get(it['k'], it['k']), 'w': who(it), 's': ' · '.join([s] + ex if s else ex)}
def mats(lv): return ['m_hide', 'm_bone'] if lv <= 5 else ['m_moss', 'm_bone'] if lv <= 10 else ['m_fang', 'm_sap'] if lv <= 15 else [] if lv <= 25 else ['m_ash'] if lv <= 30 else ['m_bear'] if lv <= 35 else []
def mob(tid):
    T = MT[tid]; lv = T['lv']; boss = bool(T.get('boss')); pe = 1.0 if T.get('elite') else 0.0 if boss else EL   # chance this one is an elite
    rw = 1 + (0.5 * EL if not T.get('elite') and not boss else 0)                                             # a rolled elite pays 1.5x
    d = []   # [label, chance per kill (0..1), quantity text, class: g gear / u unique gear / p potion / m material / s scroll]
    if lv <= 10 and not boss: d.append(['초반 장비 1개 (%s)' % ('Lv1~5 목록' if lv <= 5 else 'Lv6~10 목록'), 0.03 * (1 - pe) + 0.08 * pe, '', 'g'])
    for x in DROPX.get(tid, []):
        it = IT[x[0]]; p = x[1] if x[1] >= 1 else x[1] * (1 + 0.5 * pe); q = '%d~%d개' % (x[2], x[3]) if len(x) > 2 else ''
        d.append([it['n'], min(1, p), q, 'u' if it['k'] in KIND else 'p' if it['k'] == 'use' else 'm'])
    if boss: d.append([IT['hp2']['n'], 1, '5개', 'p']); d.append([IT['scrA']['n'], 1, '1개', 's']); d.append([IT['scrW']['n'], 0.5, '1개', 's'])
    else: pid = 'hp3' if lv >= 55 else 'hp2' if lv >= 30 else 'hp1'; d.append([IT[pid]['n'], min(1, T['pot'] * (2.5 if lv <= 10 else 1)), '', 'p'])
    if T.get('bp'): d.append(['강화 물약 (용기·신속·지혜 중)', 1, '%d개' % T['bp'], 'p'])
    for m in mats(lv): d.append([IT[m]['n'], 0.2 if any(k in m for k in ('bone', 'fang', 'sap')) else 0.25, '1~2개', 'm'])
    d.append(['주문서 1장 (귀환·순간이동·확인 중)', 0.03, '', 's'])
    if lv >= 30: d.append(['강화 주문서 (무기 40% · 방어구 60%)', 0.0005, '', 's'])
    if pe: d.append([IT['m_shard']['n'] + ('' if pe == 1 else ' (정예일 때)'), 0.1 * pe, '', 'm'])
    if pe and lv >= 20: d.append([IT['m_mstone']['n'] + ('' if pe == 1 else ' (정예일 때)'), 0.03 * pe, '', 'm'])
    return {'n': T['name'], 'lv': lv, 'hp': T['hp'], 'exp': round(T['exp'] * rw, 1), 'gold': round(T['gold'] * rw, 1), 'ag': 1 if T.get('aggro') else 0, 'el': 1 if T.get('elite') else 0, 'boss': 1 if boss else 0, 'd': d}
M = {}; Z = []
def zone(name, kind, pairs):   # pairs: [(type id, weight)]
    tot = sum(w for _, w in pairs); ms = []
    for t, w in pairs:
        if t not in M: M[t] = mob(t)
        ms.append([t, round(w / tot, 4)])
    ms.sort(key=lambda a: (M[a[0]]['lv'], M[a[0]]['n'])); lvs = [M[t]['lv'] for t, _ in ms]
    e = lambda f: sum(w * f(M[t]) for t, w in ms)
    cls = lambda c: e(lambda m: sum(x[1] for x in m['d'] if x[3] == c))
    Z.append({'n': name, 'k': kind, 'lo': min(lvs), 'hi': max(lvs), 'm': ms, 'gold': round(e(lambda m: m['gold']) * 100), 'exp': round(e(lambda m: m['exp']) * 100),
              'g': round(cls('g') * 100, 2), 'u': round(cls('u') * 100, 3), 'p': round(e(lambda m: sum(x[1] * (5 if x[2] == '5개' else 1) for x in m['d'] if x[3] == 'p')) * 100, 1), 'mt': round(e(lambda m: sum(x[1] * (1.5 if '~' in x[2] else 1) for x in m['d'] if x[3] == 'm')) * 100, 1)})
ORDER = ['마을 앞 초원', '동쪽 언덕', '서쪽 해안', '초원 안쪽', '북쪽 풍차 들판', '남쪽 끝']
for n in ORDER:
    if n in FX: zone('바람결 마을 · ' + n, '시작 지역', list(FX[n].items()))
zone('바람결 마을 · 남서쪽 보스', '보스', [('boss', 1)])
for z in D['zones']:
    if z.get('m'):
        c = {}
        for t in z['m']: c[t] = c.get(t, 0) + 1
        zone(z['n'], '던전' if z['k'] == 4 else '필드', list(c.items()))
Z.sort(key=lambda z: (z['k'] != '시작 지역' and z['k'] != '보스', z['lo'] if z['k'] not in ('시작 지역', '보스') else 0))
data = {'Z': Z, 'M': M, 'E': [[gear(i) for i in L] for L in EARLY]}
tpl = open(sys.argv[3], encoding='utf-8').read(); assert '/*DATA*/' in tpl
open(sys.argv[4], 'w', encoding='utf-8').write(tpl.replace('/*DATA*/', json.dumps(data, ensure_ascii=False, separators=(',', ':'))))
u = [(z['n'], z['u']) for z in Z if z['u']]; print(len(Z), 'zones', len(M), 'monsters; zones with unique gear:', u)
print('gear zones:', [(z['n'], z['g']) for z in Z if z['g']]); print('bytes', len(json.dumps(data, ensure_ascii=False)))

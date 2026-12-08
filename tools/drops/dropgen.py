#!/usr/bin/env python3
"""Drop guide page: python3 dropgen.py <drop.json from dump1.js> <fixed.json from dump2.js> <template.html> <out.html>
Reads the tables the game runs with (DROP / DPOOL, written by build.py) and mirrors loot() / killMob() in rpg/index.html (offline rules)."""
import sys, json
D = json.load(open(sys.argv[1])); FX = json.load(open(sys.argv[2])); MT, IT, DROP, POOL = D['MT'], D['IT'], D['DROP'], D['DPOOL']
EL = D['RULE']['eliteP']
KIND = {'wpn': '무기', 'armor': '갑옷', 'helm': '투구', 'cloak': '망토', 'shirt': '셔츠', 'gloves': '장갑', 'boots': '장화', 'shield': '방패', 'neck': '목걸이', 'ring': '반지', 'ear': '귀걸이', 'belt': '벨트'}
TR = {'P': ('체력 물약', '체력 물약을 둘 중 한 마리꼴로 1~2개, 마나 물약도 가끔'), 'M': ('마나 물약', '마나 물약을 40% 확률로 1~2개'), 'C': ('용기의 물약', '기사용 강화 물약(용기)을 9% 확률로'),
      'H': ('사냥꾼의 물약', '궁수용 강화 물약(사냥꾼)을 9% 확률로'), 'W': ('지혜의 물약', '마법사용 강화 물약(지혜)을 9% 확률로'), 'S': ('신속 물약', '이동·공격이 빨라지는 신속 물약을 6% 확률로'),
      'G': ('루엔 주머니', '루엔을 늘 2.2배, 5% 확률로 8~12배짜리 주머니'), 'J': ('대박', '1.5% 확률로 루엔 30~50배, 한 단계 위 장비, 마력석, 강화 주문서'), 'X': ('무기', '그 레벨대 무기를 2% 확률로'),
      'A': ('방어구', '그 레벨대 갑옷·투구·방패 등을 2.5% 확률로'), 'R': ('장신구', '그 레벨대 목걸이·반지·귀걸이·벨트를 1.2% 확률로'), 'T': ('재료', '제작 재료를 2.2배 자주, 한 번에 1~3개'), 'Z': ('주문서', '주문서를 16% 확률로, 축복·강화 주문서도 가끔')}
def who(it):
    if it['k'] == 'wpn': wt = it['wt']; return '궁' if 'bow' in wt else '마' if wt == 'staff' else '기'
    c = it.get('cls'); return '기궁마' if not c else ''.join(n for k, n in (('k', '기'), ('a', '궁'), ('m', '마')) if k in c)
def gear(i):
    it = IT[i]; s = ''
    if it['k'] == 'wpn': s = '공격 1~%d%s' % (it['ws'][1], ' +%d' % it['add'] if it['add'] else '')
    elif it.get('ac') is not None: s = '방어 %d' % it['ac']
    o = it.get('o') or {}; ex = [('%s +%s' % (n, o[k])) for k, n in (('hp', 'HP'), ('mp', 'MP'), ('str', '힘'), ('dex', '민첩'), ('int', '지능'), ('dmg', '추가 피해'), ('hit', '명중'), ('mv', '이동'), ('dr', '피해 감소'), ('ev', '회피'), ('mr', '마법 저항'), ('mpr', 'MP 회복'), ('crit', '치명')) if o.get(k)]
    return {'n': it['n'], 'k': KIND.get(it['k'], it['k']), 'w': who(it), 's': ' · '.join([s] + ex if s else ex)}
bandLv = lambda b: 'Lv%d~%d' % (b * 5 - 4, b * 5)
def label(k):
    if k == '@s': return '주문서 1장 (귀환·순간이동·확인 중)', 's'
    if k == '@z': return '특수 주문서 1장 (축복·신성한 갑옷·해제 중)', 's'
    if k == '@e': return '강화 주문서 (무기 40% · 방어구 60%)', 'j'
    if k == '@b': return '강화 물약 (용기·사냥꾼·지혜 중)', 'p'
    if k == '$': return '루엔 주머니', 'j'
    if k[0] == '@': b = int(k[2:]); return '%s 1개 (%s 목록)' % ({'g': '장비', 'w': '무기', 'a': '방어구', 'r': '장신구'}[k[1]], bandLv(b)), 'g'
    it = IT[k]; return it['n'], ('g' if it['k'] in KIND else 'm' if it['k'] == 'mat' else 'p' if k[:2] in ('hp', 'mp') or k in ('pc', 'ph', 'pw', 'ps') else 's')
def mob(tid):
    T = MT[tid]; lv = T['lv']; boss = bool(T.get('boss')); pe = 1.0 if T.get('elite') else 0.0 if boss else EL; em = 1 + 0.5 * pe
    rw = 1 + (0.5 * EL if not T.get('elite') and not boss else 0); tr, gm, L = DROP[tid]; d = []; jack = 0
    for x in L:
        k, p = x[0], (1 if x[1] >= 1 else min(1, x[1] * em)); a, b = (x[2], x[3]) if len(x) > 3 and x[2] else (1, 1); n, c = label(k)
        if k == '$': jack += p * (a + b) / 2; q = '루엔 %d~%d배' % (a, b)
        else: q = '' if a == b == 1 else '%d개' % a if a == b else '%d~%d개' % (a, b)
        if len(x) > 4 and x[4]: c = 'u'
        o = next((e for e in d if e[0] == n and e[2] == q), None)
        if o: o[1] = min(1, o[1] + p)
        else: d.append([n, p, q, c, (a + b) / 2])
    d.sort(key=lambda e: {'u': 0, 'j': 1, 'g': 2, 'p': 3, 's': 4, 'm': 5}[e[3]])
    return {'n': T['name'], 'lv': lv, 'hp': T['hp'], 'exp': round(T['exp'] * rw, 1), 'gold': round(T['gold'] * rw * gm + T['gold'] * jack, 1), 'ag': 1 if T.get('aggro') else 0, 'el': 1 if T.get('elite') else 0, 'boss': 1 if boss else 0, 'tr': tr, 'd': d}
M = {}; Z = []
def zone(name, kind, pairs):
    tot = sum(w for _, w in pairs); ms = []
    for t, w in pairs:
        if t not in M: M[t] = mob(t)
        ms.append([t, round(w / tot, 4)])
    ms.sort(key=lambda a: (M[a[0]]['lv'], M[a[0]]['n'])); lvs = [M[t]['lv'] for t, _ in ms]
    e = lambda f: sum(w * f(M[t]) for t, w in ms); cls = lambda cs, q=0: e(lambda m: sum(x[1] * (x[4] if q else 1) for x in m['d'] if x[3] in cs and x[0] != '루엔 주머니'))
    Z.append({'n': name, 'k': kind, 'lo': min(lvs), 'hi': max(lvs), 'm': ms, 'gold': round(e(lambda m: m['gold']) * 100), 'exp': round(e(lambda m: m['exp']) * 100),
              'g': round(cls('gu') * 100, 2), 'p': round(cls('p', 1) * 100, 1), 'mt': round(cls('m', 1) * 100, 1), 'tr': ''.join(sorted(set(M[t]['tr'] for t, _ in ms)))})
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
cnt = {}
for t in DROP: cnt[DROP[t][0]] = cnt.get(DROP[t][0], 0) + 1
BAND = {}   # each item's own band = the lowest pool it is in
for k, L in POOL.items():
    if k[0] == 'g':
        for i in L: BAND[i] = min(BAND.get(i, 99), int(k[1:]))
E = [[bandLv(b), [gear(i) for i in sorted((i for i in BAND if BAND[i] == b), key=lambda i: (list(KIND).index(IT[i]['k']), IT[i]['n']))]] for b in range(1, 15)]
data = {'Z': Z, 'M': M, 'E': E, 'T': [[k, v[0], v[1], cnt.get(k, 0)] for k, v in TR.items()]}
tpl = open(sys.argv[3], encoding='utf-8').read(); assert '/*DATA*/' in tpl
open(sys.argv[4], 'w', encoding='utf-8').write(tpl.replace('/*DATA*/', json.dumps(data, ensure_ascii=False, separators=(',', ':'))))
print(len(Z), 'zones', len(M), 'monsters; bytes', len(json.dumps(data, ensure_ascii=False)))
for z in Z[:3] + Z[20:22] + Z[-2:]: print(z['n'], z['lo'], z['hi'], 'gear', z['g'], 'pot', z['p'], 'mat', z['mt'], 'gold', z['gold'], z['tr'])

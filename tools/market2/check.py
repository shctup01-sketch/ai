# 새 시장이 지금 시장의 규칙을 하나도 안 바꿨는지 검사한다.   python3 check.py <지금 rpg/world> <새 rpg/world> <props dir> <fill.json> <traffic.npz>
import sys, json, os, hashlib
import numpy as np
A, B, PD, FL, TR = sys.argv[1:6]; bad = 0; rd = lambda d, f: open(os.path.join(d, f), 'rb').read()
def say(ok, *a):
    global bad
    bad += not ok; print('통과' if ok else '실패', *a)
K = [f'{i}_{j}' for i in (48, 49) for j in (48, 49)]
say(all(rd(A, f'd_{k}.png') == rd(B, f'd_{k}.png') for k in K), '걸을 수 있는 칸·지역 자료(d_*.png) 네 장이 바이트까지 같다')
a, b = (json.loads(rd(d, 'world.json')) for d in (A, B)); gt = b['mkt'].pop('gt', None); m2 = {k: b['blocks'][f'{k}'][1] for k in K}
for k in K: b['blocks'][k][1] = a['blocks'][k][1]
say(a == b, 'world.json: 자판대 자리 %d곳, 상인, 문, 그 밖의 모든 값이 같다 (새 바닥 자리와 네 구역의 덧그림 목록만 다르다)' % len(a['mkt']['lots']))
p, q = (json.loads(rd(d, 'props.json')) for d in (A, B)); n = len(p['props']); PN = list(q['props']); say(list(q['props'].items())[:n] == list(p['props'].items()) and q['ph'][:len(p['ph'])] == p['ph'], '지금 물건 %d종의 그림과 번호가 그대로다 (새 물건 %d개는 뒤에 붙었다)' % (n, len(PN) - n))
lost, kept, add = [], 0, 0
for k in K:
    u, v = (np.frombuffer(rd(d, f'o_{k}.bin'), '<i2').reshape(-1, 3) for d in (A, B)); S = {tuple(r) for r in v.tolist()}; lost += [PN[r[0]] for r in u.tolist() if tuple(r) not in S]; kept += sum(tuple(r) in S for r in u.tolist()); add += int((v[:, 0] >= n).sum())
say(all(x.startswith(('tuft_', 'pebbles_salt_')) for x in lost), f'지금 놓인 물건 {kept}개는 자리까지 그대로, 뺀 {len(lost)}개는 모두 풀과 자갈 그림, 더한 것 {add}개')
op = np.load(TR)['open05']; F = json.load(open(PD + '/meta.json'))['foot']; P = {x['n']: x for x in json.load(open(FL))['solid']}; over = []
for nm, f in F.items():
    if not f or P[nm]['k'] == 'bunting': continue
    x0, z0, x1, z1 = f; X, Z = np.meshgrid(np.arange(x0, x1 + .01, .05), np.arange(z0, z1 + .01, .05)); over.append((float(op[(Z * 2).astype(int), (X * 2).astype(int)].mean()), nm))
g = [o for o in over if not o[1].startswith('foot')]; ft = [o for o in over if o[1].startswith('foot')]
say(max(g)[0] < .02, '짐 무더기 %d개가 모두 지금도 못 걷는 자리 안에 있다 (걷는 자리로 나온 넓이 최대 %.1f%%)' % (len(g), max(g)[0] * 100), sorted(g)[-3:])
print('     등대 발치의 작은 것 %d개: 걷는 자리로 나온 넓이 평균 %.0f%%, 최대 %.0f%%' % (len(ft), 100 * np.mean([o[0] for o in ft]), 100 * max(ft)[0]))
bn = [(x['x'] - x['L'] / 2, x['x'] + x['L'] / 2, x['z'], max(x['h'])) for x in P.values() if x['k'] == 'bunting']; SP, CP = .4794, .8776; cov = sum(op[int((z - h * CP / SP) * 2):int(z * 2) + 1, int(a * 2):int(b * 2) + 1].any() for a, b, z, h in bn)
say(cov == 0, f'깃발 줄 {len(bn)}개가 화면에서 걷는 자리를 하나도 안 가린다 ({cov}개)'); sys.exit(bad > 0)

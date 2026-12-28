# 구역 사이 이음매를 잰다: 맞닿은 두 줄이 한 그림 안의 이웃한 두 줄만큼 닮았는지.   python3 seam.py <ground dir>
import sys, numpy as np
from PIL import Image
D = sys.argv[1]; L = {(i, j): np.asarray(Image.open(f'{D}/s_{i}_{j}.png').convert('RGBA'), np.float32) for i in range(8) for j in range(8)}
def cor(a, b): m = (a[:, 3] > 250) & (b[:, 3] > 250); a, b = a[m, :3], b[m, :3]; return None if m.sum() < 200 else (float(np.corrcoef(a.mean(1), b.mean(1))[0, 1]), float(np.abs(a.mean(0) - b.mean(0)).max()))
R = []
for (i, j), u in L.items():
    for ax, k in (('가로', (i + 1, j)), ('세로', (i, j + 1))):
        if k not in L: continue
        v = L[k]; p, q, p2, q2 = (u[:, -1], v[:, 0], u[:, -2], v[:, 1]) if ax == '가로' else (u[-1], v[0], u[-2], v[1]); c, s1, s2 = cor(p, q), cor(p2, p), cor(q, q2)
        if c: R.append((c[0] - (s1[0] + s2[0]) / 2, c[1], ax, i, j, round(c[0], 3)))
R.sort(); print('이음매', len(R), '곳. 이웃한 두 줄의 닮은 정도가 그림 안쪽보다 얼마나 낮은가: 가장 나쁜 곳', [(round(r[0], 3), *r[2:]) for r in R[:3]], '평균 %.3f' % np.mean([r[0] for r in R]), '| 빛깔 차이 최대 %.1f / 255' % max(r[1] for r in R)); sys.exit(R[0][0] < -0.2)

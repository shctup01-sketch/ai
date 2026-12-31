# 스킬 그림의 색을 속성마다 다르게 (오너 2026-12-31). 원본은 git 313650ea 의 rpg/icons/skill_*.webp
# 쓰기: python -I -X utf8 skill_tone.py <원본 폴더> <나올 폴더>
import sys, os, numpy as np
from PIL import Image
A, B = sys.argv[1:3]; os.makedirs(B, exist_ok=True)
W = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], 'f4') / 255
# 어두운 곳, 가운데, 밝은 곳, 가장 밝은 곳의 색과 원래 색을 남기는 만큼
T = dict(water=(('0a1c30', '2b6095', '80b2d8', 'e8f4fb'), .20), wind=(('16211e', '5f8478', 'b4d2c2', 'f4fff6'), .10), earth=(('241606', '87591f', 'cf9a4c', 'f6dcab'), .12),
         steel=(('15161a', '6d7078', 'b9bcc2', 'f3f3f0'), .30), arcane=(('17102a', '5f4d80', 'a593c6', 'ece4f6'), .22), leaf=(('121a0d', '50663d', '9cb080', 'e9f0d8'), .20), light=(('2a2418', '9a8c6c', 'e2d8bc', 'fffdf2'), .40))
G = {'fire': 'fireball firestorm m_pillar m_meteor', 'water': 'm_frost m_tornado m_blizzard m_prison m_shower a_ice a_frost', 'wind': 'm_chain m_judge', 'earth': 'n_thorn n_root',
     'arcane': 'm_blink m_haste m_hole m_mshield m_stop focus', 'light': 'a_mark m_gheal m_heal m_mheal'}
K = {n: g for g, s in G.items() for n in s.split()}
kind = lambda n: K.get(n) or ('steel' if n[:2] == 'k_' or n in ('bash', 'warcry', 'whirl') else 'leaf' if n[:2] in ('n_', 'a_') or n in ('aim', 'volley', 'hawkeye') else None)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for f in sorted(os.listdir(A)):
    n = f[6:-5]
    if not f.startswith('skill_') or not f.endswith('.webp') or n in ('attack', 'auto'): continue
    im = Image.open(os.path.join(A, f)); al = im.getchannel('A') if im.mode in ('RGBA', 'LA') else None; x = np.asarray(im.convert('RGB'), 'f4') / 255; k = kind(n); l = x @ np.array([.2126, .7152, .0722], 'f4'); v = x.max(2)
    if k == 'fire': c = x * np.array([1.04, .86, .74], 'f4'); w = np.maximum(sm(x[..., 0] - x[..., 2], .06, .30), 0)                 # 불은 제 색 그대로, 조금 더 붉게
    else:
        C, keep = T[k]; P = np.stack([W(q) for q in C]); hi = np.percentile(l, 99.3); t = np.clip(l / max(hi, .35), 0, 1); c = np.stack([np.interp(t, (.0, .38, .74, 1.), P[:, i]) for i in range(3)], -1); c = c * (1 - keep) + x * keep; w = sm(l, .13, .34)
    g = l[..., None] * np.array([1.02, .86, .74], 'f4') * .80                                                                # 바탕은 화면 틀과 같은 어두운 돌빛
    y = g * (1 - w[..., None]) + c * w[..., None]; o = Image.fromarray((np.clip(y, 0, 1) * 255 + .5).astype('u1')); 
    if al is not None: o.putalpha(al)
    o.save(os.path.join(B, f), quality=90, method=6)

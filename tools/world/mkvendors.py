# Market people from the player sheets: the idle loop of every class facing the camera (sellers behind their stands) and facing away
# (shoppers looking at the goods), cut from rpg/chars/<id>/0.webp (row 0 = facing down, row 4 = facing up) into small NPC strips:
# rpg/npcs/v<id>_<f|b>.webp + rpg/npcs/vend.json (the same entry format as npcs.json; the game merges it into its NPC table).
# A whole idle sheet is 2304 x 1536 (14 MB once decoded); a strip is one row, trimmed, about 1/30 of that.
import json
import numpy as np
from PIL import Image
C = json.load(open('rpg/chars/chars.json')); out = {}
NM = {'knight': '기사', 'archer': '궁수', 'mage': '마법사', 'druid': '드루이드'}
for cid, c in C.items():
    if cid.startswith('_'): continue
    sh = Image.open('rpg/' + c.get('dir', f'chars/{cid}/') + '0.webp').convert('RGBA'); n = c['ka']['idle']['n']; ms = c['ka']['idle']['ms']
    for row, f in ((0, 'f'), (4, 'b')):
        cells = [sh.crop((k * 192, row * 192, k * 192 + 192, row * 192 + 192)) for k in range(n)]
        a = np.zeros((192, 192), bool)
        for im in cells: a |= np.array(im)[:, :, 3] > 6
        ys, xs = np.where(a); x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; w, h = x1 - x0, y1 - y0
        st = Image.new('RGBA', (w * n, h), (0, 0, 0, 0))
        for k, im in enumerate(cells): st.paste(im.crop((x0, y0, x1, y1)), (k * w, 0))
        p = f'npcs/v{cid}_{f}.webp'; st.save('rpg/' + p, quality=90, alpha_quality=95, method=6)
        out[f'v{cid}_{f}'] = {'name': NM.get(c['cls'], c['cls']), 's': p, 'idle': {'n': n, 'ms': ms}, 'talk': {'n': 0, 'ms': 100}, 'trim': [x0, y0, w, h]}
json.dump(out, open('rpg/npcs/vend.json', 'w'), ensure_ascii=False, separators=(',', ':'))
import os; print(len(out), 'strips', sum(os.path.getsize('rpg/' + v['s']) for v in out.values()) // 1024, 'KB')

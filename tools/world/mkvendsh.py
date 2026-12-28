# One-off repair: the medium stall's shadow file (zz_mk_vend + '_s.png') has the same name as the small stall's sprite
# (zz_mk_vend_s.png), so the atlas held the small stall's silhouette as the medium stall's shadow. Render the stall alone
# (node run.js <dir> "^zz_mk_vend$") and put its real shadow at the foot of its page.   python3 tools/world/mkvendsh.py <dir>
import sys, json, numpy as np
from PIL import Image, ImageFilter
D = sys.argv[1]; W = 'rpg/world'; J = json.load(open(f'{W}/props.json')); m = json.load(open(f'{D}/meta.json'))['zz_mk_vend']; p = J['props']['zz_mk_vend']; pg = p['sh'][0]
s = Image.open(f'{D}/zz_mk_vend_s.png').convert('RGBA').split()[3].filter(ImageFilter.GaussianBlur(1.2)); s = s.resize((s.width // 2, s.height // 2), Image.LANCZOS)
sa = np.array(s); ys, xs = np.where(sa > 6); x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1; s = s.crop((x0, y0, x1, y1))
sa = np.array(s, np.float32) / 255; t = np.clip((sa - 0.08) / 0.5, 0, 1); hard = t * t * (3 - 2 * t) * 112.0
si = Image.new('RGBA', s.size, (8, 10, 6, 0)); si.putalpha(Image.fromarray(hard.astype(np.uint8)))
im = Image.open(f'{W}/p{pg}.webp').convert('RGBA'); old = p['sh']; im.paste((0, 0, 0, 0), (old[1], old[2], old[1] + old[3], old[2] + old[4]))
y = im.height + 1; out = Image.new('RGBA', (im.width, y + si.height + 1), (0, 0, 0, 0)); out.paste(im, (0, 0)); out.paste(si, (1, y))
p['sh'] = [pg, 1, y, si.width, si.height, round(m['s'][0] + x0 * 2, 1), round(m['s'][1] + y0 * 2, 1)]; J['ph'][pg] = out.height
out.save(f'{W}/p{pg}.webp', 'WEBP', quality=90, alpha_quality=92, method=6); json.dump(J, open(f'{W}/props.json', 'w'), separators=(',', ':')); print(p['sh'], out.size)

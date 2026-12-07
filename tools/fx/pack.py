#!/usr/bin/env python3
"""Effect texture atlas for the game: python3 tools/fx/pack.py <dir with the unpacked VFX packs> -> rpg/fx/fx.webp + rpg/fx/fx.json
The packs' textures are grey-scale masks (Godot particle/shader inputs). Each chosen one becomes white with alpha = brightness, scaled
down to what a 2D effect needs; the game tints them and draws them additively (index.html: FXT / fxSp). fx.json: name -> [x, y, w, h]."""
import sys, os, glob, json
from PIL import Image
SRC = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx')
PICK = [  # name, path fragment (pack dir / file), size
 ('flash1', 'ImpactVFX*/**/flash_01.png', 192), ('flash3', 'ImpactVFX*/**/flash_03.png', 192), ('flare', 'ImpactVFX*/**/flare_02.png', 256), ('hit', 'FreeHitVfx/FreeHitVfx/**/t_stylizedhit_1.png', 224),
 ('ring', 'Stylized_Stone*/**/shockwave.png', 192), ('spike', 'Ultimate_Magic*/**/shockwave.png', 256), ('crack', 'Stylized_Stone*/**/crack_burst.png', 224), ('dust', 'Stylized_Stone*/**/dust.png', 128),
 ('glow', 'Ultimate_Lightning*/**/glow.png', 96), ('star', 'Ultimate_Lightning*/**/star.png', 128), ('bolt', 'Ultimate_Lightning*/**/impact.png', 256), ('streak', 'Ultimate_Lightning*/**/streak.png', 128),
 ('smoke', 'Ultimate_Magic*/**/smoke.png', 128), ('firecrack', 'Ultimate_Magic*/**/fire_cracks.png', 256), ('holy', 'Ultimate_Magic*/**/holy_sigil.png', 288), ('circle', 'Ultimate_Magic*/**/summon_circle.png', 320),
 ('swirl', 'Ultimate_Magic*/**/wind_swirl.png', 256), ('flame', 'Ultimate_Magic*/**/flame.png', 128), ('ember', 'Ultimate_Magic*/**/ember.png', 32), ('sparkle', 'Ultimate_Magic*/**/sparkle.png', 96),
 ('aura', 'Ultimate_Magic*/**/aura_glow.png', 128), ('frost', 'Ultimate_Magic*/**/frost_sigil.png', 256), ('vortex', 'Stylized_Water*/**/vortex_swirl.png', 256), ('ripple', 'Stylized_Water*/**/ripple_ring.png', 192),
 ('scorch', 'Ultimate_Meteor*/**/scorch.png', 256), ('tongues', 'Elemental_Vortex*/**/flame_tongues.png', 192), ('chip', 'Ultimate_Magic*/**/ice_chip.png', 48)]
ims = []
for name, pat, size in PICK:
    f = [p for p in glob.glob(os.path.join(SRC, pat), recursive=True) if '__MACOSX' not in p]; assert f, pat
    im = Image.open(f[0]).convert('RGBA'); r, g, b, a = im.split(); L = Image.merge('RGB', (r, g, b)).convert('L')
    from PIL import ImageChops
    al = ImageChops.multiply(L, a); w, h = im.size; k = size / max(w, h); al = al.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    ims.append((name, al))
# shelf packing, tallest first
ims.sort(key=lambda t: -t[1].height); W = 1024; x = y = rowh = 0; pos = {}
for name, al in ims:
    if x + al.width > W: x = 0; y += rowh + 2; rowh = 0
    pos[name] = [x, y, al.width, al.height]; x += al.width + 2; rowh = max(rowh, al.height)
H = y + rowh; A = Image.new('L', (W, H), 0)
for name, al in ims: A.paste(al, tuple(pos[name][:2]))
atlas = Image.merge('RGBA', (Image.new('L', (W, H), 255),) * 3 + (A,)); os.makedirs(OUT, exist_ok=True)
atlas.save(os.path.join(OUT, 'fx.webp'), quality=88, method=6, exact=True); json.dump(pos, open(os.path.join(OUT, 'fx.json'), 'w'), separators=(',', ':'))
print('fx atlas %dx%d, %d textures, %d KB' % (W, H, len(ims), os.path.getsize(os.path.join(OUT, 'fx.webp')) // 1024))

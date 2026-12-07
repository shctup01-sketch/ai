#!/usr/bin/env python3
"""Battle sound samples for the game: python3 tools/fx/snd.py <dir with the unpacked packs> -> rpg/snd/<name>.mp3
Sources (both CC0, opengameart.org): "80 CC0 RPG SFX" by rubberduck (dir a/), "RPG Sound Pack" by artisticdude (dir b/).
Each sample is cut to its sound (leading/trailing silence off), brought to the same peak, mono 44.1 kHz mp3 (every browser decodes it).
The game plays them through audio.js (SMP): k* blade hits, a* arrow thunks, m* spell bursts, y* struck creatures, d* dying, s* swings."""
import sys, os, subprocess, numpy as np
SRC = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/snd'); os.makedirs(OUT, exist_ok=True); SR = 44100
PICK = {'k1': 'a/blade_01.ogg', 'k2': 'a/blade_02.ogg', 'k3': 'a/blade_03.ogg', 'a1': 'a/wood_01.ogg', 'a2': 'a/wood_02.ogg', 'a3': 'a/wood_03.ogg',
        'm1': 'a/spell_02.ogg', 'm2': 'a/spell_01.ogg', 'm3': 'a/spell_fire_06.ogg', 'y0': 'a/creature_misc_01.ogg', 'y1': 'a/creature_hurt_01.ogg', 'y2': 'a/creature_hurt_02.ogg',
        'y3': 'a/creature_misc_05.ogg', 'd1': 'a/creature_die_01.ogg', 'd2': 'a/creature_roar_01.ogg',
        's1': 'b/RPG Sound Pack/battle/swing.wav', 's2': 'b/RPG Sound Pack/battle/swing2.wav', 's3': 'b/RPG Sound Pack/battle/swing3.wav'}
tot = 0
for name, f in PICK.items():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(SRC, f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).copy(); pk = np.abs(x).max(); on = np.where(np.abs(x) > pk * 0.02)[0]
    x = x[max(0, on[0] - 40):min(len(x), on[-1] + 800)] / pk * 0.89; n = min(len(x), 400); x[-n:] *= np.linspace(1, 0, n); x[:40] *= np.linspace(0, 1, 40)   # no clicks at the cuts
    p = os.path.join(OUT, name + '.mp3'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '80k', p], input=x.astype(np.float32).tobytes(), check=True)
    tot += os.path.getsize(p); print('%s %.2fs %d B' % (name, len(x) / SR, os.path.getsize(p)))
print('total %d KB' % (tot // 1024))

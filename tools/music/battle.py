#!/usr/bin/env python3
"""Battle theme for the game (rpg/snd/battle.mp3): an orchestral piece written here note by note and played by sampled instruments
(FluidR3_GM sound font, MIT licence) through fluidsynth — real recorded strings, horns, timpani and drums, not oscillators.

  apt-get install fluidsynth fluid-soundfont-gm ffmpeg; pip install mido numpy
  python3 tools/music/battle.py            # writes rpg/snd/battle.mp3

D minor, 132 bpm, 32 bars (58 s). The file is the loop plus its first second again: the game loops [0.25 s, 0.25 s + LOOP), and since the
audio is periodic over that stretch the loop is seamless whatever padding the mp3 decoder adds. The hall tail of the last bar is folded
onto the first, so the join carries the ring of the ending like any other bar line.
"""
import os, random, subprocess, sys, tempfile, wave
import numpy as np, mido

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, 'rpg', 'snd', 'battle.mp3'); SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
BPM = 132; TPB = 480; BARS = 32; BEAT = 60 / BPM; LOOP = BARS * 4 * BEAT
random.seed(7)
N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def n(s):   # 'Bb3' -> midi
    p = N[s[0]]; i = 1
    while s[i] in '#b': p += 1 if s[i] == '#' else -1; i += 1
    return p + 12 * (int(s[i:]) + 1)
EV = []   # (tick, channel, note, velocity, length ticks)
def note(ch, t, m, d, v, hum=1):   # t, d in beats; a little human looseness in time and touch
    tt = t * TPB + (random.uniform(-7, 9) if hum else 0); vv = int(max(1, min(127, v + (random.uniform(-6, 6) if hum else 0))))
    EV.append((max(0, int(tt)), ch, m, vv, max(20, int(d * TPB))))

# channels: program, volume, pan, reverb send
CH = {0: (48, 118, 44, 70),    # violins (string ensemble), short ostinato notes
      1: (42, 110, 78, 60),    # cellos: the galloping figure
      2: (43, 90, 84, 55),    # contrabasses an octave under
      3: (60, 118, 50, 90),    # french horns: the tune
      4: (61, 96, 70, 80),     # brass section: chords and stabs
      5: (56, 102, 60, 80),     # trumpet: doubles the tune when it returns
      6: (47, 106, 64, 85),    # timpani
      7: (52, 78, 64, 110),    # choir aahs
      8: (116, 100, 58, 75),   # taiko
      10: (49, 84, 40, 80),    # slow strings under the bridge
      9: (48, 108, 64, 60)}    # orchestral percussion kit (channel 10)

# two bars a chord: (root, third, fifth, bass note)
def ch(r, minor=True, bass=None): r = n(r); return (r, r + (3 if minor else 4), r + 7, (bass and n(bass)) or r)
Dm, Bb, C, A, F, Gm, Am = ch('D3'), ch('Bb2', 0), ch('C3', 0), ch('A2', 0), ch('F3', 0), ch('G2'), ch('A2')
PROG = [Dm, Dm, Bb, Bb, C, C, A, A,            # A: the theme
        Dm, F, C, Gm, Bb, F, Gm, A,            # B: it moves on, a chord a bar
        Dm, Dm, Bb, Bb, C, C, A, A,            # A': the theme again, higher, with trumpet and voices
        Gm, Gm, Dm, Dm, Bb, C, A, A]           # bridge: pulls back, builds to the return

# the tune, per section: (start beat within the section, note, length in beats)
TUNE_A = [(0, 'D4', 1.5), (1.5, 'E4', .5), (2, 'F4', 1), (3, 'A4', 1), (4, 'G4', 1.5), (5.5, 'F4', .5), (6, 'E4', 2),
          (8, 'F4', 1.5), (9.5, 'G4', .5), (10, 'A4', 1), (11, 'Bb4', 1), (12, 'A4', 3), (15, 'F4', 1),
          (16, 'G4', 1.5), (17.5, 'A4', .5), (18, 'G4', 1), (19, 'E4', 1), (20, 'C4', 1.5), (21.5, 'E4', .5), (22, 'G4', 2),
          (24, 'A4', 2), (26, 'C#5', 1), (27, 'E5', 1), (28, 'A4', 3.5)]
TUNE_B = [(0, 'D5', 1), (1, 'A4', 1), (2, 'F4', 1), (3, 'A4', 1), (4, 'C5', 1.5), (5.5, 'A4', .5), (6, 'F4', 2),
          (8, 'E4', 1), (9, 'G4', 1), (10, 'C5', 1.5), (11.5, 'Bb4', .5), (12, 'Bb4', 1), (13, 'A4', 1), (14, 'G4', 2),
          (16, 'F4', 1), (17, 'Bb4', 1), (18, 'D5', 2), (20, 'C5', 1.5), (21.5, 'A4', .5), (22, 'F4', 2),
          (24, 'G4', 1), (25, 'Bb4', 1), (26, 'D5', 1), (27, 'G5', 1), (28, 'E5', 2), (30, 'C#5', 2)]
TUNE_C = [(0, 'G4', 3), (3, 'Bb4', 1), (4, 'D5', 4), (8, 'F4', 3), (11, 'A4', 1), (12, 'D5', 4),
          (16, 'D5', 2), (18, 'F5', 2), (20, 'E5', 2), (22, 'G5', 2), (24, 'A5', 4), (28, 'E5', 1), (29, 'C#5', 1), (30, 'A4', 2)]

for bar, (r, t3, f5, bs) in enumerate(PROG):
    T = bar * 4; sec = bar // 8; last = bar % 8 == 7; bridge = sec == 3; quiet = bridge and bar % 8 < 4
    # cellos and basses: da-dada da-dada, the last beat of every other bar climbing to the fifth
    for b in range(4):
        for k, on in enumerate([1, 0, 1, 1]):
            if not on or (quiet and k == 3): continue
            m = bs if not (bar % 2 and b == 3) else bs + 7
            v = (98 if k == 0 else 78) - (22 if quiet else 0); note(1, T + b + k * .25, m, .2, v); note(2, T + b + k * .25, m - 12, .2, v - 6)
    # violins: short eighths over the chord
    if not quiet:
        pat = [r, f5, t3, f5, r + 12, f5, t3, f5] if bar % 2 == 0 else [t3, f5, r + 12, f5, t3 + 12, r + 12, f5, t3]
        for k, m in enumerate(pat): note(0, T + k * .5, m + 12, .22, (86 if k % 2 == 0 else 72) + (8 if sec == 2 else 0))
    else:
        for m in (r + 12, t3 + 12, f5 + 12): note(10, T, m, 3.9, 62)
    # brass: a held chord under the theme, hits on the beat in the B section
    if sec in (0, 2) and bar % 2 == 0:
        for m in (r, f5, t3 + 12): note(4, T, m, 7.6, 60 + (10 if sec == 2 else 0))
    if sec == 1:
        for b in (0, 1.5, 3):
            for m in (r, t3, f5, r + 12): note(4, T + b, m, .35, 92)
    if bridge and not quiet:
        for m in (r, f5, t3 + 12): note(4, T, m, 3.8, 70 + (bar % 8 - 4) * 6)
    # voices: under the theme's return and the bridge
    if sec >= 2 and bar % 2 == 0:
        for m in (r + 12, t3 + 12, f5 + 12): note(7, T, m, 7.8, 70 if sec == 2 else 58)
    # timpani
    if not quiet:
        note(6, T, bs - 12 if bs - 12 >= 38 else bs, 1, 104); note(6, T + 2.5, bs - 12 if bs - 12 >= 38 else bs, .5, 84)
        if bar % 2: note(6, T + 3.5, (bs - 12 if bs - 12 >= 38 else bs) + 7, .5, 90)
    if last:   # roll into the next section
        for k in range(16): note(6, T + 2 + k * .125, n('A2'), .12, 58 + k * 4)
    # drums: bass drum and taiko drive it, snare answers in the B section, cymbal at each new section
    if bar % 8 == 0: note(9, T, 49, 2, 112 if sec != 3 else 84, 0)
    if not quiet:
        for b in (0, 2): note(8, T + b, n('D2'), .4, 118); note(9, T + b, 36, .3, 88)
        for b in (1.5, 3, 3.5): note(8, T + b, n('A2') if b != 3 else n('D2'), .3, 92)
        if sec == 1 or sec == 2:
            for b in (1, 3): note(9, T + b, 38, .2, 84)
            for k in range(8): note(9, T + k * .5 + .25, 42, .1, 40, 1)
    else:
        note(8, T, n('D2'), .6, 96)
        if bar % 2: note(8, T + 3, n('D2'), .3, 70); note(8, T + 3.5, n('D2'), .3, 82)
    if last:
        for k, m in enumerate([50, 50, 47, 47, 45, 45, 43, 41]): note(9, T + 2 + k * .25, m, .2, 86 + k * 4)

for sec, tune in enumerate([TUNE_A, TUNE_B, TUNE_A, TUNE_C]):
    for t, m, d in tune:
        T = sec * 32 + t; m = n(m)
        if sec == 0: note(3, T, m, d * .96, 104); note(3, T, m - 12, d * .96, 84)
        elif sec == 1: note(3, T, m - 12, d * .94, 100); note(0, T, m + 12, d * .9, 84)
        elif sec == 2: note(3, T, m, d * .96, 108); note(5, T, m + 12, d * .94, 96); note(3, T, m - 12, d * .96, 88)
        else: note(3, T, m - 12, d * .97, 82 + t); note(10, T, m, d * .97, 70 + t * .8)

mid = mido.MidiFile(ticks_per_beat=TPB); tr = mido.MidiTrack(); mid.tracks.append(tr); msgs = [(0, mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM)))]
for c, (prog, vol, pan, rev) in CH.items():
    if c != 9: msgs.append((0, mido.Message('program_change', channel=c, program=prog)))
    for cc, val in ((7, vol), (10, pan), (91, rev)): msgs.append((0, mido.Message('control_change', channel=c, control=cc, value=val)))
for t, c, m, v, d in EV: msgs.append((t, mido.Message('note_on', channel=c, note=m, velocity=v))); msgs.append((t + d, mido.Message('note_off', channel=c, note=m, velocity=0)))
msgs.append((int((BARS * 4 + 12) * TPB), mido.Message('note_on', channel=15, note=60, velocity=1))); msgs.append((int((BARS * 4 + 12.2) * TPB), mido.Message('note_off', channel=15, note=60)))
msgs.sort(key=lambda x: (x[0], x[1].type != 'note_off')); last = 0
for t, m in msgs: m.time = t - last; last = t; tr.append(m)

tmp = tempfile.mkdtemp(); mp = os.path.join(tmp, 'b.mid'); wp = os.path.join(tmp, 'b.wav'); lp = os.path.join(tmp, 'loop.wav'); mid.save(mp)
subprocess.run(['fluidsynth', '-ni', '-g', '0.55', '-r', '44100', '-o', 'synth.reverb.room-size=0.82', '-o', 'synth.reverb.damp=0.35', '-o', 'synth.reverb.level=0.85', '-o', 'synth.reverb.width=0.9',
                '-o', 'synth.chorus.active=0', '-o', 'synth.polyphony=512', '-F', wp, SF, mp], check=True, stdout=subprocess.DEVNULL)
w = wave.open(wp); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float64) / 32768
L = int(round(LOOP * sr)); body = a[:L].copy(); tail = a[L:L + 5 * sr]; body[:len(tail)] += tail                      # the ending rings on over the first bars
body /= max(1e-9, np.abs(body).max()) / 0.89; out = np.concatenate([body, body[:int(1.0 * sr)]])
o = wave.open(lp, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr); o.writeframes((out * 32767).astype(np.int16).tobytes()); o.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', lp, '-af', 'highpass=f=38,highshelf=f=3200:g=3.5', '-codec:a', 'libmp3lame', '-b:a', '128k', OUT], check=True)
rms = 20 * np.log10(np.sqrt((body ** 2).mean())); print(f'{OUT}: loop {LOOP:.3f} s, {os.path.getsize(OUT) / 1e6:.2f} MB, rms {rms:.1f} dBFS, notes {len(EV)}')
if len(sys.argv) > 1: import shutil; shutil.copy(lp, sys.argv[1])

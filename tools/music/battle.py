#!/usr/bin/env python3
"""Battle theme for the game (rpg/snd/battle.mp3): an orchestral piece written here note by note and played by sampled instruments
(FluidR3_GM sound font, MIT licence) through fluidsynth — real recorded strings, brass, timpani and drums, not oscillators.

  apt-get install fluidsynth fluid-soundfont-gm ffmpeg; pip install mido numpy
  python3 tools/music/battle.py            # writes rpg/snd/battle.mp3

D minor, 152 bpm, driven the whole way: low strings in running sixteenths accented 3+3+2, taiko and low brass on those accents, snare on the
back beats, the tune in trumpets and horns. Two parts in the one file, played by the game from fixed offsets (audio.js):
  0 s      the theme, 32 bars (50.53 s), and its first second again: looped over [0.25, 0.25 + LOOP), seamless since the audio is periodic there;
           the hall tail of the last bar is folded onto the first. It opens on a full hit, so it can start the instant a blow lands
  53 s     the way out: one full closing chord left to ring, started on a bar line of the theme as the theme is cut
"""
import os, random, subprocess, sys, tempfile, wave
import numpy as np, mido

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, 'rpg', 'snd', 'battle.mp3'); SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
BPM = 152; TPB = 480; BARS = 32; BEAT = 60 / BPM; LOOP = BARS * 4 * BEAT; OUT0 = 53.0
random.seed(11)
N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def n(s):   # 'Bb3' -> midi
    p = N[s[0]]; i = 1
    while s[i] in '#b': p += 1 if s[i] == '#' else -1; i += 1
    return p + 12 * (int(s[i:]) + 1)
EV = []   # (tick, channel, note, velocity, length ticks)
def note(ch, t, m, d, v, hum=1):   # t, d in beats; a little human looseness in time and touch
    tt = t * TPB + (random.uniform(-5, 7) if hum else 0); vv = int(max(1, min(127, v + (random.uniform(-6, 6) if hum else 0))))
    EV.append((max(0, int(tt)), ch, m, vv, max(20, int(d * TPB))))

# channels: program, volume, pan, reverb send
CH = {0: (48, 118, 44, 70),    # violins (string ensemble), short notes
      1: (42, 112, 78, 55),    # cellos: the running figure
      2: (43, 92, 84, 50),     # contrabasses an octave under
      3: (60, 116, 50, 85),    # french horns
      4: (61, 100, 70, 75),    # brass section: chords
      5: (56, 112, 58, 75),    # trumpets: the tune
      6: (47, 108, 64, 80),    # timpani
      7: (52, 80, 64, 110),    # choir aahs
      8: (116, 104, 58, 70),   # taiko
      10: (49, 90, 40, 80),    # slow strings
      11: (57, 110, 74, 65),   # trombones: stabs on the accents
      12: (58, 104, 80, 60),   # tuba under them
      9: (48, 110, 64, 55)}    # orchestral percussion kit (channel 10)

def ch(r, minor=True): r = n(r); return (r, r + (3 if minor else 4), r + 7)
Dm, Bb, C, A, F, Gm = ch('D3'), ch('Bb2', 0), ch('C3', 0), ch('A2', 0), ch('F3', 0), ch('G2')
PROG = [Dm, Dm, Bb, Bb, C, C, A, A,            # A: the theme
        Dm, F, C, Gm, Bb, F, Gm, A,            # B: call and answer, a chord a bar
        Dm, Dm, Bb, Bb, C, C, A, A,            # A': the theme again with everything in
        Gm, Gm, Dm, Dm, Bb, C, A, A]           # bridge: two bars to breathe, then the build back
ACC = (0, 3, 6, 8, 11, 14)                     # 3+3+2 over the bar's sixteen sixteenths

TUNE_A = [(0, 'D4', .75), (.75, 'D4', .25), (1, 'F4', .5), (1.5, 'A4', .5), (2, 'D5', 1.5), (3.5, 'C5', .5),
          (4, 'Bb4', .75), (4.75, 'A4', .25), (5, 'G4', .5), (5.5, 'A4', .5), (6, 'F4', 2),
          (8, 'Bb4', .75), (8.75, 'Bb4', .25), (9, 'D5', .5), (9.5, 'F5', .5), (10, 'E5', 1.5), (11.5, 'D5', .5),
          (12, 'C5', .75), (12.75, 'Bb4', .25), (13, 'A4', .5), (13.5, 'Bb4', .5), (14, 'D5', 2),
          (16, 'E5', .75), (16.75, 'E5', .25), (17, 'G5', .5), (17.5, 'E5', .5), (18, 'C5', 1.5), (19.5, 'D5', .5),
          (20, 'E5', 1), (21, 'G5', 1), (22, 'E5', 2),
          (24, 'A4', .75), (24.75, 'A4', .25), (25, 'C#5', .5), (25.5, 'E5', .5), (26, 'A5', 1.5), (27.5, 'G5', .5),
          (28, 'E5', 1), (29, 'C#5', 1), (30, 'A4', 1.5)]
TUNE_B = [(0, 'D4', .5), (.5, 'A3', .5), (1, 'D4', .5), (1.5, 'F4', .5), (2, 'A4', 2),
          (4, 'A4', .5), (4.5, 'F4', .5), (5, 'C4', .5), (5.5, 'F4', .5), (6, 'A4', 1), (7, 'G4', 1),
          (8, 'G4', .5), (8.5, 'E4', .5), (9, 'C4', .5), (9.5, 'E4', .5), (10, 'G4', 2),
          (12, 'G4', .5), (12.5, 'D4', .5), (13, 'Bb3', .5), (13.5, 'D4', .5), (14, 'G4', 1), (15, 'A4', 1),
          (16, 'Bb4', 1.5), (17.5, 'A4', .5), (18, 'F4', 1), (19, 'D4', 1),
          (20, 'C4', .5), (20.5, 'F4', .5), (21, 'A4', .5), (21.5, 'C5', .5), (22, 'A4', 2),
          (24, 'Bb4', 1.5), (25.5, 'A4', .5), (26, 'G4', 1), (27, 'D4', 1),
          (28, 'E4', .75), (28.75, 'E4', .25), (29, 'A4', .5), (29.5, 'C#5', .5), (30, 'E5', 1.75)]
TUNE_C = [(0, 'G4', 3), (3, 'Bb4', 1), (4, 'D5', 3), (7, 'Bb4', 1), (8, 'A4', 3), (11, 'F4', 1), (12, 'D5', 4),
          (16, 'D5', 2), (18, 'F5', 2), (20, 'E5', 2), (22, 'G5', 2), (24, 'A5', 3), (27, 'G5', 1), (28, 'E5', 1), (29, 'C#5', 1), (30, 'A4', 1.5)]

for bar, (r, t3, f5) in enumerate(PROG):
    T = bar * 4; sec = bar // 8; k8 = bar % 8; last = k8 == 7; bridge = sec == 3; quiet = bridge and k8 < 2; build = bridge and k8 >= 2; full = sec in (1, 2) or (bridge and k8 >= 4)
    # cellos and basses: running sixteenths, the accents leaning out, the bar's last two notes stepping up to the fifth every other bar
    for k in range(16):
        m = r if not (bar % 2 and k >= 14) else f5
        if k in ACC: m = r if k < 14 or not bar % 2 else f5
        v = (106 if k in ACC else 68) - (26 if quiet else 0) + (k8 - 4) * 3 * build
        note(1, T + k * .25, m, .2, v); note(2, T + k * .25, m - 12, .2, v - 8) if k in ACC or k % 2 == 0 else None
    # violins: eighths over the chord in the first section, sixteenths once the fight is full on
    if quiet:
        for m in (r + 12, t3 + 12, f5 + 12): note(10, T, m, 3.9, 64)
    elif full:
        pat = [r + 12, f5, t3 + 12, f5] if bar % 2 == 0 else [t3 + 12, f5, r + 12, f5 + 12]
        for k in range(16): note(0, T + k * .25, pat[k % 4] + 12, .16, 88 if k in ACC else 66)
    else:
        pat = [r, f5, t3, f5, r + 12, f5, t3, f5] if bar % 2 == 0 else [t3, f5, r + 12, f5, t3 + 12, r + 12, f5, t3]
        for k, m in enumerate(pat): note(0, T + k * .5, m + 12, .22, 90 if k % 2 == 0 else 74)
    # trombones and tuba: short power chords on the accents (only the bar's corners in the first section)
    if not quiet:
        for k in (ACC if full else (0, 8, 14)):
            note(11, T + k * .25, r, .22, 104); note(11, T + k * .25, f5, .22, 98); note(12, T + k * .25, r - 12, .24, 104)
    # brass and voices holding the harmony
    if sec in (0, 2) and bar % 2 == 0:
        for m in (r, f5, t3 + 12): note(4, T, m, 7.6, 62 + (12 if sec == 2 else 0))
    if sec == 1:
        for m in (r, t3, f5, r + 12): note(4, T, m, 1.4, 86); note(4, T + 2, m, 1.4, 78)
    if build:
        for m in (r, f5, t3 + 12): note(4, T, m, 3.8, 62 + (k8 - 2) * 7)
    if sec >= 2 and bar % 2 == 0:
        for m in (r + 12, t3 + 12, f5 + 12): note(7, T, m, 7.8, 74 if sec == 2 else 60)
    # timpani
    tm = r - 12 if r - 12 >= 38 else r
    if not quiet:
        note(6, T, tm, .8, 108); note(6, T + 1.5, tm, .4, 84); note(6, T + 2, tm, .6, 96); note(6, T + 3.5, tm + 7 if bar % 2 else tm, .4, 92)
    if last:
        for k in range(16): note(6, T + 2 + k * .125, n('A2'), .12, 60 + k * 4)
    # drums: taiko on the accents, bass drum on one and three, snare on two and four with ghost notes, cymbals on the corners
    if k8 == 0: note(9, T, 49, 2, 116 if sec != 3 else 86, 0)
    if k8 == 4 and sec != 3: note(9, T, 57, 2, 96, 0)
    if quiet:
        note(8, T, n('D2'), .5, 100); note(8, T + 2, n('D2'), .4, 76); note(8, T + 3.5, n('D2'), .3, 84)
    else:
        for k in ACC: note(8, T + k * .25, n('D2') if k in (0, 8) else n('A2'), .25, 116 if k in (0, 8) else 96)
        for b in (0, 2): note(9, T + b, 36, .3, 96)
        if not (build and k8 < 4):
            for b in (1, 3): note(9, T + b, 38, .2, 96 if full else 80)
        if full:
            for b in (1.75, 3.75): note(9, T + b, 38, .1, 46)
            for k in range(16): note(9, T + k * .25, 42, .08, 46 if k % 4 == 0 else 30)
        if build:   # snare roll swelling through the build
            for k in range(32): note(9, T + k * .125, 38, .08, 22 + (k8 - 2) * 12 + k * .35)
    if last:
        for k, m in enumerate([50, 50, 48, 48, 47, 45, 43, 41]): note(9, T + 2 + k * .25, m, .2, 90 + k * 4)

for sec, tune in enumerate([TUNE_A, TUNE_B, TUNE_A, TUNE_C]):
    for t, m, d in tune:
        T = sec * 32 + t; m = n(m); st = .9 if d <= .5 else .96
        if sec == 0: note(5, T, m, d * st, 104); note(3, T, m - 12, d * st, 100)
        elif sec == 1: note(5, T, m + 12, d * st, 104); note(3, T, m, d * st, 100); note(3, T, m - 12, d * st, 84)
        elif sec == 2: note(5, T, m, d * st, 112); note(5, T, m + 12, d * st, 90) if m + 12 <= n('C6') else None; note(3, T, m - 12, d * st, 106); note(0, T, m + 12, d * .85, 84) if d >= 1 else None
        else: note(3, T, m - 12, d * .97, 84 + t * 0.7); note(10, T, m, d * .97, 72 + t * .7); note(5, T, m, d * .96, 70 + t) if t >= 16 else None

def render(ev, beats, cc=()):   # events -> stereo float array, with the hall's tail after the last beat
    mid = mido.MidiFile(ticks_per_beat=TPB); tr = mido.MidiTrack(); mid.tracks.append(tr); msgs = [(0, mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM)))]
    for c, (prog, vol, pan, rev) in CH.items():
        if c != 9: msgs.append((0, mido.Message('program_change', channel=c, program=prog)))
        for k, val in ((7, vol), (10, pan), (91, rev), (11, 127)): msgs.append((0, mido.Message('control_change', channel=c, control=k, value=val)))
    for t, c, k, val in cc: msgs.append((int(t * TPB), mido.Message('control_change', channel=c, control=k, value=int(val))))
    for t, c, m, v, d in ev: msgs.append((t, mido.Message('note_on', channel=c, note=m, velocity=v))); msgs.append((t + d, mido.Message('note_off', channel=c, note=m, velocity=0)))
    msgs.append((int((beats + 16) * TPB), mido.Message('note_on', channel=15, note=60, velocity=1))); msgs.append((int((beats + 16.2) * TPB), mido.Message('note_off', channel=15, note=60)))
    msgs.sort(key=lambda x: (x[0], x[1].type == 'note_on')); last = 0
    for t, m in msgs: m.time = t - last; last = t; tr.append(m)
    tmp = tempfile.mkdtemp(); mp = os.path.join(tmp, 'b.mid'); wp = os.path.join(tmp, 'b.wav'); mid.save(mp)
    subprocess.run(['fluidsynth', '-ni', '-g', '0.5', '-r', '44100', '-o', 'synth.reverb.room-size=0.75', '-o', 'synth.reverb.damp=0.4', '-o', 'synth.reverb.level=0.7', '-o', 'synth.reverb.width=0.9',
                    '-o', 'synth.chorus.active=0', '-o', 'synth.polyphony=512', '-F', wp, SF, mp], check=True, stdout=subprocess.DEVNULL)
    w = wave.open(wp); return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float64) / 32768
sr = 44100; a = render(EV, BARS * 4)
L = int(round(LOOP * sr)); body = a[:L].copy(); tail = a[L:L + 5 * sr]; body[:len(tail)] += tail                      # the ending rings on over the first bars
gain = 0.89 / max(1e-9, np.abs(body).max()); body *= gain

# the way out (lands on a bar line of the theme): one full D minor chord from the whole orchestra, kettledrum and cymbal with it, left to ring
EV = []; cc = [(k / 4, c, 11, 127 - 87 * min(1, k / 28)) for k in range(29) for c in (0, 4, 10, 7)]
for m in ('D2', 'A2', 'D3', 'F3', 'A3', 'D4', 'F4', 'A4', 'D5'): note(10, 0, n(m), 7, 104); note(0, 0, n(m), .5, 112)
for m in ('D3', 'A3', 'D4', 'F4'): note(4, 0, n(m), 4, 104)
for m in ('D4', 'A4'): note(3, 0, n(m), 5, 100)
for m in ('D4', 'F4', 'A4'): note(7, 0, n(m), 7, 70)
note(11, 0, n('D3'), 3, 104); note(12, 0, n('D2'), 4, 104); note(1, 0, n('D2'), 4.5, 110); note(2, 0, n('D1'), 4.5, 104); note(6, 0, n('D2'), 2, 118); note(8, 0, n('D2'), .6, 120); note(9, 0, 36, .4, 108, 0); note(9, 0, 49, 3, 104, 0)
outro = render(EV, 7, cc) * gain; outro = outro[:int(6.6 * sr)].copy(); f = int(1.5 * sr); outro[-f:] *= np.linspace(1, 0, f)[:, None] ** 2

out = np.zeros((int((OUT0 + 6.7) * sr), 2)); ext = np.concatenate([body, body[:sr]]); out[:len(ext)] = ext; out[int(OUT0 * sr):int(OUT0 * sr) + len(outro)] = outro; out = np.clip(out, -0.98, 0.98)
tmp = tempfile.mkdtemp(); lp = os.path.join(tmp, 'all.wav'); o = wave.open(lp, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr); o.writeframes((out * 32767).astype(np.int16).tobytes()); o.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', lp, '-af', 'highpass=f=38,highshelf=f=3200:g=3.5', '-codec:a', 'libmp3lame', '-b:a', '128k', OUT], check=True)
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)
print(f'{OUT}: {os.path.getsize(OUT) / 1e6:.2f} MB; loop {LOOP:.4f} s at 0 (rms {db(body):.1f} dB), way out at {OUT0} (peak {np.abs(outro).max():.2f}); notes {len(EV)}')
for i in range(4): print(f'  section {i}: rms {db(body[i * L // 4:(i + 1) * L // 4]):.1f} dB')
if len(sys.argv) > 1: import shutil; shutil.copy(lp, sys.argv[1])

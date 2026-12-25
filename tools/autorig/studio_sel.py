#!/usr/bin/env python3
"""The large figures of the character select / create screens, from the finished character GLBs (studio_bake.html bakeSel): seen level, as the yard's camera sees them.
   python3 tools/autorig/studio_sel.py bake <cid> <tmp> [i|a] [dirs]     (cid as in studio_jobs.py; i = idle in 8 directions, a = the class motion in direction 1)
   python3 tools/autorig/studio_sel.py pack <cid> <tmp>                  -> rpg/chars/sel/<cid>_[a][n][<item>_]<dir>.webp + sel.json
[a]: the motion, its frames trimmed (places: <cid>_act.json); [n]: the second body of druidt_* (spears). Frames lie in rows of `cols`. sel.json <cid>: {w h n cols ms ax ay hh items [nx: items of the n body, nms] mu, act: {w h ax ay n t(ms, one more than n) mu}, [nact]}"""
import sys, os, json, subprocess, glob
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '../..'); sys.path.insert(0, HERE); OUT = os.path.join(REPO, 'rpg/chars/sel')
from studio_jobs import C, idle
from studio_pack import ALIAS, BOWS
PX = 300; NI = 20; NA = 28
# The screens mix two pictures on the way from one to the next, so a face must not travel more than some two dots between them, or it is seen double ("stretched").
# (start, length, ms a picture): the bow idles breathe twice alike in one round, so half a round is a whole one; the others go there and back over a calm stretch (cosine). Measured with calm.py
CALM = {'knight_m': (.06, .11, 92), 'druidt_m': (.01, .03, 150), **{k: (0, .5, 128) for k in ('archer_m', 'archer_f', 'druid_m', 'druid_f')}}
def sidle(cid):
    import math
    c = CALM.get(cid.split(':')[0])
    if not c: return idle(cid, NI)
    return dict(clip='idle', u=[round((c[0] + (c[1] * f / NI if c[1] == .5 else c[1] * .5 * (1 - math.cos(2 * math.pi * f / NI)))), 4) for f in range(NI)])
item = lambda k: BOWS.get(k.replace('-', '_'), k.replace('-', '_'))


def bake(cid, tmp, what='ia', dirs='01234567', only=None):
    st, model, q, w, ni, atk, skill, ex = C[cid]; w = only.split(',') if only else w; tmp = f'{tmp}/{cid}'; J = []; o = {k: v for k, v in ex.items() if k == 'order'}; m = skill if skill and not cid.endswith(':th') else atk
    if 'i' in what:
        for d in dirs: J.append(dict(sel=1, pre=f'i{d}_', dirs=[int(d)], px=PX, w=3.8 if cid[:8] == 'druidt_m' else 3.0, h=3.1, y0=-.35, **sidle(cid), **o))
    if 'a' in what: J.append(dict(sel=1, pre='a1_', dirs=[1], px=PX, w=4.6, h=4.3 if cid[:8] == 'druidt_m' else 3.7, y0=-.45, clip=m['clip'], arc=1, n=NA, **{k: m[k] for k in('string', 'aim') if k in m}, **o))
    sys.exit(subprocess.run(['node', os.path.join(HERE, 'studio_bake.js'), f'set={st}&id={model}&{q}&w={",".join(w)}', tmp, json.dumps(J)]).returncode)


def box(a):
    from PIL import Image; import numpy as np
    f, w = a; m = np.asarray(Image.open(f).getchannel('A')) > 8; n = m.shape[1] // w; m = m.reshape(m.shape[0], n, w).any(1); ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(ys) else None


def strip(a):
    from PIL import Image, ImageFilter
    f, w, b, cols, dst, q = a; im = Image.open(f).convert('RGBA'); n = im.width // w; W, H = b[2] - b[0], b[3] - b[1]; o = Image.new('RGBA', (W * cols, H * -(-n // cols)))
    for i in range(n): o.paste(im.crop((i * w + b[0], b[1], i * w + b[2], b[3])), (i % cols * W, i // cols * H))
    r, g, bl, al = o.split(); c = Image.merge('RGB', (r, g, bl)).filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2)); c.putalpha(al)
    for t in dst: c.save(t, quality=q, method=6, alpha_quality=85)
    return os.path.getsize(dst[0]) * len(dst)


def trim(a):   # the motion's frames, each cut to what is in it, laid in rows: [sx, sy, w, h, x, y] per frame (x, y: its place in the box b)
    from PIL import Image, ImageFilter
    f, w, b, dst, q = a; im = Image.open(f).convert('RGBA'); n = im.width // w; R = []; P = []; x = y = rh = W = 0
    for i in range(n):
        c = im.crop((i * w + b[0], b[1], i * w + b[2], b[3])); bb = c.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
        if not bb: R.append(0); P.append(None); continue
        bb = (max(0, bb[0] - 1), max(0, bb[1] - 1), min(c.width, bb[2] + 1), min(c.height, bb[3] + 1)); c = c.crop(bb)
        if x + c.width > 4000: x = 0; y += rh + 2; rh = 0
        R.append([x, y, c.width, c.height, bb[0], bb[1]]); P.append(c); x += c.width + 2; rh = max(rh, c.height); W = max(W, x)
    o = Image.new('RGBA', (max(1, W), y + max(1, rh)))
    for r, c in zip(R, P):
        if c: o.paste(c, (r[0], r[1]))
    r, g, bl, al = o.split(); c = Image.merge('RGB', (r, g, bl)).filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2)); c.putalpha(al)
    for t in dst: c.save(t, quality=q, method=6, alpha_quality=85)
    return R, os.path.getsize(dst[0]) * len(dst)


def pack(cid, tmp):
    from PIL import Image; import numpy as np
    mp = f'{OUT}/sel.json'; man = json.load(open(mp)); sets = [('', f'{tmp}/{cid}')] + ([('n', f'{tmp}/{cid}:th')] if cid[:7] == 'druidt_' else []); e = {}; work = []; cut = []; keep = {f'{cid}_act.json'}
    with ProcessPoolExecutor(4) as ex:
        kinds = [k for k in 'ia' if glob.glob(f'{tmp}/{cid}/{k}?_.json')]
        if 'a' not in kinds: e.update({k: v for k, v in man.get(cid, {}).items() if k in ('act', 'nact')}); keep |= {f for f in os.listdir(OUT) if f.startswith(cid + '_') and f[len(cid) + 1:].startswith('a') and not f[len(cid) + 1:].startswith('ax')}
        for kind in kinds:
            S = [(n, f, json.load(open(sorted(glob.glob(f'{d}/{kind}?_.json'))[0])), os.path.basename(f)[:-4].split('_')) for n, d in sets for f in sorted(glob.glob(f'{d}/{kind}?_?_*.png'))]
            w = S[0][2]['w']; h = S[0][2]['h']; B = [b for b in ex.map(box, [(f, w) for _, f, _, _ in S]) if b]; b = (max(0, min(x[0] for x in B) - 4), max(0, min(x[1] for x in B) - 4), min(w, max(x[2] for x in B) + 4), min(h, max(x[3] for x in B) + 4))
            if b[0] <= 0 or b[1] <= 0 or b[2] >= w or b[3] >= h: print('  touches the frame:', cid, kind, b, w, h)
            nf = len(S[0][2]['u']); cols = max(1, min(nf, 4096 // (b[2] - b[0]))); its = {'': [], 'n': []}
            for n, f, j, p in S:
                d = p[1]; k = item('_'.join(p[2:])); names = [''] if k == 'body' else [x + '_' for x in ALIAS.get(k, []) + [k]]; dst = [f"{cid}_{'a' if kind == 'a' else ''}{n}{x}{d}.webp" for x in names]; keep |= set(dst); full = [f'{OUT}/{x}' for x in dst]; ql = 82 if k == 'body' else 78
                if kind == 'a': cut.append((f, w, b, full, ql))
                else: work.append((f, w, b, cols, full, ql))
                for x in names:
                    if x and x[:-1] not in its[n]: its[n].append(x[:-1])
            J = {n: json.load(open(sorted(glob.glob(f'{d}/{kind}?_.json'))[0])) for n, d in sets}; M = {n: [json.load(open(x))['mu'] for x in sorted(glob.glob(f'{d}/{kind}?_.json'))] for n, d in sets}; j = J['']
            g = dict(w=b[2] - b[0], h=b[3] - b[1], n=nf, cols=cols, ax=round(j['ax'] - b[0], 1), ay=round(j['ay'] - b[1], 1))
            if kind == 'i':
                body = np.asarray(Image.open(f"{sets[0][1]}/i1_1_body.png").getchannel('A'))[:, :w] > 200; ys = np.nonzero(body.any(1))[0]; ms = lambda j: CALM[cid][2] if cid in CALM else round(j['dur'] * 1000 / nf)
                e.update(g, ms=ms(j), hh=int(ys.max() - ys.min()), items=its[''] + its['n'])
                if its['n']: e.update(nx=its['n'], nms=ms(J['n']))
                if M[''][0]: e['mu'] = [m[0] for m in M['']]
            else:
                t = lambda j: [round(u * j['dur'] * 1000) for u in j['u']] + [round(j['dur'] * 1000) + 40]
                g.pop('cols'); e['act'] = dict(g, t=t(j))
                if M[''][0]: e['act']['mu'] = M[''][0][0]
                if its['n']: e['nact'] = dict(g, t=t(J['n']))
        tot = sum(ex.map(strip, work)); AR = {}
        for (f, w, b, full, q), (R, z) in zip(cut, ex.map(trim, cut)):
            tot += z
            for x in full: AR[os.path.basename(x)[len(cid) + 1:-6]] = R
        if cut: json.dump(AR, open(f'{OUT}/{cid}_act.json', 'w'), separators=(',', ':'))
    for f in os.listdir(OUT):
        if f.startswith(cid + '_') and f not in keep: os.remove(f'{OUT}/{f}')
    import fcntl; lk = open(f'{tmp}/.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX); man = json.load(open(mp))   # several characters may be packed at once
    man[cid] = e; t = json.dumps(man, indent=1, default=int); open(mp, 'w').write(t); print(cid, {k: v for k, v in e.items() if k not in('items', 'act', 'nact')}, e['act']['w'], e['act']['h'], round(tot / 1e6, 1), 'MB')


if __name__ == '__main__': (bake if sys.argv[1] == 'bake' else pack)(*sys.argv[2:])

"""Cuts a monster's sheets into its eight directions, so the game unpacks only the direction somebody faces (index.html, mobStrip).

    python -X utf8 tools/mobs/cutsheets.py <out folder> [--paint] <sprite names>        run at the root of the repository

A sheet <n>.webp becomes one file <n>s.webp (the frames in between: <n>b.webp -> <n>sb.webp): eight WebP pictures one after another, one per direction, and
mobs.json gets "cut": {"<n>": [their eight lengths], "<n>b": [...]}. "trim" stays as it is: it says how wide a frame is and where it goes. A bird's picture ("air") holds
its body above and its shadow below, as the sheet had them. The names are new, so a page that was open before the change does not read them as the sheets it knows.
--paint: the colours come straight from stand.py (the monsters of the open lands), so they are pressed once and not twice.
Writes <out folder>/<sprite>/ and <out folder>/cut.json; --merge <out folder> puts cut.json into mobs.json. Prints, for each kind, the size before and after, and how far the picture differs."""
import io, json, os, re, sys
import numpy as np
from PIL import Image

Q = 90


def dump(M, f): open(f, 'w', encoding='utf8', newline='').write(json.dumps(M, ensure_ascii=False, separators=(',', ':')))


def press(a): b = io.BytesIO(); Image.fromarray(a).save(b, 'WEBP', quality=Q, method=6, alpha_quality=90, exact=False); return b.getvalue()


def rows(J, r, a, b):                           # the eight rows of a sheet, as wide as their frames are
    t = J.get('trim', {}).get(str(r)); two = 2 if J.get('air') else 1; n = max((k['n'] // 2 if b else -(-k['n'] // 2)) if J.get('ab') else k['n'] for k in J['ka'].values() if k['r'] == r)
    if not t or a.shape[0] != (t[38] + t[39]) * two: raise SystemExit(f'{J["dir"]}{r}: not a trimmed sheet of eight directions')
    H = t[38] + t[39]; out = []
    for i in range(8):
        x, y, w, h, Y = t[i * 5:i * 5 + 5]; W = w * n
        if W > a.shape[1]: raise SystemExit(f'{J["dir"]}{r}: narrower than its frames')
        out.append(np.concatenate([a[Y + k * H:Y + k * H + h, :W] for k in range(two)]))
    return out


def one(job):
    out, n, paint = job; J = json.load(open('rpg/mobs/mobs.json', encoding='utf8'))[n]; d = 'rpg/' + J['dir']; fs = sorted(f for f in os.listdir(d) if re.fullmatch(r'\db?\.webp', f)); os.makedirs(f'{out}/{n}', exist_ok=True); cut = {}; was = now = 0; worst = 99; edge = []; pale = []
    if paint: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stand; tuned = stand.tune(n)
    for i in sorted({f[0] for f in fs}):
        g = [f for f in fs if f[0] == i]
        for f, a in (stand.sheets(n, g, tuned[0], tuned[2], tuned[3], tuned[1]) if paint else [(f, np.asarray(Image.open(d + f).convert('RGBA'))) for f in g]):
            L = []; key = i + f[1:-5]; had = np.asarray(Image.open(d + f).convert('RGBA'))
            for p, h in zip(rows(J, int(i), a, 'b' in key), rows(J, int(i), had, 'b' in key)):
                b = press(p); L.append(b); q = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')).astype(np.float32); s = p.astype(np.float32); on = s[..., 3] > 128
                if on.sum() < 50: continue
                e = np.abs(q[..., :3] - s[..., :3]).mean(-1); worst = min(worst, 10 * np.log10(255 ** 2 / max(((q[..., :3] - s[..., :3])[on] ** 2).mean(), 1e-6)))
                rim = np.zeros_like(on); rim[:3] = rim[-3:] = True; rim[:, :3] = rim[:, -3:] = True; edge.append((e[on & rim].mean() if (on & rim).any() else 0) - e[on].mean())
                thin = (s[..., 3] > 25) & (s[..., 3] < 200); lum = lambda c: c[..., :3] @ np.float32([.3, .59, .11]); pale.append((lum(q)[thin] - lum(h.astype(np.float32))[thin]).mean() if thin.any() else 0)
            open(f'{out}/{n}/{i}s{f[1:-5]}.webp', 'wb').write(b''.join(L)); cut[key] = [len(b) for b in L]; was += os.path.getsize(d + f); now += sum(cut[key])
    return n, cut, was, now, f'{n}: {len(cut)} sheets, {was / 1e6:.2f} -> {now / 1e6:.2f} MB, worst {worst:.1f} dB, borders {max(edge):+.1f}, thin edges {min(pale):+.1f}..{max(pale):+.1f} lighter than the sheet'


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[0] == '--merge':
        M = json.load(open('rpg/mobs/mobs.json', encoding='utf8'))
        for k, v in json.load(open(f'{A[1]}/cut.json')).items(): M[k]['cut'] = v
        dump(M, 'rpg/mobs/mobs.json'); sys.exit()
    from concurrent.futures import ProcessPoolExecutor
    paint = '--paint' in A; A = [a for a in A if a != '--paint']; f = f'{A[0]}/cut.json'; os.makedirs(A[0], exist_ok=True); a = b = 0
    with ProcessPoolExecutor(int(os.environ.get('CPUS', 2))) as ex:
        for n, cut, was, now, t in ex.map(one, [(A[0], n, paint) for n in A[1:]]):
            C = json.load(open(f)) if os.path.exists(f) else {}; C[n] = cut; json.dump(C, open(f, 'w')); a += was; b += now; print(t, flush=True)
    print(f'all: {a / 1e6:.1f} -> {b / 1e6:.1f} MB')

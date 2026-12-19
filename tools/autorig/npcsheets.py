#!/usr/bin/env python3
"""Town NPC sheets: rpg/npcs/<id>/0.webp idle, 1.webp walk, 2.webp talk (+ port.webp) and rpg/npcs/npcs.json.
   python3 tools/autorig/npcsheets.py <id> --name "마을 경비병" [<id> --name ... ]   (ids rigged with autorig.py --style npc)
   python3 tools/autorig/npcsheets.py --json                                        (only rewrite npcs.json from what is packed)

Same camera, 192 px cells, 8 direction rows (0 = facing down, then 45 deg steps) and pixel pass as the player sheets
(tools/charsprite/pix2 + stylematch restyle to the knight's pixel strength). Same on-screen size as the players (the rig height).
Frames: idle 16 (loop), walk 16 (loop), talk 12 (played once when the player opens dialogue).
npcs.json per id: name, dir, port, ka {idle|walk|talk: {r: sheet, n: frames, ms: per frame, loop}}, walk (8 x [dx, dy] px per walk
cycle, the same drift the player sheets use against foot sliding)."""
import argparse, json, os, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..')); CS = os.path.join(REPO, 'tools/charsprite')
RAW = os.path.join(CS, 'c2out/raw'); NPCS = os.path.join(REPO, 'rpg/npcs'); NJ = os.path.join(NPCS, 'npcs.json'); sys.path.insert(0, CS)
ENV = dict(os.environ, NODE_PATH=(os.environ.get('NODE_PATH', '') + ':/opt/node22/lib/node_modules').strip(':'))
SHEETS = [('idle', 16, 1), ('walk', 16, 1), ('talk', 12, 0)]   # sheet r = index: (clip, frames, loop)
FPS = 30


def clip_frames(glb):
    """baked length (frames at 30 fps) of every animation in a .glb"""
    b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    return {a['name']: round(max(j['accessors'][s['input']]['max'][0] for s in a['samplers']) * FPS) for a in j.get('animations', [])}


def render(cid, jobs):
    os.makedirs(RAW, exist_ok=True); work = []
    for d in range(8):
        for r, (c, n, _) in enumerate(SHEETS):
            work.append((['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir={d}&fr={n}&rows={c}', f'{RAW}/npc_{cid}_{r}_{d}.png'], f'{RAW}/npc_{cid}_drift_{d}.txt' if c == 'walk' else None))
    work.append((['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&port=1', f'{RAW}/npc_{cid}_port.png'], None))

    def run(cmd, out):
        for _ in range(2):
            p = subprocess.run(cmd, cwd=CS, env=ENV, capture_output=True, text=True)
            if p.returncode == 0:
                if out: open(out, 'w').write(p.stdout)
                return True
        print('FAIL', cmd[2], p.stderr[-300:]); return False
    t = time.time()
    with ThreadPoolExecutor(jobs) as ex: ok = all(ex.map(lambda w: run(*w), work))
    print(f'{cid}: rendered {len(work)} strips in {time.time() - t:.0f}s'); return ok


def pack(cid):
    from PIL import Image
    from pix2 import pixelate
    from stylematch import restyle
    dst = os.path.join(NPCS, cid); os.makedirs(dst, exist_ok=True); C = 256; paths = []
    for r, (c, n, _) in enumerate(SHEETS):
        sh = Image.new('RGBA', (n * C, 8 * C), (0, 0, 0, 0))
        for d in range(8): sh.paste(Image.open(f'{RAW}/npc_{cid}_{r}_{d}.png').crop((0, 0, n * C, C)), (0, d * C))
        p = f'{dst}/{r}.webp'; pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30).save(p, lossless=True, method=6, quality=100); paths.append(p)
    restyle(paths)
    Image.open(f'{RAW}/npc_{cid}_port.png').save(f'{dst}/port.webp', quality=88)
    tot = sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst)); print(f'{cid}: rpg/npcs/{cid}/0..2.webp + port.webp ({tot / 1024:.0f} KB)')


def entry(cid, name):
    m = json.load(open(os.path.join(HERE, 'models.json')))[cid]; cf = m.get('frames') or clip_frames(os.path.join(REPO, m['model'][len('/repo/'):]))
    # same pace as the players: their idle plays a 60-frame clip in 12 x 140 ms, their walk a 32-frame clip in 16 x 88 ms
    sc = {'idle': 140 * 12 / 60, 'walk': 88 * 16 / 32, 'talk': 1000 / FPS}
    ka = {c: dict({'r': r, 'n': n, 'ms': round(sc[c] * cf.get(c, n) / n)}, **({'loop': 1} if lp else {})) for r, (c, n, lp) in enumerate(SHEETS)}
    walk = [json.loads(open(f'{RAW}/npc_{cid}_drift_{d}.txt').read().strip().splitlines()[-1])['drift'] for d in range(8)]
    return {'name': name, 'dir': f'npcs/{cid}/', 'port': f'npcs/{cid}/port.webp', 'ka': ka, 'walk': walk}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pairs', nargs='*', help='<id> pairs with --name'); ap.add_argument('--name', action='append', default=[])
    ap.add_argument('--jobs', type=int, default=int(os.environ.get('JOBS', 4))); ap.add_argument('--no-render', action='store_true')
    a = ap.parse_intermixed_args()
    if len(a.pairs) != len(a.name): raise SystemExit('give one --name per id')
    L = json.load(open(NJ)) if os.path.exists(NJ) else {}
    L.setdefault('_readme', 'NPC 스프라이트. 시트: dir + "0.webp"(대기) "1.webp"(걷기) "2.webp"(대화: 대화창을 열 때 한 번). 칸 192x192, 가로 = 프레임(ka.n), '
                 '세로 8줄 = 방향(0 아래쪽부터 45도씩), 플레이어 시트와 같은 크기·픽셀 느낌. ka.ms = 프레임당 ms, loop = 반복. walk = 방향별 걷기 한 주기 이동(px, 발 미끄러짐 방지). '
                 '만들기: tools/autorig/README.md (npcsheets.py).')
    for cid, name in zip(a.pairs, a.name):
        if not a.no_render and not render(cid, a.jobs): print(cid, 'render failed'); continue
        pack(cid); L[cid] = entry(cid, name); print('npcs.json:', cid, json.dumps(L[cid]['ka']))
    os.makedirs(NPCS, exist_ok=True); open(NJ, 'w').write(json.dumps(L, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

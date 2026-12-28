#!/usr/bin/env python3
"""Monster sheets: rpg/mobs/<id>/0.webp idle, 1 walk, 2 attack, 3 hit, 4 death (+ port.webp) and rpg/mobs/mobs.json.
   python3 tools/autorig/mobsheets.py <id> --name "회색 늑대" [--speed 1.0] [<id> --name ... --speed ...]   (ids rigged with autorig.py)
   python3 tools/autorig/mobsheets.py <id> --name ... --no-render                                          (repack from the raw renders)
   python3 tools/autorig/mobsheets.py <id> --name ... --drift                                              (re-measure the walk drift only; --name not needed)

Same camera, 192 px cells, 8 direction rows (0 = facing down, then 45 deg steps) and pixel pass as the player sheets
(tools/charsprite/pix2 + stylematch restyle to the knight's pixel strength), so a monster drawn at scale 1 is in the same
metres-to-pixels as the players (the rig's real size: autorig --height). Frames: idle 12 (loop), walk 16 (loop), attack 12
(ka.hit = the frame the bite/strike lands), hit 8, death 12 (hold the last frame).
--speed > 1 plays every clip faster (ms per frame divided by it), e.g. 1.2 for a young, lighter animal. --hit N: attack hit frame. --name/--speed/--hit/--rk/--colors/--pad/--q/--cell belong to the id written before them (--colors 64: smaller palette for a big, busy monster
that goes over ~1.5 MB, e.g. the leafy treant); --cast / --ranged mark every id of the call as a caster / an archer.
--rk 1.6: large monster (bison, giant): rendered zoomed out by rk, packed into cells of round(192 x rk / 1.2) px (mobs.json cell) and
drawn scaled up by mobs.json scale = 1.2 (cell x scale = 192 x rk; walk drift is already in player-scale px).
--out assets/mobs: write the sheets and mobs.json there instead of rpg/mobs.
mobs.json per id: name, dir, port, scale (1 = drawn like the player sheets; large monsters rk: draw scaled up), size {len, shoulder, height} in m,
ka {idle|walk|atk|hit|death[|run]: {r, n, ms, loop | hit | hold}}, walk (8 x [dx, dy] px per walk cycle, against foot sliding),
[run (same for the gallop, sheet 5 = 5.webp, rigs with a run clip: quads)]."""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import npcsheets as N   # same render/pack helpers (render.js, pix2, stylematch)
REPO = N.REPO; MOBS = os.path.join(REPO, 'rpg/mobs'); MJ = os.path.join(MOBS, 'mobs.json'); RAW = N.RAW
SHEETS = [('idle', 12, 'loop'), ('walk', 16, 'loop'), ('atk', 16, 'hit'), ('hit', 8, None), ('death', 12, 'hold')]
# EXTRAQ (env): extra hero2.html query for every strip, e.g. EXTRAQ='&plant=walk' for a walker whose feet hang above the ground
EVEN = {'draen'}   # deaths kept in even time (the game plays effects against the dragon's death frames)
MAXS = 1.2   # large monsters (--rk above this): packed into cells of 192 x rk / MAXS px and drawn scaled up by MAXS (quality: no blocky upscale)
CS = lambda cell: round(cell * 256 / 192)   # raw render cell for a packed cell: the same 4:3 supersampling as the 192 px sheets
RUN = ('run', 12, 'loop')   # sheet 5 (quad gallop, autorig.rig_quad 'run'): played when the monster moves faster than a walk
HIT = {'atk': 7}


def sheets_of(cid):
    """the sheet list of a rigged id: the five standard sheets, plus the gallop when the rig has a run clip"""
    m = json.load(open(os.path.join(HERE, 'models.json'))).get(cid, {})
    if m.get('sheets'): return [(c, n, k) for c, n, k, *_ in m['sheets']]   # a boss with its own list (more frames, more attacks): sheet r = position in the list
    return SHEETS + [RUN] if 'run' in (m.get('clips') or {}) else SHEETS   # quad atk clip (autorig.rig_quad): lunge at full reach and the jaws closing on sampled frame 5 of 12


def render(cid, jobs, rk=1.0, only=None, cell=192):
    os.makedirs(RAW, exist_ok=True); work = []; zq = (f'&rk={rk}' if rk != 1 else '') + (f'&cs={CS(cell)}' if cell != 192 else '')
    for d in range(8):
        for r, (c, n, _) in enumerate(sheets_of(cid)):
            if only and c not in only: continue
            dr = {'walk': f'{RAW}/mob_{cid}_drift_{d}.txt', 'run': f'{RAW}/mob_{cid}_rdrift_{d}.txt'}.get(c)
            work.append((['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir={d}&fr={n}&rows={c}{zq}' + ('&drel=1' if dr else '') + ('&tw=arc' if c == 'death' and cid not in EVEN else '') + ('&floor=death' if c == 'death' else '') + os.environ.get('EXTRAQ', ''), f'{RAW}/mob_{cid}_{r}_{d}.png'], dr))
    if not only: work.append((['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&port=1', f'{RAW}/mob_{cid}_port.png'], None))
    from concurrent.futures import ThreadPoolExecutor
    import subprocess, time

    def run(cmd, out):
        for _ in range(2):
            p = subprocess.run(cmd, cwd=N.CS, env=N.ENV, capture_output=True, text=True)
            if p.returncode == 0:
                if out: open(out, 'w').write(p.stdout)
                return True
        print('FAIL', cmd[2], p.stderr[-300:]); return False
    t = time.time()
    with ThreadPoolExecutor(jobs) as ex: ok = all(ex.map(lambda w: run(*w), work))
    print(f'{cid}: rendered {len(work)} strips in {time.time() - t:.0f}s'); return ok


def pack(cid, cell=192, colors=160, q=90, rcell=None):
    from PIL import Image
    from pix2 import pixelate
    from stylematch import restyle
    dst = os.path.join(MOBS, cid); os.makedirs(dst, exist_ok=True); C = CS(rcell or cell); paths = []   # rcell: the cell the strips were rendered for (--cell packs them smaller)
    for r, (c, n, _) in enumerate(sheets_of(cid)):
        sh = Image.new('RGBA', (n * C, 8 * C), (0, 0, 0, 0))
        for d in range(8): sh.paste(Image.open(f'{RAW}/mob_{cid}_{r}_{d}.png').crop((0, 0, n * C, C)), (0, d * C))
        p = f'{dst}/{r}.webp'; pixelate(sh, cell=cell, colors=colors, edge=0.1, src=C, sharp=30).save(p, quality=90, alpha_quality=90, method=6); paths.append(p)
    restyle(paths)
    if q < 90:   # --q: a boss with many big sheets is stored at a lower WebP quality (the picture stays, the folder shrinks by a third)
        for p in paths: Image.open(p).save(p, quality=q, alpha_quality=min(90, q + 10), method=6)
    Image.open(f'{RAW}/mob_{cid}_port.png').save(f'{dst}/port.webp', quality=85)
    tot = sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst)); print(f'{cid}: {os.path.relpath(dst, REPO)}/0..{len(sheets_of(cid)) - 1}.webp + port.webp ({tot / 1024:.0f} KB)')


def size_of(glb):
    """bounding box of the rest mesh (m): length along Y (glTF Z), height, and the withers (body top above the front legs)"""
    import struct
    b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    acc = j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['POSITION']]; lo, hi = acc['min'], acc['max']
    return {'len': round(hi[2] - lo[2], 2), 'height': round(hi[1] - lo[1], 2)}


def entry(cid, name, speed, hit=None, rk=1.0, cast=False, ranged=False, cell=192, pcell=None):
    m = json.load(open(os.path.join(HERE, 'models.json')))[cid]; glb = os.path.join(REPO, m['model'][len('/repo/'):]); cf = m.get('frames') or N.clip_frames(glb)
    sc = {'idle': 1000 / 30, 'walk': 88 * 16 / 32, 'run': 1000 / 30, 'atk': 1000 / 30, 'hit': 1000 / 30, 'death': 1000 / 30}   # walk at the players' pace
    ka = {}
    for r, (c, n, kind) in enumerate(sheets_of(cid)):
        fr = cf.get(c) or cf.get({'idle': 'Idle_Loop', 'walk': 'Walk_Loop', 'hit': 'Hit_Chest', 'death': 'Death01'}.get(c, ''), 30 if c == 'atk' else n)   # bow/staff rigs play hero2's shared clips
        k = {'r': r, 'n': n, 'ms': round(sc.get(c, 1000 / 30) * fr / n / speed)}
        if kind == 'loop': k['loop'] = 1
        if kind == 'hold': k['hold'] = 1
        if kind == 'hit': k['hit'] = hit if hit is not None else next((s[3] for s in m.get('sheets') or [] if s[0] == c and len(s) > 3), HIT.get(c, 7))
        ka[c] = k
    drift = lambda t: [[round(v * rk * 256 / CS(cell), 1) for v in json.loads(open(f'{RAW}/mob_{cid}_{t}_{d}.txt').read().strip().splitlines()[-1])['drift']] for d in range(8)]
    e = {'name': name, 'dir': f'mobs/{cid}/', 'port': f'mobs/{cid}/port.webp', 'scale': rk, 'size': size_of(glb), 'ka': ka, 'walk': drift('drift')}
    if 'run' in ka: e['run'] = drift('rdrift')   # gallop: px per run cycle per direction (like walk)
    if m.get('fly'): e['fly'] = m['fly']   # flying monster: hover height in m (nameplate / hit box higher; the sheets already draw it up there)
    if pcell: cell = pcell   # --cell: packed smaller than rendered (the drift above is in player px either way)
    if cell != 192: e['cell'] = cell; e['scale'] = round(192 * rk / cell, 3)   # large monster: bigger cells, drawn scaled up by at most MAXS
    if speed != 1: e['speed'] = speed
    if ranged: e['ranged'] = True   # ranged: the game draws the arrow, loosed on ka.atk.hit
    if cast: e['cast'] = True   # caster: the attack is a cast, the game draws the projectile (released on ka.atk.hit)
    return e


def main():
    """per-id options (--name, --speed, --hit, --rk, --colors) belong to the id written before them"""
    argv = sys.argv[1:]
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return
    global MOBS, MJ
    ids, per, jobs, norender, cast, ranged, drift = [], {}, int(os.environ.get('JOBS', 4)), False, False, False, False; k = 0
    while k < len(argv):
        t = argv[k]
        if t == '--no-render': norender = True
        elif t == '--drift': drift = True
        elif t == '--cast': cast = True
        elif t == '--ranged': ranged = True
        elif t == '--jobs': jobs = int(argv[k + 1]); k += 1
        elif t == '--out': MOBS = os.path.join(REPO, argv[k + 1]); MJ = os.path.join(MOBS, 'mobs.json'); k += 1
        elif t in ('--name', '--speed', '--hit', '--rk', '--colors', '--pad', '--q', '--cell'):
            if not ids: raise SystemExit(t + ' before any id')
            per[ids[-1]][t[2:]] = argv[k + 1]; k += 1
        elif t.startswith('--'): raise SystemExit('unknown option ' + t)
        else: ids.append(t); per[t] = {}
        k += 1
    L = json.load(open(MJ)) if os.path.exists(MJ) else {}
    for cid in ids:
        if 'name' not in per[cid] and not (drift and cid in L): raise SystemExit('give a --name for ' + cid)
    RD = ('몬스터 스프라이트. 시트: dir + "0.webp"(대기) "1.webp"(걷기) "2.webp"(공격) "3.webp"(피격) "4.webp"(죽음). 칸 192x192(큰 몬스터는 cell x cell, = 이미지 높이 / 8), 가로 = 프레임(ka.n), '
                    '세로 8줄 = 방향(0 아래쪽부터 45도씩), scale = 그릴 배율(1 = 플레이어와 같은 m당 픽셀, 큰 몬스터는 축소 렌더 후 scale배로 그림). ka.ms = 프레임당 ms, loop = 반복, '
                    'hit = 공격이 닿는 프레임, hold = 마지막 프레임 유지. walk = 방향별 걷기 한 주기 이동(플레이어 기준 px, scale 이미 반영, 발 미끄러짐 방지). size = 실제 크기(m). '
                    'fly = 공중 몬스터의 떠 있는 높이(m, 시트에 이미 그 높이로 그려짐, 그림자는 발밑). cast = 시전형 공격(투사체는 게임이 그림, hit 프레임에 발사). ranged = 활 공격(화살은 게임이 그림, hit 프레임에 발사). '
                    '만들기: tools/autorig/README.md (mobsheets.py).')
    L['_readme'] = L['_readme'].replace('칸 192x192, ', '칸 192x192(큰 몬스터는 cell x cell, = 이미지 높이 / 8), ') if '_readme' in L else RD   # keep notes added by hand
    for cid in ids:
        o = per[cid]; rk = float(o.get('rk', 1.0)); s = float(o.get('speed', 1.0)); h = int(o['hit']) if 'hit' in o else None
        if drift:   # re-measure the walk drift only (walk strips re-rendered, the sheets and the rest of the entry are left as they are)
            cell = L[cid].get('cell', 192); rk = L[cid].get('scale', 1) * cell / 192
            if not render(cid, jobs, rk, only=('walk', 'run'), cell=cell): print(cid, 'render failed'); continue
        else: cell = round(192 * rk / MAXS) if rk > MAXS else 192
        # --pad 1.5: the same picture in cells 1.5x as wide (camera zoomed out by as much, so pixels per metre and scale stay): room for a lying corpse or a raised axe that the cell cut off
        pad = float(o.get('pad', 1.0))
        if pad != 1 and not drift: sc0 = 192 * rk / cell; cell = int(round(cell * pad / 2)) * 2; rk = sc0 * cell / 192
        if not drift and not norender and not render(cid, jobs, rk, cell=cell): print(cid, 'render failed'); continue
        if drift:
            E = entry(cid, L[cid]['name'], s, h, rk, cast, ranged, cell); L = json.load(open(MJ)); L[cid]['walk'] = E['walk']
            if 'run' in E: L[cid]['run'] = E['run']
            print('mobs.json:', cid, 'walk', L[cid]['walk'])
            open(MJ, 'w').write(json.dumps(L, ensure_ascii=False, indent=1)); continue
        pc = int(o['cell']) if 'cell' in o else None   # --cell N: pack into N px cells whatever the zoom asked for (a boss with many frames: sheets a phone can hold; drawn scaled up more)
        pack(cid, pc or cell, colors=int(o.get('colors', 160)), q=int(o.get('q', 90)), rcell=cell)
        E = entry(cid, o['name'], s, h, rk, cast, ranged, cell, pc); print('mobs.json:', cid, json.dumps(E['ka']), E['size'])
        os.makedirs(MOBS, exist_ok=True); L = json.load(open(MJ)) if os.path.exists(MJ) else L; L[cid] = E   # re-read: another run may have written meanwhile
        open(MJ, 'w').write(json.dumps(L, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

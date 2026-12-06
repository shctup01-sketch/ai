# World generator, stage B: what stands on the continent — towns, castles, camps, ruins, graveyards, dungeon entrances — then the natural
# scatter (wreg.Reg.nature). Reads stage A's cache, returns the finished region.
import os, json, math, numpy as np
import layout as L
from wreg import Reg, SEG, hsh, BASE
from gen_a import S, half, TOWN_HS

def load(cache):
    d = np.load(os.path.join(cache, 'a.npz')); A = json.load(open(os.path.join(cache, 'a.json')))
    R = Reg(0, 0, L.W, L.H, S, sid=d['sid'], wat=d['wat'].copy(), ridge=d['ridge'].copy(), wood=d['wood'].copy(), pool=d['pool'].copy(), road_d=d['road_d'].astype(np.float32), wsd=d['wsd'].astype(np.float32),
            h=d['h'].astype(np.float32), shade=d['shade'].astype(np.float32), rect=d['rect'], rd=d['rd'].astype(np.float32), coast=d['coast'].astype(np.float32))
    R.A = A; return R

STY = dict(   # wall, tower, gate, houses, paving code, extras
    camp=dict(wall='palis', tower='watchtower', gate=None, house=['tent', 'tent_red', 'tent_blue'], pave=4, tent=1),
    lake=dict(wall='wall_town', tower='tower', gate='gate', house=['house_lake'], pave=1),
    royal=dict(wall='wall_castles', tower='tower_sand', gate='gate_sand', house=['house_royal'], pave=2),
    witch=dict(wall='wall_castled', tower='tower_dark', gate='gate_dark', house=['house_witch'], pave=3),
    outpost=dict(wall='palis', tower='watchtower', gate=None, house=['tent', 'tent_blue'], pave=4, tent=1))
CST = dict(wind=dict(wall='wall_castle', tower='tower', gate='gate', keep='keep_wind', pave=1, house='house_wind'),
           royal=dict(wall='wall_castles', tower='tower_sand', gate='gate_sand', keep='keep_royal', pave=2, house='house_royal'),
           black=dict(wall='wall_castled', tower='tower_dark', gate='gate_dark', keep='keep_black', pave=3, house='house_witch'))
NPCS = ['teleporter', 'peddler', 'smith', 'keeper', 'elder', 'tailor', 'jeweler']

def gates_of(R, s):
    out = ''
    for a, sa, b, sb in R.A['gates']:
        if a == s['id']: out += sa
        if b == s['id']: out += sb
    return out or 'S'

def town(R, s):
    T = STY[s['style']]; cx, cz = s['X'], s['Z']; sides = gates_of(R, s); hs = half(s); r = R.rng
    hx, hz = R.ring(cx, cz, hs, hs, T['wall'], T['tower'], T['gate'], sides, gap=1 if T['gate'] else 0)
    # main streets to the gates, a square in the middle
    for side in 'NESW':
        if side in sides:
            if side in 'NS': e = -1 if side == 'N' else 1; R.area(cx - 4.5, min(cz, cz + e * (hz + 8)), cx + 4.5, max(cz, cz + e * (hz + 8)), T['pave'])
            else: e = -1 if side == 'W' else 1; R.area(min(cx, cx + e * (hx + 8)), cz - 4.5, max(cx, cx + e * (hx + 8)), cz + 4.5, T['pave'])
    pr = 17 if hs < 120 else 26; R.area(cx - pr, cz - pr, cx + pr, cz + pr, T['pave'])
    R.put('monument' if not T.get('tent') else 'campfire', cx, cz, force=True)
    for k, (dx, dz) in enumerate([(-pr + 3, -pr + 3), (pr - 3, -pr + 3), (-pr + 3, pr - 3), (pr - 3, pr - 3)]): R.put('brazier' if T.get('tent') else 'lamp', cx + dx, cz + dz, force=True)
    R.put('well', cx + pr - 6, cz - pr + 9, force=True); R.put('board', cx - pr + 6, cz - pr + 2.5, force=True)
    for k in range(4): R.put('stall', cx - pr + 7 + k * 6.5, cz + pr - 4, force=True)
    # people: a ring round the square
    T0 = dict(name=s['name'], X=cx, Z=cz + 7, npcs=[], safe=[cx - hx, cz - hz, cx + hx, cz + hz], terr=s['terr'])
    for k, nid in enumerate(NPCS): a = -2.2 + k * 0.72; T0['npcs'].append([nid, round(cx + math.cos(a) * (pr - 6), 1), round(cz + math.sin(a) * (pr - 6) * 0.8, 1)])
    R.towns.append(T0)
    # big houses of the place
    if s['style'] == 'royal':
        for dx in (-1, 1): R.put('hall_royal', cx + dx * 46, cz - 44, v=0, force=True); R.put('obelisk', cx + dx * (pr + 4), cz + pr + 4, force=True)
    if s['style'] in ('lake', 'witch', 'royal'): R.put('forge', cx + 34, cz + 30, force=True); R.put('stable', cx - 36, cz + 31, force=True)
    # homes in rows; every door looks south or east, toward the camera
    for qx in (-1, 1):
        for qz in (-1, 1):
            z = cz + qz * (pr + 16 if qz < 0 else pr + 18); row = 0
            while abs(z - cz) < hz - 13:
                x = cx + qx * 17; col = 0
                while abs(x - cx) < hx - 14:
                    if abs(x - cx) < pr + 9 and abs(z - cz) < pr + 9: x += qx * 19; continue
                    u = r.random()
                    if T.get('tent'):
                        if u < 0.72: R.put(T['house'][int(r.random() * len(T['house']))], x + (r.random() - 0.5) * 5, z + (r.random() - 0.5) * 5, pad=1.5)
                        elif u < 0.8: R.put('supplies', x, z, pad=1); R.put('weaponrack', x + 3, z + 1, pad=0.5)
                        elif u < 0.86: R.put('campfire', x, z, pad=1)
                    elif u < 0.84:
                        v = int(r.random() * 4) * 2 + (1 if (col == 0 and qx < 0 and r.random() < 0.6) else 0)
                        if R.put(T['house'][0], x, z, v=v, pad=1.2) and r.random() < 0.3: R.put('lamp', x + 8.5, z + 7, pad=0.2)
                    elif u < 0.9: R.put('haystack', x, z, pad=1); R.put('cart', x + 5, z + 2, pad=0.6)
                    elif u < 0.95: R.put('well', x, z, pad=1)
                    x += qx * (12 if T.get('tent') else 19); col += 1
                # the lane the doors open on
                if not T.get('tent'): R.area(cx + (qx * 4 if qx > 0 else -hx + 7), z + 7, cx + (hx - 7 if qx > 0 else -4), z + 11, 4, occ=False)
                z += qz * (13 if T.get('tent') else 23); row += 1

def castle(R, s):
    T = CST[s['style']]; cx, cz = s['X'], s['Z']; sides = gates_of(R, s); hs = half(s)
    hx, hz = R.ring(cx, cz, hs, hs, T['wall'], T['tower'], T['gate'], sides)
    for e in (-0.5, 0.5):       # wall towers between the corners
        for a, b in ((e * hx * 1.0, -hz), (e * hx * 1.0, hz), (-hx, e * hz), (hx, e * hz)): R.put(T['tower'], cx + a, cz + b, force=True)
    R.area(cx - hx + 3, cz - hz + 3, cx + hx - 3, cz + hz - 3, T['pave'], occ=False)
    for side in 'NESW':
        if side in sides:
            if side in 'NS': e = -1 if side == 'N' else 1; R.area(cx - 4.5, min(cz, cz + e * (hz + 8)), cx + 4.5, max(cz, cz + e * (hz + 8)), T['pave'])
            else: e = -1 if side == 'W' else 1; R.area(min(cx, cx + e * (hx + 8)), cz - 4.5, max(cx, cx + e * (hx + 8)), cz + 4.5, T['pave'])
    R.area(cx - 5, cz - 5, cx + 5, cz + 22); R.put(T['keep'], cx, cz - 26, force=True)
    for e in (-1, 1):
        R.put('banner', cx + e * 7, cz + 4, force=True); R.put('brazier', cx + e * 7, cz + 16, force=True)
        for k in range(3): R.put(T['house'], cx + e * (hx - 16), cz - hz + 22 + k * 22, v=1 if e < 0 else 0, pad=1)
        R.put('weaponrack', cx + e * 30, cz + 20, pad=0.5); R.put('supplies', cx + e * 33, cz + 28, pad=0.5)
    R.put('stable', cx - 40, cz + hz - 16, pad=1); R.put('forge', cx + 40, cz + hz - 16, pad=1); R.put('well', cx + 24, cz + 6, pad=0.5)
    R.towns.append(dict(name=s['name'], X=cx, Z=cz + 12, npcs=[], safe=[cx - hx, cz - hz, cx + hx, cz + hz], terr=s['terr'], castle=1))
    R.area(cx - hx, cz - hz, cx + hx, cz + hz)

def camp(R, x, z, tent, n=6, orc=False, r=15):
    R.clearing(x, z, r + 6); R.disc(x, z, r + 3, 4); R.put('campfire', x, z, force=True)
    for k in range(n): a = k / n * 6.283 + R.rng.random() * 0.4; d = r * (0.62 + 0.3 * R.rng.random()); R.put(tent, x + math.cos(a) * d, z + math.sin(a) * d, pad=0.4)
    R.scatter(['supplies', 'weaponrack', 'banner', 'cage'] + (['totem'] * 3 if orc else ['barricade_x', 'barricade_z']), x, z, r + 6, 7, pad=0.6); R.put('watchtower', x + r + 5, z - r * 0.3, pad=0.5)
def fort(R, s, orc):
    p = R.near(s['X'], s['Z'], 70, 46, 6) or (s['X'] + 60, s['Z'] + 40); x, z = p; R.clearing(x, z, 52); R.disc(x, z, 44, 4, rough=0.12)
    hx, hz = R.ring(x, z, 36, 30, 'palis', 'watchtower', None, 'SE', skip=0.06)
    camp(R, x - 8, z - 4, 'tent_orc' if orc else 'tent_hide', 8, orc, 14); R.scatter(['supplies', 'cage', 'weaponrack', 'totem' if orc else 'banner', 'barricade_x'], x, z, 30, 12, pad=0.6)
def ruins(R, s, house, wall, rub, n=22, pave=17, extra=()):
    cx, cz = s['X'], s['Z']; R.disc(cx, cz, 95, pave, rough=0.3)
    for k in range(n):
        gx, gz = (k % 6) - 2.5, (k // 6) - 1.5; x = cx + gx * 27 + (R.rng.random() - 0.5) * 9; z = cz + gz * 31 + (R.rng.random() - 0.5) * 9
        if R.road_d[int(z), int(x)] < 11: continue
        if R.put(house, x, z, pad=1.2):
            for q in range(2): R.put(rub, x + (R.rng.random() - 0.5) * 20, z + (R.rng.random() - 0.5) * 20, pad=0.3)
            if R.rng.random() < 0.6: e = 1 if R.rng.random() < 0.5 else -1; R.wall(wall, x - 11, z + e * 11, x + 11 * R.rng.random(), z + e * 11, skip=0.35)
    R.scatter(list(extra) + [rub, 'well', 'cart'], cx, cz, 100, 26, pad=0.5)
def portal_spot(R, s, r0=95, need=13):
    p = R.near(s['X'], s['Z'], r0, need, 5)
    if not p: p = (s['X'] + 40, s['Z'] - 40); R.clearing(p[0], p[1], need + 3)
    return p

def features(R):
    for s in S:
        if s['kind'] == 'town' and s['style'] != 'old': town(R, s)
        if s['kind'] == 'castle': castle(R, s)
    old = S[[q['name'] for q in S].index('바람결 마을')]; x0, x1, z0, z1 = L.OLD; R.area(x0, z0, x1, z1)       # the hand-built town: nothing new grows on it
    R.towns.insert(0, dict(name=old['name'], X=L.XT - 4, Z=L.ZT - 3, npcs=[], safe=[L.XT - 86, L.ZT - 78, L.XT + 86, L.ZT + 78], terr=1, old=1))
    for s in S:
        f = s['feat']; cx, cz = s['X'], s['Z']; r = R.rng
        if s['kind'] != 'field': continue
        for ft in f:
            if ft.startswith('camp:'):
                for k in range(3):
                    p = R.near(cx, cz, 110, 22, 8)
                    if p: camp(R, p[0], p[1], 'tent_orc' if ft.endswith('orc') else 'tent_hide', 5 + k % 3, ft.endswith('orc'))
            elif ft.startswith('fort:'): fort(R, s, ft.endswith('orc'))
            elif ft.startswith('dungeon:'):
                key = ft[8:]
                if key == 'tower': x, z = cx, cz - 2; R.clearing(x, z, 12); R.put('misttower', x, z, force=True); R.portals.append(dict(key=key, X=x + 0.5, Z=z + 9.5, r=3.2)); continue
                gate = dict(goblin='cavegate', kobold='minegate', crypt='stairs_down', glacier='cavegate_ice', dragonheart='cavegate_volc', prison='stairs_down_dark', nest='cavegate_dark')[key]
                x, z = portal_spot(R, s, 105 if key not in ('prison',) else 30, 15); R.clearing(x, z, 18); R.put(gate, x, z, force=True, r=10); R.disc(x, z + 9, 9, 4, rough=0.3)
                if key == 'crypt': R.put('mausoleum', x - 14, z - 6, pad=0.5); R.put('mausoleum', x + 14, z - 6, pad=0.5)
                R.portals.append(dict(key=key, X=round(x, 1), Z=round(z + (6.4 if 'stairs' in gate else 5.6), 1), r=2.6)); R.put('brazier', x - 6.5, z + 8.5, force=True); R.put('brazier', x + 6.5, z + 8.5, force=True)
            elif ft == 'cocoons':
                for k in range(26):
                    p = R.near(cx, cz, 135, 4, 4)
                    if p: R.scatter(['cocoon', 'cocoon', 'eggs'], p[0], p[1], 5, 3 + int(r.random() * 4), pad=0.2)
            elif ft == 'wreck':
                best = None
                for k in range(600):
                    a = r.random() * 6.283; d = 60 + r.random() * 150; x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
                    if 0 < x < L.W and 0 < z < L.H and 3 < R.wsd[int(z), int(x)] < 9 and R.wat[int(z), int(x) - 12] == 1 and R.ok(x, z, 8): best = (x, z); break
                if best: R.put('shipwreck', best[0], best[1], force=True); R.scatter(['boat', 'supplies', 'log'], best[0], best[1], 16, 6, pad=0.4)
            elif ft == 'mills':
                for k in range(3):
                    p = R.near(cx, cz, 110, 16, 8)
                    if not p: continue
                    R.put('windmill', p[0], p[1], force=True); fx, fz = p[0] + 16, p[1] + 14; R.area(fx - 14, fz - 10, fx + 14, fz + 10, 6, occ=False)
                    for q in range(90): R.put('wheat', fx - 13 + r.random() * 26, fz - 9 + r.random() * 18, pad=-0.2, r=0.3)
                    R.wall('fence', fx - 14, fz - 11, fx + 14, fz - 11); R.wall('fence', fx - 15, fz - 10, fx - 15, fz + 10, skip=0.2); R.scatter(['haystack', 'cart', 'haystack'], p[0] - 10, p[1] + 10, 12, 4, pad=0.5)
            elif ft == 'ruintown': ruins(R, s, 'ruinhouse', 'wall_ruin', 'rubble')
            elif ft == 'ghosttown': ruins(R, s, 'ruinhouse', 'wall_ruin', 'rubble', extra=['tomb', 'lamp', 'coffin'])
            elif ft == 'burnttown': ruins(R, s, 'burnthouse', 'wall_ruin_dark', 'rubble_dark', pave=19, extra=['stump_burnt', 'bones'])
            elif ft == 'graveyard':
                for k in range(9):
                    p = R.near(cx, cz, 120, 20, 7)
                    if not p: continue
                    x, z = p; R.disc(x, z, 19, 4, rough=0.2); nx = 4 + int(r.random() * 3)
                    for a in range(nx):
                        for b in range(3):
                            if r.random() < 0.85: R.put('tomb', x - nx * 2.3 + a * 4.6 + 2, z - 6 + b * 6, pad=0.1)
                    R.wall('ironfence', x - nx * 2.3 - 2, z - 11, x + nx * 2.3 + 2, z - 11); R.wall('ironfence', x - nx * 2.3 - 3, z - 10, x - nx * 2.3 - 3, z + 10, skip=0.15); R.wall('ironfence', x + nx * 2.3 + 3, z - 10, x + nx * 2.3 + 3, z + 10, skip=0.15)
                    R.scatter(['coffin', 'sarcophagus', 'bones', 'lamp'], x, z, 16, 3, pad=0.3)
                    if k % 3 == 0: R.put('mausoleum', x, z - 17, pad=0.5)
            elif ft in ('monastery', 'frostfort', 'swampruins', 'tombs', 'obelisks', 'citadel', 'outerwall'):
                w, col, rub, arch = dict(monastery=('wall_ruin', 'column', 'rubble', 'arch'), frostfort=('wall_ruin_snow', 'column', 'rubble', 'arch'), swampruins=('wall_ruin_moss', 'column_moss', 'rubble_moss', 'arch_moss'),
                                         tombs=('wall_ruin_sand', 'column_sand', 'rubble_sand', 'arch_sand'), obelisks=('wall_ruin_sand', 'column_sand', 'rubble_sand', 'arch_sand'), citadel=('wall_ruin_dark', 'column_dark', 'rubble_dark', 'arch_dark'), outerwall=('wall_ruin_dark', 'column_dark', 'rubble_dark', 'arch_dark'))[ft]
                if ft == 'outerwall':
                    for k in range(-26, 27):
                        x = cx + k * SEG; z = cz - 40 + round(math.sin(k * 0.21) * 3) * SEG
                        if R.road_d[int(z), int(x)] < 12 or r.random() < 0.18 or R.blk[int(z), int(x)]: continue
                        R.put(w + '_x', x, z, pad=0.1)
                        if k % 9 == 0: R.put('citadel_tower', x, z - 7, pad=0.5)
                    R.scatter([rub, col, 'bones', 'barricade_x'], cx, cz - 36, 120, 40, pad=0.4); continue
                sites_ = 1 if ft in ('monastery', 'frostfort', 'citadel') else 7
                for k in range(sites_):
                    big = sites_ == 1; p = R.near(cx, cz, 50 if big else 125, 44 if big else 15, 7) or ((cx + 55, cz + 50) if big else None)
                    if not p: continue
                    x, z = p; hx, hz = (39, 31) if big else (11 + r.random() * 8, 9 + r.random() * 6)
                    if big: R.clearing(x, z, 52)
                    R.disc(x, z, max(hx, hz) + 5, 18 if ft in ('citadel',) else 17, rough=0.2); hx, hz = R.ring(x, z, hx, hz, w, 'citadel_tower' if ft == 'citadel' else None, None, 'SE', skip=0.3 if big else 0.42)
                    if big:
                        for a in range(-2, 3):
                            for e in (-1, 1): R.put(col, x + a * 11, z + e * 9, pad=0.2)
                        R.put('shrine' if ft == 'monastery' else 'brazier', x, z - hz + 9, pad=0.3); R.put(arch, x, z + hz, v=0, pad=-0.5)
                    R.scatter([rub, rub, col] + (['obelisk'] if ft in ('obelisks', 'tombs') else []) + (['sarcophagus', 'tomb'] if ft in ('tombs', 'monastery') else []) + (['brazier', 'bones'] if ft == 'citadel' else []), x, z, max(hx, hz) + 8, 9 if not big else 22, pad=0.4)
                if ft in ('obelisks', 'tombs'):
                    for k in range(10):
                        p = R.near(cx, cz, 130, 5, 6)
                        if p: R.put('obelisk', p[0], p[1], pad=0.5); R.scatter([rub], p[0], p[1], 6, 2, pad=0.3)
            elif ft == 'carts':
                for k in range(8):
                    p = R.near(cx, cz, 130, 5, 1)
                    if p: R.scatter(['cart', 'supplies', 'supplies', 'barricade_x'], p[0], p[1], 6, 4, pad=0.4)
            elif ft == 'lighthouse':
                best = None
                for k in range(900):
                    a = r.random() * 6.283; d = 40 + r.random() * 170; x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
                    if 0 < x < L.W and 0 < z < L.H and 6 < R.wsd[int(z), int(x)] < 14 and R.coast[int(z), int(x)] < 16 and R.ok(x, z, 7): best = (x, z); break
                x, z = best or (cx, cz - 60); R.clearing(x, z, 9); R.put('lighthouse', x, z, force=True); R.scatter(['stone_moss', 'boulder_moss', 'supplies'], x, z, 12, 6, pad=0.4)
            elif ft == 'turtle':
                for k in range(8):
                    p = R.near(cx, cz, 95, 8, 5)
                    if p: R.put('turtleshell', p[0], p[1], pad=0.5); R.scatter(['eggs', 'bones'], p[0], p[1], 9, 3, pad=0.3)
            elif ft == 'stilts':
                for k in range(5):
                    p = R.near(cx, cz, 115, 16, 7)
                    if not p: continue
                    R.disc(p[0], p[1], 13, 4)
                    for q in range(4): a = q * 1.57 + r.random(); R.put('stilthut', p[0] + math.cos(a) * 9, p[1] + math.sin(a) * 9, pad=0.3)
                    R.put('campfire', p[0], p[1], pad=0.2); R.scatter(['totem', 'boat', 'weaponrack', 'cage'], p[0], p[1], 15, 4, pad=0.3)
            elif ft == 'crystals':
                for k in range(46):
                    p = R.near(cx, cz, 140, 4, 3)
                    if p: c = ['crystal_white', 'crystal_cyan', 'crystal_blue', 'crystal_violet'][int(r.random() ** 1.6 * 4)]; R.scatter([c], p[0], p[1], 4.5, 3 + int(r.random() * 5), pad=0.1)
            elif ft in ('giantbones', 'dragonbones'):
                if ft == 'dragonbones':
                    for k in range(2):
                        p = R.near(cx, cz, 70, 26, 6)
                        if p: R.put('dragonbones', p[0], p[1], v=k, force=True, r=14)
                for k in range(11 if ft == 'giantbones' else 6):
                    p = R.near(cx, cz, 130, 13, 6)
                    if p: R.put('giantbones', p[0], p[1], pad=0.5)
                for k in range(34):
                    p = R.near(cx, cz, 140, 3, 3)
                    if p: R.scatter(['ribcage', 'bones', 'bones'], p[0], p[1], 5, 3, pad=0.2)
            elif ft == 'oasis':
                R.scatter(['palm'], cx + 40, cz - 30, 46, 40, pad=0.3)
                for k in range(3):
                    p = R.near(cx + 40, cz - 30, 60, 10, 6)
                    if p: camp(R, p[0], p[1], 'tent_red', 3, False, 8)
            elif ft == 'saltlake':
                for k in range(40):
                    a = r.random() * 6.283; d = r.random() * 95; R.scatter(['crystal_white', 'stone_salt', 'bones'], cx + math.cos(a) * d, cz + math.sin(a) * d, 4, 3, pad=0.2)
            elif ft == 'nests':
                for k in range(16):
                    p = R.near(cx, cz, 130, 7, 5)
                    if p: R.disc(p[0], p[1], 6, 4); R.scatter(['eggs'], p[0], p[1], 2.5, 2, pad=0.0); R.scatter(['ribcage', 'bones', 'stone_volc', 'boulder_volc'], p[0], p[1], 7, 6, pad=0.2)
            elif ft == 'witchhuts':
                for k in range(9):
                    p = R.near(cx, cz, 130, 12, 6)
                    if p: R.disc(p[0], p[1], 10, 4); R.put('witchhut', p[0], p[1], pad=0.5); R.put('cauldron', p[0] + 6, p[1] + 6.5, pad=0.2); R.scatter(['cage', 'totem', 'lamp', 'shroom_glow', 'bones'], p[0], p[1], 12, 4, pad=0.3)
            elif ft in ('lavapools', 'crater', 'lavariver'):
                for k in range(30):
                    a = r.random() * 6.283; d = r.random() * 150; x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
                    if 0 < x < L.W and 0 < z < L.H and 1.5 < R.wsd[int(z), int(x)] < 9: R.put('vent', x, z, pad=0.3)

def shore(R, s, ang):
    for d in range(60, 330, 2):
        x, z = s['X'] + math.cos(ang) * d, s['Z'] + math.sin(ang) * d
        if not (5 < x < L.W - 5 and 5 < z < L.H - 5): break
        if R.wat[int(z), int(x)] == 1: return x - math.cos(ang) * 5, z - math.sin(ang) * 5
    return None
def boats(R):
    by = {q['name']: q for q in S}; a = shore(R, by['은빛 갈대밭'], 0.25); b = shore(R, by['망각의 섬'], 2.9)
    for p in (a, b):
        R.clearing(p[0], p[1], 7); R.disc(p[0], p[1], 6, 4); R.put('pier', p[0], p[1], force=True, v=0); R.put('boat', p[0] + 3, p[1] - 4, force=True, water=True); R.put('lamp', p[0] - 3, p[1] + 2, force=True); R.put('signpost', p[0] - 4, p[1] - 2, force=True)
    R.boat = (a, b)
def build(cache):
    R = load(cache); features(R); boats(R); R.blk = R.ridge | R.wood | (R.wat > 0); R.nature(); return R

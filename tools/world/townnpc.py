# townnpc.py [write] : gives every generated village its NPC stations. The seven NPCs stood in a bare ring round the plaza centre (the
# teleporter hidden behind the monument in the big town); each now stands in front of the things of their trade (forge4_npc.js, zn_*
# props): the props go up the screen from the NPC (behind), the ground toward the camera stays open.
# The plaza is a diamond on the screen (world x = right, z = down; half-diagonal D about its monument / campfire). The four empty market
# stalls that lined its lower-left edge are taken out: the craftsmen's own stations are the market now.
# Writes world.json (npc spots), the o_*.bin prop lists (new props in, stalls and the ground clutter under the new things out) and the
# d_*.png collision.
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = 'rpg/world'; WRITE = 'write' in sys.argv
PJ = json.load(open(D + '/props.json'))['props']; NAMES = list(PJ); IDX = {n: i for i, n in enumerate(NAMES)}
WF = D + '/world.json'; W = json.load(open(WF))
# station: where the NPC stands (x, z from the plaza centre, for D = 19.8; scaled with D) and its props as (name, dx, dz) in metres from the NPC
ST = {
 'smith':      ((-12, -2.5),  [('zn_furnace', -1.2, -4.3), ('zn_anvil', -2.0, -1.7), ('zn_grind', 2.3, -2.1), ('zn_blades', 2.7, -4.2)]),
 'jeweler':    ((-4.2, -9),   [('zn_gemstand', -1.7, -3.3), ('zn_gemtable', 1.7, -2.1)]),
 'elder':      ((4.2, -9),    [('zn_bench', -0.7, -2.7), ('zn_record', 2.9, -3.3)]),
 'teleporter': ((12, -2.5),   [('zn_runering', 0, -2.7), ('zn_waystone_2', 0, -5.8), ('zn_waystone_0', -3.1, -4.4), ('zn_waystone_1', 3.1, -4.4), ('zn_waystone_1', -3.8, -1.0), ('zn_waystone_0', 3.8, -1.0)]),
 'tailor':     ((-8.5, 10),   [('zn_clothline_0', 0, -4.3), ('zn_dressform_0', -2.5, -1.9), ('zn_cuttable', 2.1, -2.3)]),
 'peddler':    ((0.5, 13.5),  [('zn_pcart', -1.2, -3.1), ('zn_pcamp', 2.9, -1.5)]),
 'keeper':     ((8, 9.5),     [('zn_stack_0', -2.2, -3.7), ('zn_stack_1', 2.5, -3.6), ('zn_vault', 0.3, -2.0), ('zn_handcart', 0.4, -5.6)]),
}
BINS = {}; DPN = {}
def bins(k):
    if k not in BINS: f = '%s/o_%s.bin' % (D, k); BINS[k] = np.fromfile(f, dtype='<i2').reshape(-1, 3) if os.path.exists(f) else None
    return BINS[k]
def dpng(k):
    if k not in DPN: DPN[k] = np.array(Image.open('%s/d_%s.png' % (D, k)).convert('RGB'))
    return DPN[k]
def foot(n, x, z):   # the cells a prop blocks, as (block key, mask), drawn the way gen_c.py draws them
    p = PJ[n]
    if p['c'] in ('deco', 'gate', 'floor') or p['t'] < 1.0: return []
    out = []
    for bi in {int((x - 8) // 256), int((x + 8) // 256)}:
        for bj in {int((z - 8) // 256), int((z + 8) // 256)}:
            if not os.path.exists('%s/d_%d_%d.png' % (D, bi, bj)): continue
            im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); ox, oz = (x - bi * 256) * 2, (z - bj * 256) * 2
            if p.get('poly'): d.polygon([(ox + a * 2, oz + b * 2) for a, b in p['poly']], fill=255)
            elif p.get('rad'): r = p['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
            m = np.asarray(im) > 0
            if m.any(): out.append(('%d_%d' % (bi, bj), m))
    return out
FOOT = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/foot.json'))
def tfoot(n, x, z):   # a tree's blocked cells: its fine footprint (foot.json) where it has one, else its trunk circle (0.75 rad)
    p = PJ[n]; out = []
    for bi in {int((x - 8) // 256), int((x + 8) // 256)}:
        for bj in {int((z - 8) // 256), int((z + 8) // 256)}:
            if not os.path.exists('%s/d_%d_%d.png' % (D, bi, bj)): continue
            im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); ox, oz = (x - bi * 256) * 2, (z - bj * 256) * 2
            if FOOT.get(n):
                for poly in FOOT[n]: d.polygon([(ox + a * 2, oz + b * 2) for a, b in poly], fill=255)
            elif p.get('rad'): r = p['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
            m = np.asarray(im) > 0
            if m.any(): out.append(('%d_%d' % (bi, bj), m))
    return out
tot = 0
for t in W['towns']:
    if t.get('old') or not t.get('npcs'): continue
    px, pz = t['p']; near = []; KS = [(bi, bj) for bi in range(int((px - 70) // 256), int((px + 70) // 256) + 1) for bj in range(int((pz - 70) // 256), int((pz + 70) // 256) + 1)]
    for bi, bj in KS:
        o = bins('%d_%d' % (bi, bj))
        if o is None: continue
        for i, x, z in o: near.append((NAMES[i], bi * 256 + x / 16, bj * 256 + z / 16))
    if any(n.startswith('zn_') and math.hypot(x - px, z - pz) < 50 for n, x, z in near): print(t['n'], 'already has its stations'); continue
    # the plaza centre is its monument / campfire; its size comes from the corner lamps
    cen = [(x, z) for n, x, z in near if PJ[n]['b'] in ('monument', 'campfire', 'obelisk') and math.hypot(x - px, z - pz) < 14]; assert len(cen) == 1, (t['n'], cen); cx, cz = cen[0]
    lamps = [math.hypot(x - cx, z - cz) for n, x, z in near if PJ[n]['b'] in ('lamp', 'brazier') and (abs(x - cx) < 1 or abs(z - cz) < 1) and math.hypot(x - cx, z - cz) < 40]
    Dg = max(lamps); sc = Dg / 19.8; print('==', t['n'], 'centre', round(cx, 1), round(cz, 1), 'D', round(Dg, 1), 'lamps', len(lamps))
    # the stalls go: out of the prop lists, their cells walkable again (the plaza under them is open paving)
    isst = lambda n, x, z: PJ[n]['b'] == 'stall' and abs(x - cx) + abs(z - cz) < Dg + 4
    for bi, bj in KS:
        k = '%d_%d' % (bi, bj); o = bins(k)
        if o is None or not len(o): continue
        st = np.array([isst(NAMES[i], bi * 256 + x / 16, bj * 256 + z / 16) for i, x, z in o])
        for i, x, z in o[st]:
            for kk, m in foot(NAMES[i], bi * 256 + x / 16, bj * 256 + z / 16): dpng(kk)[..., 0] &= ~(ndi.binary_dilation(m, iterations=1).astype(np.uint8))
        if st.any(): BINS[k] = o[~st]; print('   stalls out', int(st.sum()))
    # ... and so does any tree or bush standing below a station whose crown would hang over the NPC or the things behind them
    spots = [(cx + ST[nid][0][0] * sc, cz + ST[nid][0][1] * sc) for nid, _, _ in t['npcs']]
    def over(n, x, z):
        p = PJ[n]
        if p['c'] not in ('tree', 'bush'): return False
        pg, ax, ay, w, h, ox, oy = p['s']; x0, x1, z0 = x + (ox + w * 0.15) / 39.6, x + (ox + w * 0.85) / 39.6, z + oy / 39.6 / 0.479   # what its picture covers on the ground plane (the view squeezes z by sin 0.5)
        return any(x0 < sx + 2.2 and x1 > sx - 2.2 and z0 < sz + 0.5 and z > sz - 1 for sx, sz in spots)
    for bi, bj in KS:
        k = '%d_%d' % (bi, bj); o = BINS[k]
        if o is None or not len(o): continue
        tr = np.array([over(NAMES[i], bi * 256 + x / 16, bj * 256 + z / 16) for i, x, z in o])
        for i, x, z in o[tr]:
            print('   out:', NAMES[i], round(bi * 256 + x / 16 - cx, 1), round(bj * 256 + z / 16 - cz, 1))
            for kk, m in tfoot(NAMES[i], bi * 256 + x / 16, bj * 256 + z / 16): dpng(kk)[..., 0] &= ~(ndi.binary_dilation(m, iterations=1).astype(np.uint8))
        if tr.any(): BINS[k] = o[~tr]
    near = [q for q in near if not isst(*q) and not over(*q)]
    solid = [(n, x, z) for n, x, z in near if PJ[n]['c'] not in ('deco', 'floor')]; new = []; npcs = []
    for nid, x0, z0 in t['npcs']:
        (ax, az), props = ST[nid]; x, z = cx + ax * sc, cz + az * sc; npcs.append([nid, round(x, 1), round(z, 1)])
        for n, dx, dz in props:
            qx, qz = x + dx, z + dz; new.append((n, qx, qz))
            for m, sx, sz in solid:
                if math.hypot(sx - qx, sz - qz) < (PJ[m].get('rad') or 2.5) + (PJ[n].get('rad') or 2.0): print('   near', n, 'of', nid, ':', m, round(math.hypot(sx - qx, sz - qz), 1), 'm')
        if dpng('%d_%d' % (x // 256, z // 256))[int((z % 256) * 2), int((x % 256) * 2), 0] & 1: print('   NPC', nid, 'on a blocked cell')
    ax, az = t['a']
    for n, qx, qz in new:
        if PJ[n]['c'] != 'floor' and math.hypot(qx - ax, qz - az) < 3.5: print('   ', n, 'is', round(math.hypot(qx - ax, qz - az), 1), 'm from the arrival point')
        for k, m in foot(n, qx, qz):
            a = dpng(k); bi, bj = map(int, k.split('_')); ov = int((((a[..., 0] & 1) == 1) & m).sum())
            if ov > 6: print('   ', n, 'overlaps', ov, 'blocked cells')
            for nid, x, z in npcs:   # the NPC must not stand inside a footprint
                j, i = int((z - bj * 256) * 2), int((x - bi * 256) * 2)
                if 0 <= i < 512 and 0 <= j < 512 and m[max(0, j - 1):j + 2, max(0, i - 1):i + 2].any(): print('    NPC', nid, 'inside', n)
            a[..., 0] |= m.astype(np.uint8)
    # ground clutter (tufts, pebbles, bushes) under the new things goes; the new props go in
    for bi, bj in KS:
        k = '%d_%d' % (bi, bj); o = BINS[k]
        if o is None: continue
        X = bi * 256 + o[:, 1] / 16; Z = bj * 256 + o[:, 2] / 16; kill = np.zeros(len(o), bool); low = np.array([PJ[NAMES[i]]['c'] in ('deco', 'bush') for i in o[:, 0]], bool)
        for n, qx, qz in new: kill |= (np.hypot(X - qx, Z - qz) < (2.9 if n == 'zn_runering' else (PJ[n].get('rad') or 1.7) + 0.4)) & low
        add = [(IDX[n], round((qx - bi * 256) * 16), round((qz - bj * 256) * 16)) for n, qx, qz in new if (qx // 256, qz // 256) == (bi, bj)]
        if kill.any() or add:
            o = np.concatenate([o[~kill], np.array(add, '<i2').reshape(-1, 3)]); BINS[k] = o[np.argsort(o[:, 2], kind='stable')].astype('<i2'); tot += len(add); print('   block', k, '+', len(add), 'props, -', int(kill.sum()), 'clutter')
    t['npcs'] = npcs
print('props added', tot)
if WRITE:
    for k, o in BINS.items():
        if o is not None: o.astype('<i2').tofile('%s/o_%s.bin' % (D, k))
    for k, a in DPN.items(): Image.fromarray(a).save('%s/d_%s.png' % (D, k), optimize=True)
    for k in W['blocks']:   # the per-block prop counts the game reads
        pass
    json.dump(W, open(WF, 'w'), ensure_ascii=False, separators=(',', ':')); print('written')

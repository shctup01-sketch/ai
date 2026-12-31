# World generator driver: continent (stage A cache -> B -> C) + dungeons (D) -> rpg/world blocks and world.json
#   python3 gen.py <cache dir> <out dir (rpg/world)>
import sys, os, json, time, math, glob, numpy as np
from scipy import ndimage as ndi
import layout as L
import gen_b, gen_c, gen_d, mondata, snap, worldmap
from gen_c import togame
from wreg import hsh

SPR = [('어린 늑대', 'wolf_young'), ('굶주린 늑대|굶주린 들개', 'wolf_hungry'), ('늑대|들개|하이에나', 'wolf_grey'), ('쥐|박쥐', 'rat_field'), ('토끼', 'hare_meadow'), ('뱀|거머리|벌레|도마뱀|히드라', 'snake_grass'), ('개구리|두꺼비', 'turtle_sea'),
       ('멧돼지', 'boar_forest'), ('곰|트롤|설인|거인', 'troll_stone'), ('골렘|수호자|가고일|돌 정령', 'scarecrow_golem'), ('까마귀|하피|비룡', 'crow_field'), ('거미', 'spider_forest'), ('전갈', 'crab_sand'), ('나무|정령|망령|세이렌', 'treant'), ('고블린|코볼트', 'goblin_thief'), ('', 'bandit_grunt')]
TINT = {1: None, 6: '#7fae6a', 11: None, 16: '#b0a48c', 21: '#b8a898', 26: '#9aa6b4', 31: '#c8a070', 36: '#8fae6a', 41: '#7fc0c8', 46: '#e0a060', 51: '#c8e0f4', 56: '#8a70a8', 61: '#ff8a50', 66: '#6a5a7a'}
def monsters():
    import re
    mt = {}; byname = {}
    for lv, name, size, typ, agg, hp, ac, hit, dmg, exp, gold in mondata.MON:
        spr = next(s for k, s in SPR if not k or re.search(k, name)); band = (lv - 1) // 5 * 5 + 1; big = size == '대형'; key = 'w%02d' % lv; el = typ == '정예'
        e = dict(name=name, mv=[2.6 + (0.5 if typ == '유리' else 0) - (0.4 if typ == '탱커' else 0), 0.8], lv=lv, hp=hp, ac=ac, hitB=hit, dmg=dmg, sc=1.3 if big else 0.9, aggro=3.2 if agg else 0, exp=exp, gold=gold, pot=round(0.05 + lv * 0.004, 3), re=8 + lv // 10, spr=spr, dsc=1.15 if el else 1.0)   # no extra enlargement for 대형: their models are big already, more only blurs the sprite
        if el: e['elite'] = 1
        if TINT[band] and band > 5: e['tint'] = [['multiply', TINT[band], 0.5]]
        if name in mondata.AGGRO: e['aggro'] = 3.2
        md = mondata.MODEL.get(name)
        if md:
            e['spr'] = md.split('+')[0]
            if not md.endswith('+tint'): e.pop('tint', None)
        if name in mondata.DSC: e['dsc'] = mondata.DSC[name]
        mt[key] = e; byname[name] = key
    # the uploaded models that are no design monster: further kinds of their fields, under their own names
    row = {m[0]: m for m in mondata.MON}; extra = {}
    for lv, name, size, el, agg, spr, fields in mondata.EXTRA:
        b = row[lv] if row[lv][3] != '정예' else row[lv - 1]; big = size == '대형'; key = 'x_' + spr
        e = dict(name=name, mv=[2.6 - (0.4 if big else 0), 0.8], lv=lv, hp=round(b[5] * (1.5 if el else 1) * (1.2 if big else 1)), ac=b[6], hitB=b[7], dmg=[b[8][0], b[8][1], b[8][2] + (2 if el else 0)], sc=1.3 if big else 0.9, aggro=3.2 if agg else 0,
                 exp=round(b[9] * (1.7 if el else 1) * (1.1 if big else 1)), gold=round(b[10] * (1.6 if el else 1)), pot=round(0.05 + lv * 0.004, 3), re=8 + lv // 10 + (2 if el else 0), spr=spr, dsc=1.15 if el else 1.0)   # no extra enlargement for 대형: their models are big already, more only blurs the sprite
        if el: e['elite'] = 1
        mt[key] = e
        for f in fields: extra.setdefault(f, []).append(key)
    monsters.extra = extra
    # big models: drawn so one sheet pixel never covers more than one screen pixel (a stretched sprite reads blurred and cheap)
    SH = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'mobs', 'mobs.json'), encoding='utf-8'))
    for e in mt.values():
        if e['name'] in mondata.DSC: continue
        js = SH.get(e['spr'], {}).get('scale', 1) if isinstance(SH.get(e['spr']), dict) else 1
        if js > 1: e['dsc'] = 0.8 if e.get('elite') else 0.72
        elif e['sc'] > 1: e['dsc'] = 1.0
    return mt, byname

if __name__ == '__main__':
    cache, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); t = time.time()
    for f in glob.glob(out + '/[gdo]_*'): os.remove(f)
    R = gen_b.build(cache); zones = R.Z; nsite = len(zones); print('continent objects', len(R.objects()[0]), 'time %.0f' % (time.time() - t))
    res = gen_c.export(R, out); print('continent blocks', len(res), 'time %.0f' % (time.time() - t))
    DG = gen_d.build(zones)
    for d in DG: res += gen_c.export(d['R'], out, True)
    print('all blocks', len(res), 'time %.0f' % (time.time() - t))
    # ---- reachability, on the exported cells (2 m): every field, town and dungeon entrance from the old town
    keys = {(r[0], r[1]) for r in res}; bis = [r[0] for r in res if r[0] < 30]; bjs = [r[1] for r in res if r[0] < 30]; i0, j0 = min(bis), min(bjs); Wg = (max(bis) - i0 + 1) * 128; Hg = (max(bjs) - j0 + 1) * 128; G = np.ones((Hg, Wg), bool)
    for r in res:
        if r[0] < 30: G[(r[1] - j0) * 128:(r[1] - j0 + 1) * 128, (r[0] - i0) * 128:(r[0] - i0 + 1) * 128] = np.asarray(__import__('PIL.Image', fromlist=['x']).fromarray(r[4]).resize((128, 128), 0))
    ox0, ox1, oz0, oz1 = L.OLD; lab, n = ndi.label(~G); at = lambda X, Z: lab[int((togame(X, Z)[1] - j0 * 256) / 2), int((togame(X, Z)[0] - i0 * 256) / 2)]
    main = at(L.XT + 1, L.ZT + 185); bad = [z['name'] for z in zones[:nsite] if z['kind'] != 'mount' and z['name'] not in ('하르벤 마을', '망각의 섬') and at(*gen_b.S[z['id']].get('pt', (z['X'], z['Z']))) != main]
    print('NOT REACHABLE:', bad); print('portals off the main land:', [p['key'] for p in R.portals if at(p['X'], p['Z']) != main])
    # ---- world.json
    mt, byname = monsters(); Z = []
    for i, z in enumerate(zones):
        k = dict(field=0, town=1, castle=2, mount=3, dungeon=4)[z['kind']]; e = dict(n=z['name'], k=k, lv=z['lv'], t=z.get('terr', 0))
        if k == 0: e['m'] = [byname[n] for n in mondata.FIELD[z['name']]] + monsters.extra.get(z['name'], [])
        if k == 4:
            band = [byname[m[1]] for m in mondata.MON if (m[0] - 1) // 5 * 5 + 1 == z['lv']]; pick = sorted(band[:4], key=lambda q: hsh(i, int(q[1:])))[:3]; e['m'] = pick + ([band[4]] * 1 if z['floor'] == len([q for q in L.DUNGEONS if q[0] == z['dkey']][0][3]) - 1 else [])
        e['th'] = z['theme']; Z.append(e)
    g2 = lambda X, Z_: [round(v, 1) for v in togame(X, Z_)]
    towns = [dict(n=T['name'], p=g2(T['X'], T['Z']), t=T['terr'], c=T.get('castle', 0), old=T.get('old', 0), npcs=[[q[0]] + g2(q[1], q[2]) for q in T['npcs']]) for T in R.towns]; towns[0]['s'] = [-9.9, 3.96]   # s: where a new hero stands and a fallen one wakes up (the first town only)
    PT = []; byk = {}
    for d in DG: byk.setdefault(d['key'], []).append(d)
    for p in R.portals:
        fl = byk[p['key']]; f0 = [q for q in fl[0]['P'] if q['kind'] == 'up'][0]
        PT.append(dict(p=g2(p['X'], p['Z']), r=p['r'], to=g2(*f0['arr']), n=fl[0]['name'] + ' 1층')); PT.append(dict(p=g2(f0['X'], f0['Z']), r=f0['r'], to=g2(p['X'], p['Z'] + 5.5), n='지상'))
        for a, b in zip(fl[:-1], fl[1:]):
            dn = [q for q in a['P'] if q['kind'] == 'down'][0]; up = [q for q in b['P'] if q['kind'] == 'up'][0]
            PT.append(dict(p=g2(dn['X'], dn['Z']), r=dn['r'], to=g2(*up['arr']), n='%s %d층' % (b['name'], b['fl'] + 1))); PT.append(dict(p=g2(up['X'], up['Z']), r=up['r'], to=g2(*dn['arr']), n='%s %d층' % (a['name'], a['fl'] + 1)))
    a, b = R.boat; PT.append(dict(p=g2(*a), r=2.6, to=g2(b[0] + 5, b[1] + 1), n='망각의 섬')); PT.append(dict(p=g2(*b), r=2.6, to=g2(a[0] - 5, a[1] + 1), n='은빛 갈대밭 나루'))
    A = R.A; cut = [[g2(x, z) for x, z in A['polys'][q]] for q, l in enumerate(A['links']) if 0 in (gen_b.S[l[0]]['id'], gen_b.S[l[1]]['id']) or '하르벤 마을' in (gen_b.S[l[0]]['name'], gen_b.S[l[1]]['name'])]
    # view: how the page draws the world (PPM pixels a metre, PITCH, X0 and TOP: where 0, 0 lies in the picture); old: only while the hand-built town stands in the middle of it
    W = dict(B=256, view=dict(PPM=26.83, PITCH=0.5, X0=-251.4472, TOP=117.7026), blocks={'%d_%d' % (r[0], r[1]): [r[2], r[3]] for r in res}, zones=Z, towns=towns, portals=PT, mt=mt, old=dict(rect=[-182.0, 179.2, -165.2, 173.6], cut=cut), terr=[''] + [T['name'] for T in L.TERR])
    json.dump(W, open(os.path.join(out, 'world.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    sz = sum(os.path.getsize(f) for f in glob.glob(out + '/*')); print('world dir %.1f MB, blocks %d, time %.0f' % (sz / 1e6, len(res), time.time() - t))
    snap.run(out); worldmap.run(out, os.path.join(out, '..', 'town'))

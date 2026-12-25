# Rewrite only the monster table and the fields' monster lists of rpg/world/world.json from mondata.py (no map rebuild).
#   python3 tools/world/monpatch.py
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen, mondata
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'world', 'world.json')
W = json.load(open(p, encoding='utf-8')); mt, byname = gen.monsters(); names = {z['n'] for z in W['zones']}
miss = [f for f in list(mondata.FIELD) + list(gen.monsters.extra) if f not in names]; assert not miss, miss
for z in W['zones']:
    if z['k'] == 0: z['m'] = [byname[n] for n in mondata.FIELD[z['n']]] + gen.monsters.extra.get(z['n'], [])
W['mt'] = mt
json.dump(W, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('monsters', len(mt), 'fields', sum(1 for z in W['zones'] if z['k'] == 0), 'models', sorted({e['spr'] for e in mt.values()}).__len__())

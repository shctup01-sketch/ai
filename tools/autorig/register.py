#!/usr/bin/env python3
"""Add (or update) a character in rpg/chars/chars.json after tools/autorig/sheets.sh has packed its sheets.
   python3 tools/autorig/register.py <id> --cls knight|archer|mage --sex m|f --name 기사
Walk drift comes from tools/charsprite/c2out/raw/<id>_drift_<dir>.txt (written by sheets.sh); the attack/skill
hit frames come from the clip style recorded in tools/autorig/models.json; drawing archers and mages also get "shot" (where the arrow leaves the bow / the spell leaves the casting hand, per
direction, from <id>_shot_<dir>.txt), which rpg/index.html uses as the arrow's start."""
import argparse, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..'))
CJ = os.path.join(REPO, 'rpg/chars/chars.json'); RAW = os.path.join(REPO, 'tools/charsprite/c2out/raw')
ap = argparse.ArgumentParser(); ap.add_argument('id'); ap.add_argument('--cls', required=True, choices=['knight', 'archer', 'mage'])
ap.add_argument('--sex', default='m', choices=['m', 'f']); ap.add_argument('--name', required=True); a = ap.parse_args()
reg = json.load(open(os.path.join(HERE, 'models.json'))); m = reg.get(a.id)
if not m: raise SystemExit(f'{a.id} is not in tools/autorig/models.json (run autorig.py with --name {a.id})')
if m.get('kind') != 'humanoid': raise SystemExit('chars.json is the player-character list; only humanoids can go in (quad/blob sheets are still packed into rpg/chars/<id>/)')
walk = []
for d in range(8):
    walk.append(json.loads(open(f'{RAW}/{a.id}_drift_{d}.txt').read().strip().splitlines()[-1])['drift'])
L = json.load(open(CJ))
if m.get('weapon') in ('bow', 'staff'):   # hero2's own archer/mage clips: same timing as those characters
    ka = json.loads(json.dumps(L['archer_m' if m['weapon'] == 'bow' else 'mage_m']['ka']))
else:
    h = m.get('hits', {'atk': 4, 'skill': [4, 6]})
    ka = {'idle': {'r': 0, 'ms': 140, 'loop': 1, 'n': 12}, 'walk': {'r': 1, 'ms': 88, 'loop': 1, 'n': 16},
          'atk': {'r': 2, 'ms': m.get('atk_ms', [70, 65, 60, 50, 40, 35, 45, 60, 70, 75, 80, 85]), 'n': 12, 'hit': h['atk']},
          'skill': {'r': 3, 'ms': m.get('skill_ms', [70, 65, 55, 50, 45, 45, 50, 55, 65, 75, 80, 85]), 'n': 12, 'hit': h['skill']},
          'hit': {'r': 4, 'ms': 55}, 'death': {'r': 5, 'ms': 230, 'hold': 1}}
L[a.id] = {'name': a.name, 'cls': a.cls, 'sex': a.sex, 'dir': f'chars/{a.id}/', 'port': f'chars/{a.id}/port.webp', 'ka': ka, 'walk': walk}
# drawing archers (models.json "draw") and mages: where the arrow leaves the bow / the spell leaves the casting hand on the atk release frame, per direction:
# [x, y, depth] in 256px-render px from the foot point (wsheets.py saves render.js's "shot" next to the drift)
shot = []
for d in range(8):
    f = f'{RAW}/{a.id}_shot_{d}.txt'
    if os.path.exists(f):
        j = json.loads(open(f).read().strip().splitlines()[-1]); shot.append(j.get('shot'))
if len(shot) == 8 and all(shot): L[a.id]['shot'] = shot
open(CJ, 'w').write(json.dumps(L, ensure_ascii=False, indent=1)); print('chars.json:', a.id, json.dumps(L[a.id], ensure_ascii=False)[:300])

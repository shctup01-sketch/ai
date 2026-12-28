"""Where a ranged monster's arrow leaves the bow / a caster's spell leaves the hand: mobs.json <id>.shot = 8 x [x, y, depth] in 256px-render px
from the foot point, measured on the attack's hit frame (render.js; casters without a staff orb use the hand that is furthest forward).
   python3 tools/autorig/mobshot.py [id ...]     (no ids: every mob marked ranged or cast)"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); MJ = os.path.join(ROOT, 'rpg/mobs/mobs.json')
M = json.load(open(MJ)); ids = sys.argv[1:] or [k for k, v in M.items() if isinstance(v, dict) and (v.get('ranged') or v.get('cast'))]
env = dict(os.environ, NODE_PATH=os.environ.get('NODE_PATH', '/opt/node22/lib/node_modules')); tmp = tempfile.mkdtemp()
def one(job):
    cid, d = job; a = M[cid]['ka']['atk']
    out = subprocess.run(['node', os.path.join(HERE, 'render.js'), f"?ch={cid}&dir={d}&fr={a['n']}&rows=atk&hit={a['hit']}&shand=1", f'{tmp}/{cid}_{d}.png'], cwd=os.path.join(ROOT, 'tools/charsprite'), env=env, capture_output=True, text=True, timeout=300).stdout
    return cid, d, json.loads(out.strip().splitlines()[-1]).get('shot')
with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, [(c, d) for c in ids for d in range(8)]))
for cid in ids:
    s = [r[2] for r in sorted(R) if r[0] == cid]
    if len(s) == 8 and all(s): M[cid]['shot'] = s; print(cid, s[0], s[2])
    else: print(cid, 'NO SHOT')
import re; txt = json.dumps(M, ensure_ascii=False, indent=1); txt = re.sub(r'\[\s+([\d\s,]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', txt); open(MJ, 'w').write(txt + '\n')

"""Re-pack monster sheets from the raw renders kept in tools/charsprite/c2out/raw (no re-render), then trim them:
   python3 tools/autorig/repackmobs.py [id ...]      (no ids: every monster in rpg/mobs/mobs.json)
Used when only the packing changes (e.g. the pixel pass was dropped for smooth sprites)."""
import json, os, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def one(cid):
    import mobsheets as MS
    M = json.load(open(MS.MJ)); MS.pack(cid, M[cid].get('cell', 192)); return cid
if __name__ == '__main__':
    import mobsheets as MS
    M = json.load(open(MS.MJ)); ids = sys.argv[1:] or [k for k, v in M.items() if isinstance(v, dict) and 'ka' in v]
    with ProcessPoolExecutor(4) as ex:
        for cid in ex.map(one, ids): print(cid, 'packed', flush=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'trimsheets.py'), *ids], check=True)   # one process: it rewrites mobs.json

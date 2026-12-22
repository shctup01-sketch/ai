#!/usr/bin/env python3
"""Re-bake only the death sheet of monsters (the frames spread by movement: hero2.html ?tw=arc), leaving the other sheets as they are.
   python3 tools/autorig/redeath.py id [id ...]
The death strips are rendered again, all sheets packed into a scratch folder (the style pass looks at every sheet of the monster), and only
the death sheet is copied over; its trim entry is dropped so trimsheets.py makes it again (run that afterwards: python3 tools/autorig/trimsheets.py id ...)."""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mobsheets as MS
REAL = MS.MOBS; L = json.load(open(MS.MJ)); jobs = int(os.environ.get('JOBS', 4))
for cid in sys.argv[1:]:
    J = L[cid]
    if J.get('split'): print(cid, 'is split into directions: not handled here'); continue
    r = J['ka']['death']['r']; cell = J.get('cell', 192); rk = J.get('scale', 1) * cell / 192
    if not MS.render(cid, jobs, rk, only=('death',), cell=cell): print(cid, 'render failed'); continue
    tmp = tempfile.mkdtemp(prefix='redeath_'); MS.MOBS = tmp
    try:
        raw_port = f'{MS.RAW}/mob_{cid}_port.png'
        if not os.path.exists(raw_port): shutil.copy(os.path.join(REAL, cid, 'port.webp'), raw_port)   # pack() wants a portrait strip; only the death sheet is kept
        MS.pack(cid, cell); shutil.copy(os.path.join(tmp, cid, f'{r}.webp'), os.path.join(REAL, cid, f'{r}.webp'))
    finally: MS.MOBS = REAL; shutil.rmtree(tmp, ignore_errors=True)
    M = json.load(open(MS.MJ)); t = M[cid].get('trim') or {}; t.pop(str(r), None); open(MS.MJ, 'w').write(json.dumps(M, ensure_ascii=False, indent=1)); print(cid, 'death sheet redone', flush=True)

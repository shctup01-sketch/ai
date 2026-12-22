#!/usr/bin/env python3
"""Re-bake only the death sheet of monsters (the frames spread by movement: hero2.html ?tw=arc), leaving the other sheets as they are.
   python3 tools/autorig/redeath.py id [id ...]
The death strips are rendered again, all sheets packed into a scratch folder (the style pass looks at every sheet of the monster), and only
the death sheet is copied over; its trim entry is dropped so trimsheets.py makes it again (run that afterwards: python3 tools/autorig/trimsheets.py id ...).
CLIPS=atk,death (env): re-bake these sheets instead of only death (timings in mobs.json are kept, so the clip lengths must not have changed)."""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mobsheets as MS
REAL = MS.MOBS; L = json.load(open(MS.MJ)); jobs = int(os.environ.get('JOBS', 4)); CL = tuple(os.environ.get('CLIPS', 'death').split(','))
for cid in sys.argv[1:]:
    J = L[cid]
    if J.get('split'): print(cid, 'is split into directions: not handled here'); continue
    cell = J.get('cell', 192); rk = J.get('scale', 1) * cell / 192; GROW = float(os.environ.get('GROW', 1)); CLs = CL
    if GROW != 1:   # GROW=1.2: more room round the body (a death that ran out of its cell): every sheet again, zoomed out and in bigger cells, drawn the same size
        CL = tuple(J['ka']); rk *= GROW; cell = int(round(cell * GROW))
    RS = [J['ka'][c]['r'] for c in CL]
    if not MS.render(cid, jobs, rk, only=CL, cell=cell): print(cid, 'render failed'); continue
    tmp = tempfile.mkdtemp(prefix='redeath_'); MS.MOBS = tmp
    try:
        raw_port = f'{MS.RAW}/mob_{cid}_port.png'
        if not os.path.exists(raw_port): shutil.copy(os.path.join(REAL, cid, 'port.webp'), raw_port)   # pack() wants a portrait strip; only the death sheet is kept
        MS.pack(cid, cell)
        for r in RS: shutil.copy(os.path.join(tmp, cid, f'{r}.webp'), os.path.join(REAL, cid, f'{r}.webp'))
    finally: MS.MOBS = REAL; shutil.rmtree(tmp, ignore_errors=True)
    M = json.load(open(MS.MJ)); t = M[cid].get('trim') or {}; [t.pop(str(r), None) for r in RS]
    if GROW != 1: M[cid]['cell'] = cell; M[cid]['scale'] = round(192 * rk / cell, 3)
    CL = CLs; open(MS.MJ, 'w').write(json.dumps(M, ensure_ascii=False, indent=1)); print(cid, '/'.join(CL), 'sheet redone', flush=True)

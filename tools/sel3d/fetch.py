#!/usr/bin/env python3
# Fetches the CC0 models of the character-creation scene from Poly Haven (polyhaven.com, CC0) as glTF 1k into <out>/raw/<id>/.
# usage: fetch.py <out dir> id [id ...]      The raw files are not committed; pack.sh turns them into rpg/sel3d/e/<id>.glb.
import json, os, sys, urllib.request
out = sys.argv[1]
def get(u, p=None):
    rq = urllib.request.Request(u, headers={'User-Agent': 'asset-fetch/1.0'})
    d = urllib.request.urlopen(rq, timeout=120).read()
    if p: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(d)
    return d
for a in sys.argv[2:]:
    d = os.path.join(out, 'raw', a)
    if os.path.exists(os.path.join(d, a + '.gltf')): print(a, 'have'); continue
    f = json.loads(get('https://api.polyhaven.com/files/' + a))
    g = f['gltf'].get('1k') or f['gltf'][sorted(f['gltf'])[0]]; g = g['gltf']
    get(g['url'], os.path.join(d, a + '.gltf'))
    n = 0
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel)); n += inc.get('size', 0)
    print(a, 'ok', round(n / 1e6, 1), 'MB')

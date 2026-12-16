#!/usr/bin/env python3
"""Deploy-time packing for the RPG (run by .github/workflows/deploy-game.yml on the assembled site copy, never on the repo).

   python3 tools/build/rpgpack.py site/rpg

Two things a returning player pays for on every update, and a first visit on every map edge:
1. Many small requests. Files that are always fetched together are joined into one pack (raw bytes back to back, no header):
     mobs/<id>/0..N.webp            -> mobs/<id>.pak       (a monster's sheets: 5-6 requests -> 1; port.webp stays its own file, pages show it in <img>)
     world/g_K.webp d_K.png o_K.bin -> world/b_K.pak       (a 256 m block of the map or a dungeon floor: 3 -> 1)
     world/m_*.webp                 -> world/m.pak         (the 19 ground materials: 19 -> 1)
     town/t_X_Y.webp                -> town/t_<X//2>_<Y//2>.pak  (2 x 2 town tiles: 4 -> 1)
   The game reads pak.json and cuts a file out of its pack (index.html: blobOf). The packed originals are removed from the site copy, so the
   published site does not grow (GitHub Pages keeps a site under 1 GB).
2. Every file used to carry ?v=<build>, so each update re-downloaded every picture of the game. Now a pack carries the hash of its bytes and
   every other file the hash of its folder: an update only re-downloads what changed.
pak.json: { p: {pack: [hash, [[file, length], ...]]}, d: {folder: hash} } (a file's offset = the lengths before it).  Without pak.json (a local checkout) the game loads the
loose files as before."""
import hashlib, json, os, re, sys, collections

ROOT = sys.argv[1].rstrip('/')
H = lambda b: hashlib.sha1(b).hexdigest()[:10]
rel = lambda p: os.path.relpath(p, ROOT).replace(os.sep, '/')
groups = collections.OrderedDict()   # pack path -> [file paths]

mobs = json.load(open(os.path.join(ROOT, 'mobs/mobs.json')))
for mid, m in mobs.items():
    if not isinstance(m, dict) or m.get('split'): continue   # a split boss streams one direction at a time: packing it would load all of it
    d = os.path.join(ROOT, 'mobs', mid)
    if not os.path.isdir(d): continue
    fs = sorted((f for f in os.listdir(d) if re.fullmatch(r'\d+\.webp', f)), key=lambda f: int(f.split('.')[0]))
    if len(fs) > 1: groups['mobs/%s.pak' % mid] = ['mobs/%s/%s' % (mid, f) for f in fs]

W = os.path.join(ROOT, 'world')
for f in sorted(os.listdir(W)):
    m = re.fullmatch(r'g_(-?\d+_-?\d+)\.webp', f)
    if not m: continue
    k = m.group(1); fs = ['world/g_%s.webp' % k, 'world/d_%s.png' % k, 'world/o_%s.bin' % k]
    groups['world/b_%s.pak' % k] = [x for x in fs if os.path.exists(os.path.join(ROOT, x))]
groups['world/m.pak'] = ['world/' + f for f in sorted(os.listdir(W)) if re.fullmatch(r'm_[a-z]+\.webp', f)]

T = os.path.join(ROOT, 'town'); tg = collections.defaultdict(list)
for f in sorted(os.listdir(T)):
    m = re.fullmatch(r't_(\d+)_(\d+)\.webp', f)
    if m: tg['town/t_%d_%d.pak' % (int(m.group(1)) // 2, int(m.group(2)) // 2)].append('town/' + f)
groups.update(sorted(tg.items()))

man = {'p': {}, 'd': {}}; n0 = n1 = 0
for pk, fs in groups.items():
    if not fs: continue
    blob = bytearray(); L = []
    for f in fs:
        b = open(os.path.join(ROOT, f), 'rb').read(); L.append([f, len(b)]); blob += b
    open(os.path.join(ROOT, pk), 'wb').write(blob); man['p'][pk] = [H(bytes(blob)), L]; n0 += len(fs); n1 += 1
    for f in fs: os.remove(os.path.join(ROOT, f))

# every other file: the hash of its folder (names and bytes of what is in it), so a folder nobody touched keeps its address across updates
dh = collections.defaultdict(hashlib.sha1)
for dp, dn, fn in os.walk(ROOT):
    dn.sort()
    for f in sorted(fn):
        p = os.path.join(dp, f); r = rel(p)
        if r in ('index.html', 'pak.json') or f.endswith('.pak'): continue
        h = dh[rel(dp)]; h.update(f.encode()); h.update(open(p, 'rb').read())
man['d'] = {k if k != '.' else '': v.hexdigest()[:10] for k, v in sorted(dh.items())}
json.dump(man, open(os.path.join(ROOT, 'pak.json'), 'w'), separators=(',', ':'))
print('packed %d files into %d packs; %d folders hashed; pak.json %d KB' % (n0, n1, len(man['d']), os.path.getsize(os.path.join(ROOT, 'pak.json')) // 1024))

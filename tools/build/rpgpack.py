#!/usr/bin/env python3
"""Deploy-time packing for the RPG (run by .github/workflows/deploy-game.yml on the assembled site copy, never on the repo).

   python3 tools/build/rpgpack.py site/rpg

Two things a returning player pays for on every update, and a first visit on every map edge:
1. Many small requests. Files that are always fetched together are joined into one pack (raw bytes back to back, no header):
     mobs/<id>/0..N.webp            -> mobs/<id>.pak       (a monster's sheets: 5-6 requests -> 1; port.webp stays its own file, pages show it in <img>)
     world/g_K.webp d_K.png o_K.bin -> world/b_K.pak       (a 256 m block of the map or a dungeon floor: 3 -> 1)
     world/m_*.webp                 -> world/m.pak         (the 19 ground materials: 19 -> 1)
     town/t_X_Y.webp                -> town/t_<X//2>_<Y//2>.pak  (2 x 2 town tiles: 4 -> 1)
     world/p<i>.webp                -> world/q<first>.pak  (prop atlas pages used by the same map blocks)
     town/a<i>.webp                 -> town/a_<i//4>.pak   (the town's atlas pages, 4 to a pack)
     npcs/<id>/s.webp               -> npcs/s.pak          (every town NPC)
     chars/<id>/0..6.webp, w_<it>_0..6.webp -> chars/<id>/b.pak, w_<it>_.pak (a hero's body sheets; each worn item's layers)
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

# the prop atlas pages (world/p<i>.webp): pages that the same map blocks use are joined, so walking into an area costs a few requests,
# not one per page. Grouped by which blocks use each page (o_K.bin lists the props a block holds, props.json the page each prop is on):
# two groups merge while the blocks using them overlap by half or more and the pack stays under 1.5 MB.
P = json.load(open(os.path.join(W, 'props.json'))); WPS = list(P['props'].values())
def pgs(p):
    s = {p['s'][0]}
    if p.get('sh'): s.add(p['sh'][0])
    for n in p.get('an') or []:
        if n in P['props']: s.add(P['props'][n]['s'][0])
    return s
use = collections.defaultdict(set)
for f in sorted(os.listdir(W)):
    m = re.fullmatch(r'o_(-?\d+_-?\d+)\.bin', f)
    if not m: continue
    b = open(os.path.join(W, f), 'rb').read(); a = memoryview(b).cast('h') if len(b) % 2 == 0 else []
    for k in range(0, len(a) - 2, 3):
        if 0 <= a[k] < len(WPS):
            for pg in pgs(WPS[a[k]]): use[pg].add(m.group(1))
psz = lambda i: os.path.getsize(os.path.join(W, 'p%d.webp' % i))
G = [[{pg}, set(v)] for pg, v in sorted(use.items()) if os.path.exists(os.path.join(W, 'p%d.webp' % pg))]
while True:
    best = None
    for i in range(len(G)):
        for j in range(i + 1, len(G)):
            a, b = G[i][1], G[j][1]; J = len(a & b) / len(a | b)
            if J >= 0.5 and (best is None or J > best[0]) and sum(psz(x) for x in G[i][0] | G[j][0]) <= 1500000: best = (J, i, j)
    if not best: break
    _, i, j = best; G[i] = [G[i][0] | G[j][0], G[i][1] | G[j][1]]; del G[j]
for g, _ in sorted(G, key=lambda g: min(g[0])):
    if len(g) > 1: groups['world/q%d.pak' % min(g)] = ['world/p%d.webp' % x for x in sorted(g)]

# the town's own atlas pages (town/a<i>.webp, all of them on show in the one town): 4 to a pack
ta = collections.defaultdict(list)
for f in sorted(os.listdir(T), key=lambda f: (len(f), f)):
    m = re.fullmatch(r'a(\d+)\.webp', f)
    if m: ta['town/a_%d.pak' % (int(m.group(1)) // 4)].append('town/' + f)
groups.update((k, v) for k, v in sorted(ta.items()) if len(v) > 1)

# town NPCs: every idle strip is on show in the town at once
N = os.path.join(ROOT, 'npcs'); groups['npcs/s.pak'] = ['npcs/%s/s.webp' % d for d in sorted(os.listdir(N)) if os.path.isfile(os.path.join(N, d, 's.webp'))]

# a hero's sheets: the 7 body sheets (and the n-variant set) together, and each worn item's 7 layer sheets together.
# the attack-motion variants (2st, n2th, w_<it>_2tw ...) stay loose: only the motion of the weapon in hand is ever fetched
CH = json.load(open(os.path.join(ROOT, 'chars/chars.json')))
for d in sorted({v['dir'].rstrip('/') for v in CH.values() if isinstance(v, dict) and v.get('dir')}):   # chars/<id>/, and kn/ (the first knight)
    if not os.path.isdir(os.path.join(ROOT, d)): continue
    hg = collections.defaultdict(list)
    for f in sorted(os.listdir(os.path.join(ROOT, d))):
        m = re.fullmatch(r'(n?)(\d)\.webp', f) or re.fullmatch(r'(w_.+_n?)(\d)\.webp', f)
        if m: hg['%s/%s.pak' % (d, m.group(1) or 'b')].append((int(m.group(2)), '%s/%s' % (d, f)))
        m = re.fullmatch(r'(\d)(th)\.webp', f)   # the druids' spear bodies: a full set of their own
        if m: hg['%s/%s.pak' % (d, m.group(2))].append((int(m.group(1)), '%s/%s' % (d, f)))
    for k, v in sorted(hg.items()):
        if len(v) > 1: groups[k] = [f for _, f in sorted(v)]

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
loose = {}   # pre.json: every file outside the packs with its size - what the game stores on the device ahead of time (index.html: KEEP)
for dp, dn, fn in os.walk(ROOT):
    dn.sort()
    for f in sorted(fn):
        p = os.path.join(dp, f); r = rel(p)
        if r in ('index.html', 'pak.json', 'pre.json') or f.endswith('.pak'): continue
        h = dh[rel(dp)]; h.update(f.encode()); h.update(open(p, 'rb').read())
        if r not in ('sw.js', 'manifest.webmanifest') and not f.endswith('.html'): loose[r] = os.path.getsize(p)
man['d'] = {k if k != '.' else '': v.hexdigest()[:10] for k, v in sorted(dh.items())}
json.dump(man, open(os.path.join(ROOT, 'pak.json'), 'w'), separators=(',', ':'))
json.dump(loose, open(os.path.join(ROOT, 'pre.json'), 'w'), separators=(',', ':'))
print('packed %d files into %d packs; %d folders hashed; pak.json %d KB' % (n0, n1, len(man['d']), os.path.getsize(os.path.join(ROOT, 'pak.json')) // 1024))
# ver.txt: the build number alone (index.html "AY = 60, V = <n>"), a few bytes: the open game asks for this every few minutes to learn of an update,
# instead of downloading the whole page each time. Written after the walk above, so it is in no list of files to keep on the device
import re as _re
_m = _re.search(r'AY = 60, V = (\d+)', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())
if _m: open(os.path.join(ROOT, 'ver.txt'), 'w').write(_m.group(1))


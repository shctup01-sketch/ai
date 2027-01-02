#!/usr/bin/env python3
"""Deploy-time packing for the RPG (run by .github/workflows/deploy-game.yml on the assembled site copy, never on the repo).

   python3 tools/build/rpgpack.py site/rpg

Two things a returning player pays for on every update, and a first visit on every map edge:
1. Many small requests. Files that are always fetched together are joined into one pack (raw bytes back to back, no header):
     world/g_K.webp d_K.png o_K.bin -> world/b_K.pak       (a 256 m block of the map or a dungeon floor: 3 -> 1; mixed ground: x_K, t_K for g_K;
                                                                          with them the lift of standing things h_K and the masks of moving water wt_K_*, ws_K_*)
     world/m_*.webp                 -> world/m.pak         (the ground materials of the open country: 8 -> 1)
     chars/<id>/0..6.webp, w_<it>_0..6.webp -> chars/<id>/b.pak, w_<it>_.pak (a hero's body sheets; each worn item's layers: 0, standing, which
                                     everybody near is waited for with) and bx1.pak, w_<it>_x1.pak ... (the rest, a movement each)
   The game reads pak.json and cuts a file out of its pack (index.html: blobOf). The packed originals are removed from the site copy, so the
   published site does not grow (GitHub Pages keeps a site under 1 GB).
   The pictures of the map (town/t_*, town/a*, world/p*), the monsters' sheets and the town NPCs' strips stay single files: a screen shows some of them, and in packs it
   had to wait for the others as well (the first screen of the town: 7.5 MB of packs for 4.1 MB of pictures).
2. Every file used to carry ?v=<build>, so each update re-downloaded every picture of the game. Now a pack carries the hash of its bytes and
   every other file the hash of its folder: an update only re-downloads what changed.
3. The page itself: comments are taken out (strip.js), and the game's main script becomes a file of its own, app.js. A phone reads the page twice (the frame that keeps the
   game lying down, and the game inside it: two addresses), which was 450 KB twice; now the small page is read twice and the script once, and kept on the device.
4. A file whose bytes are those of another one is published once (chars, the select screen's pictures too, kn, mobs).
5. The sheets and voices of monsters that nothing open today can show are left out of the site (openmobs.js says which; they stay in the repo and come back by themselves
   when their land opens). Their portraits stay, and mobs.json loses their lines, so that the game never asks for a sheet that is not there.
pak.json: { p: {pack: [hash, [[file, length], ...]]}, d: {folder: hash}, l: {file: its own hash}, a: {file: the same file kept elsewhere} } (a file's offset = the lengths before it).  Without pak.json (a local checkout) the game loads the
loose files as before."""
import hashlib, json, os, re, subprocess, sys, collections

ROOT = sys.argv[1].rstrip('/')
H = lambda b: hashlib.sha1(b).hexdigest()[:10]
rel = lambda p: os.path.relpath(p, ROOT).replace(os.sep, '/')
groups = collections.OrderedDict()   # pack path -> [file paths]
HERE = os.path.dirname(os.path.abspath(__file__))
# the page and its scripts without their comments; if this cannot run, they are published as they are
try: subprocess.run(['node', '--expose-internals', os.path.join(HERE, 'strip.js')] + [os.path.join(ROOT, f) for f in ('index.html', 'audio.js', 'element.js', 'codex.js', 'region.js', 'sw.js', 'ui/dragon.js', 'ui/dragon.css') if os.path.exists(os.path.join(ROOT, f))], check=True, timeout=120)
except Exception as e: print('::warning::comments stay in: %s' % e)

# the monsters of closed land go before anything else is looked at: a picture two of them share must be kept under the name of one that stays. If the list cannot be made, all of them are published
try: print(subprocess.run(['node', os.path.join(HERE, 'openmobs.js'), ROOT, 'close'], check=True, timeout=120, capture_output=True, encoding='utf-8').stdout.strip())
except Exception as e: print('::warning::every monster stays in: %s %s' % (e, (getattr(e, 'stderr', '') or '')[-400:]))

W = os.path.join(ROOT, 'world'); WATERS = sorted(f for f in os.listdir(W) if re.match(r'w[ts]_-?\d+_-?\d+_.*\.webp$', f))
for f in sorted(os.listdir(W)):
    m = re.fullmatch(r'd_((?:[a-z]\w*?_)?-?\d+_-?\d+)\.png', f)
    if not m: continue
    k = m.group(1); fs = ['world/g_%s.webp' % k, 'world/x_%s.webp' % k, 'world/t_%s.webp' % k, 'world/d_%s.png' % k, 'world/o_%s.bin' % k, 'world/h_%s.webp' % k] + ['world/' + w for w in WATERS if w[3:].startswith(k + '_')]
    groups['world/b_%s.pak' % k] = [x for x in fs if os.path.exists(os.path.join(ROOT, x))]
# the ground materials of the old land (a few blocks wear them still): those of its open country lie in one pack, the others are asked for one by one. The game asks when it reads such a block
MAT0 = ('soil', 'grass', 'sand', 'rock', 'water', 'farm', 'swamp', 'litter')
groups['world/m.pak'] = ['world/m_%s.webp' % n for n in MAT0 if os.path.exists(os.path.join(W, 'm_%s.webp' % n))]

# which prop atlas pages (world/p<i>.webp) the map uses: o_K.bin lists the props a block holds, props.json the page each prop is on
P = json.load(open(os.path.join(W, 'props.json'))); WPS = list(P['props'].values())
def pgs(p):
    s = set() if p.get('im') else {p['s'][0]}      # a picture of its own file (world/q_*) is on no page
    if p.get('sh'): s.add(p['sh'][0])
    for n in p.get('an') or []:
        if n in P['props']: s.add(P['props'][n]['s'][0])
    return s
# a region that world.json opens ("add"): its blocks count the names of its own file (region.js), which are on its own pages
REG = {}
WJ = os.path.join(W, 'world.json')
for key, on in (json.load(open(WJ, encoding='utf-8')).get('add') or {} if os.path.exists(WJ) else {}).items():
    if not on: continue
    R = json.load(open(os.path.join(W, key + '.json'), encoding='utf-8')); P['props'].update(R['props']); L = [P['props'].get(n) for n in R['names']]
    for k, b in R['blocks'].items(): REG[(b[2] or {}).get('n') or k] = L
use = collections.defaultdict(set)
for f in sorted(os.listdir(W)):
    m = re.fullmatch(r'o_((?:[a-z]\w*?_)?-?\d+_-?\d+)\.bin', f)
    if not m: continue
    b = open(os.path.join(W, f), 'rb').read(); a = memoryview(b).cast('h') if len(b) % 2 == 0 else []
    L = REG.get(m.group(1), WPS)
    for k in range(0, len(a) - 2, 3):
        if 0 <= a[k] < len(L) and L[a[k]]:
            for pg in pgs(L[a[k]]): use[pg].add(m.group(1))
for pg in re.findall(r'if ?\(H\) ?H\[(\d+)\] ?= ?\d+', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()): use[int(pg)].add('page')   # what the page itself sets down: the braziers of the road (bfbProps)

# a hero's sheets (and the n-variant set), each worn item's too: a movement each, so that in a crowd everybody's standing sheet can come before anybody's walk.
# the attack-motion variants (2st, n2th, w_<it>_2tw ...) stay loose: only the motion of the weapon in hand is ever fetched
CH = json.load(open(os.path.join(ROOT, 'chars/chars.json')))
for d in sorted({v['dir'].rstrip('/') for v in CH.values() if isinstance(v, dict) and v.get('dir')}):   # chars/<id>/, and kn/ (the first knight)
    if not os.path.isdir(os.path.join(ROOT, d)): continue
    hg = collections.defaultdict(list)
    for f in sorted(os.listdir(os.path.join(ROOT, d))):
        m = re.fullmatch(r'(n?)(\d)\.webp', f) or re.fullmatch(r'(w_.+_n?)(\d)\.webp', f)
        if m: hg['%s/%s%s.pak' % (d, m.group(1) or 'b', '' if int(m.group(2)) < 1 else 'x' + m.group(2))].append((int(m.group(2)), '%s/%s' % (d, f)))
        m = re.fullmatch(r'(\d)(th)\.webp', f)   # the druids' spear bodies: a full set of their own
        if m: hg['%s/%s%s.pak' % (d, m.group(2), '' if int(m.group(1)) < 1 else 'x' + m.group(1))].append((int(m.group(1)), '%s/%s' % (d, f)))
    for k, v in sorted(hg.items()):
        groups[k] = [f for _, f in sorted(v)]

man = {'p': {}, 'd': {}, 'l': {}, 'a': {}}; n0 = n1 = 0
# the same bytes under two names (an archer's skill sheet is the shooting sheet; a monster that uses another's): published once
seen = {}
for dp, dn, fn in os.walk(ROOT):
    dn.sort()
    for f in sorted(fn):
        r = rel(os.path.join(dp, f))
        if not re.fullmatch(r'(chars/.*|kn/.*|mobs/.*)\.webp', r): continue
        h = hashlib.sha1(open(os.path.join(dp, f), 'rb').read()).hexdigest()
        if h in seen: man['a'][r] = seen[h]
        else: seen[h] = r
for r in man['a']: os.remove(os.path.join(ROOT, r))
for k in groups: groups[k] = [f for f in groups[k] if f not in man['a']]
for pk, fs in groups.items():
    if not fs: continue
    blob = bytearray(); L = []
    for f in fs:
        b = open(os.path.join(ROOT, f), 'rb').read(); L.append([f, len(b)]); blob += b
    open(os.path.join(ROOT, pk), 'wb').write(blob); man['p'][pk] = [H(bytes(blob)), L]; n0 += len(fs); n1 += 1
    for f in fs: os.remove(os.path.join(ROOT, f))

# every other file: the hash of its folder (names and bytes of what is in it), so a folder nobody touched keeps its address across updates.
# Folders of few, large, often changed files (OWN) give each file its own hash: one new effect picture used to change the address of all 6 MB of them
OWN = ('', 'fx', 'snd', 'snd/bgm', 'town', 'world', 'npcs', 'codex')
SKIP = re.compile(r'npcs/[^/]+/port\.webp|icons/(app\d+|draen).*')   # stored by nobody ahead of time: never asked for, or asked for under another address
idle = {'world/' + f for f in os.listdir(W) if re.fullmatch(r'p\d+\.webp', f) and int(f[1:-5]) not in use}   # map pictures no block shows
dh = collections.defaultdict(hashlib.sha1)
loose = {}   # pre.json: every file outside the packs with its size - what the game stores on the device ahead of time (index.html: KEEP)
def fixed(f, top, base=''):
    """the addresses written out in a script or the page (x.webp?v=347): given the address AV gives the file, so the kept copy is used"""
    p = os.path.join(ROOT, f); s = open(p, encoding='utf-8', newline='').read()
    def one(m):
        r = os.path.normpath(os.path.join(base, m.group(2))).replace(os.sep, '/')   # a style sheet names its pictures from its own folder
        return m.group(0) if not os.path.exists(os.path.join(ROOT, r)) or r in ('pak.json', 'pre.json') else m.group(1) + m.group(2) + '?v=' + top(r)
    s = re.sub(r'(["\'(])([\w./-]+\.(?:webp|png|mp3|js|css))\?v=\d+', one, s)
    open(p, 'w', encoding='utf-8', newline='').write(s)
own = lambda r: H(open(os.path.join(ROOT, r), 'rb').read())
def folder(r):
    h = hashlib.sha1(); d = os.path.join(ROOT, os.path.dirname(r))
    for f in sorted(os.listdir(d)):
        if os.path.isfile(os.path.join(d, f)) and not f.endswith('.pak'): h.update(f.encode()); h.update(open(os.path.join(d, f), 'rb').read())
    return h.hexdigest()[:10]
addr = lambda r: own(r) if os.path.dirname(r) in OWN else folder(r)
fixed('audio.js', addr)
fixed('element.js', addr)
if os.path.exists(os.path.join(ROOT, 'ui/dragon.css')): fixed('ui/dragon.css', addr, 'ui')
for dp, dn, fn in os.walk(ROOT):
    dn.sort()
    for f in sorted(fn):
        p = os.path.join(dp, f); r = rel(p)
        if r in ('index.html', 'pak.json', 'pre.json') or f.endswith('.pak'): continue
        b = open(p, 'rb').read(); h = dh[rel(dp)]; h.update(f.encode()); h.update(b)
        if r in ('sw.js', 'manifest.webmanifest') or f.endswith('.html'): continue
        if (rel(dp) if rel(dp) != '.' else '') in OWN: man['l'][r] = H(b)
        if not SKIP.fullmatch(r) and r not in idle: loose[r] = len(b)
man['d'] = {k if k != '.' else '': v.hexdigest()[:10] for k, v in sorted(dh.items())}
# the page: its written-out addresses, then the main script (the last and by far the largest) into app.js. ver.txt is read from the page before that (below)
_page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read(); _m = re.search(r'AY = 60, V = (\d+)', _page)
fixed('index.html', addr); _page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read()
_a = _page.rfind('<script>'); _b = _page.find('</script>', _a)
if _m and _a > 0 and re.search(r'AY = 60, V = \d+', _page[_a:_b]):
    _js = '\n' * _page.count('\n', 0, _a) + _page[_a + 8:_b]; _h = H(_js.encode())   # the empty lines keep the line numbers of error reports
    open(os.path.join(ROOT, 'app.js'), 'w', encoding='utf-8', newline='').write(_js); man['d']['app.js'] = _h   # among the hashes sw.js keeps
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='').write(_page[:_a] + '<script src="app.js?v=%s"></script>' % _h + _page[_b + 9:])
else: print('::warning::the main script stays in the page')
json.dump(man, open(os.path.join(ROOT, 'pak.json'), 'w'), separators=(',', ':'))
json.dump(loose, open(os.path.join(ROOT, 'pre.json'), 'w'), separators=(',', ':'))
print('packed %d files into %d packs; %d folders hashed; pak.json %d KB' % (n0, n1, len(man['d']), os.path.getsize(os.path.join(ROOT, 'pak.json')) // 1024))
# ver.txt: the build number alone (index.html "AY = 60, V = <n>"), a few bytes: the open game asks for this every few minutes to learn of an update,
# instead of downloading the whole page each time. Written after the walk above, so it is in no list of files to keep on the device
if _m: open(os.path.join(ROOT, 'ver.txt'), 'w').write(_m.group(1))

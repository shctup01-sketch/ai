#!/usr/bin/env python3
"""Add an uploaded weapon model as an item and render its layer sheets for every character of its class.
   python3 tools/autorig/add_weapon.py sword.glb --id sword_basic --name "기사단 장검" --cls knight --kind sword [--default] [--length 0.97]
   python3 tools/autorig/add_weapon.py <glb|fbx|obj|usdz> --id <id> --name <name> --cls knight|archer|mage --kind sword|shield|bow|staff [--no-render]
   python3 tools/autorig/add_weapon.py club.fbx --prop --id club_rough --name "거친 몽둥이" --kind club --hand right --for goblin,bandit,ogre
       --prop: a MONSTER prop, not player equipment: only normalised (same frames) into tools/autorig/props/<id>.glb and listed in
       tools/autorig/props.json (no weapons.json entry, no layer sheets). A monster rig picks it up later by id.

1. Normalises the mesh into the kind's canonical frame (tools/autorig/weapons.js) and size, whatever way it was modelled:
   sword : longest axis = blade; the cross-guard is the widest cross-section; the blade is the long side of the guard; the grip
           centre is the middle of the narrow part between the guard and the pommel -> origin; blade along +Z, guard across X;
           overall length --length (default 0.97 m)
   axe   : like club, grip centre 22 % up the haft, blade edge across X, 0.9 m. The side the edge ends up on is not detected: check a
           render (the edge must lead the swing) and, if it trails, turn the file half a turn about the haft (ax_wood, ax_orc were)
   crossbow: (props) lying flat; the stock is the long axis with the wide limbs at one end (front, aim +Z), limbs across X,
           up +Y (grip and butt hang down); grip = the narrowest stock section 50-85 % from the front (wrist behind the trigger)
           -> origin; hand2 (support hand under the fore-stock, 32 % from the front) stored in props.json; 0.8 m long
   spear : (props) like club (wider end = head, +Z), 2.0 m, grip 45 % from the butt (55 % from the tip), hand2 at 20 % from the butt
   club  : one-handed club/mace (same hand and swing as the sword): the thicker end is the head (+Z), grip centre 11 % from the
           handle end -> origin, 0.8 m
   staff : longest axis -> Y, the thicker end (head) up, 1.6 m, centred like hero2's staff (head at +0.78)
   bow   : longest axis -> Y (1.24 m), centred; the side the limbs bow out to (away from the string) -> +X, grip at x = +0.11
   shield: thinnest axis = out of the face (+Z, towards the boss/most raised side), long axis up with the narrower end (point)
           down, 0.62 m tall, centred
   Textures are shrunk to 512 px (the layers are 192 px sprites).
2. Writes tools/autorig/weapons/<id>.glb and registers it in tools/autorig/weapons.json (--default: the default item of its slot).
3. Renders + packs rpg/chars/<char>/w_<id>_0..5.webp for every character in rpg/chars/chars.json whose cls is --cls and that holds
   this kind (tools/autorig/wsheets.py --items <id> --no-body), and rewrites rpg/chars/weapons.json."""
import argparse, json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..'))
SIZE = {'sword': 0.97, 'club': 0.8, 'axe': 0.9, 'crossbow': 0.8, 'spear': 2.0, 'staff': 1.6, 'bow': 1.24, 'shield': 0.62}


def log(*a): print('[add_weapon]', *a, flush=True)


def load(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=path)
    elif ext == '.obj': bpy.ops.wm.obj_import(filepath=path)
    elif ext in ('.usd', '.usda', '.usdc', '.usdz'): bpy.ops.wm.usd_import(filepath=path)
    else: raise SystemExit('unsupported file ' + path)
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in ms:   # bake the world transform (parents: USD Root/Materials empties, FBX nulls) into the mesh, then drop the parents
        mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(mw); o.matrix_world.identity()
    for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def sections(P, axis, n=120):
    """width of each cross-section along axis: (t centres, width, per-bin point mask function)"""
    t = P @ axis; lo, hi = t.min(), t.max(); edges = np.linspace(lo, hi, n + 1); w = np.zeros(n)
    Q = P - np.outer(t, axis)
    for i in range(n):
        k = (t >= edges[i]) & (t <= edges[i + 1])
        if k.sum() > 2: q = Q[k]; c = q.mean(0); w[i] = 2 * np.percentile(np.linalg.norm(q - c, axis=1), 95)
    return (edges[:-1] + edges[1:]) / 2, w, t


AX = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1)}


EXTRA = {}   # extra hold points found by frame() (crossbow: hand2 = the support hand, canonical frame, m)
GRIP = {'club': 0.11, 'axe': 0.22, 'spear': 0.45}   # spear: right hand 55 % from the tip; hand2 (left) at 20 % from the butt   # grip centre, fraction of the length from the handle end


def frame(Pg, kind, face=None, up=None, grip=None):
    """returns (R rows = new axes in glTF coords, origin, scale) so that p' = R @ (p - origin) * scale"""
    c = Pg.mean(0); U, S, Vt = np.linalg.svd(Pg - c, full_matrices=False); a1, a2, a3 = Vt   # longest .. thinnest
    if kind == 'sword':
        tc, w, t = sections(Pg, a1); g = int(np.argmax(w)); tg = tc[g]
        if t.max() - tg < tg - t.min(): a1 = -a1; tc, w, t = sections(Pg, a1); g = int(np.argmax(w)); tg = tc[g]   # blade = long side
        low = (tc < tg - 0.01 * np.ptp(t)) & (tc > t.min() + 0.02 * np.ptp(t)) & (w > 0)
        nz = np.nonzero(w)[0]; wf = w[nz[np.abs(np.arange(len(w))[:, None] - nz[None]).argmin(1)]]   # empty bins (long faces) <- nearest
        ws = np.array([np.median(wf[max(0, i - 2): i + 3]) for i in range(len(wf))])   # smoothed: wraps, gems, a thin neck under the guard
        wmin = ws[low].min(); gm = low & (ws <= 1.35 * wmin)   # the grip = the longest run of narrow sections below the guard
        runs, cur = [], []
        for i in range(len(w)):
            if gm[i]: cur.append(i)
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
        r = max(runs, key=len); tgc = (tc[r[0]] + tc[r[-1]]) / 2
        hb = np.nonzero((tc > t.min()) & (tc < t.min() + 0.45 * (tg - t.min())) & (w > 0))[0]   # pommel end of the handle
        if len(hb):
            pk = hb[np.argmax(ws[hb])]
            if ws[pk] > 1.15 * np.median(ws[low]): tgc = (tc[pk] + tg) / 2   # a pommel bulge: the grip is between it and the guard
        if grip: tgc = t.min() + grip * np.ptp(t)   # --grip: where the automatic grip search lands on the pommel (daggers)
        gk = np.abs(t - tg) < np.ptp(t) / 120 * 1.5; q = Pg[gk] - np.outer(t[gk], a1); q -= q.mean(0); xa = np.linalg.svd(q, full_matrices=False)[2][0]
        xa -= a1 * (xa @ a1); xa /= np.linalg.norm(xa); ya = np.cross(a1, xa)
        R = np.array([xa, ya, a1])   # origin: centre of the grip section
        o = Pg[np.abs(t - tgc) < np.ptp(t) / 60].mean(0) if (np.abs(t - tgc) < np.ptp(t) / 60).any() else c + a1 * (tgc - c @ a1)
        log('sword: length %.3f, guard width %.3f at %.0f%%, grip centre at %.0f%% (from the pommel end), grip width %.3f' % (np.ptp(t), w[g], 100 * (tg - t.min()) / np.ptp(t), 100 * (tgc - t.min()) / np.ptp(t), wmin))
        return R, o, SIZE['sword'] / np.ptp(t)
    if kind in ('club', 'axe', 'spear'):   # club/mace/axe: the thicker end is the head (+Z), grip near the thin end; axe: blade edge along X
        tc, w, t = sections(Pg, a1); n = len(w); gf = grip or GRIP[kind]
        if w[: n // 4].mean() > w[-n // 4:].mean(): a1 = -a1; tc, w, t = sections(Pg, a1)
        tgc = t.min() + gf * np.ptp(t); k = np.abs(t - tgc) < np.ptp(t) / 40
        o = Pg[k].mean(0) if k.any() else c + a1 * (tgc - c @ a1); xa = a2 - a1 * (a2 @ a1); xa /= np.linalg.norm(xa); ya = np.cross(a1, xa)
        if kind == 'spear': EXTRA['hand2'] = [0.0, 0.0, round(float((0.2 - gf) * SIZE['spear']), 3)]
        log('%s: length %.3f, head width %.3f, grip at %.0f%% from the handle end' % (kind, np.ptp(t), w[-n // 4:].max(), 100 * gf))
        return np.array([xa, ya, a1]), o, SIZE[kind] / np.ptp(t)
    if kind == 'crossbow':   # lying flat: thinnest axis = up; the stock axis has the wide limbs at one end (the front, +Z)
        ext = lambda ax, oth, lo, hi: np.ptp(((Pg - c) @ oth)[((Pg - c) @ ax >= lo) & ((Pg - c) @ ax <= hi)]) if (((Pg - c) @ ax >= lo) & ((Pg - c) @ ax <= hi)).sum() > 3 else 0
        def prof(ax, oth, n=40):
            t = (Pg - c) @ ax; e = np.linspace(t.min(), t.max(), n + 1); return np.array([ext(ax, oth, e[i], e[i + 1]) for i in range(n)]), e
        cand = []
        for ax, oth in ((a1, a2), (a2, a1)):
            pw, e = prof(ax, oth); i = int(np.argmax(pw)); cand.append((min(i, len(pw) - 1 - i), ax, oth))   # the limbs: widest slice at an END
        _, za, xa = min(cand, key=lambda q: q[0]); pw, e = prof(za, xa)
        if pw[: len(pw) // 4].max() > pw[-len(pw) // 4:].max(): za = -za   # wide (limbs) end = front (+Z)
        t = (Pg - c) @ za; L = np.ptp(t); tf = t.max(); u = lambda f: tf - f * L   # f = fraction from the front
        ya = a3; v = (Pg - c) @ ya; rear = (t < u(0.5))
        if (v[rear].max() - np.median(v[rear])) > (np.median(v[rear]) - v[rear].min()): ya = -ya; v = -v   # grip/butt hang DOWN
        hs = []   # vertical height of the stock along 50..85 % from the front: the narrowest = the wrist / trigger grip
        for f in np.arange(0.5, 0.85, 0.01):
            k = (t <= u(f)) & (t > u(f + 0.02)); hs.append((np.ptp(v[k]) if k.sum() > 12 else 9, f))
        h, fg = min(hs); k = (t <= u(fg)) & (t > u(fg + 0.02)); o = Pg[k].mean(0)
        xa = np.cross(ya, za); xa /= np.linalg.norm(xa); ya = np.cross(za, xa); s = SIZE['crossbow'] / L
        k2 = (t <= u(0.26)) & (t > u(0.38)); sup = (Pg[k2].mean(0) - o) if k2.any() else za * (fg - 0.32) * L
        sup = np.array([sup @ xa, sup @ ya - 0.5 * np.ptp(v[k2]) if k2.any() else 0, sup @ za]) * s; EXTRA['hand2'] = [round(float(x), 3) for x in sup]
        log('crossbow: length %.3f, limb span %.3f, grip (stock wrist, height %.3f) at %.0f%% from the front; left hand under the fore-stock at %s' % (L, pw.max(), h, 100 * fg, EXTRA['hand2']))
        return np.array([xa, ya, za]), o, s
    if kind == 'staff':
        tc, w, t = sections(Pg, a1); n = len(w)
        if w[: n // 5].mean() > w[-n // 5:].mean(): a1 = -a1; t = -t
        ya = a1; xa = a2 - ya * (a2 @ ya); xa /= np.linalg.norm(xa); za = np.cross(xa, ya); R = np.array([xa, ya, za]); s = SIZE['staff'] / np.ptp(t)
        o = c + a1 * ((t.min() + t.max()) / 2 - c @ a1) + a1 * (0.02 / s); return R, o, s
    if kind == 'bow':
        t = (Pg - c) @ a1; ya = a1; s = SIZE['bow'] / np.ptp(t); u = (Pg - c) @ a2
        mid = np.abs(t) < 0.08 * np.ptp(t); tips = np.abs(t) > 0.4 * np.ptp(t)
        xa = a2 if u[mid].mean() > u[tips].mean() else -a2   # the grip sits out on the belly side (+X), the tips curve back
        za = np.cross(xa, ya); R = np.array([xa, ya, za]); o = c + xa * ((Pg[mid] - c) @ xa).mean() - xa * (0.11 / s); return R, o, s
    if kind == 'shield':
        za = a3; d = (Pg - c) @ za; r = np.linalg.norm((Pg - c) - np.outer(d, za), axis=1); R0 = np.percentile(r, 99)

        def cluster(sign):   # the points sticking out furthest on one side, near the middle: (how far, elongation, main direction)
            k = (sign * d > np.percentile(sign * d, 97)) & (r < 0.6 * R0)
            if k.sum() < 10: return 0, 1, None
            q = Pg[k] - Pg[k].mean(0); q -= np.outer(q @ za, za); u, sv, vt = np.linalg.svd(q, full_matrices=False)
            return np.percentile(sign * d, 99.5), sv[0] / max(sv[1], 1e-9), vt[0]
        fp, ep, vp = cluster(1); fm, em, vm = cluster(-1)
        # back = the side with the handle: a bar (elongated cluster); the boss in front is round. Else: the boss sticks out further
        back = -1 if ep > 1.8 * em else 1 if em > 1.8 * ep else (-1 if fp > fm else 1)
        if back == 1: za = -za; d = -d; vbar = vp
        else: vbar = vm
        e1 = np.ptp((Pg - c) @ a1); e2 = np.ptp((Pg - c) @ a2); round_ = max(e1, e2) / min(e1, e2) < 1.08
        if round_ and vbar is not None: xa = vbar - za * (vbar @ za); xa /= np.linalg.norm(xa); ya = np.cross(za, xa)   # handle bar horizontal
        else:
            hv, wv = (a1, a2) if e1 >= e2 else (a2, a1)   # height = the longer extent
            t = (Pg - c) @ hv; ya = hv; top = Pg[t > np.percentile(t, 85)]; bot = Pg[t < np.percentile(t, 15)]
            if np.ptp(top @ wv) < np.ptp(bot @ wv): ya = -hv   # the narrow end (point) goes down
            xa = np.cross(ya, za)
        CB = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
        if face:   # told: the front faces this axis of the source file (Blender axes)
            za = CB @ np.array(AX[face], float); d = (Pg - c) @ za; r = np.linalg.norm((Pg - c) - np.outer(d, za), axis=1); R0 = np.percentile(r, 99)
        if up: ya = CB @ np.array(AX[up], float); xa = np.cross(ya, za)
        elif face:
            ya = a1 - za * (a1 @ za); ya /= np.linalg.norm(ya); xa = np.cross(ya, za)
        R = np.array([xa, ya, za]); h = np.ptp((Pg - c) @ ya); s = SIZE['shield'] / h
        rim = r > 0.6 * R0; zb = np.percentile(d[rim], 3)   # back face of the board (handle excluded) sits just in front of the forearm
        mid = lambda ax: (((Pg - c) @ ax).min() + ((Pg - c) @ ax).max()) / 2   # centre of the outline, not of the mass
        o = c + xa * mid(xa) + ya * mid(ya) + za * (zb + 0.03 / s)
        log('shield: %s, back side %s (handle elongation %.1f vs front %.1f), %.2f across before scaling' % ('round' if round_ else 'tall', 'found' if max(ep, em) > 1.8 * min(ep, em) else 'by depth', max(ep, em), min(ep, em), h))
        return R, o, s
    raise SystemExit('unknown kind ' + kind)


def normalise(path, kind, out, length=None, face=None, up=None, grip=None):
    import bpy
    from mathutils import Matrix
    ob = load(path)
    if os.path.splitext(path)[1].lower() in ('.fbx', '.obj'):   # Meshy/Tripo: loose texture maps next to the file
        import autorig; autorig.attach_textures(ob, path)
    V = np.array([v.co[:] for v in ob.data.vertices])
    CB = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # Blender -> glTF axes
    Pg = V @ CB.T; R, o, s = frame(Pg, kind, face, up, grip)
    if length: s *= length / SIZE[kind]; EXTRA.update({k: [round(x * length / SIZE[kind], 3) for x in v] for k, v in EXTRA.items()})
    G = (Pg - o) @ R.T * s; Vb = G @ CB   # back to Blender axes (glTF exporter converts on the way out)
    M = CB.T @ R @ CB * s; T = -(CB.T @ R @ o) * s; A = Matrix(np.c_[M, T].tolist() + [[0, 0, 0, 1]])
    ob.data.transform(A); ob.data.update()
    lo, hi = G.min(0), G.max(0); log('normalised %s: bounds x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f (m, glTF axes)' % (kind, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    for im in bpy.data.images:
        if im.size[0] > 512 or im.size[1] > 512: im.scale(min(512, im.size[0]), min(512, im.size[1]))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_animations=False, export_skins=False, export_image_format='JPEG')
    log('wrote %s (%.0f KB)' % (os.path.relpath(out, REPO), os.path.getsize(out) / 1024))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--id', required=True); ap.add_argument('--name', required=True)
    ap.add_argument('--cls', choices=['knight', 'archer', 'mage']); ap.add_argument('--kind', required=True, choices=['sword', 'club', 'axe', 'crossbow', 'spear', 'shield', 'bow', 'staff'])
    ap.add_argument('--grip', type=float, help='club/axe/sword: grip centre as a fraction of the length from the handle end (club 0.11, axe 0.22; sword: only to override the automatic one)')
    ap.add_argument('--two-hand', action='store_true', help='--prop: can also be held in both hands (big monsters)')
    ap.add_argument('--reverse-grip', action='store_true', help='--prop (dagger/sword): may also be held blade down (assassins): rotate the prop 180 deg about X at the grip')
    ap.add_argument('--length', type=float, help='size in m: sword overall length (0.97), staff length (1.6), bow length (1.24), shield height/diameter (0.62)'); ap.add_argument('--default', action='store_true', help='make it the default item of its slot')
    ap.add_argument('--face', choices=list(AX), help='shield: the axis (in the source file, Blender axes) the front faces, if the automatic test gets it wrong')
    ap.add_argument('--up', choices=list(AX), help='shield: the axis that is the top of the shield')
    ap.add_argument('--note', help='free text kept in weapons.json (e.g. reusable as a monster prop)')
    ap.add_argument('--prop', action='store_true', help='monster prop: tools/autorig/props/<id>.glb + props.json only')
    ap.add_argument('--hand', default='right', choices=['right', 'left', 'both'], help='--prop: the hand that holds it')
    ap.add_argument('--for', dest='users', default='', help='--prop: comma list of monster kinds meant to use it')
    ap.add_argument('--mo', choices=['tw', 'th', 'st'], help='attack motion other than the sword swing: tw two-hand chop (greatsword, great axe, maul), th spear thrust, st dagger stab; then run mosheets.py --items <id> after wsheets.py (default: spear -> th)')
    ap.add_argument('--no-render', action='store_true'); a = ap.parse_args()
    if a.prop:
        out = os.path.join(HERE, 'props', a.id + '.glb'); normalise(os.path.abspath(a.model), a.kind, out, a.length, a.face, a.up, a.grip)
        p = os.path.join(HERE, 'props.json'); reg = json.load(open(p)) if os.path.exists(p) else {}
        reg.setdefault('_readme', 'monster props (not player equipment, no layer sheets). Normalised by add_weapon.py --prop into the same canonical '
                       'frames as tools/autorig/weapons.js (club/sword: grip at the origin, head/blade along +Z). model is served as /repo/...; '
                       'hand = the hand that holds it; for = monster kinds meant to use it. A monster rig mounts it on hand_<r|l> like the sword mount.')
        reg[a.id] = dict({'name': a.name, 'kind': a.kind, 'hand': a.hand, 'model': '/repo/' + os.path.relpath(out, REPO).replace(os.sep, '/')},
                         **({'two_hand': True} if a.two_hand else {}), **({'reverse_grip': True} if a.reverse_grip else {}), **EXTRA, **({'for': [u for u in a.users.split(',') if u]} if a.users else {}), **({'note': a.note} if a.note else {}))
        open(p, 'w').write(json.dumps(reg, ensure_ascii=False, indent=1)); log('registered prop', a.id, 'in tools/autorig/props.json'); return
    if not a.cls: ap.error('--cls is required (or --prop)')
    if a.kind == 'crossbow': ap.error(a.kind + ' is a monster prop kind for now (use --prop)')   # axe/spear: a knight holds and swings it in one hand like the sword (give a spear --length 1.6 --grip 0.36)
    out = os.path.join(HERE, 'weapons', a.id + '.glb'); normalise(os.path.abspath(a.model), a.kind, out, a.length, a.face, a.up, a.grip)
    p = os.path.join(HERE, 'weapons.json'); reg = json.load(open(p))
    if a.default:
        for k, v in reg.items():
            if isinstance(v, dict) and v.get('type') == a.kind: v.pop('default', None)
    reg[a.id] = {'name': a.name, 'type': a.kind, 'cls': a.cls, 'model': '/repo/' + os.path.relpath(out, REPO).replace(os.sep, '/')}
    mo = a.mo or ('th' if a.kind == 'spear' else None)
    if mo: reg[a.id]['mo'] = mo
    if a.default: reg[a.id]['default'] = True
    if a.note: reg[a.id]['note'] = a.note
    open(p, 'w').write(json.dumps(reg, ensure_ascii=False, indent=1)); log('registered', a.id, 'in tools/autorig/weapons.json')
    if a.no_render: return
    sys.path.insert(0, HERE); import wsheets
    cj = json.load(open(os.path.join(REPO, 'rpg/chars/chars.json')))
    chars = [c for c, v in cj.items() if not c.startswith('_') and v.get('cls') == a.cls and (c == 'knight_m' or c in wsheets.models()) and wsheets.MOUNT.get(a.kind, a.kind) in wsheets.types_of(c)]
    log('rendering layer %s for %s' % (a.id, ', '.join(chars) or 'nobody'))
    if chars: subprocess.run([sys.executable, os.path.join(HERE, 'wsheets.py'), *chars, '--items', a.id, '--no-body'], check=True)
    else: subprocess.run([sys.executable, os.path.join(HERE, 'wsheets.py'), '--manifest'], check=True)


if __name__ == '__main__':
    main()

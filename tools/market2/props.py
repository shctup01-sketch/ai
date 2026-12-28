# 시장 물건을 하나하나 다르게 짓는다 (전부 코드로 만든 모형과 무늬, 밖에서 받은 재료 없음). Blender(bpy) 안에서 쓴다.
# 좌표: 게임 x -> X, 게임 z(남쪽 +) -> -Y, 높이 -> Z, 단위 m.
import math, os
import numpy as np
from PIL import Image
import bpy
f32 = np.float32; CENTER = (256.0, 254.0)
# ------------------------------------------------------------------ 무늬 (되풀이되는 512 px 그림, 1.5 m 안팎)
def vn(n, sx, sy, seed, oct=4):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); a = 1
    for o in range(oct):
        gx, gy = max(1, int(sx * 2 ** o)), max(1, int(sy * 2 ** o)); g = r.random((gy, gx)); u = np.arange(n) / n * gx; v = np.arange(n) / n * gy; i, j = u.astype(int), v.astype(int); f, h = u - i, (v - j)[:, None]; f = f * f * (3 - 2 * f); h = h * h * (3 - 2 * h)
        t = lambda jj: g[jj % gy][:, i % gx] * (1 - f) + g[jj % gy][:, (i + 1) % gx] * f
        out += a * (t(j) * (1 - h) + t(j + 1) * h); a *= 0.55
    out -= out.min(); return out / out.max()
def textures(d):
    os.makedirs(d, exist_ok=True); n = 512; y, x = np.mgrid[0:n, 0:n] / n; T = {}
    def put(name, col, hgt, k):
        gy, gx = np.gradient(np.pad(hgt, 1, mode='wrap')); gx, gy = gx[1:-1, 1:-1] * k, gy[1:-1, 1:-1] * k; nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); N = np.stack([-gx * nz, gy * nz, nz], 2) * 0.5 + 0.5
        Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(f'{d}/{name}.png'); Image.fromarray((N * 255).astype(np.uint8)).save(f'{d}/{name}_n.png'); T[name] = 1
    g = vn(n, 2, 26, 1, 4) * 0.6 + vn(n, 3, 90, 2, 2) * 0.4; ck = np.clip((vn(n, 1.5, 34, 3, 3) - 0.74) * 9, 0, 1); b = 0.78 + 0.34 * (g - 0.5) - 0.42 * ck + 0.12 * (vn(n, 3, 3, 4) - 0.5)
    put('wood', b[..., None] * np.array([1.0, 0.94, 0.85]), g - ck * 1.3, 3.2)                                # 낡은 나무 결 (u 방향으로 길다)
    wv = np.sin(x * 2 * np.pi * 96) * np.sin(y * 2 * np.pi * 96); st = vn(n, 3, 3, 5); b = 0.86 + 0.05 * wv + 0.20 * (st - 0.5) - 0.18 * np.clip((vn(n, 5, 5, 6) - 0.66) * 4, 0, 1); put('cloth', b[..., None] * np.array([1, 0.97, 0.9]), wv * 0.3 + st, 1.2)
    a = np.where((np.floor(x * 24) + np.floor(y * 24)) % 2 < 1, np.abs(np.sin(x * 24 * np.pi)), np.abs(np.sin(y * 24 * np.pi))); b = 0.45 + 0.5 * a + 0.12 * (vn(n, 12, 12, 7) - 0.5); put('wicker', b[..., None] * np.array([1.0, 0.90, 0.72]), a, 4)
    wv = np.sin(x * 2 * np.pi * 60) * np.sin(y * 2 * np.pi * 60); b = 0.8 + 0.12 * wv + 0.25 * (vn(n, 6, 6, 8) - 0.5); put('sack', b[..., None] * np.array([1.0, 0.94, 0.84]), wv, 1.6)
    v = vn(n, 8, 8, 9, 5); put('plain', (0.82 + 0.3 * (v - 0.5))[..., None] * np.ones(3), v, 1.5)
    v = vn(n, 6, 6, 10, 6); put('stone', (0.78 + 0.4 * (v - 0.5))[..., None] * np.array([1, 0.98, 0.93]), v, 5)
    return d
_TEX = None; MATS = {}
def material(tex, rough=0.85, metal=0.0, two=False, alpha=1.0):
    k = f'{tex}_{int(rough * 100)}_{int(metal * 100)}{"_2" if two else ""}'
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; bs = N['Principled BSDF']; bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{_TEX}/{tex}.png', check_existing=True); vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1; L.new(t.outputs['Color'], mx.inputs['A']); L.new(vc.outputs['Color'], mx.inputs['B']); L.new(mx.outputs['Result'], bs.inputs['Base Color'])
    tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(f'{_TEX}/{tex}_n.png', check_existing=True); tn.image.colorspace_settings.name = 'Non-Color'; nm = N.new('ShaderNodeNormalMap'); L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bs.inputs['Normal'])
    m.use_backface_culling = not two; MATS[k] = m; return m
def lin(c): c = np.array(c, float) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])
class B:                                                 # 물건 하나를 모으는 그릇
    def __init__(s, name, seed): s.name = name; s.r = np.random.default_rng(seed); s.V = []; s.F = []; s.U = []; s.C = []; s.M = []; s.S = []; s.n = 0; s.mats = []; s.X = [np.eye(3)]; s.O = [np.zeros(3)]
    def push(s, o=(0, 0, 0), R=np.eye(3)): s.O.append(s.O[-1] + s.X[-1] @ np.array(o, float)); s.X.append(s.X[-1] @ R)
    def pop(s): s.O.pop(); s.X.pop()
    def add(s, V, F, U, C, mat, smooth):
        V = np.asarray(V, float) @ s.X[-1].T + s.O[-1]
        if mat not in s.mats: s.mats.append(mat)
        k = s.mats.index(mat); s.V.append(V); s.C.append(np.broadcast_to(C, (len(V), 3)) if np.ndim(C) == 1 else C)
        for f, u in zip(F, U): s.F.append([i + s.n for i in f]); s.U.append(u); s.M.append(k); s.S.append(smooth)
        s.n += len(V)
    def tone(s, c, v=0.10): return lin(c) * (1 + s.r.normal(0, v)) * (1 + s.r.normal(0, v * 0.25, 3))
    def box(s, c, d, col, R=np.eye(3), mat=('wood', 0.85), b=0.012, v=0.10):       # 모서리를 다듬은 나무토막
        h = np.array(d, float) / 2; b = min(b, h.min() * 0.6); V = []; ax_of = []
        idx = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for a in range(3): p = np.array([sx, sy, sz]) * (h - b); p[a] = [sx, sy, sz][a] * h[a]; idx[sx, sy, sz, a] = len(V); V.append(p); ax_of.append(a)
        F = []
        def out(f): 
            P = [V[i] for i in f]; n = np.cross(P[1] - P[0], P[2] - P[0]); return f if n @ np.mean(P, 0) > 0 else f[::-1]
        for a in range(3):
            o = [q for q in range(3) if q != a]
            for sg in (-1, 1):
                f = []
                for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[a] = sg; k[o[0]] = p; k[o[1]] = q; f.append(idx[k[0], k[1], k[2], a])
                F.append(out(f))
            for p in (-1, 1):
                for q in (-1, 1):
                    e = []
                    for t, ax in ((-1, o[0]), (1, o[0]), (1, o[1]), (-1, o[1])): k = [0, 0, 0]; k[a] = t; k[o[0]] = p; k[o[1]] = q; e.append(idx[k[0], k[1], k[2], ax])
                    F.append(out(e))
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1): F.append(out([idx[sx, sy, sz, a] for a in range(3)]))
        V = np.array(V); lg = int(np.argmax(d)); o2 = s.r.random(2) * 3; U = []
        for f in F:
            P = V[f]; n = np.abs(np.cross(P[1] - P[0], P[2] - P[0])); nx = int(np.argmax(n)); A = [q for q in range(3) if q != nx]
            if lg in A: A = [lg] + [q for q in A if q != lg]
            U.append([(P[i][A[0]] / 1.3 + o2[0], P[i][A[1]] / 1.3 + o2[1]) for i in range(len(f))])
        s.add(V @ R.T + np.array(c, float), F, U, s.tone(col, v), mat, False)
    def beam(s, a, b, w, col, mat=('wood', 0.85), v=0.08, roll=0.0):                # a에서 b까지 각재
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); x = d / L; u = np.array([0, 0, 1.0]) if abs(x[2]) < 0.9 else np.array([0, 1.0, 0]); y = np.cross(u, x); y /= np.linalg.norm(y); z = np.cross(x, y); w = (w, w) if np.isscalar(w) else w
        s.box((a + b) / 2, (L, w[0], w[1]), col, np.stack([x, y, z], 1) @ rotx(roll), mat, v=v)
    def lathe(s, c, prof, col, seg=14, mat=('wood', 0.85), R=np.eye(3), smooth=True, uv=(1.0, 1.0), stave=0, close=True, jit=0.0):   # 돌림 모양: prof = [(반지름, 높이[, 빛깔])]
        P = [(p[0], p[1]) for p in prof]; V = []; C = []; n = len(P); base = s.tone(col, 0.07); sv = 1 + s.r.normal(0, stave, seg) if stave else np.ones(seg); jr = 1 + s.r.normal(0, jit, seg)
        for i, (r, z) in enumerate(P):
            cc = lin(prof[i][2]) if len(prof[i]) > 2 else base
            for k in range(seg): a = 2 * math.pi * k / seg; V.append((r * jr[k] * math.cos(a), r * jr[k] * math.sin(a), z)); C.append(cc * sv[k])
        F, U = [], []; o = s.r.random(2)
        for i in range(n - 1):
            for k in range(seg): q = (k + 1) % seg; F.append([i * seg + k, i * seg + q, (i + 1) * seg + q, (i + 1) * seg + k]); U.append([(P[i][1] * uv[0] + o[0], k / seg * uv[1] + o[1]), (P[i][1] * uv[0] + o[0], (k + 1) / seg * uv[1] + o[1]), (P[i + 1][1] * uv[0] + o[0], (k + 1) / seg * uv[1] + o[1]), (P[i + 1][1] * uv[0] + o[0], k / seg * uv[1] + o[1])])
        V = np.array(V)
        if close:
            for i, rev in ((0, True), (n - 1, False)):
                if P[i][0] > 0.004: f = [i * seg + k for k in range(seg)]; f = f[::-1] if rev else f; F.append(f); U.append([(V[j][0] / 1.3 + o[0], V[j][1] / 1.3 + o[1]) for j in f])
        s.add(V @ R.T + np.array(c, float), F, U, np.array(C), mat, smooth)
    def ball(s, c, r, col, sq=1.0, seg=9, mat=('plain', 0.6), v=0.12, R=np.eye(3)):
        p = [(max(0.001, r * math.sin(t)), -r * sq * math.cos(t)) for t in np.linspace(0, math.pi, max(5, seg * 2 // 3))]; k = 1 + s.r.normal(0, v); s.lathe(c, p, tuple(np.clip(np.array(col) * k, 0, 255)), seg, mat, R, close=False)
    def tube(s, pts, r, col, seg=6, mat=('sack', 0.9)):
        P = np.array(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; V, F, U = [], [], []
        for i in range(len(P)):
            u = np.array([0, 0, 1.0]) if abs(T[i][2]) < 0.9 else np.array([1.0, 0, 0]); a = np.cross(T[i], u); a /= np.linalg.norm(a); b = np.cross(T[i], a)
            for k in range(seg): t = 2 * math.pi * k / seg; V.append(P[i] + r * (a * math.cos(t) + b * math.sin(t)))
        for i in range(len(P) - 1):
            for k in range(seg): q = (k + 1) % seg; F.append([i * seg + k, (i + 1) * seg + k, (i + 1) * seg + q, i * seg + q]); U.append([(i * 0.1, k / seg * 0.2), (i * 0.1 + 0.1, k / seg * 0.2), (i * 0.1 + 0.1, (k + 1) / seg * 0.2), (i * 0.1, (k + 1) / seg * 0.2)])
        s.add(V, F, U, s.tone(col, 0.06), mat, True)
    def sheet(s, fn, nu, nv, colf, mat=('cloth', 0.92, 0.0, True), uv=1.4):         # 천: fn(u,v)->xyz, colf(u,v)->빛깔
        u = np.linspace(0, 1, nu + 1); v = np.linspace(0, 1, nv + 1); V = np.array([[fn(a, b) for a in u] for b in v]).reshape(-1, 3); C = np.array([[lin(colf(a, b)) for a in u] for b in v]).reshape(-1, 3)
        du = np.linalg.norm(np.diff(V.reshape(nv + 1, nu + 1, 3)[nv // 2], axis=0), axis=1).sum(); dv = np.linalg.norm(np.diff(V.reshape(nv + 1, nu + 1, 3)[:, nu // 2], axis=0), axis=1).sum(); F, U = [], []
        for j in range(nv):
            for i in range(nu): F.append([j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]); U.append([(u[a] * du / uv, v[b] * dv / uv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
        s.add(V, F, U, C, mat, True)
    def build(s, x, z, rot=0.0, grime=0.35):                                        # 게임 자리 (x, z)에 세운다
        OX, OZ = CENTER
        V = np.concatenate(s.V); C = np.concatenate(s.C); hz = V[:, 2]; k = 1 - grime * np.exp(-np.maximum(hz, 0) / 0.22); C = np.clip(C * k[:, None], 0, 1)      # 땅 가까이는 때가 탄다
        V = V @ rotz(rot).T; me = bpy.data.meshes.new(s.name); me.from_pydata(V.tolist(), [], s.F); me.update()
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array([c for u in s.U for c in u], f32).ravel()); at = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1))], 1).astype(f32).ravel()); me.color_attributes.active_color = at
        for m in s.mats: me.materials.append(material(*m))
        me.polygons.foreach_set('material_index', np.array(s.M, np.int32)); me.polygons.foreach_set('use_smooth', np.array(s.S, bool)); ob = bpy.data.objects.new(s.name, me); ob.location = (x - OX, -(z - OZ), 0); bpy.context.scene.collection.objects.link(ob); ob['gx'] = x; ob['gz'] = z; return ob
# ------------------------------------------------------------------ 빛깔
OAK, DARK, GREY, PINE = (134, 106, 76), (92, 72, 54), (126, 115, 100), (158, 130, 94); IRON = ('plain', 0.5, 0.8); FE = (70, 68, 66); ROPE = (168, 140, 92)
# ------------------------------------------------------------------ 작은 물건
def staves(b, c, prof, col, R, n=15):                     # 통널: 널마다 빛깔이 다르고 사이가 패였다
    V, F, U, K = [], [], [], []; m = len(prof); base = lin(col); o = b.r.random(2)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; g = 0.10 * (a1 - a0); tn = base * (1 + b.r.normal(0, 0.16)) * (1 + b.r.normal(0, 0.02, 3)); rr = 1 + b.r.normal(0, 0.006); dh = b.r.normal(0, 0.006); s0 = len(V)
        for i, (r, z) in enumerate(prof):
            zz = z + (dh if i == m - 1 else 0)
            for a, q, t in ((a0, 0.975, 0.35), (a0 + g, 1.0, 1), ((a0 + a1) / 2, 1.008, 1.06), (a1 - g, 1.0, 1), (a1, 0.975, 0.35)): V.append((r * rr * q * math.cos(a), r * rr * q * math.sin(a), zz)); K.append(tn * t)
        for i in range(m - 1):
            for j in range(4): F.append([s0 + i * 5 + j, s0 + i * 5 + j + 1, s0 + (i + 1) * 5 + j + 1, s0 + (i + 1) * 5 + j]); U.append([(prof[i][1] * .8 + o[0], (k + j / 4) * .1 + o[1]), (prof[i][1] * .8 + o[0], (k + (j + 1) / 4) * .1 + o[1]), (prof[i + 1][1] * .8 + o[0], (k + (j + 1) / 4) * .1 + o[1]), (prof[i + 1][1] * .8 + o[0], (k + j / 4) * .1 + o[1])])
        t = s0 + (m - 1) * 5; q = len(V); [(V.append((V[t + j][0] * 0.88, V[t + j][1] * 0.88, V[t + j][2])), K.append(tn * 0.8)) for j in range(5)]
        for j in range(4): F.append([t + j, t + j + 1, q + j + 1, q + j]); U.append([(0, 0), (.02, 0), (.02, .02), (0, .02)])
    b.add(np.array(V) @ R.T + np.array(c, float), F, U, np.array(K), ('wood', 0.8), False)
def barrel(b, c, h=0.95, r=0.32, col=OAK, open_=None, lean=None):
    R = lean if lean is not None else np.eye(3); t = np.linspace(0, 1, 9); p = [(r * (0.80 + 0.20 * math.sin(math.pi * q)), h * q) for q in t]; staves(b, c, p, col, R); b.lathe(c, [(r * 0.735, h - 0.055), (r * 0.70, h - 0.05), (0.004, h - 0.048)], tuple(v * 0.8 for v in col), 18, ('wood', 0.85), R, close=False, smooth=False, uv=(0.8, 1.0), stave=0.05)
    for q in (0.07, 0.26, 0.74, 0.93): rr = r * (0.80 + 0.20 * math.sin(math.pi * q)) + 0.006; b.lathe(c, [(rr, h * q - 0.022), (rr + 0.006, h * q - 0.02), (rr + 0.006, h * q + 0.02), (rr, h * q + 0.022)], FE, 16, IRON, R, close=False)
    if open_: heap(b, np.array(c) + R @ np.array([0, 0, h - 0.07]), r * 0.70, open_)
def heap(b, c, r, kind, n=None):                         # 바구니·통에 수북이 담긴 것
    K = {'apple': ((176, 44, 34), 0.05, 1), 'greenapple': ((132, 150, 54), 0.05, 1), 'orange': ((206, 122, 38), 0.052, 1), 'cabbage': ((122, 146, 82), 0.12, 0.85), 'potato': ((150, 116, 74), 0.055, 0.75), 'onion': ((178, 124, 72), 0.05, 0.9), 'turnip': ((196, 170, 168), 0.06, 0.9), 'bread': ((178, 118, 60), 0.10, 0.6), 'egg': ((222, 206, 180), 0.032, 1.2), 'plum': ((84, 48, 84), 0.04, 1), 'grain': ((196, 160, 92), 0.0, 1), 'flour': ((222, 212, 192), 0.0, 1), 'spice': ((178, 88, 34), 0.0, 1), 'charcoal': ((44, 42, 42), 0.05, 0.8)}
    col, s, sq = K[kind]; c = np.array(c, float)
    if s == 0: b.lathe(c, [(r, 0), (r * 0.7, r * 0.20), (r * 0.35, r * 0.36), (0.002, r * 0.42)], col, 12, ('sack', 0.95), close=False, jit=0.05); return
    for lay in range(3):
        R = r * (1 - 0.32 * lay) - s * 0.5
        for i in range(max(1, int((R / s) ** 2 * 0.85))):
            a = b.r.random() * 6.28; q = R * math.sqrt(b.r.random()); b.ball(c + [q * math.cos(a), q * math.sin(a), s * (0.45 + lay * 1.05) + (1 - q / r) * s * 0.8], s * b.r.uniform(0.85, 1.15), col, sq, 7 if s < 0.08 else 9)
def basket(b, c, r=0.26, h=0.24, fill='apple', handle=False):
    b.lathe(c, [(r * 0.78, 0), (r * 0.92, h * 0.5), (r, h), (r * 1.06, h + 0.015), (r * 1.0, h + 0.03), (r * 0.92, h), (r * 0.86, h * 0.7)], (158, 130, 92), 14, ('wicker', 0.9), uv=(2.2, 4))
    if handle: b.tube([np.array(c) + [r * math.cos(t), 0, h + r * 1.1 * math.sin(t)] for t in np.linspace(0, math.pi, 10)], 0.014, (150, 114, 66), 5, ('wicker', 0.9))
    heap(b, np.array(c) + [0, 0, h * 0.72], r * 0.88, fill)
def crate(b, c, d=(0.7, 0.5, 0.42), col=PINE, rot=0.0, fill=None, lid=True):
    b.push(c, rotz(rot)); x, y, z = d; n = 3 if z > 0.3 else 2; hh = z / n
    for k in range(n):
        for s in (-1, 1): b.box((0, s * (y / 2 - 0.012), hh * (k + 0.5)), (x, 0.022, hh - 0.012), col); b.box((s * (x / 2 - 0.012), 0, hh * (k + 0.5)), (0.022, y - 0.05, hh - 0.012), col)
    for s in (-1, 1):
        for t in (-1, 1): b.box((s * (x / 2 - 0.05), t * (y / 2 + 0.008), z / 2), (0.07, 0.022, z), col, v=0.16)
    if fill: 
        b.box((0, 0, z * 0.45), (x - 0.05, y - 0.05, 0.02), DARK); m = 2 if x / y > 1.25 else 1
        for i in range(m): heap(b, (x / 2 * (i - (m - 1) / 2) * 0.95, 0, z * 0.62), min(x / m, y) * 0.5, fill)
    elif lid:
        m = max(3, int(y / 0.13))
        for k in range(m): b.box((0, y * ((k + 0.5) / m - 0.5), z + 0.012), (x + 0.02, y / m - 0.008, 0.024), col)
    b.pop()
def cloth_sack(b, c, r, h, col, R):
    ph = b.r.random(4) * 6.28; k = int(b.r.integers(6, 9)); prof = [(0.05, 0.0), (0.74, 0.0), (0.98, 0.10), (1.10, 0.28), (1.06, 0.48), (0.90, 0.66), (0.62, 0.80), (0.34, 0.90), (0.24, 0.945), (0.36, 1.00), (0.52, 1.07)]; n = 22; V, F, U, K = [], [], [], []; base = b.tone(col, 0.10)
    for i, (q, t) in enumerate(prof):
        f = 0.02 + 0.20 * max(0, t - 0.45)
        for j in range(n): a = 2 * math.pi * j / n; w = 1 + f * math.sin(k * a + ph[0]) + 0.05 * math.sin(2 * a + ph[1]) + 0.03 * math.sin(3 * a + 5 * t + ph[2]); V.append((r * q * w * math.cos(a), r * q * w * math.sin(a), h * t + 0.015 * math.sin(2 * a + ph[3]) * t)); K.append(base * (0.80 + 0.26 * (0.5 + 0.5 * math.sin(k * a + ph[0])) if t > 0.5 else 1.0))
    for i in range(len(prof) - 1):
        for j in range(n): q = (j + 1) % n; F.append([i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j]); U.append([(j / n * 2.5, i * .12), ((j + 1) / n * 2.5, i * .12), ((j + 1) / n * 2.5, (i + 1) * .12), (j / n * 2.5, (i + 1) * .12)])
    b.add(np.array(V) @ R.T + np.array(c, float), F, U, np.array(K), ('sack', 0.95, 0.0, True), True); b.lathe(c, [(r * 0.27, h * 0.925), (r * 0.30, h * 0.94), (r * 0.27, h * 0.965)], ROPE, 10, ('sack', 0.9), R, close=False)
def sack(b, c, r=0.24, h=0.5, col=(176, 148, 106), lie=False, open_=None):
    a = b.r.random() * 6.28; R = rotz(a) @ (rotx(1.45) if lie else rotx(b.r.normal(0, 0.10))); c = np.array(c, float) + ([0, 0, r * 0.8] if lie else [0, 0, 0])
    if open_: b.lathe(c, [(r * 0.8, 0), (r * 1.05, h * 0.25), (r, h * 0.6), (r * 0.94, h * 0.8), (r * 1.10, h * 0.84), (r * 1.08, h * 0.74), (r * 0.9, h * 0.72)], col, 12, ('sack', 0.95), np.eye(3), uv=(1.3, 2.5), jit=0.05); heap(b, c + [0, 0, h * 0.72], r * 0.9, open_)
    else: cloth_sack(b, c, r, h, col, R)
def pot(b, c, h=0.4, r=0.16, col=(168, 96, 62)): b.lathe(c, [(r * 0.55, 0), (r * 0.9, h * 0.25), (r, h * 0.5), (r * 0.8, h * 0.76), (r * 0.42, h * 0.9), (r * 0.55, h), (r * 0.45, h), (r * 0.36, h * 0.88)], col, 14, ('plain', 0.55), uv=(2, 2))
def roll(b, c, L, r, col, a=0.0): b.lathe(c, [(r * 0.25, -L / 2 - 0.02), (r * 0.98, -L / 2), (r, -L / 4), (r * 0.99, L / 4), (r * 0.98, L / 2), (r * 0.25, L / 2 + 0.02)], col, 10, ('cloth', 0.9), rotz(a) @ roty(math.pi / 2), uv=(1, 1))
def fish(b, c, a, L=0.34): 
    R = rotz(a) @ roty(math.pi / 2); p = [(0.004, -0.5), (0.05, -0.42), (0.11, -0.2), (0.12, 0), (0.075, 0.25), (0.022, 0.38), (0.07, 0.5), (0.004, 0.46)]; b.lathe(c, [(r * L, z * L, (150, 160, 166) if i % 2 else (112, 124, 134)) for i, (r, z) in enumerate(p)], (140, 150, 158), 8, ('plain', 0.28), R @ np.diag([0.5, 1, 1]), close=False)
def wheel(b, c, r, R, w=0.07, sp=10, col=DARK):          # R: 바퀴 축이 z인 원반을 돌리는 행렬
    b.push(c, R); b.lathe((0, 0, 0), [(r * 0.86, -w / 2), (r * 0.985, -w / 2), (r * 0.985, w / 2), (r * 0.86, w / 2), (r * 0.86, -w / 2)], col, 26, ('wood', 0.85), smooth=False, close=False, stave=0.06); b.lathe((0, 0, 0), [(r * 0.985, -w / 2 - 0.004), (r * 1.01, -w / 2 - 0.002), (r * 1.01, w / 2 + 0.002), (r * 0.985, w / 2 + 0.004)], FE, 26, IRON, smooth=False, close=False)
    b.lathe((0, 0, 0), [(0.07, -w), (0.095, -w * 0.5), (0.095, w * 0.5), (0.07, w)], col, 12, ('wood', 0.85))
    for k in range(sp): a = 2 * math.pi * k / sp; b.beam((0.08 * math.cos(a), 0.08 * math.sin(a), 0), (r * 0.88 * math.cos(a), r * 0.88 * math.sin(a), 0), (0.042, 0.035), col)
    b.pop()
def lantern(b, c, s=1.0):
    c = np.array(c, float); b.lathe(c, [(0.075 * s, -0.30 * s), (0.085 * s, -0.27 * s), (0.085 * s, -0.25 * s)], FE, 8, IRON); b.lathe(c, [(0.066 * s, -0.25 * s), (0.066 * s, -0.08 * s)], (236, 190, 104), 8, ('plain', 0.3), close=False); b.lathe(c, [(0.10 * s, -0.08 * s), (0.05 * s, -0.02 * s), (0.012 * s, 0.03 * s)], FE, 8, IRON)
    for k in range(4): a = k * math.pi / 2 + 0.4; b.beam(c + [0.074 * s * math.cos(a), 0.074 * s * math.sin(a), -0.26 * s], c + [0.074 * s * math.cos(a), 0.074 * s * math.sin(a), -0.07 * s], 0.012 * s, FE, IRON)
def planks(b, n=4, L=1.7, w=0.2):                          # 진창 위에 걸쳐 놓은 널빤지 (밟고 지나간다)
    for k in range(n): b.box((b.r.normal(0, 0.10), (k - n / 2 + 0.5) * (w + 0.03), 0.045 + b.r.normal(0, 0.008)), (L * b.r.uniform(0.85, 1.08), w, 0.035), GREY, rotz(b.r.normal(0, 0.05)) @ roty(b.r.normal(0, 0.012)), v=0.16)
def rug(b, L, D, col, col2):                             # 바닥에 깐 낡은 깔개
    ph = b.r.random(3) * 6; b.sheet(lambda u, v: np.array([(u - 0.5) * L + 0.03 * math.sin(9 * v + ph[0]), (v - 0.5) * D + 0.025 * math.sin(8 * u + ph[1]), 0.055 + 0.018 * math.sin(13 * u + ph[2]) * math.sin(9 * v)]), 36, 22, lambda u, v: np.array(col2 if (min(u, 1 - u) * L < 0.14) or (min(v, 1 - v) * D < 0.11) or abs(((u * 6) % 1) - 0.5) + abs(((v * 3) % 1) - 0.5) < 0.22 else col) * (1 - 0.18 * math.exp(-((u - 0.5) ** 2 + (v - 0.5) ** 2) / 0.05)))
def pennants(b, p0, p1, sag, seed):                       # 등대 사이에 걸친 색 바랜 깃발 줄
    p0, p1 = np.array(p0, float), np.array(p1, float); n = int(np.linalg.norm(p1 - p0) / 0.74); P = lambda t: p0 + (p1 - p0) * t - np.array([0, 0, sag * 4 * t * (1 - t)]); b.tube([P(t) for t in np.linspace(0, 1, 30)], 0.012, ROPE, 4); d = (p1 - p0) / np.linalg.norm(p1 - p0); C5 = [(142, 60, 50), (186, 164, 118), (76, 96, 112), (172, 128, 62), (98, 108, 74)]
    for k in range(n):
        t = (k + 0.5) / n; q = P(t); a = 0.30 * math.sin(k * 1.7 + seed) + 0.25; o = np.array([-d[1], d[0], 0]) * a; c = lin(C5[int(b.r.integers(5))]) * b.r.uniform(0.75, 1.1); w = 0.25; h = b.r.uniform(0.44, 0.60); b.add([q - d * w, q + d * w, q + [0, 0, -h] + o * h], [[0, 1, 2]], [[(0, 0), (.3, 0), (.15, .4)]], np.stack([c, c, c * 0.8]), ('cloth', 0.92, 0.0, True), False)
# ------------------------------------------------------------------ 큰 물건
def canopy(b, L, D, zb, zf, col, col2, kind, wear=0.5):   # 처진 차양: 뒤가 높고 앞이 낮다. 기둥 사이에서 늘어지고 바람 자국이 있다
    r = b.r; ph = r.random(8) * 6.28; ns = int(r.integers(9, 14)); tears = r.random((3, 2)); stains = r.random((7, 3))
    def P(u, v):
        x = (u - 0.5) * L; y = (0.5 - v) * D; z = zb + (zf - zb) * v; edge = 4 * u * (1 - u); sag = 0.16 * math.sin(math.pi * v) * (0.55 + 0.45 * edge) + 0.055 * (1 - abs(math.cos(2 * math.pi * u))) * (0.4 + v)
        return np.array([x + 0.03 * math.sin(9 * v + ph[0]), y - 0.05 * math.sin(math.pi * u) * v, z - sag + 0.022 * math.sin(11 * u + 4 * v + ph[1]) + 0.014 * math.sin(23 * u - 9 * v + ph[2])])
    def Cc(u, v):
        c = np.array(col if (kind != 'stripe' or int(u * ns) % 2 == 0) else col2, float)
        if kind == 'patch':
            for i, (a, d) in enumerate(tears): 
                if abs(u - 0.15 - a * 0.7) < 0.055 and abs(v - 0.15 - d * 0.6) < 0.11: c = np.array(col2, float) * (0.9 + 0.1 * i)
        k = 1.0 - 0.10 * wear * (math.sin(7 * u + ph[3]) * math.sin(5 * v + ph[4]) + 1) - 0.20 * wear * max(0, v - 0.72) / 0.28
        for a, d, q in stains: k -= 0.16 * wear * math.exp(-(((u - a) / (0.05 + 0.08 * q)) ** 2 + ((v - d) / (0.09 + 0.14 * q)) ** 2))
        return np.clip(c * k + 6 * (1 - k), 0, 255)
    b.sheet(P, 54, 24, Cc)
    def side(e0, e1, n, drop):                           # 늘어뜨린 가장자리 (물결 모양 끝)
        def Q(u, v):
            q = e0 + (np.array(e1, float) - e0) * u; p = P(*q); w = 0.5 + 0.5 * abs(math.sin(math.pi * u * n)); o = 0.03 * v * math.sin(17 * u + ph[5]); return p + np.array([o if e0[0] == e1[0] else 0, -o if e0[0] != e1[0] else 0, -drop * v * (0.62 + 0.38 * w)])
        b.sheet(Q, n * 5, 3, lambda u, v: Cc(*(np.array(e0, float) + (np.array(e1, float) - e0) * u)) * (0.94 - 0.10 * v))
    side(np.array([0.0, 1.0]), (1, 1), int(L / 0.36), 0.26); side(np.array([0.0, 0.0]), (0, 1), int(D / 0.36), 0.18); side(np.array([1.0, 0.0]), (1, 1), int(D / 0.36), 0.18)
def stall(name, seed, col, col2, kind, goods, wood=OAK, L=4.3, D=2.3, zb=3.05, zf=2.42):
    b = B(name, seed); r = b.r; hx, hy = L / 2 - 0.16, D / 2 - 0.18
    for sx in (-1, 1):
        for sy, z in ((1, zb), (-1, zf)): t = r.normal(0, 0.035, 2); b.beam((sx * hx + t[0], sy * hy + t[1], 0), (sx * hx, sy * hy, z - 0.02), 0.115, wood)
        b.beam((sx * hx, hy, zb - 0.24), (sx * hx, -hy - 0.05, zf - 0.22), 0.08, wood); b.beam((sx * hx, -hy, 1.55), (sx * (hx - 0.5), -hy, zf - 0.12), 0.06, wood); b.beam((sx * hx, hy, 0.3), (sx * hx, -hy, 0.42), 0.07, wood)
    for y, z in ((hy, zb - 0.08), (-hy, zf - 0.16)): b.beam((-L / 2 + 0.04, y, z), (L / 2 - 0.04, y, z + r.normal(0, 0.03)), 0.09, wood)
    b.push((0, 0, 0.04)); canopy(b, L + 0.35, D + 0.45, zb + 0.16, zf + 0.06, col, col2, kind, r.uniform(0.6, 1.1)); b.pop()
    # 앞 매대: 비스듬한 판 위에 상자와 바구니, 앞은 널빤지 (폭이 제각각)
    y0 = -hy + 0.02; x = -hx + 0.06
    while x < hx - 0.08: w = min(r.uniform(0.14, 0.27), hx - 0.06 - x); b.box((x + w / 2, y0, 0.43 + r.normal(0, 0.008)), (0.03, 0.03, 0.0) if False else (w - 0.012, 0.035, 0.80 + r.normal(0, 0.015)), wood, v=0.17); x += w
    b.box((0, y0 - 0.02, 0.80), (L - 0.36, 0.07, 0.07), wood); b.box((0, y0 - 0.02, 0.12), (L - 0.36, 0.05, 0.09), wood)
    for k in range(5): b.box((0, y0 + 0.10 + k * 0.19, 0.86 + k * 0.012), (L - 0.34, 0.18, 0.035), wood, v=0.14)
    cl = [(136, 58, 44), (66, 84, 104), (170, 150, 112), (92, 98, 62)][seed % 4]                                    # 매대에 늘어뜨린 천
    cx = r.uniform(-0.8, 0.8); cw = r.uniform(1.0, 1.7); b.sheet(lambda u, v: np.array([cx + (u - 0.5) * cw, y0 - 0.05 + (0.55 * (0.35 - v) / 0.35 if v < 0.35 else -0.012 * math.sin(u * 19)), 0.92 if v < 0.35 else 0.92 - (v - 0.35) * 0.80]), 24, 10, lambda u, v: np.array(cl) * (1 - 0.12 * (math.sin(u * 19) > 0.3)))
    slots = np.linspace(-hx + 0.38, hx - 0.38, len(goods)); 
    for k, (x, g) in enumerate(zip(slots, goods)):
        x += r.normal(0, 0.04); y = y0 + 0.36 + r.normal(0, 0.04); z = 0.93
        if g in ('fish',): 
            crate(b, (x, y, z - 0.02), (0.74, 0.56, 0.12), PINE, r.normal(0, 0.05), lid=False)
            for i in range(7): fish(b, (x - 0.25 + 0.085 * i, y + r.normal(0, 0.03), z + 0.10), math.pi / 2 + r.normal(0, 0.12))
        elif g == 'cloth':
            for i in range(9): roll(b, (x + r.normal(0, 0.02), y - 0.16 + (i % 4) * 0.13 + (i // 4) * 0.06, z + 0.06 + (i // 4) * 0.11), r.uniform(0.6, 0.72), 0.062, [(150, 48, 44), (52, 78, 122), (196, 160, 80), (84, 112, 74), (120, 72, 112), (208, 196, 172)][r.integers(6)], r.normal(0, 0.04))
        elif g == 'pots':
            for i in range(5): pot(b, (x - 0.28 + 0.27 * (i % 3), y - 0.12 + 0.3 * (i // 3), z), r.uniform(0.2, 0.42), r.uniform(0.09, 0.15), [(172, 98, 62), (150, 82, 56), (188, 150, 106), (92, 110, 104)][r.integers(4)])
        elif g == 'bread':
            for i in range(9): b.ball((x - 0.24 + 0.24 * (i % 3) + r.normal(0, .02), y - 0.16 + 0.17 * (i // 3), z + 0.06), r.uniform(0.10, 0.125), (186, 124, 64), 0.6, 9, ('plain', 0.8), R=rotz(r.random()))
        elif g == 'cheese':
            for i in range(5): b.lathe((x - 0.2 + 0.21 * (i % 3), y - 0.1 + 0.24 * (i // 3), z + (0.1 if i == 4 else 0)), [(0.11, 0), (0.12, 0.03), (0.12, 0.08), (0.10, 0.10)], (214, 176, 92), 14, ('plain', 0.6))
        elif g == 'crate': crate(b, (x, y, z), (0.66, 0.5, 0.2), PINE, r.normal(0, 0.06), fill=['apple', 'cabbage', 'onion', 'greenapple', 'turnip', 'orange'][r.integers(6)])
        elif g.startswith('c:'): crate(b, (x, y, z), (0.66, 0.5, 0.2), PINE, r.normal(0, 0.06), fill=g[2:])
        else: basket(b, (x, y, z), r.uniform(0.23, 0.29), 0.17, g)
    for k in range(int(r.integers(4, 7))):                                                                          # 차양 밑에 매단 것
        x = r.uniform(-hx + 0.2, hx - 0.2); z = zf - 0.16; q = r.integers(3); b.tube([(x, -hy, z + 0.05), (x, -hy, z - 0.12)], 0.008, ROPE, 4)
        if q == 0: [b.ball((x + r.normal(0, 0.03), -hy + r.normal(0, 0.03), z - 0.14 - 0.06 * i), 0.04, (214, 196, 160), 1, 7) for i in range(4)]
        elif q == 1: b.lathe((x, -hy, z - 0.42), [(0.012, 0), (0.05, 0.05), (0.045, 0.2), (0.012, 0.28)], (134, 62, 44), 8, ('plain', 0.6))
        else: b.lathe((x, -hy, z - 0.40), [(0.09, 0), (0.05, 0.12), (0.012, 0.26)], (112, 122, 70), 8, ('sack', 0.95), jit=0.12)
    lantern(b, (hx * (1 if seed % 2 else -1), -hy - 0.16, zf - 0.22), 1.2)
    b.box((0, hy - 0.2, 0.55), (L - 1.2, 0.4, 0.04), wood); 
    for k in range(3): crate(b, (-1.2 + k * 1.15, hy - 0.22, 0.57), (0.6, 0.4, 0.3), PINE, r.normal(0, 0.08))
    return b
def wagon(name, seed, col=(186, 168, 132)):               # 포장 짐수레. 길이는 y 방향, 앞(채)은 -y
    b = B(name, seed); r = b.r; W2, L2 = 0.78, 1.75; zf = 0.95
    for k in range(6): b.box(((k - 2.5) * W2 / 3, 0, zf), (W2 / 3 - 0.012, L2 * 2, 0.05), GREY, v=0.14)
    for s in (-1, 1):
        for k in range(3): b.box((s * (W2 + 0.05 + 0.03 * k), 0, zf + 0.12 + 0.19 * k), (0.035, L2 * 2 + 0.05, 0.175), OAK, roty(s * 0.14), v=0.15)
        for y in (-1.6, -0.55, 0.55, 1.6): b.beam((s * (W2 + 0.09), y, zf - 0.08), (s * (W2 + 0.20), y, zf + 0.72), (0.06, 0.07), DARK)
        b.beam((s * 0.45, -L2 - 0.1, zf - 0.11), (s * 0.45, L2 + 0.1, zf - 0.11), 0.11, DARK)
    for y, R in ((-1.15, 0.50), (1.10, 0.62)):
        b.beam((-W2 - 0.30, y, R), (W2 + 0.30, y, R), 0.10, DARK); b.beam((-0.45, y, R), (-0.45, y, zf - 0.1), 0.1, DARK); b.beam((0.45, y, R), (0.45, y, zf - 0.1), 0.1, DARK)
        for s in (-1, 1): wheel(b, (s * (W2 + 0.33), y, R), R, roty(math.pi / 2), sp=10 if R < 0.55 else 12)
    for k in range(3): b.box((0, L2 + 0.02, zf + 0.12 + 0.18 * k), (W2 * 2, 0.035, 0.17), OAK, v=0.15)
    b.beam((-0.42, -L2, 0.62), (-0.30, -L2 - 0.95, 0.10), 0.075, DARK); b.beam((0.42, -L2, 0.62), (0.30, -L2 - 0.95, 0.10), 0.075, DARK); b.beam((-0.36, -L2 - 0.9, 0.12), (0.36, -L2 - 0.9, 0.12), 0.06, DARK)
    ph = r.random(5) * 6.28; hoops = np.linspace(-L2 + 0.05, L2 - 0.05, 5); half = W2 + 0.17
    for y in hoops: b.tube([(half * math.cos(t), y, zf + 0.62 + 1.12 * math.sin(t) ** 0.9) for t in np.linspace(0.0, math.pi, 15)], 0.024, DARK, 5, ('wood', 0.85))
    def P(u, v):
        t = math.pi * (0.02 + 0.96 * u); y = -L2 - 0.12 + (2 * L2 + 0.24) * v; w = abs(math.sin((v * 4.15 - 0.08) * math.pi)); s = 1.03 - 0.055 * w * math.sin(t); return np.array([(half + 0.02) * s * math.cos(t), y, zf + 0.62 + (1.12 * s) * max(0, math.sin(t)) ** 0.9 + 0.012 * math.sin(21 * u + ph[0] + 9 * v) - (0.10 * (abs(math.cos(t)) > 0.95))])
    def C(u, v): k = 1 - 0.10 * (math.sin(9 * u + ph[1]) * math.sin(7 * v + ph[2]) + 1) - 0.16 * abs(math.cos(math.pi * u)) ** 3 - 0.09 * abs(math.sin((v * 4.15 - 0.08) * math.pi)); return np.array(col if not (0.30 < u < 0.42 and 0.52 < v < 0.68) else (164, 134, 92)) * k
    b.sheet(P, 34, 40, C)
    sack(b, (0.3, -1.45, zf + 0.03), 0.22, 0.46); sack(b, (-0.25, -1.4, zf + 0.03), 0.22, 0.46, (152, 124, 88)); barrel(b, (0.1, -0.95, zf + 0.03), 0.7, 0.24)
    return b
def lamp(name, seed):                                     # 나무 등대: 제각각 조금씩 기울고 매달린 등도 다르다
    b = B(name, seed); r = b.r; l = r.normal(0, 0.07, 2); top = np.array([l[0], l[1], r.uniform(3.3, 3.75)]); b.beam((0, 0, 0), top, 0.15, DARK, roll=r.random()); s = -1 if seed % 2 else 1; b.beam(top + [-0.18 * s, 0, -0.16], top + [0.74 * s, 0, -0.10], 0.085, DARK); b.beam(top * 0.80, top + [0.48 * s, 0, -0.14], 0.06, DARK)
    b.tube([top + [0.64 * s, 0, -0.12], top + [0.64 * s, 0, -0.32]], 0.010, FE, 4, IRON); lantern(b, top + [0.64 * s, 0, -0.33], 1.55)
    for k in range(7): a = k * 0.9 + r.random(); b.lathe((0.21 * math.cos(a), 0.21 * math.sin(a), -0.03), [(0.11, 0), (0.12, 0.05), (0.07, 0.13), (0.003, 0.15)], (120, 114, 104), 7, ('stone', 0.9), jit=0.14)
    if seed % 3 == 0:
        b.box(top * 0.55 + [0.0, -0.09, 0], (0.62, 0.03, 0.2), OAK, roty(0.08)); b.box(top * 0.47 + [0.06, -0.09, 0], (0.5, 0.03, 0.17), GREY, roty(-0.10))
    else: b.tube([(0.075 * math.cos(t), 0.075 * math.sin(t), 1.15 + 0.012 * t) for t in np.linspace(0, 25, 60)], 0.016, ROPE, 5)
    return b
def tuft(b, c, n=14, h=0.22, col=(96, 104, 48)):          # 풀 한 포기
    for k in range(n):
        a = b.r.random() * 6.28; d = b.r.random() * 0.09; hh = h * b.r.uniform(0.5, 1.15); lean = b.r.uniform(0.05, 0.5) * hh; w = 0.010 + 0.006 * b.r.random(); p = np.array(c, float) + [d * math.cos(a), d * math.sin(a), 0]; dr = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-dr[1], dr[0], 0]) * w; cc = b.tone(col, 0.16)
        V = [p - sd, p + sd, p + dr * lean * 0.4 + [0, 0, hh * 0.6] + sd * 0.7, p + dr * lean * 0.4 + [0, 0, hh * 0.6] - sd * 0.7, p + dr * lean + [0, 0, hh]]; b.add(V, [[0, 1, 2, 3], [3, 2, 4]], [[(0, 0), (.02, 0), (.02, .1), (0, .1)], [(0, .1), (.02, .1), (.01, .2)]], np.stack([cc * 0.55, cc * 0.55, cc, cc, cc * 1.25]), ('plain', 0.9, 0.0, True), True)

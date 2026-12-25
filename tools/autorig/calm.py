# finds in each idle the quietest stretch that still breathes: the face, hands and chest as seen on the picture (300 dots a metre)
import bpy, sys, numpy as np
f = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); sc = bpy.context.scene; sc.render.fps = 60
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; A = [a for a in bpy.data.actions if a.name.split('_')[0] == 'idle']; a = A[0]; arm.animation_data.action = a
if a.slots: arm.animation_data.action_slot = a.slots[0]
r0, r1 = a.frame_range; N = 400; B = {k: [b for b in arm.pose.bones if b.name.endswith(k)][0] for k in ('Head', 'Spine2', 'LeftHand', 'RightHand')}; from mathutils import Vector; out = []
hb = B['Head'].bone; loc = hb.matrix_local.inverted() @ (hb.head_local + Vector((0, -.10, .06)))
P = np.zeros((N, 5, 3))
for i in range(N):
    fr = r0 + (r1 - r0) * i / N; sc.frame_set(int(fr), subframe=fr % 1); M = arm.matrix_world; P[i, 0] = M @ (B['Head'].matrix @ loc); 
    for j, k in enumerate(('Head', 'Spine2', 'LeftHand', 'RightHand')): P[i, j + 1] = M @ B[k].head
P *= 300; dur = (r1 - r0) / 24; n = 20
q = lambda u: P[(np.round(np.asarray(u) * N).astype(int)) % N]; st = lambda u: np.linalg.norm(q(u) - np.roll(q(u), -1, 0), axis=2).max(0).round(1).tolist()
print(f.split('/')[-1], 'real s %.2f' % dur, 'full', st(np.arange(n) / n), 'half', st(np.arange(n) / n / 2), 'seam', np.linalg.norm(P[0] - P[N // 2], axis=1).round(1).tolist())
W = {'knight-m': (.15, .18), 'mage-m': (.18, .22), 'mage-f': (.18, .22), 'druid-m': (.03, .035)}.get(f.split('/')[-1].replace('-spear', '')[:-4], ())
for w in W:
    b = []
    for s_ in np.arange(0, 1, .01): u = s_ + w * .5 * (1 - np.cos(2 * np.pi * np.arange(n) / n)); Q = q(u); d = st(u); b.append((round(d[0] + .35 * max(d[3:]) - .35 * np.ptp(Q[:, 2, 2]), 1), round(float(s_), 2), d, round(float(np.ptp(Q[:, 2, 2])), 1)))
    print('  w', w, sorted(b)[:3])

"""사람 몸과 옷(GLB + 질감)을 만드는 Blender 스크립트. 몸에 옷을 입혀 천 시뮬레이션으로 주름을 만들고 뼈대에 붙인다.

실행: blender -b --factory-startup -P tools/blender/build_people.py -- <Human Base Meshes .blend> <출력폴더> <m|f> [질감크기]
몸의 원본은 Blender 공식 Human Base Meshes(CC0)이며 저장소에는 넣지 않는다. 실제 인물을 닮게 만들지 않는다.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix, noise, kdtree
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, SEX = A[0], os.path.abspath(A[1]), A[2]; TEX = int(A[3]) if len(A) > 3 else 1024
MALE = SEX == 'm'; BODY = 'GEO-body_male_realistic' if MALE else 'GEO-body_female_realistic'
bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False)
src = bpy.data.objects[BODY]; eyes = [bpy.data.objects[BODY + '.eye.' + s] for s in 'LR']
S = bpy.data.scenes.new('build'); bpy.context.window.scene = S; LK = S.collection.objects.link
LK(src); [LK(e) for e in eyes]; src.location = (0, 0, 0); bpy.context.view_layer.update()
# 관절 위치 (Blender 좌표: x 왼손쪽, -y 앞, z 위). 게임의 뼈대 표와 같은 값이다
J = dict(hips=(0, 0, .91), spine=(0, 0, .95), chest=(0, 0, 1.19), neck=(0, .02, 1.42), head=(0, 0, 1.49), top=(0, 0, 1.68), arm=(.185, .015, 1.34), fore=(.295, .003, 1.085), hand=(.378, -.07, .88), tip=(.43, -.1, .74), thigh=(.09, -.01, .87), shin=(.132, .008, .485), foot=(.17, .055, .08), toe=(.2, -.08, .03)) if MALE else \
    dict(hips=(0, 0, .885), spine=(0, 0, .925), chest=(0, 0, 1.15), neck=(0, .012, 1.375), head=(0, -.01, 1.445), top=(0, 0, 1.64), arm=(.165, .02, 1.295), fore=(.262, .028, 1.05), hand=(.345, -.02, .855), tip=(.4, -.07, .72), thigh=(.085, -.01, .845), shin=(.102, .0, .475), foot=(.127, .04, .08), toe=(.15, -.09, .03))
def seg(p, a, b): a, b = Vector(a), Vector(b); d = b - a; t = (p - a).dot(d) / d.length_squared; return t, (p - a - d * max(0, min(1, t))).length
def ab(p): return Vector((abs(p.x), p.y, p.z))

def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def applym(o): active(o); [bpy.ops.object.modifier_apply(modifier=m.name) for m in list(o.modifiers)]
def body_copy(level, name):
    for m in src.modifiers: m.levels = level; m.render_levels = level
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(src.evaluated_get(dg)); me.name = name; o = bpy.data.objects.new(name, me); LK(o); me.materials.clear()
    for l in list(me.uv_layers): me.uv_layers.remove(l)
    return o
def keep(o, f):
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if not f(v.co)], context='VERTS')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); b.to_mesh(o.data); b.free()
def arm_t(p): q = ab(p); return seg(q, J['arm'], J['fore']), seg(q, J['fore'], J['hand'])
def is_arm(p): q = ab(p); return q.x > .2 + max(0, .98 - q.z) * .55 + (.0 if q.z < 1.2 else 0) and q.z < J['arm'][2] or arm_t(p)[1][1] < .05
def shade(o):
    for p in o.data.polygons: p.use_smooth = True
def mod(o, t, **k):
    m = o.modifiers.new(t, t)
    for a, v in k.items(): setattr(m, a, v)
    return m

# ---------- 옷 ----------
hull = body_copy(1, 'collider'); mod(hull, 'COLLISION'); hull.collision.thickness_outer = .004; hull.collision.thickness_inner = .02
def hem(o, it=30):                                                  # 밑단·목둘레처럼 열린 가장자리를 매끈한 선으로
    from collections import defaultdict
    me = o.data; cnt = defaultdict(int); nb = defaultdict(list)
    for p in me.polygons:
        for e in p.edge_keys: cnt[e] += 1
    for (a, b), c in cnt.items():
        if c == 1: nb[a].append(b); nb[b].append(a)
    P = {v: me.vertices[v].co.copy() for v in nb if len(nb[v]) == 2}
    for _ in range(it):
        Q = {v: P[v] * .4 + sum((P.get(n, me.vertices[n].co) for n in nb[v]), Vector()) * .3 for v in P}; P = Q
    for v, c in P.items(): me.vertices[v].co = c
    me.update()
def cut(o, co, no, ok):                                              # 평면으로 면을 깨끗하게 나눈다
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); F = [f for f in b.faces if ok(f.calc_center_median())]; G = list({v for f in F for v in f.verts}) + list({e for f in F for e in f.edges}) + F
    bmesh.ops.bisect_plane(b, geom=G, dist=1e-5, plane_co=co, plane_no=no); b.to_mesh(o.data); b.free(); o.data.update()
def garment(name, keepf, off, grow, pin, frames=45, hi=1, stiff=6, smooth=40):
    o = body_copy(1, name); keep(o, keepf); me = o.data; me.update(); N = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, N): v.co += n * off(v.co)
    mod(o, 'SMOOTH', factor=.6, iterations=smooth); applym(o)
    mod(o, 'SHRINKWRAP', target=hull, wrap_method='NEAREST_SURFACEPOINT', wrap_mode='OUTSIDE', offset=.006); applym(o)
    g = o.vertex_groups.new(name='pin')
    for v in me.vertices:
        w = pin(v.co)
        if w > 0: g.add([v.index], w, 'REPLACE')
    c = mod(o, 'CLOTH'); s = c.settings; s.quality = 8; s.mass = .2; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = stiff * .1; s.vertex_group_mass = 'pin'; s.shrink_min = -grow; s.air_damping = 2
    c.collision_settings.distance_min = .004; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .003; c.point_cache.frame_end = frames
    S.frame_start = 1; S.frame_end = frames
    for f in range(1, frames + 1): S.frame_set(f)
    applym(o); mod(o, 'SMOOTH', factor=.4, iterations=2); applym(o); hem(o); shade(o)
    h = o.copy(); h.data = o.data.copy(); h.name = name + '_hi'; LK(h); mod(h, 'SUBSURF', levels=hi, render_levels=hi); applym(h); shade(h)
    S.frame_set(1); print('GARMENT', name, len(o.data.vertices), flush=True); return o, h
zw = J['hips'][2]; zn = J['neck'][2]
def neckline(p, d=0): return p.z < zn + .036 + .55 * p.y + d
def shirt_keep(p):
    if not neckline(p): return False
    if is_arm(p): (t, _), (u, _) = arm_t(p); return u < .97
    return p.z > zw - .075
def shirt_pin(p):
    if not neckline(p, -.02): return 1
    if is_arm(p): u = arm_t(p)[1][0]; return .9 if u > .9 else 0
    return .9 if p.z < zw - .05 else 0
def pants_keep(p): return .068 < p.z < zw + .02 and not is_arm(p) and abs(p.x) < .26
def pants_off(p): return .004 + .012 * max(0, min(1, (zw - .03 - p.z) / .15)) + .022 * max(0, min(1, (.72 - p.z) / .5))
def top_off(p): return .013 + .012 * max(0, min(1, (zw + .1 - p.z) / .12)) * (not is_arm(p))
def pants_pin(p): return 1 if p.z > zw - .015 else 0
shirt, shirtH = garment('Top', shirt_keep, top_off, .055, shirt_pin)
pants, pantsH = garment('Pants', pants_keep, pants_off, .05, pants_pin)
# 외근조끼(방탄 조끼 모양): 두껍고 빳빳하며 앞뒤 판과 주머니가 있다
def vest_keep(p):
    if is_arm(p) or not neckline(p, -.03 - (.05 if p.y < 0 else .0) * max(0, 1 - abs(p.x) / .06)): return False
    return p.z > zw + .045 and abs(p.x) < J['arm'][0] - .028 - .12 * max(0, .06 - abs(p.z - J['arm'][2] + .03)) - (.0 if p.z > J['arm'][2] - .11 else -.05)
vest, vestH = garment('Vest', vest_keep, lambda p: .03, .0, lambda p: 1, frames=2, hi=1, smooth=60)
for q in (vest, vestH): mod(q, 'SHRINKWRAP', target=shirt, wrap_method='NEAREST_SURFACEPOINT', wrap_mode='OUTSIDE', offset=.024); mod(q, 'SMOOTH', factor=.5, iterations=6); applym(q)
def pocket(cx, cz, w, h, d, side=-1):
    bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.scale = (w, d, h); bpy.ops.object.transform_apply(scale=True); mod(q, 'BEVEL', width=min(d, w, h) * .32, segments=2); applym(q)
    t = BVHTree.FromObject(vestH, bpy.context.evaluated_depsgraph_get()); hit = t.ray_cast(Vector((cx, side * 1.0, cz)), Vector((0, -side, 0))); n = hit[1]; q.matrix_world = Matrix.Translation(hit[0] + n * d * .3) @ n.to_track_quat('-Y', 'Z').to_matrix().to_4x4(); bpy.ops.object.transform_apply(location=True, rotation=True); return q
def join(o, L): active(o); [q.select_set(True) for q in L]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); shade(o)
zc = J['chest'][2]
PK = [(-.085, zc - .075, .085, .1, .03), (.085, zc - .075, .085, .1, .03), (-.085, zc - .02, .09, .03, .038), (.085, zc - .02, .09, .03, .038), (-.09, zc + .07, .07, .075, .022), (.095, zc + .075, .045, .1, .035), (0, zc - .02, .016, .27, .016)]
solid = lambda o: (mod(o, 'SOLIDIFY', thickness=.014, offset=-1), applym(o))
vestL = vest; mod(vestL, 'DECIMATE', ratio=900 / sum(len(p.vertices) - 2 for p in vestL.data.polygons)); applym(vestL); solid(vestL); solid(vestH)
pl = [pocket(*k) for k in PK]; lo = []
for q in pl: c = q.copy(); c.data = q.data.copy(); LK(c); lo.append(c)
join(vest, lo); join(vestH, pl)

# ---------- 머리와 맨살 ----------
def head_keep(p): return p.z > zn - .06 + .3 * p.y and abs(p.x) < .125
head = body_copy(1, 'Head'); keep(head, head_keep); headH = body_copy(3, 'Head_hi'); keep(headH, head_keep); shade(headH)
bare = body_copy(1, 'ArmSkin'); keep(bare, lambda p: is_arm(p) and arm_t(p)[0][0] > .25 and arm_t(p)[1][0] < 1.04)
legs = body_copy(1, 'LegSkin'); keep(legs, lambda p: .05 < p.z < zw - .1 and abs(p.x) < .26)

# ---------- 색(피부에 곱하는 값)을 꼭짓점에 칠한다 ----------
EZ, BZ, MZ, MX, UL, LL = (1.574, 1.5955, 1.5015, .0285, .0095, .0105) if MALE else (1.535, 1.5575, 1.4665, .0245, .0105, .0115)
def sm(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def skin_col(p):
    c = Vector((.93, .93, .93)); x, z = abs(p.x), p.z; front = sm(-.03, -.07, p.y); n = noise.fractal(p * 60, 1, 2, 4); m = noise.fractal(p * 14, 1, 2, 3); c *= 1 + .035 * n + .03 * m
    if front > 0:
        chk = math.exp(-(((x - .042) / .022) ** 2 + ((z - EZ + .036) / .02) ** 2)) + .8 * math.exp(-((x / .012) ** 2 + ((z - EZ + .036) / .012) ** 2)); c = Vector((c.x * (1 + .03 * chk), c.y * (1 - .12 * chk), c.z * (1 - .12 * chk)))
        t = x / MX
        if t < 1.05:                                                # 입술
            up = UL * (1 - t ** 2.2) + .0012 * math.exp(-((t - .28) / .15) ** 2); lo = LL * (1 - t ** 2.0); d = z - MZ; k = sm(.0016, -.0008, d - up) * sm(.0016, -.0008, -d - lo) * front; c = c.lerp(Vector((c.x * .82, c.y * .55, c.z * .56)), k * (.8 if MALE else 1)); c *= 1 - .55 * math.exp(-(d / .0011) ** 2) * k
        # 눈썹: 짧은 털이 결을 따라 눕는다
        u = (x - .016) / .044
        if -.1 < u < 1.1:
            zc = BZ - .003 + .0065 * math.sin(max(0, min(1, u)) * 2.2) - .003 * u; w = (.0046 if MALE else .0032) * (1 - .55 * u ** 2); hair = .62 + .5 * noise.noise(Vector((p.x * 900 + p.z * 500, p.z * 260, 3))); k = sm(1.15, .55, abs(z - zc) / w) * sm(-.08, .08, u) * sm(1.08, .9, u) * front * max(0, min(1, hair)); c = c.lerp(Vector((.13, .1, .085)), k * .92)
        e = math.sqrt(((x - .033) / .0175) ** 2 + ((z - EZ - .0012) / .0088) ** 2); c *= 1 - .42 * math.exp(-((e - .98) / .16) ** 2) * front * (1.2 if z > EZ else .7)     # 속눈썹 자리
    if MALE:                                                        # 옅은 수염 자국
        k = sm(MZ + .03, MZ + .008, z) * sm(MZ - .075, MZ - .03, z) * sm(.02, -.03, p.y) * (.75 + .5 * noise.noise(p * 700)) * .2; c = Vector((c.x * (1 - k), c.y * (1 - k * .85), c.z * (1 - k * .7)))
    return c
at = headH.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); buf = np.ones(len(headH.data.vertices) * 4, np.float32)
for i, v in enumerate(headH.data.vertices): buf[i * 4:i * 4 + 3] = skin_col(v.co)
at.data.foreach_set('color', buf)

# ---------- 머리카락: 두피를 두께만큼 밀어 올리고 결을 새긴다 ----------
HC = Vector((0, -.045, EZ + .006))
def hairline(p, fem=0):
    a = abs(math.degrees(math.atan2(p.x, -(p.y - HC.y)))); X = [0, 25, 48, 62, 72, 84, 100, 118, 145, 180]; Y = [.066, .064, .05, .022, -.006, .012, .034, .0, -.045, -.06]
    return EZ + float(np.interp(a, X, Y)) + .004 * noise.noise(p * 70)
def hair(name, T, flow, n, col=.55, low=0, bump=0):
    o = body_copy(3, name + '_hi'); keep(o, lambda p: p.z > hairline(p) - .004 - low and p.z > zn + .02); me = o.data; me.update(); N = [v.normal.copy() for v in me.vertices]; mod(o, 'SMOOTH', factor=.5, iterations=4)
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for v, nn in zip(me.vertices, N):
        p = v.co.copy(); d = p.z - hairline(p); az = math.atan2(p.x, -(p.y - HC.y)); el = math.asin(max(-1, min(1, (p - HC).normalized().z))); e = sm(-.002, .022, d + low); u, w = flow(az, el, p)
        st = noise.noise(Vector((u * 34, w * 2.2, 1))) * .6 + noise.noise(Vector((u * 90, w * 4, 5))) * .4; cl = noise.noise(Vector((u * 9, w * 1.6, 9)))
        t = T(az, el, p) * e * (1 + .28 * cl + .16 * st) + (bump * abs(noise.noise(p * 62)) * e if bump else 0); v.co = p + (nn * .75 + Vector((0, 0, .25)) * (el > .3)) * t + nn * .0012
        g = col * (.72 + .55 * st + .25 * cl) * (.45 + .55 * sm(0, .018, d + low)); a.data[v.index].color = (max(.02, g),) * 3 + (1,)
    shade(o); l = o.copy(); l.data = o.data.copy(); l.name = name; LK(l); return l, o, n
up = lambda el: sm(.05, .75, el)
HA = [hair('HairA', lambda a, e, p: .007 + .02 * up(e) + .010 * sm(1.0, .2, abs(a)) * sm(.3, .7, e), lambda a, e, p: (p.x * 9 + p.y * 3 + e * .5, a + p.y * 8), 1100),
      hair('HairB', lambda a, e, p: .005 + .013 * up(e), lambda a, e, p: (a * 1.6 + e, e * 3), 900),
      hair('HairP', lambda a, e, p: .016 + .016 * up(e), lambda a, e, p: (a * 2 + p.z * 30, e * 5), 1500, .6, .0, .03)]
if not MALE: [bpy.data.objects.remove(q) for q in HA[1][:2]]; HA[1] = hair('HairB', lambda a, e, p: .014 + .014 * up(e), lambda a, e, p: ((p.x * 10 if e > .6 else a * 1.7), e * 1.5), 1200, .55)

HA.append(hair('HairU', lambda a, e, p: .006 + .004 * up(e), lambda a, e, p: (a * 1.6 + e, e * 3), 500)); [keep(q, lambda p: p.z < EZ + .052) for q in HA[-1][:2]]
def shell(name, kf, T, g, n, smooth):                                # 얼굴에 덧대는 껍질: 수염, 마스크
    o = body_copy(2, name + '_hi'); keep(o, kf); me = o.data; me.update(); N = [v.normal.copy() for v in me.vertices]; a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for v, nn in zip(me.vertices, N): c = g(v.co); v.co += nn * T(v.co); a.data[v.index].color = (c, c, c, 1)
    if smooth: mod(o, 'SMOOTH', factor=.6, iterations=smooth); applym(o)
    shade(o); l = o.copy(); l.data = o.data.copy(); l.name = name; LK(l); return l, o, n
def lipd(p): return math.hypot(p.x / (MX * 1.12), (p.z - MZ) / .0125)
CH = MZ - .046
def beard_d(p): return min((MZ + .018 + .55 * max(0, abs(p.x) - .03)) - p.z, p.z - (CH - .012) - .5 * max(0, p.y + .06), .03 - p.y - .03, (lipd(p) - 1) * .02)
if MALE: HA.append(shell('Beard', lambda p: beard_d(p) > 0 and p.y < 0, lambda p: .0015 + min(1, beard_d(p) / .012) * (.007 + .005 * noise.noise(Vector((p.x * 260, p.z * 60, p.y * 200))) + .008 * sm(MZ - .02, CH, p.z)), lambda p: .6 + .35 * noise.noise(Vector((p.x * 420, p.z * 70, 2))), 420, 0))
HA.append(shell('Mask', lambda p: CH - .02 < p.z < EZ - .022 - .012 * min(1, abs(p.x) / .05) + .012 * math.exp(-(p.x / .016) ** 2) and p.y < -.028, lambda p: .006, lambda p: .9 - .12 * abs(math.sin((p.z - MZ) * 260)), 420, 14))

# ---------- 눈 ----------
E = []
for e in eyes:
    me = e.data.copy(); me.transform(e.matrix_world); o = bpy.data.objects.new('Eye', me); LK(o); E.append(o); c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices); R = max((v.co - c).length for v in me.vertices); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        d = (v.co - c); r = math.hypot(d.x, d.z) / R if d.y < 0 else 2; k = (.004, .004, .005) if r < .2 else (.045, .022, .012) if r < .42 else (.012, .008, .006) if r < .5 else (.62, .58, .55); a.data[i].color = (*k, 1)
active(E[0]); E[1].select_set(True); bpy.ops.object.join(); eye = E[0]; eye.name = 'Eyes'; mod(eye, 'DECIMATE', ratio=.38); applym(eye); shade(eye)

# ---------- 뼈대 ----------
arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm); LK(rig); active(rig); bpy.ops.object.mode_set(mode='EDIT')
def bone(n, a, b, p=None, s=1): e = arm.edit_bones.new(n); e.head = Vector((a[0] * s, *a[1:])); e.tail = Vector((b[0] * s, *b[1:])); e.parent = arm.edit_bones.get(p) if p else None
bone('hips', J['hips'], (0, 0, J['hips'][2] - .1)); bone('spine', J['spine'], J['chest'], 'hips'); bone('chest', J['chest'], J['neck'], 'spine'); bone('neck', J['neck'], J['head'], 'chest'); bone('head', J['head'], J['top'], 'neck')
for n, s in (('l', 1), ('r', -1)):
    bone(n + 'Arm', J['arm'], J['fore'], 'chest', s); bone(n + 'Fore', J['fore'], J['hand'], n + 'Arm', s); bone(n + 'Hand', J['hand'], J['tip'], n + 'Fore', s); bone(n + 'Thigh', J['thigh'], J['shin'], 'hips', s); bone(n + 'Shin', J['shin'], J['foot'], n + 'Thigh', s); bone(n + 'Foot', J['foot'], J['toe'], n + 'Shin', s)
bpy.ops.object.mode_set(mode='OBJECT')
wsrc = body_copy(0, 'weights'); active(wsrc); rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
def weights(o):                                                      # 몸의 가중치를 옷과 피부로 옮기고 부드럽게 한다
    [o.vertex_groups.remove(g) for g in list(o.vertex_groups)]; active(o); m = mod(o, 'DATA_TRANSFER', object=wsrc, use_vert_data=True, data_types_verts={'VGROUP_WEIGHTS'}, vert_mapping='POLYINTERP_NEAREST', layers_vgroup_select_src='ALL', layers_vgroup_select_dst='NAME')
    bpy.ops.object.datalayout_transfer(modifier=m.name); applym(o); bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=.5, repeat=4); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.vertex_group_limit_total(limit=4); bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    if o.name in ('Top', 'Vest'):                                    # 허벅지를 들어도 밑단이 덜 딸려 가게
        hp = o.vertex_groups['hips'].index; th = {o.vertex_groups[n].index for n in ('lThigh', 'rThigh') if n in o.vertex_groups}
        for v in o.data.vertices:
            mv = 0
            for g in v.groups:
                if g.group in th: mv += g.weight * .6; g.weight *= .4
            if mv: o.vertex_groups[hp].add([v.index], mv, 'ADD')
    mod(o, 'ARMATURE', object=rig)

# ---------- 줄이고 펴고 굽기 ----------
S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = False
try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; S.cycles.device = 'GPU'
except Exception as e: print('CPU', e)
def material(o, img, hi=None):
    m = bpy.data.materials.new(o.name + 'M'); m.use_nodes = True; n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = img; n.active = t; o.data.materials.clear(); o.data.materials.append(m); return m
def bake(low, high, tris, weave):
    k = tris / max(1, sum(len(p.vertices) - 2 for p in low.data.polygons)); mod(low, 'DECIMATE', ratio=min(1, k)); applym(low); shade(low)
    active(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
    hm = bpy.data.materials.new(high.name); hm.use_nodes = True; nt = hm.node_tree; b = nt.nodes['Principled BSDF']; high.data.materials.clear(); high.data.materials.append(hm); nw, ln = nt.nodes.new, nt.links.new
    if weave:                                                       # 옷감 짜임과 잔주름
        tc = nw('ShaderNodeTexCoord'); w1 = nw('ShaderNodeTexNoise'); w1.inputs['Scale'].default_value = 420; w2 = nw('ShaderNodeTexNoise'); w2.inputs['Scale'].default_value = 34; w2.inputs['Detail'].default_value = 5; bm = nw('ShaderNodeBump'); bm.inputs['Strength'].default_value = .22; bm.inputs['Distance'].default_value = .0014; b2 = nw('ShaderNodeBump'); b2.inputs['Strength'].default_value = .5; b2.inputs['Distance'].default_value = .004
        ln(tc.outputs['Object'], w1.inputs['Vector']); ln(tc.outputs['Object'], w2.inputs['Vector']); ln(w1.outputs['Fac'], bm.inputs['Height']); ln(w2.outputs['Fac'], b2.inputs['Height']); ln(b2.outputs['Normal'], bm.inputs['Normal']); ln(bm.outputs['Normal'], b.inputs['Normal'])
    else:
        tc = nw('ShaderNodeTexCoord'); w1 = nw('ShaderNodeTexNoise'); w1.inputs['Scale'].default_value = 520; bm = nw('ShaderNodeBump'); bm.inputs['Strength'].default_value = .16; bm.inputs['Distance'].default_value = .001; ln(tc.outputs['Object'], w1.inputs['Vector']); ln(w1.outputs['Fac'], bm.inputs['Height']); ln(bm.outputs['Normal'], b.inputs['Normal']); vc = nw('ShaderNodeVertexColor'); vc.layer_name = 'Col'; em = nw('ShaderNodeEmission'); ln(vc.outputs['Color'], em.inputs['Color'])
    hide = [o for o in S.objects if o not in (low, high)]; st = {o: o.hide_render for o in hide}
    for o in hide: o.hide_render = True
    bk = S.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = .02; bk.max_ray_distance = .05; bk.margin = 10; res = {}
    for kind in ['NORMAL', 'AO'] + ([] if weave else ['EMIT']):
        im = bpy.data.images.new(low.name + kind, TEX, TEX, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; material(low, im); active(high); low.select_set(True); bpy.context.view_layer.objects.active = low
        if kind == 'EMIT': ln(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        bpy.ops.object.bake(type=kind); a = np.empty(TEX * TEX * 4, np.float32); im.pixels.foreach_get(a); res[kind] = a.reshape(TEX, TEX, 4)
    for o, v in st.items(): o.hide_render = v
    ao = np.clip(res['AO'][..., :3], 0, 1) ** .8; col = (.3 + .7 * ao) * (res['EMIT'][..., :3] if 'EMIT' in res else .96); col = np.clip(col, 0, 1); col = np.where(col < .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055)
    pre = 'm' if MALE else 'f'
    for kind, a in (('n', res['NORMAL'][..., :3]), ('c', col)):
        im = bpy.data.images.new(low.name + kind, TEX, TEX); im.colorspace_settings.name = 'Non-Color'; q = np.ones((TEX, TEX, 4), np.float32); q[..., :3] = a; im.pixels.foreach_set(q.ravel()); im.filepath_raw = os.path.join(OUT, f'{pre}_{low.name.lower()}_{kind}.webp'); im.file_format = 'WEBP'; S.render.image_settings.file_format = 'WEBP'; S.render.image_settings.quality = 86; im.save(quality=86)
    low.data.materials.clear(); print('BAKED', low.name, len(low.data.polygons), flush=True)
def sleeves(o):                                                      # 0 몸통, 1 소매 윗부분, 2 아래 소매 (색을 따로 준다)
    AP = {}
    for sd in (1, -1):
        a = Vector(J['arm']); f = Vector(J['fore']); q = a.lerp(f, .52); d = (f - a).normalized(); q.x *= sd; d.x *= sd; AP[sd] = (q, d); cut(o, q, d, lambda c: c.x * sd > J['arm'][0] * .9 and is_arm(c))
    SX = J['arm'][0] + .012
    for sd in (1, -1): cut(o, Vector((SX * sd, 0, 0)), Vector((sd, 0, 0)), lambda c: c.x * sd > .1 and c.z > J['arm'][2] - .22)
    for m in ('torso', 'sleeve', 'cuff'): o.data.materials.append(bpy.data.materials.new(m))
    for p in o.data.polygons:
        c = p.center; (t, d), (u, e) = arm_t(c); a = abs(c.x) > SX; p.material_index = 0 if not a else 2 if (c - AP[1 if c.x > 0 else -1][0]).dot(AP[1 if c.x > 0 else -1][1]) > 0 else 1
    o.data.materials.append(bpy.data.materials.new('under')); t = BVHTree.FromObject(vest, bpy.context.evaluated_depsgraph_get())      # 조끼에 가려지는 셔츠 면은 조끼를 입으면 그리지 않는다
    for p in o.data.polygons:
        ok = p.material_index == 0
        for v in p.vertices: h = t.find_nearest(o.data.vertices[v].co); ok = ok and h[0] is not None and (h[3] < .04) and (Vector(o.data.vertices[v].co) - h[0]).dot(h[1]) < .0 or False
        if ok: p.material_index = 3
for o, h, n, w in ((shirt, shirtH, 3000, 1), (pants, pantsH, 2200, 1), (head, headH, 3200, 0), (vest, vestH, 2600, 1)): bake(o, h, n, w)
TEX //= 2
for o, h, n in HA: bake(o, h, n, 0)
sleeves(shirt)
for m in ('up', 'low'): pants.data.materials.append(bpy.data.materials.new(m))
KZ = J['shin'][2] + .02; cut(pants, Vector((0, 0, KZ)), Vector((0, 0, 1)), lambda c: abs(c.z - KZ) < .15)
for p in pants.data.polygons: p.material_index = int(p.center.z < KZ)
for o, n in ((bare, 900), (legs, 900)): mod(o, 'DECIMATE', ratio=n / sum(len(p.vertices) - 2 for p in o.data.polygons)); applym(o); shade(o)
def over(o, u, top):                                                 # 허리 아래 상의는 바지 바로 위에서 바지와 똑같이 움직인다 (바지가 뚫고 나오지 않게)
    from mathutils.kdtree import KDTree
    t = BVHTree.FromObject(u, bpy.context.evaluated_depsgraph_get()); kd = KDTree(len(u.data.vertices)); un = {g.index: g.name for g in u.vertex_groups}
    for v in u.data.vertices: kd.insert(v.co, v.index)
    kd.balance()
    for v in o.data.vertices:
        if v.co.z > top or is_arm(v.co): continue
        co, n, _, d = t.find_nearest(v.co)
        if v.co.z < zw - .005 and (v.co - co).dot(n) < .012: v.co = co + n * .012
        k = min(1, (top - v.co.z) / .05); near = kd.find_n(v.co, 3); ws = {}
        for g in v.groups: ws[o.vertex_groups[g.group].name] = g.weight * (1 - k)
        for _, i, _ in near:
            for g in u.data.vertices[i].groups: ws[un[g.group]] = ws.get(un[g.group], 0) + g.weight * k / 3
        for g in list(o.vertex_groups): g.remove([v.index])
        for n2, w in ws.items():
            if w > .001: (o.vertex_groups.get(n2) or o.vertex_groups.new(name=n2)).add([v.index], w, 'REPLACE')
    o.data.update()
over(shirt, pants, zw + .05)
OUTS = [shirt, pants, head, bare, legs, eye, vest] + [h[0] for h in HA]
for o in OUTS: weights(o)
for v in eye.data.vertices: pass
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'work_{SEX}.blend'))
for o in OUTS: o.name = SEX + o.name; o.data.name = o.name
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); [o.select_set(True) for o in OUTS]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'people-{SEX}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_materials='EXPORT', export_animations=False, export_skins=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
print('SIZE', os.path.getsize(os.path.join(OUT, f'people-{SEX}.glb')))

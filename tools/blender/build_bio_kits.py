"""2막·3막 맵(버스, 다리, 병동, 무너진 거리, 대공원, 남산타워)에 재질과 조명을 구워 models/bio-<이름>.glb로 저장한다.

1) node tools/blender/export_bio.js <playwright-core> <게임 주소> <자료폴더>   게임에서 도형과 조명을 뽑는다
2) blender -b --factory-startup -P tools/blender/build_bio_kits.py -- <자료폴더> <샘플수> <맵 이름> [질감 크기]
게임의 도형을 그대로 쓰므로 충돌과 규칙은 그대로다. 맵 코드를 고치면 다시 구워야 한다.
"""
import bpy, bmesh, sys, os, json, math, random, time
from mathutils import Vector, Matrix, Color
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; DIR = os.path.abspath(A[0]); SAMPLES = int(A[1]); Z = A[2]; SIZE = int(A[3]) if len(A) > 3 else 2048
T0 = time.time(); random.seed(7)
D = json.load(open(os.path.join(DIR, 'bio-%s.json' % Z)))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = t; pr.get_devices()
        for d in pr.devices: d.use = d.type == t
        S.cycles.device = 'GPU'; break
    except Exception as e: print('GPU', t, e)
S.cycles.samples = SAMPLES; S.cycles.max_bounces = 5; S.cycles.use_denoising = True
S.view_settings.view_transform = 'Standard'
V = lambda x, y, z: Vector((x, -z, y))                     # 게임 좌표 -> 블렌더 좌표
ZL = dict(bus=16, bridge=96, lab=62, ruin=96, park=112, tower=70)[Z]; ZZ = dict(bus=1.35, bridge=5.2, lab=4.2, ruin=5.6, park=5.8, tower=6)[Z]

# ---------- 재질 ----------
def hexlin(h): f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return tuple(f(((h >> s) & 255) / 255) for s in (16, 8, 0))
def tohex(c): f = lambda u: int(round((12.92 * u if u <= .0031308 else 1.055 * min(1, u) ** (1 / 2.4) - .055) * 255)); return '%02x%02x%02x' % tuple(f(u) for u in c)
MATS = {}
class N:                                                   # 노드를 짧게 쓰는 도구
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.b = s.t.nodes['Principled BSDF']
    def n(s, k, **kw):
        q = s.t.nodes.new('ShaderNode' + k); inp = kw.pop('i', {})
        for a, v in kw.items(): setattr(q, a, v)
        for a, v in inp.items(): s.put(q.inputs[a], v)
        return q
    def put(s, sock, v):
        if hasattr(v, 'bl_idname') and hasattr(v, 'outputs'): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, a, b=0): return s.n('Math', operation=op, i={0: a, 1: b}).outputs[0]
    def noise(s, vec, sc, det=5, rough=.6): return s.n('TexNoise', i={'Vector': vec, 'Scale': sc, 'Detail': det, 'Roughness': rough}).outputs[0]
    def rng(s, v, a, b, c=0., d=1.): return s.n('MapRange', clamp=True, i={0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        q = s.n('MixRGB', blend_type=mode); s.put(q.inputs[0], f); s.put(q.inputs[1], (*a, 1) if isinstance(a, tuple) and len(a) == 3 else a); s.put(q.inputs[2], (*b, 1) if isinstance(b, tuple) and len(b) == 3 else b); return q.outputs[0]
RUST, DIRT = (.16, .055, .018), (.035, .03, .024)
def material(c, kind):
    k = tohex(c) + kind
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new(k); w = N(m); b = w.b; MATS[k] = m; c = tuple(c)
    if kind.startswith('emit'):
        st = float(kind[4:] or 3); w.put(b.inputs['Base Color'], (0, 0, 0, 1)); w.put(b.inputs['Emission Color'], (*c, 1)); b.inputs['Emission Strength'].default_value = st; return m
    pos = w.n('NewGeometry').outputs['Position']; sep = w.n('SeparateXYZ', i={0: pos}); up = sep.outputs[2]
    big = w.noise(pos, .45, 4); mid = w.noise(pos, 2.6, 7, .65); fine = w.noise(pos, 28, 4, .7)
    ao = w.n('AmbientOcclusion', samples=8, i={'Distance': .35}).outputs['AO']; crev = w.rng(ao, .35, .95, 1, 0)
    low = w.rng(up, .0, 1.1, 1, 0)                           # 바닥 가까이는 때가 탄다
    col = w.mix(1, c, w.n('CombineXYZ', i={0: (q := w.rng(big, .3, .7, .78, 1.14)), 1: q, 2: q}).outputs[0], 'MULTIPLY')
    rough = .6; metal = 0.; bump = [(fine, .002)]; streak = w.noise(w.n('Mapping', i={'Vector': pos, 'Scale': (3.2, 3.2, .22)}).outputs[0], 1.6, 6, .7)
    if kind in ('metal', 'steel'):
        chip = w.math('MULTIPLY', w.rng(mid, .56, .63), w.rng(big, .42, .58)); edge = w.math('MULTIPLY', crev, w.rng(mid, .42, .58))
        rm = w.math('MAXIMUM', w.math('MULTIPLY', chip, .85), w.math('MULTIPLY', edge, .8)); col = w.mix(w.math('MULTIPLY', w.rng(streak, .52, .72), .45), col, DIRT)
        col = w.mix(rm, col, w.mix(mid, RUST, (.33, .13, .04))); rough = w.rng(mid, .3, .7, .32, .7); metal = .15 if kind == 'metal' else .35; bump.append((rm, .006))
    elif kind in ('conc', 'plaster'):
        col = w.mix(w.math('MULTIPLY', w.rng(streak, .5, .75), .55 if kind == 'conc' else .4), col, DIRT); col = w.mix(w.math('MULTIPLY', w.rng(mid, .45, .75), .35), col, tuple(x * .55 for x in c))
        vo = w.n('TexVoronoi', feature='DISTANCE_TO_EDGE', i={'Vector': w.mix(.12, pos, w.n('TexNoise', i={'Vector': pos, 'Scale': 2.2, 'Detail': 6}).outputs[1]), 'Scale': .42}).outputs[0]
        cr = w.math('MULTIPLY', w.rng(vo, .004, .014, 1, 0), w.rng(big, .46, .56)); col = w.mix(w.math('MULTIPLY', cr, .8), col, (.012, .01, .009)); bump += [(mid, .012), (cr, -.01)]; rough = .85
    elif kind == 'tile':                                     # 병원 벽 타일
        cx = w.n('CombineXYZ', i={0: w.math('ADD', sep.outputs[0], sep.outputs[1]), 1: up}).outputs[0]
        br = w.n('TexBrick', offset=0, i={'Vector': cx, 'Scale': 1, 'Brick Width': .3, 'Row Height': .3, 'Mortar Size': .005, 'Mortar Smooth': .2, 'Color1': (*c, 1), 'Color2': (*[x * .86 for x in c], 1), 'Mortar': (*[x * .32 for x in c], 1)})
        col = w.mix(1, br.outputs[0], w.n('CombineXYZ', i={0: (q := w.rng(big, .3, .7, .76, 1.12)), 1: q, 2: q}).outputs[0], 'MULTIPLY'); col = w.mix(w.math('MULTIPLY', w.rng(streak, .52, .72), .5), col, (.06, .05, .03)); rough = .25; bump.append((br.outputs[1], -.004))
    elif kind == 'fabric': wv = w.n('TexChecker', i={'Vector': pos, 'Scale': 60}).outputs[1]; col = w.mix(w.math('MULTIPLY', wv, .16), col, (0, 0, 0)); col = w.mix(w.math('MULTIPLY', w.rng(mid, .52, .72), .5), col, tuple(x * .4 for x in c)); rough = .9; bump.append((mid, .006))
    elif kind == 'grass':
        col = w.mix(w.rng(fine, .35, .65), tuple(x * .45 for x in c), (c[0] * 1.9, c[1] * 1.7, c[2] * 1.1)); col = w.mix(w.rng(mid, .5, .68), col, (.05, .035, .018)); bump = [(fine, .05), (mid, .04)]; rough = .95
    elif kind == 'rock': col = w.mix(w.rng(mid, .35, .65), tuple(x * .5 for x in c), tuple(min(1, x * 1.35) for x in c)); bump = [(mid, .06), (fine, .012)]; rough = .95
    elif kind == 'brick':
        cx = w.n('CombineXYZ', i={0: w.math('ADD', sep.outputs[0], sep.outputs[1]), 1: up}).outputs[0]
        br = w.n('TexBrick', i={'Vector': cx, 'Scale': 1, 'Brick Width': .24, 'Row Height': .08, 'Mortar Size': .008, 'Color1': (*c, 1), 'Color2': (*[x * .6 for x in c], 1), 'Mortar': (*[x * .35 + .03 for x in c], 1)})
        col = w.mix(1, br.outputs[0], w.n('CombineXYZ', i={0: (q := w.rng(big, .3, .7, .7, 1.15)), 1: q, 2: q}).outputs[0], 'MULTIPLY'); col = w.mix(w.math('MULTIPLY', w.rng(streak, .5, .7), .5), col, DIRT); bump.append((br.outputs[1], -.01)); rough = .9
    elif kind == 'wood': gr = w.noise(w.n('Mapping', i={'Vector': pos, 'Scale': (1.5, 14, 14)}).outputs[0], 2, 6, .7); col = w.mix(w.rng(gr, .35, .65), tuple(x * .5 for x in c), tuple(min(1, x * 1.25) for x in c)); bump.append((gr, .006)); rough = .75
    elif kind == 'gloss': rough = .28; col = w.mix(w.math('MULTIPLY', w.rng(mid, .55, .7), .25), col, DIRT)
    col = w.mix(w.math('MULTIPLY', crev, .62), col, tuple(x * .22 for x in c)); col = w.mix(w.math('MULTIPLY', w.math('MULTIPLY', low, w.rng(mid, .3, .7)), .5), col, DIRT)
    w.put(b.inputs['Base Color'], col); w.put(b.inputs['Roughness'], rough); b.inputs['Metallic'].default_value = metal
    nrm = w.n('Bevel', samples=6, i={'Radius': .02}).outputs[0]
    for h, d in bump: nrm = w.n('Bump', i={'Height': h, 'Distance': abs(d) * 4, 'Strength': .8, 'Normal': nrm}, invert=d < 0).outputs[0]
    w.put(b.inputs['Normal'], nrm); return m

# ---------- 맵마다 색 -> 재질 종류, 조명 ----------
KIND = dict(
    bus={'d6a81f': 'gloss', 'b9beb2': 'plaster2', 'cfd3c4': 'panel', '6f7a1e': 'gloss', '2b312e': 'metal', '5b6a24': 'fabric', '3b5a4a': 'fabric', '191d1c': 'metal'},
    bridge={'6d706c': 'conc', '5f6d4d': 'steel', '4d5a40': 'steel', '1b211d': 'metal', 'b8951f': 'gloss', '6f7a1e': 'metal', '18211f': 'conc', 'd6dcd6': 'plaster'},
    lab={'7b857d': 'panel', 'b7c2b8': 'tile', '4f6d5b': 'tile', '2b332f': 'metal', '9a2c26': 'metal', 'd9dcd2': 'metal', '9fb0a4': 'fabric', 'e8ebe2': 'fabric', '8a9a4a': 'gloss'},
    ruin={'55524e': 'conc', '6d6a66': 'conc', '4b4a48': 'conc', '5a524a': 'brick', '444a4e': 'conc', '55463e': 'brick', '1a1816': 'steel', '5c5650': 'rock', '6a4030': 'steel', '6a635c': 'rock', '7a4a3a': 'brick', '5a5650': 'conc', '4a5054': 'steel', '9a7a4e': 'wood', 'e8dcc8': 'plaster', 'd84a5a': 'plaster', '5a6a4a': 'grass', '6f7a1e': 'metal', 'dfe2d8': 'metal'},
    park={'26361f': 'grass', '8a867c': 'conc', 'e8dcc8': 'plaster', 'd84a5a': 'plaster', '2c3034': 'steel', '3a4234': 'conc', '5a6258': 'conc', '5c5a54': 'rock', '3a2c20': 'wood', 'e0b04a': 'plaster', 'c04a7a': 'plaster', '6a635c': 'rock', '7a4a3a': 'brick'},
    tower={'8a8f92': 'conc', '2c3238': 'steel', '9a2c26': 'wood', '2c4a44': 'wood', '3a7a5a': 'wood', '7a746a': 'rock', '8a969c': 'metal', '6a635c': 'rock', '7a4a3a': 'brick', 'd6dade': 'plaster', 'c8504a': 'metal', '6a7078': 'conc'})[Z]
# 주변 밝기 색과 세기, 등 세기
AMB = dict(bus=((.75, .9, .85), .3), bridge=((.2, .28, .6), .8), lab=((.5, .8, .68), .16), ruin=((.62, .4, .36), 1.5), park=((.34, .26, .6), .8), tower=((.22, .3, .62), .85))[Z]
LK = dict(bus=18, bridge=70, lab=22, ruin=60, park=34, tower=40)[Z]
S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; bg = S.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (*AMB[0], 1); bg.inputs[1].default_value = AMB[1]

# ---------- 도형 ----------
groups = {}                                                # (종류) -> bmesh
BM = bmesh.new(); BM_MATS = []
def slot(m):
    if m not in BM_MATS: BM_MATS.append(m)
    return BM_MATS.index(m)
def addmesh(P, I, m, bev=0, smooth=False):
    q = bmesh.new(); vs = [q.verts.new(V(*P[i:i + 3])) for i in range(0, len(P), 3)]
    for i in range(0, len(I), 3):
        try: q.faces.new((vs[I[i]], vs[I[i + 1]], vs[I[i + 2]]))
        except ValueError: pass
    bmesh.ops.remove_doubles(q, verts=q.verts[:], dist=1e-4)
    if bev:
        bmesh.ops.dissolve_limit(q, angle_limit=.02, verts=q.verts[:], edges=q.edges[:]); bmesh.ops.bevel(q, geom=[e for e in q.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6], offset=bev, segments=3 if bev > .03 else 1, profile=.7, affect='EDGES', clamp_overlap=True)
    k = slot(m)
    for f in q.faces: f.material_index = k; f.smooth = smooth or bool(bev)
    me = bpy.data.meshes.new('t'); q.to_mesh(me); q.free(); BM.from_mesh(me); bpy.data.meshes.remove(me)
def B(w, h, d, x, y, z, col, kind='metal', rot=(0, 0, 0), bev=0):
    """상자 하나 (게임 좌표). col은 0xRRGGBB"""
    c = hexlin(col) if isinstance(col, int) else col; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Rotation(rot[2], 4, 'Z'); P = []
    for sx in (-.5, .5):
        for sy in (-.5, .5):
            for sz in (-.5, .5): P += list(M @ Vector((sx * w, sy * h, sz * d)))
    I = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]; addmesh(P, I, material(c, kind), bev)
def C(a, b, r, col, kind='metal', n=10, r2=None):
    """원통: 점 a에서 b까지"""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); P = []; I = []; r2 = r if r2 is None else r2
    for p, R in ((a, r), (b, r2)):
        for i in range(n): t = i / n * math.tau; P += list(p + (u * math.cos(t) + w * math.sin(t)) * R)
    for i in range(n): j = (i + 1) % n; I += [i, j, n + j, i, n + j, n + i]
    P += list(a) + list(b)
    for i in range(n): j = (i + 1) % n; I += [2 * n, j, i, 2 * n + 1, n + i, n + j]
    addmesh(P, I, material(hexlin(col), kind), 0, True)
FLOOR = []; OCC = []; SRC = D['meshes']
for m in SRC:
    h = tohex(m['c']); P = m['p']; xs, ys, zs = P[0::3], P[1::3], P[2::3]; dim = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)); m['dim'] = dim; m['ctr'] = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2); m['hex'] = h
    if m['k'] == 'floor': FLOOR.append(m); continue
    if m['k'] == 'occ': OCC.append(m); continue
import importlib.util
sp = importlib.util.spec_from_file_location('bio_detail', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bio_detail.py')); DT = importlib.util.module_from_spec(sp); sp.loader.exec_module(DT)
skip = getattr(DT, Z + '_skip', lambda m: False)
for m in SRC:
    if m['k'] != 'bake' or skip(m): continue
    kd = KIND.get(m['hex'], 'metal'); d = sorted(m['dim']); bev = 0
    if m['box'] and d[0] > .1 and d[1] > .25: bev = min(.05 if kd in ('fabric', 'plaster') else .022, d[0] * .3)
    if kd in ('rock',) and m['box']: bev = min(.09, d[0] * .3)
    kd = {'plaster2': 'plaster', 'panel': 'gloss'}.get(kd, kd); addmesh(m['p'], m['i'], material(m['c'], kd), bev, not m['box'])
getattr(DT, Z, lambda *a: None)(globals())

# 긴 면을 잘라 질감이 고르게 들어가게 한다
for x in range(-40, 200, 6):
    cut = bmesh.ops.bisect_plane(BM, geom=BM.verts[:] + BM.edges[:] + BM.faces[:], plane_co=(x + .013, 0, 0), plane_no=(1, 0, 0))['geom_cut']
    ed = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
    if ed: bmesh.ops.split_edges(BM, edges=ed)
# 다니는 길에서 절대 안 보이는 면은 지운다
bmesh.ops.triangulate(BM, faces=[f for f in BM.faces if len(f.verts) > 4]); BM.normal_update(); BM.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(BM)
CAM = [V(x, y, z) for x in range(-1, ZL + 4, 5) for y in ((.7, 1.6, 2.4) if Z in ('bus', 'lab') else (.7, 2.2, 5.)) for z in (-ZZ * .85, 0, ZZ * .85)]; kill = []
for f in BM.faces:
    c = f.calc_center_median(); pts = [c] + [c.lerp(v.co, .85) for v in f.verts]; ok = False
    L = sorted(CAM, key=lambda p: abs(p.x - c.x) + random.random() * 14)[:70]
    for cam in L:
        for p in pts:
            d = cam - p
            if d.dot(f.normal) <= 0: continue
            if tree.ray_cast(p + f.normal * .004, d.normalized(), d.length - .02)[0] is None: ok = True; break
        if ok: break
    if not ok: kill.append(f)
n0 = len(BM.faces); bmesh.ops.delete(BM, geom=kill, context='FACES'); print('면', n0, '->', len(BM.faces), round(time.time() - T0), '초', flush=True)
me = bpy.data.meshes.new('bio'); BM.to_mesh(me); ob = bpy.data.objects.new('bio_' + Z, me); S.collection.objects.link(ob)
for m in BM_MATS: me.materials.append(m)

# ---------- 굽는 동안만 있는 것: 빛나는 판, 그림자를 드리우는 것, 조명, 바닥 ----------
def raw(name, m, mat):
    me = bpy.data.meshes.new(name); P = m['p']; me.from_pydata([V(*P[i:i + 3]) for i in range(0, len(P), 3)], [], [m['i'][i:i + 3] for i in range(0, len(m['i']), 3)]); me.materials.append(mat); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
SK = getattr(DT, Z + '_occskip', lambda m: False); far = 60 if Z != 'bus' else 0
for i, m in enumerate(OCC):
    if SK(m) or max(m['dim']) > 60 or (Z == 'bus' and max(m['dim']) > 12 and m['dim'][1] > 3): continue
    lum = sum(m['c']) / 3; raw('occ%d' % i, m, material(m['c'], 'emit3' if m['basic'] and not m['map'] and lum > .35 else 'gloss' if not m['map'] else 'plaster'))
def lamp(p, c, w, r=.25):
    l = bpy.data.lights.new('l', 'POINT'); l.color = c; l.energy = w; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = V(*p); S.collection.objects.link(o)
LS = getattr(DT, Z + '_lamp', lambda l: l)
for l in D['lamps']:
    l = LS(l)
    if l: lamp(l['p'], l['c'], LK * l['s'] ** 2 * l['o'] * l.get('k', 1), min(.6, .1 + l['s'] * .08))
for l in getattr(DT, Z + '_lights', []): lamp(*l)
fo = []
# 바닥에 붙은 차선은 바닥 빛을 구울 때 숨긴다
for i, m in enumerate(FLOOR):
    x0, x1 = min(m['p'][0::3]), max(m['p'][0::3]); z0, z1 = min(m['p'][2::3]), max(m['p'][2::3]); y = m['p'][1]
    me2 = bpy.data.meshes.new('floor'); me2.from_pydata([V(x0, y, z1), V(x1, y, z1), V(x1, y, z0), V(x0, y, z0)], [], [(0, 1, 2, 3)]); uv = me2.uv_layers.new(name='UVMap'); [setattr(uv.data[k], 'uv', u) for k, u in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
    fm = bpy.data.materials.new('floorw'); w = N(fm); w.b.inputs['Base Color'].default_value = (.55, .55, .55, 1); w.b.inputs['Roughness'].default_value = 1; me2.materials.append(fm); o = bpy.data.objects.new('floor', me2); S.collection.objects.link(o); fo.append(o)

# ---------- 굽기 ----------
def sel(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def target(mats, im):
    for m in mats: t = m.node_tree; nd = t.nodes.get('BAKE') or t.nodes.new('ShaderNodeTexImage'); nd.name = 'BAKE'; nd.image = im; t.nodes.active = nd
S.render.bake.margin = 6
uv = me.uv_layers.new(name='UVMap'); sel(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
# 멀리 있는 면은 작게
uv = me.uv_layers['UVMap'].data
for p in me.polygons:
    c = p.center; far_ = max(0, abs(c.y) - ZZ - 1.5) + max(0, c.z - 4.5) * .8 + max(0, -c.x - 3, c.x - ZL - 2) * .5; k = 1 / (1 + far_ * .16); k = 1 if k > .8 else .6 if k > .5 else .36 if k > .28 else .2
    for li in p.loop_indices: uv[li].uv = uv[li].uv * k
sel(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', margin_method='ADD', margin=1.6 / SIZE); bpy.ops.object.mode_set(mode='OBJECT')
im = bpy.data.images.new('bio_' + Z, SIZE, SIZE); im.colorspace_settings.name = 'sRGB'; target(BM_MATS, im); print('펼치기 끝', round(time.time() - T0), flush=True)
sel(ob); bpy.ops.object.bake(type='COMBINED'); print('맵 굽기 끝', round(time.time() - T0), flush=True)
im.filepath_raw = os.path.join(DIR, 'bio-%s.png' % Z); im.file_format = 'PNG'; im.save()
for i, o in enumerate(fo):
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().z < .012 and f.normal.z > .9], context='FACES'); fm_ = bpy.data.meshes.new('nf'); b.to_mesh(fm_); b.free()
    for m in me.materials: fm_.materials.append(m)
    ob.hide_render = True; o2 = bpy.data.objects.new('nf', fm_); S.collection.objects.link(o2)
    fi = bpy.data.images.new('floor', 2048 if Z != 'bus' else 1024, 256, float_buffer=True); target([o.data.materials[0]], fi); sel(o); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
    import numpy as np
    a = np.array(fi.pixels[:]).reshape(-1, 4); a[:, :3] = np.clip(a[:, :3] / 2, 0, 1) ** (1 / 2.2); a[:, 3] = 1; o8 = bpy.data.images.new('f8', fi.size[0], fi.size[1]); o8.colorspace_settings.name = 'Non-Color'; o8.pixels = a.ravel().tolist(); o8.filepath_raw = os.path.join(DIR, 'bio-%s-floor.png' % Z); o8.file_format = 'PNG'; o8.save()

# ---------- 내보내기: x 방향으로 나눠 화면 밖은 안 그린다 ----------
km = bpy.data.materials.new('bio_' + Z); km.use_nodes = True; t = km.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; km.node_tree.links.new(t.outputs[0], km.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
me.materials.clear(); me.materials.append(km)
for p in me.polygons: p.material_index = 0
STEP = 24; b2 = bmesh.new(); b2.from_mesh(me); parts = []
for i in range(-2, 9):
    q = b2.copy(); q.faces.ensure_lookup_table(); bmesh.ops.delete(q, geom=[f for f in q.faces if math.floor(f.calc_center_median().x / STEP) != i], context='FACES')
    if len(q.faces): mm = bpy.data.meshes.new('b'); q.to_mesh(mm); mm.materials.append(km); o = bpy.data.objects.new('Bio%s%d' % (Z.capitalize(), i + 2), mm); S.collection.objects.link(o); parts.append(o)
    q.free()
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
f = os.path.join(DIR, 'bio-%s.glb' % Z); bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_image_format='WEBP', export_image_quality=84, export_animations=False, export_normals=True)
print('완성', Z, '조각', len(parts), '면', len(me.polygons), 'KB', os.path.getsize(f) // 1024, round(time.time() - T0), '초')

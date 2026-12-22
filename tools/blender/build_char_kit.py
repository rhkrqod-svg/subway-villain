"""캐릭터 부위(GLB)를 조각하는 Blender 스크립트. 부드럽게 이어 붙인 거리장(SDF)을 메시로 바꾸고 면 수를 줄인다.

실행: blender -b -P tools/blender/build_char_kit.py -- <출력폴더>
좌표는 게임과 같다(x 좌우, y 위, z 앞). 좌우가 다른 부위는 x가 +인 쪽을 만들고 게임에서 뒤집어 쓴다.
색과 관절, 동작은 게임(makeRig)이 정하고 여기서는 모양만 만든다. 실제 인물을 닮게 만들지 않는다.
"""
import bpy, sys, os, math
import numpy as np, openvdb
from mathutils import kdtree
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1:][0]); S = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
PI = math.pi; OBJ = []

# ---------- 거리장 ----------
def ell(p, c, r):
    q = [(p[i] - c[i]) / r[i] for i in range(3)]; k0 = np.sqrt(sum(a * a for a in q)); k1 = np.sqrt(sum((a / r[i]) ** 2 for i, a in enumerate(q))) + 1e-9
    return k0 * (k0 - 1) / k1
def cap(p, a, b, r1, r2=None):
    r2 = r1 if r2 is None else r2; ab = [b[i] - a[i] for i in range(3)]; L = sum(q * q for q in ab) + 1e-12
    t = np.clip(sum((p[i] - a[i]) * ab[i] for i in range(3)) / L, 0, 1)
    return np.sqrt(sum((p[i] - a[i] - ab[i] * t) ** 2 for i in range(3))) - (r1 + (r2 - r1) * t)
def box(p, c, h, r):
    q = [np.abs(p[i] - c[i]) - h[i] + r for i in range(3)]
    return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
def su(a, b, k=.02): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def ss(a, b, k=.01): return -su(-a, b, k)                          # a에서 b를 파낸다
def si(a, b, k=.01): return -su(-a, -b, k)                         # 겹치는 부분만
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def path(p, pts, rs, k=.006):
    d = None
    for i in range(len(pts) - 1): c = cap(p, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = c if d is None else su(d, c, k)
    return d

def make(name, f, lo, hi, tris, vox=.004, smooth=1):
    ax = [np.arange(lo[i] - 3 * vox, hi[i] + 4 * vox, vox) for i in range(3)]
    p = np.meshgrid(*ax, indexing='ij'); d = f(p).astype(np.float32)
    g = openvdb.FloatGrid(1.0); g.copyFromArray(np.clip(d / vox, -4, 4).astype(np.float32)); pts, tr, qd = g.convertToPolygons(0.0, 0.0)
    v = pts * vox + np.array([a[0] for a in ax]); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], [list(map(int, q)) for q in qd] + [list(map(int, q)) for q in tr]); me.update()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    if smooth: m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = smooth; bpy.ops.object.modifier_apply(modifier='s')
    kd = kdtree.KDTree(len(me.vertices)); hn = [v.normal.copy() for v in me.vertices]   # 줄이기 전의 매끈한 음영을 옮긴다
    for i, v in enumerate(me.vertices): kd.insert(v.co, i)
    kd.balance(); n = sum(len(q.vertices) - 2 for q in me.polygons); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / n); bpy.ops.object.modifier_apply(modifier='d')
    for q in o.data.polygons: q.use_smooth = True
    N = []
    for v in o.data.vertices:
        q = sum((hn[i] for _, i, _ in kd.find_n(v.co, 7)), v.normal * 0); N.append((q if q.length > .5 else v.normal).normalized())
    o.data.normals_split_custom_set_from_vertices(N); OBJ.append(o); print('PART', name, len(o.data.polygons), flush=True)

# ---------- 얼굴 (원점 = 머리 가운데) ----------
def head(p):
    x, y, z = p; ax = np.abs(x); q = (ax, y, z)
    d = su(ell(p, (0, .02, -.008), (.161, .158, .155)), ell(p, (0, -.07, .02), (.114, .104, .124)), .055)
    d = su(d, ell(q, (.07, -.045, .083), (.05, .042, .046)), .03); d = su(d, ell(p, (0, -.146, .083), (.04, .03, .036)), .03)
    d = su(d, cap(q, (0, .052, .122), (.075, .056, .098), .026), .03); d = ss(d, ell(q, (.062, .012, .176), (.036, .026, .026)), .018)
    d = su(d, ell(p, (0, -.083, .134), (.028, .012, .014)), .015)     # 입술 자리
    return su(d, cap(p, (0, -.12, -.03), (0, -.19, -.02), .055), .03)
make('Head', head, (-.18, -.25, -.18), (.18, .19, .19), 760)
make('Mask', lambda p: si(su(head(p), ell(p, (0, -.03, .155), (.03, .04, .03)), .02) - .009, np.maximum(p[1] + .012 - .25 * np.maximum(.1 - p[2], 0), -p[2] - .03), .008), (-.18, -.2, -.05), (.18, .03, .21), 300)
make('Beard', lambda p: ss(si(head(p) - .012 - .003 * np.sin(p[0] * 160), np.maximum(p[1] + .05 - .5 * np.maximum(np.abs(p[0]) - .06, 0), np.maximum(-p[2] - .0, -p[1] - .185)), .008), ell(p, (0, -.078, .16), (.036, .013, .05)), .006), (-.18, -.21, -.03), (.18, .02, .2), 340)
make('Nose', lambda p: su(cap(p, (0, .045, -.016), (0, .002, .006), .007, .0135), ell((np.abs(p[0]), p[1], p[2]), (.012, -.006, -.002), (.0095, .008, .01)), .008), (-.03, -.03, -.04), (.03, .06, .03), 130, .0022)
make('Ear', lambda p: ss(su(ell(p, (0, .006, 0), (.017, .037, .026)), ell(p, (-.003, -.026, .004), (.012, .016, .013)), .012), ell(p, (.016, .006, .006), (.011, .024, .014)), .006), (-.03, -.05, -.04), (.03, .05, .04), 150, .0025)
make('Eye', lambda p: su(ell(p, (0, -.002, 0), (.0225, .03, .0135)), path(p, [(-.022, .021, .003), (.004, .029, .004), (.031, .017, -.005)], [.004, .0062, .0035]), .005), (-.03, -.04, -.02), (.04, .04, .02), 130, .002)
make('Brow', lambda p: path(p, [(-.031, -.003, .002), (0, .005, .003), (.036, -.003, -.01)], [.0085, .0098, .0045]), (-.05, -.02, -.03), (.05, .02, .02), 70, .002)
make('Mouth', lambda p: path(p, [(-.026, .003, -.003), (0, -.003, .002), (.026, .004, -.003)], [.0035, .0055, .0035]), (-.04, -.02, -.02), (.04, .02, .02), 60, .0016)
make('MouthA', lambda p: path(p, [(-.031, -.007, -.004), (-.012, .004, .002), (.012, .004, .002), (.031, -.007, -.004)], [.0045, .0065, .0065, .0045]), (-.04, -.02, -.02), (.04, .02, .02), 70, .0016)

# ---------- 머리카락 (원점 = 머리 가운데) ----------
def scalp(az, el, r=1.0, c=(0, .02, -.01), R=(.172, .172, .168)):
    a, e = math.radians(az), math.radians(el); return (c[0] + R[0] * r * math.cos(e) * math.sin(a), c[1] + R[1] * r * math.sin(e), c[2] + R[2] * r * math.cos(e) * math.cos(a))
def shell(p, top=.178, front=.088, back=-.105, side=-.03, fade=0):
    x, y, z = p; ax = np.abs(x); az = np.arctan2(x, z + .01)
    d = ell(p, (0, .024, -.012), (.1735, top - .024 + .006, .17)) + .0022 * np.sin(az * 26 + y * 18) * sm(-.02, .1, y)
    h = np.interp(z, [-.16, -.07, -.045, -.03, .03, .05, .085, .12, .16], [back, back + .005, side - .02, .045, .05, side, .05, front, front]); d = si(d, h - y, .008)
    return d
def strands(p, d, L, k=.01):
    for az0, el0, az1, el1, r0, r1, lift in L:
        m = ((az0 + az1) / 2, (el0 + el1) / 2 + 4); d = su(d, path(p, [scalp(az0, el0, .97), scalp(*m, 1.0 + lift), scalp(az1, el1, .985 + lift * .4)], [r0, (r0 + r1) / 2 + .004, r1]), k)
    return d
def hairA(p):                                                       # 옆으로 넘긴 앞머리
    L = [(-38, 66, -58 + i * 15, 27 + 5 * math.sin(i * 1.9) - (4 if i > 5 else 0), .026, .008, .045) for i in range(8)] + [(-50, 60, -72, 18, .022, .008, .02), (30, 70, 74, 16, .024, .008, .03)]
    L += [(a, 78, a * 1.05, 30, .026, .012, .03) for a in (100, 130, 160, 190, 220, 250)]
    return strands(p, shell(p), L)
def hairB(p):                                                       # 짧고 삐죽한 머리
    L = []
    for i in range(34): a = i * 137.5; e = 28 + 58 * ((i * .618) % 1); L.append((a, e, a + 16, e - 15, .024, .006, .10))
    L += [(-40 + i * 16, 58, -46 + i * 17, 28 + (i % 2) * 5, .022, .006, .05) for i in range(6)]
    return strands(p, shell(p, .176, .098), L, .008)
def hairC(p):                                                       # 가르마 탄 머리
    L = []
    for s in (-1, 1): L += [(s * 6, 72, s * (16 + i * 13), 34 - i * 5, .026, .009, .05 - i * .004) for i in range(5)] + [(s * 40, 74, s * 88, 14, .026, .01, .03)]
    L += [(a, 78, a, 22, .026, .012, .025) for a in (110, 140, 170, 190, 220, 250)]
    return strands(p, shell(p, .178, .1), L)
for n, f in (('HairA', hairA), ('HairB', hairB), ('HairC', hairC)): make(n, f, (-.22, -.13, -.22), (.22, .23, .23), 720)
make('HairU', lambda p: si(shell(p, .165, .05, -.1), p[1] - .075, .01), (-.19, -.13, -.19), (.19, .1, .19), 360)   # 모자 아래 옆·뒷머리
def curl(p):
    d = ell(p, (0, 0, 0), (.06, .058, .06))
    for i in range(12): a = i * 2.4; e = math.asin(1 - 2 * (i + .5) / 12); d = su(d, ell(p, (.05 * math.cos(e) * math.cos(a), .05 * math.sin(e), .05 * math.cos(e) * math.sin(a)), (.029, .029, .029)), .007)
    return d
make('Curl', curl, (-.09, -.09, -.09), (.09, .09, .09), 260)

# ---------- 모자 ----------
def capc(p):
    x, y, z = p; a = np.arctan2(x, z); seam = np.abs(((a / (PI / 3) + .5) % 1) - .5) * np.sqrt(x * x + z * z) * PI / 3
    d = ell(p, (0, -.004, 0), (.186, .188, .19)) + .0035 * np.exp(-(seam / .005) ** 2) - .0035 * sm(.028, .018, y)
    return su(si(d, -y - .006, .006), ell(p, (0, .186, 0), (.018, .009, .018)), .004)
make('Cap', capc, (-.2, -.02, -.2), (.2, .2, .2), 640)
make('Brim', lambda p: si(np.abs(p[1] + .75 * p[0] ** 2 + .05 * (p[2] + .1)) - .0065, (np.sqrt((p[0] / .128) ** 2 + (p[2] / .118) ** 2) - 1) * .118, .005), (-.14, -.03, -.13), (.14, .02, .13), 260, .003)
make('Bucket', lambda p: si(ell(p, (0, -.03, 0), (.194, .21, .19)) - .004 * sm(.045, .035, p[1]) + .003 * np.exp(-((p[1] - .12) / .006) ** 2), box(p, (0, .06, 0), (.3, .085, .3), .02), .03), (-.21, -.04, -.21), (.21, .16, .21), 420)
def brimb(p):
    r = np.sqrt(p[0] ** 2 + p[2] ** 2); a = np.arctan2(p[0], p[2]); return si(np.abs(p[1] + .32 * (r - .17) - .008 * np.sin(3 * a) * sm(.18, .27, r)) - .0075, np.maximum(r - .28, .14 - r), .006)
make('BrimB', brimb, (-.29, -.06, -.29), (.29, .03, .29), 460)

# ---------- 몸 ----------
def fold(p, amp, f, ph=0): x, y, z = p; return amp * np.sin(f * (y + .35 * x * np.sign(z + 1e-6)) + 1.7 * np.sin(18 * x + ph) + ph)
def chest(p):
    x, y, z = p; q = (np.abs(x), y, z)
    d = ell(p, (0, 0, 0), (.212, .168, .149)); d = su(d, cap(q, (.06, .085, -.01), (.185, .068, -.005), .066, .068), .045); d = su(d, cap(q, (.02, .15, -.02), (.15, .1, -.015), .035, .045), .04)
    d = su(d, ell(q, (.08, .03, .095), (.085, .07, .05)), .035); d = su(d, ell(q, (.1, .03, -.09), (.09, .1, .055)), .035)
    d = su(d, cap(p, (0, .13, -.004), (0, .163, 0), .078, .074), .02)                       # 옷깃
    d += .0035 * np.exp(-((np.abs(x) - .13 - .3 * y) / .02) ** 2) * sm(.06, -.08, y) * np.sin(y * 70)
    return d
make('Chest', chest, (-.27, -.18, -.17), (.27, .18, .17), 820)
def waist(p):
    x, y, z = p; t = (y + .15) / .3; rx = .166 + .026 * t + .012 * np.exp(-((y + .105) / .03) ** 2); r = np.sqrt(x * x + (z / .75) ** 2); d = (r - rx) * .82
    d += .0042 * np.sin(58 * y + 2.2 * np.sin(np.arctan2(x, z) * 3) + 1) * sm(.09, -.02, y); return si(d, np.abs(y) - .15, .006)
make('Vest', lambda p: ss(si(chest(p) - .013, np.maximum(np.abs(p[0]) - .165 - .12 * np.maximum(.02 - p[1], 0), np.maximum(p[1] - .14, -p[1] - .16)), .008), np.maximum(np.maximum(np.abs(p[0]) - .008 - .42 * np.maximum(p[1], 0), -p[2]), -p[1] - .2), .006), (-.24, -.18, -.19), (.24, .16, .2), 560)
make('VestW', lambda p: ss(si(waist(p) - .015, np.maximum(-p[1] - .115, p[1] - .15), .008), np.maximum(np.abs(p[0]) - .007, -p[2]), .005), (-.23, -.14, -.19), (.23, .17, .19), 400)
make('Jumper', lambda p: ss(chest(p) - .017, np.maximum(np.maximum(np.abs(p[0]) - .01 - .5 * np.maximum(p[1] - .0, 0), -p[2]), -p[1] - .03), .006), (-.29, -.2, -.19), (.29, .2, .2), 760)
make('Waist', waist, (-.21, -.16, -.17), (.21, .16, .17), 420)
def hips(p):
    q = (np.abs(p[0]), p[1], p[2]); d = su(ell(p, (0, .01, 0), (.17, .115, .126)), cap(q, (.086, -.015, 0), (.092, -.065, .002), .092, .092), .03); d = su(d, ell(q, (.075, -.02, -.075), (.075, .07, .06)), .03)
    return d + fold(p, .0028, 60) * sm(.02, -.06, p[1])
make('Hips', hips, (-.2, -.17, -.16), (.2, .14, .15), 420)
make('Delt', lambda p: su(ell(p, (0, .002, 0), (.079, .08, .079)), ell(p, (.012, -.03, 0), (.07, .07, .072)), .02), (-.09, -.11, -.09), (.1, .09, .09), 180)
def tube(p, L, r0, r1, f=None):
    y = p[1]; t = np.clip(-y / L, 0, 1); d = np.sqrt(p[0] ** 2 + p[2] ** 2) - (r0 + (r1 - r0) * t)
    if f is not None: d = d - f(p, t)
    return si(d * .95, np.maximum(y - .004, -L - y), .008)
az = lambda p: np.arctan2(p[0], p[2])
make('UpperArm', lambda p: tube(p, .255, .07, .057, lambda p, t: .0045 * np.sin(t * 34 + 1.6 * np.sin(az(p) * 2)) * sm(.45, .85, t) + .005 * np.exp(-((t - .4) / .2) ** 2)), (-.09, -.27, -.09), (.09, .01, .09), 230)
make('ForeS', lambda p: tube(p, .222, .058, .044, lambda p, t: .0042 * np.sin(t * 30 + 1.8 * np.sin(az(p) * 2 + 1)) * sm(.5, .2, t) + .006 * sm(.86, .885, t)), (-.08, -.24, -.08), (.08, .01, .08), 230, .0035)
make('ForeB', lambda p: su(tube(p, .225, .052, .036), ell(p, (.008, -.07, .0), (.05, .075, .05)), .03), (-.08, -.24, -.08), (.08, .02, .08), 160)
make('Thigh', lambda p: tube(p, .365, .1, .078, lambda p, t: .005 * np.sin(t * 26 + 1.9 * np.sin(az(p) * 2)) * (sm(.35, .05, t) + sm(.7, .95, t)) + .006 * np.exp(-((t - .35) / .25) ** 2)), (-.12, -.38, -.12), (.12, .01, .12), 280)
make('ShinP', lambda p: tube(p, .345, .076, .063, lambda p, t: .006 * np.exp(-((t - .28) / .2) ** 2) * (np.cos(az(p)) < 0) + .0055 * np.sin(t * 46 + 1.8 * np.sin(az(p) * 2 + 1)) * sm(.6, .85, t) * sm(1, .95, t) + .007 * sm(.9, 1, t)), (-.1, -.36, -.1), (.1, .01, .1), 300)
make('ShinB', lambda p: su(tube(p, .345, .066, .042), ell(p, (0, -.1, -.022), (.058, .1, .052)), .03), (-.1, -.36, -.1), (.1, .02, .1), 180)
make('Neck', lambda p: su(tube(p, .09, .054, .06), cap(p, (0, -.03, .03), (0, -.045, .034), .024), .02), (-.08, -.1, -.08), (.08, .01, .08), 90)

# ---------- 손: 앞(z)으로 뻗은 물건을 쥔 주먹. x+가 손등 ----------
def fist(p, k=1.13):
    p = [a / k for a in p]; d = box(p, (.016, .002, 0), (.017, .034, .038), .014); d = su(d, cap(p, (.002, .052, 0), (.004, .022, 0), .034, .034), .02); F = None
    for i in range(4):
        z = -.0345 + .023 * i; e = [0, .003, .003, 0][i]; f = path(p, [(.016, -.03 - e, z), (-.016, -.037 - e, z), (-.034 - e, -.014, z), (-.018, .006, z)], [.013, .0135, .013, .0115], .004); F = f if F is None else np.minimum(F, f)
    d = su(d, F, .007); return su(d, path(p, [(.006, .022, .036), (-.016, .008, .054), (-.034, -.012, .046)], [.0155, .0145, .012], .006), .005) * k
make('Fist', fist, (-.075, -.085, -.075), (.06, .1, .085), 460, .0028, 0)
make('Glove', lambda p: su(fist(p, 1.32), si(np.abs(np.sqrt(p[0] ** 2 + p[2] ** 2) - .045) - .012, np.abs(p[1] - .062) - .018, .006), .006), (-.085, -.09, -.085), (.075, .1, .1), 460, .003, 0)

# ---------- 신발 (원점 = 발등 가운데, 앞이 +z) ----------
def plan(p, g=0):
    z = p[2]; w = np.interp(z, [-.13, -.085, -.02, .05, .1, .135], [.03, .046, .046, .058, .054, .02]) + g; cx = .006 * sm(-.05, .1, z)
    a = np.sqrt((p[0] - cx) ** 2 + np.maximum(np.abs(z - .005) - .085, 0) ** 2 * .75) - w; return a * .9
def shoe(p):
    x, y, z = p; q = (np.abs(x), y, z)
    d = su(ell(p, (.005, -.03, .07), (.056, .043, .066)), ell(p, (0, -.022, -.068), (.047, .056, .05)), .03); d = su(d, cap(p, (0, .022, -.045), (.003, -.022, .045), .046, .038), .03); d = su(d, cap(p, (0, .05, -.05), (0, .03, -.05), .05, .049), .02)
    d = si(d, -y - .052, .006); d = su(d, np.maximum(plan(p), np.abs(y + .045) - .012), .008)
    for i in range(3): zz = .0 + i * .021; d = su(d, cap(q, (0, .021 - i * .0095, zz), (.024, .012 - i * .0085, zz - .003), .0042), .003)
    return d
make('Shoe', shoe, (-.08, -.075, -.14), (.08, .1, .16), 460, .0035)
make('Sole', lambda p: si(plan(p, .005), np.abs(p[1]) - .0125, .005), (-.09, -.03, -.16), (.09, .03, .17), 150, .004)

# ---------- 옷과 가방 ----------
def flare(p, h, r0, r1, n, amp, slit=0):
    x, y, z = p; t = np.clip(.5 - y / h, 0, 1); a = np.arctan2(x, z); r = np.sqrt(x * x + (z / .9) ** 2); d = (r - (r0 + (r1 - r0) * t ** .9) - amp * t * np.cos(a * n)) * .8; d = si(d, np.abs(y) - h / 2, .008)
    return ss(d, np.maximum(np.abs(x) - .004 - slit * t, -z), .01) if slit else d
make('Skirt', lambda p: flare(p, .42, .178, .3, 14, .014), (-.34, -.22, -.32), (.34, .22, .32), 700, .006)
make('Coat', lambda p: flare(p, .66, .198, .275, 7, .016, .05), (-.32, -.34, -.3), (.32, .34, .3), 760, .007)
def pack(p):
    d = box(p, (0, 0, 0), (.14, .165, .078), .05); d += .003 * np.exp(-((p[1] - .07) / .005) ** 2) + .0025 * np.exp(-((np.abs(p[0]) - .115) / .004) ** 2)
    return su(d, path(p, [(-.03, .16, .02), (-.022, .19, .02), (.022, .19, .02), (.03, .16, .02)], [.009] * 4), .004)
make('Pack', pack, (-.16, -.18, -.1), (.16, .21, .1), 420)
make('Tie', lambda p: si(np.maximum(np.abs(p[0]) - np.interp(p[1], [-.125, -.09, .11], [0, .03, .0135]), np.abs(p[1]) - .125) * .9, np.abs(p[2] - .004 * np.cos(p[0] * 60)) - .0065, .004), (-.04, -.13, -.02), (.04, .13, .02), 90, .003)
make('Knot', lambda p: si((np.abs(p[0]) - np.interp(p[1], [-.022, .022], [.013, .025])) * .9, box(p, (0, 0, 0), (.04, .022, .014), .008), .006), (-.04, -.03, -.025), (.04, .03, .025), 70, .0025)
def collar(p):
    x, y, z = p; r = np.sqrt(x * x + z * z); d = si(np.abs(r - .08 - .5 * (.03 - y) * sm(-.02, .06, z)) - .0075, np.abs(y - .012 * sm(.0, -.08, z)) - .028, .006); return ss(d, np.maximum(np.abs(x) - .012 - .6 * np.maximum(.03 - y, 0) * .5, -z), .004)
make('Collar', collar, (-.13, -.05, -.12), (.13, .06, .14), 260, .0035)
make('Lens', lambda p: box(p, (0, -.003, 0), (.043, .029, .0105), .0105) + .5 * np.maximum(-p[1] - .012, 0) * (np.abs(p[0]) > .02), (-.05, -.04, -.02), (.05, .04, .02), 110, .0025)

bpy.ops.object.select_all(action='SELECT'); f = os.path.join(OUT, 'char-kit.glb')
bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_texcoords=False, export_materials='NONE', export_animations=False)
print('SIZE', os.path.getsize(f), 'TRIS', sum(len(o.data.polygons) for o in OBJ))

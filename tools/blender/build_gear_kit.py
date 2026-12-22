"""자르반 갑옷·왕관·투구·검, 진압 장갑차, 변신 로봇(칠호)을 만드는 Blender 스크립트 -> models/gear-kit.glb

실행: blender -b --factory-startup -P tools/blender/build_gear_kit.py -- models/people-m.glb <출력폴더>
갑옷은 people-m.glb의 옷 표면을 재어 그 위에 판을 얹으므로 몸을 바꾸면 다시 만든다.
좌표는 게임과 같다(x 왼손쪽, y 위, z 앞). 부품 이름은 "묶음_재질"이고 색은 게임이 넣는다. 꼭짓점 색에는 구석 그늘(AO)이 들어간다.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SRC, OUT = [os.path.abspath(p) for p in sys.argv[sys.argv.index('--') + 1:][:2]]; pi = math.pi; random.seed(7)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=SRC); V, F, HV = [], [], []
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    P = [o.matrix_world @ v.co for v in o.data.vertices]; P = [Vector((p.x, p.z, -p.y)) for p in P]
    if o.name.startswith(('mTop', 'mPants')): b = len(V); V += P; F += [[b + i for i in p.vertices] for p in o.data.polygons]
    if o.name.startswith(('mHead', 'mHairU')): HV += P
def tree(ok): return BVHTree.FromPolygons(V, [f for f in F if all(ok(V[i]) for i in f)])
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
TOR = tree(lambda p: abs(p.x) < .2 and p.y > .8); LEG = tree(lambda p: p.x > -.01 and p.y < .95); ARM = tree(lambda p: p.x > .15)
A = dict(Arm=(.185, 1.34, -.015), Fore=(.295, 1.085, -.003), Hand=(.378, .88, .07), Thigh=(.09, .87, .01), Shin=(.132, .485, -.008), Foot=(.17, .08, -.055))
PART = {}                                                            # 이름 -> [(꼭짓점, 면)]
def new(vs, fs): m = bpy.data.meshes.new('m'); m.from_pydata([tuple(v) for v in vs], [], fs); m.update(); o = bpy.data.objects.new('m', m); bpy.context.collection.objects.link(o); return o
def outward(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def bake(o, name, mirror=None, xf=None):
    if name[0] == 'J' and not name.startswith(('JSw', 'JCr')): m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .42                       # 게임에서 가볍게
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); m = e.to_mesh(); vs = [(xf or Matrix()) @ v.co for v in m.vertices]; fs = [list(t.vertices) for t in m.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o)
    if xf and xf.determinant() < 0: fs = [f[::-1] for f in fs]
    PART.setdefault(name, []).append((vs, fs))
    if mirror: PART.setdefault(mirror, []).append(([Vector((-v.x, v.y, v.z)) for v in vs], [f[::-1] for f in fs]))
def mods(o, th=0, bev=0, seg=2):
    if th: m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = th; m.offset = 1; m.use_even_offset = False
    if bev: m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(38)
    return o
g2 = lambda x, s: math.exp(-(x / s) ** 2)

# ---------- 갑옷: 축에서 바깥으로 광선을 쏴 옷 표면을 재고 그 위에 판을 얹는다 ----------
def plate(name, tr, a, b, u0, u1, t0, t1, off, front=(0, 0, 1), th=.006, nu=12, nt=26, bev=.0025, mirror=None, smooth=6):
    a, b = Vector(a), Vector(b); d = b - a; dn = d.normalized(); f = Vector(front); f = (f - dn * f.dot(dn)).normalized(); s = Vector((1, 0, 0)); s = (s - dn * s.dot(dn) - f * s.dot(f)).normalized(); T = [t0 + (t1 - t0) * j / nt for j in range(nt + 1)]; ring = abs(t1 - t0 - 2 * pi) < 1e-3
    fu = lambda q, t: q(t) if callable(q) else q; R = []; D = []
    for i in range(nu + 1):
        row = []; dr = []
        for t in T:
            u = fu(u0, t) + (fu(u1, t) - fu(u0, t)) * i / nu; c = a + d * u; v = f * math.cos(t) + s * math.sin(t); h = tr.ray_cast(c, v, .4); row.append(h[3] if h[0] is not None else None); dr.append((c, v, i / nu, t))
        R.append(row); D.append(dr)
    ok = [r for row in R for r in row if r]; md = sorted(ok)[len(ok) // 2] if ok else .08; R = [[min(r, md * 1.7) if r else md for r in row] for row in R]
    for _ in range(smooth):
        Q = [r[:] for r in R]
        for i in range(nu + 1):
            for j in range(nt + 1):
                n = [R[max(0, i - 1)][j], R[min(nu, i + 1)][j], R[i][(j - 1) % nt if ring else max(0, j - 1)], R[i][(j + 1) % nt if ring else min(nt, j + 1)]]; Q[i][j] = max(R[i][j] * .98, .4 * R[i][j] + .15 * sum(n))
        R = Q
    m = nt if ring else nt + 1; vs = [D[i][j][0] + D[i][j][1] * (R[i][j] + (off(D[i][j][2], D[i][j][3]) if callable(off) else off)) for i in range(nu + 1) for j in range(m)]
    fs = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(nu) for j in range(nt)]
    o = new(vs, fs); q = o.data.polygons[(nu // 2) * nt + nt // 2]
    if q.normal.dot(D[nu // 2][nt // 2][1]) < 0: o.data.flip_normals()
    bake(mods(o, th, bev), name, mirror)
Y0, Y1 = (0, .8, -.01), (0, 1.5, -.01); yu = lambda y: (y - .8) / .7
hole = lambda t: max(0, min(1, (abs(t) - .62) / .5))
top = lambda t: yu(1.372 + .035 * min(1, abs(t) / .55) - .17 * hole(t) ** 1.5); btop = lambda t: yu(1.405 - .165 * hole(t) ** 1.5)
low = lambda t: yu(1.075 - .03 * g2(t, .5))
chest = lambda u, t: .013 + .02 * g2(t, .42) * math.sin(pi * min(1, u * 1.15)) + .008 * g2(t, .05) + .01 * g2(u, .12)
plate('JCh_main', TOR, Y0, Y1, low, top, -1.36, 1.36, chest, nu=20, nt=44); plate('JCh_main', TOR, Y0, Y1, low, btop, -1.36, 1.36, lambda u, t: .014 + .008 * g2(u, .12), front=(0, 0, -1), nu=16, nt=32)
rim = lambda a, b: (lambda t: a(t) + b)
for lo, hi, fr, of in ((rim(low, -.004), rim(low, .026), (0, 0, 1), lambda u, t: chest(u * .06, t) + .004), (rim(top, -.024), rim(top, .003), (0, 0, 1), lambda u, t: chest(.93 + u * .07, t) + .004), (rim(low, -.004), rim(low, .026), (0, 0, -1), .026), (rim(btop, -.024), rim(btop, .003), (0, 0, -1), .019)): plate('JCh_trim', TOR, Y0, Y1, lo, hi, -1.38, 1.38, of, front=fr, nu=2, nt=44, bev=.002)
for sd in (1, -1): plate('JCh_trim', TOR, Y0, Y1, yu(1.13), yu(1.2), sd * 1.33, sd * 1.86, .022, nu=2, nt=6, th=.008)      # 옆구리 끈
plate('JCh_trim', TOR, Y0, Y1, yu(1.4), yu(1.462), 0, 2 * pi, lambda u, t: .012 + .018 * u, nu=3, nt=28, smooth=12)              # 목가리개
def orn(name, pts, z, th, y0):                                      # 앞판 장식: 옷 표면 앞에 얹는다
    n = len(pts); o = outward(new([(x, y, z_) for z_ in (0, th) for x, y in pts], [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)])); bake(mods(o, 0, .003), name, xf=Matrix.Translation((0, y0, z)))
def front_z(y, x=0, t=TOR): h = t.ray_cast(Vector((x, y, 1)), Vector((0, 0, -1))); return h[0].z if h[0] else .1
def gem(name, c, r, sq=.6, seg=10):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=6, radius=r); o = new([], []); bm.to_mesh(o.data); bm.free(); bake(o, name, xf=Matrix.Translation(c) @ Matrix.Diagonal((1, 1, sq, 1)))
fz = front_z(1.25) + .05; W = [(0, .095), (.018, .045), (.075, .072), (.05, .02), (.085, -.012), (.03, -.02), (0, -.085), (-.03, -.02), (-.085, -.012), (-.05, .02), (-.075, .072), (-.018, .045)]; orn('JChX_trim', W, fz, .012, 1.255); gem('JChX_gem', (0, 1.262, fz + .012), .021)
for y0, y1, o0 in ((1.02, 1.082, .012), (.965, 1.03, .016)):
    for fr in ((0, 0, 1), (0, 0, -1)): plate('JSp_main', TOR, Y0, Y1, yu(y0), yu(y1), -1.62, 1.62, lambda u, t: o0 + .006 * (1 - u) + .004 * g2(t, .06), front=fr, nu=3, nt=36)
for y0, y1, o0 in ((.905, .975, .02), (.845, .918, .032)):          # 허리 아래 치마 판
    plate('JHi_main', TOR, Y0, Y1, yu(y0), yu(y1), 0, 2 * pi, lambda u, t: o0 + .024 * (1 - u) ** 1.4, nu=4, nt=44, smooth=10)
plate('JHi_trim', TOR, Y0, Y1, yu(.965), yu(.995), 0, 2 * pi, .026, nu=2, nt=44, smooth=10)
hz = front_z(.95) + .066; orn('JHiX_trim', [(0, .045), (.045, .02), (.045, -.02), (0, -.045), (-.045, -.02), (-.045, .02)], hz - .012, .014, .955); gem('JHiX_gem', (0, .955, hz + .003), .018)
def limb(j, k, *r, **q): plate(j, r[0], A[k[0]], A[k[1]], *r[1:], mirror=j.replace('L_', 'R_'), **q)
TS = ('Thigh', 'Shin'); SF = ('Shin', 'Foot'); AF = ('Arm', 'Fore'); FH = ('Fore', 'Hand')
limb('JThL_main', TS, LEG, .2, .8, -1.5, 2.1, lambda u, t: .014 + .012 * g2(u, .16) + .006 * g2(t, .06), nu=12, nt=30); limb('JThL_main', TS, LEG, .03, .33, -.75, 1.75, lambda u, t: .034 + .012 * u, nu=6, nt=22)
limb('JThL_trim', TS, LEG, .3, .345, -.78, 1.78, .052, nu=2, nt=22); limb('JThL_trim', TS, LEG, .765, .81, -1.5, 2.1, .02, nu=2, nt=28)
limb('JShL_main', SF, LEG, .14, .84, -2.0, 2.0, lambda u, t: .013 + .02 * g2(u - 1, .2) + .009 * g2(t, .07) + .005 * math.sin(pi * u), nu=16, nt=34); limb('JShL_trim', SF, LEG, .8, .85, -2.02, 2.02, .036, nu=2, nt=32); limb('JShL_trim', SF, LEG, .13, .17, -2.0, 2.0, .018, nu=2, nt=32)
limb('JShL_main', SF, LEG, -.1, .17, -1.25, 1.25, lambda u, t: .022 + .024 * math.sin(pi * u) * g2(t, .8) + .008 * g2(t, .08), nu=10, nt=22, smooth=14)
limb('JFoL_main', FH, ARM, .3, .93, 0, 2 * pi, lambda u, t: .009 + .022 * g2(u, .13) + .005 * g2(u - 1, .08), nu=12, nt=26); limb('JFoL_trim', FH, ARM, .28, .33, 0, 2 * pi, .034, nu=2, nt=26); limb('JFoL_trim', FH, ARM, .89, .95, 0, 2 * pi, .017, nu=2, nt=26)
def dome(name, c, ax, r, p0, p1, amp, th=.007, np_=9, nt=30, mirror=None, flare=0):
    ax = Vector(ax).normalized(); e1 = ax.cross(Vector((0, 0, 1))).normalized(); e2 = ax.cross(e1); vs = []; c = Vector(c)
    for i in range(np_ + 1):
        p = p0 + (p1 - p0) * i / np_; k = r * (1 + flare * (i / np_) ** 4)
        for j in range(nt): t = 2 * pi * j / nt; v = ax * math.cos(p) + (e1 * math.cos(t) + e2 * math.sin(t)) * math.sin(p); vs.append(c + Vector((v.x * amp[0], v.y * amp[1], v.z * amp[2])) * k)
    fs = [[i * nt + j, i * nt + (j + 1) % nt, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j] for i in range(np_) for j in range(nt)]; o = new(vs, fs); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if sum(f.normal.dot(f.calc_center_median() - c) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); bake(mods(o, th, .0025), name, mirror)
Sx, Sy, Sz = A['Arm']; up = (.62, .8, 0)
dome('JArL_main', (Sx + .012, Sy - .005, Sz), up, .098, 0, 1.36, (1, .95, 1.08), mirror='JArR_main', flare=.13); dome('JArL_trim', (Sx + .012, Sy - .005, Sz), up, .103, 1.26, 1.4, (1, .95, 1.08), mirror='JArR_trim', np_=2, flare=.12)
for i, (u0, u1) in enumerate(((.24, .44), (.38, .58), (.52, .74))): limb('JArL_main', AF, ARM, u0, u1, .1, 3.04, lambda u, t: .03 - .006 * i + .008 * u, nu=4, nt=22)
# ---------- 머리: 왕관, 투구 ----------
hx = max(v.x for v in HV if v.y > 1.6); hz0, hz1 = min(v.z for v in HV if v.y > 1.62), max(v.z for v in HV if v.y > 1.62); cz = (hz0 + hz1) / 2; ex, ez = hx + .007, (hz1 - hz0) / 2 + .008
def band(name, y0, y1, k0, k1, tops=None, nt=48, th=.006, nu=4):
    vs = []
    for i in range(nu + 1):
        for j in range(nt): t = 2 * pi * j / nt; u = i / nu; y = y0 + (y1 + (tops(t) if tops else 0) - y0) * u; k = k0 + (k1 - k0) * ((y - y0) / .1); vs.append((math.sin(t) * ex * k, y, cz + math.cos(t) * ez * k))
    o = new(vs, [[i * nt + j, i * nt + (j + 1) % nt, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j] for i in range(nu) for j in range(nt)]); q = o.data.polygons[0]
    if q.normal.z < 0: o.data.flip_normals()
    bake(mods(o, th, .002), name)
peak = lambda t: .012 + .085 * max(0, math.cos(4 * t)) ** 1.6 * (1.25 if math.cos(t) > .9 else 1)
band('JCr_main', 1.632, 1.665, 1.0, 1.1, peak, nt=64, nu=5); band('JCr_trim', 1.624, 1.645, 1.03, 1.03, nu=2); band('JCr_trim', 1.662, 1.674, 1.055, 1.055, nu=2)
for i in range(8): t = 2 * pi * i / 8; y = 1.665 + peak(t) + .004; k = 1 + (y - 1.632); gem('JCr_trim', (math.sin(t) * ex * k, y, cz + math.cos(t) * ez * k), .0105, 1, 8); t += pi / 8; gem('JCr_gem', (math.sin(t) * ex * 1.05, 1.654, cz + math.cos(t) * ez * 1.05), .008, 1, 8)
gem('JCr_gem', (0, 1.69, cz + ez * 1.07 + .004), .014, .7)
dome('JCr_red', (0, 1.655, cz), (0, 1, .0001), 1, 0, pi / 2, (ex * .97, .055, ez * .97), th=.003)
def helm(name):
    n, m = 40, 22; c = Vector((0, 1.585, cz - .004)); ax, ay, az = ex + .012, .128, ez + .014; vs = []; fs = []
    for i in range(m + 1):
        p = pi * .02 + (pi * .8 - pi * .02) * i / m
        for j in range(n): t = 2 * pi * j / n; k = math.sin(p) if p < pi / 2 else 1 - .1 * ((p - pi / 2) / (pi * .3)) ** 2 + .07 * ((p - pi / 2) / (pi * .3)) ** 6; y = math.cos(p) * ay * (1 if p < pi / 2 else 1.18); vs.append((math.sin(t) * ax * k, c.y + y, c.z + math.cos(t) * az * k + .006 * g2((t + pi) % (2 * pi) - pi, .12)))
    for i in range(m):
        for j in range(n):
            t = ((j + .5) / n * 2 * pi + pi) % (2 * pi) - pi; y = (vs[i * n + j][1] + vs[(i + 1) * n + j][1]) / 2 - 1.574
            if (abs(t) < .95 and -.022 < y < .02) or (abs(t) < .16 and -.13 < y < -.02): continue
            fs.append([i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n])
    o = new(vs, fs); q = o.data.polygons[len(fs) // 2]; w = q.center - c
    if q.normal.dot(w) < 0: o.data.flip_normals()
    bake(mods(o, .006, .002), name)
helm('JHe_main')
def fin(name, h, w, n=22):                                          # 투구 볏
    vs = []
    for i in range(n + 1):
        t = i / n; a = pi * (.18 + .72 * t); z = cz + math.cos(a) * (ez + .02); y = 1.585 + math.sin(a) * .138; hh = h * math.sin(pi * min(1, t * 1.2 + .08)) ** .6 + .004 if t < .76 else h * .25 + .004
        for x in (w, -w): vs += [(x, y, z), (x * .7, y + hh * math.sin(a), z + hh * math.cos(a) * .9)]
    fs = []
    for i in range(n): b, c = i * 4, i * 4 + 4; fs += [[b, c, c + 1, b + 1], [b + 2, b + 3, c + 3, c + 2], [b + 1, c + 1, c + 3, b + 3], [b, b + 2, c + 2, c]]
    fs += [[0, 1, 3, 2], [n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1]]; bake(mods(outward(new(vs, fs)), 0, .004), name)
fin('JHe_red', .075, .012)
# ---------- 검 (손 기준, +z 끝) ----------
def tube(name, rings, xf=None, bev=0, caps=True):                    # 고리들을 이어 막힌 덩어리로
    m = len(rings[0]); n = len(rings); vs = [p for r in rings for p in r]; fs = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)] + [list(range(m)), list(range((n - 1) * m, n * m))]; o = new(vs, fs); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); bake(mods(o, 0, bev), name, xf=xf)
pr = [(1, 0), (.62, 1), (.3, .55), (-.3, .55), (-.62, 1), (-1, 0), (-.62, -1), (-.3, -.55), (.3, -.55), (.62, -1)]; RG = []
for i in range(17): u = i / 16; k = 1 - .18 * u if u < .86 else (1 - .18 * u) * max(.03, 1 - ((u - .86) / .14) ** 1.6); RG.append([(x * .03 * k, y * .007 * (1 - .4 * u) * min(1, k * 2), .125 + .64 * u) for x, y in pr])
tube('JSw_blade', RG)
def lathe(name, pts, seg=20, xf=None, bev=0): tube(name, [[(max(r, 1e-3) * math.cos(2 * pi * j / seg), max(r, 1e-3) * math.sin(2 * pi * j / seg), z) for j in range(seg)] for r, z in pts], xf, bev)
lathe('JSw_grip', [(.015, -.06)] + [(.0165 + .0022 * (i % 2), -.055 + i * .0125) for i in range(14)] + [(.015, .115)], 12); lathe('JSw_guard', [(.004, -.108), (.02, -.1), (.027, -.082), (.02, -.064), (.012, -.058)], 14)
tube('JSw_guard', [[(x, .011 * k * math.cos(2 * pi * j / 8), z + .0137 * k * math.sin(2 * pi * j / 8)) for j in range(8)] for x, z, k in [(-.115, .152, .5), (-.108, .148, 1.15), (-.085, .132, .85), (-.04, .118, 1), (0, .115, 1.5), (.04, .118, 1), (.085, .132, .85), (.108, .148, 1.15), (.115, .152, .5)]])

# ---------- 기계 부품 도구 ----------
def bx(name, w, h, d, x, y, z, bev=.03, rot=(0, 0, 0), taper=(1, 1), seg=2):
    vs = [(sx * w / 2 * (taper[0] if sy > 0 else 1), sy * h / 2, sz * d / 2 * (taper[1] if sy > 0 else 1)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; o = outward(new(vs, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])); M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Rotation(rot[2], 4, 'Z'); bake(mods(o, 0, min(bev, w * .3, h * .3, d * .3), seg), name, xf=M)
def prism(name, prof, w0, w1, y0, y1, bev=.03):                      # 옆모습(z,y)을 폭으로 뽑고 위로 갈수록 좁힌다
    wd = lambda y: (w0 + (w1 - w0) * max(0, min(1, (y - y0) / (y1 - y0)))) / 2; n = len(prof); vs = [(sd * wd(y), y, z) for sd in (1, -1) for z, y in prof]; bake(mods(outward(new(vs, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)])), 0, bev), name)
def cyl(name, r, L, x, y, z, ax='X', seg=20, prof=None, bev=.012, flip=False): lathe(name, prof or [(r, -L / 2), (r, L / 2)], seg, Matrix.Translation((x, y, z)) @ {'X': Matrix.Rotation(pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(-pi / 2, 4, 'X'), 'Z': Matrix()}[ax] @ (Matrix.Rotation(pi, 4, 'X') if flip else Matrix()), 0 if prof else bev)
# ---------- 진압 장갑차 (길이 3.6, 폭 2.2) ----------
prism('Apc_navy', [(-1.6, .5), (-1.72, .95), (-1.45, 1.22), (.55, 1.22), (.95, 1.16), (1.62, .86), (1.72, .62), (1.5, .42), (-1.3, .42)], 1.9, 1.5, .8, 1.25, .045); bx('Apc_dark', 1.5, .2, 2.9, 0, .38, 0, .03)
for sd in (1, -1):
    for z in (-1.08, 0, 1.08):
        cyl('Apc_dark', 0, 0, sd * .92, .33, z, seg=28, prof=[(.2, -.15), (.31, -.15), (.335, -.11), (.335, .11), (.31, .15), (.2, .15)]); cyl('Apc_steel', 0, 0, sd * .925, .33, z, seg=16, prof=[(0, -.17), (.07, -.17), (.085, -.15), (.2, -.13), (.225, -.158), (.235, -.158), (.235, .158), (.225, .158), (.2, .13), (.085, .15), (.07, .17), (0, .17)])
        for k in range(14): t = k / 14 * 2 * pi; bx('Apc_dark', .28, .03, .05, sd * .92, .33 + math.cos(t) * .335, z + math.sin(t) * .335, .008, (t, 0, 0), seg=1)
        bx('Apc_navy', .36, .05, .78, sd * .94, .72, z, .018); bx('Apc_navy', .34, .05, .17, sd * .94, .665, z + .43, .015, (.75, 0, 0)); bx('Apc_navy', .34, .05, .17, sd * .94, .665, z - .43, .015, (-.75, 0, 0))
    bx('Apc_yellow', .02, .07, 2.9, sd * .952, .82, -.05, .006); bx('Apc_navy', .04, .34, .62, sd * .885, 1.0, -.62, .015, (0, 0, sd * .42)); bx('Apc_steel', .03, .03, .14, sd * .92, 1.0, -.38, .008)
    for z in (.12, .52): bx('Apc_glass', .04, .15, .26, sd * .868, 1.05, z, .012, (0, 0, sd * .42)); [bx('Apc_steel', .02, .17, .014, sd * .895, 1.05, z + q, .004, (0, 0, sd * .42), seg=1) for q in (-.08, 0, .08)]
    bx('Apc_steel', .05, .05, .05, sd * .62, .95, 1.5, .01); cyl('Apc_lamp', .07, .05, sd * .62, .74, 1.7, 'Z', 16); cyl('Apc_steel', .088, .05, sd * .62, .74, 1.685, 'Z', 16); bx('Apc_steel', .04, .3, .04, sd * .8, 1.3, .62, .01); bx('Apc_dark', .16, .22, .03, sd * .86, 1.42, .64, .02)
    bx('Apc_dark', .14, .12, .5, sd * .66, 1.24, -1.12, .03); bx('Apc_steel', .05, .4, .05, sd * .82, .6, -1.76, .01)
bx('Apc_glass', 1.02, .03, .2, 0, 1.075, 1.16, .008, (.42, 0, 0)); [bx('Apc_steel', .016, .02, .24, x, 1.09, 1.17, .004, (.42, 0, 0), seg=1) for x in (-.4, -.2, 0, .2, .4)]
bx('Apc_steel', 1.75, .3, .09, 0, .5, 1.8, .03, (-.18, 0, 0)); [bx('Apc_dark', .06, .4, .12, x, .52, 1.8, .015, (-.18, 0, 0)) for x in (-.6, 0, .6)]; bx('Apc_yellow', 1.7, .05, .02, 0, .56, 1.852, .006, (-.18, 0, 0)); bx('Apc_dark', 1.1, .05, .5, 0, 1.235, -.95, .015); [bx('Apc_steel', .95, .02, .04, 0, 1.265, -1.12 + i * .08, .006, seg=1) for i in range(5)]
cyl('Apc_steel', .5, .06, 0, 1.24, -.1, 'Y', 32); cyl('Apc_dark', .02, .7, .55, 1.55, -1.35, 'Y', 8)
# 포탑 (0, 1.1, -.1 기준)
prism('ApcT_navy', [(-.62, .16), (-.7, .36), (-.5, .56), (.25, .56), (.58, .36), (.55, .16)], 1.12, .78, .3, .58, .035); cyl('ApcT_steel', 0, 0, 0, .34, 1.25, 'Z', 20, [(.13, -.75), (.13, -.45), (.095, -.42), (.085, .1), (.075, .55), (.11, .57), (.115, .78), (.085, .8), (.055, .79), (.05, .6)]); bx('ApcT_dark', .42, .3, .26, 0, .34, .55, .05)
cyl('ApcT_steel', .2, .05, -.2, .58, -.2, 'Y', 20); bx('ApcT_dark', .07, .07, .5, .3, .7, .2, .015); bx('ApcT_dark', .12, .12, .22, .3, .68, -.08, .02); bx('ApcT_steel', .76, .05, .2, 0, .585, -.42, .012)
for sd in (1, -1):
    for i in range(3): cyl('ApcT_dark', .035, .16, sd * .56, .36, .1 - i * .12, 'Z', 10)

# ---------- 칠호: 열차가 접혀 만들어진 로봇 ----------
def panels(name, w, h, z, y0, cols, rows, gap=.05, d=.05, bev=.025):
    for i in range(cols):
        for j in range(rows): bx(name, w / cols - gap, h / rows - gap, d, -w / 2 + w / cols * (i + .5), y0 + h / rows * (j + .5), z, bev)
bx('RbB_dark', 5.9, .5, 3.1, 0, .55, 0, .12); bx('RbB_steel', 6.2, .22, 3.4, 0, .32, 0, .06); bx('RbB_olive', 6.0, .12, 3.2, 0, .84, 0, .04)
for x in (-2.2, 2.2):
    for sd in (1, -1): cyl('RbB_steel', 0, 0, x, .55, sd * 1.72, 'Z', 32, [(0, -.14), (.6, -.14), (.6, -.08), (.52, -.06), (.52, .12), (.46, .12), (.42, .05), (.18, .05), (.16, .12), (0, .12)], flip=sd < 0); bx('RbB_dark', 1.5, .34, .24, x, .62, sd * 1.62, .06)
for i in range(16): bx('RbB_silver' if i % 3 else 'RbB_olive', random.uniform(.4, 1.2), random.uniform(.12, .3), random.uniform(.4, .9), random.uniform(-2.9, 2.9), .92, random.choice((-1, 1)) * random.uniform(.9, 1.6), .03, (random.uniform(-.35, .35), random.uniform(0, 3), random.uniform(-.4, .4)))
prism('RbT_silver', [(-1.3, .1), (-1.35, 3.6), (-1.05, 4.1), (.9, 4.1), (1.22, 3.75), (1.3, 2.1), (1.34, 1.0), (1.2, .1)], 4.8, 4.35, 2.4, 4.1, .14)
prism('RbT_olive', [(-1.38, 1.0), (-1.38, 1.36), (1.37, 1.36), (1.39, 1.0)], 4.88, 4.88, 0, 9, .03); prism('RbT_olive', [(-1.38, .16), (-1.38, .32), (1.32, .32), (1.3, .16)], 4.88, 4.88, 0, 9, .03)
bx('RbT_dark', 3.7, 1.6, .16, 0, 2.62, 1.22, .1, (-.045, 0, 0)); bx('RbT_glass', 1.62, 1.22, .08, -.88, 2.66, 1.31, .06, (-.045, 0, 0)); bx('RbT_glass', 1.62, 1.22, .08, .88, 2.66, 1.31, .06, (-.045, 0, 0)); bx('RbT_steel', .06, 1.0, .05, .45, 2.5, 1.38, .02, (-.045, 0, .5)); bx('RbT_steel', .06, 1.0, .05, -1.25, 2.5, 1.38, .02, (-.045, 0, .5))
bx('RbT_dark', 2.75, .7, .2, 0, 3.72, 1.24, .08)
for sd in (1, -1):
    bx('RbT_dark', .95, .6, .16, sd * 1.72, .72, 1.3, .08); cyl('RbT_steel', 0, 0, sd * 1.7, .72, 1.4, 'Z', 24, [(0, -.06), (.29, -.06), (.29, .06), (.24, .06), (.2, -.02), (0, -.02)]); bx('RbT_silver', .5, 2.5, 2.2, sd * 2.42, 2.3, 0, .1); [bx('RbT_dark', .06, .07, 1.7, sd * 2.7, 1.45 + i * .2, 0, .02) for i in range(5)]
    cyl('RbT_steel', .09, 1.9, sd * 2.1, 2.5, 1.3, 'Y', 12); cyl('RbT_steel', .3, .9, sd * 2.55, 3.5, 0, 'X', 20); bx('RbT_yellow', .5, .1, .06, sd * 1.72, 1.7, 1.36, .02); [bx('RbT_dark', .7, .06, .06, sd * 1.72, 1.86 + i * .13, 1.32, .02) for i in range(4)]
bx('RbT_yellow', 1.7, .34, .34, 0, .42, 1.42, .08); bx('RbT_dark', .5, .5, .5, 0, .42, 1.5, .08); panels('RbT_silver', 4.0, 2.6, -1.4, 1.2, 4, 3); cyl('RbT_dark', .8, .3, 0, 4.15, 0, 'Y', 28)
[bx('RbT_steel', 3.6, .05, .06, 0, y, 1.35, .02) for y in (1.52, 1.6)]; bx('RbT_silver', 1.3, .5, 1.6, 1.4, 4.2, -.2, .1); bx('RbT_silver', 1.3, .5, 1.6, -1.4, 4.2, -.2, .1); [bx('RbT_dark', 1.0, .06, .06, sx * 1.4, 4.46, -.75 + i * .2, .02) for sx in (1, -1) for i in range(6)]
prism('RbH_silver', [(-.75, .05), (-.8, 1.0), (-.5, 1.36), (.45, 1.36), (.78, 1.05), (.8, .62), (.7, .05)], 1.9, 1.5, .8, 1.36, .1); prism('RbH_olive', [(-.82, .1), (-.82, .28), (.8, .28), (.76, .1)], 1.96, 1.96, 0, 9, .02); bx('RbH_dark', 1.62, .46, .14, 0, .8, .76, .06); bx('RbH_dark', .9, .24, .16, 0, .42, .78, .05); [bx('RbH_steel', .05, .2, .06, x, .42, .87, .015) for x in (-.3, -.15, 0, .15, .3)]
for sd in (1, -1): cyl('RbH_steel', .26, .2, sd * .98, .72, 0, 'X', 20); cyl('RbH_dark', .15, .26, sd * 1.0, .72, 0, 'X', 16); bx('RbH_dark', .08, 1.15, .1, sd * .3, 1.82, -.1, .02, (0, 0, sd * .55)); bx('RbH_dark', .08, .7, .08, sd * .28, 2.1, -.1, .02, (0, 0, -sd * 1.0)); bx('RbH_silver', .16, .5, 1.0, sd * .92, 1.08, -.1, .05, (0, 0, sd * -.15))
bx('RbH_steel', 1.15, .07, .12, 0, 2.32, -.1, .02); cyl('RbH_dark', .5, .3, 0, -.02, 0, 'Y', 24)
bx('RbS_silver', 1.62, 1.35, 1.9, 0, .02, 0, .2, taper=(.86, .86)); bx('RbS_olive', 1.68, .28, 1.96, 0, -.3, 0, .05); bx('RbS_yellow', 1.15, .1, 1.35, 0, .72, 0, .04); panels('RbS_dark', 1.1, .4, .93, .0, 3, 1, .1, .08); panels('RbS_dark', 1.1, .4, -.93, .0, 3, 1, .1, .08); cyl('RbS_steel', .42, 1.9, 0, -.45, 0, 'X', 24); [cyl('RbS_steel', .07, .06, x, .8, z, 'Y', 10) for x in (-.45, .45) for z in (-.55, .55)]
# 팔은 길이 1로 만들고 게임이 늘인다
bx('RbA_silver', 1.05, .98, 1.05, 0, -.5, 0, .012, seg=1); bx('RbA_dark', 1.1, .3, .5, 0, -.5, 0, .01, seg=1); bx('RbA_dark', .5, .3, 1.1, 0, -.5, 0, .01, seg=1); bx('RbA_olive', 1.09, .05, 1.09, 0, -.12, 0, .006, seg=1); bx('RbA_olive', 1.09, .05, 1.09, 0, -.88, 0, .006, seg=1); [cyl('RbA_steel', .09, .92, x, -.5, z, 'Y', 12) for x in (-.5, .5) for z in (-.5, .5)]
bx('RbF_silver', 1.8, .8, 1.7, 0, -.4, 0, .16); bx('RbF_yellow', 1.86, .26, 1.76, 0, -.1, 0, .05); cyl('RbF_steel', .62, .3, 0, .12, 0, 'Y', 24)
for i in range(4): x = -.66 + i * .44; bx('RbF_silver', .4, .55, .5, x, -.95, .5, .08); bx('RbF_dark', .3, .16, .46, x, -.72, .62, .04); bx('RbF_silver', .38, .42, .8, x, -1.12, .02, .08); bx('RbF_steel', .3, .2, .16, x, -.95, .77, .05)
bx('RbF_silver', .42, .8, .5, -.98, -.8, -.1, .1, (0, 0, .15)); bx('RbF_dark', 1.3, .5, .1, 0, -.42, .85, .04)

# ---------- 합치고, 구석 그늘을 칠하고, 내보낸다 ----------
FAM = {}
for n in PART: FAM.setdefault('J' if n[0] == 'J' else n.split('_')[0], []).append(n)
objs = []; tri = 0
def merged(names):
    vs, fs = [], []
    for n in names:
        for v, f in PART[n]: b = len(vs); vs += v; fs += [[b + i for i in q] for q in f]
    return vs, fs
def hemi(n, k=20):
    R = n.to_track_quat('Z', 'Y')
    for i in range(k): y = 1 - (i + .5) / k; r = math.sqrt(1 - y * y); a = i * 2.39996; yield R @ Vector((r * math.cos(a), r * math.sin(a), y))
for fam, names in FAM.items():
    TR = {}
    for n in names:                                                  # 갑옷은 같은 뼈에 붙는 것끼리만 그늘을 만든다
        k = n.split('_')[0].replace('X', '') if fam == 'J' else fam; k in TR or TR.__setitem__(k, BVHTree.FromPolygons(*merged([m for m in names if fam != 'J' or m.split('_')[0].replace('X', '') == k]))); tr = TR[k]; far = .05 if fam == 'J' else .35 if fam.startswith('Apc') else .9; eps = far * .01
        vs, fs = merged([n]); o = new([(v.x, -v.z, v.y) for v in vs], fs); o.name = n; m = o.data; [setattr(p, 'use_smooth', True) for p in m.polygons]; m.set_sharp_from_angle(angle=math.radians(40)); m.update()
        c = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for i, v in enumerate(vs):
            q = m.vertices[i].normal; nn = Vector((q.x, q.z, -q.y)); occ = 0; k = 0
            for d in hemi(nn if nn.length > .1 else Vector((0, 1, 0))): h = tr.ray_cast(v + nn * eps, d, far); occ += (1 - h[3] / far) if h[0] is not None else 0; k += 1
            a = max(.18, 1 - 1.25 * occ / k) ** 1.4; c.data[i].color = (a, a, a, 1)
        m.materials.append(bpy.data.materials.new(n)); objs.append(o); tri += sum(len(p.vertices) - 2 for p in m.polygons)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]
P = os.path.join(OUT, 'gear-kit.glb'); bpy.ops.export_scene.gltf(filepath=P, export_format='GLB', use_selection=True, export_yup=True, export_texcoords=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
print('GEAR', len(objs), tri, os.path.getsize(P)); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'work_gear.blend')) if '--save' in sys.argv else None

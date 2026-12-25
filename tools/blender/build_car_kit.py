"""자동차 부품(CarBody 차체, CarTrim 유리 밖의 나머지)을 만들어 빛을 굽고 car-kit.glb로 뽑는다.
   blender -b --factory-startup -P tools/blender/build_car_kit.py -- <나올 폴더> [van]   (van이면 구급차 VanBody/VanTrim을 van-kit.glb로)
   차체는 반쪽만 만들어 질감을 두 배로 또렷하게 쓰고 거울처럼 뒤집는다. 색은 게임에서 곱하므로 차체 그림은 흰색에 가깝다."""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector as V
ARG = sys.argv[sys.argv.index('--') + 1:]; OUT = ARG[0]; VAN = 'van' in ARG[1:]; NAME = 'van' if VAN else 'car'; PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.render.engine = 'CYCLES'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = True
    SC.cycles.device = 'GPU'
except Exception as e: print('GPU 없이', e)
SC.cycles.samples = 128; SC.cycles.use_denoising = False; SC.view_settings.view_transform = 'Standard'
def curve(K):
    xs, ys = zip(*K); xs, ys = np.array(xs), np.array(ys)
    def f(x):
        s = 0; n = 0
        for d, w in ((-.09, 1), (-.045, 2), (0, 3), (.045, 2), (.09, 1)): s = s + w * np.interp(x + d, xs, ys); n += w
        return s / n
    return f
wid = curve([(-2.1, .6), (-1.98, .72), (-1.85, .805), (-1.4, .85), (0, .865), (1.2, .845), (1.7, .79), (1.9, .7), (2.1, .52)])
bot = curve([(-2.1, .42), (-1.95, .34), (-1.75, .25), (-1.4, .21), (1.4, .21), (1.75, .23), (1.95, .3), (2.1, .38)])
deck = curve([(-2.1, .7), (-1.97, .86), (-1.85, .955), (-1.5, .975), (-.3, .955), (.85, .925), (1.3, .865), (1.7, .765), (1.88, .66), (2.1, .48)])
roof = curve([(-2.2, .5), (-1.72, .9), (-1.55, 1.02), (-1.02, 1.385), (-.6, 1.465), (-.15, 1.475), (.18, 1.415), (.98, .9), (2.2, .3)])
WR, NB = .575, .9
if VAN:
    wid = curve([(-2.2, .8), (-2.06, .86), (-1.95, .92), (0, .94), (1.3, .92), (1.75, .87), (1.95, .78), (2.15, .6)]); bot = curve([(-2.2, .36), (-1.95, .3), (1.6, .28), (1.95, .33), (2.15, .4)])
    deck = curve([(-2.2, 1.08), (-1.5, 1.1), (1.25, 1.1), (1.6, 1.0), (1.85, .86), (1.96, .7), (2.15, .5)]); roof = curve([(-2.2, 1.7), (-2.06, 1.98), (-1.9, 2.1), (.55, 2.1), (.8, 2.02), (1.5, 1.06), (2.2, .3)]); WR, NB = .83, .965
def section(x):
    w, b, d = float(wid(x)), float(bot(x)), float(deck(x)); h = max(0., float(roof(x)) - d); wb = w * NB; wr = min(WR, wb * (.92 if VAN else .82))
    P = [(0, b), (w * .78, b), (w * .93, b + .04), (w * .985, b + .13), (w, b + (d - b) * .42), (w * .995, b + (d - b) * .62), (w * .985, b + (d - b) * .7), (w * .965, d - .05), (w * .93, d - .012), (wb, d)]
    for t, k in ((.12, .14), (.4, .44), (.7, .75), (.9, .92), (1, .985)): P.append((wb + (wr - wb) * t, d + h * k + .012 * t))
    P += [(wr * .84, d + h + .014), (wr * .5, d + h + .024), (0, d + h + .03)]
    return P
X = sorted(set(([-2.075, -2.06, -2.03, -1.97, -1.88, -1.8] if VAN else [-1.985, -1.965, -1.93, -1.87, -1.8]) + [round(v, 3) for v in np.linspace(-1.7, 1.7, 47)] + [1.78, 1.85, 1.9, 1.935, 1.955] + ([1.985, 2.0] if VAN else [])))
bm = bmesh.new(); R = [[bm.verts.new((x, z, y)) for z, y in section(x)] for x in X]; N = len(R[0])
for a, b in zip(R, R[1:]):
    for i in range(N - 1): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
bm.faces.new([r[0] for r in R] + [r[-1] for r in R[::-1]]); bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def mesh(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
def act(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
body = mesh('VanBody' if VAN else 'CarBody', bm)
for x in (-1.2, 1.2):                                                                                 # 바퀴집 파기
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.395, depth=.7, location=(x, .87 + .07 * VAN, .33), rotation=(PI / 2, 0, 0)); c = bpy.context.object
    act(body); m = body.modifiers.new('b', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(c)
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.y) < 1e-4 for v in f.verts)], context='FACES')
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.9 and f.calc_center_median().z < .45 and f.calc_center_median().y < .5], context='FACES')
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
for f in bm.faces: f.smooth = True
bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .75]); bm.to_mesh(body.data); bm.free()
# ---------- 나머지 부품 (양쪽 모두) ----------
MT = {}
def mat(k, c, em=0):
    m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .8
    if em: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = em
    MT[k] = m
mat('tire', (.018, .018, .02)); mat('rim', (.5, .52, .55)); mat('dark', (.012, .013, .015)); mat('hl', (.92, .95, 1), .9); mat('tl', (.75, .02, .015), .8); mat('chrome', (.62, .64, .67)); mat('plate', (.85, .86, .82)); mat('amber', (.9, .35, .03), .3)
PT = []
def add(o, k, bev=0):
    o.data.materials.clear(); o.data.materials.append(MT[k]); act(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if bev: m = o.modifiers.new('v', 'BEVEL'); m.width = bev; m.segments = 2; bpy.ops.object.modifier_apply(modifier='v')
    PT.append(o); return o
def box(x, y, z, w, h, d, k, bev=.008, rz=0, ry=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, z, y), rotation=(0, ry, rz)); o = bpy.context.object; o.scale = (w, d, h); return add(o, k, bev)
def cyl(x, y, z, r, d, k, n=28, bev=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=d, location=(x, z, y), rotation=(PI / 2, 0, 0)); return add(bpy.context.object, k, bev)
WZ = .07 if VAN else 0
for s in (-1, 1):
    for x in (-1.2, 1.2):
        cyl(x, .32, s * (.735 + WZ), .32, .2, 'tire', 30, .035); cyl(x, .32, s * (.832 + WZ), .215, .012, 'dark', 26)
        bpy.ops.mesh.primitive_torus_add(major_segments=30, minor_segments=6, major_radius=.212, minor_radius=.016, location=(x, s * (.836 + WZ), .32), rotation=(PI / 2, 0, 0)); add(bpy.context.object, 'rim')
        for i in range(5):
            a = i / 5 * 2 * PI + .3; bpy.ops.mesh.primitive_cube_add(size=1, location=(x + math.sin(a) * .115, s * (.838 + WZ), .32 + math.cos(a) * .115), rotation=(0, a, 0)); o = bpy.context.object; o.scale = (.05, .018, .2); add(o, 'rim', .006)
        cyl(x, .32, s * (.846 + WZ), .045, .02, 'chrome', 14, .005)
if VAN:
    mat('red', (.55, .012, .01)); mat('rl', (1, .06, .03), 1.6); mat('bl', (.05, .22, 1), 1.6)
    for s in (-1, 1):
        box(1.925, .68, s * .66, .16, .15, .24, 'hl', .04, -s * .32); box(1.84, .66, s * .825, .1, .1, .05, 'amber', .015, -s * .7)
        box(-2.05, .85, s * .76, .06, .34, .13, 'tl', .02, s * .1); box(1.12, 1.28, s * 1.0, .1, .24, .15, 'dark', .03, s * .15); box(1.1, 1.2, s * .93, .05, .03, .1, 'dark', .006)
        box(.5, .95, s * .945, .18, .03, .026, 'chrome', .008); box(-.2, .95, s * .952, .18, .03, .026, 'chrome', .008); box(0, .33, s * .92, 1.6, .08, .05, 'dark', .015)
        box(.42, 2.2, s * .33, .24, .13, .5, 'rl' if s > 0 else 'bl', .04); box(-1.86, 2.13, s * .6, .12, .08, .2, 'rl' if s < 0 else 'bl', .02)
    box(.42, 2.13, 0, .3, .06, 1.24, 'dark', .02); box(1.985, .5, 0, .06, .12, .9, 'dark', .02); box(2.0, .62, 0, .04, .016, .8, 'chrome', .004); box(1.97, .4, 0, .1, .09, 1.3, 'dark', .02); box(2.03, .44, 0, .014, .09, .38, 'plate', .004)
    box(-2.06, .42, 0, .1, .12, 1.5, 'dark', .02); box(-2.085, .72, 0, .014, .095, .36, 'plate', .004); box(-2.07, 1.0, .09, .03, .16, .024, 'chrome', .006)
else:
    for s in (-1, 1):
        # 전조등과 후미등은 차체 곡면을 따라 비스듬히
        box(1.842, .6, s * .575, .15, .1, .26, 'hl', .03, -s * .33); box(1.79, .585, s * .728, .12, .07, .05, 'amber', .015, -s * .75)
        box(-1.945, .79, s * .6, .07, .13, .27, 'tl', .025, s * .22); box(-1.955, .72, s * .45, .05, .05, .1, 'plate', .01, s * .1)
        box(.74, 1.005, s * .885, .1, .115, .17, 'dark', .03, s * .15); box(.76, .965, s * .8, .06, .03, .1, 'dark', .006)
        for x in (.12, -.82): box(x, .79, s * .864, .17, .026, .024, 'chrome', .008)
        box(0, .262, s * .838, 1.62, .07, .05, 'dark', .015)
    box(1.945, .5, 0, .06, .1, .72, 'dark', .015); box(1.962, .5, 0, .045, .014, .74, 'chrome', .004); box(1.93, .345, 0, .1, .075, 1.12, 'dark', .02); box(1.985, .405, 0, .014, .085, .36, 'plate', .004)
    box(-1.965, .4, 0, .09, .1, 1.2, 'dark', .02); box(-1.99, .62, 0, .014, .095, .36, 'plate', .004); box(-1.983, .86, 0, .03, .02, .5, 'chrome', .005)
    box(.93, .935, .3, .03, .012, .5, 'dark', .003, .06); box(.93, .935, -.3, .03, .012, .5, 'dark', .003, -.06)
bpy.ops.object.select_all(action='DESELECT')
for o in PT: o.select_set(True)
bpy.context.view_layer.objects.active = PT[0]; bpy.ops.object.join(); trim = bpy.context.object; trim.name = trim.data.name = 'VanTrim' if VAN else 'CarTrim'
bm = bmesh.new(); bm.from_mesh(trim.data)
for f in bm.faces: f.smooth = True
bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7]); bm.to_mesh(trim.data); bm.free()
# ---------- 펼치기, 굽기 ----------
def unwrap(o, ang, mar):
    act(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=ang, island_margin=mar); bpy.ops.object.mode_set(mode='OBJECT')
unwrap(body, 1.0, .006); unwrap(trim, 1.15, .003)
half = body.copy(); half.data = body.data.copy(); SC.collection.objects.link(half); half.scale = (1, -1, 1)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); gp = bpy.context.object; gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .13, 1); gp.data.materials.append(gm)
w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .92, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .72
for x, y, e in ((-3, 5, 260), (3.5, -5, 260), (0, 0, 150)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = 4; l.color = (1, .93, .84); o = bpy.data.objects.new('a', l); o.location = (x, y, 5.5); o.rotation_euler = (V((0, 0, .6)) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
def img(n, s, f=True):
    i = bpy.data.images.new(n, s, s, float_buffer=f); i.colorspace_settings.name = 'Non-Color' if f else 'sRGB'; return i
def target(o, im):
    for m in o.data.materials:
        t = m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); t.name = 'BK'; t.image = im; m.node_tree.nodes.active = t
def px(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
bw = bpy.data.materials.new('paint'); bw.use_nodes = True; B = bw.node_tree.nodes['Principled BSDF']; B.inputs['Base Color'].default_value = (.8, .8, .8, 1); B.inputs['Roughness'].default_value = .9
for o in (body, half): o.data.materials.clear(); o.data.materials.append(bw)
SC.render.bake.margin = 8; Z = 1024
def bake(o, im, ty, **k): target(o, im); act(o); bpy.ops.object.bake(type=ty, **k); return px(im)
L = bake(body, img('l', Z), 'COMBINED')
NM = bake(body, img('n', Z), 'NORMAL', normal_space='OBJECT') * 2 - 1
nt = bw.node_tree; geo = nt.nodes.new('ShaderNodeNewGeometry'); em = nt.nodes.new('ShaderNodeEmission'); mp = nt.nodes.new('ShaderNodeVectorMath'); mp.operation = 'MULTIPLY_ADD'; mp.inputs[1].default_value = (.2, .2, .2); mp.inputs[2].default_value = (.5, .5, .5)
nt.links.new(geo.outputs['Position'], mp.inputs[0]); nt.links.new(mp.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0]); half.hide_render = True
P = (bake(body, img('p', Z), 'EMIT') - .5) / .2
x, z, y = P[..., 0], P[..., 1], P[..., 2]; nx, nz, ny = NM[..., 0], NM[..., 1], NM[..., 2]
st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); band = lambda v, w: 1 - st(w * .5, w, np.abs(v)); S = .005
dk, rf, wd = deck(x), roof(x), wid(x); h = np.maximum(rf - dk, 1e-3); t = np.clip((y - dk) / h, 0, 1); ze = wd * NB + (WR - wd * NB) * t
side = (nz > .62); cab = (y > dk + .02)
gs = side * st(0, S * 2, y - dk - .045) * st(0, S * 2, rf - .075 - y) * st(0, S * 2, x + 1.38) * st(0, S * 2, .8 - x)           # 옆 유리
gf = (~side) * cab * st(0, S * 2, ze - .075 - z) * (st(0, S * 2, x - .27) * st(0, S * 2, .88 - x) + st(0, S * 2, -1.08 - x) * st(0, S * 2, x + 1.5))    # 앞뒤 유리
if VAN:                                                                                               # 옆 유리는 운전석 문에만, 뒤는 문 두 짝의 작은 창
    gs = side * st(0, .01, y - 1.18) * st(0, .01, 1.84 - y) * st(0, .01, x - .3) * st(0, .01, 1.36 - (y - 1.1) * .62 - x); gf = (~side) * (y > 1.1) * (x > .6) * st(0, .01, ze - .07 - z) * st(0, .01, 1.96 - y) * st(0, .01, y - 1.14) + (nx < -.6) * st(0, .01, y - 1.26) * st(0, .01, 1.8 - y) * st(0, .01, z - .1) * st(0, .01, .68 - z)
gl = np.clip(gs + gf, 0, 1)
low = side * (y < dk) * (y > .34)
sm = low * np.maximum.reduce([band(x - .78 - .1 * st(.6, .3, y), .009), band(x + .36, .009), band(x + 1.02 + .22 * st(.55, .95, y), .009)]) + side * (y < dk + .02) * band(y - .335, .008) * (abs(x) < 1.0)
if VAN: sm = side * np.maximum.reduce([band(x - .22, .01) * (y < 1.95) * (y > .36), band(x - 1.33, .01) * (y < 1.12) * (y > .6), band(x + .95, .01) * (y < 1.95) * (y > .36), band(y - 1.93, .01) * (x < 1.0)]) + (nx < -.6) * band(z, .014)
top = (ny > .5) * (~cab | (x > .95) | (x < -1.6)); sm += top * (x > .9) * np.maximum(band(z - wd * .84, .01), band(x - 1.76, .01)) + (x < -1.45) * (y > .6) * np.maximum(band(z - wd * .8, .01) * (ny > .3), 0)
sm += side * band(y - (.21 + (dk - .21) * .66), .01) * .35 * (abs(x) < 1.75)
well = (np.hypot(np.abs(x) - 1.2, y - .33) < .402) * (z > .4)
c = L[..., :3] / .8 * 1.02
c *= (1 - .82 * np.clip(sm, 0, 1))[..., None]
edge = np.clip(side * st(0, .012, y - dk - .02) * st(0, .012, rf - .05 - y) * st(-1.42, -1.4, x) * st(.86, .84, x), 0, 1); c *= (1 - .85 * edge * (not VAN))[..., None]    # 창틀 고무
sky = np.clip(.05 + .1 * t + .03 * np.sin(x * 5 + y * 9), 0, 1)[..., None] * np.array([.7, .85, 1.]); c = c * (1 - gl[..., None]) + sky * gl[..., None]
if VAN:                                                                                               # 붉은 띠와 가는 줄
    k = np.clip((side | (nx < -.6)) * (st(0, .008, y - .98) * st(0, .008, 1.14 - y) + st(0, .006, y - .9) * st(0, .006, .94 - y)) * (1 - sm), 0, 1)[..., None]; c = c * (1 - k) + c * np.array([.62, .03, .025]) * k
pil = gs * band(x + .36, .07); c *= (1 - .9 * pil)[..., None]
c = np.where(well[..., None], .012, c); c = np.where((y < .27)[..., None], c * .35, c)
# 여백은 가장 가까운 칸 색으로 이미 번져 있다
fin = img('body', Z, False); a = np.ones((Z, Z, 4), np.float32); s = np.clip(c, 0, 1); a[..., :3] = np.where(s <= .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055); fin.pixels.foreach_set(a.ravel()); fin.update()
half.hide_render = False; nt.links.new(B.outputs[0], nt.nodes['Material Output'].inputs[0])
tl = img('trim', Z, False); bake(trim, tl, 'COMBINED')
def final(o, im):
    p = os.path.join(OUT, NAME + '-' + im.name + '.png'); im.filepath_raw = p; im.file_format = 'PNG'; im.save()
    m = bpy.data.materials.new(o.name); m.use_nodes = True; tx = m.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = im; m.node_tree.links.new(tx.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    o.data.materials.clear(); o.data.materials.append(m)
    for f in o.data.polygons: f.material_index = 0
final(body, fin); final(trim, tl)
act(body); m = body.modifiers.new('m', 'MIRROR'); m.use_axis = (False, True, False); m.use_clip = False; m.merge_threshold = .002; bpy.ops.object.modifier_apply(modifier='m')
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); trim.select_set(True)
f = os.path.join(OUT, NAME + '-kit.glb'); bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88, export_yup=True, export_apply=True)
print('완성', len(body.data.polygons), len(trim.data.polygons), os.path.getsize(f) // 1024, 'KB')

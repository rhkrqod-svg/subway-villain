"""승강장·대합실·거리 부품 스크립트가 함께 쓰는 도구: 재질, 도형, UV, 조명 굽기, GLB 내보내기"""
import bpy, bmesh, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); SAMPLES = int(argv[1]) if len(argv) > 1 else 256
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
try:
    pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as e: print('GPU 사용 불가, CPU로 진행', e)
S.cycles.samples = SAMPLES
S.cycles.max_bounces = 6

def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(((h >> s) & 255) / 255) for s in (16, 8, 0)) + (1,)

# ---------- 재질 ----------
MATS = {}
def mat(name, col, rough=.5, metal=0, emit=0, grime=.0, noise=.04, bevel=.006, tiles=None):
    """tiles=(너비, 높이, 줄눈두께, 어긋남, 두번째색, 줄눈색): 벽돌·타일 무늬"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Base Color'].default_value = lin(col)
        b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    else:
        tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 6
        l.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7
        mr.inputs['To Min'].default_value = 1 - noise * 2; mr.inputs['To Max'].default_value = 1 + noise
        l.new(nz.outputs['Fac'], mr.inputs['Value'])
        ao = n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .12; ao.samples = 8
        gm = n.new('ShaderNodeMapRange'); gm.inputs['To Min'].default_value = 1 - grime; l.new(ao.outputs['AO'], gm.inputs['Value'])
        mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; l.new(mr.outputs[0], mu.inputs[0]); l.new(gm.outputs[0], mu.inputs[1])
        vm = n.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = lin(col)[:3]
        l.new(mu.outputs[0], vm.inputs['Scale'])
        if tiles:
            w, h, j, off, c2, c3 = tiles; sx = n.new('ShaderNodeSeparateXYZ'); cx = n.new('ShaderNodeCombineXYZ'); ad = n.new('ShaderNodeMath'); br = n.new('ShaderNodeTexBrick')
            l.new(tc.outputs['Object'], sx.inputs[0]); l.new(sx.outputs[0], ad.inputs[0]); l.new(sx.outputs[1], ad.inputs[1]); l.new(ad.outputs[0], cx.inputs[0]); l.new(sx.outputs[2], cx.inputs[1])
            l.new(cx.outputs[0], br.inputs['Vector']); br.offset = off; br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = w; br.inputs['Row Height'].default_value = h
            br.inputs['Mortar Size'].default_value = j; br.inputs['Mortar Smooth'].default_value = .1
            br.inputs['Color1'].default_value = lin(col); br.inputs['Color2'].default_value = lin(c2); br.inputs['Mortar'].default_value = lin(c3); l.new(br.outputs['Color'], vm.inputs[0])
        l.new(vm.outputs[0], b.inputs['Base Color'])
        if bevel:
            bv = n.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = bevel; bv.samples = 6
            l.new(bv.outputs[0], b.inputs['Normal'])
    MATS[name] = m
    return name
mat('steel', 0xc9ced2, .35, .25, grime=.45); mat('steel2', 0x9ba3a9, .45, .2, grime=.5)
mat('panel', 0xd9dcd8, .6, grime=.35); mat('white', 0xeeeeea, .5, grime=.3)
mat('ceil', 0xd3d6d3, .8, grime=.55, noise=.03); mat('dark', 0x23282c, .6, grime=.3); mat('black', 0x0c0f11, .8)
mat('duct', 0x8a9298, .5, .3, grime=.5); mat('red', 0xc9302c, .4, grime=.35); mat('olive', 0x8a9600, .5, grime=.25)
mat('yellow', 0xf0c419, .5, grime=.3); mat('wood', 0xb07a45, .55, grime=.55, noise=.14); mat('seat', 0x1fa277, .8, grime=.5)
mat('tfloor', 0x8d949a, .6, grime=.4); mat('rubber', 0x33383c, .8, grime=.3)
mat('light', 0xf6fbff, emit=14); mat('warm', 0xfff0d2, emit=5); mat('disp', 0xf3f9ff, emit=1.1)
mat('green_led', 0x54ff7a, emit=1.5); mat('amber', 0xffb02e, emit=1.2)
for i, c in enumerate([0xe8433a, 0x2f86e0, 0xf0c419, 0x3fae6a, 0xf08a2c, 0xf4f4f0]): mat('can%d' % i, c, .35, grime=.2)

# ---------- 도형 (게임 좌표 → 블렌더 좌표) ----------
def V(x, y, z): return Vector((x, -z, y))
class Mod:
    def __init__(s, name): s.name = name; s.bm = bmesh.new(); s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def box(s, x0, x1, y0, y1, z0, z1, m, skip=''):
        """skip: 만들지 않을 면. 예 '+z -y'"""
        c = [s.bm.verts.new(V(x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        F = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
        for k, f in F.items():
            if k in skip.split(): continue
            s.bm.faces.new([c[i] for i in f]).material_index = s.mi(m)
        return s
    def sbox(s, x0, x1, h0, h1, y0, y1, z0, z1, m, skip=''):
        """x를 따라 h0→h1로 기울어진 상자"""
        n0 = len(s.bm.verts); s.box(x0, x1, y0, y1, z0, z1, m, skip); s.bm.verts.ensure_lookup_table()
        for v in s.bm.verts[n0:]: v.co.z += h0 if abs(v.co.x - x0) < 1e-6 else h1
        return s
    def cyl(s, p0, p1, r, m, n=10, r2=None, caps=True):
        a, b = V(*p0), V(*p1); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); r2 = r if r2 is None else r2
        A = [s.bm.verts.new(a + (u * math.cos(t) + w * math.sin(t)) * r) for t in [i / n * math.tau for i in range(n)]]
        B = [s.bm.verts.new(b + (u * math.cos(t) + w * math.sin(t)) * r2) for t in [i / n * math.tau for i in range(n)]]
        k = s.mi(m)
        for i in range(n):
            f = s.bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])); f.material_index = k; f.smooth = True
        if caps:
            s.bm.faces.new(A[::-1]).material_index = k; s.bm.faces.new(B).material_index = k
        return s
    def done(s):
        me = bpy.data.meshes.new(s.name); s.bm.normal_update(); 
        bmesh.ops.recalc_face_normals(s.bm, faces=[f for f in s.bm.faces]) if s.name in () else None
        s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(MATS[m])
        o = bpy.data.objects.new(s.name, me); S.collection.objects.link(o); return o

def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
def dup(o, x, y, z, ry=0):
    d = bpy.data.objects.new(o.name + '_c', o.data); S.collection.objects.link(d); d.location = V(x, y, z); d.rotation_euler[2] = ry; return d
def world(col, strength):
    S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; b = S.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = strength
def lamp(x, y, z, col, watt, r=.3):
    l = bpy.data.lights.new('l', 'POINT'); l.color = col; l.energy = watt; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = V(x, y, z); S.collection.objects.link(o); return o
def build(O, groups, place, ctx=(), pairs={}, name='kit'):
    """O 이름→물체, groups 질감이름→(부품들, 크기), place 굽는 위치, ctx 주변에 세워 둘 복사본(같은 자리의 것은 굽는 동안 숨김)"""
    for g, (names, size) in groups.items():
        for n in names: O[n].data.uv_layers.new(name='UVMap')
        select([O[n] for n in names]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=3 / size)
        bpy.ops.object.mode_set(mode='OBJECT')
    S.render.bake.margin = 4; S.render.bake.use_clear = False; IM = {}
    for o in O.values(): o.hide_render = True
    for g, (names, size) in groups.items():
        im = IM[g] = bpy.data.images.new('kit_' + g, size, size); im.colorspace_settings.name = 'sRGB'
        for m in MATS.values():
            nd = m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage'); nd.name = 'BAKE'; nd.image = im; m.node_tree.nodes.active = nd
        for n in names:
            o = O[n]; p = place.get(n, (0, 0, 0)); o.location = V(*p[:3]); o.rotation_euler[2] = p[3] if len(p) > 3 else 0; o.hide_render = False
            hid = [c for c in ctx if c.data == o.data and (c.location - o.location).length < .01]
            for c in hid: c.hide_render = True
            q = [O[k] for k in pairs.get(n, [])]
            for k in q: k.hide_render = False; k.location = o.location
            select([o]); bpy.ops.object.bake(type='COMBINED'); print('BAKED', n, len(o.data.polygons), flush=True); o.hide_render = True
            for k in q: k.hide_render = True
            for c in hid: c.hide_render = False
        im.filepath_raw = os.path.join(OUT, '%s_%s.png' % (name, g)); im.file_format = 'PNG'; im.save()
    for g, (names, size) in groups.items():
        m = bpy.data.materials.new('kit_' + g); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = IM[g]
        m.node_tree.links.new(t.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
        for n in names:
            me = O[n].data; me.materials.clear(); me.materials.append(m); O[n].location = (0, 0, 0); O[n].rotation_euler[2] = 0
            for p in me.polygons: p.material_index = 0
    for o in O.values(): o.hide_render = False
    select(list(O.values())); f = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_image_format='WEBP', export_image_quality=82, export_animations=False)
    for n, o in O.items(): o.data.calc_loop_triangles(); print('TRIS', n, len(o.data.loop_triangles))
    print('SIZE', name, os.path.getsize(f))

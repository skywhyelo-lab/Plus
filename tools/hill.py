# Холм для главной сайта Pulse. blender -b -P hill.py -- <day|eve|sun|map> <W> <H> <samples> <out.png> [strip]
# W и H — кадр 16:9, снизу к нему добавляется ещё 30% травы под дымку; strip — посчитать только эту полосу
# map — карта для ветра на сайте: красный — расстояние (логарифм 2..140 м), зелёный — высота по травинке
import bpy, sys, math, random
from mathutils import Vector, noise
mode, W, H, SPP, OUT, PART = (sys.argv[sys.argv.index('--')+1:]+[None]*6)[:6]
W, H, SPP = int(W), int(H), int(SPP)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        p.compute_device_type = t; p.get_devices()
        if any(d.type == t for d in p.devices):
            for d in p.devices: d.use = d.type == t
            sc.cycles.device = 'GPU'; break
    except Exception as e: print(e)
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 4
sc.render.film_transparent = True
EXT = int(H*.30)
sc.render.resolution_x, sc.render.resolution_y = W, H+EXT
if PART == 'strip':
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = 0, 1, 0, (EXT+W/48)/(H+EXT)
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'

# --- рельеф: низина у камеры, главный гребень справа, дальний холм слева
def smooth(a, b, x):
    t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def height(x, y):
    main = 8.6*math.exp(-(((x-15)/23)**2 + ((y-42)/17)**2))
    left = 3.6*math.exp(-(((x+30)/22)**2 + ((y-62)/20)**2))
    far  = 4.2*math.exp(-(((x-52)/30)**2 + ((y-88)/24)**2))
    n = noise.noise(Vector((x*.045, y*.045, 3.1)))*.55 + noise.noise(Vector((x*.16, y*.16, 9.)))*.10
    return main + left + far + n*smooth(2, 16, y) - .0016*max(0, y-95)**2

def grid(name, x0, x1, y0, y1, step):
    nx, ny = int((x1-x0)/step)+1, int((y1-y0)/step)+1
    v = [(x0+i*step, y0+j*step, height(x0+i*step, y0+j*step)) for j in range(ny) for i in range(nx)]
    f = [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.polygons.foreach_set('use_smooth', [True]*len(f))
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
ground = grid('ground', -90, 110, -4, 130, 1.0)

# --- материалы
def grass_mat(name, ground=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    geo = N.new('ShaderNodeNewGeometry')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .16; nz.inputs['Detail'].default_value = 5
    L.new(geo.outputs['Position'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); r = ramp.color_ramp
    r.elements[0].position = .36; r.elements[0].color = (.040, .130, .012, 1)
    r.elements[1].position = .66; r.elements[1].color = (.150, .290, .024, 1)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    if mode == 'map':
        cd = N.new('ShaderNodeCameraData'); lg = N.new('ShaderNodeMath'); lg.operation = 'LOGARITHM'; lg.inputs[1].default_value = math.e
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = math.log(2); mr.inputs['From Max'].default_value = math.log(140)
        tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); mh = N.new('ShaderNodeMapRange'); mh.inputs['From Max'].default_value = .13
        cc = N.new('ShaderNodeCombineColor'); em = N.new('ShaderNodeEmission')
        L.new(cd.outputs['View Z Depth'], lg.inputs[0]); L.new(lg.outputs[0], mr.inputs['Value']); L.new(mr.outputs[0], cc.inputs[0])
        if not ground: L.new(tc.outputs['Object'], sx.inputs[0]); L.new(sx.outputs['Z'], mh.inputs['Value']); L.new(mh.outputs[0], cc.inputs[1])
        L.new(cc.outputs[0], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface']); return m
    col = ramp.outputs['Color']
    if not ground:
        oi = N.new('ShaderNodeObjectInfo')
        hs = N.new('ShaderNodeHueSaturation')
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .62; mr.inputs['To Max'].default_value = 1.45
        L.new(oi.outputs['Random'], mr.inputs['Value']); L.new(mr.outputs['Result'], hs.inputs['Value'])
        mh = N.new('ShaderNodeMapRange'); mh.inputs['To Min'].default_value = .475; mh.inputs['To Max'].default_value = .512
        L.new(oi.outputs['Random'], mh.inputs['Value']); L.new(mh.outputs['Result'], hs.inputs['Hue'])
        L.new(col, hs.inputs['Color']); col = hs.outputs['Color']
        d = N.new('ShaderNodeBsdfPrincipled'); d.inputs['Roughness'].default_value = .55
        L.new(col, d.inputs['Base Color'])
        tr = N.new('ShaderNodeBsdfTranslucent')
        b = N.new('ShaderNodeHueSaturation'); b.inputs['Value'].default_value = 1.7; b.inputs['Hue'].default_value = .485
        L.new(col, b.inputs['Color']); L.new(b.outputs['Color'], tr.inputs['Color'])
        mix = N.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = .42
        L.new(d.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
    else:
        d = N.new('ShaderNodeBsdfPrincipled'); d.inputs['Roughness'].default_value = 1
        mul = N.new('ShaderNodeHueSaturation'); mul.inputs['Value'].default_value = .55
        L.new(col, mul.inputs['Color']); L.new(mul.outputs['Color'], d.inputs['Base Color']); L.new(d.outputs[0], out.inputs['Surface'])
    return m
gm = grass_mat('blade'); ground.data.materials.append(grass_mat('soil', True))

# --- пучки травы
tufts = bpy.data.collections.new('tufts'); sc.collection.children.link(tufts)
for k in range(7):
    v, f = [], []
    for b in range(34):
        a = random.uniform(0, 6.283); rr = random.uniform(0, .10)
        bx, by = rr*math.cos(a), rr*math.sin(a)
        h = random.uniform(.05, .15)*(1.25 if random.random() < .12 else 1); w = random.uniform(.0022, .0042)
        fa = random.uniform(0, 6.283); lean = random.uniform(.1, .85)*h; dx, dy = math.cos(fa), math.sin(fa)
        px, py = -dy*w, dx*w; i0 = len(v); seg = 4
        for s in range(seg):
            t = s/seg; ww = 1-t*.75; off = lean*t*t; z = h*t*(1-.18*t*(lean/h))
            v += [(bx+dx*off-px*ww, by+dy*off-py*ww, z), (bx+dx*off+px*ww, by+dy*off+py*ww, z)]
        v.append((bx+dx*lean, by+dy*lean, h*(1-.18*lean/h)))
        for s in range(seg-1): q = i0+s*2; f.append((q, q+1, q+3, q+2))
        q = i0+(seg-1)*2; f.append((q, q+1, i0+seg*2))
    m = bpy.data.meshes.new(f't{k}'); m.from_pydata(v, [], f); m.materials.append(gm)
    o = bpy.data.objects.new(f't{k}', m); tufts.objects.link(o); o.location = (0, -500, 0)
    # пучок прячем от камеры самим положением за спиной

# --- рассадка: плотность падает с расстоянием, размер растёт
cam_xy = (0, 0)
def patch(name, y0, y1, half, dens, scale):
    pts, rot, scl = [], [], []
    n = int((y1-y0)*dens*2*((half(y0)+half(y1))/2))
    for _ in range(n):
        y = random.uniform(y0, y1); hw = half(y); x = random.uniform(-hw, hw)
        pts.append((x, y, height(x, y)-.005))
    m = bpy.data.meshes.new(name); m.from_pydata(pts, [], [])
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links
    i, u = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    ins = N.new('GeometryNodeInstanceOnPoints'); ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = tufts; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ins.inputs['Pick Instance'].default_value = True
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs[0].default_value = (-.14, -.14, 0); rr.inputs[1].default_value = (.14, .14, 6.283)
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    fl = [s for s in rs.inputs if s.type == 'VALUE']; fl[0].default_value = scale*.65; fl[1].default_value = scale*1.35
    L.new(i.outputs[0], ins.inputs['Points']); L.new(ci.outputs[0], ins.inputs['Instance'])
    L.new(rr.outputs[0], ins.inputs['Rotation'])
    L.new([s for s in rs.outputs if s.type == 'VALUE'][0], ins.inputs['Scale']); L.new(ins.outputs[0], u.inputs[0])
    o.modifiers.new('g', 'NODES').node_group = g
    print(name, n)
hw = lambda y: 1.5 + y*.82
patch('p0', .8, 7, hw, 210, .9)
patch('p1', 7, 16, hw, 120, 1.15)
patch('p2', 16, 34, hw, 60, 1.5)
patch('p3', 34, 62, hw, 34, 1.9)
patch('p4', 62, 120, hw, 8, 3.0)

# --- камера
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = 26; cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'; cam.shift_y = -EXT/2/W
co.location = (0, -.6, height(0, 0)+1.25)
co.rotation_euler = (math.radians(95.5), 0, 0)

# --- свет
def sun(elev, azim, power, color, angle):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = power; l.color = color; l.angle = math.radians(angle)
    o = bpy.data.objects.new('s', l); sc.collection.objects.link(o)
    # azim: 0 = из-за спины камеры, 90 = справа, 180 = навстречу камере
    a = math.radians(azim); e = math.radians(elev)
    d = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
def sky(c, s): bg.inputs['Color'].default_value = (*c, 1); bg.inputs['Strength'].default_value = s
if mode == 'map':
    sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'
elif mode == 'day':
    sun(38, 118, 5.2, (1, .95, .84), .6); sky((.42, .62, 1), .75); sc.view_settings.exposure = .25
elif mode == 'eve':
    sun(26, 98, 2.6, (.50, .70, 1), 2); sky((.10, .25, .80), 1.5); sc.view_settings.exposure = .55
else:
    sun(9, 82, 9.5, (1, .43, .14), .8); sky((.95, .40, .34), .75); sc.view_settings.exposure = .35
# тень облака на переднем плане: под заголовок
def cloud(power):
    import bmesh
    m = bpy.data.meshes.new('cl'); m.from_pydata([(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)], [], [(0,1,2,3)])
    o = bpy.data.objects.new('cl', m); sc.collection.objects.link(o)
    s = next(x for x in sc.objects if x.type == 'LIGHT'); d = s.matrix_basis.to_quaternion() @ Vector((0,0,1)) if False else Vector((0,0,1))
    d = s.rotation_euler.to_matrix() @ Vector((0,0,1))
    t = 40/max(d.z,.1); o.location = Vector((-6, 3, 0)) + d*t
    o.visible_camera = False; o.visible_diffuse = False; o.visible_glossy = False; o.visible_transmission = False
    mt = bpy.data.materials.new('cl'); mt.use_nodes = True; N, L = mt.node_tree.nodes, mt.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .07; nz.inputs['Detail'].default_value = 4
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/30, 1/15, 1)
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs[0], ln.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(ln.outputs['Value'], ad.inputs[0]); L.new(nz.outputs['Fac'], ad.inputs[1])
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value = .85; mr.inputs['From Max'].default_value = 1.6; mr.inputs['To Min'].default_value = 1-power; mr.inputs['To Max'].default_value = 1
    L.new(ad.outputs[0], mr.inputs['Value'])
    cb = N.new('ShaderNodeCombineColor')
    for k in range(3): L.new(mr.outputs[0], cb.inputs[k])
    L.new(cb.outputs[0], tr.inputs['Color']); L.new(tr.outputs[0], out.inputs['Surface']); m.materials.append(mt)
if mode != 'map': cloud({'day': .88, 'eve': .6, 'sun': .5}[mode])
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)

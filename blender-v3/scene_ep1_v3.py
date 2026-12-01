# Codet V3 — procedural Blender build + render (headless).
# Reference: codet-kit/design/codet-v3-reference.png (user-locked 29 Nov 2026).
# Sliced rendering for the 20-lane GitHub farm:
#   SLICE_INDEX (0-based), SLICE_TOTAL (default 20), OUT_DIR (default ./out)
#   STILL=1 renders frame 1 only (quick look check).
import bpy
import os
import math
from mathutils import Vector

SLICE_INDEX = int(os.environ.get("SLICE_INDEX", "0"))
SLICE_TOTAL = int(os.environ.get("SLICE_TOTAL", "20"))
OUT_DIR = os.environ.get("OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
STILL = os.environ.get("STILL", "0") == "1"
TOTAL_FRAMES = 4210

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materials
def mat(name, color, roughness=0.55, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m

SKIN   = mat("skin",   (0.950, 0.600, 0.330), 0.5)
SKIN_D = mat("skin_d", (0.860, 0.500, 0.280), 0.55)
HAIR   = mat("hair",   (0.015, 0.015, 0.025), 0.45)
NAVY   = mat("navy",   (0.030, 0.070, 0.350), 0.6)
NAVY_D = mat("navy_d", (0.020, 0.045, 0.240), 0.65)
WHITE  = mat("white",  (0.960, 0.960, 0.950), 0.5)
ORANGE = mat("orange", (1.000, 0.300, 0.000), 0.5)
OLIVE  = mat("olive",  (0.250, 0.420, 0.080), 0.65)
OLIVE_D= mat("olive_d",(0.190, 0.340, 0.060), 0.7)
BLACK  = mat("black",  (0.020, 0.020, 0.025), 0.4)
GOLD   = mat("gold",   (0.830, 0.600, 0.200), 0.3, 0.9)
SCAR   = mat("scar",   (0.800, 0.470, 0.330), 0.6)
SCAR_F = mat("scar_f", (0.860, 0.600, 0.470), 0.6)
EYEW   = mat("eye_w",  (0.980, 0.980, 0.980), 0.25)

ROOT = bpy.data.objects.new("ROOT", None)
scene.collection.objects.link(ROOT)

def parent(obj):
    obj.parent = ROOT
    return obj

def finish(obj, material, smooth=True):
    if material:
        obj.data.materials.append(material)
    if smooth and hasattr(obj.data, "polygons"):
        for p in obj.data.polygons:
            p.use_smooth = True
    parent(obj)
    return obj

def sphere(name, loc, radius, material, scale=(1, 1, 1), seg=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=seg, ring_count=rings)
    o = bpy.context.object; o.name = name; o.scale = scale
    return finish(o, material)

def box(name, loc, size, material, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    if bevel > 0:
        mod = o.modifiers.new("bev", "BEVEL"); mod.width = bevel; mod.segments = 3
    return finish(o, material, smooth=False)

def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name
    return finish(o, material)

def cone(name, loc, r1, depth, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=0.0, depth=depth, location=loc, rotation=rot, vertices=24)
    o = bpy.context.object; o.name = name
    return finish(o, material, smooth=False)

def torus(name, loc, major, minor, material, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot,
                                     major_segments=32, minor_segments=12)
    o = bpy.context.object; o.name = name; o.scale = scale
    return finish(o, material)

# ---------------------------------------------------------------- HEAD (center z=1.52, r=0.50; front = -Y)
head = sphere("head", (0, 0, 1.52), 0.50, SKIN, scale=(1.0, 0.94, 0.92))
sphere("ear_R", (0.485, 0.0, 1.50), 0.095, SKIN, scale=(0.45, 0.8, 0.85))
sphere("ear_L", (-0.485, 0.0, 1.50), 0.095, SKIN, scale=(0.45, 0.8, 0.85))
torus("hoop", (-0.53, 0.0, 1.42), 0.052, 0.015, GOLD, rot=(0, math.radians(90), 0))  # gold hoop, image-left = -X

# eyes: white + pupil (sly sideways glance toward image-left = -X, slightly down)
lids = []
for sx, tag in ((1, "R"), (-1, "L")):
    sphere(f"eye_{tag}", (sx * 0.185, -0.435, 1.565), 0.088, EYEW, scale=(1.0, 0.55, 1.12), seg=32, rings=24)
    sphere(f"pupil_{tag}", (sx * 0.185 - 0.022, -0.487, 1.552), 0.040, BLACK, scale=(1.0, 0.6, 1.0), seg=24, rings=16)
    sphere(f"glint_{tag}", (sx * 0.185 - 0.034, -0.512, 1.572), 0.012, EYEW, scale=(1.0, 0.6, 1.0), seg=12, rings=8)
    lid = sphere(f"lid_{tag}", (sx * 0.185, -0.452, 1.580), 0.090, SKIN, scale=(1.02, 0.52, 1.10), seg=32, rings=24)
    lids.append(lid)
    box(f"brow_{tag}", (sx * 0.19, -0.472, 1.705), (0.17, 0.035, 0.038), HAIR,
        rot=(math.radians(-8), 0, sx * math.radians(-5)), bevel=0.012)

sphere("nose", (0, -0.497, 1.465), 0.028, SKIN_D, seg=24, rings=16)

# smirk (bezier curve, wider on his left)
curve = bpy.data.curves.new("smirk", "CURVE")
curve.dimensions = "3D"; curve.bevel_depth = 0.010; curve.bevel_resolution = 3
spl = curve.splines.new("BEZIER")
spl.bezier_points.add(2)
for bp, co in zip(spl.bezier_points, [(-0.052, -0.478, 1.345), (0.0, -0.495, 1.330), (0.058, -0.480, 1.350)]):
    bp.co = co; bp.handle_left_type = "AUTO"; bp.handle_right_type = "AUTO"
smirk = bpy.data.objects.new("smirk", curve)
scene.collection.objects.link(smirk); smirk.data.materials.append(BLACK); parent(smirk)

# long scar: under image-right eye (+X), diagonal down the cheek
box("scar_main", (0.222, -0.448, 1.455), (0.020, 0.010, 0.215), SCAR,
    rot=(math.radians(6), math.radians(16), 0), bevel=0.006)
# faint scars on the shaved image-left side of the head (-X)
for i, (y, z, ln, rz) in enumerate([(0.10, 1.60, 0.10, 0.5), (0.16, 1.50, 0.08, -0.3), (0.05, 1.68, 0.07, 0.9)]):
    box(f"scar_side_{i}", (-0.472, y, z), (0.008, ln, 0.014), SCAR_F,
        rot=(0, math.radians(-78), rz), bevel=0.004)

# mohawk: fan of sharp black spikes along the top center
MOHAWK = bpy.data.objects.new("MOHAWK", None); scene.collection.objects.link(MOHAWK); MOHAWK.parent = ROOT
for i in range(9):
    t = i / 8.0
    y = 0.26 - t * 0.52
    zc = 1.52 + 0.44 * math.cos((y / 0.47) * 1.05)
    h = 0.38 + 0.26 * math.sin(math.pi * (0.15 + 0.7 * t))
    c = cone(f"spike_{i}", ((t - 0.5) * 0.28, y, zc + h / 2 - 0.03), 0.085, h, HAIR,
             rot=((t - 0.42) * 0.80, 0, (t - 0.5) * 0.52))
    c.parent = MOHAWK
box("mohawk_base", (0, 0.0, 1.945), (0.20, 0.56, 0.07), HAIR, rot=(0, 0, 0), bevel=0.02).parent = MOHAWK

# ---------------------------------------------------------------- BODY
cyl("neck", (0, 0, 1.10), 0.095, 0.14, SKIN)
torso = sphere("torso", (0, 0, 0.84), 0.50, NAVY, scale=(0.72, 0.56, 0.88))
torus("hood", (0, 0.145, 1.13), 0.175, 0.058, NAVY_D, rot=(math.radians(72), 0, 0), scale=(1.0, 1.0, 0.8))
box("tee", (0, -0.272, 0.86), (0.175, 0.030, 0.33), WHITE, rot=(math.radians(4), 0, 0), bevel=0.012)
cyl("skull", (0, -0.292, 0.885), 0.034, 0.008, BLACK, rot=(math.radians(90), 0, 0), verts=24)
for sx in (1, -1):
    box(f"zip_{sx}", (sx * 0.108, -0.278, 0.86), (0.030, 0.016, 0.35), ORANGE,
        rot=(math.radians(4), 0, 0), bevel=0.006)
    cyl(f"arm_{sx}", (sx * 0.435, 0, 0.86), 0.078, 0.46, NAVY, rot=(0, sx * math.radians(7), 0))
    sphere(f"hand_{sx}", (sx * 0.475, 0, 0.585), 0.078, SKIN, seg=32, rings=24)
sphere("hips", (0, 0, 0.575), 0.50, OLIVE, scale=(0.58, 0.46, 0.30))
for sx in (1, -1):
    cyl(f"leg_{sx}", (sx * 0.135, 0, 0.335), 0.108, 0.44, OLIVE)
    box(f"pocket_{sx}", (sx * 0.243, -0.01, 0.40), (0.025, 0.10, 0.115), OLIVE_D, bevel=0.008)
    box(f"shoe_{sx}", (sx * 0.135, -0.035, 0.075), (0.165, 0.27, 0.10), ORANGE, bevel=0.030)
    box(f"sole_{sx}", (sx * 0.135, -0.035, 0.020), (0.175, 0.285, 0.040), WHITE, bevel=0.012)

# ---------------------------------------------------------------- WORLD (kampung) — not parented to ROOT
def tex_mat(name, kind, c1, c2, scale=6.0, rough=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "noise":
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = scale
        out = tex.outputs["Fac"]
    elif kind == "wave":
        tex = nt.nodes.new("ShaderNodeTexWave"); tex.wave_type = "BANDS"; tex.bands_direction = "X"
        tex.inputs["Scale"].default_value = scale; tex.inputs["Distortion"].default_value = 2.5
        tex.inputs["Detail"].default_value = 3.0
        out = tex.outputs["Fac"]
    elif kind == "checker":
        tex = nt.nodes.new("ShaderNodeTexChecker"); tex.inputs["Scale"].default_value = scale
        out = tex.outputs["Fac"]
    else:  # voronoi
        tex = nt.nodes.new("ShaderNodeTexVoronoi"); tex.inputs["Scale"].default_value = scale
        out = tex.outputs["Distance"]
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(out, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3
    nt.links.new(out, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def emis_mat(name, color, strength=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    e = m.node_tree.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = strength
    m.node_tree.links.new(e.outputs["Emission"], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m

DIRT  = tex_mat("dirt", "noise", (0.38, 0.24, 0.11), (0.52, 0.35, 0.17), 5.0, 1.0)
SAND  = tex_mat("sand", "noise", (0.60, 0.46, 0.26), (0.68, 0.54, 0.32), 7.0, 1.0)  # V3: pulled toward DIRT family
ANYAM = tex_mat("anyaman", "checker", (0.72, 0.52, 0.24), (0.52, 0.36, 0.15), 9.0, 0.9)
WOOD  = tex_mat("wood", "wave", (0.46, 0.27, 0.11), (0.60, 0.40, 0.18), 4.0, 0.9)
ROOFM = tex_mat("roof", "wave", (0.56, 0.19, 0.09), (0.70, 0.30, 0.14), 10.0, 0.95)
BRICK = tex_mat("brick", "noise", (0.62, 0.28, 0.15), (0.72, 0.38, 0.22), 8.0, 0.95)
BATIK = tex_mat("batik", "voronoi", (0.07, 0.11, 0.42), (0.90, 0.80, 0.58), 5.0, 0.8)
BARK  = tex_mat("bark", "wave", (0.30, 0.22, 0.14), (0.42, 0.32, 0.20), 6.0, 1.0)
LEAF  = mat("leaf", (0.04, 0.46, 0.07), 0.75)
SEAM  = mat("sea", (0.02, 0.38, 0.50), 0.12)
SEAM.metallic = 0.15
HAZE  = mat("haze", (0.56, 0.62, 0.71), 1.0)
HAZE_FAR = mat("haze_far", (0.68, 0.73, 0.80), 1.0)
DARKW = mat("dark_win", (0.05, 0.05, 0.07), 0.4)
WINLIT = emis_mat("win_lit", (1.0, 0.66, 0.30), 0.15)

def W(o):  # world object: detach from ROOT
    o.parent = None
    return o

def wbox(name, loc, size, material, rot=(0, 0, 0), bevel=0.0):
    return W(box(name, loc, size, material, rot, bevel))
def wsphere(name, loc, radius, material, scale=(1, 1, 1)):
    return W(sphere(name, loc, radius, material, scale))
def wcyl(name, loc, radius, depth, material, rot=(0, 0, 0)):
    return W(cyl(name, loc, radius, depth, material, rot))
def wcone(name, loc, r1, depth, material, rot=(0, 0, 0)):
    return W(cone(name, loc, r1, depth, material, rot))

# ground + path + beach + sea
bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 10, 0))
gnd = bpy.context.object; gnd.name = "ground"; gnd.data.materials.append(DIRT)
wbox("path", (0.2, 1.0, 0.02), (2.4, 15.0, 0.04), DIRT)
wbox("beach", (0, 16.0, 0.03), (90.0, 7.0, 0.06), SAND)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 179, 0.04))
sea = bpy.context.object; sea.name = "sea"; sea.scale = (500, 320, 1); sea.data.materials.append(SEAM)
wcone("volcano", (-16, 85, 0), 20.0, 14.0, HAZE)
wcone("volcano_far", (34, 90, 0), 24.0, 16.0, HAZE_FAR)

# sky dome: gradient emission (horizon warm -> zenith blue)
sky = bpy.data.materials.new("sky"); sky.use_nodes = True
snt = sky.node_tree
stc = snt.nodes.new("ShaderNodeTexCoord")
ssep = snt.nodes.new("ShaderNodeSeparateXYZ")
sdiv = snt.nodes.new("ShaderNodeMath"); sdiv.operation = "DIVIDE"; sdiv.inputs[1].default_value = 190.0
sadd = snt.nodes.new("ShaderNodeMath"); sadd.operation = "ADD"; sadd.inputs[1].default_value = 0.5
sramp = snt.nodes.new("ShaderNodeValToRGB")
sramp.color_ramp.elements[0].position = 0.44; sramp.color_ramp.elements[0].color = (1.0, 0.48, 0.16, 1)
sramp.color_ramp.elements[1].position = 0.62; sramp.color_ramp.elements[1].color = (0.22, 0.48, 0.95, 1)
smid = sramp.color_ramp.elements.new(0.52); smid.color = (1.0, 0.70, 0.38, 1)
emis = snt.nodes.new("ShaderNodeEmission"); emis.inputs["Strength"].default_value = 1.0
snt.links.new(stc.outputs["Object"], ssep.inputs["Vector"])
snt.links.new(ssep.outputs["Z"], sdiv.inputs[0])
snt.links.new(sdiv.outputs["Value"], sadd.inputs[0])
snt.links.new(sadd.outputs["Value"], sramp.inputs["Fac"])
snt.links.new(sramp.outputs["Color"], emis.inputs["Color"])
snt.links.new(emis.outputs["Emission"], snt.nodes["Material Output"].inputs["Surface"])
bpy.ops.mesh.primitive_uv_sphere_add(radius=95, location=(0, 10, 0), segments=32, ring_count=16)
dome = bpy.context.object; dome.name = "sky_dome"; dome.data.materials.append(sky)

def roof(cx, cy, w, zbase, material=ROOFM, ridge_h=0.85, depth=1.35):
    s = math.atan2(ridge_h, depth)
    wbox("roof_f", (cx, cy - depth / 2 - 0.08, zbase + ridge_h / 2), (w, depth + 0.35, 0.07), material, rot=(-s, 0, 0), bevel=0.02)
    wbox("roof_b", (cx, cy + depth / 2 + 0.08, zbase + ridge_h / 2), (w, depth + 0.35, 0.07), material, rot=(s, 0, 0), bevel=0.02)

# --- warung Bu Siti at (-2.7, 5.6), front faces -Y
wbox("warung_floor", (-2.7, 5.6, 0.07), (2.8, 2.4, 0.14), WOOD)
wbox("warung_back", (-2.7, 6.75, 0.95), (2.8, 0.09, 1.65), ANYAM)
wbox("warung_sideL", (-4.06, 5.6, 0.95), (0.09, 2.4, 1.65), ANYAM)
wbox("warung_sideR", (-1.34, 5.6, 0.95), (0.09, 2.4, 1.65), ANYAM)
for px in (-4.0, -1.4):
    wcyl("warung_post", (px, 4.5, 1.05), 0.055, 2.1, WOOD)
wbox("warung_beam", (-2.7, 4.48, 2.05), (2.9, 0.09, 0.09), WOOD)
roof(-2.7, 5.6, 3.3, 1.85)
wbox("counter_front", (-2.7, 4.62, 0.62), (2.3, 0.07, 1.1), WOOD)
wbox("counter_top", (-2.7, 4.62, 1.20), (2.4, 0.55, 0.06), WOOD)
GOODS = [mat(f"good{i}", c, 0.5) for i, c in enumerate([(0.85, 0.25, 0.15), (0.95, 0.65, 0.15), (0.25, 0.6, 0.3), (0.9, 0.85, 0.7), (0.3, 0.45, 0.85), (0.8, 0.4, 0.6)])]
for i in range(6):
    wbox(f"goods_{i}", (-3.6 + i * 0.36, 4.55, 1.36), (0.16, 0.16, 0.26), GOODS[i], bevel=0.02)
for i in range(5):  # hanging sachets from the beam
    wbox(f"sachet_{i}", (-3.7 + i * 0.5, 4.44, 1.82), (0.11, 0.02, 0.17), GOODS[i % 6])
wbox("bench", (-2.7, 3.9, 0.42), (1.6, 0.4, 0.06), WOOD)
wcyl("tampah", (-1.15, 5.2, 0.55), 0.31, 0.03, ANYAM, rot=(math.radians(75), 0, 0))
wbox("crate_1", (-4.35, 4.7, 0.26), (0.5, 0.5, 0.5), WOOD, bevel=0.02)
wbox("crate_2", (-4.3, 4.75, 0.72), (0.42, 0.42, 0.4), WOOD, rot=(0, 0, 0.4), bevel=0.02)
wbox("warung_sign", (-2.7, 4.42, 2.28), (1.3, 0.04, 0.3), BATIK)

def house(cx, cy, w, d, h, wall_mat):
    wbox("house_wall", (cx, cy, h / 2), (w, d, h), wall_mat)
    roof(cx, cy, w + 0.5, h - 0.05, ROOFM, 0.8, d / 2)
    wbox("door", (cx - w * 0.22, cy - d / 2 - 0.02, 0.55), (0.5, 0.05, 1.1), WOOD)
    wbox("win_1", (cx + w * 0.25, cy - d / 2 - 0.02, 1.0), (0.55, 0.05, 0.6), WINLIT, bevel=0.02)
    wbox("win_2", (cx - w * 0.22, cy + d / 2 + 0.02, 1.0), (0.55, 0.05, 0.6), DARKW, bevel=0.02)

house(3.7, 7.2, 2.5, 2.1, 1.7, ANYAM)
house(-6.4, 10.8, 2.1, 1.9, 1.55, BRICK)
house(7.0, 12.0, 2.3, 2.0, 1.6, ANYAM)
house(-3.4, 12.6, 2.0, 1.8, 1.5, ANYAM)

def palm(x, y, lean=0.10, h=3.6):
    bpy.ops.mesh.primitive_cone_add(radius1=0.13, radius2=0.075, depth=h,
                                    location=(x + math.sin(lean) * h / 2, y, h / 2 - 0.1),
                                    rotation=(0, -lean, 0))
    trk = bpy.context.object; trk.name = "palm_trunk"; trk.data.materials.append(BARK)
    tx, tz = x, h - 0.05  # trunk top after the (0,-lean,0) tilt lands back at x (fix: fronds floated +sin(lean)*h off the top)
    for k in range(7):
        a = k / 7 * math.tau + x
        wcone("frond", (tx + 0.75 * math.sin(a), y + 0.75 * math.cos(a), tz + 0.10), 0.10, 1.90, LEAF,
              rot=(1.30 * math.cos(a), -1.30 * math.sin(a), 0))
    wsphere("coconut", (tx + 0.12, y + 0.1, tz - 0.12), 0.10, BARK)
    wsphere("coconut", (tx - 0.13, y - 0.06, tz - 0.10), 0.09, BARK)

palm(2.4, 3.0, 0.10, 3.6)
palm(-4.6, 1.2, -0.13, 4.1)
palm(5.8, -1.5, 0.16, 3.3)
palm(-6.8, -4.0, -0.08, 3.9)
palm(1.8, 13.8, 0.12, 3.5)
palm(-5.2, 14.6, -0.10, 3.8)

# fences along the path + clothesline with batik
for fy in range(-3, 7):
    wbox("fence_post", (-1.85, fy * 1.1, 0.4), (0.09, 0.09, 0.8), WOOD)
wbox("fence_rail", (-1.85, 1.6, 0.62), (0.05, 10.5, 0.07), WOOD)
wbox("fence_rail", (-1.85, 1.6, 0.30), (0.05, 10.5, 0.07), WOOD)
wcyl("line_pole", (5.4, 3.6, 1.0), 0.045, 2.0, WOOD)
wcyl("line_pole", (7.0, 3.9, 1.0), 0.045, 2.0, WOOD)
wbox("cloth_1", (5.85, 3.68, 1.45), (0.62, 0.02, 0.95), BATIK, rot=(0, 0, 0.06))
wbox("cloth_2", (6.55, 3.82, 1.42), (0.55, 0.02, 0.9), BATIK, rot=(0, 0, -0.05))

# boats on the sand
for bx, brz in ((-3.4, 0.35), (3.0, -0.3)):
    wbox("boat", (bx, 14.6, 0.42), (0.75, 2.7, 0.45), WOOD, rot=(0, 0, brz), bevel=0.16)
    wcyl("mast", (bx, 14.6, 1.15), 0.035, 1.5, WOOD)

# ---------------------------------------------------------------- EP.1 set pieces: hill, warga, receded sea, wave, Berouw
HILLM = tex_mat("hill", "noise", (0.34, 0.33, 0.15), (0.42, 0.41, 0.19), 6.0, 1.0)  # V3: muted earth-olive, same family as DIRT (was bright green)
WETSAND = tex_mat("wet_sand", "noise", (0.55, 0.42, 0.25), (0.62, 0.49, 0.30), 7.0, 0.7)  # R2: warm tan, was rendering blue-grey
FISHM = mat("fish", (0.78, 0.82, 0.85), 0.3)
FOAM = mat("foam", (0.80, 0.87, 0.90), 0.6)
SHIPM = mat("ship", (0.25, 0.26, 0.28), 0.85)  # R3: hull was a black slab

# evacuation hill behind the kampung (land side, -Y), path strip up its face
wsphere("hill", (0, -32, -1.5), 10.0, HILLM, scale=(2.8, 1.15, 0.72))
for hx, hz in ((-7, 2.0), (6, 2.6), (12, 1.2)):
    wcyl("hill_tree_trunk", (hx, -28, hz + 0.7), 0.09, 1.6, BARK)
    wcone("hill_tree_top", (hx, -28, hz + 2.1), 0.85, 1.9, LEAF)

def make_warga(name, x, y, shirt, pants=(0.16, 0.13, 0.10), skin=(0.72, 0.48, 0.30), hijab=None, rotz=0.0):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x, y, 0))
    g = bpy.context.object; g.name = name; g.rotation_euler = (0, 0, rotz)
    SH = mat(name + "_shirt", shirt, 0.85); PA = mat(name + "_pants", pants, 0.9)
    SK = mat(name + "_skin", skin, 0.55)
    def part(kind, loc, size, material, parent=None):
        if kind == "box":
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, segments=20, ring_count=12)
        o = bpy.context.object; o.scale = size; o.data.materials.append(material); o.parent = parent or g
        return o
    def pivot(pname, loc):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
        e = bpy.context.object; e.name = name + pname; e.parent = g
        return e
    piv = {}
    for sx, tag in ((-1, "leg_1"), (1, "leg_-1")):
        piv[tag] = pivot("_piv_" + tag, (sx * 0.09, 0, 0.56))
        part("box", (0, 0, -0.28), (0.13, 0.14, 0.56), PA, parent=piv[tag])
    part("box", (0, 0, 0.87), (0.46, 0.26, 0.62), SH)
    for sx, tag in ((-1, "arm_1"), (1, "arm_-1")):
        piv[tag] = pivot("_piv_" + tag, (sx * 0.30, 0, 1.14))
        part("box", (0, 0, -0.26), (0.11, 0.12, 0.52), SH, parent=piv[tag])
    part("sph", (0, 0, 1.40), (0.21, 0.20, 0.22), SK)
    if hijab:
        HJ = mat(name + "_hijab", hijab, 0.9)
        part("sph", (0, 0.045, 1.42), (0.245, 0.24, 0.26), HJ)
    else:
        part("sph", (0, 0.01, 1.47), (0.215, 0.205, 0.15), HAIR)
    part("sph", (-0.075, -0.185, 1.43), (0.021, 0.012, 0.021), HAIR)
    part("sph", (0.075, -0.185, 1.43), (0.021, 0.012, 0.021), HAIR)
    _mo = part("box", (0, -0.192, 1.315), (0.075, 0.014, 0.020), HAIR)  # mouth
    _mo.name = name + "_mouth"
    return g, piv

# warga of 1883: on the beach collecting fish + near the warung
WARGA = {}
WARGA["warga_ikan_1"] = make_warga("warga_ikan_1", -1.6, 17.5, (0.55, 0.30, 0.12), rotz=0.3)
WARGA["warga_ikan_2"] = make_warga("warga_ikan_2", 0.8, 18.6, (0.20, 0.32, 0.45), skin=(0.62, 0.40, 0.24), rotz=-0.4)
WARGA["warga_ikan_3"] = make_warga("warga_ikan_3", 2.6, 17.2, (0.60, 0.55, 0.40), hijab=(0.65, 0.20, 0.20), skin=(0.76, 0.52, 0.34), rotz=0.9)
WARGA["warga_lari"] = make_warga("warga_lari", -3.4, 10.8, (0.35, 0.22, 0.10), rotz=0.0)
WARGA["warga_warung"] = make_warga("warga_warung", 0.9, 3.1, (0.25, 0.40, 0.22), hijab=(0.85, 0.80, 0.70), skin=(0.76, 0.52, 0.34), rotz=-0.7)

# receded-sea zone: wet sand strip + stranded fish
wbox("wet_zone", (0, 18.5, 0.045), (90.0, 10.0, 0.03), WETSAND)
FISH_POS = [(-2.2, 16.8, 0.4), (-0.6, 19.4, 2.2), (1.4, 16.5, 1.1), (3.1, 20.1, 2.8), (-3.8, 20.6, 0.9),
            (0.2, 21.5, 1.7), (2.2, 18.9, 0.2), (-1.5, 22.3, 2.5), (4.4, 17.6, 1.9), (-4.6, 18.2, 0.6)]
for i, (fx, fy, fr) in enumerate(FISH_POS):
    o = wsphere(f"fish_{i}", (fx, fy, 0.10), 0.17, FISHM, scale=(2.2, 0.9, 0.45))
    o.rotation_euler = (0, 0, fr)
    _fin = wbox(f"fin_{i}", (fx - 0.37 * math.cos(fr), fy - 0.37 * math.sin(fr), 0.14), (0.05, 0.14, 0.18), FISHM, rot=(0, 0, fr))

# the wave wall (animated later via WAVE empty: rushes from y=58 toward shore)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 58, 0))
WAVE = bpy.context.object; WAVE.name = "WAVE"
wv = wbox("wave_wall", (0, 0, 4.25), (95.0, 2.6, 8.5), SEAM); wv.parent = WAVE
wf = wcyl("wave_foam", (0, -1.55, 7.6), 0.75, 95.0, FOAM, rot=(0, math.radians(90), 0)); wf.parent = WAVE
for _n in ("sea", "wave_wall", "wave_foam"): bpy.data.objects[_n].visible_shadow = False

# Berouw steamship, thrown onto the sand (storytelling prop, post-wave shots)
wbox("berouw_hull", (13.5, 16.8, 0.75), (1.7, 7.2, 1.5), SHIPM, rot=(0.10, 0, 0.55), bevel=0.2)
wcyl("berouw_funnel", (13.9, 15.6, 1.9), 0.28, 1.3, SHIPM, rot=(0.3, 0, 0.4))


# ---------------------------------------------------------------- V3 SETS (beat-mapped Ep.1)
FLOODM = mat("flood", (0.30, 0.24, 0.16), 0.6)  # R2: muddy, not a mirror
ASHM = tex_mat("ash", "noise", (0.42, 0.36, 0.30), (0.50, 0.44, 0.38), 8.0, 1.0)  # R5: near-black warm ash
STONEM = tex_mat("stone", "noise", (0.40, 0.38, 0.35), (0.50, 0.48, 0.45), 5.0, 0.95)

# extra shore palms (scale reference for the wave wall, B8)
palm(6.5, 15.5, lean=0.08, h=3.9)
palm(-6.2, 16.2, lean=-0.06, h=3.4)
palm(9.2, 19.0, lean=0.12, h=4.2)
# climber palm (B11) + the climber himself (parked below ground until his beat)
palm(-5.5, 8.0, lean=0.05, h=3.8)
WARGA["warga_panjat"] = make_warga("warga_panjat", -5.5, 7.5, (0.30, 0.35, 0.50), skin=(0.66, 0.44, 0.27), rotz=0.0)
WARGA["warga_lari2"] = make_warga("warga_lari2", 3.4, -12.0, (0.45, 0.20, 0.15), skin=(0.68, 0.46, 0.29), rotz=0.0)
WARGA["warga_turun1"] = make_warga("warga_turun1", 0.2, -24.5, (0.25, 0.30, 0.45), skin=(0.70, 0.47, 0.30), rotz=0.0)
WARGA["warga_turun2"] = make_warga("warga_turun2", 1.4, -23.8, (0.55, 0.45, 0.25), hijab=(0.45, 0.30, 0.45), skin=(0.74, 0.50, 0.33), rotz=0.0)
WARGA["warga_seb1"] = make_warga("warga_seb1", 134.0, 72.0, (0.40, 0.28, 0.14), rotz=0.5)
WARGA["warga_seb2"] = make_warga("warga_seb2", 137.0, 74.5, (0.22, 0.38, 0.30), skin=(0.63, 0.41, 0.25), rotz=-0.8)

# volcano smoke (the narration says it smokes - the bare cone read as a paper pyramid)
SMOKEM = mat("smoke", (0.55, 0.53, 0.50), 1.0)
for _sn, _sp, _sr in [("smoke_1", (-16, 85, 14.8), 2.0), ("smoke_2", (-13.5, 83, 16.0), 1.7), ("smoke_3", (-18.5, 86.5, 15.5), 1.5)]:
    _so = wsphere(_sn, _sp, _sr, SMOKEM); _so.scale = (1.0, 1.0, 0.6)  # R3: flatter, darker, smaller - no more balloons
# foam streaks + crest on the wave face (the wall read as a flat blue billboard)
for _ci, (_cx, _cz) in enumerate([(-18, 8.6), (0, 8.9), (18, 8.6)]):
    _cf = wbox(f"foam_crest{_ci}", (_cx, -1.6, _cz), (14.0, 0.4, 0.5), FOAM); _cf.parent = WAVE
for _vi, (_vx, _vz) in enumerate([(-10, 4.5), (12, 6.0)]):
    _vf = wbox(f"foam_vert{_vi}", (_vx, -1.55, _vz), (0.5, 0.3, 3.0), FOAM); _vf.parent = WAVE
# foam streaks on the wave face (the wall read as a flat blue billboard)
_fs1 = wbox("foam_streak1", (0, -1.6, 3.0), (60.0, 0.3, 0.5), FOAM); _fs1.parent = WAVE
_fs2 = wbox("foam_streak2", (5, -1.6, 5.5), (50.0, 0.3, 0.4), FOAM); _fs2.parent = WAVE
# hill path discs + bushes (the slope read as a flat grey-green wall)
_hz = lambda x, y: max(0.0, -1.5 + 7.2 * math.sqrt(max(0.0, 1 - (x / 28.0) ** 2 - ((y + 32.0) / 11.5) ** 2)))
for _i, (_px, _py) in enumerate([(0.8, -4), (1.2, -8), (0.6, -12), (1.4, -16)]):  # R4: dropped the 2 slope discs (read as floating shelves)
    wcyl(f"path_{_i}", (_px, _py, _hz(_px, _py) + 0.02), 0.8, 0.06, DIRT)  # R3: was giant plates
BUSHM = mat("bush", (0.20, 0.32, 0.12), 0.9)
ROCKM = mat("rock", (0.38, 0.36, 0.32), 0.95)
for _i, (_rx, _ry) in enumerate([(5.0, -29), (-3.0, -25)]):
    wsphere(f"rock_{_i}", (_rx, _ry, _hz(_rx, _ry) + 0.12), 0.35, ROCKM)
for _i, (_bx, _by) in enumerate([(4.0, -24), (-5.0, -28), (6.0, -32), (2.0, -26), (-2.0, -30), (8.0, -27)]):  # R4: +3 more on the face
    wsphere(f"bush_{_i}", (_bx, _by, _hz(_bx, _by) + 0.25), 0.45, BUSHM)
# Berouw waterline stripe + debris field around the hull (hull alone read as a black slab)
STRIPM = mat("stripe", (0.85, 0.82, 0.75), 0.6)
wbox("berouw_stripe", (13.5, 16.8, 0.55), (1.75, 7.25, 0.12), STRIPM, rot=(0.10, 0, 0.55))
HULLDEBRIS = []
for _i, (_dx, _dy, _rr) in enumerate([(11.0, 14.5, 0.4), (15.5, 18.5, 1.2), (12.0, 19.0, -0.3), (15.0, 14.0, 2.1)]):
    _hd = wbox(f"hulldebris_{_i}", (_dx, _dy, 0.15), (1.1, 0.25, 0.25), WOOD, rot=(0, 0, _rr))
    HULLDEBRIS.append(_hd.name)

# flood sheet over the kampung (rises B11, holds B16, drains B19) - z animated
wbox("flood", (0, 2, -1.2), (64.0, 36.0, 0.5), FLOODM)

# aftermath debris field (hidden until B16 via hide_render keys in animation)
DEBRIS = []
for i, (dx, dy, dz, sx, sy, sz, rr) in enumerate([
        (5.5, 3.0, 0.15, 1.6, 0.3, 0.3, 0.4), (7.2, 5.5, 0.12, 1.2, 0.25, 0.25, 1.2),
        (4.2, 6.8, 0.18, 2.0, 0.35, 0.35, -0.3), (8.6, 2.2, 0.10, 0.9, 0.2, 0.2, 2.1),
        (6.4, 1.0, 0.14, 1.4, 0.3, 0.28, 0.9), (3.0, 4.6, 0.10, 1.0, 0.22, 0.22, 1.7),
        (9.4, 6.4, 0.16, 1.8, 0.3, 0.32, -0.8), (5.0, 8.6, 0.11, 1.1, 0.24, 0.2, 0.2)]):
    _d = wbox(f"debris_{i}", (dx, dy, dz), (sx, sy, sz), WOOD, rot=(0, 0, rr))
    DEBRIS.append(_d.name)
for i, (dx, dy, rz) in enumerate([(6.8, 4.2, 0.5), (4.6, 2.4, -0.4)]):
    _w = wbox(f"debris_wall_{i}", (dx, dy, 0.55), (2.2, 0.12, 1.1), BRICK, rot=(0.35, 0, rz))
    DEBRIS.append(_w.name)
for i, (dx, dy, rz) in enumerate([(5.0, 3.0, 0.7), (7.5, 6.0, -0.6)]):  # R7: leaning roof panels = vertical wreckage
    _w = wbox(f"debris_roof_{i}", (dx, dy, 0.8), (2.4, 0.10, 1.4), WOOD, rot=(0.6, 0, rz))
    DEBRIS.append(_w.name)

# dry well (B19) + ash patch (B20)
wcyl("well_ring", (3.4, 4.2, 0.35), 0.55, 0.7, STONEM)
wcyl("well_dark", (3.4, 4.2, 0.68), 0.45, 0.06, mat("wellhole", (0.05, 0.04, 0.03), 1.0))
wcyl("ash_patch", (0.8, 9.0, 0.05), 1.4, 0.10, ASHM)
for _i, (_ax, _ay) in enumerate([(0.2, 8.2), (1.6, 9.6), (0.0, 10.0), (2.0, 8.2), (-0.4, 9.9)]):
    wsphere(f"ash_mound{_i}", (_ax, _ay, 0.12), 0.30, ASHM)  # R5: break the perfect disc

# Pulau Sebesi (B14/B15): FLAT island in the sea at (140, 80) - no hill, by design
wcyl("sebesi_ground", (140, 80, 0.0), 17.0, 0.5, SAND)
house(136, 76, 2.2, 1.8, 1.5, ANYAM)
house(144, 77, 2.0, 1.7, 1.4, BRICK)
house(139, 85, 2.3, 1.9, 1.55, ANYAM)
house(146, 84, 1.9, 1.6, 1.35, BRICK)
palm(133, 82, lean=0.09, h=3.5)
palm(148, 79, lean=-0.07, h=3.8)
palm(141, 73, lean=0.05, h=3.3)
wbox("sebesi_boat", (143.5, 88.5, 0.35), (0.8, 3.0, 0.5), WOOD, rot=(0.5, 0, 0.3), bevel=0.1)

# ---------------------------------------------------------------- lights (senja, measured) + camera
def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.light_add(type="SUN", location=(-14, -5, 10))
sun = bpy.context.object; sun.name = "sun_senja"
sun.data.energy = 4.2; sun.data.color = (1.0, 0.60, 0.32); sun.data.angle = 0.06
sun.rotation_euler = (math.radians(52), 0, math.radians(-72))
bpy.ops.object.light_add(type="AREA", location=(0, -11, 8))
fill = bpy.context.object; fill.name = "sky_fill"
fill.data.energy = 120; fill.data.shape = "DISK"; fill.data.size = 9
fill.data.color = (0.78, 0.86, 1.0)
look_at(fill, (0, 2, 1.0))
bpy.ops.object.light_add(type="POINT", location=(-2.7, 4.4, 1.75))
lamp = bpy.context.object; lamp.name = "warung_lamp"
lamp.data.energy = 9; lamp.data.color = (1.0, 0.70, 0.42); lamp.data.shadow_soft_size = 0.3
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "High Contrast"
scene.view_settings.exposure = 0.0

bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.4, 2.2, 1.12))
target = bpy.context.object; target.name = "cam_target"
bpy.ops.object.camera_add(location=(4.8, -6.4, 1.8))
cam = bpy.context.object; cam.data.lens = 50
scene.camera = cam
con = cam.constraints.new("TRACK_TO"); con.target = target
con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"

# ---------------------------------------------------------------- animation EP.1 V3 (BLOCKING-ep1-v3.md: every beat illustrates the narration)
def key(obj, path, frame, value):
    if path == "location": obj.location = value
    elif path == "rotation_euler": obj.rotation_euler = value
    elif path == "scale": obj.scale = value
    obj.keyframe_insert(data_path=path, frame=frame)

O = bpy.data.objects
SEA = O["sea"]; LARI = O["warga_lari"]
IK1 = O["warga_ikan_1"]; IK2 = O["warga_ikan_2"]; IK3 = O["warga_ikan_3"]
def camkeys(pairs, tpairs):
    for f, p in pairs: key(cam, "location", f, p)
    for f, p in tpairs: key(target, "location", f, p)

def hill_z(x, y):
    a = 1.0 - (x / 28.0) ** 2 - ((y + 32.0) / 11.5) ** 2
    return max(0.0, -1.5 + 7.2 * math.sqrt(max(0.0, a)))

def swing(obj, f0, f1, amp, period, start_sign=1):
    half = max(2, period // 2)
    key(obj, "rotation_euler", f0, (0.0, 0.0, 0.0))
    f = f0 + half; s = start_sign
    while f < f1:
        key(obj, "rotation_euler", f, (amp * s, 0.0, 0.0)); s = -s; f += half
    key(obj, "rotation_euler", f1, (0.0, 0.0, 0.0))

def run_keys(obj, pts):
    for f, x, y in pts: key(obj, "location", f, (x, y, hill_z(x, y)))
def run_swings(P, f0, f1, amp=0.55):
    swing(P["leg_1"], f0, f1, amp, 10); swing(P["leg_-1"], f0, f1, amp, 10, start_sign=-1)
    swing(P["arm_1"], f0, f1, amp * 0.8, 10, start_sign=-1); swing(P["arm_-1"], f0, f1, amp * 0.8, 10)

P1 = WARGA["warga_ikan_1"][1]; P2 = WARGA["warga_ikan_2"][1]; P3 = WARGA["warga_ikan_3"][1]
PL = WARGA["warga_lari"][1]; PW = WARGA["warga_warung"][1]
PL2 = WARGA["warga_lari2"][1]; PP = WARGA["warga_panjat"][1]
PT1 = WARGA["warga_turun1"][1]; PT2 = WARGA["warga_turun2"][1]
LARI2 = O["warga_lari2"]; PANJAT = O["warga_panjat"]
TURUN1 = O["warga_turun1"]; TURUN2 = O["warga_turun2"]
SEB1 = O["warga_seb1"]; SEB2 = O["warga_seb2"]; WARUNG = O["warga_warung"]

# ---- Codet: parked inside the house until his host beat B17, then points at the hill lesson
for f, p in [(1, (3.7, 7.2, 0.0)), (3364, (3.7, 7.2, 0.0)), (3365, (0.5, -5.5, 0.0)), (4210, (0.5, -5.5, 0.0))]:
    key(ROOT, "location", f, p)
for f, r in [(1, (0, 0, 0.0)), (3364, (0, 0, 0.0)), (3365, (0, 0, math.pi)), (4210, (0, 0, math.pi))]:
    key(ROOT, "rotation_euler", f, r)
for lid in lids:
    base = lid.scale.copy()
    for f, k in [(1, 1.0), (3400, 1.0), (3402, 1.55), (3404, 1.0), (3560, 1.0), (3562, 1.55), (3564, 1.0), (4210, 1.0)]:
        key(lid, "scale", f, (base.x, base.y, base.z * k))
for f, rx in [(3365, 0.0), (3700, 0.03), (4210, 0.0)]:
    key(MOHAWK, "rotation_euler", f, (rx, 0, 0))
from mathutils import Matrix
def codet_pivot(pname, loc, part_names):
    e = bpy.data.objects.new(pname, None); scene.collection.objects.link(e)
    e.parent = ROOT; e.location = loc
    inv = Matrix.Translation(loc).inverted()
    for pn in part_names:
        o = O[pn]; o.parent = e; o.matrix_parent_inverse = inv
    return e
PIV_ARM_R = codet_pivot("piv_arm_R", (0.42, 0, 1.06), ["arm_1", "hand_1"])
PIV_ARM_L = codet_pivot("piv_arm_L", (-0.42, 0, 1.06), ["arm_-1", "hand_-1"])
for f, r in [(3365, (0.0, 0.0, 0.0)), (3420, (-1.85, 0.0, 0.0)), (3560, (-1.85, 0.0, 0.0)), (3619, (0.0, 0.0, 0.0)), (4210, (0.0, 0.0, 0.0))]:
    key(PIV_ARM_R, "rotation_euler", f, r)

# ---- sea + wave + flood choreography (beats B3, B7, B8, B9, B11)
for f, y in [(1, 179.0), (608, 179.0), (783, 190.0), (1540, 190.0), (1744, 183.0), (4210, 183.0)]:
    key(SEA, "location", f, (0.0, y, 0.04))
for f, (y, z) in [(1, (58.0, -9.0)), (1235, (58.0, -9.0)), (1330, (58.0, 0.0)), (1430, (47.0, 0.0)),
                  (1540, (47.0, 0.0)), (1660, (21.0, 0.0)), (1744, (12.0, 0.0)), (1756, (12.0, 0.0)),
                  (1790, (30.0, 0.0)), (1827, (16.0, 0.0)), (1845, (16.0, 0.0)), (1950, (26.0, -9.0)), (4210, (26.0, -9.0))]:
    key(WAVE, "location", f, (0.0, y, z))
FLOOD = O["flood"]
for f, z in [(1, -1.2), (2068, -1.2), (2150, 0.15), (3347, 0.15), (3761, -1.2), (4210, -1.2)]:
    key(FLOOD, "location", f, (0.0, 2.0, z))

# ---- Berouw + debris appear only after the wave (hide_render keys)
for nm in ("berouw_hull", "berouw_funnel", "berouw_stripe"):
    o = O[nm]; o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    o.hide_render = False; o.keyframe_insert("hide_render", frame=2282)
o = O["ash_patch"]; o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
o.hide_render = False; o.keyframe_insert("hide_render", frame=4084)
for nm in DEBRIS:
    o = O[nm]; o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    o.hide_render = False; o.keyframe_insert("hide_render", frame=3096)
for nm in HULLDEBRIS:
    o = O[nm]; o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    o.hide_render = False; o.keyframe_insert("hide_render", frame=2282)

# ---- dawn light for B19 (sun dims, warms pale)
sun.data.energy = 4.2; sun.data.keyframe_insert("energy", frame=3760)
sun.data.energy = 2.8; sun.data.keyframe_insert("energy", frame=3820)
sun.data.energy = 2.8; sun.data.keyframe_insert("energy", frame=4210)
sun.data.color = (1.0, 0.60, 0.32); sun.data.keyframe_insert("color", frame=3760)
sun.data.color = (0.98, 0.78, 0.62); sun.data.keyframe_insert("color", frame=3820)
sun.data.color = (0.98, 0.78, 0.62); sun.data.keyframe_insert("color", frame=4210)

# ---- B1 (1-272): two warga RUN UP the hill - the hook shows the answer
run_keys(LARI, [(1, 2.2, -13.0), (140, 1.2, -19.0), (272, 0.5, -23.5)])
run_swings(PL, 1, 272)
run_keys(LARI2, [(1, 3.4, -12.0), (140, 2.4, -18.0), (272, 1.6, -22.0)])
run_swings(PL2, 1, 272)
# LARI then waits at his dialogue spot from 273 on
for f, p in [(273, (-3.4, 10.8, 0.0)), (1447, (-3.4, 10.8, 0.0))]:
    key(LARI, "location", f, p)

# ---- beach warga (IK1-3): face the sea, pick fish (B5), freeze+point (B6), flee (B7)
for W, rz in ((IK1, math.pi + 0.3), (IK2, math.pi - 0.4), (IK3, math.pi + 0.9)):
    key(W, "rotation_euler", 608, (0, 0, rz))
    key(W, "rotation_euler", 1379, (0, 0, rz))
    key(W, "rotation_euler", 1380, (0, 0, rz - math.pi))
for W, dips, rz in ((IK1, (950, 1030), math.pi + 0.3), (IK2, (990, 1070), math.pi - 0.4), (IK3, (920, 1000, 1080), math.pi + 0.9)):
    key(W, "rotation_euler", 899, (0.0, 0, rz))
    for d in dips:
        key(W, "rotation_euler", d, (0.0, 0, rz))
        key(W, "rotation_euler", d + 12, (0.38, 0, rz))
        key(W, "rotation_euler", d + 24, (0.0, 0, rz))
    key(W, "rotation_euler", 1099, (0.0, 0, rz))
swing(P1["arm_1"], 899, 1099, 0.10, 60); swing(P1["arm_-1"], 899, 1099, 0.10, 60, start_sign=-1)
swing(P2["arm_1"], 899, 1099, 0.10, 66); swing(P2["arm_-1"], 899, 1099, 0.10, 66, start_sign=-1)
swing(P3["arm_1"], 899, 1099, 0.10, 54); swing(P3["arm_-1"], 899, 1099, 0.10, 54, start_sign=-1)
# B6: IK1 points at the empty horizon
for f, r in [(1112, (0.0, 0.0, 0.0)), (1150, (-2.0, 0.0, 0.0)), (1220, (-2.0, 0.0, 0.0))]:
    key(P1["arm_-1"], "rotation_euler", f, r)
# B7 flee: beach warga run inland off the sand
run_keys(IK1, [(1380, -1.6, 17.5), (1540, -1.2, 11.0)])
run_keys(IK2, [(1380, 0.8, 18.6), (1540, 0.6, 11.5)])
run_keys(IK3, [(1380, 2.6, 17.2), (1540, 2.2, 11.2)])
run_swings(P1, 1380, 1540); run_swings(P2, 1380, 1540); run_swings(P3, 1380, 1540)
# B8: LARI runs from his spot toward the kampung as the wall hits
run_keys(LARI, [(1541, -3.4, 10.8), (1744, -1.5, -2.0)])
run_swings(PL, 1541, 1744)

# ---- DLG (1448-1540): warga_lari shouts - LIP-SYNC mouth from the VO envelope + panic arm
for f, p in [(1448, (0.0, 12.0, 0.0)), (1470, (0.0, 12.0, 0.07)), (1490, (0.0, 12.0, 0.0)),
             (1510, (0.0, 12.0, 0.07)), (1530, (0.0, 12.0, 0.0)), (1540, (0.0, 12.0, 0.0))]:  # R5: DLG on open beach ground (old spot was wedged between roofs)
    key(LARI, "location", f, p)
for f, r in [(1448, (0.0, 0.0, 0.52)), (1540, (0.0, 0.0, 0.52))]:
    key(LARI, "rotation_euler", f, r)
for f, r in [(1448, (0.0, 0.0, 0.0)), (1462, (-2.1, 0.0, 0.15)), (1480, (-1.95, 0.0, -0.12)),
             (1498, (-2.1, 0.0, 0.15)), (1516, (-1.95, 0.0, -0.12)), (1534, (-2.05, 0.0, 0.10)), (1540, (0.0, 0.0, 0.0))]:
    key(PL["arm_-1"], "rotation_euler", f, r)
MOUTH = O["warga_lari_mouth"]
LIP = [0.61, 0.63, 0.6, 0.54, 0.43, 0.96, 1.39, 2.18, 2.08, 1.93, 1.7, 1.36, 1.52, 1.54, 1.57, 1.8, 1.95, 1.87, 2.02, 1.82, 0.87, 0.52, 0.43, 0.38, 0.38, 0.41, 0.46, 0.49, 0.49, 0.5, 0.43, 1.02, 1.91, 2.25, 1.98, 2.03, 1.74, 2.08, 1.74, 0.74, 1.26, 1.56, 0.89, 0.75, 1.46, 1.3, 0.63, 0.85, 1.92, 1.88, 1.64, 1.46, 0.6, 0.44, 0.49, 0.45, 0.38, 0.38, 0.38, 0.38, 0.35, 0.35, 0.38, 0.41, 0.43, 0.45, 0.51, 0.61, 0.74, 0.75, 0.51, 1.61, 2.11, 2.18, 1.9, 1.46, 1.0, 0.97, 1.29, 1.56, 1.74, 1.54, 1.2, 1.77, 1.93, 1.79, 1.47, 1.45, 1.39, 1.41, 1.42, 1.48, 1.07]
for i, s in enumerate(LIP):
    key(MOUTH, "scale", 1448 + i, (0.075, 0.014, 0.020 * s))

# ---- fish flop (B4)
for i in (1, 2, 3):
    fo = O[f"fish_{i}"]
    f0 = 813 + i * 7
    for k in range(6):
        key(fo, "rotation_euler", f0 + k * 12, (0, 0, 0.4 if k % 2 == 0 else 2.2))
    key(fo, "rotation_euler", 897, (0, 0, 0.4))

# ---- B10 (1845-2056): the crowd runs up the hill path, en masse
run_keys(IK1, [(1845, -0.8, 4.0), (1950, 0.0, -10.0), (2056, 0.4, -20.6)])
run_keys(IK2, [(1845, 2.0, 3.0), (1950, 1.6, -9.0), (2056, 1.8, -20.0)])
run_keys(IK3, [(1845, 1.2, 5.0), (1950, 0.8, -11.0), (2056, 1.0, -21.0)])
run_keys(WARUNG, [(1845, 0.9, 3.1), (1950, 0.2, -8.0), (2056, -0.6, -19.5)])
run_keys(LARI, [(1845, -1.5, -2.0), (1950, -0.6, -12.0), (2056, -0.2, -21.5)])
run_keys(LARI2, [(1845, 1.6, -22.0), (2056, 1.6, -22.0)])
for P in (P1, P2, P3, PW, PL):
    run_swings(P, 1845, 2056)
swing(PW["arm_1"], 1, 1844, 0.06, 90); swing(PW["arm_-1"], 1, 1844, 0.06, 90, start_sign=-1)

# ---- B17 (3365-3619): the crowd RUNS up the hill behind Codet (R2: they stood frozen)
run_keys(IK1, [(3365, 0.4, -20.6), (3619, 0.4, -23.5)])
run_keys(IK2, [(3365, 1.8, -20.0), (3619, 1.8, -23.0)])
run_keys(IK3, [(3365, 1.0, -21.0), (3619, 1.0, -24.0)])
run_keys(WARUNG, [(3365, -0.6, -19.5), (3619, -0.6, -22.5)])
run_keys(LARI, [(3365, -0.2, -21.5), (3619, -0.2, -24.5)])
run_keys(LARI2, [(3365, 1.6, -22.0), (3619, 1.6, -25.0)])
for P in (P1, P2, P3, PW, PL, WARGA["warga_lari2"][1]):
    run_swings(P, 3365, 3619)
# ---- B11 (2068-2282): the palm climber clings on; kampung drowns below
for f, p in [(1, (-5.5, 7.5, -3.0)), (2067, (-5.5, 7.5, -3.0)), (2068, (-5.5, 7.55, 2.25)), (4210, (-5.5, 7.55, 2.25))]:
    key(PANJAT, "location", f, p)
for P_, sgn in ((PP["arm_1"], 1), (PP["arm_-1"], -1)):
    key(P_, "rotation_euler", 2068, (-2.6, 0, 0.2 * sgn))
swing(PP["leg_1"], 2068, 2282, 0.08, 80); swing(PP["leg_-1"], 2068, 2282, 0.08, 80, start_sign=-1)

# ---- B13: IK2 stands tiny beside the Berouw hull (scale)
for f, p in [(2283, (15.0, 16.0, 0.0)), (2705, (15.0, 16.0, 0.0))]:  # R4: was missing in B12
    key(IK2, "location", f, p)

# ---- Sebesi warga: alive in B14, gone in B15
swing(WARGA["warga_seb1"][1]["arm_1"], 2732, 2959, 0.08, 70)
for W in (SEB1, SEB2):
    key(W, "location", 1, (W.location.x, W.location.y, 0.25))
    key(W, "location", 2972, (W.location.x, W.location.y, 0.25))
    key(W, "location", 2973, (W.location.x, W.location.y, -3.0))
    key(W, "location", 4210, (W.location.x, W.location.y, -3.0))

# ---- B18/B19: survivors at the hilltop, then descend at dawn to the dry well
for f, p in [(1, (0.2, -24.5, -3.0)), (3637, (0.2, -24.5, -3.0)), (3638, (0.2, -24.5, hill_z(0.2, -24.5))), (3760, (0.2, -24.5, hill_z(0.2, -24.5)))]:
    key(TURUN1, "location", f, p)
for f, p in [(1, (1.4, -23.8, -3.0)), (3637, (1.4, -23.8, -3.0)), (3638, (1.4, -23.8, hill_z(1.4, -23.8))), (3760, (1.4, -23.8, hill_z(1.4, -23.8)))]:
    key(TURUN2, "location", f, p)
run_keys(TURUN1, [(3761, 0.2, -24.5), (3860, 0.6, -14.0), (3950, 1.0, -4.0), (4067, 2.6, 3.4)])
run_keys(TURUN2, [(3761, 1.4, -23.8), (3860, 1.8, -13.0), (3950, 2.2, -3.0), (4067, 4.3, 3.6)])
run_swings(PT1, 3761, 4067, amp=0.35); run_swings(PT2, 3761, 4067, amp=0.35)
# B19 end: TURUN1 stoops at the dry well
for f, r in [(4000, (0.0, 0, 0.0)), (4030, (0.30, 0, 0.0)), (4067, (0.30, 0, 0.0))]:
    key(TURUN1, "rotation_euler", f, r)
# ---- B20: TURUN1 steps across the ash patch
run_keys(TURUN1, [(4084, 1.8, 6.8), (4189, 0.9, 9.6), (4210, 0.9, 9.6)])
swing(PT1["leg_1"], 4084, 4189, 0.30, 18); swing(PT1["leg_-1"], 4084, 4189, 0.30, 18, start_sign=-1)

# ---- camera per beat (cuts = keys 1 frame apart; every beat glides except DLG)
camkeys([(1, (10.5, -5.5, 2.8)), (272, (9.0, -8.5, 3.4)),
         (303, (8.0, 34.0, 4.5)), (445, (6.0, 20.0, 3.6)),
         (446, (14.0, 24.0, 4.0)), (587, (12.0, 20.0, 3.6)),
         (608, (4.5, 9.0, 2.4)), (783, (3.5, 11.5, 2.2)),
         (813, (-0.6, 22.9, 1.2)), (897, (-0.6, 22.9, 1.2)),
         (899, (0.0, 8.0, 2.2)), (1099, (-0.5, 9.0, 2.0)),
         (1112, (0.5, 10.0, 1.8)), (1220, (0.0, 11.0, 1.7)),
         (1235, (-2.0, 9.0, 3.6)), (1430, (-1.5, 10.0, 4.0)),
         (1448, (2.0, 8.5, 1.5)), (1540, (2.0, 9.0, 1.5)),
         (1541, (10.0, -12.0, 9.0)), (1744, (8.0, -8.0, 8.0)),
         (1756, (10.0, -12.0, 9.0)), (1827, (8.0, -8.0, 8.0)),
         (1845, (8.0, -24.0, 4.2)), (2056, (7.0, -21.0, 4.0)),
         (2068, (-9.5, 2.0, 3.4)), (2282, (-8.5, 3.0, 3.4)),
         (2283, (25.0, 20.0, 3.0)), (2489, (24.0, 19.0, 2.8)),
         (2509, (20.5, 16.8, 2.8)), (2705, (19.5, 16.8, 2.5)),
         (2731, (5.5, 9.0, 2.4)), (2732, (130.0, 56.0, 2.8)), (2959, (132.0, 60.0, 2.6)),
         (2973, (133.0, 62.0, 2.2)), (3096, (133.0, 62.0, 2.2)),
         (3097, (0.0, -4.0, 4.5)), (3347, (1.0, -2.0, 4.2)),
         (3365, (4.0, 2.5, 2.6)), (3619, (4.0, 1.5, 2.4)),
         (3638, (3.0, -26.5, 5.9)), (3742, (2.6, -25.8, 5.7)),
         (3761, (2.0, 2.0, 2.2)), (4067, (1.5, 7.5, 2.2)),
         (4084, (3.4, 12.4, 1.0)), (4210, (3.3, 12.2, 0.95))],
        [(1, (1.8, -15.0, 1.5)), (272, (0.6, -23.0, 3.6)),
         (303, (-14.0, 82.0, 9.0)), (445, (-10.0, 60.0, 7.0)),
         (446, (2.0, 4.0, 1.0)), (587, (0.5, 6.0, 1.0)),
         (608, (0.5, 25.0, 0.4)), (783, (0.0, 27.0, 0.4)),
         (813, (-0.2, 19.4, 0.10)), (897, (-0.2, 19.4, 0.10)),
         (899, (-0.5, 18.0, 0.6)), (1099, (-0.5, 18.0, 0.6)),
         (1112, (-1.6, 17.5, 1.25)), (1220, (-1.6, 17.5, 1.25)),
         (1235, (0.0, 20.0, 1.5)), (1430, (0.0, 24.0, 2.5)),
         (1448, (0.0, 12.0, 1.32)), (1540, (0.0, 12.0, 1.32)),
         (1541, (0.0, 16.0, 3.0)), (1744, (0.0, 16.0, 3.0)),
         (1756, (0.0, 14.0, 2.5)), (1827, (0.0, 14.0, 2.5)),
         (1845, (1.0, -11.0, 1.5)), (2056, (1.0, -15.0, 2.0)),
         (2068, (-5.5, 7.6, 2.4)), (2282, (-5.5, 7.6, 2.4)),
         (2283, (14.5, 16.5, 1.0)), (2489, (14.5, 16.5, 1.0)),
         (2509, (15.0, 16.5, 1.0)), (2705, (15.0, 16.5, 1.0)),
         (2731, (13.6, 16.9, 1.1)), (2732, (140.0, 80.0, 0.5)), (2959, (140.0, 80.0, 0.5)),
         (2973, (140.0, 80.0, 0.6)), (3096, (140.0, 80.0, 0.6)),
         (3097, (5.0, 4.5, 0.3)), (3347, (5.0, 4.5, 0.3)),
         (3365, (1.0, -9.0, 1.8)), (3619, (1.0, -9.0, 1.8)),
         (3638, (0.4, -24.0, 3.4)), (3742, (0.0, -2.0, 0.2)),
         (3761, (0.5, -14.0, 2.0)), (3950, (1.0, -8.0, 1.5)), (4067, (2.6, 3.4, 0.7)),
         (4084, (0.9, 9.4, 0.3)), (4210, (0.9, 9.4, 0.3))])


# ALL keyframes LINEAR (exact clearance math, no Bezier bowing)
for _ob in bpy.data.objects:
    if _ob.animation_data and _ob.animation_data.action:
        for _fc in _ob.animation_data.action.fcurves:
            for _kp in _fc.keyframe_points:
                _kp.interpolation = 'LINEAR'

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
scene.cycles.samples = 30
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.render.fps = 30
os.makedirs(OUT_DIR, exist_ok=True)
scene.render.filepath = os.path.join(OUT_DIR, "frame_")

if STILL:
    scene.frame_start = scene.frame_end = 1
elif os.environ.get("EP1_RANGE"):
    _a, _b = os.environ["EP1_RANGE"].split("-")
    scene.frame_start, scene.frame_end = int(_a), int(_b)
else:
    PART = int(os.environ.get("EP1_PART", "1"))
    if TOTAL_FRAMES > 400:
        HALF = math.ceil(TOTAL_FRAMES / 2); BASE = (PART - 1) * HALF
    else:
        HALF = TOTAL_FRAMES; BASE = 0
    per = math.ceil(HALF / SLICE_TOTAL)
    scene.frame_start = BASE + SLICE_INDEX * per + 1
    scene.frame_end = min(BASE + HALF, TOTAL_FRAMES, BASE + (SLICE_INDEX + 1) * per)
print(f"[codet-v3] slice {SLICE_INDEX}/{SLICE_TOTAL} frames {scene.frame_start}..{scene.frame_end} -> {OUT_DIR}")
bpy.ops.render.render(animation=True)
print("[codet-v3] DONE")

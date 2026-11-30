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
    c = cone(f"spike_{i}", ((t - 0.5) * 0.11, y, zc + h / 2 - 0.03), 0.072, h, HAIR,
             rot=((t - 0.42) * 0.80, 0, (t - 0.5) * 0.52))
    c.parent = MOHAWK
box("mohawk_base", (0, 0.0, 1.945), (0.075, 0.56, 0.07), HAIR, rot=(0, 0, 0), bevel=0.02).parent = MOHAWK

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
SAND  = tex_mat("sand", "noise", (0.72, 0.55, 0.30), (0.82, 0.66, 0.40), 7.0, 1.0)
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
WINLIT = emis_mat("win_lit", (1.0, 0.66, 0.30), 2.2)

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
wbox("path", (0.2, 1.0, 0.02), (2.4, 15.0, 0.04), SAND)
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
HILLM = tex_mat("hill", "noise", (0.16, 0.36, 0.10), (0.24, 0.46, 0.14), 6.0, 1.0)
WETSAND = tex_mat("wet_sand", "noise", (0.42, 0.33, 0.20), (0.50, 0.40, 0.25), 7.0, 0.7)
FISHM = mat("fish", (0.78, 0.82, 0.85), 0.3)
FOAM = mat("foam", (0.80, 0.87, 0.90), 0.6)
SHIPM = mat("ship", (0.07, 0.075, 0.085), 0.85)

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
    part("box", (0, -0.192, 1.315), (0.075, 0.014, 0.020), HAIR)  # mouth (user: warga had no mouths)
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
    o = wsphere(f"fish_{i}", (fx, fy, 0.10), 0.10, FISHM, scale=(1.7, 0.75, 0.35))
    o.rotation_euler = (0, 0, fr)

# the wave wall (animated later via WAVE empty: rushes from y=58 toward shore)
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 58, 0))
WAVE = bpy.context.object; WAVE.name = "WAVE"
wv = wbox("wave_wall", (0, 0, 4.25), (95.0, 2.6, 8.5), SEAM); wv.parent = WAVE
wf = wcyl("wave_foam", (0, -1.55, 7.6), 0.75, 95.0, FOAM, rot=(0, math.radians(90), 0)); wf.parent = WAVE
for _n in ("sea", "wave_wall", "wave_foam"): bpy.data.objects[_n].visible_shadow = False

# Berouw steamship, thrown onto the sand (storytelling prop, post-wave shots)
wbox("berouw_hull", (13.5, 16.8, 0.75), (1.7, 7.2, 1.5), SHIPM, rot=(0.10, 0, 0.55), bevel=0.2)
wcyl("berouw_funnel", (13.9, 15.6, 1.9), 0.28, 1.3, SHIPM, rot=(0.3, 0, 0.4))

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

# ---------------------------------------------------------------- animation EP.1 (keyframes per BLOCKING-ep1.md; VO-timed, 4210 frames)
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

# Codet: S1-S2 at kampung path, parked inside solid house S3-S8, hilltop S9, descent S10
for f, p in [(1, (0.4, 2.2, 0.0)), (500, (0.4, 2.2, 0.03)), (786, (0.4, 2.2, 0.0)),
             (792, (3.7, 7.2, 0.0)), (3106, (3.7, 7.2, 0.0)),
             (3112, (0.0, -30.5, 5.64)), (3700, (0.0, -30.5, 5.64)),
             (3780, (0.1, -27.2, 5.04)), (3860, (0.25, -23.8, 3.55)), (3905, (0.35, -20.8, 0.02)),
             (3950, (0.4, -19.0, 0.0)), (4210, (-1.6, 3.4, 0.0))]:
    key(ROOT, "location", f, p)
for f, r in [(1, (0, 0, 0.0)), (3111, (0, 0, 0.0)), (3112, (0, 0, math.pi)), (4210, (0, 0, math.pi))]:
    key(ROOT, "rotation_euler", f, r)
for lid in lids:  # blinks in S1 and S9/S10 only
    base = lid.scale.copy()
    for f, k in [(1, 1.0), (120, 1.0), (122, 1.55), (124, 1.0), (330, 1.0), (332, 1.55), (334, 1.0),
                 (3300, 1.0), (3302, 1.55), (3304, 1.0), (3900, 1.0), (3902, 1.55), (3904, 1.0), (4210, 1.0)]:
        key(lid, "scale", f, (base.x, base.y, base.z * k))
for f, rx in [(1, 0.0), (250, 0.035), (500, 0.0), (3300, 0.03), (3700, -0.03), (4210, 0.0)]:
    key(MOHAWK, "rotation_euler", f, (rx, 0, 0))

# sea recedes during S2, returns as the wave comes (base y=179 for the enlarged plane; front edge 19 -> 26 -> 21)
for f, y in [(501, 179.0), (786, 186.0), (1447, 186.0), (1555, 181.0), (4210, 181.0)]:
    key(SEA, "location", f, (0.0, y, 0.04))

# WAVE: SUNKEN (z=-9, invisible) until S5 so no blue wall sits on the horizon in S1-S4;
# rises as it rushes in S5, smashes through in S6, sinks again after passing (S10 walk must not cross it)
for f, (y, z) in [(1, (58.0, -9.0)), (1555, (58.0, -9.0)), (1640, (54.0, -0.5)), (1750, (51.0, 0.0)),
                  (1930, (30.0, 0.0)), (2290, (14.0, 0.0)), (2500, (-6.0, 0.0)), (3106, (-6.0, 0.0)),
                  (3350, (-6.0, -9.0)), (4210, (-6.0, -9.0))]:
    key(WAVE, "location", f, (0.0, y, z))

# warga at the beach: gentle life in S3 (bob + bend to pick fish)
for f, p in [(792, (-1.6, 17.5, 0.0)), (1100, (-1.6, 17.5, 0.035)), (1441, (-1.6, 17.5, 0.0)),
             (1931, (-1.6, 17.5, 0.0)), (2050, (-0.8, 4.0, 0.05)), (2180, (0.2, -10.0, 0.05)),
             (2260, (0.4, -20.6, 0.05)), (2290, (0.5, -22.5, 2.55)), (4210, (0.5, -22.5, 2.55))]:
    key(IK1, "location", f, p)
for f, p in [(792, (0.8, 18.6, 0.0)), (1441, (0.8, 18.6, 0.0)),
             (1931, (0.8, 18.6, 0.0)), (2100, (2.0, 14.2, 0.0)), (2290, (2.1, 13.8, 2.2)), (4210, (2.1, 13.8, 2.2))]:
    key(IK2, "location", f, p)
for f, r in [(792, (0.0, 0, -0.4)), (1000, (0.38, 0, -0.4)), (1200, (0.05, 0, -0.4)), (1441, (0.38, 0, -0.4)), (1930, (0.0, 0, -0.4)), (4210, (0.0, 0, -0.4))]:
    key(IK2, "rotation_euler", f, r)
for f, p in [(792, (2.6, 17.2, 0.0)), (1150, (2.6, 17.2, 0.03)), (1441, (2.6, 17.2, 0.0)),
             (1931, (2.6, 17.2, 0.0)), (2080, (1.2, 3.0, 0.05)), (2200, (1.0, -11.0, 0.05)), (2290, (1.8, -20.0, 0.0)), (4210, (1.8, -20.0, 0.0))]:
    key(IK3, "location", f, p)

for f, r in [(1, (0, 0, 0.3)), (1554, (0, 0, 0.3)), (1620, (0, 0, math.pi + 0.3)), (1925, (0, 0, math.pi + 0.3)), (1980, (0, 0, 0.3)), (4210, (0, 0, 0.3))]:
    key(IK1, "rotation_euler", f, r)
for f, r in [(1, (0, 0, 0.9)), (1554, (0, 0, 0.9)), (1620, (0, 0, math.pi + 0.9)), (1925, (0, 0, math.pi + 0.9)), (1980, (0, 0, 0.9)), (4210, (0, 0, 0.9))]:
    key(IK3, "rotation_euler", f, r)

# warga_lari panic during the dialogue close-up S4
for f, p in [(1447, (-3.4, 10.8, 0.0)), (1470, (-3.4, 10.8, 0.07)), (1490, (-3.4, 10.8, 0.0)),
             (1510, (-3.4, 10.8, 0.07)), (1530, (-3.4, 10.8, 0.0)), (1549, (-3.4, 10.8, 0.0))]:
    key(LARI, "location", f, p)
for f, r in [(1447, (0, 0, 0.0)), (1480, (0, 0, -0.09)), (1515, (0, 0, 0.09)), (1549, (0, 0, 0.0))]:
    key(LARI, "rotation_euler", f, r)

# ---------------------------------------------------------------- CHARACTER LIFE (user 30 Nov: "karakter diem aja, gak ada mulut")
# limb swing helper: rotation.x keys alternating +-amp every half period, neutral at both ends
def swing(obj, f0, f1, amp, period, start_sign=1):
    half = max(2, period // 2)
    key(obj, "rotation_euler", f0, (0.0, 0.0, 0.0))
    f = f0 + half; s = start_sign
    while f < f1:
        key(obj, "rotation_euler", f, (amp * s, 0.0, 0.0)); s = -s; f += half
    key(obj, "rotation_euler", f1, (0.0, 0.0, 0.0))

P1 = WARGA["warga_ikan_1"][1]; P2 = WARGA["warga_ikan_2"][1]; P3 = WARGA["warga_ikan_3"][1]
PL = WARGA["warga_lari"][1]; PW = WARGA["warga_warung"][1]
# beach idle life S3: gentle arm sway while collecting fish
for P in (P1, P2, P3):
    swing(P["arm_1"], 792, 1441, 0.07, 70)
    swing(P["arm_-1"], 792, 1441, 0.07, 70, start_sign=-1)
# the run inland S6 (f1931-2290): full leg/arm swings; IK2 climbs the palm instead (arms reach, legs step)
for P, sgn in ((P1, 1), (P3, -1)):
    swing(P["leg_1"], 1931, 2290, 0.55, 10, start_sign=sgn)
    swing(P["leg_-1"], 1931, 2290, 0.55, 10, start_sign=-sgn)
    swing(P["arm_1"], 1931, 2290, 0.45, 10, start_sign=-sgn)
    swing(P["arm_-1"], 1931, 2290, 0.45, 10, start_sign=sgn)
swing(P2["arm_1"], 1931, 2290, 0.50, 12)
swing(P2["arm_-1"], 1931, 2290, 0.50, 12, start_sign=-1)
swing(P2["leg_1"], 1931, 2290, 0.30, 12)
swing(P2["leg_-1"], 1931, 2290, 0.30, 12, start_sign=-1)
# warga_lari dialogue S4: right arm raised, waving in panic while he shouts
for f, r in [(1447, (0.0, 0.0, 0.0)), (1462, (-2.1, 0.0, 0.15)), (1480, (-1.95, 0.0, -0.12)),
             (1498, (-2.1, 0.0, 0.15)), (1516, (-1.95, 0.0, -0.12)), (1534, (-2.05, 0.0, 0.10)),
             (1549, (0.0, 0.0, 0.0))]:
    key(PL["arm_-1"], "rotation_euler", f, r)
# warga_warung idle sway near the path, whole episode
swing(PW["arm_1"], 1, 4210, 0.06, 90)
swing(PW["arm_-1"], 1, 4210, 0.06, 90, start_sign=-1)

# Codet limb pivots (re-parent arm/hand and leg/shoe/sole/pocket groups at shoulder/hip height).
# Parent inverse must be the pivot's LOCAL translation inverse (frame-independent): using
# matrix_world here would bake in ROOT's last-keyed pose and teleport the parts.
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
PIV_LEG_R = codet_pivot("piv_leg_R", (0.135, 0, 0.55), ["leg_1", "shoe_1", "sole_1", "pocket_1"])
PIV_LEG_L = codet_pivot("piv_leg_L", (-0.135, 0, 0.55), ["leg_-1", "shoe_-1", "sole_-1", "pocket_-1"])
# S1: Codet raises his right arm toward the sea mid-narration, lowers it before the cut
for f, r in [(1, (0.0, 0.0, 0.0)), (170, (0.0, 0.0, 0.0)), (215, (-1.85, 0.0, 0.0)),
             (300, (-1.85, 0.0, 0.0)), (345, (0.0, 0.0, 0.0)), (786, (0.0, 0.0, 0.0))]:
    key(PIV_ARM_R, "rotation_euler", f, r)
# S10 walk down + to the warung: legs stride, arms counter-swing
swing(PIV_LEG_R, 3701, 4210, 0.38, 16)
swing(PIV_LEG_L, 3701, 4210, 0.38, 16, start_sign=-1)
swing(PIV_ARM_R, 3701, 4210, 0.30, 16, start_sign=-1)
swing(PIV_ARM_L, 3701, 4210, 0.30, 16)

# camera per shot (cut = keys 1 frame apart) — V2 paths re-plotted with clearance from every
# house/palm/wave/hill volume (V1 paths flew THROUGH a house in S3, the wave wall in S7, and the hill in S10)
camkeys([(1, (4.8, -6.4, 1.8)), (500, (2.6, -4.6, 1.7)), (501, (8.0, 21.5, 1.9)), (786, (6.0, 22.5, 2.0)),
         (792, (-5.2, 15.8, 1.05)), (1100, (-1.69, 15.71, 1.17)), (1300, (0.8, 14.2, 1.5)), (1441, (2.2, 14.6, 1.6)),
         (1447, (-3.3, 8.2, 1.5)), (1549, (-3.3, 8.2, 1.5)),
         (1555, (1.5, 6.5, 1.1)), (1930, (1.0, 3.0, 1.3)),
         (1931, (-1.0, 24.0, 2.6)), (2050, (-0.5, 10.0, 2.4)), (2180, (0.3, -4.0, 2.8)), (2290, (0.5, -14.0, 3.4)),
         (2296, (2.0, 30.0, 5.5)), (2700, (24.0, 29.0, 5.8)),
         (2701, (16.0, 6.0, 3.2)), (3106, (24.0, 12.0, 3.4)),
         (3112, (6.5, -42.0, 9.5)), (3700, (7.5, -21.0, 7.0)),
         (3701, (6.0, -34.5, 7.0)), (3950, (4.6, -11.0, 2.8)), (4210, (2.6, -0.5, 2.0))],
        [(1, (0.4, 2.2, 1.15)), (500, (0.4, 2.2, 1.15)), (501, (0.2, 17.8, 1.0)), (786, (0.0, 18.2, 1.0)),
         (792, (0.5, 18.2, 0.8)), (1441, (0.8, 18.0, 0.9)),
         (1447, (-3.4, 10.8, 1.3)), (1549, (-3.4, 10.8, 1.3)),
         (1555, (0.0, 34.0, 3.2)), (1930, (0.0, 34.0, 3.2)),
         (1931, (-1.6, 17.5, 0.9)), (2050, (-0.8, 4.0, 1.0)), (2180, (0.2, -10.0, 1.6)), (2290, (0.5, -22.5, 3.9)),
         (2296, (13.5, 16.8, 0.8)), (2700, (13.5, 16.8, 0.8)),
         (2701, (30.0, 55.0, 5.0)), (3106, (36.0, 62.0, 5.0)),
         (3112, (0.0, -30.5, 6.9)), (3700, (0.0, -30.5, 6.9)),
         (3701, (0.0, -30.5, 6.74)), (3780, (0.1, -27.2, 6.14)), (3860, (0.25, -23.8, 4.65)),
         (3905, (0.35, -20.8, 1.12)), (3950, (0.4, -19.0, 1.1)), (4210, (-1.6, 3.6, 1.3))])

# ALL keyframes LINEAR: Bezier easing bowed the camera paths into geometry (probe f3780: camera
# evaluated INSIDE the hill). Linear makes every path piecewise-straight = clearance math exact.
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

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
TOTAL_FRAMES = 200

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
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 10, 0))
gnd = bpy.context.object; gnd.name = "ground"; gnd.data.materials.append(DIRT)
wbox("path", (0.2, 1.0, 0.02), (2.4, 15.0, 0.04), SAND)
wbox("beach", (0, 16.0, 0.03), (90.0, 7.0, 0.06), SAND)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 48, 0.04))
sea = bpy.context.object; sea.name = "sea"; sea.scale = (150, 58, 1); sea.data.materials.append(SEAM)
wcone("volcano", (-7, 60, 0), 17.0, 12.0, HAZE)
wcone("volcano_far", (28, 80, 0), 23.0, 15.0, HAZE_FAR)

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
    tx, tz = x + math.sin(lean) * h, math.cos(lean) * h + 0.1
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

# ---------------------------------------------------------------- animation (pure keyframes, slice-safe)
def key(obj, path, frame, value):
    if path == "location": obj.location = value
    elif path == "rotation_euler": obj.rotation_euler = value
    elif path == "scale": obj.scale = value
    obj.keyframe_insert(data_path=path, frame=frame)

for f, dz, rz in [(1, 0.0, 0.0), (50, 0.014, 0.010), (100, 0.0, 0.0), (150, 0.014, -0.010), (200, 0.0, 0.0)]:
    key(ROOT, "location", f, (0.4, 2.2, dz))
    key(ROOT, "rotation_euler", f, (0, 0, rz))
for lid in lids:  # blinks at f=40 and f=125 (lid stretches down over the eye)
    base = lid.scale.copy()
    for f, k in [(1, 1.0), (39, 1.0), (41, 1.55), (43, 1.0), (124, 1.0), (126, 1.55), (128, 1.0), (200, 1.0)]:
        key(lid, "scale", f, (base.x, base.y, base.z * k))
for f, rx in [(1, 0.0), (67, 0.035), (133, -0.035), (200, 0.0)]:
    key(MOHAWK, "rotation_euler", f, (rx, 0, 0))
for f, pos in [(1, (4.8, -6.4, 1.8)), (100, (0.2, -8.6, 1.5)), (200, (-4.2, -5.6, 1.9))]:
    key(cam, "location", f, pos)

# ---------------------------------------------------------------- render
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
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
else:
    per = math.ceil(TOTAL_FRAMES / SLICE_TOTAL)
    scene.frame_start = SLICE_INDEX * per + 1
    scene.frame_end = min(TOTAL_FRAMES, (SLICE_INDEX + 1) * per)
print(f"[codet-v3] slice {SLICE_INDEX}/{SLICE_TOTAL} frames {scene.frame_start}..{scene.frame_end} -> {OUT_DIR}")
bpy.ops.render.render(animation=True)
print("[codet-v3] DONE")

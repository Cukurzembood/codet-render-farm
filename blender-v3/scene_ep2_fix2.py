# Codet V3 — EP.2 'Bertahan di Tanah Abu' set (kampung abu variant). Animation lands after VO timings.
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
TOTAL_FRAMES = 4074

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

DIRT  = tex_mat("dirt", "noise", (0.36, 0.35, 0.33), (0.47, 0.45, 0.42), 5.0, 1.0)
SAND  = tex_mat("sand", "noise", (0.55, 0.53, 0.50), (0.64, 0.62, 0.59), 7.0, 1.0)
ANYAM = tex_mat("anyaman", "checker", (0.55, 0.48, 0.38), (0.42, 0.36, 0.27), 9.0, 0.9)
WOOD  = tex_mat("wood", "wave", (0.46, 0.27, 0.11), (0.60, 0.40, 0.18), 4.0, 0.9)
ROOFM = tex_mat("roof", "wave", (0.50, 0.44, 0.40), (0.59, 0.53, 0.49), 10.0, 0.95)
BRICK = tex_mat("brick", "noise", (0.50, 0.38, 0.32), (0.58, 0.46, 0.40), 8.0, 0.95)
BATIK = tex_mat("batik", "voronoi", (0.07, 0.11, 0.42), (0.90, 0.80, 0.58), 5.0, 0.8)
BARK  = tex_mat("bark", "wave", (0.30, 0.22, 0.14), (0.42, 0.32, 0.20), 6.0, 1.0)
LEAF  = mat("leaf", (0.22, 0.32, 0.10), 0.8)
SEAM  = mat("sea", (0.16, 0.28, 0.32), 0.2)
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
sramp.color_ramp.elements[0].position = 0.44; sramp.color_ramp.elements[0].color = (0.72, 0.70, 0.66, 1)
sramp.color_ramp.elements[1].position = 0.62; sramp.color_ramp.elements[1].color = (0.45, 0.48, 0.55, 1)
smid = sramp.color_ramp.elements.new(0.52); smid.color = (0.62, 0.61, 0.58, 1)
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


# ---------------------------------------------------------------- warga builder (ported from Ep.1 V2: mouths + limb pivots)
def make_warga(name, x, y, shirt, pants=(0.16, 0.13, 0.10), skin=(0.72, 0.48, 0.30), hijab=None, rotz=0.0, z=0.0):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x, y, z))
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

def swing(obj, f0, f1, amp, period, start_sign=1):
    # alternating limb swing between f0..f1 (keys every half period), neutral at both ends
    if obj is None: return
    steps = max(2, int((f1 - f0) / (period / 2)))
    for i in range(steps + 1):
        f = f0 + (f1 - f0) * i / steps
        v = 0.0 if i in (0, steps) else (amp * start_sign if i % 2 == 1 else -amp * start_sign)
        key(obj, "rotation_euler", round(f), (v, 0, 0))

# ---------------------------------------------------------------- EP.2 set: tanah abu
ASHM  = mat("ash", (0.58, 0.56, 0.53), 0.95)
ASHD  = mat("ash_dark", (0.40, 0.38, 0.36), 0.95)
STONE = tex_mat("stone", "noise", (0.42, 0.41, 0.39), (0.52, 0.50, 0.47), 6.0, 1.0)
WATD  = mat("water_dirty", (0.10, 0.13, 0.11), 0.25)
CLOTH = mat("tent_cloth", (0.45, 0.40, 0.33), 0.9)
LHWH  = mat("lighthouse", (0.75, 0.74, 0.70), 0.8)
HILLM2 = tex_mat("hill_ash", "noise", (0.30, 0.33, 0.22), (0.38, 0.40, 0.28), 6.0, 1.0)

# evacuation hill (from Ep.1 set), ash-dusted grass
wsphere("hill", (0, -32, -1.5), 10.0, HILLM2, scale=(2.8, 1.15, 0.72))

# ash drifts against walls / path edges
for i, (ax, ay, s) in enumerate([(1.6, 4.2, 1.3), (-4.9, 6.8, 1.0), (2.8, 9.0, 1.6), (-1.8, 11.8, 1.1), (4.4, 5.0, 0.9)]):
    wsphere(f"ashdrift_{i}", (ax, ay, 0.02), 0.55, ASHM, scale=(s, s * 0.8, 0.28))

# puing: two flattened-house rubble piles (broken beams + roof slabs, tilted)
for px, py in [(1.5, 10.6), (-2.2, 14.2)]:
    for j, (ox, oy, rz, ry) in enumerate([(0, 0, 0.3, 0.06), (0.5, 0.3, -0.2, -0.05), (-0.45, 0.25, 0.9, 0.10), (0.2, -0.4, 1.8, 0.04), (-0.3, -0.3, 2.4, -0.08)]):
        wbox(f"rubble_{px}_{j}", (px + ox, py + oy, 0.16 + 0.05 * j), (0.9, 0.28, 0.14), ASHD if j % 2 else WOOD, rot=(0, ry, rz), bevel=0.02)
    wbox(f"rubble_roof_{px}", (px, py, 0.38), (1.5, 1.0, 0.07), ROOFM, rot=(0.10, 0.05, 0.4), bevel=0.02)

# sumur (well) at (1.8, 6.4) — S2 dialogue set
wcyl("well_ring", (1.8, 6.4, 0.38), 0.55, 0.76, STONE)
wcyl("well_water", (1.8, 6.4, 0.58), 0.47, 0.05, WATD)
for sx in (-0.62, 0.62):
    wcyl("well_post", (1.8 + sx, 6.4, 0.95), 0.05, 1.9, WOOD)
wbox("well_beam", (1.8, 6.4, 1.92), (1.45, 0.08, 0.08), WOOD)
roof(1.8, 6.4, 1.7, 1.95, ROOFM, 0.35, 0.55)
wcyl("well_bucket", (1.8, 5.55, 0.22), 0.16, 0.30, WOOD)
wcyl("kendi", (2.45, 5.9, 0.16), 0.13, 0.32, BRICK)

# tenda darurat at (4.6, 9.8) — S3 set
for tx, ty in [(3.9, 9.1), (5.3, 9.1), (3.9, 10.5), (5.3, 10.5)]:
    wcyl("tent_pole", (tx, ty, 0.8), 0.04, 1.6, WOOD)
wbox("tent_roof", (4.6, 9.8, 1.68), (1.8, 1.9, 0.05), CLOTH, rot=(0.13, 0, 0.05), bevel=0.02)
wbox("tent_mat", (4.6, 9.8, 0.05), (1.5, 1.5, 0.06), BATIK)

# mercusuar Anyer silhouette, far beach (24, 27) — S4 closing beat
wcyl("lighthouse_body", (24, 27, 3.0), 1.05, 6.0, LHWH)
wcyl("lighthouse_top", (24, 27, 6.3), 0.62, 0.7, DARKW)
wsphere("lighthouse_lamp", (24, 27, 6.3), 0.30, WINLIT)

# warung after the wave: goods + sachets gone (hanyut), sign tilted
for ob in bpy.data.objects:
    if ob.name.startswith("goods_") or ob.name.startswith("sachet_"):
        ob.hide_render = True
    if ob.name == "warung_sign":
        ob.rotation_euler = (0, 0, 0.18)

# Ep.2 warga (static placements; action keys come with the animation pass after VO timings)
WARGA2 = {}
WARGA2["warga_sumur"] = make_warga("warga_sumur", 2.75, 4.9, (0.30, 0.36, 0.42), hijab=(0.80, 0.74, 0.64), skin=(0.76, 0.52, 0.34), rotz=-2.58)
WARGA2["warga_tenda"] = make_warga("warga_tenda", 4.35, 8.55, (0.42, 0.30, 0.16), skin=(0.62, 0.40, 0.24), rotz=-0.5)

# ---------------------------------------------------------------- lights (senja, measured) + camera
def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.light_add(type="SUN", location=(-14, -5, 10))
sun = bpy.context.object; sun.name = "sun_senja"
sun.data.energy = 2.6; sun.data.color = (0.88, 0.84, 0.78); sun.data.angle = 0.06
sun.rotation_euler = (math.radians(52), 0, math.radians(-72))
bpy.ops.object.light_add(type="AREA", location=(0, -11, 8))
fill = bpy.context.object; fill.name = "sky_fill"
fill.data.energy = 70; fill.data.shape = "DISK"; fill.data.size = 9
fill.data.color = (0.78, 0.86, 1.0)
look_at(fill, (0, 2, 1.0))
bpy.ops.object.light_add(type="POINT", location=(-2.7, 4.4, 1.75))
lamp = bpy.context.object; lamp.name = "warung_lamp"
lamp.data.energy = 9; lamp.data.color = (1.0, 0.70, 0.42); lamp.data.shadow_soft_size = 0.3
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.52, 0.52, 0.50, 1)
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

# ================================================================ EP.2 ANIMATION
# Shot map (VO final 2:16, user decision 30 Nov 2026): S1 c1 f1-656 | S2 c2+dlg f661-1149 |
# S3 c3 f1154-1882 | S4 c4 f1887-2970 | S5 c5 f2975-4073. Camera static ONLY in dlg (f972-1149).
def hill_z(x, y):
    q = 1 - (x / 28.0) ** 2 - ((y + 32) / 11.5) ** 2
    if q <= 0: return 0.0
    return max(0.0, -1.5 + 7.2 * math.sqrt(q))

# Codet limb pivots (ported from Ep.1 V2; parent inverse = local translation inverse)
from mathutils import Matrix
def codet_pivot(pname, loc, part_names):
    e = bpy.data.objects.new(pname, None); scene.collection.objects.link(e)
    e.parent = ROOT; e.location = loc
    inv = Matrix.Translation(loc).inverted()
    for pn in part_names:
        o = bpy.data.objects[pn]; o.parent = e; o.matrix_parent_inverse = inv
    return e

PIV_ARM_R = codet_pivot("piv_arm_R", (0.42, 0, 1.06), ["arm_1", "hand_1"])
PIV_ARM_L = codet_pivot("piv_arm_L", (-0.42, 0, 1.06), ["arm_-1", "hand_-1"])
PIV_LEG_R = codet_pivot("piv_leg_R", (0.135, 0, 0.55), ["leg_1", "shoe_1", "sole_1", "pocket_1"])
PIV_LEG_L = codet_pivot("piv_leg_L", (-0.135, 0, 0.55), ["leg_-1", "shoe_-1", "sole_-1", "pocket_-1"])

# --- extra warga + props for Ep.2 shots
_g, _p = make_warga("warga_bukit1", -1.9, -28.6, (0.35, 0.30, 0.22), skin=(0.66, 0.44, 0.27), rotz=math.pi, z=hill_z(-1.9, -28.6))
WARGA2["warga_bukit1"] = (_g, _p)
_g, _p = make_warga("warga_bukit2", 2.3, -31.0, (0.28, 0.38, 0.30), hijab=(0.55, 0.50, 0.44), skin=(0.74, 0.50, 0.32), rotz=math.pi, z=hill_z(2.3, -31.0))
WARGA2["warga_bukit2"] = (_g, _p)
_g, _p = make_warga("warga_demam", 4.75, 9.3, (0.40, 0.34, 0.28), skin=(0.70, 0.47, 0.29), rotz=0.25)
WARGA2["warga_demam"] = (_g, _p)
key(_g, "rotation_euler", 1, (-1.45, 0, 0.25))  # lying flat on the tent mat, head toward +Y
_g, _p = make_warga("warga_atap", -3.4, 12.6, (0.33, 0.27, 0.20), skin=(0.63, 0.41, 0.25), rotz=2.48, z=2.25)
WARGA2["warga_atap"] = (_g, _p)
# broom in the sweeper's hand (children of his arm pivot -> follow the sweep swing)
_ap = _p["arm_1"]
bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=1.1, location=(0, -0.18, -0.62))
_br = bpy.context.object; _br.rotation_euler = (0.5, 0, 0); _br.data.materials.append(WOOD); _br.parent = _ap
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.44, -1.02))
_bh = bpy.context.object; _bh.scale = (0.17, 0.05, 0.11); _bh.data.materials.append(ASHD); _bh.parent = _ap
# collapsing roof slab over rubble pile 2 (S4 beat: wet ash brings a ruined roof down)
roof_fall = wbox("roof_fall", (-2.2, 14.2, 1.05), (1.5, 1.0, 0.07), ROOFM, rot=(0.35, 0.05, 0.4), bevel=0.02)
deb1 = wbox("deb1", (-1.7, 13.8, 0.95), (0.4, 0.22, 0.1), WOOD, rot=(0.2, 0, 0.5), bevel=0.02)
deb2 = wbox("deb2", (-2.7, 14.6, 0.9), (0.34, 0.2, 0.09), ASHD, rot=(0.1, 0, 1.1), bevel=0.02)
# dry leaf for the S5 teaser beat (sterile Rakata, something small arrived flying)
leaf = wbox("leaf_dry", (3.0, 20.0, -3.0), (0.16, 0.11, 0.015), mat("leaf_dry", (0.45, 0.32, 0.14), 0.9), bevel=0.005)

# ash-fall flakes (sawtooth fall loops, LINEAR keys; parked underground outside their shot)
import random as _rnd
def flakes(n, x0, x1, y0, y1, ztop, f0, f1, seed):
    rng = _rnd.Random(seed)
    for i in range(n):
        fx, fy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        T = rng.randint(80, 120); ph = rng.randint(0, T)
        fl = wsphere(f"flake_{seed}_{i}", (fx, fy, -3.0), 0.022, ASHM, scale=(1, 1, 0.6))
        if f0 > 1: key(fl, "location", 1, (fx, fy, -3.0))
        t = f0 - ph
        while t < f1:
            ta, tb = max(t, f0), min(t + T, f1)
            if tb > ta:
                key(fl, "location", ta, (fx + 0.25 * ((ta - t) / T), fy, ztop - 4.4 * ((ta - t) / T)))
                key(fl, "location", tb, (fx + 0.25 * ((tb - t) / T), fy, ztop - 4.4 * ((tb - t) / T)))
            t += T
        key(fl, "location", min(t, TOTAL_FRAMES), (fx + 0.3, fy, -3.0))
flakes(14, -5, 5, -30, -14, 6.5, 1, 656, 11)       # S1 hill ash fall
flakes(12, -6, 2, 6, 14, 4.5, 1887, 2620, 44)      # S4 roof ash fall

# --- Codet ROOT path (single key list, no conflicts) + facing
for f, p in [(1, (0, -30.5, hill_z(0, -30.5))), (164, (0.1, -27.2, hill_z(0.1, -27.2))),
             (328, (0.25, -23.8, hill_z(0.25, -23.8))), (450, (0.35, -20.8, hill_z(0.35, -20.8))),
             (540, (0.4, -19, 0.0)), (656, (0.4, -13.5, 0.0)), (960, (0.75, 4.55, 0.0)),
             (1149, (0.75, 4.55, 0.0)), (1180, (1.2, 9.8, 0.0)), (1230, (3.3, 8.6, 0.0)), (1887, (3.3, 8.6, 0.0)),
             (2060, (-0.6, 9.5, 0.0)), (2975, (-0.6, 9.5, 0.0)), (3200, (0.2, 15.5, 0.0)),
             (4073, (0.2, 15.5, 0.0))]:
    key(ROOT, "location", f, p)
for f, rz in [(1, math.pi), (900, math.pi), (960, 1.95), (1149, 1.95), (1230, 2.22), (1280, 1.99),
              (1600, 1.99), (1700, -3.09), (1887, -3.09),
              (2060, -1.78), (2120, -2.41), (2975, -2.41), (3200, -2.64), (4073, -2.64)]:
    key(ROOT, "rotation_euler", f, (0, 0, rz))
# Codet limb motion: walk cycles on the moves, gentle sway on the stands
for (a, b) in [(1, 656), (661, 960), (1149, 1230), (1887, 2060), (2975, 3200)]:
    swing(PIV_LEG_R, a, b, 0.36, 15); swing(PIV_LEG_L, a, b, 0.36, 15, start_sign=-1)
    swing(PIV_ARM_R, a, b, 0.28, 15, start_sign=-1); swing(PIV_ARM_L, a, b, 0.28, 15)
for (a, b) in [(972, 1149), (1280, 1882), (2120, 2970)]:
    swing(PIV_ARM_R, a, b, 0.05, 90); swing(PIV_ARM_L, a, b, 0.05, 90, start_sign=-1)
swing(PIV_ARM_L, 3260, 4073, 0.05, 90, start_sign=-1)
swing(PIV_ARM_R, 3680, 4073, 0.05, 90)  # R arm sway only AFTER the S5 raise (else sway keys kill the raise)
# S5: Codet raises his right arm toward Rakata on the take-home/teaser beat
for f, r in [(3260, (0.0, 0.0, 0.0)), (3340, (-1.7, 0.0, 0.0)), (3560, (-1.7, 0.0, 0.0)), (3640, (0.0, 0.0, 0.0))]:
    key(PIV_ARM_R, "rotation_euler", f, r)

# --- hill warga descend with Codet in S1 (surface-exact keys + walk swings)
for nm, pts in [("warga_bukit1", [(-1.9, -28.6), (-1.7, -25.3), (-1.5, -22.2), (-1.2, -19.5), (-1.0, -14.0)]),
                ("warga_bukit2", [(2.3, -31.0), (2.1, -27.5), (1.9, -24.0), (1.7, -20.5), (1.6, -15.0)])]:
    g, pv = WARGA2[nm]
    for f, (x, y) in zip([1, 190, 380, 520, 656], pts):
        key(g, "location", f, (x, y, hill_z(x, y)))
    swing(pv["leg_1"], 1, 656, 0.34, 16); swing(pv["leg_-1"], 1, 656, 0.34, 16, start_sign=-1)
    swing(pv["arm_1"], 1, 656, 0.26, 16, start_sign=-1); swing(pv["arm_-1"], 1, 656, 0.26, 16)

# --- S2: warga_sumur draws water (scoop swing), then the dialogue beat (raise + head shake)
_gs, _ps = WARGA2["warga_sumur"]
swing(_ps["arm_1"], 661, 960, 0.5, 44)
for f, r in [(972, (0.0, 0.0, 0.0)), (1000, (-0.85, 0.0, 0.0)), (1100, (-0.85, 0.0, 0.0)), (1149, (0.0, 0.0, 0.0))]:
    key(_ps["arm_-1"], "rotation_euler", f, r)
for f, rz in [(900, -2.58), (967, -1.40), (1010, -1.45), (1050, -1.35), (1090, -1.40), (1149, -1.40)]:
    key(_gs, "rotation_euler", f, (0, 0, rz))

# --- S2 dialogue lip-sync (RMS envelope of vo-final, normalized to the dialogue segment)
LIP2 = [0.359, 0.361, 0.363, 0.363, 0.378, 0.363, 0.363, 0.363, 0.363, 0.363, 0.363, 0.365, 0.363, 0.365, 0.55, 1.022, 1.853, 1.81, 1.623, 1.351, 1.377, 1.017, 1.075, 1.377, 1.264, 1.491, 1.829, 1.814, 2.042, 2.25, 2.212, 2.059, 1.287, 1.09, 0.941, 0.696, 0.65, 0.662, 0.616, 0.552, 0.488, 0.424, 0.393, 0.369, 0.361, 0.359, 0.359, 0.359, 0.369, 0.369, 0.361, 0.361, 0.363, 0.361, 0.367, 0.376, 0.365, 0.365, 0.752, 1.515, 1.846, 1.84, 1.755, 1.746, 2.071, 1.802, 1.124, 1.36, 1.683, 2.095, 2.199, 2.231, 2.095, 1.965, 1.496, 0.76, 0.456, 1.638, 1.742, 1.587, 1.166, 1.068, 0.99, 1.041, 0.998, 0.983, 0.924, 1.056, 0.907, 1.523, 1.91, 1.842, 1.87, 1.978, 2.067, 1.891, 1.53, 1.077, 0.792, 0.512, 0.456, 0.418, 0.388, 0.397, 0.427, 0.471, 0.497, 0.499, 0.499, 0.475, 0.444, 0.418, 0.393, 0.382, 0.367, 0.363, 0.365, 0.365, 0.363, 0.365, 0.365, 0.465, 1.425, 1.748, 1.355, 1.262, 1.243, 0.977, 0.456, 0.813, 1.462, 1.606, 1.081, 1.081, 1.036, 1.627, 1.865, 1.723, 0.998, 0.96, 1.615, 1.6, 1.498, 1.296, 1.527, 1.515, 1.415, 1.595, 1.88, 1.785, 1.474, 1.496, 1.653, 1.604, 1.436, 1.442, 1.636, 1.776, 1.591, 1.5, 1.485, 1.812, 1.744, 1.483, 1.109, 0.497, 0.473, 0.866, 1.289, 1.296, 1.113, 1.279, 1.306, 1.268, 0.994, 0.777, 0.55, 0.356]
_mouth2 = bpy.data.objects["warga_sumur_mouth"]
for _i, _v in enumerate(LIP2):
    key(_mouth2, "scale", 972 + _i, (0.075, 0.014, 0.020 * _v))

# --- S3: warga_tenda fans the fever patient; the patient barely stirs
_gt, _pt = WARGA2["warga_tenda"]
swing(_pt["arm_1"], 1154, 1882, 0.5, 13)
_gd, _pd = WARGA2["warga_demam"]
swing(_pd["arm_1"], 1154, 1882, 0.07, 60)

# --- S4: sweeper sweeps the ridge; the ruined roof gives way mid-shot
_ga, _pa = WARGA2["warga_atap"]
swing(_pa["arm_1"], 1887, 2620, 0.45, 26)
swing(_pa["arm_-1"], 1887, 2620, 0.3, 26)
for f, p, r in [(1887, (-2.2, 14.2, 1.05), (0.35, 0.05, 0.4)), (2349, (-2.2, 14.2, 1.05), (0.35, 0.05, 0.4)),
                (2372, (-2.15, 14.25, 0.42), (0.9, 0.2, 0.55)), (2400, (-2.15, 14.25, 0.36), (0.95, 0.2, 0.58)),
                (4073, (-2.15, 14.25, 0.36), (0.95, 0.2, 0.58))]:
    key(roof_fall, "location", f, p); key(roof_fall, "rotation_euler", f, r)
for ob, p0, p1 in [(deb1, (-1.7, 13.8, 0.95), (-1.65, 13.85, 0.30)), (deb2, (-2.7, 14.6, 0.9), (-2.75, 14.65, 0.28))]:
    key(ob, "location", 2355, p0); key(ob, "location", 2380, p1); key(ob, "location", 4073, p1)

# --- S4 tail fix: warga_atap slides down with the slab, lands by the rubble, stays in frame
for f, p in [(2349, (-3.4, 12.6, 2.25)), (2400, (-2.9, 13.4, 0.5)), (2970, (-2.9, 13.4, 0.5))]:
    key(_ga, "location", f, p)

# --- S5: dry leaf tumbles across the beach on the teaser line
for f, p, r in [(3849, (3.0, 20.0, -3.0), (0, 0, 0)), (3850, (3.0, 20.0, 1.3), (0, 0, 0)),
                (3950, (-0.5, 23.5, 1.0), (2.2, 1.1, 0.7)), (4050, (-4.0, 26.5, 0.35), (4.4, 2.2, 1.4)),
                (4073, (-4.4, 27.0, 0.3), (4.8, 2.4, 1.5))]:
    key(leaf, "location", f, p); key(leaf, "rotation_euler", f, r)

# --- Codet blinks across the whole episode + mohawk sway
for lid in lids:
    base = lid.scale.copy()
    key(lid, "scale", 1, (base.x, base.y, base.z))
    _f = 70
    while _f < 4050:
        key(lid, "scale", _f, (base.x, base.y, base.z))
        key(lid, "scale", _f + 2, (base.x, base.y, base.z * 1.55))
        key(lid, "scale", _f + 4, (base.x, base.y, base.z))
        _f += 113
    key(lid, "scale", 4073, (base.x, base.y, base.z))
for f, rx in [(1, 0.0), (1000, 0.03), (2000, -0.03), (3000, 0.03), (4073, 0.0)]:
    key(MOHAWK, "rotation_euler", f, (rx, 0, 0))

# --- camera + target per shot (cuts = keys 1 frame apart; every shot glides except dlg)
def camkeys(cam_list, tgt_list):
    for f, p in cam_list: key(cam, "location", f, p)
    for f, p in tgt_list: key(target, "location", f, p)
camkeys(
    [(1, (5.5, -24.5, 5.2)), (328, (4.6, -19.5, 3.4)), (656, (4.2, -8.5, 2.4)),
     (661, (0.3, 9.0, 1.8)), (967, (0.7, 8.3, 1.6)), (972, (1.2, 2.6, 1.5)), (1149, (1.2, 2.6, 1.5)),
     (1154, (2.0, 20.0, 3.0)), (1500, (2.5, 19.5, 2.9)), (1882, (3.0, 19.0, 2.8)),
     (1887, (0.6, 17.8, 2.8)), (2350, (-0.8, 17.2, 2.6)), (2450, (-1.0, 17.0, 2.6)), (2750, (-1.2, 16.9, 2.6)), (2970, (0.5, 24.5, 5.5)),
     (2975, (-2.8, 21.6, 2.4)), (3400, (-3.8, 20.4, 2.1)), (3750, (-3.0, 19.9, 2.0)), (4073, (-2.6, 19.6, 1.95))],
    [(1, (0, -30.5, 6.7)), (164, (0.1, -27.2, 6.1)), (328, (0.25, -23.8, 4.65)), (450, (0.35, -20.8, 1.25)),
     (540, (0.4, -19, 1.1)), (656, (0.4, -13.5, 1.1)),
     (661, (2.2, 5.5, 1.0)), (967, (2.35, 5.3, 1.05)), (972, (2.7, 4.95, 1.35)), (1149, (2.7, 4.95, 1.35)),
     (1154, (3.7, 9.2, 0.9)), (1500, (3.8, 9.25, 0.9)), (1882, (3.9, 9.3, 0.9)),
     (1887, (-3.2, 12.7, 3.0)), (2350, (-2.6, 13.6, 1.6)), (2450, (-2.2, 14.2, 0.9)), (2750, (-2.2, 14.0, 1.0)), (2970, (20, 26, 3.5)),
     (2975, (-0.6, 9.5, 1.1)), (3200, (0.2, 15.5, 1.3)), (3400, (0.2, 15.5, 1.3)), (4073, (0.2, 15.5, 1.35))])

# ALL keyframes LINEAR (lesson from Ep.1 V2: Bezier bows paths into geometry; linear = clearance math exact)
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

# FIX2 ranges (Ep.2 QC rework): A = S2 dialogue lip-sync, B = S4 tail, C = S5 mohawk fan
FIX_RANGES = {"A": (972, 1149), "B": (2349, 2970), "C": (2975, 4073)}
if STILL:
    scene.frame_start = scene.frame_end = 1
else:
    FS, FE = FIX_RANGES[os.environ.get("FIX_RANGE", "A")]
    per = math.ceil((FE - FS + 1) / SLICE_TOTAL)
    scene.frame_start = FS + SLICE_INDEX * per
    scene.frame_end = min(FE, FS + (SLICE_INDEX + 1) * per - 1)
print(f"[codet-v3] fix2 slice {SLICE_INDEX}/{SLICE_TOTAL} frames {scene.frame_start}..{scene.frame_end} -> {OUT_DIR}")
bpy.ops.render.render(animation=True)
print("[codet-v3] DONE")

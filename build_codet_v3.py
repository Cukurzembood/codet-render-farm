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

SKIN   = mat("skin",   (0.930, 0.650, 0.430), 0.5)
SKIN_D = mat("skin_d", (0.850, 0.570, 0.380), 0.55)
HAIR   = mat("hair",   (0.015, 0.015, 0.025), 0.45)
NAVY   = mat("navy",   (0.055, 0.075, 0.190), 0.6)
NAVY_D = mat("navy_d", (0.035, 0.050, 0.130), 0.65)
WHITE  = mat("white",  (0.960, 0.960, 0.950), 0.5)
ORANGE = mat("orange", (1.000, 0.360, 0.040), 0.5)
OLIVE  = mat("olive",  (0.300, 0.360, 0.130), 0.65)
OLIVE_D= mat("olive_d",(0.240, 0.290, 0.100), 0.7)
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
    c = cone(f"spike_{i}", (0, y, zc + h / 2 - 0.03), 0.072, h, HAIR,
             rot=((t - 0.42) * 0.80, 0, (t - 0.5) * 0.22))
    c.parent = MOHAWK
box("mohawk_base", (0, 0.0, 1.945), (0.075, 0.56, 0.07), HAIR, rot=(0, 0, 0), bevel=0.02).parent = MOHAWK

# ---------------------------------------------------------------- BODY
cyl("neck", (0, 0, 1.10), 0.095, 0.14, SKIN)
torso = sphere("torso", (0, 0, 0.84), 0.50, NAVY, scale=(0.78, 0.58, 0.86))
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

# ---------------------------------------------------------------- stage / lights / camera
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
ground = bpy.context.object; ground.name = "shadow_catcher"
ground.is_shadow_catcher = True
gm = bpy.data.materials.new("catcher"); gm.use_nodes = True; ground.data.materials.append(gm)

def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

def area(name, loc, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.name = name
    l.data.energy = energy; l.data.shape = "DISK"; l.data.size = size
    l.data.color = color
    look_at(l, (0, 0, 1.0))
    return l

area("key", (2.3, -2.6, 3.4), 420, 2.6, (1.0, 0.97, 0.92))
area("fill", (-2.8, -1.4, 1.7), 130, 2.2, (0.92, 0.96, 1.0))
area("rim", (0.6, 2.6, 2.8), 320, 1.8, (0.95, 0.98, 1.0))
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.82, 0.85, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22
scene.view_settings.exposure = -0.35

bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 1.05))
target = bpy.context.object; target.name = "cam_target"
bpy.ops.object.camera_add(location=(0.55, -4.35, 1.35))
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
    key(ROOT, "location", f, (0, 0, dz))
    key(ROOT, "rotation_euler", f, (0, 0, rz))
for lid in lids:  # blinks at f=40 and f=125 (lid stretches down over the eye)
    base = lid.scale.copy()
    for f, k in [(1, 1.0), (39, 1.0), (41, 1.55), (43, 1.0), (124, 1.0), (126, 1.55), (128, 1.0), (200, 1.0)]:
        key(lid, "scale", f, (base.x, base.y, base.z * k))
for f, rx in [(1, 0.0), (67, 0.035), (133, -0.035), (200, 0.0)]:
    key(MOHAWK, "rotation_euler", f, (rx, 0, 0))
for f, x in [(1, 0.55), (100, -0.40), (200, 0.55)]:
    key(cam, "location", f, (x, -4.35, 1.35))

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
scene.render.film_transparent = True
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

# Riad courtyard (Marrakech) - procedural demo scene
# How to use: open Blender > Scripting tab > New > paste this file > Run Script (Alt+P).
# Then press Numpad 0 to look through the camera, and F12 to render.
# Works with Blender 4.x and 5.x. Everything is built from code, no downloads needed.

import bpy, math, random

random.seed(7)

# ---------- clean scene ----------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for block in list(coll):
        if block.users == 0:
            coll.remove(block)

scene = bpy.context.scene

# ---------- helpers ----------
def set_input(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return

def material(name, color, rough=0.6, emit=None, strength=0.0, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    set_input(p, ["Base Color"], (*color, 1))
    set_input(p, ["Roughness"], rough)
    set_input(p, ["Metallic"], metallic)
    if emit:
        set_input(p, ["Emission Color", "Emission"], (*emit, 1))
        set_input(p, ["Emission Strength"], strength)
    return m

def zellige(name, c1, c2, scale):
    """Checker tile pattern like Moroccan zellige."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    set_input(p, ["Roughness"], 0.18)
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = scale
    chk.inputs["Color1"].default_value = (*c1, 1)
    chk.inputs["Color2"].default_value = (*c2, 1)
    nt.links.new(chk.outputs["Color"], p.inputs["Base Color"])
    return m

def give(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

def cube(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    return give(o, mat)

def cyl(name, loc, r, depth, mat, verts=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    return give(o, mat)

def sphere(name, loc, r, mat, sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    return give(o, mat)

def cut(target, cutter):
    mod = target.modifiers.new("cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

# ---------- materials ----------
M = {
    "wall": material("Tadelakt", (0.78, 0.42, 0.30), 0.45),
    "trim": material("Cedar", (0.30, 0.15, 0.07), 0.55),
    "plaster": material("Plaster", (0.93, 0.86, 0.74), 0.7),
    "floor": zellige("Zellige floor", (0.95, 0.92, 0.85), (0.05, 0.32, 0.36), 26),
    "fount": zellige("Zellige fountain", (0.05, 0.32, 0.36), (0.93, 0.90, 0.82), 6),
    "water": material("Water", (0.20, 0.62, 0.66), 0.12),
    "trunk": material("Trunk", (0.25, 0.16, 0.09), 0.9),
    "leaf": material("Orange leaves", (0.07, 0.25, 0.08), 0.7),
    "fruit": material("Orange", (0.95, 0.42, 0.04), 0.4),
    "pot": material("Terracotta", (0.62, 0.27, 0.14), 0.8),
    "brass": material("Brass", (0.80, 0.55, 0.20), 0.3, metallic=1.0),
    "glow": material("Lantern light", (1.0, 0.7, 0.35), 0.5, emit=(1.0, 0.62, 0.25), strength=12),
    "rose": material("Rose petals", (0.75, 0.05, 0.12), 0.6),
    "cushion": material("Cushion", (0.55, 0.08, 0.10), 0.9),
}

# ---------- courtyard ----------
S = 12.0       # courtyard size
H = 7.0        # wall height (2 floors)
T = 0.6        # wall thickness

floor = cube("Floor", (0, 0, -0.05), (S, S, 0.1), M["floor"])

def arcade_wall(name, axis, offset):
    """A wall with 3 tall arches on the ground floor and 3 small windows above."""
    if axis == "x":
        w = cube(name, (0, offset, H / 2), (S, T, H), M["wall"])
    else:
        w = cube(name, (offset, 0, H / 2), (T, S, H), M["wall"])
    for i in (-1, 0, 1):
        p = i * 3.6
        # ground-floor horseshoe arch: box + round top
        if axis == "x":
            box = cube("c", (p, offset, 1.3), (2.2, T * 3, 2.6), M["wall"])
            top = cyl("c", (p, offset, 2.6), 1.15, T * 3, M["wall"], rot=(math.pi / 2, 0, 0))
            win = cube("c", (p, offset, 5.0), (0.9, T * 3, 1.3), M["wall"])
            wtop = cyl("c", (p, offset, 5.65), 0.45, T * 3, M["wall"], rot=(math.pi / 2, 0, 0))
        else:
            box = cube("c", (offset, p, 1.3), (T * 3, 2.2, 2.6), M["wall"])
            top = cyl("c", (offset, p, 2.6), 1.15, T * 3, M["wall"], rot=(0, math.pi / 2, 0))
            win = cube("c", (offset, p, 5.0), (T * 3, 0.9, 1.3), M["wall"])
            wtop = cyl("c", (offset, p, 5.65), 0.45, T * 3, M["wall"], rot=(0, math.pi / 2, 0))
        for c in (box, top, win, wtop):
            cut(w, c)
    # cedar balcony beam and roof cap
    if axis == "x":
        cube(name + " beam", (0, offset - math.copysign(T * 0.7, offset), 3.95), (S, 0.35, 0.25), M["trim"])
        cube(name + " cap", (0, offset, H + 0.1), (S + T, T + 0.3, 0.2), M["plaster"])
    else:
        cube(name + " beam", (offset - math.copysign(T * 0.7, offset), 0, 3.95), (0.35, S, 0.25), M["trim"])
        cube(name + " cap", (offset, 0, H + 0.1), (T + 0.3, S + T, 0.2), M["plaster"])
    # dark room behind arches so openings read as depth
    # gallery behind the arches: back wall, ceiling and floor so openings read as depth
    G = 2.4
    if axis == "x":
        cube(name + " back", (0, offset + math.copysign(G, offset), H / 2), (S + 2 * G + 1, 0.3, H), M["plaster"])
        cube(name + " ceiling", (0, offset + math.copysign(G / 2, offset), 3.9), (S + 2 * G, G, 0.2), M["trim"])
        cube(name + " gallery floor", (0, offset + math.copysign(G / 2, offset), -0.05), (S + 2 * G, G, 0.1), M["floor"])
    else:
        cube(name + " back", (offset + math.copysign(G, offset), 0, H / 2), (0.3, S + 2 * G + 1, H), M["plaster"])
        cube(name + " ceiling", (offset + math.copysign(G / 2, offset), 0, 3.9), (G, S + 2 * G, 0.2), M["trim"])
        cube(name + " gallery floor", (offset + math.copysign(G / 2, offset), 0, -0.05), (G, S + 2 * G, 0.1), M["floor"])

arcade_wall("Wall N", "x", S / 2)
arcade_wall("Wall S", "x", -S / 2)
arcade_wall("Wall E", "y", S / 2)
arcade_wall("Wall W", "y", -S / 2)

# ---------- central fountain ----------
cyl("Fountain base", (0, 0, 0.25), 1.8, 0.5, M["fount"], verts=8)
cyl("Fountain water", (0, 0, 0.51), 1.62, 0.06, M["water"], verts=8)
cyl("Fountain column", (0, 0, 0.9), 0.18, 0.9, M["plaster"])
cyl("Fountain bowl", (0, 0, 1.38), 0.6, 0.12, M["fount"], verts=16)
for k in range(18):  # rose petals floating
    a, r = random.uniform(0, 6.28), random.uniform(0.8, 1.5)
    p = sphere("Petal", (math.cos(a) * r, math.sin(a) * r, 0.55), 0.06, M["rose"], sub=1)
    p.scale = (1, 0.6, 0.15)

# ---------- orange trees in the four corners ----------
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * 3.6, sy * 3.6
        cyl("Pot", (x, y, 0.35), 0.55, 0.7, M["pot"], verts=16)
        cyl("Trunk", (x, y, 1.4), 0.09, 1.6, M["trunk"], verts=8)
        crown = sphere("Crown", (x, y, 2.6), 0.95, M["leaf"])
        crown.scale = (1, 1, 0.85)
        for k in range(10):
            a, b = random.uniform(0, 6.28), random.uniform(-0.6, 0.9)
            sphere("Fruit", (x + math.cos(a) * 0.85 * math.cos(b), y + math.sin(a) * 0.85 * math.cos(b), 2.6 + 0.78 * math.sin(b)), 0.09, M["fruit"], sub=2)

# ---------- lanterns hanging in the arches ----------
lanterns = []
for (lx, ly) in [(-3.6, S / 2 - 0.3), (0, S / 2 - 0.3), (3.6, S / 2 - 0.3),
                 (S / 2 - 0.3, -3.6), (S / 2 - 0.3, 3.6), (-S / 2 + 0.3, 0)]:
    cyl("Lantern chain", (lx, ly, 3.3), 0.015, 0.9, M["brass"], verts=6)
    body = cyl("Lantern", (lx, ly, 2.7), 0.18, 0.4, M["glow"], verts=8)
    cyl("Lantern top", (lx, ly, 2.95), 0.12, 0.12, M["brass"], verts=8)
    bpy.ops.object.light_add(type="POINT", location=(lx, ly, 2.5))
    L = bpy.context.active_object
    L.data.energy = 120
    L.data.color = (1.0, 0.62, 0.3)
    L.data.shadow_soft_size = 0.2

# ---------- low seating with cushions ----------
for (bx, by, rot) in [(0, -S / 2 + 1.0, 0), (-S / 2 + 1.0, -3.6, math.pi / 2)]:
    bench = cube("Bench", (bx, by, 0.25), (3.0, 0.8, 0.5), M["plaster"])
    bench.rotation_euler.z = rot
    for k in (-1, 0, 1):
        dx, dy = (k * 0.95, 0) if rot == 0 else (0, k * 0.95)
        c = cube("Cushion", (bx + dx, by + dy, 0.6), (0.85, 0.7, 0.2), M["cushion"])
        c.rotation_euler.z = rot
        bpy.ops.object.modifier_add(type="BEVEL")
        c.modifiers[-1].width = 0.06
        c.modifiers[-1].segments = 3

# ---------- light: warm late-afternoon sun + dusk sky ----------
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(58), 0, math.radians(35)))
sun = bpy.context.active_object
sun.data.energy = 4.0
sun.data.color = (1.0, 0.80, 0.58)
sun.data.angle = math.radians(2)

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.42, 0.55, 0.75, 1)
bg.inputs["Strength"].default_value = 0.9

# ---------- camera: slow orbit (240 frames = 10 s) for a scroll / hero video ----------
bpy.ops.object.empty_add(location=(0, 0, 1.4))
pivot = bpy.context.active_object
pivot.name = "Camera pivot"
bpy.ops.object.camera_add(location=(0, -5.2, 1.6))
cam = bpy.context.active_object
cam.data.lens = 18
cam.parent = pivot
track = cam.constraints.new("TRACK_TO")
track.target = pivot
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = cam

scene.frame_start, scene.frame_end = 1, 240
pivot.rotation_euler.z = math.radians(-25)
pivot.keyframe_insert("rotation_euler", index=2, frame=1)
pivot.rotation_euler.z = math.radians(25)
pivot.keyframe_insert("rotation_euler", index=2, frame=240)

# ---------- render settings (fast Eevee, good for a GTX 1660 Ti) ----------
for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        scene.render.engine = engine
        break
    except TypeError:
        pass
ee = scene.eevee
for attr, val in (("use_gtao", True), ("use_bloom", True), ("use_soft_shadows", True),
                  ("taa_render_samples", 64), ("use_raytracing", True)):
    if hasattr(ee, attr):
        setattr(ee, attr, val)
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "None"
scene.frame_set(120)

print("Riad courtyard ready: press Numpad 0 for the camera view, F12 to render.")

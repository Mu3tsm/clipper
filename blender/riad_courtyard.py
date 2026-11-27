# Riad courtyard, Marrakech - realistic procedural scene (blue hour)
#
# Built from reference photos of real Marrakech riads: thick piers with lobed pointed
# arches, ochre tadelakt walls, herringbone bejmat floor, zellige dado, carved plaster
# band, cedar corbels, wrought-iron balcony, green-tile roof edge, turquoise plunge
# pool, palms in terracotta urns, pierced brass lanterns and candles at dusk.
#
# How to use: Blender > Scripting tab > New > paste > Run Script.
# Numpad 0 = camera view. F12 = render a still (Cycles, uses your GPU if found).
# Blender 4.x / 5.x. No downloads needed.

import bpy, bmesh, math, random
from mathutils import Vector

random.seed(11)
scene = bpy.context.scene

# ------------------------------------------------------------------ reset
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
    for b in list(coll):
        if b.users == 0:
            coll.remove(b)

# ------------------------------------------------------------------ material helpers
def inp(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return node.inputs[n]

def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes.get("Principled BSDF")

def link(nt, a, b):
    nt.links.new(a, b)

def mix_rgb(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    if isinstance(fac, float):
        n.inputs[0].default_value = fac
    else:
        link(nt, fac, n.inputs[0])
    for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, tuple):
            sock.default_value = (*v, 1)
        else:
            link(nt, v, sock)
    return n.outputs[2]

def bump(nt, p, height, strength, dist=0.02):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    link(nt, height, b.inputs["Height"])
    link(nt, b.outputs["Normal"], p.inputs["Normal"])

def coords(nt, rot_z=0.0, scale=1.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = rot_z
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def plain(name, color, rough=0.5, metal=0.0, emit=None, power=0.0):
    m, nt, p = new_mat(name)
    inp(p, ["Base Color"], (*color, 1))
    inp(p, ["Roughness"], rough)
    inp(p, ["Metallic"], metal)
    if emit:
        inp(p, ["Emission Color", "Emission"], (*emit, 1))
        inp(p, ["Emission Strength"], power)
    return m

def plaster(name, c1, c2, rough=0.42, bump_s=0.08):
    """Tadelakt / lime plaster: soft cloudy colour variation, slight trowel bump."""
    m, nt, p = new_mat(name)
    v = coords(nt)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.6
    inp(n, ["Detail"], 8.0)
    inp(n, ["Roughness"], 0.6)
    link(nt, v, n.inputs["Vector"])
    link(nt, mix_rgb(nt, n.outputs["Fac"], c1, c2), p.inputs["Base Color"])
    inp(p, ["Roughness"], rough)
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 18.0
    inp(fine, ["Detail"], 4.0)
    link(nt, v, fine.inputs["Vector"])
    bump(nt, p, fine.outputs["Fac"], bump_s)
    return m

def tiles(name, c1, c2, size, rot=0.0, w=1.0, h=1.0, offset=0.0, grout=(0.75, 0.72, 0.66),
          rough=0.12, checker=True, bias=0.0):
    """Tiles with real grout lines. checker=True gives a two-colour zellige check,
    otherwise random per-tile colour variation (bejmat)."""
    m, nt, p = new_mat(name)
    v = coords(nt, rot)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = offset
    br.offset_frequency = 2
    br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = size * 0.07
    inp(br, ["Mortar Smooth"], 0.3)
    br.inputs["Bias"].default_value = bias
    br.inputs["Brick Width"].default_value = size * w
    br.inputs["Row Height"].default_value = size * h
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*grout, 1)
    link(nt, v, br.inputs["Vector"])
    if checker:
        ck = nt.nodes.new("ShaderNodeTexChecker")
        ck.inputs["Scale"].default_value = 1.0 / (2 * size)
        ck.inputs["Color1"].default_value = (*c1, 1)
        ck.inputs["Color2"].default_value = (*c2, 1)
        link(nt, v, ck.inputs["Vector"])
        col = mix_rgb(nt, br.outputs["Fac"], ck.outputs["Color"], grout)
    else:
        col = br.outputs["Color"]
    link(nt, col, p.inputs["Base Color"])
    inp(p, ["Roughness"], rough)
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    link(nt, br.outputs["Fac"], inv.inputs[1])
    bump(nt, p, inv.outputs[0], 0.35, 0.004)
    return m

def wood(name, c1, c2, rough=0.55):
    m, nt, p = new_mat(name)
    v = coords(nt)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 6.0
    wv.inputs["Distortion"].default_value = 6.0
    inp(wv, ["Detail"], 4.0)
    link(nt, v, wv.inputs["Vector"])
    link(nt, mix_rgb(nt, wv.outputs["Fac"], c1, c2), p.inputs["Base Color"])
    inp(p, ["Roughness"], rough)
    bump(nt, p, wv.outputs["Fac"], 0.15)
    return m

def carved_stucco(name):
    """White gebs plaster with a dense carved relief (bump only)."""
    m, nt, p = new_mat(name)
    inp(p, ["Base Color"], (0.92, 0.88, 0.80, 1))
    inp(p, ["Roughness"], 0.7)
    v = coords(nt)
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 22.0
    vo.feature = "DISTANCE_TO_EDGE"
    link(nt, v, vo.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 30.0
    wv.wave_type = "RINGS"
    link(nt, v, wv.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY"
    link(nt, vo.outputs["Distance"], mx.inputs[0])
    link(nt, wv.outputs["Fac"], mx.inputs[1])
    bump(nt, p, mx.outputs[0], 0.9, 0.01)
    return m

def leaf_mat(name, color):
    m, nt, p = new_mat(name)
    inp(p, ["Base Color"], (*color, 1))
    inp(p, ["Roughness"], 0.45)
    out = nt.nodes.get("Material Output")
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (color[0] * 1.6, color[1] * 1.8, color[2] * 0.8, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = 0.3
    link(nt, p.outputs[0], mx.inputs[1])
    link(nt, tr.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], out.inputs["Surface"])
    return m

def water_mat():
    m, nt, p = new_mat("Pool water")
    inp(p, ["Base Color"], (0.75, 0.97, 0.95, 1))
    inp(p, ["Roughness"], 0.02)
    inp(p, ["IOR"], 1.33)
    inp(p, ["Transmission Weight", "Transmission"], 1.0)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.0
    inp(n, ["Detail"], 3.0)
    link(nt, coords(nt), n.inputs["Vector"])
    bump(nt, p, n.outputs["Fac"], 0.25, 0.05)
    return m

def pierced_brass():
    """Lantern shell: brass with cut-outs, so the light inside throws patterns on the walls."""
    m, nt, p = new_mat("Pierced brass")
    inp(p, ["Base Color"], (0.78, 0.52, 0.22, 1))
    inp(p, ["Metallic"], 1.0)
    inp(p, ["Roughness"], 0.35)
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 28.0
    link(nt, coords(nt), vo.inputs["Vector"])
    th = nt.nodes.new("ShaderNodeMath")
    th.operation = "LESS_THAN"
    th.inputs[1].default_value = 0.22
    link(nt, vo.outputs["Distance"], th.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    link(nt, th.outputs[0], mx.inputs["Fac"])
    link(nt, p.outputs[0], mx.inputs[1])
    link(nt, tr.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], nt.nodes.get("Material Output").inputs["Surface"])
    return m

def green_tiles():
    """Glazed green roof tiles (ribbed)."""
    m, nt, p = new_mat("Green roof tiles")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 9.0
    wv.bands_direction = "X"
    link(nt, coords(nt), wv.inputs["Vector"])
    link(nt, mix_rgb(nt, wv.outputs["Fac"], (0.02, 0.16, 0.08), (0.06, 0.35, 0.17)), p.inputs["Base Color"])
    inp(p, ["Roughness"], 0.15)
    bump(nt, p, wv.outputs["Fac"], 0.8, 0.03)
    return m

M = {
    "tadelakt": plaster("Tadelakt ochre", (0.70, 0.36, 0.20), (0.82, 0.47, 0.27)),
    "tad_up": plaster("Tadelakt upper", (0.78, 0.45, 0.28), (0.88, 0.56, 0.36)),
    "lime": plaster("Lime wash", (0.86, 0.78, 0.66), (0.93, 0.87, 0.77), 0.65, 0.05),
    "bejmat": tiles("Bejmat floor", (0.55, 0.24, 0.13), (0.68, 0.33, 0.18), 0.05, rot=math.radians(45),
                    w=3.0, h=1.0, offset=0.5, grout=(0.70, 0.58, 0.46), rough=0.55, checker=False),
    "zel_dado": tiles("Zellige dado", (0.03, 0.22, 0.20), (0.90, 0.87, 0.80), 0.035, rot=math.radians(45)),
    "zel_pool": tiles("Pool zellige", (0.04, 0.42, 0.45), (0.10, 0.55, 0.58), 0.03, checker=False,
                      grout=(0.8, 0.85, 0.82), rough=0.08),
    "zel_edge": tiles("Pool edge zellige", (0.02, 0.24, 0.13), (0.92, 0.89, 0.82), 0.04, rot=math.radians(45)),
    "stucco": carved_stucco("Carved stucco"),
    "cedar": wood("Cedar", (0.22, 0.10, 0.05), (0.38, 0.19, 0.09)),
    "cedar_light": wood("Cedar light", (0.42, 0.24, 0.12), (0.55, 0.33, 0.17)),
    "iron": plain("Wrought iron", (0.02, 0.02, 0.02), 0.45, 0.9),
    "terracotta": plaster("Terracotta", (0.48, 0.22, 0.12), (0.60, 0.30, 0.16), 0.8, 0.15),
    "brass": plain("Brass", (0.80, 0.56, 0.24), 0.28, 1.0),
    "pierced": pierced_brass(),
    "flame": plain("Flame", (1, 0.6, 0.2), 0.5, emit=(1.0, 0.55, 0.18), power=40),
    "wax": plain("Wax", (0.95, 0.90, 0.80), 0.4),
    "glow_glass": plain("Lantern glow", (1, 0.7, 0.4), 0.3, emit=(1.0, 0.6, 0.25), power=25),
    "water": water_mat(),
    "fabric_teal": plaster("Teal fabric", (0.02, 0.28, 0.36), (0.03, 0.36, 0.45), 0.9, 0.2),
    "fabric_cream": plaster("Cream fabric", (0.80, 0.74, 0.62), (0.86, 0.80, 0.68), 0.9, 0.2),
    "leather": plaster("Leather pouf", (0.45, 0.25, 0.10), (0.55, 0.32, 0.14), 0.6, 0.3),
    "palm": leaf_mat("Palm leaves", (0.10, 0.24, 0.05)),
    "ficus": leaf_mat("Ficus leaves", (0.04, 0.16, 0.04)),
    "trunk": plaster("Palm trunk", (0.20, 0.13, 0.07), (0.32, 0.22, 0.12), 0.9, 0.6),
    "roof": green_tiles(),
}

# ------------------------------------------------------------------ geometry helpers
def add_bevel(o, width):
    b = o.modifiers.new("Bevel", "BEVEL")
    b.width = width
    b.segments = 2
    b.limit_method = "ANGLE"

def finish(o, mat, bevel=0.0):
    o.data.materials.clear()
    o.data.materials.append(mat)
    if bevel:
        add_bevel(o, bevel)
    return o

def box(name, center, size, mat, bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, mat, bevel)

def mesh_obj(name, bm, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return finish(o, mat)

def lathe(name, profile, loc, mat, seg=32):
    """Revolve (radius, z) profile points around Z: urns, lanterns, candles."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        rings.append([bm.verts.new((loc[0] + r * math.cos(2 * math.pi * k / seg),
                                    loc[1] + r * math.sin(2 * math.pi * k / seg), loc[2] + z)) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat, smooth=True)

def prism(name, outline, depth, mat, axis="x", pos=0.0, along=0.0):
    """Extrude a 2D outline (u along the wall, v = height) through a wall.
    axis 'x': wall runs along X at y=pos. axis 'y': wall runs along Y at x=pos."""
    bm = bmesh.new()
    def P(u, v, d):
        return (along + u, pos + d, v) if axis == "x" else (pos + d, along + u, v)
    front = [bm.verts.new(P(u, v, -depth / 2)) for (u, v) in outline]
    back = [bm.verts.new(P(u, v, depth / 2)) for (u, v) in outline]
    n = len(outline)
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat)

def boolean(target, cutter):
    mod = target.modifiers.new("bool", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def lobed_arch(width, spring, lobes=3, lobe_depth=0.07, steps=60, sill=-0.1):
    """Outline of a Marrakech pointed arch with a scalloped (lobed) intrados."""
    half = width / 2
    r = width * 0.78
    cx = -half + r                       # left arc is centred right of the axis
    apex = spring + math.sqrt(r * r - cx * cx)
    a1 = math.acos(-cx / r)              # angle where the left arc meets the axis
    left = []
    for i in range(1, steps):
        t = i / steps
        a = math.pi + (a1 - math.pi) * t
        rr = r - lobe_depth * abs(math.sin(lobes * math.pi * t))
        left.append((cx + rr * math.cos(a), spring + rr * math.sin(a)))
    pts = [(-half, sill), (-half, spring)] + left + [(0.0, apex)]
    pts += [(-u, v) for (u, v) in reversed(left)]
    pts += [(half, spring), (half, sill)]
    return pts, apex

def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]

def area_light(loc, size, energy, color=(1.0, 0.62, 0.32)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.active_object
    L.data.shape = "RECTANGLE"
    L.data.size, L.data.size_y = size
    L.data.energy = energy
    L.data.color = color

def point_light(loc, energy, color, radius=0.05):
    bpy.ops.object.light_add(type="POINT", location=loc)
    L = bpy.context.active_object
    L.data.energy = energy
    L.data.color = color
    L.data.shadow_soft_size = radius

# ------------------------------------------------------------------ dimensions (metres)
C = 3.5          # half size of the open court (7 x 7 m, typical medina riad)
G = 2.3          # gallery depth
O = C + G        # outer wall line
T = 0.62         # pier / arcade thickness
H1 = 3.9         # first floor level
H2 = 7.2         # roof level
PIERS = [-C + 0.31, -1.07, 1.07, C - 0.31]
BAY = PIERS[2] - PIERS[1] - T  # clear span of each arch
SIDES = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}

# ------------------------------------------------------------------ floor and plunge pool
floor = box("Court floor", (0, 0, -0.4), (2 * O, 2 * O, 0.8), M["bejmat"], bevel=0)
PL, PW, PD, PY = 3.0, 1.9, 0.75, -0.2
boolean(floor, box("pool cut", (0, PY, -PD / 2 + 0.001), (PL, PW, PD), M["bejmat"], bevel=0))
floor.data.materials.append(M["zel_pool"])
for poly in floor.data.polygons:
    if poly.center.z < -0.02:
        poly.material_index = 1
edge = box("Pool edge", (0, PY, 0.025), (PL + 0.5, PW + 0.5, 0.05), M["zel_edge"], bevel=0)
boolean(edge, box("c", (0, PY, 0.02), (PL, PW, 0.2), M["zel_edge"], bevel=0))
add_bevel(edge, 0.008)
box("Water", (0, PY, -0.1), (PL - 0.01, PW - 0.01, 0.06), M["water"], bevel=0)

# ------------------------------------------------------------------ ground-floor arcades and galleries
lantern_spots = []

def arcade(side):
    sx, sy = SIDES[side]
    s = sy or sx
    axis = "x" if sy else "y"
    pos = s * C
    def V(u, w):            # point: u along the wall, w across (outward from court)
        return (u, w, 0) if axis == "x" else (w, u, 0)
    def at(u, w, z):
        a = V(u, w); return (a[0], a[1], z)
    def sz(lu, lw, lz):
        return (lu, lw, lz) if axis == "x" else (lw, lu, lz)

    wall = box("Arcade " + side, at(0, pos, H1 / 2), sz(2 * C + T, T, H1), M["tadelakt"], bevel=0)
    outline, apex = lobed_arch(BAY, 2.15)
    for i in range(3):
        mid = (PIERS[i] + PIERS[i + 1]) / 2
        boolean(wall, prism("arch cut", outline, T * 2, M["tadelakt"], axis, pos, mid))
        lantern_spots.append(at(mid, pos, 2.35))
    add_bevel(wall, 0.015)
    face = pos - s * (T / 2 + 0.01)       # court-side face of the arcade
    for u in PIERS:                       # zellige dado wrapping each pier
        box("Dado", at(u, pos, 0.55), sz(T + 0.02, T + 0.02, 1.1), M["zel_dado"], 0.004)
    box("Stucco band", at(0, face, apex + 0.4), sz(2 * C, 0.04, 0.5), M["stucco"], 0.004)
    box("Cornice", at(0, face - s * 0.03, apex + 0.72), sz(2 * C, 0.12, 0.08), M["lime"], 0.01)
    # gallery: back wall, cedar door, painted cedar ceiling with joists
    box("Back wall " + side, at(0, s * O, H2 / 2), sz(2 * O + 0.6, 0.3, H2), M["lime"], 0)
    box("Dado back", at(0, s * (O - 0.16), 0.55), sz(2 * O, 0.02, 1.1), M["zel_dado"], 0)
    box("Gallery ceiling", at(0, s * (C + G / 2), H1 - 0.1), sz(2 * O, G, 0.2), M["cedar"], 0)
    for k in range(-13, 14):
        box("Joist", at(k * 0.42, s * (C + G / 2), H1 - 0.27), sz(0.1, G, 0.14), M["cedar_light"], 0.008)
    door, _ = lobed_arch(1.3, 1.9, lobes=0, sill=0.0)
    prism("Door " + side, door, 0.08, M["cedar"], axis, s * (O - 0.18), 2.4 if side == "N" else 0.0)
    area_light(at(0, s * (C + G / 2), H1 - 0.45), sz(4.0, 1.0, 0)[:2] if axis == "x" else (1.0, 4.0), 260)

for sd in SIDES:
    arcade(sd)

# ------------------------------------------------------------------ first floor: balcony, posts, corbels, roof
def upper(side):
    sx, sy = SIDES[side]
    s = sy or sx
    axis = "x" if sy else "y"
    pos = s * C
    def at(u, w, z):
        return (u, w, z) if axis == "x" else (w, u, z)
    def sz(lu, lw, lz):
        return (lu, lw, lz) if axis == "x" else (lw, lu, lz)
    along_rot = (0, math.pi / 2, 0) if axis == "x" else (math.pi / 2, 0, 0)
    face_rot = (math.pi / 2, 0, 0) if axis == "x" else (0, math.pi / 2, 0)
    bars = []
    n = int((2 * C - 0.6) / 0.11)
    for i in range(n + 1):           # balusters
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.009, depth=0.9,
                                            location=at(-C + 0.3 + i * 0.11, pos, H1 + 0.48))
        bars.append(bpy.context.active_object)
    for z in (H1 + 0.05, H1 + 0.62, H1 + 0.93):   # rails
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.018, depth=2 * C - 0.5,
                                            location=at(0, pos, z), rotation=along_rot)
        bars.append(bpy.context.active_object)
    n = int((2 * C - 0.8) / 0.22)
    for i in range(n + 1):           # ring scrolls between the rails
        bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.007, major_segments=16,
                                         minor_segments=4, location=at(-C + 0.41 + i * 0.22, pos, H1 + 0.76),
                                         rotation=face_rot)
        bars.append(bpy.context.active_object)
    finish(join(bars, "Railing " + side), M["iron"])
    for u in PIERS:                  # posts and carved cedar corbels
        box("Post", at(u, pos, (H1 + H2) / 2), (0.34, 0.34, H2 - H1), M["tad_up"], 0.01)
        for d in (-1, 1):
            box("Corbel", at(u + d * 0.3, pos, H2 - 0.55), sz(0.3, 0.22, 0.22), M["cedar"], 0.02)
    box("Lintel " + side, at(0, pos, H2 - 0.3), sz(2 * C + 0.4, 0.3, 0.3), M["cedar"], 0.015)
    box("Roof " + side, at(0, s * (C + G / 2), H2 + 0.12), sz(2 * O, G + 0.4, 0.25), M["lime"], 0)
    box("Parapet " + side, at(0, s * (C - 0.05), H2 + 0.55), sz(2 * C + 0.5, 0.25, 0.6), M["tad_up"], 0.01)
    aw = box("Tiles " + side, at(0, s * (C - 0.32), H2 + 0.25), sz(2 * C + 0.7, 0.6, 0.06), M["roof"], 0.005)
    if axis == "x":
        aw.rotation_euler.x = s * math.radians(-25)
    else:
        aw.rotation_euler.y = s * math.radians(25)
    box("Upper wall " + side, at(0, s * (O - 0.2), (H1 + H2) / 2), sz(2 * O, 0.1, H2 - H1), M["tad_up"], 0)
    box("Upper door " + side, at(s * 1.2, s * (O - 0.26), H1 + 1.1), sz(1.0, 0.06, 2.2), M["cedar"], 0.01)
    area_light(at(0, s * (C + G / 2), H2 - 0.2), (5.0, 0.8) if axis == "x" else (0.8, 5.0), 140)

for sd in SIDES:
    upper(sd)

# ------------------------------------------------------------------ pierced brass lanterns in the middle arches
def lantern(x, y, z):
    lathe("Lantern shell", [(0.0, -0.32), (0.10, -0.26), (0.17, -0.12), (0.18, 0.05), (0.13, 0.18), (0.05, 0.26)],
          (x, y, z), M["pierced"], seg=24)
    lathe("Lantern cap", [(0.06, 0.25), (0.08, 0.28), (0.02, 0.38), (0.0, 0.39)], (x, y, z), M["brass"], seg=16)
    lathe("Lantern glow", [(0.0, -0.06), (0.05, -0.04), (0.05, 0.06), (0.0, 0.08)], (x, y, z), M["glow_glass"], 12)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.006, depth=0.8, location=(x, y, z + 0.78))
    finish(bpy.context.active_object, M["brass"])
    point_light((x, y, z), 55, (1.0, 0.6, 0.28), 0.02)

for spot in lantern_spots[1::3]:
    lantern(*spot)

# ------------------------------------------------------------------ candles around the pool
def candle(x, y, h):
    lathe("Candle holder", [(0.0, 0.0), (0.06, 0.0), (0.065, 0.03), (0.05, 0.035)], (x, y, 0.05), M["brass"], 16)
    lathe("Candle", [(0.0, 0.035), (0.03, 0.035), (0.03, h), (0.0, h)], (x, y, 0.05), M["wax"], 12)
    lathe("Flame", [(0.0, h), (0.008, h + 0.012), (0.0, h + 0.035)], (x, y, 0.05), M["flame"], 8)
    point_light((x, y, 0.05 + h + 0.03), 4, (1.0, 0.55, 0.2), 0.01)

for (x, y) in [(-1.6, -1.35), (-0.6, -1.35), (0.6, -1.35), (1.6, -1.35), (-1.6, 0.95), (1.6, 0.95), (0, 0.95)]:
    candle(x, y, random.uniform(0.09, 0.16))

# ------------------------------------------------------------------ plants: palms in terracotta urns, ficus
def urn(x, y, s=1.0):
    prof = [(0.0, 0.0), (0.18, 0.0), (0.22, 0.06), (0.36, 0.35), (0.40, 0.55), (0.34, 0.80), (0.26, 0.92),
            (0.30, 0.98), (0.28, 1.0), (0.24, 0.95)]
    lathe("Urn", [(r * s, z * s) for r, z in prof], (x, y, 0), M["terracotta"], 32)
    return 0.95 * s

def palm(x, y, base, trunk_h=1.0, fronds=13, length=1.6):
    lathe("Palm trunk", [(0.07, 0), (0.06, trunk_h * 0.5), (0.05, trunk_h), (0.0, trunk_h + 0.05)],
          (x, y, base), M["trunk"], 10)
    bm = bmesh.new()
    top = Vector((x, y, base + trunk_h))
    for f in range(fronds):
        az = 2 * math.pi * f / fronds + random.uniform(-0.2, 0.2)
        el = random.uniform(0.45, 1.15)
        L = length * random.uniform(0.75, 1.1)
        d = Vector((math.cos(az), math.sin(az), 0))
        side = Vector((-math.sin(az), math.cos(az), 0))
        def spine(t):
            return top + d * (L * t * math.cos(el)) + Vector((0, 0, L * (t * math.sin(el) - 0.55 * t * t)))
        n = 22
        for i in range(1, n):
            t = i / n
            p = spine(t)
            tang = (spine(min(1, t + 0.02)) - spine(t - 0.02)).normalized()
            ll = 0.42 * math.sin(math.pi * min(1, t * 1.15)) + 0.08
            for sgn in (-1, 1):
                tip = p + side * (sgn * ll * 0.85) + tang * (ll * 0.45) + Vector((0, 0, -ll * 0.35))
                w = tang * 0.022
                bm.faces.new([bm.verts.new(p - w), bm.verts.new(p + w),
                              bm.verts.new(tip + w * 0.3), bm.verts.new(tip - w * 0.3)])
    mesh_obj("Palm fronds", bm, M["palm"], smooth=True)

def ficus(x, y, base, h=1.7, r=0.55, leaves=900):
    lathe("Ficus stem", [(0.03, 0), (0.02, h * 0.7), (0.0, h * 0.75)], (x, y, base), M["trunk"], 8)
    bm = bmesh.new()
    for _ in range(leaves):
        a = random.uniform(0, 2 * math.pi)
        rr = r * math.sqrt(random.random())
        c = Vector((x + rr * math.cos(a), y + rr * math.sin(a), base + h * 0.45 + random.uniform(0, h * 0.55)))
        u = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.3, 0.6))).normalized() * 0.09
        v = u.cross(Vector((0, 0, 1))).normalized() * 0.035
        bm.faces.new([bm.verts.new(c), bm.verts.new(c + u * 0.5 + v), bm.verts.new(c + u), bm.verts.new(c + u * 0.5 - v)])
    mesh_obj("Ficus leaves", bm, M["ficus"], smooth=True)

for (x, y, s) in [(-2.7, 2.7, 1.1), (2.7, 2.7, 1.1), (2.7, -2.7, 1.0)]:
    palm(x, y, urn(x, y, s), trunk_h=random.uniform(0.6, 1.3), length=random.uniform(1.4, 1.8))
ficus(-2.7, -2.7, urn(-2.7, -2.7, 0.9))
palm(4.9, 1.9, urn(4.9, 1.9, 0.8), trunk_h=0.3, fronds=10, length=1.0)

# ------------------------------------------------------------------ lounge under the north arcade
def cushion(loc, size, mat):
    o = box("Cushion", loc, size, mat, 0)
    sub = o.modifiers.new("Soft", "SUBSURF")
    sub.levels = sub.render_levels = 2
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o

ly = C + 1.45
box("Banquette base", (0, ly + 0.25, 0.18), (3.4, 0.9, 0.36), M["zel_dado"], 0.01)
cushion((0, ly + 0.25, 0.44), (3.3, 0.85, 0.16), M["fabric_cream"])
for k in range(-3, 4):
    cushion((k * 0.46, ly + 0.58, 0.72), (0.42, 0.16, 0.42), M["fabric_teal"])
lathe("Pouf", [(0.0, 0.0), (0.28, 0.02), (0.32, 0.18), (0.27, 0.36), (0.0, 0.38)], (0.9, ly - 0.55, 0), M["leather"], 24)
lathe("Tray table", [(0.0, 0.38), (0.36, 0.38), (0.38, 0.42), (0.0, 0.41)], (-0.6, ly - 0.55, 0), M["brass"], 32)
lathe("Tray legs", [(0.05, 0.0), (0.04, 0.38), (0.0, 0.38)], (-0.6, ly - 0.55, 0), M["cedar"], 8)
lathe("Teapot", [(0.0, 0.42), (0.07, 0.43), (0.09, 0.50), (0.05, 0.57), (0.02, 0.62), (0.0, 0.64)],
      (-0.6, ly - 0.55, 0), M["brass"], 24)

# ------------------------------------------------------------------ sky: blue hour, pool light
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.035, 0.07, 0.17, 1)
bg.inputs["Strength"].default_value = 1.4
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(15), 0, math.radians(200)))
moon = bpy.context.active_object
moon.data.energy = 0.25
moon.data.color = (0.55, 0.65, 1.0)
moon.data.angle = math.radians(8)
point_light((0, PY, -0.45), 90, (0.6, 1.0, 0.95), 0.1)

# ------------------------------------------------------------------ camera: architectural, verticals kept straight
bpy.ops.object.camera_add(location=(-1.3, -3.1, 1.3), rotation=(math.radians(90), 0, math.radians(-24)))
cam = bpy.context.active_object
cam.name = "Camera"
cam.data.lens = 16
cam.data.sensor_width = 36
cam.data.shift_y = 0.08
scene.camera = cam
scene.frame_start, scene.frame_end = 1, 240      # slow push-in, 10 s hero video
cam.keyframe_insert("location", frame=1)
cam.location = (-0.9, -2.5, 1.3)
cam.keyframe_insert("location", frame=240)
scene.frame_set(1)

# ------------------------------------------------------------------ render: Cycles + GPU + denoise
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples = 256
cy.use_denoising = True
cy.max_bounces = 8
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 8.0
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = dev_type
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type != "CPU" for d in prefs.devices):
            for d in prefs.devices:
                d.use = True
            cy.device = "GPU"
            print("Rendering on", dev_type)
            break
except Exception as e:
    print("GPU setup skipped:", e)
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 24
for vt in ("AgX", "Filmic"):
    try:
        scene.view_settings.view_transform = vt
        break
    except TypeError:
        pass
for look in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass
scene.view_settings.exposure = -0.4

print("Riad ready: Numpad 0 for the camera, F12 to render.")

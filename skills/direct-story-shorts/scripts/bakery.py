"""Blender 4.3. Build a pastry shop in metres and animate the locked performance."""

import json
import sys
from pathlib import Path
from math import radians as rad, sin, cos, pi, sqrt
import random
import bpy
from mathutils import Vector

path, dest, indices, quality = sys.argv[sys.argv.index("--") + 1 :]
job = json.loads(Path(path).read_text())
plan = job["plan"]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(quality)
s.cycles.use_adaptive_sampling = False
s.cycles.use_denoising = False
s.cycles.max_bounces = 3
s.cycles.glossy_bounces = 2
s.cycles.diffuse_bounces = 1
s.cycles.sample_clamp_indirect = 3
s.cycles.seed = 61
s.render.use_persistent_data = True
s.render.resolution_x, s.render.resolution_y = job["size"]
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.compression = 8
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Sky")
s.world.color = (0.35, 0.44, 0.63)
rng = random.Random(250)


def mat(h, rough=0.56, lit=0, metal=0):
    m = bpy.data.materials.new(h)
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    color = [(int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [1]
    for name, val in (
        ("Base Color", color),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Emission Color", color),
        ("Emission Strength", lit),
    ):
        shader.inputs[name].default_value = val
    if lit:
        m.cycles.emission_sampling = "NONE"
    return m


def place(o, p, parent=None, m=None):
    o.parent = parent
    o.location = p
    if m:
        o.data.materials.append(m)
    return o


def pivot(p=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("pivot", None)
    s.collection.objects.link(o)
    return place(o, p, parent)


def mesh(name, vs, faces):
    g = bpy.data.meshes.new(name)
    g.from_pydata(vs, [], faces)
    g.update()
    return g


def obj(g, p, m, parent):
    o = bpy.data.objects.new(g.name, g)
    s.collection.objects.link(o)
    return place(o, p, parent, m)


# Share geometry across repeated details of each material.
cache = {}


def orb(p, r, m, parent=None):
    key = ("orb", m)
    if key not in cache:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=22)
        o = bpy.context.object
        cache[key] = o.data
        for f in o.data.polygons:
            f.use_smooth = True
        place(o, p, parent, m)
    else:
        o = obj(cache[key], p, None, parent)
    o.scale = (r, r, r) if isinstance(r, (float, int)) else r
    return o


def cube(p, d, m, r=0, parent=None):
    key = ("cube", tuple(d), m, r)
    if key not in cache:
        a, b, c = [n / 2 for n in d]
        g = mesh(
            "box",
            [(i * a, j * b, k * c) for i in [-1, 1] for j in [-1, 1] for k in [-1, 1]],
            [
                (0, 1, 3, 2),
                (4, 6, 7, 5),
                (0, 4, 5, 1),
                (6, 7, 3, 2),
                (0, 2, 6, 4),
                (1, 5, 7, 3),
            ],
        )
        g.materials.append(m)
        cache[key] = g
    o = obj(cache[key], p, None, parent)
    if r:
        mod = o.modifiers.new("round", "BEVEL")
        mod.width = r
        mod.segments = 5 if r > 0.08 else 3
        mod.harden_normals = True
    return o


def cyl(p, r, h, m, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=h)
    o = place(bpy.context.object, p, parent, m)
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    mod = o.modifiers.new("round", "BEVEL")
    mod.width = min(0.009, h * 0.21)
    mod.segments = 3
    return o


def curve(points, r, m, parent=None, radii=None):
    g = bpy.data.curves.new("line", "CURVE")
    g.dimensions = "3D"
    g.bevel_depth = r
    g.bevel_resolution = 3
    g.resolution_u = 8
    sp = g.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for i, (b, p) in enumerate(zip(sp.bezier_points, points)):
        b.co = p
        b.handle_left_type = b.handle_right_type = "AUTO"
        if radii:
            b.radius = radii[i]
    return obj(g, (0, 0, 0), m, parent)


def ring(p, R, r, m, parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=R, minor_radius=r, major_segments=56, minor_segments=14
    )
    o = place(bpy.context.object, p, parent, m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o


cream = mat("fff1c5")
paper = mat("fffaf0")
brass = mat("f4a744", 0.32, 0, 0.45)
wood = mat("ad593c")
walnut = mat("69342b")
mint = mat("2c827c")
deep = mat("10464b")
pink = mat("fe6285", 0.32)
berry = mat("bd294c")
blush = mat("ee7760")
bun = mat("d97723")
white = mat("fffdf5", 0.2, 0.3)
black = mat("211529", 0.37)
glow = mat("ffe6ab", 0.46, 4)
latte = mat("ffdb9a")
sprinkles = [white, brass, mint, berry, cream]


def donut(p, parent=None, icing=pink, detail=True):
    o = pivot(p, parent)
    ring((0, 0, 0), 0.106, 0.059, bun, o)
    n, k = 60, 12
    vs = []
    faces = []
    for a in range(n):
        t = 2 * pi * a / n
        for j in range(k):
            phi = (
                -0.12 - 0.39 * sin(5 * t) ** 6 - 0.31 * cos(t * 9) ** 4
                if j == 0
                else (j - 1) * pi / (k - 2)
            )
            R = 0.106 + 0.062 * cos(phi)
            vs.append((R * cos(t), R * sin(t), 0.009 + 0.061 * sin(phi)))
            if j:
                v = a * k + j
                w = ((a + 1) % n) * k + j
                faces.append((v - 1, w - 1, w, v))
    g = mesh("glaze", vs, faces)
    for f in g.polygons:
        f.use_smooth = True
    shell = obj(g, (0, 0, 0), icing, o)
    shell.modifiers.new("glaze", "SOLIDIFY").thickness = 0.004
    if detail:
        for i in range(37):
            a = i * 2.4
            r = rng.uniform(0.078, 0.135)
            q = orb(
                (r * cos(a), r * sin(a), 0.01 + sqrt(0.062**2 - (r - 0.106) ** 2)),
                (0.014, 0.004, 0.004),
                rng.choice(sprinkles),
                o,
            )
            q.rotation_euler.z = rng.random() * pi
    return o


# Counter and merchandise. The physical card remains legible in close-ups.
cube((0, 0.15, 0.5), (0.8, 4.9, 1), mint, 0.025)
for j in range(39):
    cube((-0.39, -2.23 + j * 0.125, 0.51), (0.066, 0.074, 0.9), deep, 0.018)
cube((0, 0.15, 0.951), (0.88, 4.92, 0.055), brass, 0.022)
cube((0, 0.15, 1), (0.92, 5, 0.084), cream, 0.035)
plate = cyl((0, -0.045, 1.06), 0.321, 0.029, mint)
ring((0, -0.045, 1.083), 0.302, 0.015, brass)
cyl((0, -0.045, 1.078), 0.267, 0.016, paper)
prize = donut((0, -0.045, 1.15))
card = pivot((0, 0.324, 1.26))
card.rotation_euler.x = rad(-10)
cube((0, 0, 0), (0.625, 0.04, 0.405), berry, 0.018, card)
cube((0, -0.021, 0), (0.595, 0.012, 0.375), paper, 0.005, card)
font = bpy.data.fonts.load(job["font"])


def text(txt, p, size, m, parent, width):
    g = bpy.data.curves.new("type", "FONT")
    g.body = txt
    g.font = font
    g.align_x = "CENTER"
    g.align_y = "CENTER"
    g.size = size
    o = obj(g, p, m, parent)
    o.rotation_euler.x = pi / 2
    bpy.context.view_layer.update()
    if o.dimensions.x > width:
        o.scale *= width / o.dimensions.x
    return o


for i, line in enumerate(plan["card"]):
    text(
        line,
        (0, -0.029, 0.058 - 0.144 * i),
        (0.192, 0.087)[i],
        (berry, deep)[i],
        card,
        0.533,
    )
for i in [-1, 1]:
    orb((i * 0.266, -0.03, 0.151), 0.012, brass, card)
for y in [1.18]:
    cube((0, y, 1.086), (0.688, 0.9, 0.087), wood, 0.044)
    cube((0, y, 1.132), (0.646, 0.855, 0.015), paper, 0.005)
    for x in [-0.154, 0.154]:
        for j in [-0.197, 0.197]:
            d = donut((x, y + j, 1.196), None, rng.choice([walnut, cream, pink]), False)
            d.scale *= 0.84

# A three-sided practical set. Shelves, panes, tiled wall and warm pendants.
cube((0, 0, 3.71), (8.2, 7.75, 0.16), latte)
for u in [-2.48, -1.02, 0.44, 1.9]:
    cube((u, 0, 3.59), (0.128, 7.18, 0.15), wood, 0.022)
    for y in [1.84, -0.34]:
        cyl((u + 0.55, y, 3.61), 0.142, 0.034, glow)
wall = mat("f7b87f")
tile = mat("8cc3b0")
cube((0, 0.48, -0.06), (9, 9, 0.1), wood)
cube((0, 3.28, 1.94), (9, 0.16, 5), wall)
cube((3.17, 0.5, 2), (0.1, 7, 5), cream)
cube((-3.29, 0.4, 1.9), (0.1, 7, 5), mat("fed195"))
for j in range(17):
    for k in range(5):
        cube(
            (3.096, j * 0.358 - 2, k * 0.358 + 0.21),
            (0.047, 0.35, 0.35),
            tile if (j + k) % 2 else mint,
            0.01,
        )
for x in [-2.42, -0.86, 0.7, 2.26]:
    cube((x, 3.1, 1.38), (1.32, 0.1, 2.77), mint, 0.05)
    for z in [0.75, 1.52, 2.3]:
        cube((x, 2.96, z), (1.43, 0.43, 0.068), wood, 0.015)
        for j in range(4):
            q = x - 0.51 + j * 0.339
            h = rng.uniform(0.15, 0.35)
            u = cube(
                (q, 2.93, z + h / 2 + 0.04),
                (0.263, 0.23, h),
                rng.choice([latte, berry, paper, cream]),
                0.025,
            )
            cube(
                (q, 2.807, z + h / 2 + 0.04),
                (0.125, 0.014, h * 0.42),
                rng.choice([brass, mint, cream]),
                0.006,
            )
for z in [1.28, 2.01, 2.69]:
    cube((2.86, 0.65, z), (0.45, 4.7, 0.074), wood, 0.018)
    for j in range(11):
        h = rng.uniform(0.19, 0.39)
        c = rng.choice([mint, berry, latte, paper])
        cube((2.82, j * 0.379 - 1.41, z + h * 0.5 + 0.038), (0.29, 0.301, h), c, 0.04)
        cube(
            (2.66, j * 0.379 - 1.41, z + h * 0.5 + 0.043),
            (0.019, 0.182, 0.093),
            cream,
            0.004,
        )
window = mat("ffe0ad", 0.65, 2.7)
for j in range(5):
    y = -1.71 + j * 1.02
    cube((-3.18, y, 1.88), (0.05, 0.95, 2.94), window, 0.01)
    cube((-3.105, y + 0.47, 1.81), (0.11, 0.07, 3.42), mint, 0.01)
    for z in [0.71, 1.55, 2.57]:
        cube((-3.074, y, z), (0.12, 1.05, 0.067), mint, 0.01)
for x, y, z in [
    (-1.77, 1.52, 2.75),
    (0.25, 1.98, 2.54),
    (1.88, 1.38, 2.8),
    (0, -1.5, 3.46),
]:
    cyl((x, y, z + 0.66), 0.016, 1.23, walnut)
    orb((x, y, z - 0.03), 0.136, glow)
    bpy.ops.mesh.primitive_cone_add(
        vertices=48, radius1=0.315, radius2=0.072, depth=0.234
    )
    place(bpy.context.object, (x, y, z + 0.089), None, berry)
    ring((x, y, z - 0.03), 0.313, 0.017, brass)
for j in range(29):
    a = j / 28
    orb((-2.95 + 5.9 * a, 2.41, 2.54 - 0.39 * sin(a * pi * 2) ** 2), 0.043, glow)


def aim(o, v):
    o.rotation_euler = (Vector(v) - o.location).to_track_quat("-Z", "Y").to_euler()


for p, energy, size, color in [
    ((-2.85, -1.68, 3.35), 310, 2.15, (1, 0.79, 0.58)),
    ((2, 1.57, 3.62), 290, 1.95, (1, 0.65, 0.38)),
    ((1, -3.13, 2.73), 135, 2.76, (0.76, 0.86, 1)),
]:
    bpy.ops.object.light_add(type="AREA", location=p)
    light = bpy.context.object
    light.data.energy = energy
    light.data.size = size
    light.data.color = color
    aim(light, (0, 0, 1.32))
bpy.ops.object.light_add(type="SUN", location=(-3, -2, 5))
sun = bpy.context.object
sun.data.angle = 0.094
sun.data.energy = 1.36
sun.data.color = (1, 0.76, 0.51)
aim(sun, (0, 0, 0))


def mix(a, b, q):
    return a + (b - a) * q


def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def sample(keys, f):
    if f <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if f <= b[0]:
            return [
                mix(u, v, smooth((f - a[0]) / (b[0] - a[0])))
                for u, v in zip(a[1:], b[1:])
            ]
    return keys[-1][1:]


def segment(o, a, b, r):
    o.location = (a + b) / 2
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.scale = (r, r, (a - b).length * 0.5 + 0.061)


def facepos(x, z):
    return -0.383 * sqrt(max(0.05, 1 - (x / 0.427) ** 2 - (z / 0.466) ** 2))


class Player:
    def __init__(self, role):
        self.role = role
        self.info = plan["rig"][role]
        self.q = 1 if role == "guest" else -1
        self.id = self.info["actor"]
        self.root = root = pivot()
        self.head = h = pivot((0, 0, 1.735), root)
        skin = self.skin = mat(self.info["skin"])
        hair = mat(self.info["hair"])
        cloth = mat(self.info["shirt"])
        self.sleeves = []
        self.eyes = []
        self.brows = []
        self.hands = []
        self.pupils = []
        self.torso = orb((0, 0, 0.944), (0.348, 0.265, 0.488), cloth, root)
        cyl((0, 0, 1.31), 0.133, 0.264, skin, root)
        ring((0, 0, 1.305), 0.175, 0.052, cream, root)
        if self.q < 0:
            cube((0, -0.223, 1.016), (0.491, 0.104, 0.48), mint, 0.052, root)
            for a in [-1, 1]:
                curve(
                    [
                        (0.18 * a, -0.284, 1.14),
                        (0.19 * a, -0.194, 1.3),
                        (0.19 * a, 0, 1.345),
                        (0.17 * a, 0.16, 1.2),
                    ],
                    0.037,
                    mint,
                    root,
                )
                orb((0.18 * a, -0.279, 1.206), 0.026, brass, root)
            donut_pin = ring((0, -0.285, 1.163), 0.056, 0.021, pink, root)
            donut_pin.rotation_euler.x = pi / 2
        else:
            for j in [0, 1, 2]:
                z = 1.195 - j * 0.092
                orb(
                    (0, -0.266 * sqrt(1 - ((z - 0.944) / 0.488) ** 2), z),
                    0.021,
                    cream,
                    root,
                )
        for a in [-1, 1]:
            orb((0.165 * a, 0, 0.44), (0.141, 0.14, 0.449), deep, root)
            self.sleeves.append(
                (orb((0, 0, 0), 0.11, cloth), orb((0, 0, 0), 0.11, cloth))
            )
            palm = pivot()
            orb((0, 0, 0), (0.093, 0.084, 0.099), skin, palm)
            for j in range(3):
                orb(
                    (-0.026 + 0.039 * j, -0.034, 0.053),
                    (0.031, 0.049, 0.067),
                    skin,
                    palm,
                )
            orb((-0.078 * a, -0.009, 0.022), (0.045, 0.046, 0.06), skin, palm)
            self.hands.append(palm)
        orb((0, 0, 0), (0.427, 0.383, 0.466), skin, h)
        orb((0, 0.104, 0.092), (0.448, 0.376, 0.431), hair, h)
        for a in [-1, 1]:
            orb((a * 0.412, 0, -0.053), (0.068, 0.058, 0.083), skin, h)
            orb((a * 0.424, -0.045, -0.047), (0.038, 0.024, 0.052), blush, h)
            if self.q < 0:
                orb((a * 0.426, -0.038, -0.12), 0.029, brass, h)
            orb((a * 0.377, -0.094, 0.143), (0.054, 0.103, 0.183), hair, h)
            x = a * 0.163
            e = pivot((x, facepos(x, -0.022), -0.022), h)
            e.rotation_euler.z = a * 0.38
            orb((0, 0, 0), (0.069, 0.027, 0.088), black, e)
            iris = orb((0, -0.022, -0.017), (0.046, 0.009, 0.046), walnut, e)
            iris2 = orb((-0.017, -0.03, 0.029), 0.017, white, e)
            iris3 = orb((0.016, -0.032, -0.024), 0.006, latte, e)
            self.pupils.append((iris, iris2, iris3))
            self.eyes.append(e)
            b = pivot((x, facepos(x, 0.111), 0.111), h)
            b.rotation_euler.z = a * 0.38
            curve(
                [(-0.071, 0, -0.006), (0, -0.009, 0.01), (0.077, 0, -0.005)],
                0.017,
                hair,
                b,
                [0.3, 1, 0.52],
            )
            self.brows.append(b)
            c = orb(
                (0.255 * a, facepos(0.255, -0.127), -0.127),
                (0.081, 0.009, 0.033),
                blush,
                h,
            )
            c.rotation_euler.z = a * 0.664
            c.rotation_euler.x = 0.338
            for j in range(3):
                xx = a * (0.249 + j * 0.027)
                zz = -0.1 - j % 2 * 0.016
                orb((xx, facepos(xx, zz) - 0.009, zz), 0.0075, wood, h)
        orb((0, -0.378, -0.103), (0.046, 0.039, 0.036), skin, h)
        self.mouth = orb((0, -0.329, -0.235), 0.013, black, h)
        self.tongue = orb((0, -0.344, -0.257), 0.013, pink, h)
        self.grin = pivot((0, -0.333, -0.235), h)
        curve(
            [(-0.066, 0.001, 0.022), (0, -0.002, 0), (0.066, 0.001, 0.023)],
            0.011,
            black,
            self.grin,
            [0.67, 1, 0.67],
        )
        if self.q > 0:
            cap = pivot((0, 0.005, 0.255), h)
            cap.rotation_euler.y = 0.13
            orb((0, 0.02, 0.021), (0.463, 0.412, 0.283), cloth, cap)
            orb((0, -0.279, 0.009), (0.44, 0.273, 0.044), deep, cap)
            orb((0, 0.02, 0.302), 0.048, cloth, cap)
            orb((0, -0.375, 0.105), (0.105, 0.022, 0.069), cream, cap)
            for a in [-1, 1]:
                leaf = orb((a * 0.023, -0.394, 0.115), (0.022, 0.008, 0.044), mint, cap)
                leaf.rotation_euler.y = a * 0.56
            for a in [-1, 0, 1]:
                orb((a * 0.156, -0.268, 0.228), (0.123, 0.087, 0.099), hair, h)
            self.first = donut((0, -0.044, 0.168), self.hands[1], pink)
            self.first.rotation_euler.x = pi / 2
            self.first.scale *= 0.84
            self.moustache = pivot()
            for a in [-1, 1]:
                curve(
                    [
                        (0, 0, 0),
                        (a * 0.048, -0.008, 0.007),
                        (a * 0.112, 0.008, -0.012),
                        (a * 0.171, 0.024, 0.009),
                    ],
                    0.042,
                    black,
                    self.moustache,
                    [0.77, 1, 0.75, 0.12],
                )
        else:
            for j in range(-3, 4):
                x = 0.102 * j
                u = orb(
                    (x, -0.281 + 0.98 * x * x, 0.29 + 0.043 * sin(j * 0.81)),
                    (0.159, 0.098, 0.139),
                    hair,
                    h,
                )
                u.rotation_euler.y = -0.31
            orb((0.122, 0.176, 0.479), (0.242, 0.235, 0.223), hair, h)
            ribbon = ring((0.1, 0.11, 0.423), 0.207, 0.043, berry, h)
            ribbon.rotation_euler.y = 0.21
            for a in [-1, 1]:
                u = orb(
                    (a * 0.119 - 0.157, -0.211, 0.437), (0.143, 0.075, 0.091), berry, h
                )
                u.rotation_euler.y = -a * 0.37
            orb((-0.157, -0.237, 0.442), 0.078, brass, h)

    def play(self, f):
        d = self.info
        q = self.q
        lower, turn, tilt, nod, look, down, eyebrow, smile, reach, lean = sample(
            d["keys"], f
        )
        t = f / 30
        breath = 0.009 * sin(2 * pi * 0.44 * t + q * 0.7)
        self.root.location = (
            -q * (0.818 - lean + 0.21 * smooth((lower + 0.04) / 0.65)),
            -0.011,
            -lower + breath,
        )
        self.root.rotation_euler.z = rad(62 * q)
        self.head.location.z = 1.746 + 0.011 * sin(t * 3.64) + 0.014 * nod / 10
        self.head.rotation_euler = (rad(nod), rad(tilt), rad(turn - 62 * q))
        blink = min([1] + [abs(f - b) / 2.7 for b in d["blink"]])
        for a, eye, b, (iris, dot, spark) in zip(
            [-1, 1], self.eyes, self.brows, self.pupils
        ):
            eye.scale.z = max(0.087, min(1, blink) * (0.93 + 0.17 * eyebrow))
            iris.location.x = 0.016 * look
            dot.location.x = -0.017 + 0.018 * look
            spark.location.x = 0.016 + 0.014 * look
            dot.location.z = 0.03 - 0.02 * down
            iris.location.z = -0.016 - 0.012 * down
            b.location.z = 0.117 + 0.053 * eyebrow + 0.016 * eyebrow * a * q
            b.location.y = facepos(a * 0.163, b.location.z) - 0.006
            b.rotation_euler.y = 0.21 * eyebrow * a - 0.12 * tilt / 10
        w, mh = job["lips"].get(self.id, {}).get(str(f), [0, 0])
        if mh == 0 and w == 0 and abs(smile) > 0.16:
            self.grin.scale = (1, 0.9, smile)
            self.grin.location.y = -0.332 - (0.013 if smile < 0 else 0)
            self.mouth.hide_render = True
        else:
            self.grin.scale = (0, 0, 0)
            self.mouth.hide_render = False
            self.mouth.scale = (max(0.046, w), 0.027, max(0.008, mh))
            self.mouth.location.z = -0.229 - mh * 0.21
        self.tongue.hide_render = mh < 0.039
        self.tongue.scale = (0.57 * w, 0.011, 0.235 * mh)
        self.tongue.location.z = -0.229 - mh * 0.73
        bpy.context.view_layer.update()
        if q == 1:
            mustache = self.moustache
            begin, end, fix = plan["disguise"]
            p = self.head.matrix_world @ Vector((0, -0.397, -0.147))
            amt = smooth((f - begin) / 6)
            slip = smooth((f - end) / 8) * (1 - smooth((f - fix) / 8))
            mustache.location = p + Vector((0, 0, -0.061 * slip))
            mustache.rotation_euler = self.head.matrix_world.to_euler()
            mustache.rotation_euler.y += 0.62 * slip
            mustache.scale = (amt,) * 3
        for side, (arm, sleeve), hand in zip([-1, 1], self.sleeves, self.hands):
            a = self.root.matrix_world @ Vector((side * 0.278, 0, 1.18))
            target = self.root.matrix_world @ Vector(
                (side * 0.364, -0.219, 0.91 + 0.025 * sin(t * 2.7 + side))
            )
            if q == 1 and side == 1:
                target = self.root.matrix_world @ Vector(
                    (0.368, -0.221, 1.055 + 0.014 * sin(3 * t))
                )
            elif side == -q:
                if q == 1:
                    goal = p + Vector((-0.012, -0.086, -0.058))
                else:
                    goal = Vector((0.294, -0.148, 1.153))
                target = target.lerp(goal, reach)
            if target.z > 1.0 and abs(target.x) < 0.51:
                target.z = max(1.154, target.z)
            # Two-link arm, pole out and down, fixed segment lengths for a reachable target.
            delta = target - a
            length = 0.366
            if delta.length > length * 2:
                delta = delta.normalized() * length * 2
                target = a + delta
            pole = Vector((-0.43 * q, side * q * 0.62, -1))
            perp = (pole - pole.project(delta)).normalized()
            elbow = (
                a
                + delta * 0.5
                + perp * sqrt(max(0, length * length - delta.length_squared * 0.25))
            )
            segment(arm, a, elbow, 0.128)
            segment(sleeve, elbow, target, 0.108)
            hand.location = target
            hand.rotation_euler = (
                rad(7),
                rad(side * 11),
                rad(q * (44 if side == -q else 2)),
            )


guest = Player("guest")
baker = Player("baker")
bpy.ops.object.camera_add()
cam = s.camera = bpy.context.object
cam.data.sensor_fit = "HORIZONTAL"
cam.data.sensor_width = 24
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 7
cam.data.clip_start = 0.03
cam.data.clip_end = 50
for f in json.loads(indices):
    shot = next(x for x in plan["shots"] if x["start"] <= f < x["stop"])
    guest.play(f)
    baker.play(f)
    a, b = shot["camera"]
    u = smooth((f - shot["start"]) / (shot["stop"] - shot["start"]))
    loc = [mix(x, y, u) for x, y in zip(a, b)]
    cam.location = loc[:3]
    aim(cam, loc[3:6])
    cam.data.lens = loc[6]
    cam.data.dof.focus_distance = loc[7]
    cam.data.dof.aperture_fstop = loc[8]
    s.render.filepath = str(Path(dest) / f"{f:06}.png")
    bpy.ops.render.render(write_still=True)

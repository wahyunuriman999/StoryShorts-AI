"""Procedural Blender stage. Run inside factory-startup Blender through studio.py."""

import json
from math import sin, cos, pi
from pathlib import Path
import random
import sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

world_path, folder, selections, quality = sys.argv[sys.argv.index("--") + 1 :]
job = json.loads(Path(world_path).read_text(encoding="utf8"))
root = Path(folder)
p = job["plan"]
fps = p["fps"]
style = p["studio"]
rng = random.Random(style["seed"])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(quality)
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 2
scene.cycles.sample_clamp_indirect = 4
scene.cycles.seed = 43
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = p["size"]
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.compression = 12
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Dusk")
scene.world.color = (0.045, 0.062, 0.145)
R = pi / 180


def color(h):
    return tuple((int(h[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)


def material(h, rough=0.35, metal=0.1, emit=0):
    m = bpy.data.materials.new(h)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = color(h)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = color(h)
    b.inputs["Emission Strength"].default_value = emit
    if emit and hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    return m


def power(m, val):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = val


def put(o, loc, par, mat=None):
    o.parent = par
    o.location = loc
    if mat:
        o.data.materials.append(mat)
    return o


def pivot(label, loc=(0, 0, 0), par=None):
    o = bpy.data.objects.new(label, None)
    scene.collection.objects.link(o)
    return put(o, loc, par)


def box(loc, dim, mat, bev=0, par=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = put(bpy.context.object, loc, par, mat)
    for v in o.data.vertices:
        v.co.x *= dim[0]
        v.co.y *= dim[1]
        v.co.z *= dim[2]
    if bev:
        b = o.modifiers.new("Rolled edge", "BEVEL")
        b.width = bev
        b.segments = 5
        b.harden_normals = True
        o.modifiers.new("Surface", "WEIGHTED_NORMAL")
    return o


def ball(loc, radii, mat, par=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1)
    o = put(bpy.context.object, loc, par, mat)
    o.scale = radii
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def disc(loc, r, d, mat, par=None, axis="z"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=r, depth=d)
    o = put(bpy.context.object, loc, par, mat)
    o.rotation_euler = (pi / 2 if axis == "y" else 0, pi / 2 if axis == "x" else 0, 0)
    b = o.modifiers.new("Rim", "BEVEL")
    b.segments = 3
    b.width = min(0.015, d * 0.24, r * 0.2)
    o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def bar(o, a, b):
    a, b = Vector(a), Vector(b)
    o.location = (a + b) * 0.5
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.scale.z = (b - a).length


def lamp(loc, energy, h, r, target=None):
    d = bpy.data.lights.new("Light", "AREA" if target else "POINT")
    o = bpy.data.objects.new("Fixture", d)
    scene.collection.objects.link(o)
    o.location = loc
    d.energy = energy
    d.color = color(h)[:3]
    if target:
        d.shape = "DISK"
        d.size = r
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else:
        d.shadow_soft_size = r
    return o


dark = material("17203b", 0.3, 0.5)
carbon = material("283348", 0.47, 0.35)
gold = material("ED9944", 0.25, 0.56)
porcelain = material("FDF1D7", 0.29, 0.15)
glass = material("101730", 0.27, 0.38)
blush = material("FF6860", emit=0.85)
glint = material("FFFCDF", emit=3)
red = material("FF3116", emit=4)
mint = material("57FFDF", emit=3)
warm = material("FFA538", emit=4)
cool = material("4787FF", emit=2.5)
ground = material(style.get("floor", "384062"), 0.25, 0.42)
# Break up the light reflected by the wet platform.
tree = ground.node_tree
noise = tree.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 120
noise.inputs["Detail"].default_value = 4
bump = tree.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.16
bump.inputs["Distance"].default_value = 0.025
tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
tree.links.new(bump.outputs["Normal"], tree.nodes["Principled BSDF"].inputs["Normal"])
box((0, 0, -0.08), (40, 12, 0.16), ground)
for y in (-1.9, 1.6, 1.7):
    box((0, y, 0.001), (32, 0.04, 0.002), gold)
for i in range(-9, 10):
    box((i * 0.75, 1.27, 0.003), (0.56, 0.09, 0.004), porcelain)
for x in (-5, -2.9, 2.9, 5):
    box((x, 2, 2), (0.14, 0.14, 4), carbon, 0.02)
    box((x, 1.92, 2.5), (0.046, 0.03, 2.2), warm)
for z in (0.16, 0.78):
    box((0, 2, z), (20, 0.075, 0.07), carbon, 0.018)
box((0, 2, 0.737), (20, 0.04, 0.024), cool)
for x in (-3, 3):
    box((x, 0.5, 3.9), (5, 0.25, 0.08), warm)
# Skyline is seeded independently of frame order and shot selection.
towers = [material(h, 0.66, 0.18, 0.25) for h in ("273460", "182248", "28395B", "151E46")]
windows = [
    material(h, 0.5, 0, v) for h, v in (("FFC56B", 3), ("FF8972", 2), ("96E5FF", 2), ("7188FF", 2))
]
for i in range(-8, 9):
    x = i * 1.64 + 0.4
    y = rng.uniform(8, 14)
    top = rng.uniform(2, 8)
    box((x, y, top / 2 - 2), (1.58, 1, top + 4), rng.choice(towers))
    for k in range(-3, int(top / 0.52)):
        for j in (-1, 0, 1):
            if rng.random() < 0.47:
                box((x + j * 0.43, y - 0.51, k * 0.52), (0.24, 0.025, 0.14), rng.choice(windows))
    if i % 3 == 1:
        box((x - 0.68, y - 0.54, top - 2), (0.035, 0.03, 4), cool)
        ball((x + 0.25, y, top + 0.13), (0.04,) * 3, red)
lamp((-3, -3.3, 5), 390, "FFF1DD", 3.6, (0, 0, 1))
lamp((3, -1.6, 3.2), 190, "81BEFF", 2.7, (0, 0, 1))
lamp((-1.7, 1.2, 3.55), 540, "FF9D49", 2.4, (0, 0, 1))
lamp((2, 1.7, 2.6), 360, "568CFF", 2, (0.7, 0, 1.2))
lamp((0, 1.85, 1), 35, "4677FF", 1)
pulse = lamp((0, -0.65, 1), 0, "5DFFDE", 0.3)
charge = material("ADFFFF", emit=4)
spark = ball((0, 0, 0), (0.001,) * 3, charge)
orbs = [ball((0, 0, 0), (0.001,) * 3, mint if i % 3 else glint) for i in range(15)]


class Actor:
    def __init__(self, name, c):
        self.name = name
        self.index = c["side"]
        self.s = c["scale"]
        self.base = g = pivot(name)
        g.scale = (self.s,) * 3
        self.tint = m = material(c["shell"], 0.29, 0.28)
        accent = material(c["accent"], 0.46, 0.12)
        self.led = l = material(c["led"], 0.28, 0.12, 2)
        self.flame = f = material(c["led"], 0.25, 0.2, 3)
        self.head = h = pivot("face", (0, 0, 1.35), g)
        box((0, 0, 0), (1.12, 0.85, 0.9), m, 0.28, h)
        box((0, -0.29, -0.016), (1.035, 0.35, 0.747), dark, 0.172, h)
        box((0, -0.34, -0.015), (0.98, 0.29, 0.69), glass, 0.142, h)
        self.eyes = []
        self.brows = []
        for u in [-1, 1]:
            disc((u * 0.55, 0, 0), 0.206, 0.105, dark, h, "x")
            disc((u * 0.607, 0, 0), 0.165, 0.055, porcelain, h, "x")
            disc((u * 0.641, 0, 0), 0.106, 0.025, m, h, "x")
            disc((u * 0.66, 0, 0), 0.052, 0.02, l, h, "x")
            self.eyes.append(ball((u * 0.196, -0.493, 0.012), (0.046, 0.019, 0.087), l, h))
            self.brows.append(box((u * 0.195, -0.492, 0.17), (0.116, 0.015, 0.022), l, 0.007, h))
            ball((u * 0.298, -0.49, -0.113), (0.057, 0.012, 0.019), blush, h)
        self.lips = [ball((0, 0, 0), (0.012,) * 3, l, h) for _ in range(11)]
        self.mouth = ball((0, -0.494, -0.121), (0.065, 0.015, 0.04), l, h)
        self.tip = pivot("sensor", (0.09 * self.index, 0, 0.412), h)
        if c["crest"] == "leaf":
            for u in [-1, 1]:
                ball(
                    (u * 0.083, 0, 0.127), (0.057, 0.047, 0.148), accent, self.tip
                ).rotation_euler.y = u * 0.76
        else:
            disc((0, 0, 0.117), 0.021, 0.24, dark, self.tip)
            ball((0, 0, 0.255), (0.077,) * 3, l, self.tip)
        # Collar, power gauge and thruster.
        box((0, 0, 0.565), (0.738, 0.54, 0.67), m, 0.162, g)
        box((0, 0, 0.851), (0.827, 0.621, 0.138), accent, 0.065, g)
        box((-0.247, -0.293, 0.72), (0.144, 0.057, 0.244), accent, 0.024, g).rotation_euler.y = 0.22
        box((0, -0.281, 0.534), (0.478, 0.062, 0.237), dark, 0.03, g)
        box((0.242, -0.29, 0.534), (0.045, 0.041, 0.077), dark, 0.015, g)
        self.bars = [
            box((-0.15 + i * 0.10, -0.32, 0.534), (0.073, 0.024, 0.143), mint, 0.011, g)
            for i in range(4)
        ]
        disc((0, 0, 0.253), 0.255, 0.112, carbon, g)
        disc((0, 0, 0.187), 0.213, 0.04, f, g)
        self.jet = ball((0, 0, 0.114), (0.13, 0.13, 0.082), f, g)
        self.spot = lamp((0, 0, 0), 7, c["led"], 0.22)
        self.arms = []
        for u in [-1, 1]:
            shoulder = (u * 0.354, 0, 0.7)
            ball(shoulder, (0.109,) * 3, carbon, g)
            rod = disc((0, 0, 0), 0.064, 1, dark, g)
            hand = pivot("mitten", par=g)
            ball((0, 0, 0), (0.127, 0.133, 0.136), porcelain, hand)
            ball((-u * 0.062, -0.088, 0.044), (0.057, 0.058, 0.071), porcelain, hand)
            disc((u * 0.116, 0, 0), 0.078, 0.026, gold, hand, "x")
            self.arms.append((u, shoulder, rod, hand))
        self.inner = self.arms[0 if self.index == 1 else 1][-1]
        self.coords = None

    def pose(self, v, t, join, socket, speech):
        side = self.index
        g = self.base
        bob = 0.027 * sin(3.7 * t + side)
        g.location = (v["x"], v["y"], v["z"] + bob)
        g.rotation_euler = (v["lean"] * R, v["bank"] * R, v["turn"] * R)
        self.head.rotation_euler = (
            R * (v["nod"] + 1.8 * sin(3 * t + side)),
            R * v["tilt"],
            R * v["yaw"],
        )
        self.tip.rotation_euler.y = side * 0.21 + 0.12 * sin(5 * t)
        self.coords = v
        on = v["awake"]
        power(self.led, 2.7 * on)
        power(self.flame, 2 + v["boost"] * 5)
        self.jet.scale.z = 0.083 + 0.018 * sin(t * 24) + 0.066 * v["boost"]
        self.spot.location = (g.location.x, g.location.y, 0.12 + g.location.z * 0.48)
        self.spot.data.energy = 4 + v["boost"] * 15
        blink = min(1, max(0, (abs((t + 0.37 * side) % 2.83 - 1.08) - 0.016) * 14))
        for i, u in enumerate([-1, 1]):
            eye = self.eyes[i]
            eye.location.x = u * 0.196 + v["look"] * 0.046
            eye.scale.z = 0.009 + on * blink * (0.079 + v["surprise"] * 0.027)
            eye.rotation_euler.y = u * v["smile"] * 0.18
            brow = self.brows[i]
            brow.rotation_euler.y = (
                u * (0.04 + v["smile"] * 0.035) if v["smile"] > 0 else -u * v["smile"] * 0.56
            )
            brow.location.z = 0.161 + v["surprise"] * 0.042
        w, ht = speech
        self.mouth.scale = (w, 0.012, ht) if ht > 0.01 else (0.0001,) * 3
        for i, lip in enumerate(self.lips):
            q = (i - 5) / 5
            lip.location = (q * 0.073, -0.495, -0.133 + q * q * v["smile"] * 0.047)
            lip.scale = (0.0001,) * 3 if ht > 0.01 else (0.012, 0.009, 0.012)
        for i, b in enumerate(self.bars):
            n = round(v["energy"])
            b.data.materials[0] = (
                carbon
                if i >= n
                else (red if n == 1 and sin(11 * t) > -0.48 else (carbon if n == 1 else mint))
            )
        g.update_tag()

    def arms_at(self, join, socket):
        v = self.coords
        for u, a, rod, hand in self.arms:
            up = v["wave"] if u == self.index else v["reach"]
            b = Vector((u * (0.457 + 0.23 * up), -0.095 - 0.233 * up, 0.395 + 0.565 * up))
            if u == -self.index:
                contact = Vector(socket) + Vector((self.index * 0.129 * self.s, 0, 0))
                b = b.lerp(self.base.matrix_world.inverted() @ contact, join)
            bar(rod, a, b)
            hand.location = b


class Doll:
    """Counter-height puppet with eyeballs, brows, jaw shapes and articulated sleeves."""

    def __init__(self, name, c):
        self.name = name
        self.index = c["side"]
        self.s = c["scale"]
        self.base = g = pivot(name)
        g.scale = (self.s,) * 3
        self.head = h = pivot("skull", (0, 0, 1.37), g)
        skin = material(c["skin"], 0.56, 0)
        hair = material(c["hair"], 0.48, 0.03)
        shirt = material(c["shell"], 0.52, 0.02)
        apron = material(c["accent"], 0.61, 0)
        lip = material("64273C", 0.56, 0)
        iris = material("3C1A21", 0.28, 0.05)
        blushmat = material("E67B69", 0.62, 0)
        box((0, 0, 0), (1.04, 0.85, 0.96), skin, 0.302, h)
        for u in [-1, 1]:
            ball((u * 0.505, 0, -0.07), (0.094, 0.088, 0.116), skin, h)
            ball((u * 0.55, -0.063, -0.07), (0.04, 0.022, 0.055), blushmat, h)
        # Bangs are arranged across the forehead with an asymmetric part.
        box((0, 0.062, 0.309), (1.119, 0.935, 0.523), hair, 0.22, h)
        if c["crest"] == "bun":
            ball((0.198, 0.16, 0.597), (0.262, 0.244, 0.219), hair, h)
            ball((0.19, 0.132, 0.49), (0.271, 0.23, 0.067), apron, h)
            box((0, 0.24, -0.032), (1.124, 0.53, 0.94), hair, 0.23, h)
            for u in (-1, 1):
                ball((u * 0.481, -0.22, 0.12), (0.087, 0.092, 0.28), hair, h)
            for x in (-0.263, 0.268):
                o = ball((x, -0.365, 0.333), (0.32, 0.118, 0.125), hair, h)
                o.rotation_euler.y = 0.46 if x > 0 else -0.46
        else:
            for i in (-2, -1, 0, 1, 2):
                o = ball(
                    (i * 0.179, -0.344, 0.373 + 0.038 * i),
                    (0.136, 0.147, 0.183 - 0.016 * i),
                    hair,
                    h,
                )
                o.rotation_euler.y = 0.62
            for u in [-1, 1]:
                box((u * 0.49, 0.05, 0.14), (0.122, 0.488, 0.312), hair, 0.058, h)
        ball((0, -0.435, -0.088), (0.041, 0.032, 0.029), skin, h)
        self.eyes = []
        self.brows = []
        for u in [-1, 1]:
            eye = pivot("pupil", (u * 0.194, -0.42, -0.015), h)
            ball((0, 0, 0), (0.059, 0.027, 0.085), iris, eye)
            ball((-0.016, -0.024, 0.034), (0.016, 0.008, 0.016), glint, eye)
            ball((0.018, -0.026, -0.029), (0.007, 0.005, 0.007), porcelain, eye)
            self.eyes.append(eye)
            self.brows.append(box((u * 0.194, -0.437, 0.118), (0.143, 0.026, 0.03), hair, 0.012, h))
            ball((u * 0.294, -0.422, -0.126), (0.068, 0.019, 0.029), blushmat, h)
        self.mouth = ball((0, -0.43, -0.203), (0.066, 0.016, 0.037), lip, h)
        self.lips = [ball((0, 0, 0), (0.01,) * 3, lip, h) for _ in range(13)]
        disc((0, 0, 0.924), 0.136, 0.28, skin, g)
        box((0, 0, 0.564), (0.696, 0.485, 0.688), shirt, 0.137, g)
        for u in (-1, 1):
            box((u * 0.202, -0.21, 0.787), (0.083, 0.07, 0.246), apron, 0.03, g)
            ball((u * 0.207, -0.263, 0.712), (0.025, 0.012, 0.025), gold, g)
            box((u * 0.176, 0, 0.188), (0.312, 0.388, 0.625), carbon, 0.075, g)
            box((u * 0.178, -0.066, -0.113), (0.321, 0.55, 0.155), dark, 0.06, g)
        box((0, -0.218, 0.468), (0.544, 0.076, 0.5), apron, 0.035, g)
        box((0, -0.266, 0.484), (0.28, 0.025, 0.146), shirt, 0.011, g)
        self.arms = []
        for u in (-1, 1):
            upper = ball((0, 0, 0), (0.101, 0.107, 0.17), shirt, g)
            fore = ball((0, 0, 0), (0.085, 0.086, 0.17), skin, g)
            hand = ball((0, 0, 0), (0.106, 0.104, 0.119), skin, g)
            ball((-u * 0.76, -0.14, 0.17), (0.43, 0.54, 0.6), skin, hand)
            self.arms.append((u, upper, fore, hand))
        self.inner = self.arms[0 if self.index == 1 else 1][-1]
        self.bars = [None, self.mouth]

    def pose(self, v, t, join, socket, speech):
        self.v = v
        self.base.location = (v["x"], v["y"], v["z"])
        self.base.rotation_euler = (R * v["lean"], R * v["bank"], R * v["turn"])
        self.head.location.z = 1.37 + 0.009 * sin(3.9 * t + self.index)
        self.head.rotation_euler = (R * (v["nod"] + 1.6 * sin(t * 3)), R * v["tilt"], R * v["yaw"])
        blink = min(1, max(0, (abs((t + 0.31 * self.index) % 3.09 - 1) - 0.015) * 13))
        for i, u in enumerate([-1, 1]):
            self.eyes[i].scale.z = 0.1 + blink * v["awake"] * (0.88 + 0.17 * v["surprise"])
            self.eyes[i].location.x = 0.194 * u + 0.038 * v["look"]
            self.brows[i].rotation_euler.y = u * (0.07 if v["smile"] > 0 else -0.53 * v["smile"])
            self.brows[i].location.z = 0.115 + 0.033 * v["surprise"]
        w, z = speech
        self.mouth.scale = (w, 0.02, z) if z > 0.01 else (0.0001,) * 3
        for i, lip in enumerate(self.lips):
            q = (i - 6) / 6
            lip.location = (q * 0.083, -0.427, -0.204 + q * q * v["smile"] * 0.044)
            lip.scale = (0.0001,) * 3 if z > 0.01 else (0.011,) * 3

    def arms_at(self, join, socket):
        for u, upper, fore, hand in self.arms:
            raise_by = self.v["wave"] if u == self.index else self.v["reach"]
            a = Vector((u * 0.322, 0, 0.78))
            b = Vector(
                (u * (0.443 + 0.19 * raise_by), -0.34 - 0.07 * raise_by, 0.583 + 0.579 * raise_by)
            )
            if u == -self.index:
                dest = Vector(socket) + Vector((self.index * 0.105 * self.s, 0, 0))
                b = b.lerp(self.base.matrix_world.inverted() @ dest, join)
            elbow = (a + b) * 0.5 + Vector((u * 0.129, 0.06, -0.116))
            for obj, v1, v2 in [(upper, a, elbow), (fore, elbow, b)]:
                bar(obj, v1, v2)
                obj.scale.z = obj.scale.z * 0.5 + 0.064
            hand.location = b


def cafe():
    wood = material("985037", 0.49, 0.04)
    wall = material("F7CA93", 0.64, 0)
    tiles = material("28746A", 0.48, 0.02)
    cream = material("FFEDC1", 0.43, 0)
    leaves = material("689549", 0.65, 0)
    coffee = material("431918", 0.24, 0.02)
    terracotta = material("CA5023", 0.57, 0.02)
    box((0, 2.22, 2), (12, 0.1, 5), wall)
    for i in range(-11, 12):
        for j in range(4):
            box((i * 0.34, 2.12, j * 0.33 + 0.16), (0.333, 0.07, 0.324), tiles, 0.009)
    for i in (-1, 1):
        box((i * 1.58, 2, 2.33), (1.72, 0.18, 1.74), wood, 0.046)
        for u in (-1, 1):
            for v in (-1, 1):
                box(
                    (i * 1.58 + 0.392 * u, 1.89, 2.33 + 0.395 * v),
                    (0.728, 0.08, 0.731),
                    material("FFE8AE", emit=2.6),
                )
    for i in [1.35, 2.13, 2.91]:
        box((0, 1.9, i), (5, 0.54, 0.081), wood, 0.022)
        for u in range(4):
            x = (u - 1.5) * 0.248
            disc((x, 1.84, i + 0.194), 0.105, 0.285, cream if u % 2 == 0 else terracotta)
            disc((x, 1.84, i + 0.352), 0.113, 0.042, wood)
    for x in (-1.69, 1.7):
        disc((x, 1.77, 1.5), 0.174, 0.252, terracotta)
        for i in range(-2, 3):
            ball((x + 0.12 * i, 1.75, 1.775), (0.078, 0.059, 0.257), leaves).rotation_euler.y = (
                0.51 * i
            )
    box((0, -1.13, 0.65), (14, 1.14, 0.15), wood, 0.045)
    box((0, -1.11, 0.263), (14, 1.07, 0.64), tiles, 0.022)
    for x in (-0.55, 0.56):
        disc((x, -0.936, 0.746), 0.236, 0.035, cream)
        disc((x, -0.936, 0.869), 0.143, 0.227, terracotta if x < 0 else tiles)
        disc((x, -0.936, 0.983), 0.12, 0.01, coffee)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.072,
            minor_radius=0.017,
            location=(x + (0.149 if x > 0 else -0.149), -0.944, 0.876),
            rotation=(pi / 2, 0, 0),
        )
        bpy.context.object.data.materials.append(terracotta if x < 0 else tiles)
    for x in [-1.34, 1.34]:
        disc((x, 0.57, 3.12), 0.012, 1.32, carbon)
        bpy.ops.mesh.primitive_cone_add(
            vertices=36, radius1=0.319, radius2=0.113, depth=0.219, location=(x, 0.57, 2.46)
        )
        bpy.context.object.data.materials.append(tiles)
        ball((x, 0.57, 2.377), (0.13,) * 3, warm)
        lamp((x, 0.4, 2.24), 42, "FFA965", 0.27)
    lamp((0, -2.8, 3.1), 147, "FFE5D0", 2.2, (0, 0, 1.43))


if style.get("set") == "cafe":
    cafe()
cast = {k: (Doll if c.get("kind") == "doll" else Actor)(k, c) for k, c in style["actors"].items()}

bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 36
cam.data.dof.use_dof = True
cam.data.dof.aperture_blades = 7


def project(o):
    v = world_to_camera_view(scene, cam, o.matrix_world.translation)
    return [round(v.x, 4), round(1 - v.y, 4), round(v.z, 3)]


for idx in json.loads(selections):
    key = f"{idx:06d}"
    j = job["frames"][str(idx)]
    t = idx / fps
    for name, actor in cast.items():
        actor.pose(j["actors"][name], t, j["touch"], j["socket"], j["mouth"].get(name, [0, 0]))
    bpy.context.view_layer.update()
    for a in cast.values():
        a.arms_at(j["touch"], j["socket"])
    amt = j["pulse"]
    socket = Vector(j["socket"])
    pulse.location = socket + Vector((0, -0.26, 0.085))
    pulse.data.energy = amt * 17
    spark.location = socket + Vector((0, -0.10, 0))
    spark.scale = (0.0001 + 0.088 * amt,) * 3
    for i, o in enumerate(orbs):
        ang = i * 2.4 + t * 2
        r = 0.13 + 0.56 * ((t * 1.35 + i * 0.11) % 1)
        o.location = socket + Vector((cos(ang) * r, -0.14 + sin(ang * 2) * 0.16, sin(ang) * r))
        o.scale = (0.0001 + 0.023 * amt * (1 - r),) * 3
    x, y, z, dist, pan, high, focal, iris, rack = j["camera"]
    cam.location = (x + pan, y - dist, z + high)
    vec = Vector((x, y, z)) - cam.location
    cam.rotation_euler = vec.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = focal
    cam.data.dof.focus_distance = vec.length + rack
    cam.data.dof.aperture_fstop = iris
    bpy.context.view_layer.update()
    tracking = {
        n: {
            "eyes": [project(e) for e in a.eyes],
            "hand": project(a.inner),
            "gauge": project(a.bars[1]),
        }
        for n, a in cast.items()
    }
    scene.render.filepath = str(root / (key + ".png"))
    bpy.ops.render.render(write_still=True)
    (root / (key + ".json")).write_text(json.dumps(tracking))

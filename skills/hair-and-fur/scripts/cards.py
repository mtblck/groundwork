"""Lay hair cards on a model: strips of painted hair that stand off the skin and follow its bones.

    blender -b --factory-startup --python cards.py -- body.glb out.glb --where 0,1,0,.4,.5,.9 [options]
    python cards.py body.glb out.glb --where 0,1,0,.4,.5,.9 [options]     (with the bpy package installed)

  --where BOX     where hair grows: x0,x1,y0,y1,z0,z1, each 0 to 1 across the model's size in Blender
  --flow 0,.4,-1  the way it lies, in Blender's directions (default: back and down)
  --count 200     how many cards
  --length .15    of the model's height
  --width .05     of the model's height
  --lift 25       degrees it stands up from the skin at the root
  --droop .5      how far it bends toward the flow by the tip, 0 to 1
  --steps 4       pieces along each card
  --picture P     painted strips side by side, see-through, roots at the top
  --strips 4      how many strips are in the picture
  --seed 1

Without --picture it draws plain brown stand-in strips, so the shape can be judged first.
Writes body and hair together, as separate meshes. The hair's second UV map is for a shader: across
runs 0 at the root to 1 at the tip, up is a random number per card.
"""
import argparse, json, math, os, random, sys, tempfile

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def options():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for i, a in enumerate(argv[:-1]):
        if a in ("--flow", "--where"):          # may start with a minus sign
            argv[i:i + 2] = [a + "=" + argv[i + 1], ""]
    argv = [a for a in argv if a]
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("out")
    p.add_argument("--where", required=True)
    p.add_argument("--flow", default="0,.4,-1")
    p.add_argument("--count", type=int, default=200)
    p.add_argument("--length", type=float, default=0.15)
    p.add_argument("--width", type=float, default=0.05)
    p.add_argument("--lift", type=float, default=25)
    p.add_argument("--droop", type=float, default=0.5)
    p.add_argument("--steps", type=int, default=4)
    p.add_argument("--picture")
    p.add_argument("--strips", type=int, default=4)
    p.add_argument("--seed", type=int, default=1)
    return p.parse_args(argv)


def stand_in(strips, path):
    """Tapering strokes in brown, so the cards can be judged before anyone paints hair."""
    from PIL import Image, ImageDraw
    rnd = random.Random(7)
    w, h = 128, 512
    im = Image.new("RGBA", (w * strips, h), (96, 62, 36, 0))
    d = ImageDraw.Draw(im)
    for s in range(strips):
        for i in range(34):
            x = w * s + rnd.uniform(0.16, 0.84) * w
            end = h * rnd.uniform(0.55, 0.97)
            lean, fat, tone = rnd.uniform(-9, 9), rnd.uniform(5, 9), rnd.randint(-24, 24)
            color = (112 + tone, 72 + tone * 2 // 3, 42 + tone // 2, 255)
            side = [(x + lean * (t / 12) ** 2, end * t / 12, fat * (1 - (t / 12) ** 1.6)) for t in range(13)]
            d.polygon([(a - f, b) for a, b, f in side] + [(a + f, b) for a, b, f in reversed(side)], fill=color)
    im.save(path)


def main():
    o = options()
    rnd = random.Random(o.seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(o.model))
    shapes = {b.custom_shape for r in bpy.data.objects if r.type == "ARMATURE" for b in r.pose.bones if b.custom_shape}
    rigs = [r for r in bpy.data.objects if r.type == "ARMATURE"]
    for r in rigs:
        r.data.pose_position = "REST"
    bpy.context.view_layer.update()
    body = max((m for m in bpy.data.objects if m.type == "MESH" and m not in shapes),
               key=lambda m: len(m.data.polygons))
    world = body.matrix_world
    turn = world.to_3x3().inverted().transposed()
    pts = [world @ v.co for v in body.data.vertices]
    lo = Vector(min(p[i] for p in pts) for i in range(3))
    size = Vector(max(p[i] for p in pts) for i in range(3)) - lo
    box = [float(x) for x in o.where.split(",")]
    flow = Vector(float(x) for x in o.flow.split(",")).normalized()
    tall = size.z
    tree = BVHTree.FromPolygons(pts, [tuple(f.vertices) for f in body.data.polygons])

    # Pick roots spread by area, dropping any that crowd another.
    faces, areas = [], []
    for f in body.data.polygons:
        c = sum((pts[i] for i in f.vertices), Vector()) / len(f.vertices)
        if all(box[2 * i] <= (c[i] - lo[i]) / (size[i] or 1) <= box[2 * i + 1] for i in range(3)):
            faces.append(f)
            areas.append(sum(((pts[f.vertices[k]] - pts[f.vertices[0]]).cross(
                pts[f.vertices[k + 1]] - pts[f.vertices[0]])).length / 2 for k in range(1, len(f.vertices) - 1)))
    if not faces:
        sys.exit("no skin inside --where")
    apart = math.sqrt(sum(areas) / o.count) * 0.7
    roots = []
    for f in rnd.choices(faces, areas, k=o.count * 12):
        a, b, c = (pts[i] for i in f.vertices[:3])
        u, v = rnd.random(), rnd.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        p = a + (b - a) * u + (c - a) * v
        if all((p - q).length > apart for q, _, _ in roots):
            roots.append((p, (turn @ f.normal).normalized(), f.vertices[0]))
            if len(roots) == o.count:
                break

    co, tri, uv, normal, more, bone = [], [], [], [], [], []
    names = {g.index: g.name for g in body.vertex_groups}
    for p, n, near in roots:
        along = flow - n * flow.dot(n)
        if along.length < 0.05:
            along = n.orthogonal()
        along.normalize()
        side = n.cross(along).normalized()
        a = math.radians(o.lift * rnd.uniform(0.7, 1.3))
        way = along * math.cos(a) + n * math.sin(a)
        long = o.length * tall * rnd.uniform(0.8, 1.2)
        half = o.width * tall * rnd.uniform(0.8, 1.2) / 2
        strip, tint, start = rnd.randrange(o.strips), rnd.random(), len(co)
        at = p - n * long * 0.03                                     # sink the root so no gap shows
        for k in range(o.steps + 1):
            t = k / o.steps
            for s in (-1, 1):
                q = at + side * s * half * (1 - 0.35 * t)
                if k:                                                # keep it out of the skin
                    hit, hn, _, _ = tree.find_nearest(q)
                    if hit is not None and (q - hit).dot(hn) < 0.012 * long:
                        q = hit + hn * 0.012 * long * (1 + t)
                co.append(q)
                uv.append(((strip + (0.03 if s < 0 else 0.97)) / o.strips, 1 - t))
                normal.append(n)
                more.append((t, tint))
                bone.append(near)
            way = way.lerp(flow, o.droop / o.steps).normalized()
            at = at + way * long / o.steps
        for k in range(o.steps):
            i = start + 2 * k
            tri.append((i, i + 2, i + 3, i + 1))             # facing out, or the hair renders black

    me = bpy.data.meshes.new("Hair")
    me.from_pydata(co, [], tri)
    layer = me.uv_layers.new(name="UVMap")
    extra = me.uv_layers.new(name="TipAndRandom")
    layer = me.uv_layers["UVMap"]
    for l in me.loops:
        layer.data[l.index].uv = uv[l.vertex_index]
        extra.data[l.index].uv = more[l.vertex_index]
    # Light the cards like the skin under them. Lit as flat cards, they flicker as they turn.
    me.normals_split_custom_set_from_vertices(normal)
    hair = bpy.data.objects.new("Hair", me)
    bpy.context.scene.collection.objects.link(hair)

    path = o.picture and os.path.abspath(o.picture)
    if not path:
        path = os.path.join(tempfile.mkdtemp(), "hair.png")
        stand_in(o.strips, path)
    m = bpy.data.materials.new("Hair")
    m.use_nodes = True
    m.use_backface_culling = False
    nodes = m.node_tree.nodes
    b = next(x for x in nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1
    pic = nodes.new("ShaderNodeTexImage")
    pic.image = bpy.data.images.load(path)
    # A hard edge, not a soft one: soft see-through layers sort wrongly in games.
    edge = nodes.new("ShaderNodeMath")
    edge.operation = "ROUND"
    m.node_tree.links.new(pic.outputs["Color"], b.inputs["Base Color"])
    m.node_tree.links.new(pic.outputs["Alpha"], edge.inputs[0])
    m.node_tree.links.new(edge.outputs[0], b.inputs["Alpha"])
    me.materials.append(m)

    if rigs and body.vertex_groups:                                  # each card rides on its root's bones
        for i, near in enumerate(bone):
            for g in body.data.vertices[near].groups:
                name = names[g.group]
                (hair.vertex_groups.get(name) or hair.vertex_groups.new(name=name)).add([i], g.weight, "REPLACE")
        hair.modifiers.new("Armature", "ARMATURE").object = rigs[0]
        hair.parent = rigs[0]
        hair.matrix_parent_inverse = rigs[0].matrix_world.inverted()
    for r in rigs:
        r.data.pose_position = "POSE"
    for x in shapes:
        x.hide_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(o.out), use_visible=True)
    print(json.dumps({"cards": len(roots), "hair triangles": len(tri) * 2, "asked for": o.count}))


main()

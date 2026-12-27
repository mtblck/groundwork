"""Photograph a model for review: every side, in color, plain gray, solid black and game size.

    blender -b --factory-startup --python shoot.py -- model.glb out_dir [options]
    python shoot.py model.glb out_dir [options]        (with the bpy package installed)

  --front -Y     which way the model faces in Blender: -Y (default for glTF), Y, X or -X
  --size 640     picture size in pixels
  --game 96      height in pixels of the creature on the player's screen
  --clip NAME    pose the model from this animation (default: its rest pose)
  --at 0.5       how far through the clip, 0 to 1
  --all-clips    also one sheet with every clip at five moments
  --paint P.png  wrap this picture on the model, for models whose paint is a separate file
  --match P.png  the approved picture: find the angle it was drawn from and measure how
                 well the outlines agree (needs Pillow and numpy)

Writes sheet.png (the page to look at), one transparent PNG per side for compare.py, and
report.json. Uses the CPU, so it works on a machine with no graphics card.
"""
import argparse, json, math, os, sys

import bpy
from mathutils import Matrix, Vector

SIDES = {"front": 0, "three-quarter": 40, "side": 90, "back": 180}
FACING = {"-Y": 0, "X": 90, "Y": 180, "-X": 270}


def options():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    # "-Y" would otherwise be read as an option
    for i, a in enumerate(argv[:-1]):
        if a == "--front":
            argv[i:i + 2] = ["--front=" + argv[i + 1]]
            break
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("out")
    p.add_argument("--front", default="-Y", choices=FACING)
    p.add_argument("--size", type=int, default=640)
    p.add_argument("--game", type=int, default=96)
    p.add_argument("--clip")
    p.add_argument("--at", type=float, default=0.0)
    p.add_argument("--all-clips", action="store_true")
    p.add_argument("--paint")
    p.add_argument("--match")
    return p.parse_args(argv)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
    else:
        sys.exit("can't open " + ext)
    # The importer adds a small ball to draw bones with. It isn't part of the model.
    shapes = {b.custom_shape for o in bpy.data.objects if o.type == "ARMATURE"
              for b in o.pose.bones if b.custom_shape}
    meshes = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in shapes and not o.hide_render:
            meshes.append(o)
        elif o.type in {"MESH", "LIGHT", "CAMERA"}:
            o.hide_render = True
    if not meshes:
        sys.exit("no mesh in " + path)
    return meshes


def pose(clip, at):
    for rig in (o for o in bpy.data.objects if o.type == "ARMATURE"):
        if clip is None:
            rig.data.pose_position = "REST"
            continue
        rig.data.pose_position = "POSE"
        rig.animation_data_create()
        for t in rig.animation_data.nla_tracks:
            t.mute = True
        rig.animation_data.action = clip
        if hasattr(rig.animation_data, "action_slot") and clip.slots:
            rig.animation_data.action_slot = clip.slots[0]
        a, b = clip.frame_range
        f = a + (b - a) * at
        bpy.context.scene.frame_set(int(f), subframe=f - int(f))
    bpy.context.view_layer.update()


def points(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        out += [e.matrix_world @ v.co for v in m.vertices]
        e.to_mesh_clear()
    return out


def bounds(pts):
    lo = Vector(min(p[i] for p in pts) for i in range(3))
    hi = Vector(max(p[i] for p in pts) for i in range(3))
    return lo, hi


def studio(size):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 12
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 2
    s.cycles.transparent_max_bounces = 64         # or thick layers of hair cards turn black
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = size
    s.view_settings.view_transform = "Standard"
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    bg = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.2
    sun.data.angle = 0.2
    s.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    s.collection.objects.link(cam)
    s.camera = cam
    return cam, sun


def shoot(cam, sun, pts, turn, path, facing, up=0):
    """Side-on camera with no perspective, so sizes can be compared with a drawing."""
    lo, hi = bounds(pts)
    mid = (lo + hi) / 2
    # At 90 degrees the model's own left side shows, so it faces the left of the picture.
    a = math.radians(turn + facing)
    t = math.radians(up)
    away = Vector((math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t), math.sin(t)))
    right = Vector((math.cos(a), math.sin(a), 0))
    over = away.cross(right)
    wide = max(abs((p - mid).dot(right)) for p in pts) * 2
    span = max(wide, max(abs((p - mid).dot(over)) for p in pts) * 2)
    cam.data.ortho_scale = span * 1.08
    cam.data.clip_end = span * 20
    cam.matrix_world = Matrix.Translation(mid + away * span * 5) @ away.to_track_quat("Z", "Y").to_matrix().to_4x4()
    sun.matrix_world = (away + right * -0.8 + Vector((0, 0, 1.3))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def gray(on):
    m = bpy.data.materials.get("review gray")
    if on and not m:
        m = bpy.data.materials.new("review gray")
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.32, 0.32, 0.32, 1)
        b.inputs["Roughness"].default_value = 0.8
    bpy.context.view_layer.material_override = m if on else None


def flat():
    """Show the paint evenly lit: shiny settings from an export hide what was painted."""
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                for name, v in (("Metallic", 0.0), ("Roughness", 1.0)):
                    for link in list(n.inputs[name].links):
                        m.node_tree.links.remove(link)
                    n.inputs[name].default_value = v


def paint(meshes, path):
    m = bpy.data.materials.new("paint")
    m.use_nodes = True
    n = m.node_tree.nodes
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    pic = n.new("ShaderNodeTexImage")
    pic.image = bpy.data.images.load(os.path.abspath(path))
    m.node_tree.links.new(pic.outputs["Color"], b.inputs["Base Color"])
    for o in meshes:
        o.data.materials.clear()
        o.data.materials.append(m)


# Matching the approved picture

def drawn(path):
    """The creature in a drawing on plain paper, as a mask: whatever paper can't be reached from the edge."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.open(path).convert("RGBA")
    im.thumbnail((768, 768))
    alpha = np.asarray(im.getchannel("A"))
    if (alpha < 20).mean() > 0.05:
        mask = Image.fromarray(((alpha > 128) * 255).astype("uint8"))
    else:
        rgb = np.asarray(im.convert("RGB")).astype(int)
        rim = np.concatenate([rgb[:6].reshape(-1, 3), rgb[-6:].reshape(-1, 3),
                              rgb[:, :6].reshape(-1, 3), rgb[:, -6:].reshape(-1, 3)])
        ink = np.abs(rgb - np.median(rim, axis=0)).max(axis=2) > 28
        page = Image.new("L", (im.width + 2, im.height + 2), 0)
        page.paste(Image.fromarray((ink * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3)), (1, 1))
        ImageDraw.floodfill(page, (0, 0), 128)
        inside = (np.asarray(page)[1:-1, 1:-1] != 128)
        # Give back the edge that closing the line added, and drop whiskers and specks.
        mask = Image.fromarray((inside * 255).astype("uint8")).filter(ImageFilter.MinFilter(3))
        mask = mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    share = (np.asarray(mask) > 127).mean()
    if not 0.03 < share < 0.95:
        sys.exit("can't tell the creature from the paper in %s: cut it out and save it as a "
                 "transparent PNG" % path)
    return im, mask


def square(mask, n):
    """Trim a mask and fit it in a square by its taller or wider side, so size on the page doesn't count."""
    from PIL import Image
    m = mask.crop(mask.getbbox())
    k = n / max(m.size)
    m = m.resize((max(1, round(m.width * k)), max(1, round(m.height * k))), Image.BILINEAR)
    out = Image.new("L", (n, n), 0)
    out.paste(m, ((n - m.width) // 2, (n - m.height) // 2))
    return out


def agree(a, b):
    import numpy as np
    a, b = np.asarray(a) > 127, np.asarray(b) > 127
    return float((a & b).sum() / (a | b).sum())


def best_angle(meshes, mask, facing):
    """Draw the outline from every side with Pillow, which is far quicker than rendering."""
    import numpy as np
    from PIL import Image, ImageDraw
    dg = bpy.context.evaluated_depsgraph_get()
    co, tri, n = [], [], 0
    for o in meshes:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        m.calc_loop_triangles()
        co += [tuple(e.matrix_world @ v.co) for v in m.vertices]
        tri += [[i + n for i in t.vertices] for t in m.loop_triangles]
        n = len(co)
        e.to_mesh_clear()
    if len(tri) > 60000:
        tri = tri[::len(tri) // 60000 + 1]
    co, tri = np.array(co), np.array(tri)
    goal = square(mask, 160)

    def score(turn, up):
        a, t = math.radians(turn + facing), math.radians(up)
        x = co @ np.array([math.cos(a), math.sin(a), 0])
        y = co @ np.array([-math.sin(a) * math.sin(t), math.cos(a) * math.sin(t), math.cos(t)])
        k = 150 / max(np.ptp(x), np.ptp(y))
        p = np.stack([(x - x.min()) * k + 4, (y.max() - y) * k + 4], 1)
        im = Image.new("L", (160, 160), 0)
        d = ImageDraw.Draw(im)
        for f in p[tri].reshape(-1, 6).tolist():
            d.polygon(f, fill=255, outline=255)
        return agree(square(im, 160), goal)

    found = max((score(t, u), t, u) for t in range(0, 360, 15) for u in (0, 15))
    found = max((score(t, u), t % 360, u) for t in range(found[1] - 10, found[1] + 11, 5)
                for u in range(max(0, found[2] - 10), found[2] + 11, 5))
    return found


def matched(picture, mask, view, path):
    """Drawing, model, and both outlines: red is only in the drawing, blue only in the model."""
    from PIL import Image, ImageChops
    n = 480
    a, b = square(mask, n), square(view.getchannel("A"), n)
    page = Image.new("RGB", (n * 3 + 40, n + 20), (236, 232, 222))
    box = mask.getbbox()
    p = picture.crop(box)
    p.thumbnail((n, n))
    page.paste(p, (10 + (n - p.width) // 2, 10 + (n - p.height) // 2), p)
    v = view.crop(view.getchannel("A").getbbox())
    k = n / max(v.size)
    v = v.resize((round(v.width * k), round(v.height * k)), Image.LANCZOS)
    page.paste(v, (20 + n + (n - v.width) // 2, 10 + (n - v.height) // 2), v)
    red = Image.composite(Image.new("RGB", (n, n), (214, 72, 52)), Image.new("RGB", (n, n), (255, 255, 255)), a)
    blue = Image.composite(Image.new("RGB", (n, n), (48, 96, 200)), Image.new("RGB", (n, n), (255, 255, 255)), b)
    page.paste(ImageChops.multiply(red, blue), (30 + 2 * n, 10))
    page.save(path)


def measure(meshes, pts, facing):
    import bmesh
    tris = verts = open_edges = loose = 0
    pieces = 0
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        tris += sum(len(f.verts) - 2 for f in bm.faces)
        verts += len(bm.verts)
        # Files split points along paint seams; join them again before looking for holes.
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(o.dimensions) * 1e-5 / max(o.scale))
        open_edges += sum(1 for e in bm.edges if e.is_boundary)
        loose += sum(1 for v in bm.verts if not v.link_faces)
        seen = set()
        for v in bm.verts:
            if v in seen or not v.link_faces:
                continue
            pieces += 1
            stack = [v]
            seen.add(v)
            while stack:
                for e in stack.pop().link_edges:
                    for w in e.verts:
                        if w not in seen:
                            seen.add(w)
                            stack.append(w)
        bm.free()
    lo, hi = bounds(pts)
    d = hi - lo
    across, along = (d.x, d.y) if facing % 180 == 0 else (d.y, d.x)
    pics = [{"name": i.name, "size": list(i.size)} for i in bpy.data.images if i.size[0]]
    return {"triangles": tris, "points": verts, "pieces": pieces, "open edges": open_edges,
            "loose points": loose, "length": round(along, 4), "width": round(across, 4),
            "height": round(d.z, 4), "width / length": round(across / along, 3) if along else None,
            "pictures": pics,
            "clips": {a.name: round((a.frame_range[1] - a.frame_range[0]) / bpy.context.scene.render.fps, 2)
                      for a in bpy.data.actions}}


def sheet(rows, path, size, labels):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=16)
    n = max(len(r) for _, r in rows)
    left = 110
    page = Image.new("RGB", (left + n * size, 28 + len(rows) * size), (236, 232, 222))
    draw = ImageDraw.Draw(page)
    for i, t in enumerate(labels):
        draw.text((left + i * size + 8, 6), t, fill=(40, 40, 40), font=font)
    for j, (name, row) in enumerate(rows):
        draw.text((8, 28 + j * size + 8), name, fill=(40, 40, 40), font=font)
        for i, im in enumerate(row):
            im = im.copy()
            im.thumbnail((size, size), Image.LANCZOS)
            page.paste(im, (left + i * size + (size - im.width) // 2, 28 + j * size + (size - im.height) // 2), im)
    page.save(path)


def main():
    o = options()
    os.makedirs(o.out, exist_ok=True)
    out = os.path.abspath(o.out)
    meshes = load(os.path.abspath(o.model))
    facing = FACING[o.front]
    clip = None
    if o.clip:
        clip = bpy.data.actions.get(o.clip) or sys.exit(
            "no clip called %s; there are: %s" % (o.clip, ", ".join(a.name for a in bpy.data.actions)))
    pose(clip, o.at)
    pts = points(meshes)
    report = measure(meshes, pts, facing)
    report["model"] = os.path.basename(o.model)
    if o.paint:
        paint(meshes, o.paint)

    cam, sun = studio(o.size)
    flat()
    if o.match:
        from PIL import Image
        picture, mask = drawn(o.match)
        _, turn, up = best_angle(meshes, mask, facing)
        p = os.path.join(out, "match-view.png")
        shoot(cam, sun, pts, turn, p, facing, up)
        view = Image.open(p).convert("RGBA")
        report["match"] = {"outlines agree": round(agree(square(mask, 480), square(view.getchannel("A"), 480)), 3),
                           "seen from": turn, "from above": up}
        matched(picture, mask, view, os.path.join(out, "match.png"))
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    for side, turn in SIDES.items():
        gray(False)
        shoot(cam, sun, pts, turn, os.path.join(out, side + ".png"), facing)
        gray(True)
        shoot(cam, sun, pts, turn, os.path.join(out, side + "-gray.png"), facing)
    gray(False)

    try:
        from PIL import Image
    except ImportError:
        print("Pillow isn't installed, so there is no sheet.png; the single pictures are in", out)
        return
    color = [Image.open(os.path.join(out, s + ".png")).convert("RGBA") for s in SIDES]
    grays = [Image.open(os.path.join(out, s + "-gray.png")).convert("RGBA") for s in SIDES]
    black, small = [], []
    for im in color:
        b = Image.new("RGBA", im.size, (20, 20, 20, 255))
        b.putalpha(im.getchannel("A"))
        black.append(b)
        box = im.getchannel("A").getbbox()
        c = im.crop(box)
        k = o.game / c.height
        c = c.resize((max(1, round(c.width * k)), o.game), Image.LANCZOS)
        t = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
        t.paste(c, ((320 - c.width) // 2, (320 - c.height) // 2))
        small.append(t)
    sheet([("color", color), ("gray", grays), ("outline", black), ("%d px" % o.game, small)],
          os.path.join(out, "sheet.png"), 320, list(SIDES))

    if o.all_clips and bpy.data.actions:
        rows, times = [], (0, 0.25, 0.5, 0.75, 1)
        bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 260
        for a in sorted(bpy.data.actions, key=lambda a: a.name):
            row = []
            for t in times:
                pose(a, t)
                p = os.path.join(out, "clip.png")
                shoot(cam, sun, points(meshes), SIDES["three-quarter"], p, facing)
                row.append(Image.open(p).convert("RGBA").copy())
            rows.append((a.name[:12], row))
        os.remove(p)
        sheet(rows, os.path.join(out, "clips.png"), 260, ["%d%%" % (t * 100) for t in times])


main()

"""Make a heavy model light enough for a game: clean it, cut its triangles, and repaint it from the original.

    blender -b --factory-startup --python lighten.py -- heavy.glb light.glb --triangles 14000
    python lighten.py heavy.glb light.glb --triangles 14000        (with the bpy package installed)

  --triangles N   how many to aim for
  --keep BOX      a part to spare, such as the face: x0,x1,y0,y1,z0,z1, each 0 to 1 across the
                  model's own size in Blender (y0 is the front of a model that faces -Y)
  --spare 0.5     how much of the budget the kept part gets (default 0.5)
  --paint 2048    size of the new color picture; 0 leaves the model unpainted
  --drop 0        remove loose pieces smaller than this share of the model's height, such as 0.02.
                  Eyes and teeth are often loose pieces too, so read the list it prints

For models without a skeleton: it makes new points, so weights and shape keys would be lost.
The original is only read. Uses the CPU.
"""
import argparse, json, os, sys

import bpy
import bmesh                          # after bpy, which provides it


def options():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("out")
    p.add_argument("--triangles", type=int, required=True)
    p.add_argument("--keep")
    p.add_argument("--spare", type=float, default=0.5)
    p.add_argument("--paint", type=int, default=2048)
    p.add_argument("--drop", type=float, default=0.0)
    return p.parse_args(argv)


def only(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    if any(o.type == "ARMATURE" for o in bpy.data.objects) or any(
            o.type == "MESH" and o.data.shape_keys for o in bpy.data.objects):
        sys.exit("this model has a skeleton or shape keys, which would be lost. Lighten it before rigging")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        sys.exit("no mesh in " + path)
    only(meshes[0])
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.make_single_user(object=True, obdata=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    only(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def pieces(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        seen.add(v)
        stack, part = [v], []
        while stack:
            a = stack.pop()
            part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
        out.append(part)
    return out


def clean(o, drop):
    """Join points that files split along paint seams, then take away what isn't part of the shape."""
    tall = o.dimensions.z
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(o.dimensions) * 1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=max(o.dimensions) * 1e-7)
    gone = []
    for part in pieces(bm):
        size = max(max(v.co[i] for v in part) - min(v.co[i] for v in part) for i in range(3))
        if not any(v.link_faces for v in part) or size < drop * tall:
            gone.append({"size": round(size / tall, 3), "at": [
                round(sum(v.co[i] for v in part) / len(part), 3) for i in range(3)]})
            bmesh.ops.delete(bm, geom=part, context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return gone


def inside(o, box):
    lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]
    size = [max(v.co[i] for v in o.data.vertices) - lo[i] for i in range(3)]
    ok = lambda c: all(box[2 * i] <= (c[i] - lo[i]) / (size[i] or 1) <= box[2 * i + 1] for i in range(3))
    return {v.index for v in o.data.vertices if ok(v.co)}


def cut(o, want, spared=None):
    """Remove triangles down to about `want`, leaving the spared points alone."""
    have = len(o.data.polygons)
    if want >= have:
        return
    m = o.modifiers.new("cut", "DECIMATE")
    if spared is not None:
        g = o.vertex_groups.new(name="cut")
        g.add([v.index for v in o.data.vertices if v.index not in spared], 1, "REPLACE")
        m.vertex_group = "cut"
    m.ratio = want / have
    m.use_collapse_triangulate = True
    only(o)
    bpy.ops.object.modifier_apply(modifier="cut")
    o.vertex_groups.clear()


def reduce(o, want, keep, spare):
    if not keep:
        return cut(o, want)
    box = [float(x) for x in keep.split(",")]
    if len(box) != 6:
        sys.exit("--keep needs six numbers")
    part = lambda: inside(o, box)
    count = lambda s: sum(1 for f in o.data.polygons if all(v in s for v in f.vertices))
    s = part()
    if not s:
        sys.exit("nothing is inside --keep")
    # First thin everything until the kept part fits its share, then thin only the rest.
    k = count(s)
    if k > want * spare:
        cut(o, int(len(o.data.polygons) * want * spare / k))
    cut(o, want, part())


def repaint(high, low, size):
    """New paint layout, then copy the color across from the original."""
    while low.data.uv_layers:
        low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name="UVMap")
    only(low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=4 / size, margin_method="FRACTION")
    bpy.ops.object.mode_set(mode="OBJECT")
    pic = bpy.data.images.new("paint", size, size)
    m = bpy.data.materials.new("paint")
    m.use_nodes = True
    n = m.node_tree.nodes
    t = n.new("ShaderNodeTexImage")
    t.image = pic
    n.active = t
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1
    low.data.materials.clear()
    low.data.materials.append(m)
    for f in low.data.polygons:
        f.material_index = 0
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 1
    k = s.render.bake
    k.use_selected_to_active = True
    k.use_pass_direct = k.use_pass_indirect = False
    k.use_pass_color = True
    # Metal has no plain color to copy, so treat everything as matte while copying.
    for mat in high.data.materials:
        for x in (mat.node_tree.nodes if mat and mat.node_tree else []):
            if x.type == "BSDF_PRINCIPLED":
                for link in list(x.inputs["Metallic"].links):
                    mat.node_tree.links.remove(link)
                x.inputs["Metallic"].default_value = 0
    k.cage_extrusion = max(high.dimensions) * 0.01
    k.max_ray_distance = max(high.dimensions) * 0.03
    k.margin = 8
    high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type="DIFFUSE")
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    pic.pack()


def main():
    a = options()
    high = load(os.path.abspath(a.model))
    before = sum(len(f.vertices) - 2 for f in high.data.polygons)
    low = high.copy()
    low.data = high.data.copy()
    low.name = low.data.name = os.path.splitext(os.path.basename(a.out))[0]
    bpy.context.scene.collection.objects.link(low)
    gone = clean(low, a.drop)
    reduce(low, a.triangles, a.keep, a.spare)
    for f in low.data.polygons:
        f.use_smooth = True
    if a.paint:
        repaint(high, low, a.paint)
    only(low)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a.out), use_selection=True, export_image_format="JPEG")
    print(json.dumps({"triangles before": before, "triangles after": len(low.data.polygons),
                      "loose pieces removed": gone, "bytes": os.path.getsize(a.out)}))


main()

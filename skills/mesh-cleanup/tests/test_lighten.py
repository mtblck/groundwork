"""Lighten a two-color ball with a speck beside it, and check the count, the colors and the speck.

    python test_lighten.py        (needs bpy)
"""
import json, os, subprocess, sys, tempfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
LIGHTEN = os.path.join(HERE, "..", "scripts", "lighten.py")


def run(*args):
    return subprocess.run([sys.executable, LIGHTEN, *args], capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as d:
        heavy, light = os.path.join(d, "heavy.glb"), os.path.join(d, "light.glb")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=1)
        ball = bpy.context.object
        for name, color in (("red", (0.8, 0.02, 0.02, 1)), ("blue", (0.02, 0.02, 0.8, 1))):
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = color
            ball.data.materials.append(m)
        for f in ball.data.polygons:
            f.material_index = int(f.center.z < 0)
        bpy.ops.mesh.primitive_cube_add(size=0.02, location=(2, 0, 0))
        bpy.ops.export_scene.gltf(filepath=heavy)

        r = run(heavy, light, "--triangles", "2000", "--paint", "256", "--drop", "0.05", "--keep", "0,1,0,1,.7,1")
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        said = json.loads(r.stdout[r.stdout.index('{"triangles'):].splitlines()[0])
        assert abs(said["triangles after"] - 2000) < 40 and len(said["loose pieces removed"]) == 1, said

        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=light)
        o = next(o for o in bpy.data.objects if o.type == "MESH")
        top = sum(1 for f in o.data.polygons if f.center.z > 0.4)
        assert top > 0.4 * len(o.data.polygons), "the kept part was not spared: %d" % top
        pic = next(i for i in bpy.data.images if i.size[0] == 256)
        px, uv = pic.pixels[:], o.data.uv_layers[0].data
        for f in o.data.polygons:
            if abs(f.center.z) < 0.15:
                continue
            u = sum(uv[l].uv.x for l in f.loop_indices) / 3
            v = sum(uv[l].uv.y for l in f.loop_indices) / 3
            i = (min(255, int(v * 256)) * 256 + min(255, int(u * 256))) * 4
            assert (px[i] > px[i + 2]) == (f.center.z > 0), ("wrong color at", tuple(f.center), px[i:i + 3])
    print("ok", said)


main()

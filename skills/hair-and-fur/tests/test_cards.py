"""Grow hair on the front half of a ball and check that it grows there, lies outside and hangs down.

    python test_cards.py        (needs bpy and Pillow)
"""
import json, os, subprocess, sys, tempfile

import bpy

CARDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "cards.py")


def main():
    with tempfile.TemporaryDirectory() as d:
        body, out = os.path.join(d, "ball.glb"), os.path.join(d, "hairy.glb")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
        bpy.ops.export_scene.gltf(filepath=body)
        r = subprocess.run([sys.executable, CARDS, body, out, "--where", "0,1,0,.5,.3,.8", "--flow", "0,0,-1",
                            "--count", "80", "--steps", "3"], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        said = json.loads(r.stdout[r.stdout.index('{"cards"'):].splitlines()[0])
        assert said["cards"] == 80 and said["hair triangles"] == 80 * 3 * 2, said

        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=out)
        hair = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Hair"))
        tip = hair.data.uv_layers[1].data
        roots, tips = [], []
        for l in hair.data.loops:
            p = hair.matrix_world @ hair.data.vertices[l.vertex_index].co
            t = tip[l.index].uv.x
            (roots if t < 0.01 else tips if t > 0.99 else []).append(p)
            assert t < 0.01 or p.length > 0.99, "hair inside the ball at %s" % (tuple(p),)
        mean = lambda ps, i: sum(p[i] for p in ps) / len(ps)
        assert max(p.y for p in roots) < 0.15, "hair grew behind the line"
        assert mean(tips, 2) < mean(roots, 2) - 0.1, "hair does not hang down"
        facing = [f for f in hair.data.polygons if (hair.matrix_world.to_3x3() @ f.normal).dot(
            hair.matrix_world @ f.center) > 0]
        assert len(facing) > 0.9 * len(hair.data.polygons), "cards face into the body, and will render black"
        assert bpy.data.materials["Hair"] and any(i.size[0] for i in bpy.data.images)
    print("ok", said)


main()

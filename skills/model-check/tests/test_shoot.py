"""Make a lopsided toy animal, photograph it from a known angle, and see if shoot.py finds that angle.

    python test_shoot.py        (needs bpy, Pillow and numpy)
"""
import json, math, os, subprocess, sys, tempfile

import bpy

SHOOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "shoot.py")


def toy(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    box = bpy.ops.mesh.primitive_cube_add
    box(size=1, location=(0, 0, 1), scale=(0.5, 1.6, 0.5))            # body
    box(size=1, location=(0, -1.0, 1.5), scale=(0.4, 0.5, 0.4))       # head, toward -Y
    box(size=1, location=(0.3, 1.0, 1.7), scale=(0.12, 0.12, 1.2))    # tail, to its left
    for x in (-0.18, 0.18):
        for y in (-0.6, 0.6):
            box(size=1, location=(x, y, 0.4), scale=(0.14, 0.14, 0.8))
    bpy.ops.export_scene.gltf(filepath=path)


def run(*args):
    r = subprocess.run([sys.executable, SHOOT, *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


def main():
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        glb = os.path.join(d, "toy.glb")
        toy(glb)
        a = os.path.join(d, "a")
        run(glb, a, "--size", "256")
        r = json.load(open(os.path.join(a, "report.json")))
        assert r["triangles"] == 84 and r["pieces"] == 7 and r["open edges"] == 0, r
        assert math.isclose(r["height"], 2.3, abs_tol=0.01), r
        assert os.path.exists(os.path.join(a, "sheet.png"))

        # The three-quarter photo on plain paper stands in for the approved drawing.
        shot = Image.open(os.path.join(a, "three-quarter-gray.png"))
        page = Image.new("RGB", (400, 400), (240, 232, 214))
        page.paste(shot, (60, 80), shot)
        drawing = os.path.join(d, "drawing.png")
        page.save(drawing)
        b = os.path.join(d, "b")
        run(glb, b, "--size", "256", "--match", drawing)
        m = json.load(open(os.path.join(b, "report.json")))["match"]
        assert abs(m["seen from"] - 40) <= 5 and m["from above"] <= 5, m
        assert m["outlines agree"] > 0.93, m
        assert os.path.exists(os.path.join(b, "match.png"))
    print("ok", m)


main()

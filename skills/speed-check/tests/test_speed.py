"""Run speed.gd on the little game in game/ and check what it counts, times and photographs.

    GODOT=/path/to/godot python test_speed.py        (needs Godot 4 and Pillow; without Godot it only says so)

With no screen, put xvfb-run -a in front. Heavy casts a shadow, NoShadow doesn't, OnlyShadow is
unseen, Lamp keeps its shadows from picture to picture, Behind is out of view, and OnCamera hangs on the game's camera.
"""
import json, os, shutil, subprocess, sys, tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SPEED = os.path.abspath(os.path.join(HERE, "..", "scripts", "speed.gd"))
GODOT = os.environ.get("GODOT") or shutil.which("godot")
FRONT = {"name": "front", "from": [0, 1, 6], "at": [0, 0, 0], "fov": 60}
LAMP = {"name": "lamp", "from": [1, 6, 100], "at": [1, 0, 91]}
BARE = {"name": "bare", "from": [0, 1, 6], "at": [0, 0, 0]}


def main():
    if not GODOT:
        return print("SKIPPED: no Godot. Set GODOT to the program to run this test")
    with tempfile.TemporaryDirectory() as d:
        game = shutil.copytree(os.path.join(HERE, "game"), os.path.join(d, "game"), ignore=shutil.ignore_patterns(".godot"))
        with open(os.path.join(game, "setup.gd"), "w") as f:
            f.write("extends RefCounted\nfunc ready(s): print('SETUP ', s.name)\nfunc view(_s, v): print('VIEW ', v.name)\n")

        def run(name, plan, *args, code=0):
            views, out = os.path.join(d, name + ".json"), os.path.join(d, name)
            with open(views, "w") as f:
                json.dump(plan, f)
            r = subprocess.run([GODOT, "--path", game, "--resolution", "320x240", "--script", SPEED, "--",
                                "--views=" + views, "--out=" + out, *args], capture_output=True, text=True, timeout=120)
            said = r.stdout + r.stderr
            assert r.returncode == code and "SCRIPT ERROR" not in said, (r.returncode, said)
            if code:
                return said
            with open(os.path.join(out, "result.json")) as f:
                return said, json.load(f), Image.open(os.path.join(out, "front.png"))

        said, timed, picture = run("timed", {"setup": "res://setup.gd", "views": [FRONT]})
        front = timed["views"]["front"]
        assert "SETUP Main" in said and "VIEW front" in said, said
        assert len(front["draw_ms"]) == 6 and 0 < front["play_ms"] <= front["play_slow_ms"] <= front["play_worst_ms"], front
        assert picture.size == (320, 240) and timed["size"] == [320, 240]
        # the picture is taken from the asked spot, though the game puts its camera elsewhere every frame
        assert picture.convert("L").getextrema()[1] > 150, "the balls are not in the picture"

        assert front["draw_ms"][0] < 25 and front["play_ms"] < 32, "the game's own cap of 30 a second got through"

        # a view that asks for no fov gets the game's, whatever came before it
        near = dict(BARE, name="near", fov=8)
        _, zoom, _ = run("zoom", {"views": [BARE, near, dict(BARE, name="front")]}, "--no-times")
        counts = [zoom["views"][k]["triangles"] for k in ("bare", "near", "front")]
        assert counts[0] == counts[2] != counts[1], counts

        _, costs, _ = run("costs", {"views": [FRONT, LAMP]}, "--costs", "--no-times")
        lamp = {(r["part"], r["what"]): r["triangles"] for r in costs["views"]["lamp"]["without"]}
        assert lamp["ByLamp", "all of it"] > 0 and min(lamp.values()) >= 0, lamp
        view = costs["views"]["front"]
        assert (view["triangles"], view["draw_calls"]) == (front["triangles"], front["draw_calls"]), (view, front)
        rows = {(r["part"], r["what"]): r["triangles"] for r in view["without"]}
        heavy, shadow = rows["Yard/Heavy", "all of it"], rows["Yard/Heavy", "its shadow"]
        assert heavy > shadow > 0, rows
        assert ("Yard/NoShadow", "all of it") in rows and ("Yard/NoShadow", "its shadow") not in rows, rows
        assert rows["Yard/OnlyShadow", "all of it"] == rows["Yard/OnlyShadow", "its shadow"] > 0, rows
        assert ("Yard/Behind", "all of it") not in rows, rows
        assert ("Eye", "all of it") in rows, "what hangs on the camera was left behind"
        assert rows["Pebble*", "all of it"] > 0, rows

        _, one, _ = run("one", {"views": [FRONT]}, "--costs=Pebble*", "--no-times")
        assert {r["part"] for r in one["views"]["front"]["without"]} == {"(whole picture)", "Pebble1", "Pebble2"}, one

        said, slow, _ = run("slow", {"views": [FRONT]}, "--costs=Yard")
        timed_rows = [r for r in slow["views"]["front"]["without"] if "saves_ms" in r]
        assert {r["what"] for r in timed_rows} >= {"every shadow", "half the width and height", "all of it"}, timed_rows
        assert all(r["give_or_take_ms"] >= 0 for r in timed_rows) and "Heavy" in said, said

        assert "no node Nope" in run("nope", {"views": [FRONT]}, "--costs=Nope", code=1)
        # a game that quits by itself must not pass for a finished run, nor leave an older result standing
        with open(os.path.join(game, "setup.gd"), "w") as f:
            f.write("extends RefCounted\nfunc view(s, _v): s.get_tree().quit()\n")
        assert "ended before" in run("timed", {"setup": "res://setup.gd", "views": [FRONT]}, "--no-times", code=1)
        assert not os.path.exists(os.path.join(d, "timed", "result.json"))
        # a new camera after a gap is taken over; none at all is an error
        for name, again in (("gap", True), ("gone", False)):
            with open(os.path.join(game, "setup.gd"), "w") as f:
                f.write("extends RefCounted\nfunc view(s, _v):\n\ts.set_process(false)\n\ts.get_node('Eye').free()\n"
                        + ("\tawait s.get_tree().create_timer(0.3).timeout\n\tvar c = Camera3D.new()\n\ts.add_child(c)\n" if again else ""))
            got = run(name, {"setup": "res://setup.gd", "views": [FRONT]}, "--no-times", code=0 if again else 1)
            assert got[1]["views"]["front"]["triangles"] > 50000 if again else "camera went away" in got, got

        assert "unknown word" in run("typo", {"view": [FRONT]}, code=1)
        assert "number of degrees" in run("fov", {"views": [dict(FRONT, fov="60")]}, code=1)
        assert "has to be a path" in run("scene", {"scene": 5, "views": [FRONT]}, code=1)
        assert "three numbers" in run("short", {"views": [{"name": "a", "from": [1, 2], "at": [0, 0, 0]}]}, code=1)
    print("ok")


main()

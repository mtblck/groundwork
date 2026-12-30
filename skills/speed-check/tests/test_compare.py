"""Check compare.py's verdicts on made-up timings.

    python test_compare.py        (needs Pillow for the picture part)
"""
import copy, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
COMPARE = os.path.join(HERE, "..", "scripts", "compare.py")
RUN = {"kind": "speed", "godot": "4.8", "renderer": "r", "graphics": "g", "size": [8, 8], "debug_build": True, "in_front": True,
       "views": {"gate": {"draw_ms": [5.0, 5.1, 4.9], "triangles": 100, "draw_calls": 5,
                          "play_ms": 8.0, "play_slow_ms": 12.0, "play_worst_ms": 20.0}}}


def main():
    with tempfile.TemporaryDirectory() as d:
        def run(name, top=None, **view):
            r = copy.deepcopy(RUN)
            r.update(top or {})
            r["views"]["gate"].update(view)
            os.makedirs(os.path.join(d, name))
            with open(os.path.join(d, name, "result.json"), "w") as f:
                json.dump(r, f)
            return os.path.join(d, name)

        def said(code, *args):
            r = subprocess.run([sys.executable, COMPARE, *args], capture_output=True, text=True)
            assert r.returncode == code, (args, r.returncode, r.stdout, r.stderr)
            return r.stdout + r.stderr

        a1, a2 = run("a1"), run("a2", draw_ms=[5.4, 5.5, 5.3])
        close = run("close", draw_ms=[5.5, 5.5, 5.5])
        slow1, slow2 = run("slow1", draw_ms=[7.0, 7.1, 6.9], triangles=300), run("slow2", draw_ms=[7.2, 7.2, 7.2], triangles=300)

        # rounds alone call 5.0 -> 5.5 slower; a second run of the old version shows it is noise
        out = said(0, "--before", a1, "--after", close)
        assert "SLOWER" in out and "Only one run" in out, out
        assert "within the noise" in said(0, "--before", a1, a2, "--after", close, close)
        out = said(0, "--before", a1, a2, "--after", slow1, slow2)
        assert "SLOWER" in out and "100 -> 300" in out and "Only one run" not in out, out
        assert "faster" in said(0, "--before", slow1, slow2, "--after", a1, a2)

        assert "stays under" in said(0, "--after", a1, "--limit", "16.7")
        assert "ordinary frames" in said(1, "--after", run("near", play_ms=15.5, play_slow_ms=16.0), "--limit", "16.7")
        assert "slowest 1%" in said(1, "--after", a1, run("hitch", play_slow_ms=30.0), "--limit", "16.7")
        assert "NOT CHECKED" in said(1, "--after", run("behind", {"in_front": False}), "--limit", "16.7")

        untimed = run("untimed")
        with open(os.path.join(untimed, "result.json"), "w") as f:
            json.dump({**{k: v for k, v in RUN.items() if k != "in_front"}, "views": {"gate": {"triangles": 90, "draw_calls": 5}}}, f)
        assert "not timed" in said(0, "--before", a1, "--after", untimed)
        assert "NOT CHECKED" in said(1, "--after", untimed, "--limit", "16.7")

        assert "size" in said(1, "--before", a1, "--after", run("big", {"size": [16, 16]}))
        assert "--costs" in said(1, "--after", run("costs", {"kind": "costs"}), "--limit", "16.7")

        from PIL import Image
        for folder, color in ((a1, "red"), (slow1, "blue")):
            Image.new("RGB", (8, 8), color).save(os.path.join(folder, "gate.png"))
        out = said(0, "--before", a1, "--after", slow1, "--sheets", os.path.join(d, "sheets"))
        assert "100.0%" in out and Image.open(os.path.join(d, "sheets", "gate.png")).size == (26, 8), out
    print("ok")


main()

"""Say whether a game got slower, from the folders speed.gd writes.

    python compare.py --before old1 old2 --after new1 new2 [--limit 16.7] [--sheets out_dir]
    python compare.py --after now --limit 16.7            one version against the frame limit

Give three runs of each version, taken in turns (old, new, old, new, old, new): how far runs of the
same version lie apart is the noise, and a change smaller than that is not reported as one.

  --limit MS     the time one frame may take: 16.7 for 60 a second. Ordinary frames have to stay a
                 tenth under it and the slowest 1% under it. Exits with 1 if a view doesn't, or
                 if it couldn't be checked
  --sheets DIR   before and after pictures side by side (needs Pillow)
"""
import argparse, json, os, sys
from statistics import median

ROOM = 0.9
SAME = ("godot", "renderer", "graphics", "processor", "system", "size", "debug_build", "scene")
PLACE = ("from", "at", "fov")
# A few runs show less than the full spread. Without this, two runs a side called a change that wasn't
# there in 21% of simulated views; with it, about 5%, and three runs a side under 2%.
FEW = {2: 2.5, 3: 1.5}


def load(folder):
    path = os.path.join(folder, "result.json")
    try:
        with open(path, encoding="utf-8") as f:
            said = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit("can't read %s: %s" % (path, e))
    if not isinstance(said, dict) or said.get("kind") != "speed" or not said.get("views"):
        sys.exit("%s is not a timing run (was it made with --costs?)" % path)
    said["folder"] = folder
    return said


def drawing(runs, view):
    """Drawing times to judge by: one per run, or the rounds inside a lone run."""
    each = [r["views"][view].get("draw_ms") or [] for r in runs]
    if not all(each):
        return []
    return [median(e) for e in each] if len(each) > 1 else each[0]


def verdict(old, new):
    change = median(new) - median(old)
    noise = max(max(old) - min(old), max(new) - min(new)) * FEW.get(min(len(old), len(new)), 1)
    word = "same, within the noise" if abs(change) <= noise else "SLOWER" if change > 0 else "faster"
    return change, noise, word


def table(before, after, views):
    print("%-24s %20s %20s  %s" % ("", "triangles", "draw calls", "drawing"))
    for v in views:
        old, new = before[0]["views"][v], after[0]["views"][v]
        counts = ["%d -> %d" % (old[k], new[k]) for k in ("triangles", "draw_calls")]
        a, b = drawing(before, v), drawing(after, v)
        said = "not timed"
        if a and b:
            change, noise, word = verdict(a, b)
            said = "%.2f -> %.2f ms, %+.2f, noise %.2f: %s" % (median(a), median(b), change, noise, word)
        print("%-24s %20s %20s  %s" % (v, *counts, said))


def within(runs, limit):
    """Check the worst run of each view. Playing times only count from a window that was in front."""
    if any(r.get("software") for r in runs):
        print("NOT CHECKED: %s is no graphics chip, so its times mean nothing" % runs[0]["graphics"])
        return False
    good = True
    for v in runs[0]["views"]:
        rows = [r["views"][v] for r in runs]
        if not all("play_ms" in r for r in rows):
            print("%s: NOT CHECKED, no playing times" % v)
            good = False
            continue
        if not all(r.get("in_front") for r in runs):
            print("%s: NOT CHECKED, the game window was not in front the whole time" % v)
            good = False
            continue
        for key, what, most in (("play_ms", "ordinary frames", ROOM * limit), ("play_slow_ms", "the slowest 1%", limit)):
            worst = max(r[key] for r in rows)
            if worst > most:
                print("%s: OVER, %s take %.2f ms and may take %.2f" % (v, what, worst, most))
                good = False
        hitch = max(r["play_worst_ms"] for r in rows)
        if hitch > 2 * limit:
            print("%s: one frame took %.0f ms. If it comes back in every run, players see it as a hitch" % (v, hitch))
    if good:
        print("every view is within %.1f ms, on this machine: %s" % (limit, runs[0]["graphics"]))
    return good


def sheets(before, after, views, out):
    from PIL import Image, ImageChops

    os.makedirs(out, exist_ok=True)
    for v in views:
        try:
            a, b = (Image.open(os.path.join(r["folder"], v + ".png")).convert("RGB") for r in (before, after))
        except OSError as e:
            print("%s: no pictures to compare (%s)" % (v, e))
            continue
        page = Image.new("RGB", (a.width * 2 + 10, a.height), "white")
        page.paste(a, (0, 0))
        page.paste(b, (a.width + 10, 0))
        page.save(os.path.join(out, v + ".png"))
        red, green, blue = ImageChops.difference(a, b).split()
        most = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        moved = sum(most.histogram()[9:]) / (a.width * a.height)
        print("%s: %.1f%% of the picture differs" % (v, 100 * moved))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--before", nargs="+", default=[])
    p.add_argument("--after", nargs="+", required=True)
    p.add_argument("--limit", type=float)
    p.add_argument("--sheets")
    o = p.parse_args()
    if not o.before and o.limit is None:
        p.error("give --before, --limit or both")
    if o.sheets and not o.before:
        p.error("--sheets needs --before")

    before, after = [load(f) for f in o.before], [load(f) for f in o.after]
    first = after[0]
    for r in before + after:
        for k in SAME:
            if r.get(k) != first.get(k):
                sys.exit("can't compare: %s has %s %s, %s has %s" % (r["folder"], k, r.get(k), first["folder"], first.get(k)))
    for side in (before, after):
        for r in side:
            if set(r["views"]) != set(side[0]["views"]):
                sys.exit("can't compare: %s and %s have different views" % (r["folder"], side[0]["folder"]))

    for r in before + after:
        for v in set(r["views"]) & set(first["views"]):
            if any(r["views"][v].get(k) != first["views"][v].get(k) for k in PLACE):
                sys.exit("can't compare: %s looks from another place in %s than in %s" % (v, r["folder"], first["folder"]))

    good = True
    if before:
        old, new = set(before[0]["views"]), set(first["views"])
        for v in sorted(old ^ new):
            print("%s: only in the %s runs" % (v, "before" if v in old else "after"))
        views = [v for v in first["views"] if v in old]
        if not views:
            sys.exit("the two sides have no view in common")
        table(before, after, views)
        if len(before) < 2 or len(after) < 2:
            print("Only one run on a side: two runs of the same game can differ more than this noise shows. Take three of each.")
    if o.limit is not None:
        good = within(after, o.limit)
        for v in sorted(old - new) if before else []:
            print("%s: NOT CHECKED, the after runs don't have it" % v)
            good = False
    if o.sheets:
        sheets(before[0], first, views, o.sheets)
    if not good:
        sys.exit(1)


if __name__ == "__main__":
    main()

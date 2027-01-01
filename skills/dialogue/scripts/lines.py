"""Measure how each character in a game talks, and list the lines worth a second look.

    python lines.py lines.tsv [--box 120] [--watch look,careful] [--quiz 24 [--seed 1] [--key]]

lines.tsv has one spoken line to a row: moment<TAB>speaker<TAB>line, with the moments in story order.
Needs only Python. It finds places to look and passes no judgment, so it ends with 0 unless the file can't be read.
"""
import argparse, itertools, random, re, sys

SHORT = 5          # words in a short sentence
ENOUGH = 5         # lines someone needs before they are compared
NEAR = (1.0, 12)   # two people are alike within this many words a sentence, and this many points of short sentences and contractions
CONTRACTION = re.compile(r"\b\w+(?:n['’]t|['’](?:ll|re|ve|d|m))\b|\b(?:it|that|there|he|she|what|who|where|when|how|here|let|one|nobody|everybody|somebody|no one|everyone|someone)['’]s\b", re.I)
NARRATION = re.compile(r"(?:^|[.!?…,:]\s+)[“\"]")      # a quotation that opens the line, or follows a description. Also finds someone quoting somebody


def read(path):
    rows = []
    try:
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"{path} can't be read as text: {e}")
    for n, row in enumerate(text.split("\n"), 1):
        if not row.strip():
            continue
        parts = row.split("\t")
        if len(parts) != 3 or not all(p.strip() for p in parts):
            sys.exit(f"{path}:{n}: a row is moment<TAB>speaker<TAB>line, and this isn't: {row[:80]}")
        rows.append(tuple(p.strip() for p in parts))
    if not rows:
        sys.exit(f"{path}: there are no lines in it")
    return rows


def sentences(line):
    line = re.sub(r"(?:\.{3}|…)\s+(?=[a-z]|I\b)", ", ", line)      # a pause in the middle isn't an end
    return [s for s in re.split(r"(?<=[.!?…])[”\"’']?\s+", line) if re.search(r"\w", s)]


def measure(lines):
    said = [s for l in lines for s in sentences(l)]
    lengths = [len(s.split()) for s in said] or [0]
    share = lambda some: round(100 * some / len(lengths))
    return {
        "lines": len(lines),
        "words": sum(lengths) / len(lengths),
        "short": share(sum(n <= SHORT for n in lengths)),
        "asks": share(sum("?" in s for s in said)),
        "contracts": share(sum(bool(CONTRACTION.search(s)) for s in said)),
        "longest": max(len(l) for l in lines),
    }


def alike(by):
    """Pairs of people who talk at the same length, as choppily, and as formally. Closest first."""
    out = []
    for a, b in itertools.combinations([w for w in by if by[w]["lines"] >= ENOUGH], 2):
        gaps = [abs(by[a][k] - by[b][k]) for k in ("words", "short", "contracts")]
        if gaps[0] <= NEAR[0] and max(gaps[1:]) <= NEAR[1]:
            out.append((gaps[0] / NEAR[0] + sum(gaps[1:]) / NEAR[1], a, b))
    return [(a, b) for _, a, b in sorted(out)]


def show(title, found, note=""):
    print(f"\n{title}: {len(found) or 'none'}" + (f" ({note})" if note and found else ""))
    for f in found:
        print("  " + f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--box", type=int, default=120, help="characters that fit in the box")
    ap.add_argument("--watch", default="", help="words to list, with commas between: the ones your theme is made of")
    ap.add_argument("--quiz", type=int, default=0, help="print this many lines without names")
    ap.add_argument("--key", action="store_true", help="with --quiz and the same --seed: who said them")
    ap.add_argument("--seed", type=int, default=1)
    o = ap.parse_args()
    rows = read(o.file)

    if o.quiz < 0:
        ap.error("--quiz needs a number above 0")
    if o.key and not o.quiz:
        ap.error("--key goes with --quiz")
    if o.quiz:
        picked = random.Random(o.seed).sample(rows, min(o.quiz, len(rows)))
        for n, (_, who, line) in enumerate(picked, 1):
            print(f"{n:3}. {who if o.key else line}")
        return

    spoken = {}
    for _, who, line in rows:
        spoken.setdefault(who, []).append(line)
    by = {who: measure(lines) for who, lines in sorted(spoken.items(), key=lambda w: -len(w[1]))}

    wide = max(map(len, by))
    print(f"{'':{wide}}  lines  words a sentence  short sentences  questions  contractions  longest line")
    for who, m in by.items():
        print(f"{who:{wide}}  {m['lines']:5}  {m['words']:16.1f}  {m['short']:14}%  {m['asks']:8}%  {m['contracts']:11}%  {m['longest']:12}")

    at = lambda r: f"{r[1]} ({r[0]}): {r[2]}"
    show("Pairs who sound alike", [f"{a} and {b}" for a, b in alike(by)], f"only people with {ENOUGH} lines or more")
    show(f"Lines over {o.box} characters", [f"{len(r[2])}  {at(r)}" for r in rows if len(r[2]) > o.box])
    show("Narration or quotation marks", [at(r) for r in rows if NARRATION.search(r[2])])
    first = {}                                           # who -> the first moment of each line of theirs
    for m, who, line in rows:
        first.setdefault(who, {}).setdefault(line, m)
    show("People with new words in only one moment", [f"{who}: {m.pop()}" for who, m in ((w, set(f.values())) for w, f in first.items()) if len(m) == 1], "do they notice what happens?")
    words = [w.strip() for w in o.watch.split(",") if w.strip()]
    if words:
        watch = re.compile(r"\b(?:" + "|".join(map(re.escape, words)) + r")\w*", re.I)
        show("Lines with words you're watching", [at(r) for r in rows if watch.search(r[2])])


if __name__ == "__main__":
    main()

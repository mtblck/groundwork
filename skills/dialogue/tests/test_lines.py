"""Measure a made-up village and check that each thing worth a look is found, and nothing else is.

    python test_lines.py
"""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = os.path.join(HERE, "..", "scripts", "lines.py")

TWIN = ["Good morning. It's wet out.", "Mind the step. It's loose.", "That's my cat. She bites.", "Shut the door. It's cold.", "Sit down. I'll get soup."]
LONG = "I have been keeping the accounts of this village for eleven years and I do not intend to stop because of a little rain"
ROWS = (
    [("day", "Ann", l) for l in TWIN]
    + [("night", "Ann", "Who's there?")]
    + [("day", "Bob", l) for l in TWIN]
    + [("night", "Bob", "Who's that?")]
    + [("day", "Cyril", LONG) for _ in range(5)]
    + [("night", "Cyril", LONG + ", or indeed because of a great deal of it")]
    + [("day", "Dot", "“Away.” She thinks about it."), ("night", "Dot", "He said “no” and left."), ("night", "Dot", "She looks up. “You again.”"), ("night", "Dot", "She shrugs. “Rats,” said Dot."), ("night", "Dot", "She lowers her voice: “Rats.”")]
    + [("day", "Eve", "Be careful what you write."), ("night", "Eve", "Be careful what you write.")]
)


def run(path, *args):
    return subprocess.run([sys.executable, LINES, path, *args], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def part(out, title):
    """The lines listed under a title."""
    after = out.split("\n" + title, 1)[1].split("\n\n")[0]
    return after.splitlines()[1:]


def main():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "lines.tsv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join("\t".join(r) for r in ROWS))
        r = run(path, "--watch", "careful,write")
        assert r.returncode == 0, r.stderr
        assert part(r.stdout, "Pairs who sound alike") == ["  Ann and Bob"], r.stdout
        over = part(r.stdout, "Lines over 120")
        assert len(over) == 1 and "Cyril (night)" in over[0], r.stdout
        told = part(r.stdout, "Narration")
        assert len(told) == 4 and "Away" in told[0] and "You again" in told[1], r.stdout
        assert part(r.stdout, "People with new words in only one") == ["  Eve: day"], r.stdout
        assert len(part(r.stdout, "Lines with words")) == 2, r.stdout

        quiz, key = run(path, "--quiz", "4").stdout.splitlines(), run(path, "--quiz", "4", "--key").stdout.splitlines()
        for q, k in zip(quiz, key, strict=True):
            line, who = q.split(". ", 1)[1], k.split(". ", 1)[1]
            assert who not in q and any(r[1:] == (who, line) for r in ROWS), (q, k)

        with open(path, "w", encoding="utf-8") as f:
            f.write("day\tAnn\n")
        bad = run(path)
        assert bad.returncode and ":1:" in bad.stderr, bad.stderr
        gone = run(path + ".gone")
        assert gone.returncode and "Traceback" not in gone.stderr, gone.stderr
    print("ok")


if __name__ == "__main__":
    main()

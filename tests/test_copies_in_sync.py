"""Files that exist twice (one for Python, one for the Android app) must stay identical.
CI checks this too; this test catches it before a push so nobody gets a failure email."""
import pathlib

R = pathlib.Path(__file__).resolve().parent.parent
PAIRS = [
    ("eval/corpus.jsonl", "app/app/src/test/resources/corpus.jsonl"),
    ("shomer/data/directory.json", "app/app/src/main/assets/directory.json"),
]


def test_copies_are_identical():
    for a, b in PAIRS:
        assert (R / a).read_bytes() == (R / b).read_bytes(), f"{a} and {b} differ: copy one over the other"

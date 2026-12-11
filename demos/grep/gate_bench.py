#!/usr/bin/env python3
"""Check two complete ordinary windows. Exit 0 = stable 8/8, 1 = measured failure, 2 = invalid evidence."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

CELLS = ("low", "high", "count", "insensitive", "recursive", "small", "list", "files")
ARMS = {"old", "candidate", "blood"}
BLOOD = "e1aa45f3da3e555dc3f527d966c91f3a3d182172fea065641beec6cd7240e8a7"
ORIGINAL = "4503d0ca6464bd90949b4411b20d9db8afd328104d3ac70a250ef7d5fed9fd39"
CONTRACT = Path(__file__).resolve().parent / "evidence" / "2026-12-11-cloud"


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


@dataclass
class Window:
    bins: dict
    config: tuple
    fixture: dict
    answers: dict
    rows: dict
    digest: str


def load_window(path):
    if path.is_dir():
        raw = path / "rows.csv"
        info = json.loads((path / "inputs.json").read_text())
        fixture = info["fixtures"]
    else:
        raw = path
        info = json.loads((path.parent / "runs.json").read_text())[path.stem]
        fixture = json.loads((path.parent / "fixtures.json").read_text())
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    require(info.get("raw_sha256", digest) == digest, f"{raw}: row digest mismatch")
    require(info["rounds"] == 15 and len(info["cells"]) == 8 and set(info["cells"]) == set(CELLS),
            f"{raw}: this gate requires 15 individual launches per arm in each of eight cells")
    require(fixture == json.loads((CONTRACT / "fixtures.json").read_text()),
            f"{raw}: corpus differs from the pinned four-input contract")
    bins = info["bins"]
    require(set(bins) == ARMS and bins["blood"] == BLOOD and bins["old"] == ORIGINAL and
            len(set(bins.values())) == 3 and
            all(len(x) == 64 and all(c in "0123456789abcdef" for c in x) for x in bins.values()),
            f"{raw}: three distinct binary identities including the exact original and Blood 0.1.7 are required")
    cpu = tuple(sorted(info["cpu"]))
    require(cpu and len(cpu) == len(set(cpu)), f"{raw}: invalid searcher CPU set")
    rows = {cell: {} for cell in CELLS}
    answers = {}
    orders = {}
    with raw.open(newline="") as f:
        for r in csv.DictReader(f):
            cell, arm = r["cell"], r["arm"]
            i, order, wall = int(r["round"]), int(r["order"]), int(r["wall_ns"])
            require(cell in rows and arm in ARMS and 1 <= i <= 15 and 1 <= order <= 3 and wall > 0,
                    f"{raw}: bad cell/arm/round/order/time")
            require(r["exit"] == "0", f"{raw}: non-successful exit in {cell}")
            grouped = rows[cell].setdefault(i, {})
            order_set = orders.setdefault((cell, i), set())
            require(arm not in grouped and order not in order_set, f"{raw}: duplicate arm/order")
            grouped[arm] = wall
            order_set.add(order)
            size, sha = int(r["expected_stdout_bytes"]), r["canonical_sha256"]
            require(size > 0 and len(sha) == 64 and all(c in "0123456789abcdef" for c in sha),
                    f"{raw}: missing output preflight in {cell}")
            require(answers.setdefault(cell, (size, sha)) == (size, sha),
                    f"{raw}: inconsistent output identity in {cell}")
    for cell in CELLS:
        require(len(rows[cell]) == 15 and all(set(r) == ARMS for r in rows[cell].values()),
                f"{raw}: incomplete {cell}")
    expected = {k: tuple(v) for k, v in json.loads((CONTRACT / "output-controls.json").read_text()).items()}
    require(answers == expected, f"{raw}: outputs differ from the fixed eight-cell control digests")
    return Window(bins, (cpu, info["drain_cpu"]), fixture, answers, rows, digest)


def score(cell, observations):
    v = list(observations)
    blood = median(Fraction(q["candidate"], q["blood"]) for q in v)
    old = median(Fraction(q["candidate"], q["old"]) for q in v)
    wins = sum(q["candidate"] < q["blood"] for q in v)
    good = blood <= Fraction(98, 100) and wins >= 13 and (cell == "low" or old <= Fraction(102, 100))
    return blood, old, wins, good


def verify(a, b):
    require(a.digest != b.digest, "the two windows have identical raw samples")
    require((a.bins, a.config, a.fixture, a.answers) == (b.bins, b.config, b.fixture, b.answers),
            "the binaries, inputs, affinity or output identities differ between windows")
    return {cell: (score(cell, a.rows[cell].values()), score(cell, b.rows[cell].values())) for cell in CELLS}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path, help="fresh driver output directory, or archived named CSV")
    p.add_argument("second", type=Path)
    a = p.parse_args()
    try:
        scores = verify(load_window(a.first), load_window(a.second))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"invalid evidence: {exc}", file=sys.stderr)
        return 2
    passed = []
    for cell, (x, y) in scores.items():
        if x[3] and y[3]:
            passed.append(cell)
        print(f"{cell:12} A new/Blood={float(x[0]):.3f} wins={x[2]:2d}/15 new/old={float(x[1]):.3f} | "
              f"B new/Blood={float(y[0]):.3f} wins={y[2]:2d}/15 new/old={float(y[1]):.3f} | "
              + ("PASS" if x[3] and y[3] else "NOT PAIRED-PASS"))
    print(f"Stable cells: {len(passed)}/8 ({', '.join(passed) or 'none'})")
    return 0 if len(passed) == 8 else 1


if __name__ == "__main__":
    sys.exit(main())

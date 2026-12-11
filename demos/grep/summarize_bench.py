#!/usr/bin/env python3
"""Summarize complete interleaved rounds; never divide independently pooled medians."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from statistics import median

p = ArgumentParser(description=__doc__)
p.add_argument("csv", nargs="+")
for path in p.parse_args().csv:
    rows = defaultdict(lambda: defaultdict(dict))
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            assert r["exit"] == "0"
            arms = rows[r["cell"]][int(r["round"])]
            assert r["arm"] not in arms
            arms[r["arm"]] = int(r["wall_ns"]) / 1e6
    print(path, "\ncell  n  old_ms  candidate_ms  Blood_ms  candidate_or_old/Blood  wins  candidate/old")
    for cell, rounds in rows.items():
        run = list(rounds.values())
        arms = set(run[0])
        assert all(set(r) == arms for r in run) and arms in ({"old", "blood"}, {"old", "blood", "candidate"})
        a = "candidate" if "candidate" in arms else "old"
        ratios = [r[a] / r["blood"] for r in run]
        display = lambda k: f"{median(r[k] for r in run):.3f}" if k in arms else "-"
        rel = f"{median(r[a]/r['old'] for r in run):.3f}" if a == "candidate" else "-"
        print(cell, len(run), display("old"), display("candidate"), display("blood"),
              f"{median(ratios):.3f}", sum(x < 1 for x in ratios), rel, sep="  ")

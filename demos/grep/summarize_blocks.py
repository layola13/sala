#!/usr/bin/env python3
"""Secondary diagnostic only: combine complete, consecutive restarted rounds in blocks of five."""
import argparse
from collections import defaultdict
import csv
from statistics import median

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("csv", nargs="+")
for filename in p.parse_args().csv:
    cells = defaultdict(lambda: defaultdict(dict))
    with open(filename, newline="") as f:
        for r in csv.DictReader(f):
            assert r["exit"] == "0"
            arms = cells[r["cell"]][int(r["round"])]
            assert r["arm"] not in arms
            arms[r["arm"]] = int(r["wall_ns"])
    print(filename, "\ncell  blocks  candidate/Blood  faster_blocks  candidate/original")
    for cell, rows in cells.items():
        assert sorted(rows) == list(range(1, len(rows) + 1)) and len(rows) % 5 == 0
        assert all(set(r) == {"old", "candidate", "blood"} for r in rows.values())
        totals = [{arm: sum(rows[k][arm] for k in range(i, i+5)) for arm in ("old", "candidate", "blood")}
                  for i in range(1, len(rows) + 1, 5)]
        rb = [r["candidate"] / r["blood"] for r in totals]
        ro = [r["candidate"] / r["old"] for r in totals]
        print(cell, len(totals), f"{median(rb):.3f}", sum(x < 1 for x in rb), f"{median(ro):.3f}", sep="  ")

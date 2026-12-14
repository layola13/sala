#!/usr/bin/env python3
# Same-window three-way bench: safd segment-1 vs segment-2 vs bfd
# on the large corpus (muse 52999 segment-2 acceptance). Interleaves
# seg1/seg2/bfd reps per cell, output-equality guard across all
# three, reports median+min and seg2/seg1 + seg2/bfd min ratios.
# Usage: bench-seg12-safd.py --seg1 PATH --seg2 PATH --bfd PATH
#        [--corpus DIR] [--reps N]
import argparse, os, statistics, subprocess, sys, time

CELLS = [
    ("plain", []),
    ("pattern", ["needle"]),
    ("pattern-abs", ["-p", "needle"]),
    ("type-d", ["-t", "d"]),
    ("type-f-pattern", ["-t", "f", "needle"]),
    ("prune", ["--prune", "skipme"]),
    ("prune-type", ["--prune", "-t", "d", "skipme"]),
    ("hidden", ["-H", "needle"]),
    ("exclude", ["-E", "*.log", "needle"]),
    ("ext", ["-e", "txt", "needle"]),
    ("maxdepth", ["-d", "3", "sub"]),
    ("follow", ["-L", "needle"]),
    ("noignore", ["--no-ignore", "needle"]),
    ("size", ["-S", "+1k", "needle"]),
    ("changed", ["--changed-within", "1d", "needle"]),
]

def run_once(binpath, args, cwd):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, cwd=cwd, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, p.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seg1", required=True)
    ap.add_argument("--seg2", required=True)
    ap.add_argument("--bfd", required=True)
    ap.add_argument("--corpus", default="/media/vdb/xiaohuoji-work/safd-bench-corpus")
    ap.add_argument("--reps", type=int, default=9)
    a = ap.parse_args()
    bins = [("seg1", a.seg1), ("seg2", a.seg2), ("bfd", a.bfd)]
    print("loadavg before: %s" % open("/proc/loadavg").read().split()[:3])
    bad = 0
    print("cell seg1_min seg2_min bfd_min seg2/seg1_min seg2/bfd_min seg1/bfd_min seg2_med seg1_med equal lines")
    for name, args in CELLS:
        ts = {k: [] for k, _ in bins}
        eq = None
        lines = 0
        for r in range(a.reps):
            outs = {}
            for k, bp in bins:
                d, rc, o = run_once(bp, args, a.corpus)
                ts[k].append(d * 1000)
                outs[k] = (rc, sorted(o.splitlines()))
            cur = outs["seg1"] == outs["seg2"] == outs["bfd"]
            eq = cur if eq is None else (eq and cur)
            lines = len(outs["bfd"][1])
        n1, n2, nb = min(ts["seg1"]), min(ts["seg2"]), min(ts["bfd"])
        m1, m2 = statistics.median(ts["seg1"]), statistics.median(ts["seg2"])
        print("%s %.1f %.1f %.1f %.3f %.3f %.3f %.1f %.1f %s %d" % (
            name, n1, n2, nb, n2 / n1 if n1 else 0, n2 / nb if nb else 0,
            n1 / nb if nb else 0, m2, m1, "YES" if eq else "NO", lines))
        if not eq:
            bad += 1
    print("loadavg after: %s" % open("/proc/loadavg").read().split()[:3])
    print("unequal cells: %d/%d" % (bad, len(CELLS)))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

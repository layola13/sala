#!/usr/bin/env python3
# Same-window per-cell bench: safd vs bfd (ground truth).
# Muse 52810 ruling: descend skips pattern/filter work; measure the
# remaining gap per cell in one time window, outputs must match.
# Usage: bench-safd.py --safd PATH --bfd PATH [--root DIR] [--reps N]
# Exit 0 iff every cell output-equal; prints per-cell medians + ratio.
import argparse, os, statistics, subprocess, sys, time

CELLS = [
    ("plain",        []),
    ("pattern",      ["needle"]),
    ("pattern-abs",  ["-p", "needle"]),
    ("type-d",       ["-t", "d"]),
    ("type-f",       ["-t", "f", "needle"]),
    ("prune",        ["--prune", "skipme"]),
    ("hidden",       ["-H", "needle"]),
    ("exclude",      ["-E", "*.log", "needle"]),
    ("maxdepth",     ["-d", "3", "needle"]),
    ("maxresults",   ["--max-results", "50", "needle"]),
    ("ext",          ["-e", "txt", "needle"]),
    ("size",         ["-S", "+1k", "needle"]),
    ("changed",      ["--changed-within", "1d", "needle"]),
    ("follow",       ["-L", "needle"]),
    ("exec-echo",    ["-x", "echo", "needle"]),
    ("quiet",        ["-q", "needle"]),
    ("prune-type",   ["--prune", "-t", "d", "skipme"]),
    ("prune-fullpath", ["--prune", "-p", "skipme/inner"]),
    ("prune-glob",   ["-g", "--prune", "skip*"]),
    ("pattern-multi", ["needle", "txt"]),
    ("noignore",     ["--no-ignore", "needle"]),
]

def run_once(binpath, args, cwd):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, cwd=cwd, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, p.stdout, p.stderr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--safd", required=True)
    ap.add_argument("--bfd", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--reps", type=int, default=7)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    bad = 0
    print("cell safd_ms bfd_ms ratio(safd/bfd) equal")
    for name, args in CELLS:
        # output-equality guard first (sorted: walk order may differ)
        _, rc_s, out_s, _ = run_once(a.safd, args, root)
        _, rc_b, out_b, _ = run_once(a.bfd, args, root)
        equal = (rc_s == rc_b) and (sorted(out_s.splitlines()) == sorted(out_b.splitlines()))
        # interleaved same-window timing, median of reps; every timed
        # rep re-checks output equality so a timing win can never ride
        # on a silently divergent run (claim-surface guard).
        ts, tb = [], []
        base = sorted(out_b.splitlines())
        for _ in range(a.reps):
            dt_s, rc_sr, out_sr, _ = run_once(a.safd, args, root)
            dt_b, rc_br, out_br, _ = run_once(a.bfd, args, root)
            ts.append(dt_s)
            tb.append(dt_b)
            if rc_sr != rc_br or sorted(out_sr.splitlines()) != sorted(out_br.splitlines()):
                equal = False
                print(f"  REP MISMATCH {name} rc safd={rc_sr} bfd={rc_br}", file=sys.stderr)
        ms, mb = statistics.median(ts) * 1000, statistics.median(tb) * 1000
        ratio = ms / mb if mb > 0 else float("inf")
        print(f"{name} {ms:.2f} {mb:.2f} {ratio:.3f} {'YES' if equal else 'NO'}")
        if not equal:
            bad += 1
            print(f"  MISMATCH rc safd={rc_s} bfd={rc_b} lines safd={len(out_s.splitlines())} bfd={len(out_b.splitlines())}", file=sys.stderr)
    print(f"SUMMARY cells={len(CELLS)} mismatch={bad}")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

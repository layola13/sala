#!/usr/bin/env python3
# Large-corpus same-window bench: safd vs bfd (muse 52999 segment-2
# acceptance: large corpus, load<4 window). Builds a deterministic
# corpus (~40k files, depth 5, mixed names/exts, ignore rules,
# symlinks, hidden entries) once under --corpus, then runs cells
# interleaved safd/bfd with an output-equality guard before timing.
# Reports median and min per cell (segment-1 lesson: medians go
# bimodal under load; min tracks structural cost). Prints loadavg
# before/after; caller must ensure load<4 for acceptance readings.
# Usage: bench-large-safd.py --safd PATH --bfd PATH [--corpus DIR]
#        [--reps N] [--build-only]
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
    ("maxdepth", ["-d", "3", "needle"]),
    ("follow", ["-L", "needle"]),
    ("noignore", ["--no-ignore", "needle"]),
    ("size", ["-S", "+1k", "needle"]),
    ("changed", ["--changed-within", "1d", "needle"]),
]

def build_corpus(root):
    if os.path.exists(os.path.join(root, ".corpus-ready")):
        return
    os.makedirs(root, exist_ok=True)
    exts = ["txt", "log", "md", "rs", "py", "json"]
    nfiles = 0
    for a in range(12):
        for b in range(10):
            for c in range(8):
                d = os.path.join(root, "mod%02d" % a, "pkg%02d" % b, "sub%02d" % c)
                os.makedirs(d, exist_ok=True)
                for i in range(40):
                    ext = exts[(a + b + c + i) % len(exts)]
                    name = "needle_%03d.%s" % (i, ext) if i % 7 == 0 else "file_%03d.%s" % (i, ext)
                    with open(os.path.join(d, name), "w") as f:
                        f.write("x" * (64 + (i % 5) * 512))
                    nfiles += 1
                if c % 3 == 0:
                    sd = os.path.join(d, "skipme", "inner")
                    os.makedirs(sd, exist_ok=True)
                    for i in range(6):
                        with open(os.path.join(sd, "needle_s%d.txt" % i), "w") as f:
                            f.write("x" * 64)
                        nfiles += 1
                if c % 4 == 0:
                    hd = os.path.join(d, ".hdir")
                    os.makedirs(hd, exist_ok=True)
                    with open(os.path.join(hd, "needle_h.txt"), "w") as f:
                        f.write("x" * 64)
                    nfiles += 1
    with open(os.path.join(root, ".ignore"), "w") as f:
        f.write("mod03/\n*.log\n!mod05/pkg01/sub00/needle_000.txt\n")
    try:
        os.symlink("mod00", os.path.join(root, "linkmod"))
        os.symlink("mod01/pkg00/sub00/needle_000.txt", os.path.join(root, "linkfile.txt"))
    except OSError:
        pass
    with open(os.path.join(root, ".corpus-ready"), "w") as f:
        f.write("files=%d\n" % nfiles)
    print("corpus built: %d files" % nfiles)

def run_once(binpath, args, cwd):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, cwd=cwd, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, p.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--safd", required=True)
    ap.add_argument("--bfd", required=True)
    ap.add_argument("--corpus", default="/media/vdb/xiaohuoji-work/safd-bench-corpus")
    ap.add_argument("--reps", type=int, default=9)
    ap.add_argument("--build-only", action="store_true")
    a = ap.parse_args()
    build_corpus(a.corpus)
    if a.build_only:
        return 0
    print("loadavg before: %s" % open("/proc/loadavg").read().split()[:3])
    bad = 0
    print("cell safd_med_ms bfd_med_ms med_ratio safd_min_ms bfd_min_ms min_ratio equal lines")
    for name, args in CELLS:
        ts, tb = [], []
        eq = None
        lines = 0
        for r in range(a.reps):
            d1, rc1, o1 = run_once(a.safd, args, a.corpus)
            d2, rc2, o2 = run_once(a.bfd, args, a.corpus)
            ts.append(d1 * 1000); tb.append(d2 * 1000)
            cur_eq = (rc1 == rc2) and (sorted(o1.splitlines()) == sorted(o2.splitlines()))
            eq = cur_eq if eq is None else (eq and cur_eq)
            lines = len(o2.splitlines())
        ms, mb = statistics.median(ts), statistics.median(tb)
        ns, nb = min(ts), min(tb)
        print("%s %.1f %.1f %.3f %.1f %.1f %.3f %s %d" % (
            name, ms, mb, ms / mb if mb else 0, ns, nb, ns / nb if nb else 0,
            "YES" if eq else "NO", lines))
        if not eq:
            bad += 1
    print("loadavg after: %s" % open("/proc/loadavg").read().split()[:3])
    print("unequal cells: %d/%d" % (bad, len(CELLS)))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

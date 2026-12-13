#!/usr/bin/env python3
"""Same-window perf: sadu-llvm vs sadu-asm (and bdu ground truth
when BDU_BIN is set or ./bin/bdu exists) on a synthetic tree
(200 dirs x 100 files + hardlinks + symlinks), interleaved reps,
median wall time, output equality modulo volatile fields."""
import os, re, shutil, statistics, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
TREE = "/tmp/sadu-bench-tree"

def build_tree():
    if os.path.isdir(TREE):
        return
    os.makedirs(TREE)
    for d in range(200):
        dp = os.path.join(TREE, f"d{d:03d}")
        os.makedirs(dp)
        for f in range(100):
            size = (d * 131 + f * 17) % 8192
            with open(os.path.join(dp, f"f{f:03d}.bin"), "wb") as fh:
                fh.write(b"x" * size)
    hl = os.path.join(TREE, "hl")
    os.makedirs(hl)
    for i in range(500):
        os.link(os.path.join(TREE, f"d{i % 200:03d}", f"f{i % 100:03d}.bin"),
                os.path.join(hl, f"h{i:03d}.bin"))
    for i in range(200):
        os.symlink(os.path.join(TREE, f"d{i:03d}"), os.path.join(TREE, f"link{i:03d}"))

def norm(b):
    s = b.decode("utf-8", "backslashreplace")
    s = s.replace('"progname":"bdu"', '"progname":"P"').replace('"progname":"sadu"', '"progname":"P"')
    s = re.sub(r'"timestamp":\d+', '"timestamp":0', s)
    s = re.sub(r'"scan_ms":\d+', '"scan_ms":0', s)
    s = re.sub(r"scan=\d+ms", "scan=Xms", s)
    s = s.replace("bdu: ", "P: ").replace("sadu: ", "P: ")
    return s

def main():
    build_tree()
    bins = [("sadu-llvm", os.path.join(ROOT, "sadu")),
            ("sadu-asm", os.path.join(ROOT, "sadu-asm"))]
    bdu = os.environ.get("BDU_BIN") or os.path.join(ROOT, "bin/bdu")
    if os.path.exists(bdu):
        bins.insert(0, ("bdu", bdu))
    cases = [("default", [TREE]), ("json", ["--json", TREE]),
             ("du", ["--du", TREE]), ("tree", ["--tree", TREE]),
             ("export", ["-o", "-", TREE]), ("follow-L", ["-L", TREE])]
    reps = 5
    print(f"bench tree: {TREE} load={os.getloadavg()}")
    for name, args in cases:
        times = {n: [] for n, _ in bins}
        outs = {}
        for rep in range(reps):
            order = bins if rep % 2 == 0 else list(reversed(bins))
            for bname, bpath in order:
                t0 = time.perf_counter()
                r = subprocess.run([bpath] + args, capture_output=True)
                times[bname].append(time.perf_counter() - t0)
                outs[bname] = r.stdout
        med = {n: statistics.median(v) for n, v in times.items()}
        base_name, base = bins[0][0], med[bins[0][0]]
        cells = "  ".join(f"{n}={med[n]*1000:.1f}ms({med[n]/base:.2f}x)" for n, _ in bins)
        eq = len({norm(o) for o in outs.values()}) == 1
        print(f"{name:10s} {cells}  out_eq={eq} (base={base_name})")
    print("BENCHDONE")

if __name__ == "__main__":
    main()

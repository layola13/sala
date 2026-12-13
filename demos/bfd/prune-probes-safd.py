#!/usr/bin/env python3
# Prune counterexample probes for safd perf patch 4b00e34 (muse 52810).
# Patch: phase-1 (descend) skips pattern matching unless --prune (flag 256),
# and skips emit filters in phase 1. Static review 2026-12-14: descent reads
# pat_ok only inside the prune block; emit_result is gated phase==0; match
# fns write only st67, reset per entry and re-run in phase 0. These probes
# falsify that review against bfd ground truth once a safd binary exists.
# Usage: SAFD_BIN=... BFD_BIN=... python3 prune-probes-safd.py
# Compares rc + sorted stdout per case; stderr wording excluded (known gap).
import os, subprocess, sys, tempfile

SAFD = os.environ.get("SAFD_BIN", "")
BFD = os.environ.get("BFD_BIN", "bfd")

CASES = [
    # (name, argv) run inside the synthetic tree root
    ("P1 prune-on dir-pattern blocks descent", ["--prune", "skipme"]),
    ("P2 prune-on file-only pattern keeps descent", ["--prune", "needle"]),
    ("P3 prune-on pattern hit but type mismatch", ["--prune", "-t", "f", "skipme"]),
    ("P4 prune-off pattern deep tree", ["needle"]),
    ("P5a prune-off type dir", ["-t", "d", "keep"]),
    ("P5b prune-off extension", ["-e", "txt", "keep"]),
    ("P5c prune-off size filter", ["-S", "+1b", "keep"]),
    ("P6 prune-off color highlight", ["--color", "always", "needle"]),
    ("P7a prune-on full-path pattern", ["--prune", "-p", "skipme/inner"]),
    ("P7b prune-off full-path pattern", ["-p", "keep/needle"]),
    ("P8 prune-off min-depth", ["--min-depth", "2", "needle"]),
    ("P9 prune-on no pattern", ["--prune"]),
    ("P10 prune-off exclude interplay", ["-E", "skipme", "needle"]),
    ("P11 prune-on empty-type prune interplay", ["--prune", "-t", "e", "skipme"]),
    ("P12 prune-off max-results cap interplay", ["--max-results", "2", "needle"]),
    ("P13 prune-on case-insensitive pattern", ["--prune", "-i", "SKIPME"]),
    ("P14 prune-off changed-within filter", ["--changed-within", "1d", "needle"]),
    ("P15 prune-on follow symlink-dir name", ["--prune", "-L", "linkdir"]),
    ("P16 prune-off follow symlink deep hit", ["-L", "needle"]),
    ("P17 prune-on max-depth interplay", ["--prune", "-d", "2", "skipme"]),
    ("P18 prune-on substring dir pattern", ["--prune", "skip"]),
    ("P19 prune-on regex dir pattern", ["--prune", "skip.*e"]),
    ("P20a prune-off empty pattern", [""]),
    ("P20b prune-on empty pattern", ["--prune", ""]),
    ("P21 prune-off hidden hits", ["-H", "needle"]),
    ("P22 prune-on hidden dir pattern", ["--prune", "-H", "hiddendir"]),
]

# Cap cases: truncation picks the first N in walk order, which may
# legitimately differ between implementations. Compare rc + line count
# + safd lines being a subset of the uncapped bfd result instead of
# exact set equality, so a walk-order difference cannot false-fail.
CAP_CASES = {"P12"}

def build_tree(root):
    for d in ["keep/deep", "skipme/inner", "skipme/empty_inner", "other", "emptydir", ".hiddendir"]:
        os.makedirs(os.path.join(root, d))
    files = {
        "keep/needle.txt": "x" * 64,
        "keep/deep/needle2.log": "y" * 8,
        "keep/plain.md": "z",
        "skipme/inner/needle3.txt": "x" * 64,
        "skipme/top.txt": "x" * 64,
        "other/needle4.txt": "x" * 64,
        "keep/.hidden_needle.txt": "x" * 64,
        ".hiddendir/needle5.txt": "x" * 64,
    }
    for rel, data in files.items():
        with open(os.path.join(root, rel), "w") as f:
            f.write(data)
    try:
        os.symlink("keep", os.path.join(root, "linkdir"))
    except OSError:
        pass

def run(binpath, argv, cwd):
    p = subprocess.run([binpath] + argv, cwd=cwd, capture_output=True, text=True, timeout=60)
    out = "\n".join(sorted(p.stdout.splitlines()))
    return p.returncode, out

def main():
    if not SAFD:
        print("SAFD_BIN not set; harness only (build pending user release)")
        return 2
    fails = 0
    with tempfile.TemporaryDirectory() as root:
        build_tree(root)
        for name, argv in CASES:
            rc_s, out_s = run(SAFD, argv, root)
            rc_b, out_b = run(BFD, argv, root)
            if name.split()[0] in CAP_CASES:
                uncapped = [a for a in argv if a not in ("--max-results", "2")]
                _, out_full = run(BFD, uncapped, root)
                ok = (rc_s == rc_b
                      and len(out_s.splitlines()) == len(out_b.splitlines())
                      and set(out_s.splitlines()) <= set(out_full.splitlines()))
            else:
                ok = (rc_s == rc_b) and (out_s == out_b)
            print(("PASS " if ok else "FAIL ") + name)
            if not ok:
                fails += 1
                print("  safd rc=%s bfd rc=%s" % (rc_s, rc_b))
                print("  safd only: %s" % sorted(set(out_s.splitlines()) - set(out_b.splitlines())))
                print("  bfd only: %s" % sorted(set(out_b.splitlines()) - set(out_s.splitlines())))
    print("fails=%d/%d" % (fails, len(CASES)))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

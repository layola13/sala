#!/usr/bin/env python3
# Prune counterexample probes for safd perf patch 4b00e34 (muse 52810).
# Patch: phase-1 (descend) skips pattern matching unless --prune (flag 256),
# and skips emit filters in phase 1 without --prune. Prune semantics
# fix (same round): prune_hit is the full emit-criteria verdict,
# matching bfd/fd (P23-P26/P37/P51/P52 falsify the old pat+type rule).
# Mechanical audit 2026-12-14 (st_set census over safd.sla): every callee
# skipped in phase 1 is state-write-free except match span slots 67/68/69
# (match_all_patterns sets only 68/69; sub-matchers set 67) and print-coord
# slots 94/95. Their only reader is emit_result, gated phase==0 and
# emit!=0; phase 1 forces emit=0. ext/size/changed/type matchers set no
# slots at all (type_matches reads slot 93, which the prune block sets
# itself to path_len before calling). emit_result sets slot 50 (result
# count) and stays phase-0-only, so results-cap behavior is unchanged.
# load_dir_groups (descent) overwrites 93/94 itself; detect_git writes
# 116-120, untouched by matching. tracked_root is a separate path with
# no phases and is not touched by the patch. These probes falsify that
# audit against bfd ground truth once a safd binary exists.
# Prune-predicate audit 2026-12-14 (da25a9e): all emit=0 sites sit inside
# the emit-criteria chain (safd.sla 2859-2888: phase, min-depth, type,
# ext, size, changed) and the prune block reads that same emit verdict,
# so prune==emit-criteria by construction; emit_result stays phase-0
# gated and st93 is restored to plen inside the chain. bfd 0.1.2 GT run
# on the discriminating cells (P1 P3 P9 P11 P17 P23-P26 P29 P36a/b P37
# P45 P51 P52) matched the full-chain predicate cell by cell; the old
# pat+type rule fails P23 P24 P25 P37 P51 P52. Case labels P23-P26/P52
# renamed to state the gating semantics the GT actually shows. Binary
# differential still pending user release (build gate).
# Usage: SAFD_BIN=... BFD_BIN=... python3 prune-probes-safd.py
# Compares rc + sorted stdout per case; stderr wording excluded (known gap).
# GT anti-vacuity: a case whose bfd output is empty fails as VACUOUS
# unless listed in EXPECT_EMPTY, so a silently-empty ground truth can
# never manufacture a pass.
import os, subprocess, sys, tempfile

SAFD = os.environ.get("SAFD_BIN", "")
BFD = os.environ.get("BFD_BIN", "bfd")

CASES = [
    # (name, argv) run inside the synthetic tree root
    ("P1 prune-on dir-pattern blocks descent", ["--prune", "skipme"]),
    ("P2 prune-on file-only pattern keeps descent", ["--prune", "needle"]),
    ("P3 prune-on type mismatch keeps descent to matching file", ["--prune", "-t", "f", "skip"]),
    ("P4 prune-off pattern deep tree", ["needle"]),
    ("P5a prune-off type dir", ["-t", "d", "keep"]),
    ("P5b prune-off extension", ["-e", "txt", "needle"]),
    ("P5c prune-off size filter", ["-S", "+10b", "needle"]),
    ("P6 prune-off color highlight", ["--color", "always", "needle"]),
    ("P7a prune-on full-path pattern", ["--prune", "-p", "skipme/inner"]),
    ("P7b prune-off full-path pattern", ["-p", "keep/needle"]),
    ("P8 prune-off min-depth", ["--min-depth", "2", "needle"]),
    ("P9 prune-on no pattern", ["--prune"]),
    ("P10 prune-off exclude interplay", ["-E", "skipme", "needle"]),
    ("P11 prune-on empty-type prune interplay", ["--prune", "-t", "e", "empty"]),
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
    # prune decision reads pat_ok + type only; emit-side filters
    # (min-depth/ext/size/changed) must not gate it (GT decides)
    ("P23 prune-on min-depth gates prune below min depth", ["--prune", "--min-depth", "2", "skip"]),
    ("P24 prune-on ext filter gates prune on extensionless dir", ["--prune", "-e", "txt", "skip"]),
    ("P25 prune-on size filter gates prune on dirs", ["--prune", "-S", "+1b", "skip"]),
    ("P26 prune-on changed filter passes recent dir prunes", ["--prune", "--changed-within", "1d", "skipme"]),
    # exec / count consume emit results only; phase-1 skip must not
    # change how many results reach them
    ("P27 prune-off exec per result", ["needle", "-x", "echo"]),
    ("P28 prune-on exec per result", ["--prune", "skipme", "-x", "echo"]),
    ("P29 prune-on max-results cap interplay", ["--prune", "--max-results", "1", "skip"]),
    ("P30 prune-on max-results file pattern", ["--prune", "--max-results", "2", "needle"]),
    # regex alternation (single-pattern GT surface; extra positionals
    # are search paths in bfd, not AND patterns)
    ("P31 prune-on regex alternation dirs", ["--prune", "skip|keep"]),
    ("P32 prune-off regex alternation files", ["needle|plain"]),
    # pattern modes: glob / fixed-strings go through other matchers
    ("P33 prune-on glob dir pattern", ["-g", "--prune", "skip*"]),
    ("P34 prune-off glob pattern", ["-g", "needle*"]),
    ("P35 prune-on fixed-strings pattern", ["-F", "--prune", "skipme"]),
    # type interplay beyond P3/P11
    ("P36a prune-on symlink type no-follow", ["--prune", "-t", "l", "linkdir"]),
    ("P36b prune-on symlink type follow", ["--prune", "-L", "-t", "l", "linkdir"]),
    ("P37 prune-on exact-depth interplay", ["--prune", "--exact-depth", "2", "skip"]),
    ("P38 prune-off exact-depth", ["--exact-depth", "2", "needle"]),
    ("P39 prune-on exclude interplay", ["--prune", "-E", "keep", "skipme"]),
    ("P40 prune-off no-ignore reveals ignored hit", ["--no-ignore", "needle"]),
    ("P41 prune-on no-ignore ignored dir", ["--prune", "--no-ignore", "ignored"]),
    ("P42 prune-off absolute-path output", ["-a", "needle"]),
    ("P43 prune-on absolute full-path", ["--prune", "-a", "-p", "skipme/inner"]),
    ("P44 prune-off executable type", ["-t", "x", "run"]),
    ("P45 prune-on executable type keeps descent", ["--prune", "-t", "x", "skip"]),
    ("P46 prune-off print0 output", ["-0", "needle"]),
    ("P47 prune-on print0 output", ["--prune", "-0", "skipme"]),
    ("P48 prune-on one-file-system interplay", ["--prune", "--one-file-system", "skipme"]),
    ("P49 prune-on nested-only dir pattern", ["--prune", "inner"]),
    ("P50 prune-off case-sensitive default", ["NEEDLE"]),
    ("P51 prune-on changed-within old dir does not prune", ["--prune", "--changed-within", "1d", "oldskip"]),
    ("P52 prune-on exact size gates prune on dirs", ["--prune", "-S", "64b", "skip"]),
]

# Cap cases: truncation picks the first N in walk order, which may
# legitimately differ between implementations. Compare rc + line count
# + safd lines being a subset of the uncapped bfd result instead of
# exact set equality, so a walk-order difference cannot false-fail.
CAP_CASES = {"P12", "P29", "P30"}

# Cases whose ground-truth output is legitimately empty (rc may still
# discriminate). Determined from bfd 0.1.2 self-run 2026-12-14; any
# other empty GT output is reported VACUOUS and counted as a fail.
# P36b: with -L the link is a dir, type l fails. P50: case-sensitive
# default finds no NEEDLE. All other cases have non-empty GT output
# (P23/P24/P25/P37 emit skipme/skipfile.txt because bfd prune is
# gated by the full emit-criteria chain).
EXPECT_EMPTY = {"P36b", "P50"}

def build_tree(root):
    for d in ["keep/deep", "skipme/inner", "skipme/empty_inner", "other", "emptydir", ".hiddendir", "ignored", "oldskip"]:
        os.makedirs(os.path.join(root, d))
    files = {
        "keep/needle.txt": "x" * 64,
        "keep/deep/needle2.log": "y" * 8,
        "keep/plain.md": "z",
        "skipme/inner/needle3.txt": "x" * 64,
        "skipme/top.txt": "x" * 64,
        "skipme/skipfile.txt": "x" * 64,
        "skipme/skip_run.sh": "#!/bin/sh" + chr(10) + "true" + chr(10),
        "other/needle4.txt": "x" * 64,
        "keep/.hidden_needle.txt": "x" * 64,
        ".hiddendir/needle5.txt": "x" * 64,
        "ignored/needle6.txt": "x" * 64,
        "oldskip/oldskipfile.txt": "x" * 64,
        "keep/run.sh": "#!/bin/sh\ntrue\n",
        ".ignore": "ignored/\n",
    }
    for rel, data in files.items():
        with open(os.path.join(root, rel), "w") as f:
            f.write(data)
    os.chmod(os.path.join(root, "keep/run.sh"), 0o755)
    os.chmod(os.path.join(root, "skipme/skip_run.sh"), 0o755)
    try:
        os.symlink("keep", os.path.join(root, "linkdir"))
    except OSError:
        pass
    os.utime(os.path.join(root, "oldskip"), (1577836800, 1577836800))

def run(binpath, argv, cwd):
    p = subprocess.run([binpath] + argv, cwd=cwd, capture_output=True, text=True, timeout=60)
    out = chr(10).join(sorted(p.stdout.replace(chr(0), chr(10)).splitlines()))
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
            tag = name.split()[0]
            if tag in CAP_CASES:
                uncapped = []
                skip_next = False
                for a in argv:
                    if skip_next:
                        skip_next = False
                        continue
                    if a == "--max-results":
                        skip_next = True
                        continue
                    uncapped.append(a)
                _, out_full = run(BFD, uncapped, root)
                ok = (rc_s == rc_b
                      and len(out_s.splitlines()) == len(out_b.splitlines())
                      and set(out_s.splitlines()) <= set(out_full.splitlines()))
            else:
                ok = (rc_s == rc_b) and (out_s == out_b)
            vacuous = (out_b == "" and tag not in EXPECT_EMPTY)
            if vacuous:
                ok = False
            print(("PASS " if ok else "FAIL ") + name + " gt_lines=%d" % len(out_b.splitlines()))
            if vacuous:
                print("  VACUOUS ground truth: bfd output empty")
            if not ok:
                fails += 1
                print("  safd rc=%s bfd rc=%s" % (rc_s, rc_b))
                print("  safd only: %s" % sorted(set(out_s.splitlines()) - set(out_b.splitlines())))
                print("  bfd only: %s" % sorted(set(out_b.splitlines()) - set(out_s.splitlines())))
    print("fails=%d/%d" % (fails, len(CASES)))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

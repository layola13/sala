#!/usr/bin/env python3
# Segment-2 counterexample probes for safd verdict cache (muse 52999).
# Patch: slot-3 per-entry cache (bit0 skip, bit1 full emit-chain
# verdict, bit2 computed) stored in phase 0; phase 1 returns early
# for non-dirs and computed-skip dirs, and reuses the cached emit
# verdict for prune on computed dirs (no ignore/exclude/pattern/
# chain recompute). Risks these probes falsify against bfd GT:
# stale slot-3 across sibling dirs reusing eidx ranges (S1/S3),
# parent cache survival over deep recursion (S2), ignore-negation
# verdict stability across phases (S4/S5), symlink eff_dir early
# return (S6-S8), hidden return before cache store (S9/S10),
# results-cap mid-directory reading uncomputed slots (S11/S12),
# cached emit must be the full chain, not pattern-only (S13 -t e,
# S14 ext-gated, S15 exact-depth, S16 min-depth, S17 changed),
# abs-path pattern spans not needed in phase 1 (S18), descent
# gates still live on the cached path (S19/S21/S22).
# Usage: SAFD_BIN=... BFD_BIN=... python3 seg2-probes-safd.py
# Compares rc + sorted stdout; stderr wording excluded (known gap).
# Empty bfd output fails as VACUOUS unless in EXPECT_EMPTY.
import os, subprocess, sys, tempfile

SAFD = os.environ.get("SAFD_BIN", "")
BFD = os.environ.get("BFD_BIN", "bfd")

CASES = [
    ("S1 prune sibling alternation stale-cache", ["--prune", "skip"]),
    ("S2 deep tree parent cache survival", ["needle"]),
    ("S3 prune nested dir", ["--prune", "skipinner"]),
    ("S4 ignore negation re-include", ["keepme"]),
    ("S5 ignore negation needle stays ignored", ["needle"]),
    ("S6 symlink file follow type f", ["-L", "-t", "f", "linkfile"]),
    ("S7 symlink dir follow deep", ["-L", "needle"]),
    ("S8 symlink dir prune", ["--prune", "-L", "linkdir2"]),
    ("S9 hidden off", ["needle"]),
    ("S10 hidden on", ["-H", "needle"]),
    ("S11 cap mid-directory many files", ["--max-results", "5", "needle"]),
    ("S12 cap prune interplay", ["--prune", "--max-results", "3", "skip"]),
    ("S13 prune empty-type full chain", ["--prune", "-t", "e", "needle|emptyd|fulld"]),
    ("S14 prune ext-gated full chain", ["--prune", "-e", "txt", "needle|skip"]),
    ("S15 prune exact-depth full chain", ["--prune", "--exact-depth", "2", "skip|needle"]),
    ("S16 prune min-depth full chain", ["--prune", "--min-depth", "2", "skip|needle"]),
    ("S17 prune changed-gated old dir", ["--prune", "--changed-within", "1d", "oldskip2|needle"]),
    ("S18 prune abs-path nested", ["--prune", "-p", "e_keep/skipinner"]),
    ("S19 type-d descent still finds nested", ["-t", "d", "keep"]),
    ("S20 exec per result", ["needle", "-x", "echo"]),
    ("S21 max-depth 1 dirs only", ["-d", "1", "keep|skip"]),
    ("S22 one-file-system", ["--one-file-system", "needle"]),
]

CAP_CASES = {"S11", "S12"}
EXPECT_EMPTY = set()

def build_tree(root):
    for d in ["a_skip", "b_keep", "c_skip", "d_keep/deep1/deep2/deep3",
              "e_keep/skipinner", "f_ign", "g_ign", ".hdir", "hdir",
              "many/sub", "emptyd", "fulld", "oldskip2"]:
        os.makedirs(os.path.join(root, d))
    files = {
        "a_skip/needle.txt": "x" * 64,
        "b_keep/needle.txt": "x" * 64,
        "c_skip/needle.txt": "x" * 64,
        "d_keep/deep1/deep2/deep3/needle.txt": "x" * 64,
        "d_keep/deep1/needle_mid.txt": "x" * 64,
        "e_keep/skipinner/needle.txt": "x" * 64,
        "e_keep/needle_top.txt": "x" * 64,
        "f_ign/needle.txt": "x" * 64,
        "g_ign/needle.txt": "x" * 64,
        "g_ign/keepme.txt": "x" * 64,
        ".hdir/needle.txt": "x" * 64,
        "hdir/.hfile_needle.txt": "x" * 64,
        "hdir/needle.txt": "x" * 64,
        "many/sub/needle.txt": "x" * 64,
        "fulld/needle.txt": "x" * 64,
        "oldskip2/needle.txt": "x" * 64,
        ".ignore": "f_ign/\ng_ign/*\n!g_ign/keepme.txt\n",
    }
    for i in range(40):
        files["many/needle_%02d.txt" % i] = "x" * 64
    for rel, data in files.items():
        with open(os.path.join(root, rel), "w") as f:
            f.write(data)
    try:
        os.symlink("b_keep/needle.txt", os.path.join(root, "linkfile"))
        os.symlink("d_keep", os.path.join(root, "linkdir2"))
    except OSError:
        pass
    os.utime(os.path.join(root, "oldskip2"), (1577836800, 1577836800))

def run(binpath, argv, cwd):
    p = subprocess.run([binpath] + argv, cwd=cwd, capture_output=True, text=True, timeout=60)
    out = chr(10).join(sorted(p.stdout.replace(chr(0), chr(10)).splitlines()))
    return p.returncode, out

def main():
    if not SAFD:
        print("SAFD_BIN not set")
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

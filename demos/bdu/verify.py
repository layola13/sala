#!/usr/bin/env python3
"""Unified sadu verification (bdu 51163). Requires ./sadu and
./sadu-asm built (python3 build.py llvm && python3 build.py asm).
Runs, for both backends:
  cells    162-cell differential vs recorded bdu outputs
           (pass: 161 identical, rc_diff=0, only p1/help identity)
  select   3988-cell dirs-selection differential (GT + proto
           fidelity) and model probes
  counter  47 counterexample probes vs recorded bdu expectations
  batch8   byte compare vs recorded bdu log
  import   ncdu import probes 1..7 vs recorded bdu logs
  escape   path-escaping probes vs recorded bdu lines
Exit 1 if any suite fails."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

def run(cmd, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode, r.stdout

def main():
    fails = []
    for label, binname in (("llvm", "sadu"), ("asm", "sadu-asm")):
        b = os.path.join(ROOT, binname)
        if not os.path.exists(b):
            print(f"MISSING {b}; build first"); return 2
        print(f"===== backend {label} =====")
        rc, out = run(["python3", "cells-verify.py", b, "gt/probe-bdu.txt",
                       "gt/probe2-bdu.txt", f"verify-cells-{label}"])
        stats = None
        for line in out.splitlines():
            if line.startswith("{"):
                try:
                    stats = json.loads(line)
                except Exception:
                    pass
        ok = bool(stats) and stats.get("identical") == 161 and stats.get("rc_diff") == 0 \
            and stats.get("missing") == 0 and stats.get("stdout_diff") == 1
        print(f"CELLS {label} {'PASS' if ok else 'FAIL'} {stats}")
        if not ok:
            fails.append(f"cells-{label}")
        rc, _ = run(["python3", "select-verify.py", b])
        print(f"SELECT {label} rc={rc}")
        if rc != 0:
            fails.append(f"select-{label}")
        rc, _ = run(["python3", "counter-verify.py", b])
        if rc != 0:
            fails.append(f"counter-{label}")
        r = subprocess.run(["python3", "batch8-probe.py", b], cwd=ROOT,
                           capture_output=True, text=True)
        exp = open(os.path.join(ROOT, "gt/batch8-gt.log"), encoding="utf-8",
                   errors="backslashreplace").read()
        ok = (r.stdout == exp)
        print(f"BATCH8 {label} {'PASS' if ok else 'DIFF'}")
        if not ok:
            fails.append(f"batch8-{label}")
        rc, _ = run(["python3", "import-verify.py", b])
        if rc != 0:
            fails.append(f"import-{label}")
        rc, _ = run(["python3", "escape-verify.py", b])
        if rc != 0:
            fails.append(f"escape-{label}")
    print(f"VERIFY_DONE fails={fails}")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

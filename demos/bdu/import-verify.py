#!/usr/bin/env python3
"""ncdu-import probes 1..7 vs recorded bdu ground truth
(gt/import*-gt.log, recorded from bdu 0.1.1). Normalization:
progname + timestamp only, as in the original import-diff."""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

def norm_lines(text):
    out = []
    for line in text.splitlines():
        line = line.replace("bdu: ", "P: ").replace("sadu: ", "P: ")
        line = line.replace('"progname":"bdu"', '"progname":"P"').replace('"progname":"sadu"', '"progname":"P"')
        line = re.sub(r'"timestamp":\d+', '"timestamp":0', line)
        out.append(line)
    return out

def main():
    cand = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "sadu")
    fails = 0
    for i in range(1, 8):
        probe = "import-probe.py" if i == 1 else f"import-probe{i}.py"
        gtfile = "import-gt.log" if i == 1 else f"import{i}-gt.log"
        r = subprocess.run(["python3", os.path.join(ROOT, probe), cand],
                           capture_output=True, text=True, cwd=ROOT)
        got = norm_lines(r.stdout + r.stderr)
        exp = norm_lines(open(os.path.join(ROOT, "gt", gtfile),
                              encoding="utf-8", errors="backslashreplace").read())
        same = got == exp
        print(f"IMPORT{i} {'PASS' if same else 'DIFF'} lines={len(got)}/{len(exp)}")
        if not same:
            fails += 1
            for x, y in zip(exp, got):
                if x != y:
                    print(" GT  ", x); print(" SADU", y)
    print(f"IMPORT_DONE fails={fails}")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""sajq step6 (muse 53701) differential harness: sajq vs bjq GT on all six GT rounds.
Fails = rc diff or stdout diff (try/catch messages land in stdout).
Top-level stderr wording counted separately, matching step5 acceptance norm."""
import subprocess, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(ROOT, "sajq"))
GT_FILES = ["seg2-step6-gtprobes.py","seg2-step6-gt2.py","seg2-step6-gt3.py","seg2-step6-gt4.py","seg2-step6-gt5.py","seg2-step6-gt6.py"]
def load_cells(fname):
    src = open(os.path.join(ROOT, fname), encoding="utf-8").read()
    cut = src.find("for name, args, inp in CELLS:")
    if cut >= 0:
        src = src[:cut]
    ns = {}
    exec(src, ns)
    return ns["CELLS"]
def run(exe, args, inp):
    try:
        p = subprocess.run([exe]+args, input=inp.encode(), capture_output=True, timeout=15)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
def main():
    cells = []
    seen = set()
    for f in GT_FILES:
        for name, args, inp in load_cells(f):
            key = (name, tuple(args), inp)
            if key in seen:
                continue
            seen.add(key)
            cells.append((f, name, args, inp))
    fails = []
    stderr_diffs = 0
    for f, name, args, inp in cells:
        a = run(SAJQ, args, inp)
        b = run(BJQ, args, inp)
        if a[0] != b[0] or a[1] != b[1]:
            fails.append((f, name, args, inp, a, b))
        elif a[2] != b[2]:
            stderr_diffs += 1
    print("cells=%d fails=%d stderr_diffs=%d" % (len(cells), len(fails), stderr_diffs))
    for f, name, args, inp, a, b in fails:
        print("FAIL %s %s args=%r in=%r" % (f, name, args, inp[:80]))
        print("  sajq rc=%s out=%r err=%r" % (a[0], a[1][:300], a[2][:200]))
        print("  bjq  rc=%s out=%r err=%r" % (b[0], b[1][:300], b[2][:200]))
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""sajq step7 (muse 53701) differential probes vs bjq.

Reuses the CELLS from the four GT pin rounds (truncated at their
runner loops). Acceptance norm (step5/6): fails = rc or stdout
diff; top-level stderr wording counted separately.
Env: SAJQ_BIN (default ./sajq), BJQ_BIN.
"""
import os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", "./sajq")
HERE = os.path.dirname(os.path.abspath(__file__))

CELLS = []
seen = set()
for fn in ["seg2-step7-gtprobes.py", "seg2-step7-gt2.py",
           "seg2-step7-gt3.py", "seg2-step7-gt4.py"]:
    text = open(os.path.join(HERE, fn)).read()
    cut = text.index("for name, args, inp in CELLS:")
    ns = {}
    exec(text[:cut], ns)
    for name, args, inp in ns["CELLS"]:
        if name in seen:
            continue
        seen.add(name)
        CELLS.append((name, args, inp))

def run(binpath, args, inp):
    if isinstance(inp, str):
        inp = inp.encode()
    try:
        p = subprocess.run([binpath] + args, input=inp,
                           capture_output=True, timeout=10)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -99, b"", b"TIMEOUT"

fails = 0
stderr_diffs = 0
for name, args, inp in CELLS:
    b = run(BJQ, args, inp)
    s = run(SAJQ, args, inp)
    if b[0] != s[0] or b[1] != s[1]:
        fails += 1
        print("FAIL %s args=%r in=%r" % (name, args, str(inp)[:60]))
        print("  bjq : rc=%s out=%r err=%r" % (b[0], b[1][:200], b[2][:160]))
        print("  sajq: rc=%s out=%r err=%r" % (s[0], s[1][:200], s[2][:160]))
    elif b[2] != s[2]:
        stderr_diffs += 1
print("cells=%d fails=%d stderr_diffs=%d" % (len(CELLS), fails, stderr_diffs))
sys.exit(1 if fails else 0)

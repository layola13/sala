#!/usr/bin/env python3
# sajq equal isolated retest (muse 55515): GT-timeout obj cells rerun
# with 900s GT budget to take a true GT reading (ser 55372 precedent).
# obj-eq-50000 GT build cost is ~n^2.7 infeasible; XBACKEND only.
import hashlib, json, os, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, filt, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([binpath, "-n", filt], input=b"", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "secs": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "secs": round(time.time() - t0, 1)}

def mko(n, inner="0"):
    return "reduce range(%d) as $i (%s; {a:.})" % (n, inner)

cells = [
    ("obj-eq-9000-iso", "def m: %s; m == m" % mko(9000), 900),
    ("obj-neq-9000-iso", "def m(a): reduce range(9000) as $i (a; {a:.}) ; m(0) == m(1)", 900),
    ("mixed-eq-9000-iso", "def m: reduce range(9000) as $i (0; if $i % 2 == 0 then [.] else {a:.} end); m == m", 900),
    ("mixed-neq-9000-iso", "def m(a): reduce range(9000) as $i (a; if $i % 2 == 0 then [.] else {a:.} end); m(0) == m(1)", 900),
]
for name, filt, to in cells:
    g = run(BJQ, filt, to)
    l = run(SAJQ, filt, 300)
    a = run(SAJQ_ASM, filt, 300)
    ok = (g["rc"] == 0 and l["rc"] == 0 and a["rc"] == 0
          and l["sha"] == g["sha"] and a["sha"] == g["sha"])
    print(json.dumps({"cell": name, "class": "MATCH" if ok else "DIFF",
                      "gt": g, "llvm": l, "asm": a}, ensure_ascii=False), flush=True)
print("ISOLATED_DONE", flush=True)

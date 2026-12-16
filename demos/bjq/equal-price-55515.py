#!/usr/bin/env python3
# sajq equal-family pricing (muse 55515): current guard behaviour vs live bjq GT.
# Records rc/sha per backend; no pass/fail judgement, pricing only.
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, filt, timeout=60):
    try:
        p = subprocess.run([binpath, "-n", filt], input=b"", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "head": p.stdout[:40].decode("utf-8", "replace"),
                "err": p.stderr.decode("utf-8", "replace")[:100]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "head": "", "err": ""}

def mk(n, inner="0"):
    return "reduce range(%d) as $i (%s; [.])" % (n, inner)

def mko(n, inner="0"):
    return "reduce range(%d) as $i (%s; {a:.})" % (n, inner)

cells = []
for n in (100, 700, 900, 5000, 9000, 50000, 200000):
    cells.append(("arr-eq-%d" % n, "def m: %s; m == m" % mk(n)))
    cells.append(("arr-neq-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(0) == m(1)" % n))
for n in (100, 900, 9000, 50000):
    cells.append(("obj-eq-%d" % n, "def m: %s; m == m" % mko(n)))
    cells.append(("obj-keyorder-%d" % n, "def m: %s; m == (m | to_entries | reverse | from_entries)" % mko(n)))
cells.append(("try-eq-9000", "try (def m: %s; m == m) catch ." % mk(9000)))
cells.append(("neq-op-9000", "def m: %s; m != m" % mk(9000)))
cells.append(("arrdiff-9000", "def m: %s; [m] - [m]" % mk(9000)))
cells.append(("index-9000", "def m: %s; [m] | index(m)" % mk(9000)))
cells.append(("nan-eq", "(0/0) == (0/0)"))
cells.append(("num-eq", "[1 == 1.0, 0 == -0, 1e2 == 100]"))
cells.append(("str-eq-deep", "def m: %s; m == m" % mk(9000, '"x"')))
cells.append(("mixed-eq-9000", "def m: reduce range(9000) as $i (0; if $i %% 2 == 0 then [.] else {a:.} end); m == m"))

for name, filt in cells:
    g = run(BJQ, filt)
    l = run(SAJQ, filt)
    a = run(SAJQ_ASM, filt)
    print(json.dumps({"cell": name, "gt": g, "llvm": l, "asm": a}, ensure_ascii=False), flush=True)
print("PRICE_DONE", flush=True)

#!/usr/bin/env python3
# sajq cmp-family isolated retest (muse 55515 segment 2): GT-timeout
# probe cells rerun with 900s GT budget for true GT readings.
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
    ("obj-lt-eq-9000-iso", "def m: %s; m < m" % mko(9000)),
    ("obj-lt-leaf-9000-iso", "def m(a): reduce range(9000) as $i (a; {a:.}) ; m(0) < m(1)"),
    ("obj-keyord-lt-9000-iso", "def m: %s; m < (m | to_entries | reverse | from_entries)" % mko(9000)),
    ("contains-obj-9000-iso", "def m: %s; m | contains(m)" % mko(9000)),
    ("mixed-lt-9000-iso", "def m: reduce range(9000) as $i (0; if $i % 2 == 0 then [.] else {a:.} end); m < m"),
]

for name, filt in cells:
    g = run(BJQ, filt, 900)
    l = run(SAJQ, filt, 120)
    a = run(SAJQ_ASM, filt, 120)
    cls = "MATCH" if (g["rc"] == l["rc"] == a["rc"] == 0 and g["sha"] == l["sha"] == a["sha"]) else "DIFF"
    print(json.dumps({"cell": name, "class": cls, "gt": g, "llvm": l, "asm": a}, ensure_ascii=False), flush=True)
print("ISOLATED_DONE", flush=True)

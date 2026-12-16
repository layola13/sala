#!/usr/bin/env python3
# sajq cmp-family isolated2 (muse 55515): depth-gate GT-TIMEOUT cells
# rerun with 900s GT budget for true GT readings. GT = bjq 0.1.1.
# Cells copied verbatim from depth-gate-54972.py main().
import hashlib, json, os, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, filt, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([binpath, "-c", filt], input=b"null",
                           capture_output=True, timeout=timeout)
        return {"rc": p.returncode,
                "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "secs": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0,
                "secs": round(time.time() - t0, 1)}

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

cells = [
    ("print-obj-10000-iso2", buildobj(10000)),
    ("tojson-obj-9000-iso2", buildobj(9000) + "|tojson|length"),
    ("eq-obj-9000-iso2", "[%s,%s]|.[0]==.[1]" % (buildobj(9000), buildobj(9000))),
    ("merge-deep-9000-iso2", "[%s,%s]|.[0]*.[1]|tojson|length" % (buildobj(9000), buildobj(9000))),
    ("plusmerge-deep-9000-iso2", "[%s,%s]|.[0]+.[1]|tojson|length" % (buildobj(9000), buildobj(9000))),
]

for name, filt in cells:
    g = run(BJQ, filt, 900)
    l = run(SAJQ, filt, 120)
    a = run(SAJQ_ASM, filt, 120)
    if g["rc"] == "TIMEOUT":
        cls = "GT-TIMEOUT-900"
    elif g["rc"] == l["rc"] == a["rc"] == 0 and g["sha"] == l["sha"] == a["sha"]:
        cls = "MATCH"
    elif l["rc"] == 5 and a["rc"] == 5:
        cls = "GUARD-RC5"
    else:
        cls = "DIFF"
    print(json.dumps({"cell": name, "class": cls, "gt": g, "llvm": l, "asm": a},
                     ensure_ascii=False), flush=True)
print("ISOLATED2_DONE", flush=True)

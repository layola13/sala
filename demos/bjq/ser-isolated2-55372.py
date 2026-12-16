#!/usr/bin/env python3
# Isolated retest v2: exact gate/probe queries, GT bjq with 900s timeout.
# bjq reduce-obj construction scales ~n^2.7 (1000:0.8s 2000:3.1s 3000:9.3s),
# so 9000/10000 need minutes, not a product defect. Differential on rc+sha+len.
import subprocess, hashlib, json, time, os

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def run(binpath, args, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([binpath] + args, input=b"null", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "dt": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "-", "len": -1, "dt": timeout}

def cell(name, args):
    g = run(BJQ, args, 900)
    l = run(SAJQ, args, 300)
    a = run(SAJQ_ASM, args, 300)
    if g["rc"] == 0 and l["rc"] == 0 and a["rc"] == 0 and g["sha"] == l["sha"] == a["sha"] and g["len"] == l["len"] == a["len"]:
        cls = "MATCH"
    elif l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"] and g["rc"] != 0:
        cls = "XBACKEND-EQ(GT-fail)"
    elif l["rc"] == 5 and a["rc"] == 5 and g["rc"] == 5:
        cls = "MATCH-RC5"
    elif l["rc"] == 5 and a["rc"] == 5:
        cls = "GUARD-RC5"
    else:
        cls = "DIFF"
    print(json.dumps({"cell": name, "class": cls, "gt": g, "llvm": l, "asm": a}), flush=True)
    return cls

r = {}
r["tojson-obj-9000"] = cell("tojson-obj-9000", ["-c", buildobj(9000) + "|tojson"])
r["tojson-obj-10000"] = cell("tojson-obj-10000", ["-c", buildobj(10000) + "|tojson|length"])
r["print-obj-10000"] = cell("print-obj-10000", ["-c", buildobj(10000)])
r["plusmerge-deep-9000"] = cell("plusmerge-deep-9000", ["-c", "[%s,%s]|.[0]+.[1]|tojson|length" % (buildobj(9000), buildobj(9000))])
print("ISOLATED2_DONE", json.dumps(r), flush=True)

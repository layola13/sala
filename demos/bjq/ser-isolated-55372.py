#!/usr/bin/env python3
# Isolated retest for GT-timeout cells: feed prebuilt JSON via stdin so GT cost
# is serialization only, not reduce-range construction. Differential vs sajq
# llvm/asm on identical input bytes.
import subprocess, hashlib, json, sys, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
SAJQ_ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"

def nested_obj(n):
    s = "0"
    for _ in range(n):
        s = '{"a":' + s + "}"
    return s.encode()

def nested_arr(n):
    s = "0"
    for _ in range(n):
        s = "[" + s + "]"
    return s.encode()

def run(binpath, args, inp, timeout=300):
    t0 = time.time()
    try:
        p = subprocess.run([binpath] + args, input=inp, capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "head": p.stdout[:40].decode("utf-8", "replace"),
                "dt": round(time.time() - t0, 2)}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "head": "", "dt": timeout}

def cell(name, args, inp):
    g = run(BJQ, args, inp)
    l = run(SAJQ, args, inp)
    a = run(SAJQ_ASM, args, inp)
    if g["rc"] == 0 and l["rc"] == 0 and a["rc"] == 0 and g["sha"] == l["sha"] == a["sha"]:
        cls = "MATCH"
    elif l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"] and g["rc"] != 0:
        cls = "XBACKEND-EQ(GT-fail)"
    elif l["rc"] == 5 and a["rc"] == 5:
        cls = "CAP-RC5"
    else:
        cls = "DIFF"
    print(json.dumps({"cell": name, "class": cls, "gt": g, "llvm": l, "asm": a}), flush=True)
    return cls

results = {}
# obj-9000 / obj-10000 equivalents (stdin-fed)
results["obj9000-tojson"] = cell("obj9000-tojson", ["-c", "tojson"], nested_obj(9000))
results["obj10000-tojsonlen"] = cell("obj10000-tojsonlen", ["-c", "tojson|length"], nested_obj(10000))
results["obj10000-tojson"] = cell("obj10000-tojson", ["-c", "tojson"], nested_obj(10000))
# print-obj-10000 equivalent: plain print of nested obj
results["obj10000-print"] = cell("obj10000-print", ["-c", "."], nested_obj(10000))
# plusmerge-deep-9000 equivalent: nested obj + nested obj merge via stdin pair is
# not single-input; approximate with . + . on nested obj input
results["obj9000-plusmerge"] = cell("obj9000-plusmerge", ["-c", ". + . | tojson | length"], nested_obj(9000))
# cap boundary on obj path
results["obj100000-tojsonlen"] = cell("obj100000-tojsonlen", ["-c", "tojson|length"], nested_obj(100000))
results["obj1000001-tojsonlen"] = cell("obj1000001-tojsonlen", ["-c", "tojson|length"], nested_obj(1000001))
print("ISOLATED_DONE", json.dumps(results), flush=True)

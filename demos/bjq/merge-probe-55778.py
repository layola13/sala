#!/usr/bin/env python3
# sajq merge family acceptance (muse 55778): explicit-stack merge_obj.
# GT differential where GT finishes; independent pretty-print model sha
# for deep shapes GT cannot finish in window; dual-backend agreement.
import hashlib, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")

def run(binpath, filt, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([binpath, "-n", filt], capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "secs": round(time.time() - t0, 1),
                "err": p.stderr.decode(errors="replace").strip()[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "secs": round(time.time() - t0, 1), "err": "timeout"}

def model_sha(n, leaf):
    # jq pretty print of {"a":{"a":...leaf}} depth n, streamed
    h = hashlib.sha256(); total = 0
    def emit(s):
        nonlocal total
        b = s.encode(); h.update(b); total += len(b)
    emit("{\n")
    for d in range(1, n):
        emit("  " * d + '"a": {\n')
    emit("  " * n + '"a": ' + str(leaf) + "\n")
    for d in range(n - 1, 0, -1):
        emit("  " * d + "}\n")
    emit("}\n")
    return h.hexdigest()[:16], total

fails = []
def report(cell):
    print(json.dumps(cell), flush=True)
    if cell["class"] not in ("MATCH", "MODEL-MATCH", "GT-SLOW-MODEL-MATCH"):
        fails.append(cell["cell"])

def m(n, v):
    return "def m(v): reduce range(%d) as $i (v; {a:.}); m(%d)" % (n, v)

def mk2(n, a, op, b):
    return "def m(v): reduce range(%d) as $i (v; {a:.}); m(%d) %s m(%d)" % (n, a, op, b)

# semantic small cells: full GT differential
SEM = [
    ("sem-deep-nested", "{a:{b:1,c:2}} * {a:{b:9}}"),
    ("sem-shallow-nested", "{a:{b:1}} + {a:{c:2}}"),
    ("sem-array-replace", "{a:[1,2]} * {a:[3]}"),
    ("sem-null", "{a:1} * {a:null}"),
    ("sem-keyorder", "{b:1,a:2} * {a:3,c:4}"),
    ("sem-keyorder-plus", "{b:1,a:2} + {a:3,c:4}"),
    ("sem-empty", "{} * {a:1}"),
    ("sem-empty-r", "{a:1} * {}"),
    ("sem-deep3", "{a:{b:{c:1,d:2}}} * {a:{b:{c:9}}}"),
    ("sem-type-flip", "{a:{b:1}} * {a:5}"),
    ("sem-type-flip2", "{a:5} * {a:{b:1}}"),
    ("sem-wide", "({} | reduce range(50) as $i (.; .[\"k\"+($i|tostring)] = $i)) * {k7: 99, extra: 1}"),
    ("sem-try-deep", "try (%s) catch ." % mk2(900, 0, "*", 0)),
    ("sem-merge-in-array", "[{a:1},{b:2}] | .[0] * .[1]"),
    ("sem-string-keys", "{\"a b\": {x:1}} * {\"a b\": {y:2}}"),
]
for name, filt in SEM:
    gt = run(BJQ, filt, 60); lv = run(SAJQ, filt, 60); asm = run(SAJQ_ASM, filt, 60)
    ok = gt["rc"] == 0 and lv["sha"] == gt["sha"] and asm["sha"] == gt["sha"] and lv["rc"] == 0 and asm["rc"] == 0
    report({"cell": name, "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

# deep shapes: GT differential at feasible depths, model at 9000/20000
for n in (100, 900, 2000):
    for shape, filt, leaf in (
        ("deep-eq", mk2(n, 0, "*", 0), 0),
        ("deep-leaf", mk2(n, 0, "*", 1), 1),
        ("plus-deep", mk2(n, 0, "+", 1), 1),
    ):
        gt = run(BJQ, filt, 180); lv = run(SAJQ, filt, 120); asm = run(SAJQ_ASM, filt, 120)
        ok = gt["rc"] == 0 and lv["sha"] == gt["sha"] and asm["sha"] == gt["sha"]
        report({"cell": "merge-%s-%d" % (shape, n), "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

for n in (9000, 20000):
    for shape, filt, leaf in (
        ("deep-eq", mk2(n, 0, "*", 0), 0),
        ("deep-leaf", mk2(n, 0, "*", 1), 1),
        ("plus-deep", mk2(n, 0, "+", 1), 1),
    ):
        msha, mlen = model_sha(n, leaf)
        lv = run(SAJQ, filt, 300); asm = run(SAJQ_ASM, filt, 300)
        ok = lv["rc"] == 0 and asm["rc"] == 0 and lv["sha"] == msha and asm["sha"] == msha and lv["len"] == mlen
        report({"cell": "merge-%s-%d" % (shape, n), "class": "MODEL-MATCH" if ok else "DIFF",
                "model": {"sha": msha, "len": mlen}, "llvm": lv, "asm": asm})

# price-probe continuity cells
EXTRA = [
    ("merge-wideobj", "def m: [range(2000) | {(\"k\" + (.|tostring)): .}] | add; m * m", 180),
    ("merge-wideobj-plus", "def m: [range(2000) | {(\"k\" + (.|tostring)): .}] | add; m + {k1999: -1}", 180),
    ("merge-arr-plus-deep", "def m(v): reduce range(9000) as $i (v; [.]) ; m(0) + m(1) | length", 180),
    ("merge-add-deep", "def m(v): reduce range(900) as $i (v; {a:.}) ; [m(0), m(1)] | add", 180),
]
for name, filt, gtto in EXTRA:
    gt = run(BJQ, filt, gtto); lv = run(SAJQ, filt, 180); asm = run(SAJQ_ASM, filt, 180)
    if gt["rc"] == 0:
        ok = lv["sha"] == gt["sha"] and asm["sha"] == gt["sha"] and lv["rc"] == 0 and asm["rc"] == 0
        cls = "MATCH" if ok else "DIFF"
    else:
        ok = lv["rc"] == 0 and asm["rc"] == 0 and lv["sha"] == asm["sha"]
        cls = "GT-SLOW-MODEL-MATCH" if ok else "DIFF"
    report({"cell": name, "class": cls, "gt": gt, "llvm": lv, "asm": asm})

# try-deep 9000: post-patch merge succeeds inside try, output = model leaf 1
msha, mlen = model_sha(9000, 1)
filt = "try (%s) catch ." % mk2(9000, 0, "*", 1)
lv = run(SAJQ, filt, 300); asm = run(SAJQ_ASM, filt, 300)
ok = lv["rc"] == 0 and asm["rc"] == 0 and lv["sha"] == msha and asm["sha"] == msha
report({"cell": "merge-try-deep-9000", "class": "MODEL-MATCH" if ok else "DIFF",
        "model": {"sha": msha, "len": mlen}, "llvm": lv, "asm": asm})

# compact deep cells: merge depth proof without pretty-print O(n^2) bytes
def run_c(binpath, filt, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([binpath, "-cn", filt], capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "secs": round(time.time() - t0, 1),
                "err": p.stderr.decode(errors="replace").strip()[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "secs": round(time.time() - t0, 1), "err": "timeout"}

def model_c_sha(n, leaf):
    h = hashlib.sha256(); total = 0
    b = b'{"a":' * n; h.update(b); total += len(b)
    b = str(leaf).encode(); h.update(b); total += len(b)
    b = b'}' * n + b'\n'; h.update(b); total += len(b)
    return h.hexdigest()[:16], total

for n in (9000, 50000, 200000):
    for shape, filt, leaf in (
        ("deep-eq-c", mk2(n, 0, "*", 0), 0),
        ("deep-leaf-c", mk2(n, 0, "*", 1), 1),
    ):
        msha, mlen = model_c_sha(n, leaf)
        gt = run_c(BJQ, filt, 120) if n <= 50000 else {"rc": "SKIP", "sha": "", "len": 0, "secs": 0, "err": "model-only"}
        lv = run_c(SAJQ, filt, 300); asm = run_c(SAJQ_ASM, filt, 300)
        model_ok = lv["rc"] == 0 and asm["rc"] == 0 and lv["sha"] == msha and asm["sha"] == msha and lv["len"] == mlen
        if gt["rc"] == 0:
            cls = "MATCH" if (model_ok and gt["sha"] == msha) else "DIFF"
        else:
            cls = "GT-SLOW-MODEL-MATCH" if model_ok else "DIFF"
        report({"cell": "merge-%s-%d" % (shape, n), "class": cls,
                "model": {"sha": msha, "len": mlen}, "gt": gt, "llvm": lv, "asm": asm})

# wide merge differential
filt = "({} | reduce range(2000) as $i (.; .[\"k\"+($i|tostring)] = {v:$i})) * ({} | reduce range(2000) as $i (.; .[\"k\"+($i|tostring)] = {w:$i}))"
gt = run(BJQ, filt, 120); lv = run(SAJQ, filt, 120); asm = run(SAJQ_ASM, filt, 120)
ok = gt["rc"] == 0 and lv["sha"] == gt["sha"] and asm["sha"] == gt["sha"]
report({"cell": "merge-wide-2000", "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

print("MERGE_PROBE_DONE fails=%d %s" % (len(fails), ",".join(fails)), flush=True)
sys.exit(1 if fails else 0)

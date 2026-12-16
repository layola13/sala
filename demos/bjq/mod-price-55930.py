#!/usr/bin/env python3
# sajq mod_rec pricing (muse 55930): fail-before probe for the mod_rec
# explicit-stack segment. GT differential where GT finishes; closed-form
# length models for deep shapes (anchored by GT at n=3 in this probe).
# Long filters go through -f files (MAX_ARG_STRLEN).
import hashlib, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")

def run(binpath, filt, timeout):
    t0 = time.time()
    try:
        if len(filt) > 100000:
            with tempfile.NamedTemporaryFile("w", suffix=".jq", delete=False) as f:
                f.write(filt); path = f.name
            try:
                p = subprocess.run([binpath, "-n", "-f", path], capture_output=True, timeout=timeout)
            finally:
                os.unlink(path)
        else:
            p = subprocess.run([binpath, "-n", filt], capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "out": p.stdout[:60].decode(errors="replace").strip(),
                "secs": round(time.time() - t0, 1),
                "err": p.stderr.decode(errors="replace").strip()[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "out": "", "secs": round(time.time() - t0, 1), "err": "timeout"}

def norm(e):
    for p in ("sajq:", "bjq:", "jq:"):
        e = e.replace(p, "PROG:")
    return e

fails = []
def report(cell):
    print(json.dumps(cell), flush=True)
    if cell["class"] not in ("MATCH", "MODEL-MATCH", "GT-SLOW-MODEL-MATCH", "GUARD"):
        fails.append(cell["cell"])

def build(n): return "reduce range(%d) as $i (0; [.])" % n
def buildobj(n): return "reduce range(%d) as $i (0; {a:.})" % n

# semantic small cells: full GT differential (rc + stdout + normalized stderr)
SEM = [
    ("sem-update-nested", "{a:{b:1,c:2}} | .a.b |= .+10"),
    ("sem-assign-create", "{} | .a.b.c = 1"),
    ("sem-update-missing", "{} | .a.b |= .+1"),
    ("sem-update-empty-del", "{a:1,b:2} | .a |= empty"),
    ("sem-plusassign", "{a:1} | .a += 5"),
    ("sem-altassign", "{a:null,b:3} | .a //= 7 | .b //= 9"),
    ("sem-multipath", "{a:1,b:2,c:3} | (.a,.b) |= .+1"),
    ("sem-del-multi", "[range(10)] | del(.[8],.[2],.[5])"),
    ("sem-del-obj-multi", "{a:1,b:2,c:3} | del(.b,.a)"),
    ("sem-slice-update", "[1,2,3,4] | .[1:3] |= [9]"),
    ("sem-slice-del", "[1,2,3,4] | .[1:3] |= empty"),
    ("sem-negidx", "[1,2,3] | .[-1] |= .+10"),
    ("sem-negidx-del", "[1,2,3] | del(.[-1])"),
    ("sem-wide-update", "[1,2,3] | .[] |= .+1"),
    ("sem-wide-obj", "{a:1,b:2} | .[] |= .+1"),
    ("sem-type-err", "{a:1} | .a.b = 2"),
    ("sem-idx-err", "{a:1} | .a[0] = 2"),
    ("sem-nested-update", "{a:{b:1}} | .a |= (.b |= .+1)"),
    ("sem-nested-assign", "{a:{b:1}} | .a |= (.b = 9)"),
    ("sem-update-orig", "{a:[1,2,3]} | .a |= .[1:] "),
    ("sem-assign-multi-out", "{a:1} | .a = (2,3)"),
    ("sem-update-multi-out", "{a:1} | .a |= (.,.+1)"),
    ("sem-del-missing", "{a:1} | del(.b.c)"),
    ("sem-assign-null-path", "null | .a[2] = 5"),
    ("sem-update-arr-grow", "[1] | .[3] = 9"),
    ("sem-slice-on-null", "null | .[1:2] = [7]"),
    ("sem-shared-prefix", "{a:{b:1,c:2}} | (.a.b,.a.c) |= .+1"),
    ("sem-arr-shared", "[[1,2],[3,4]] | (.[0][1],.[1][0]) |= .+10"),
    ("sem-try-err", "try ({a:1} | .a.b = 2) catch ."),
]
for name, filt in SEM:
    gt = run(BJQ, filt, 60); lv = run(SAJQ, filt, 60); asm = run(SAJQ_ASM, filt, 60)
    ok = (lv["rc"] == gt["rc"] and asm["rc"] == gt["rc"] and lv["sha"] == gt["sha"]
          and asm["sha"] == gt["sha"] and norm(lv["err"]) == norm(gt["err"]) and norm(asm["err"]) == norm(gt["err"]))
    report({"cell": name, "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

# deep shapes with closed-form length models; anchor each model vs GT at n=3
def model_arr_len(n): return str(2 * n + 1) + "\n"          # [[...1...]] compact
def model_obj_len(n): return str(6 * n + 1) + "\n"          # {"a":...1...} compact
def model_objdel_len(n): return str(6 * n - 4) + "\n"       # innermost key deleted

SHAPES = [
    ("upd-arr", lambda n: "%s | (%s) |= 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("assign-arr", lambda n: "%s | (%s) = 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("plus-arr", lambda n: "%s | (%s) += 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("upd-obj", lambda n: "%s | (%s) |= 1 | tojson | length" % (buildobj(n), ".a" * n), model_obj_len),
    ("del-obj", lambda n: "%s | del(%s) | tojson | length" % (buildobj(n), ".a" * n), model_objdel_len),
    ("updempty-obj", lambda n: "%s | (%s) |= empty | tojson | length" % (buildobj(n), ".a" * n), model_objdel_len),
    ("shared-arr", lambda n: "%s | ((%s),(%s)) |= if type==\"number\" then .+1 else . end | tojson | length" % (build(n), ".[0]" * n, ".[0]" * (n - 1)), model_arr_len),
    ("nested-upd", lambda n: "%s | (%s) |= ((%s) |= .+1) | tojson | length" % (buildobj(n), ".a" * (n // 2), ".a" * (n - n // 2)), model_obj_len),
]
for name, mk, model in SHAPES:
    gt3 = run(BJQ, mk(3), 60)
    exp3 = hashlib.sha256(model(3).encode()).hexdigest()[:16]
    anchored = gt3["rc"] == 0 and gt3["sha"] == exp3
    print(json.dumps({"cell": name + "-anchor3", "anchored": anchored, "gt": gt3}), flush=True)
    if not anchored:
        fails.append(name + "-anchor3")

DEPTHS = [100, 700, 900, 3000, 4000, 9000, 20000]
for name, mk, model in SHAPES:
    for n in DEPTHS:
        filt = mk(n)
        exp_sha = hashlib.sha256(model(n).encode()).hexdigest()[:16]
        gt = run(BJQ, filt, 30) if n <= 900 else {"rc": "SKIP", "sha": "", "len": 0, "out": "", "secs": 0, "err": ""}
        lv = run(SAJQ, filt, 120); asm = run(SAJQ_ASM, filt, 120)
        def cls(x):
            if isinstance(x["rc"], int) and x["rc"] < 0: return "CRASH"
            if x["rc"] == "TIMEOUT": return "TIMEOUT"
            if x["rc"] == 0 and x["sha"] == exp_sha: return "MODEL-MATCH"
            if x["rc"] == 5 and "recursion limit exceeded" in x["err"]: return "GUARD"
            return "DIFF"
        cl, ca = cls(lv), cls(asm)
        cellcls = "MODEL-MATCH" if cl == ca == "MODEL-MATCH" else ("GUARD" if cl == ca == "GUARD" else "DIFF")
        if gt["rc"] == 0 and gt["sha"] != exp_sha:
            cellcls = "DIFF"
        report({"cell": "%s-%d" % (name, n), "class": cellcls, "llvm_cls": cl, "asm_cls": ca,
                "gt": gt, "llvm": lv, "asm": asm})

# try-wrapped deep update: pre-fix yields the caught recursion string
for n in (9000,):
    filt = "try (%s | (%s) |= 1 | tojson | length) catch ." % (build(n), ".[0]" * n)
    exp_sha = hashlib.sha256(model_arr_len(n).encode()).hexdigest()[:16]
    lv = run(SAJQ, filt, 120); asm = run(SAJQ_ASM, filt, 120)
    def cls2(x):
        if isinstance(x["rc"], int) and x["rc"] < 0: return "CRASH"
        if x["rc"] == 0 and x["sha"] == exp_sha: return "MODEL-MATCH"
        if x["rc"] == 0 and "recursion limit exceeded" in x["out"]: return "GUARD"
        return "DIFF"
    cl, ca = cls2(lv), cls2(asm)
    cellcls = "MODEL-MATCH" if cl == ca == "MODEL-MATCH" else ("GUARD" if cl == ca == "GUARD" else "DIFF")
    report({"cell": "try-upd-arr-%d" % n, "class": cellcls, "llvm_cls": cl, "asm_cls": ca, "llvm": lv, "asm": asm})

print(json.dumps({"MOD_PRICE_DONE": True, "fails": fails}), flush=True)

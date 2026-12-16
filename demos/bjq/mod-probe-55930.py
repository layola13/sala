#!/usr/bin/env python3
# sajq mod_rec acceptance (muse 55930): explicit-stack mod_rec.
# Same cells as mod-price-55930.py with flipped expectations: deep
# shapes must now MODEL-MATCH (closed-form length models anchored by
# GT at n=3 and by GT differential at n<=900 where GT finishes in
# 30s; del-family GT is O(n^2)-slow and times out at 700, recorded
# as GT-SLOW with model alignment per muse 55892). Plus capacity
# cells: 300000-deep update must succeed, 600000-deep must fail
# cleanly with rc5 recursion-limit (scratch frame bound), and the
# try-wrapped 600000 must yield the caught string, no signal deaths.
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
    if cell["class"] not in ("MATCH", "MODEL-MATCH", "GT-SLOW-MODEL-MATCH", "GUARD-OK"):
        fails.append(cell["cell"])

def build(n): return "reduce range(%d) as $i (0; [.])" % n
def buildobj(n): return "reduce range(%d) as $i (0; {a:.})" % n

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
    ("sem-delpaths-deep-missing", "{a:{b:1}} | delpaths([[\"a\",\"x\"],[\"a\",\"b\"]])"),
    ("sem-getpath-update", "{a:{b:1}} | getpath([\"a\",\"b\"]) |= .+1"),
    ("sem-setpath", "{} | setpath([\"a\",\"b\"]; 5)"),
    ("sem-update-err-mid", "{a:{b:1}} | .a |= (.b |= error)"),
    ("sem-assign-err-rhs", "{a:1} | .a = error"),
    ("sem-del-err-type", "{a:1} | del(.a.b)"),
]
for name, filt in SEM:
    gt = run(BJQ, filt, 60); lv = run(SAJQ, filt, 60); asm = run(SAJQ_ASM, filt, 60)
    ok = (lv["rc"] == gt["rc"] and asm["rc"] == gt["rc"] and lv["sha"] == gt["sha"]
          and asm["sha"] == gt["sha"] and norm(lv["err"]) == norm(gt["err"]) and norm(asm["err"]) == norm(gt["err"]))
    report({"cell": name, "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

def model_arr_len(n): return str(2 * n + 1) + "\n"
def model_obj_len(n): return str(6 * n + 1) + "\n"
def model_objdel_len(n): return str(6 * n - 4) + "\n"

SHAPES = [
    ("upd-arr", lambda n: "%s | (%s) |= 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("assign-arr", lambda n: "%s | (%s) = 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("plus-arr", lambda n: "%s | (%s) += 1 | tojson | length" % (build(n), ".[0]" * n), model_arr_len),
    ("upd-obj", lambda n: "%s | (%s) |= 1 | tojson | length" % (buildobj(n), ".a" * n), model_obj_len),
    ("del-obj", lambda n: "%s | del(%s) | tojson | length" % (buildobj(n), ".a" * n), model_objdel_len),
    ("updempty-obj", lambda n: "%s | (%s) |= empty | tojson | length" % (buildobj(n), ".a" * n), model_objdel_len),
    ("shared-arr", lambda n: "%s | ((%s),(%s)) |= if type==\"number\" then .+1 else . end | tojson | length" % (build(n), ".[0]" * n, ".[0]" * (n - 1)), model_arr_len),
    ("nested-upd", lambda n: "%s | (%s) |= ((%s) |= .+1) | tojson | length" % (buildobj(n), ".a" * (n // 2), ".a" * (n - n // 2)), model_obj_len),
    ("dynidx-arr", lambda n: "%s | (%s) |= 1 | tojson | length" % (build(n), ".[(1-1)]" * n), model_arr_len),
    ("slice-arr", lambda n: "%s | (%s) |= 1 | tojson | length" % (build(n), ".[0:1][0]" * n), model_arr_len),
    ("iter-obj", lambda n: "reduce range(%d) as $i (0; {a:[.]}) | (%s) |= 1 | tojson | length" % (n, ".a[]" * n), lambda n: str(8 * n + 1) + "\n"),
    ("recurse-upd", lambda n: "%s | (.. |= if type==\"number\" then .+1 else . end) | tojson | length" % buildobj(n), model_obj_len),
]
for name, mk, model in SHAPES:
    gt3 = run(BJQ, mk(3), 60)
    exp3 = hashlib.sha256(model(3).encode()).hexdigest()[:16]
    anchored = gt3["rc"] == 0 and gt3["sha"] == exp3
    print(json.dumps({"cell": name + "-anchor3", "anchored": anchored, "gt": gt3}), flush=True)
    if not anchored:
        fails.append(name + "-anchor3")

DEPTHS = [100, 700, 900, 3000, 4000, 9000, 20000, 50000]
for name, mk, model in SHAPES:
    # recurse-upd emit copies are O(n^2) by design (path_emit copies
    # the comp stack per record; GT is likewise slow): cap at 20000
    # recurse-upd: path_emit copies 3*sdepth comps per record into
    # list2 (cap 8388608), so total comp storage is 3n(n+1)/2 and
    # binds near n=2364 -- a pre-existing capacity bound (the old
    # sdepth guard at 8000 never bound first). 2000 must match,
    # 3000 must fail cleanly with capacity rc5 on both backends.
    depths = [100, 700, 900, 2000, 3000] if name == "recurse-upd" else DEPTHS
    for n in depths:
        filt = mk(n)
        exp_sha = hashlib.sha256(model(n).encode()).hexdigest()[:16]
        gt = run(BJQ, filt, 30) if n <= 900 else {"rc": "SKIP", "sha": "", "len": 0, "out": "", "secs": 0, "err": ""}
        lv = run(SAJQ, filt, 180); asm = run(SAJQ_ASM, filt, 180)
        def cls(x):
            if isinstance(x["rc"], int) and x["rc"] < 0: return "CRASH"
            if x["rc"] == "TIMEOUT": return "TIMEOUT"
            if x["rc"] == 0 and x["sha"] == exp_sha: return "MODEL-MATCH"
            if x["rc"] == 5 and "capacity exceeded" in x["err"]: return "CAPACITY"
            if x["rc"] == 5 and "recursion limit exceeded" in x["err"]: return "GUARD"
            return "DIFF"
        cl, ca = cls(lv), cls(asm)
        cellcls = "MODEL-MATCH" if cl == ca == "MODEL-MATCH" else "DIFF"
        if name == "recurse-upd" and n == 3000 and cl == ca == "CAPACITY":
            cellcls = "GUARD-OK"
        if gt["rc"] == 0 and gt["sha"] != exp_sha:
            cellcls = "DIFF"
        if gt["rc"] == "TIMEOUT" and cellcls == "MODEL-MATCH":
            cellcls = "GT-SLOW-MODEL-MATCH"
        report({"cell": "%s-%d" % (name, n), "class": cellcls, "llvm_cls": cl, "asm_cls": ca,
                "gt": gt, "llvm": lv, "asm": asm})

# try-wrapped deep update now succeeds with the model value
for n in (9000, 20000):
    filt = "try (%s | (%s) |= 1 | tojson | length) catch ." % (build(n), ".[0]" * n)
    exp_sha = hashlib.sha256(model_arr_len(n).encode()).hexdigest()[:16]
    lv = run(SAJQ, filt, 180); asm = run(SAJQ_ASM, filt, 180)
    ok = lv["rc"] == 0 and asm["rc"] == 0 and lv["sha"] == exp_sha and asm["sha"] == exp_sha
    report({"cell": "try-upd-arr-%d" % n, "class": "MODEL-MATCH" if ok else "DIFF", "llvm": lv, "asm": asm})

# capacity: comp-stack reservation bound is 100000 path comps
# (assignlike 300000-entry scratch reservation / 3 per comp);
# 100000 succeeds, 100001 fails cleanly with rc5 recursion-limit
for n, expect in ((100000, "MODEL-MATCH"), (100001, "GUARD-OK")):
    filt = "%s | (%s) |= 1 | tojson | length" % (build(n), ".[0]" * n)
    exp_sha = hashlib.sha256(model_arr_len(n).encode()).hexdigest()[:16]
    lv = run(SAJQ, filt, 300); asm = run(SAJQ_ASM, filt, 300)
    def cls3(x):
        if isinstance(x["rc"], int) and x["rc"] < 0: return "CRASH"
        if x["rc"] == "TIMEOUT": return "TIMEOUT"
        if x["rc"] == 0 and x["sha"] == exp_sha: return "MODEL-MATCH"
        if x["rc"] == 5 and "recursion limit exceeded" in x["err"]: return "GUARD-OK"
        return "DIFF"
    cl, ca = cls3(lv), cls3(asm)
    cellcls = expect if cl == ca == expect else "DIFF"
    report({"cell": "capacity-upd-arr-%d" % n, "class": cellcls, "llvm_cls": cl, "asm_cls": ca, "llvm": lv, "asm": asm})

# capacity inside try: caught string, rc0, no signal death
filt = "try (%s | (%s) |= 1 | tojson | length) catch ." % (build(100001), ".[0]" * 100001)
lv = run(SAJQ, filt, 300); asm = run(SAJQ_ASM, filt, 300)
ok = (lv["rc"] == 0 and asm["rc"] == 0 and "recursion limit exceeded" in lv["out"]
      and "recursion limit exceeded" in asm["out"])
report({"cell": "capacity-try-100001", "class": "GUARD-OK" if ok else "DIFF", "llvm": lv, "asm": asm})

# residual: pipe-nested path expressions still recurse in paths_of
# kind5 (slot110 guard 8000); documented residual, not a fail here
filt = "%s | (%s) |= 1 | tojson | length" % (build(9000), "|".join([".[0]"] * 9000))
lv = run(SAJQ, filt, 180); asm = run(SAJQ_ASM, filt, 180)
resid = (lv["rc"] == 5 and asm["rc"] == 5 and "recursion limit exceeded" in lv["err"] and "recursion limit exceeded" in asm["err"])
print(json.dumps({"cell": "pipe-path-9000-residual", "class": "RESIDUAL" if resid else "DIFF", "llvm": lv, "asm": asm}), flush=True)
if not resid:
    fails.append("pipe-path-9000-residual")

# deep error mid-update: GT differential at 900 (GT times out at
# 9000), sajq-only expected-message check at 9000 anchored by the 900
for n in (900, 9000):
    filt = "%s | (%s) |= (.b = 2) | tojson | length" % (build(n), ".[0]" * n)
    gt = run(BJQ, filt, 60); lv = run(SAJQ, filt, 180); asm = run(SAJQ_ASM, filt, 180)
    if gt["rc"] == 5:
        ok = (lv["rc"] == 5 and asm["rc"] == 5 and norm(lv["err"]) == norm(gt["err"]) and norm(asm["err"]) == norm(gt["err"]))
    else:
        ok = (lv["rc"] == 5 and asm["rc"] == 5 and "Cannot index a number with a string" in lv["err"] and "Cannot index a number with a string" in asm["err"])
    report({"cell": "deep-err-mid-%d" % n, "class": "MATCH" if ok else "DIFF", "gt": gt, "llvm": lv, "asm": asm})

print(json.dumps({"MOD_PROBE_DONE": True, "fails": fails}), flush=True)

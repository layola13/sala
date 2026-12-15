#!/usr/bin/env python3
# sajq derec print explicit-stack acceptance (muse 55286), v2.
# Differential vs live bjq GT, both backends.
# GT facts pinned by isolation runs 2026-12-15: bjq print SIGSEGVs at arr
# depth >= ~700000 (600000 ok); bjq reduce-obj build is O(n^2) (30000 >90s);
# input JSON parse depth limit rejects deep input on all three binaries.
# Cells where GT crashes: pass iff sajq rc0 with structurally exact length
# (arr: 2n+2) and llvm/asm byte-identical. Capacity cell: pass iff sajq
# rc5 both backends. Deep obj beyond GT feasibility: cross-backend sha
# equality + exact length formula (obj {a:.}: 6n+2).
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

fails = []

def run(binpath, args, inp, timeout):
    try:
        p = subprocess.run([binpath] + args, input=inp, capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "err": p.stderr.decode("utf-8", "replace")[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "err": ""}

def classify(gt, x):
    if isinstance(x["rc"], int) and x["rc"] < 0:
        return "CRASH sig%d" % -x["rc"]
    if x["rc"] == "TIMEOUT" or gt["rc"] == "TIMEOUT":
        return "TIMEOUT"
    if x["rc"] == gt["rc"] and x["sha"] == gt["sha"]:
        return "MATCH"
    if x["rc"] == 5 and gt["rc"] == 0:
        return "GUARD-RC5"
    return "DIFF"

def cell(name, args, inp=b"null", expect="MATCH", timeout=120, want_len=None):
    if expect == "XBACKEND":
        g = {"rc": "SKIP", "sha": "", "len": 0, "err": ""}
    else:
        g = run(BJQ, args, inp, timeout)
    l = run(SAJQ, args, inp, timeout); a = run(SAJQ_ASM, args, inp, timeout)
    if expect == "GT-CRASH":
        ok = (isinstance(g["rc"], int) and g["rc"] < 0 and l["rc"] == 0 and a["rc"] == 0
              and l["sha"] == a["sha"] and (want_len is None or l["len"] == want_len))
        cl = ca = "GT-CRASH/SAJQ-OK" if ok else "GT-CRASH/BAD"
    elif expect == "CAP":
        ok = (l["rc"] == 5 and a["rc"] == 5)
        cl = ca = "CAP-RC5" if ok else "CAP/BAD"
    elif expect == "XBACKEND":
        ok = (l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"]
              and (want_len is None or l["len"] == want_len))
        cl = ca = "XBACKEND-EQ" if ok else "XBACKEND/BAD"
    else:
        cl, ca = classify(g, l), classify(g, a)
        ok = (cl == expect and ca == expect)
    if not ok:
        fails.append("%s llvm=%s asm=%s expect=%s gt_rc=%s l_rc=%s a_rc=%s" % (name, cl, ca, expect, g["rc"], l["rc"], a["rc"]))
    print(json.dumps({"cell": name, "expect": expect, "llvm": cl, "asm": ca,
                      "gt_rc": g["rc"], "gt_len": g["len"], "llvm_rc": l["rc"], "asm_rc": a["rc"],
                      "llvm_len": l["len"], "asm_len": a["len"], "ok": ok}, ensure_ascii=False), flush=True)

def arr(n): return "reduce range(%d) as $i (0; [.])" % n
def obj(n): return "reduce range(%d) as $i (0; {a:.})" % n
def obj2(n): return "reduce range(%d) as $i (0; {b:1,a:.})" % n
def mix(n): return "reduce range(%d) as $i (0; if $i %% 2 == 0 then [.] else {a:.} end)" % n

def main():
    for n in (30001, 50000, 200000, 600000):
        cell("arr-c-%d" % n, ["-c", arr(n)], timeout=300)
    cell("arr-c-1000000", ["-c", arr(1000000)], expect="GT-CRASH", timeout=300, want_len=2000002)
    cell("arr-c-1000001-cap", ["-c", arr(1000001)], expect="CAP", timeout=300)
    cell("obj-c-10000", ["-c", obj(10000)], timeout=600)
    cell("obj2-c-5000", ["-c", obj2(5000)], timeout=600)
    cell("obj2-S-c-5000", ["-S", "-c", obj2(5000)], timeout=600)
    cell("obj-c-300000-xb", ["-c", obj(300000)], expect="XBACKEND", timeout=300, want_len=1800002)
    cell("obj2-S-c-100000-xb", ["-S", "-c", obj2(100000)], expect="XBACKEND", timeout=300)
    cell("mix-c-10000", ["-c", mix(10000)], timeout=600)
    cell("mix-c-50000-xb", ["-c", mix(50000)], expect="XBACKEND", timeout=300, want_len=200002)
    cell("arr-pretty-20000", [arr(20000)], timeout=300)
    cell("obj-pretty-2000", [obj(2000)], timeout=600)
    cell("leaf-c-40000", ["-c", "reduce range(40000) as $i ([\"a\\nb\",1.5,true,null]; [.])"])
    cell("wide-40000", ["-c", "[range(40000)]"])
    cell("wide-deep-50x2000", ["-c", "[range(50) | %s]" % arr(2000)])
    cell("try-print-50000", ["-c", "try (%s) catch ." % arr(50000)])
    cell("comb-err-after", ["-c", "combinations((1,-1))"], inp=b"[1,2]")
    cell("empty-containers", ["-c", "[[],{},[[]],{\"a\":{}}]"])
    cell("scalar-root", ["-c", "\"x\""])
    print(json.dumps({"SUMMARY": {"fails": fails}}, ensure_ascii=False), flush=True)
    print("PRINT_PROBE_DONE fails=%d" % len(fails), flush=True)

if __name__ == "__main__":
    main()

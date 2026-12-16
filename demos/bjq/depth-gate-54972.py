#!/usr/bin/env python3
# sajq stop-bleed depth-guard gate (muse 54972 segment 1).
# Differential vs live bjq GT on both backends. Expectations:
#  - no signal deaths anywhere except the documented asm def residual
#    (asm def-call stack bound ~200 < GT 4096; de-recursion segment owns it)
#  - below guard thresholds: MATCH (rc/stdout/stderr-normalized)
#  - above thresholds: clean rc5 "recursion limit exceeded"; where GT
#    accepts, that is an interim FALSE-REJECT owned by segment 2
#  - def boundary: llvm MATCH at 4095/4096 vs GT
import hashlib, json, os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
TIMEOUT = 30

def run(binpath, args, inp, timeout=None):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(),
                           capture_output=True, timeout=timeout or TIMEOUT)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0,
                "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "out_head": p.stdout[:80].decode(errors="replace"),
                "err": p.stderr.decode(errors="replace").strip()[:200]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-",
                "out_head": "", "err": "timeout"}

def norm_err(e):
    for p in ("sajq:", "bjq:", "jq:"):
        e = e.replace(p, "PROG:")
    return e


def _deepobj_compact(n):
    return (("{\"a\":" * n) + "0" + ("}" * n) + "\n").encode()

GT_SLOW_MODEL = {
    "print-obj-10000": _deepobj_compact(10000),
    "tojson-obj-9000": b"54001\n",
    "eq-obj-9000": b"true\n",
    "contains-obj-9000": b"true\n",
    "merge-deep-9000": b"54001\n",
    "plusmerge-deep-9000": b"54001\n",
}

fails = []
residuals = []

def cell(name, args, inp, expect):
    """expect: 'match' | 'guard' (sajq rc5 recursion-limit; GT may accept)
    | 'def' (llvm match, asm residual-crash tolerated)"""
    g = run(BJQ, args, inp, timeout=int(os.environ.get("DG_GT_TIMEOUT", "180")))
    l = run(SAJQ, args, inp)
    a = run(SAJQ_ASM, args, inp)
    if g["rc"] == "TIMEOUT" and name.startswith("recurse-len"):
        # bjq `..` is O(n^2)-slow; jq aux GT valid only for bare-count cells
        # (jq truncates deep dumps in tojson/print, so never aux those)
        j = run("/usr/bin/jq", args, inp)
        if j["rc"] == 0:
            g = j
            g["err"] = g["err"].replace("jq:", "bjq:")
            print(json.dumps({"cell": name, "note": "GT-SLOW jq-aux-GT"}, ensure_ascii=False), flush=True)

    if g["rc"] == "TIMEOUT" and name in GT_SLOW_MODEL:
        # muse 55892: GT-SLOW cells with closed-form model alignment count
        # MATCH. Model outputs are closed-form (deep single-key chains),
        # anchored by GT differential at shallow depths in the same gate.
        exp_out = GT_SLOW_MODEL[name]
        g = {"rc": 0, "sig": 0, "out_len": len(exp_out),
             "out_sha": hashlib.sha256(exp_out).hexdigest()[:16],
             "out_head": exp_out[:80].decode(errors="replace"), "err": ""}
        print(json.dumps({"cell": name, "note": "GT-SLOW model-GT"}, ensure_ascii=False), flush=True)
    def same(x):
        return (x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"]
                and x["out_len"] == g["out_len"]
                and norm_err(x["err"]) == norm_err(g["err"]))
    def guarded(x):
        return (x["rc"] == 5 and "recursion limit exceeded" in x["err"]
                and x["sig"] == 0)
    if g["rc"] == 3 and expect != "reject":
        fails.append(name + " VACUOUS gt compile-rejects (rc3) under expect=" + expect)
    cls = []
    for tag, x in (("llvm", l), ("asm", a)):
        if expect == "def" and tag == "asm" and x["sig"]:
            cls.append(tag + ":CRASH sig" + str(x["sig"]))
            fails.append(name + " asm def crash after stack raise")
            continue
        if x["sig"]:
            cls.append(tag + ":CRASH sig" + str(x["sig"]))
            fails.append(name + " " + tag + " crash")
        elif x["rc"] == "TIMEOUT":
            cls.append(tag + ":TIMEOUT")
            if g["rc"] != "TIMEOUT":
                fails.append(name + " " + tag + " timeout")
        elif expect == "match":
            if same(x):
                cls.append(tag + ":MATCH")
            else:
                cls.append(tag + ":DIFF")
                fails.append(name + " " + tag + " expected MATCH")
        elif expect == "guardtry":
            if guarded(x) or (x["rc"] == 0 and x["out_head"].startswith('"recursion limit exceeded"')):
                cls.append(tag + ":GUARD-TRY")
            elif same(x):
                cls.append(tag + ":MATCH")
            else:
                cls.append(tag + ":DIFF")
                fails.append(name + " " + tag + " expected GUARD-TRY")
        elif expect == "guard":
            if guarded(x):
                lab = "(GT-accepts)" if g["rc"] == 0 else ("(GT-SLOW)" if g["rc"] == "TIMEOUT" else "(GT-rejects)")
                cls.append(tag + ":GUARD-RC5" + lab)
            elif same(x):
                cls.append(tag + ":MATCH")
            else:
                cls.append(tag + ":DIFF")
                fails.append(name + " " + tag + " expected GUARD-RC5")
        elif expect == "reject":
            if same(x):
                cls.append(tag + ":REJECT-MATCH")
            else:
                cls.append(tag + ":DIFF")
                fails.append(name + " " + tag + " expected both-reject MATCH")
        elif expect == "def":
            if same(x):
                cls.append(tag + ":MATCH")
            elif guarded(x) and g["rc"] == 5:
                cls.append(tag + ":GUARD-RC5")
            else:
                cls.append(tag + ":DIFF")
                fails.append(name + " " + tag + " expected def MATCH")
    print(json.dumps({"cell": name, "expect": expect, "class": cls,
                      "gt": g, "llvm": l, "asm": a}, ensure_ascii=False),
          flush=True)

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def main():
    # print (explicit stack, muse 55286; capacity guard 1000000)
    for n in (100, 1000, 20000, 30000, 30001, 50000, 200000):
        cell("print-%d" % n, ["-c", build(n)], "null", "match")
    cell("print-1000001", ["-c", build(1000001)], "null", "guard")
    cell("print-pretty-1000", [build(1000)], "null", "match")
    cell("print-pretty-2000", [build(2000)], "null", "match")
    cell("print-obj-1000", ["-c", buildobj(1000)], "null", "match")
    cell("print-obj-2000", ["-c", buildobj(2000)], "null", "match")
    cell("print-obj-10000", ["-c", buildobj(10000)], "null", "match")

    # ser / tojson / tostring (explicit stack, muse 55372; capacity 1000000)
    for n in (100, 7000, 9000, 50000, 200000):
        cell("tojson-len-%d" % n, ["-c", build(n) + "|tojson|length"], "null", "match")
    cell("tojson-len-1000001", ["-c", build(1000001) + "|tojson|length"], "null", "guard")
    cell("tostring-len-9000", ["-c", build(9000) + "|tostring|length"], "null", "match")
    cell("interp-9000", ["-c", build(9000) + "|\"\\(.)\"|length"], "null", "match")
    cell("tojson-try-9000", ["-c", "try (%s|tojson) catch ." % build(9000)], "null", "match")
    cell("tojson-obj-9000", ["-c", buildobj(9000) + "|tojson|length"], "null", "match")

    # eq (guard 800); cmp / contains explicit-stack cap 1000000 (muse 55515 seg2)
    for n in (100, 7000):
        cell("eq-%d" % n, ["-c", "[%s,%s]|.[0]==.[1]" % (build(n), build(n))], "null", "match")
        cell("lt-%d" % n, ["-c", "[%s,%s]|.[0]<.[1]" % (build(n), build(n))], "null", "match")
        cell("contains-%d" % n, ["-c", "%s as $v|$v|contains($v)" % build(n)], "null", "match")
    for n in (9000, 50000):
        cell("eq-%d" % n, ["-c", "[%s,%s]|.[0]==.[1]" % (build(n), build(n))], "null", "guard")
        cell("lt-%d" % n, ["-c", "[%s,%s]|.[0]<.[1]" % (build(n), build(n))], "null", "match")  # muse 55515 cmp explicit-stack
        cell("contains-%d" % n, ["-c", "%s as $v|$v|contains($v)" % build(n)], "null", "match")  # muse 55515 contains explicit-stack
    cell("eq-obj-9000", ["-c", "[%s,%s]|.[0]==.[1]" % (buildobj(9000), buildobj(9000))], "null", "match")  # muse 55515 equal explicit-stack: GT accepts (isolated 347.4s MATCH), sajq succeeds
    cell("contains-obj-9000", ["-c", "%s as $v|$v|contains($v)" % buildobj(9000)], "null", "match")  # muse 55515 contains explicit-stack
    cell("sort-deep-9000", ["-c", "[%s,%s]|sort|length" % (build(9000), build(9001))], "null", "match")  # muse 55515 cmp explicit-stack
    cell("unique-deep-9000", ["-c", "[%s,%s]|unique|length" % (build(9000), build(9000))], "null", "match")  # muse 55515 cmp explicit-stack
    cell("arrdiff-deep-9000", ["-c", "[%s]-[%s]|length" % (build(9000), build(9000))], "null", "match")  # muse 55515 equal explicit-stack
    cell("indices-deep-9000", ["-c", "[%s]|indices(%s)|length" % (build(9000), build(9000))], "null", "guard")
    cell("bsearch-deep-9000", ["-c", "[%s]|bsearch(%s)" % (build(9000), build(9000))], "null", "match")  # muse 55515 cmp explicit-stack

    # merge (explicit-stack, muse 55778)
    cell("merge-deep-3000", ["-c", "[%s,%s]|.[0]*.[1]|tojson|length" % (buildobj(3000), buildobj(3000))], "null", "match")
    cell("merge-deep-9000", ["-c", "[%s,%s]|.[0]*.[1]|tojson|length" % (buildobj(9000), buildobj(9000))], "null", "match")  # muse 55778 merge explicit-stack
    cell("plusmerge-deep-3000", ["-c", "[%s,%s]|.[0]+.[1]|tojson|length" % (buildobj(3000), buildobj(3000))], "null", "match")
    cell("plusmerge-deep-9000", ["-c", "[%s,%s]|.[0]+.[1]|tojson|length" % (buildobj(9000), buildobj(9000))], "null", "match")

    # walk (guard 600)
    for n in (100, 5000):
        cell("walk-%d" % n, ["-c", build(n) + "|walk(.)|tojson|length"], "null", "match")
    for n in (9000,):
        cell("walk-%d" % n, ["-c", build(n) + "|walk(.)|tojson|length"], "null", "guard")
    cell("walk-try-9000", ["-c", "try (%s|walk(.)) catch ." % build(9000)], "null", "guardtry")
    cell("walk-obj-9000", ["-c", buildobj(9000) + "|walk(.)|tojson|length"], "null", "guard")
    cell("walkadd-5000", ["-c", build(5000) + "|walk(if type==\"number\" then .+1 else . end)|[..|select(type==\"number\")]|add"], "null", "match")

    # paths (guard 800)
    for n in (100, 7000):
        cell("recurse-len-%d" % n, ["-c", build(n) + "|[..]|length"], "null", "match")
    for n in (9000,):
        cell("recurse-len-%d" % n, ["-c", build(n) + "|[..]|length"], "null", "match")

    # path chain eval_seg (guard 600) via -f filter files for long chains
    for n in (100, 5000):
        cell("pathchain-%d" % n, ["-c", build(n) + "|" + (".[0]" * n)], "null", "match")
    for n in (9000,):
        cell("pathchain-%d" % n, ["-c", build(n) + "|" + (".[0]" * n)], "null", "guard")
    cell("pathchain-try-9000", ["-c", "try (%s) catch ." % (build(9000) + "|" + (".[0]" * 9000))], "null", "guardtry")

    # update path mod_rec + paths_seg (explicit-stack, muse 55930;
    # comp-stack bound 100000 comps)
    cell("update-path-3000", ["-c", build(3000) + "|(" + (".[0]" * 3000) + ") |= 1|tojson|length"], "null", "match")
    cell("update-v9000-p900", ["-c", build(9000) + "|(" + (".[0]" * 900) + ") |= 1|tojson|length"], "null", "match")
    cell("update-path-4000", ["-c", build(5000) + "|(" + (".[0]" * 4000) + ") |= 1|tojson|length"], "null", "match")  # muse 55930 mod_rec explicit-stack
    cell("update-path-9000", ["-c", build(9000) + "|(" + (".[0]" * 9000) + ") |= 1|tojson|length"], "null", "match")  # muse 55930 paths_seg explicit-stack
    cell("assign-v9000-p900", ["-c", build(9000) + "|(" + (".[0]" * 900) + ") = 1|tojson|length"], "null", "match")

    # def boundary (GT 4096): llvm match; asm residual tolerated
    for n in (100, 1000, 4095, 4096, 4097, 5000):
        cell("deftail-%d" % n, ["-c", "def f: if .>0 then .-1|f else . end; %d|f" % n], "null", "def")
    for n in (4095, 4096):
        cell("defnontail-%d" % n, ["-c", "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f" % n], "null", "def")
    cell("def-try-5000", ["-c", "def f: if .>0 then .-1|f else . end; try (5000|f) catch ."], "null", "def")

    # nested contexts (worst-frame probes): no crash allowed
    cell("nest-def-tojson", ["-c", "def g: %s|tojson|length; 50|g" % build(500)], "null", "match")
    cell("nest-def-tojson-deep", ["-c", "def g: %s|tojson|length; 50|g" % build(9000)], "null", "match")
    cell("nest-def-eq-deep", ["-c", "def g: [%s,%s]|.[0]==.[1]; 50|g" % (build(9000), build(9000))], "null", "match")  # muse 55515: MATCH in gate
    cell("nest-try-walk-9000", ["-c", "try (%s|walk(.)) catch ." % build(9000)], "null", "guardtry")
    cell("nest-def-walk", ["-c", "def g: %s|walk(.)|tojson|length; 30|g" % build(5000)], "null", "match")
    cell("nest-def-pathchain", ["-c", "def g: %s; 30|g" % (build(5000) + "|" + (".[0]" * 5000))], "null", "match")
    cell("nest-print-in-try", ["-c", "try (%s) catch ." % build(31000)], "null", "match")
    cell("nest-recurse-5000", ["-c", build(5000) + "|[..]|length"], "null", "match")
    cell("nest-pipe-3000", ["-c", "1" + ("|.+1" * 3000)], "null", "match")
    cell("nest-pipe-5000", ["-c", "1" + ("|.+1" * 5000)], "null", "guard")
    cell("nest-pipe-20000", ["-c", "1" + ("|.+1" * 20000)], "null", "guard")
    cell("chunked-pipe-3000", ["-c", "limit(3; 1" + ("|.+1" * 3000) + ")"], "null", "match")
    cell("chunked-pipe-5000", ["-c", "limit(3; 1" + ("|.+1" * 5000) + ")"], "null", "guard")
    cell("pipe-err-partial", ["-c", "[1,2] | .[] | if .>1 then error else . end | .+10"], "null", "match")
    cell("pipe-err-try", ["-c", "try ([1,2] | .[] | if .>1 then error else . end | .+10) catch ."], "null", "match")
    cell("worst-def4000-tojson7000", ["-c", "def f: if .>0 then .-1|f else (%s|tojson|length) end; 4000|f" % build(7000)], "null", "match")
    cell("worst-def4000-walk5000", ["-c", "def f: if .>0 then .-1|f else (%s|walk(.)|tojson|length) end; 4000|f" % build(5000)], "null", "match")
    cell("worst-def4000-eq7000", ["-c", "def f: if .>0 then .-1|f else ([%s,%s]|.[0]==.[1]) end; 4000|f" % (build(7000), build(7000))], "null", "match")
    cell("pattern-50", ["-c", "%s as %s | $x" % (build(50), "[" * 50 + "$x" + "]" * 50)], "null", "match")
    cell("pattern-deep-100", ["-c", "%s as %s | $x" % (build(100), "[" * 100 + "$x" + "]" * 100)], "null", "reject")
    cell("pattern-deep-1000", ["-c", "%s as %s | $x" % (build(1000), "[" * 1000 + "$x" + "]" * 1000)], "null", "reject")

    # parse/query depth unchanged
    cell("parse-129", ["-c", "."], "[" * 129 + "1" + "]" * 129, "match")
    cell("qparen-64", ["-c", "(" * 64 + "1" + ")" * 64], "null", "match")
    cell("qparen-65", ["-c", "(" * 65 + "1" + ")" * 65], "null", "reject")

    print(json.dumps({"SUMMARY": {"fails": fails, "residuals": residuals,
                                  "fail_count": len(fails)}}), flush=True)
    print("GATE_DONE fails=%d residuals=%d" % (len(fails), len(residuals)), flush=True)
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

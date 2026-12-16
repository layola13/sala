#!/usr/bin/env python3
# muse 56118 eval_seg explicit-stack probe: differential vs bjq GT, both backends.
# Counterexample classes: silent acceptance (err cells must rc5/err-match),
# mistranslation (order-sensitive fanout/computed/slice cells hash-equal),
# false rejection (deep GT-accepts cells must rc0 MATCH).
import hashlib, json, os, subprocess, tempfile

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")

def run(binpath, args, inp, timeout):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(), capture_output=True, timeout=timeout)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0, "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "out_head": p.stdout[:80].decode(errors="replace"),
                "err": p.stderr.decode(errors="replace").strip()[:200]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "out_head": "", "err": "timeout"}

def norm(e):
    for p in ("sajq:", "bjq:", "jq:"):
        e = e.replace(p, "PROG:")
    return e

fails = []

def cell(name, filt, inp="null", model=None):
    args = ["-c", filt]
    tmp = None
    if len(filt) > 60000:
        fd, tmp = tempfile.mkstemp(suffix=".jq")
        os.write(fd, filt.encode()); os.close(fd)
        args = ["-c", "-f", tmp]
    g = run(BJQ, args, inp, 90)
    l = run(SAJQ, args, inp, 30)
    a = run(SAJQ_ASM, args, inp, 30)
    if tmp:
        os.unlink(tmp)
    def cls(x):
        if x["sig"]:
            return "CRASH sig%d" % x["sig"]
        if x["rc"] == "TIMEOUT":
            return "TIMEOUT"
        if g["rc"] == "TIMEOUT":
            if model is not None:
                sha = hashlib.sha256(model).hexdigest()[:16]
                if x["rc"] == 0 and x["out_sha"] == sha and x["out_len"] == len(model):
                    return "MODEL-MATCH"
                return "DIFF-vs-model rc=%s out=%s" % (x["rc"], x["out_head"][:40])
            return "GT-SLOW-unjudged"
        if x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"] and x["out_len"] == g["out_len"] and norm(x["err"]) == norm(g["err"]):
            return "MATCH"
        return "DIFF rc=%s/%s out=%s err=%s" % (x["rc"], g["rc"], x["out_head"][:40], x["err"][:60])
    cl, ca = cls(l), cls(a)
    ok = cl in ("MATCH", "MODEL-MATCH") and ca in ("MATCH", "MODEL-MATCH")
    if not ok:
        fails.append(name)
    print(json.dumps({"cell": name, "llvm": cl, "asm": ca, "ok": ok,
                      "gt_rc": g["rc"], "gt_out": g["out_head"][:50]}, ensure_ascii=False), flush=True)

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def main():
    # deep chains (false-rejection probes)
    for n in (100, 5000, 9000, 20000):
        cell("pathchain-%d" % n, build(n) + "|" + (".[0]" * n), model=b"0\n")
    cell("pathchain-50000", build(50000) + "|" + (".[0]" * 50000), model=b"0\n")
    cell("pathchain-obj-9000", buildobj(9000) + "|" + (".a" * 9000), model=b"0\n")
    cell("pathchain-mixed-4500", "reduce range(4500) as $i (0; [{a:.}])|" + (".[0].a" * 4500), model=b"0\n")
    cell("pathchain-neg-9000", build(9000) + "|" + (".[-1]" * 9000), model=b"0\n")
    cell("nullchain-9000", "null|" + (".[0]" * 9000), model=b"null\n")
    cell("iterchain-2000", build(2000) + "|" + ("|".join([".[]"] * 2000)), model=b"0\n")
    cell("compseg-9000", build(9000) + "|" + (".[1-1]" * 9000), model=b"0\n")
    cell("slicechain-4500", build(4500) + "|" + (".[0:1][0]" * 4500), model=b"0\n")
    cell("seg-opt-9000", build(9000) + "|" + (".[0]?" * 9000), model=b"0\n")
    # fanout order (mistranslation probes)
    cell("fanout-order1", "[[1,2],[3,4]]|.[]|.[]")
    cell("fanout-order2", "[[[1,2],[3]],[[4,5]]]|.[]|.[]|.[]")
    cell("fanout-obj", "{a:[1,2],b:[3,4]}|.[]|.[]")
    cell("fanout-mixed", "[{a:1},{a:2}]|.[]|.a")
    cell("fanout-nested-seg", "[[10,20],[30]]|.[]|.[0]")
    cell("fanout-wide", "[range(100)]|.[]|.[0]")
    cell("fanout-deep-wide", "reduce range(10) as $i ([1,2]; [.[]|[.,.]])|.[]|.[]|add")
    # computed seg semantics
    cell("comp-multi", "[10,20,30]|.[0,2]")
    cell("comp-multi-chain", "[[1,2],[3,4]]|.[0,1]|.[1]")
    cell("comp-str", "{a:42}|.[\"a\"]")
    cell("comp-expr", "[5,6,7]|.[length-1]")
    cell("comp-gen-err", "[1,2]|.[0,error]")
    cell("comp-app-err", "[1,2]|.[\"a\"]")
    cell("comp-app-err2", "{a:1}|.[0]")
    cell("comp-app-opt", "[1,2]|.[\"a\"]?")
    cell("comp-bool-err", "[1,2]|.[true]")
    cell("comp-null", "null|.[0]")
    cell("comp-neg", "[10,20,30]|.[-1]")
    cell("comp-oob", "[10,20]|.[5]")
    # slice semantics
    cell("slice-basic", "[0,1,2,3,4]|.[1:3]")
    cell("slice-open", "[0,1,2,3]|.[2:]")
    cell("slice-str", "\"abcdef\"|.[2:4]")
    cell("slice-gen", "[0,1,2,3]|.[0,1:3]")
    cell("slice-err", "5|.[0:1]")
    cell("slice-err-opt", "5|.[0:1]?")
    cell("slice-null", "null|.[0:1]")
    cell("slice-chain2", "[[1,2,3],[4,5,6]]|.[0:2]|.[0]|.[1:3]")
    # opt + errors (silent-acceptance probes)
    cell("opt-field-num", "5|.a?")
    cell("opt-index-num", "5|.[0]?")
    cell("opt-iter-num", "5|.[]?")
    cell("err-field-num", "5|.a")
    cell("err-index-num", "5|.[0]")
    cell("err-iter-num", "5|.[]")
    cell("err-deep", build(5000) + "|" + (".[0]" * 5000) + "|.a")
    cell("err-mid-fanout", "[[1],5,[2]]|.[]|.[0]")
    cell("err-mid-fanout-opt", "[[1],5,[2]]|.[]|.[0]?")
    cell("try-pathchain-err", "try (%s|.a) catch ." % (build(9000) + "|" + (".[0]" * 9000)))
    cell("try-fanout-err", "try ([[1],5]|.[ ]|.[0]) catch .".replace("[ ]", "[]"))
    # seg in generator/collect contexts
    cell("seg-collect", "[[1,2],[3]]|[.[]|.[]]")
    cell("seg-limit", "limit(3; [[1,2],[3,4],[5]]|.[]|.[])")
    cell("seg-first", "first([[9,8],[7]]|.[]|.[])")
    cell("seg-defctx", "def g: %s|%s; 3|g" % (build(9000), ".[0]" * 9000))
    cell("seg-walkctx", build(100) + "|walk(if type==\"array\" then .[0] else . end)")
    cell("seg-update-ctx", build(9000) + "|(.[0][0]) |= 7|.[0][0]")
    cell("seg-pipe-err-partial", "[[1],[2]]|.[]|.[0]|if .>1 then error else . end")
    print(json.dumps({"SEG_PROBE_DONE": True, "fails": fails}), flush=True)
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())

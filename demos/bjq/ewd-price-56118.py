#!/usr/bin/env python3
# ewd segment (muse 56118) pricing probe: eval_seg / walk / pipe / def heavy shapes.
# Differential vs live bjq GT on both backends; classify MATCH/GUARD/CRASH/DIFF.
import hashlib, json, os, subprocess, tempfile

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")
GT_TIMEOUT = 90
SA_TIMEOUT = 30

def run(binpath, args, inp, timeout):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(), capture_output=True, timeout=timeout)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0, "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "out_head": p.stdout[:60].decode(errors="replace"),
                "err": p.stderr.decode(errors="replace").strip()[:160]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "out_head": "", "err": "timeout"}

def norm(e):
    for p in ("sajq:", "bjq:", "jq:"):
        e = e.replace(p, "PROG:")
    return e

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def cell(name, filt, model=None):
    # use -f for long filters
    args = ["-c", filt]
    tmp = None
    if len(filt) > 60000:
        fd, tmp = tempfile.mkstemp(suffix=".jq")
        os.write(fd, filt.encode()); os.close(fd)
        args = ["-c", "-f", tmp]
    g = run(BJQ, args, "null", GT_TIMEOUT)
    l = run(SAJQ, args, "null", SA_TIMEOUT)
    a = run(SAJQ_ASM, args, "null", SA_TIMEOUT)
    if tmp:
        os.unlink(tmp)
    def cls(x):
        if x["sig"]:
            return "CRASH sig%d" % x["sig"]
        if x["rc"] == "TIMEOUT":
            return "TIMEOUT"
        if g["rc"] == "TIMEOUT":
            if model is not None:
                exp = model
                sha = hashlib.sha256(exp).hexdigest()[:16]
                if x["rc"] == 0 and x["out_sha"] == sha and x["out_len"] == len(exp):
                    return "MODEL-MATCH"
                if x["rc"] == 5 and "recursion limit exceeded" in x["err"]:
                    return "GUARD-RC5(GT-SLOW)"
                return "DIFF-vs-model"
            if x["rc"] == 5 and "recursion limit exceeded" in x["err"]:
                return "GUARD-RC5(GT-SLOW)"
            return "GT-SLOW-unjudged"
        if x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"] and x["out_len"] == g["out_len"] and norm(x["err"]) == norm(g["err"]):
            return "MATCH"
        if x["rc"] == 5 and "recursion limit exceeded" in x["err"]:
            return "GUARD-RC5(GT-accepts)" if g["rc"] == 0 else "GUARD-RC5(GT-rejects)"
        return "DIFF"
    print(json.dumps({"cell": name, "llvm": cls(l), "asm": cls(a),
                      "gt_rc": g["rc"], "l_rc": l["rc"], "a_rc": a["rc"],
                      "gt_out": g["out_head"], "l_out": l["out_head"], "a_out": a["out_head"],
                      "l_err": l["err"][:80], "a_err": a["err"][:80]}, ensure_ascii=False), flush=True)

def main():
    # eval_seg family
    for n in (5000, 9000, 20000, 50000):
        cell("pathchain-%d" % n, build(n) + "|" + (".[0]" * n))
    cell("pathchain-obj-9000", buildobj(9000) + "|" + (".a" * 9000))
    cell("iterchain-2000", build(2000) + "|" + ("|".join([".[]"] * 2000)))
    cell("compseg-9000", build(9000) + "|" + (".[1-1]" * 9000))
    cell("slicechain-4500", build(4500) + "|" + (".[0:1][0]" * 4500))
    cell("seg-opt-9000", build(9000) + "|" + (".[0]?" * 9000))
    cell("seg-err-deep", build(9000) + "|" + (".[0]" * 9000) + "|.a")
    cell("seg-fanout-wide", "[range(2000)]|.[]|.[]")
    # walk family
    for n in (5000, 9000, 20000):
        cell("walk-%d" % n, build(n) + "|walk(.)|tojson|length", model=("%d\n" % (2 * n + 1)).encode())
    cell("walk-obj-9000", buildobj(9000) + "|walk(.)|tojson|length", model=b"54001\n")
    cell("walkadd-9000", build(9000) + "|walk(if type==\"number\" then .+1 else . end)|[..|select(type==\"number\")]|add")
    cell("walk-wide", "[range(5000)]|walk(.+1)|add")
    cell("walk-err-deep", build(9000) + "|walk(if type==\"number\" then error else . end)")
    # pipe spine
    for n in (5000, 20000, 50000):
        cell("nest-pipe-%d" % n, "1" + ("|.+1" * n))
    for n in (5000, 20000):
        cell("chunked-pipe-%d" % n, "limit(3; 1" + ("|.+1" * n) + ")")
    cell("pipe-gen-5000", "[1,2]" + ("|map(.+1)" * 5000) + "|add")
    cell("pipe-err-mid-5000", "1" + ("|.+1" * 2500) + "|error" + ("|.+1" * 2500))
    # def family heavy shapes
    cell("deftail-4095", "def f: if .>0 then .-1|f else . end; 4095|f")
    cell("defnontail-4095", "def f: if .>0 then (.-1|f)+1 else 0 end; 4095|f")
    cell("defbig6-4095", "def f: if .>0 then . as $a|. as $b|. as $c|. as $d|. as $e|. as $g|($a-1|f) else . end; 4095|f")
    cell("defnestedcall-4095", "def g: .+1; def f: if .>0 then .-1|g|f else . end; 4095|f")
    cell("deftrywrap-4095", "def f: if .>0 then try (.-1|f) catch . else . end; 4095|f")
    cell("defarr-4095", "def f: if .>0 then [.-1|f] else 0 end; 4095|f|tojson|length")
    cell("defobj-4095", "def f: if .>0 then {a:(.-1|f)} else 0 end; 4095|f|tojson|length")
    cell("defcomma-2000", "def f: if .>0 then (.-1|f),(.-1|f) else . end; 12|f")
    # combos: def depth x other families
    cell("def4000-pipe20000", "def f: if .>0 then .-1|f else (1" + ("|.+1" * 20000) + ") end; 4000|f")
    cell("def4000-walk9000", "def f: if .>0 then .-1|f else (%s|walk(.)|tojson|length) end; 4000|f" % build(9000), model=b"18001\n")
    cell("def4000-pathchain9000", "def f: if .>0 then .-1|f else (%s|%s) end; 4000|f" % (build(9000), ".[0]" * 9000))
    cell("walk-defcall-9000", build(9000) + "|walk(if type==\"number\" then (def g: .+1; g) else . end)|tojson|length", model=b"18001\n")
    print(json.dumps({"PRICE_DONE": True}), flush=True)

if __name__ == "__main__":
    main()

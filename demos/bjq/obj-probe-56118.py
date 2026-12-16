#!/usr/bin/env python3
# muse 56118 obj frame segment probe: GT (bjq) vs sajq llvm/asm.
# Semantic cells compare rc class + stdout bytes + stderr normalized
# (recursion-limit wording folded). Boundary cells pin obj-wrap and
# computed-key defcall thresholds.
import hashlib, os, subprocess, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = {"gt": BJQ, "llvm": os.path.join(HERE, "sajq"), "asm": os.path.join(HERE, "sajq-asm")}

CELLS = [
    ("plain", "{a:1,b:2}", "null"),
    ("cartesian", "{a:(1,2),b:(3,4)}", "null"),
    ("cartesian3", "{a:(1,2),b:(3,4),c:(5,6)}", "null"),
    ("dedupe", "{a:1,a:2}", "null"),
    ("empty-val", "{a:empty}", "null"),
    ("empty-second", "{a:1,b:empty}", "null"),
    ("err-val", "{a:error}", "null"),
    ("err-second", "{a:1,b:error}", "null"),
    ("err-after-gen", "{a:(1,error),b:2}", "null"),
    ("nested", "{a:{b:(1,2)}}", "null"),
    ("nested-cart", "{a:{b:(1,2),c:(3,4)},d:5}", "null"),
    ("computed-key", "{(\"x\",\"y\"):5}", "null"),
    ("computed-key-cart", "{(\"x\",\"y\"):(1,2)}", "null"),
    ("computed-key-nonstring", "{(1,2):5}", "null"),
    ("computed-key-err", "{(error):5}", "null"),
    ("computed-key-empty", "{(empty):5}", "null"),
    ("interp-key", "{\"k\\(.+1)\":.}", "3"),
    ("interp-key-gen", "{\"k\\((1,2))\":0}", "null"),
    ("shorthand", "{a,b}", "{\"a\":1,\"b\":2}"),
    ("def-in-val", "def g: 7; {a:g}", "null"),
    ("def-gen-val", "def g: (1,2); {a:g,b:g}", "null"),
    ("def-in-key", "def g: \"k\"; {(g):1}", "null"),
    ("obj-in-arr", "[{a:(1,2)}]", "null"),
    ("obj-pipe", "{a:1}|.a", "null"),
    ("obj-merge", "{a:1}+{b:2}", "null"),
    ("obj-deep-rec", "def f: if .>0 then {a:(.-1|f)}|.a else . end; 50|f", "null"),
    ("obj-key-rec", "def f: if .>0 then {((.-1|f|tostring)):1}|keys[0]|tonumber else . end; 50|f", "null"),
    ("obj-val-err-deep", "def f: if .>0 then {a:(.-1|f)}|.a else error end; 30|f", "null"),
    ("obj-try", "try {a:error} catch .", "null"),
    ("obj-limit", "limit(2;{a:(1,2,3)})", "null"),
    ("obj-first", "first({a:(1,2)})", "null"),
    ("obj-empty-obj", "{}", "null"),
    ("obj-many-pairs", "{a:1,b:2,c:3,d:4,e:5,f:6,g:7,h:8}", "null"),
    ("obj-str-esc", "{\"a\\nb\":1}", "null"),
    ("obj-val-obj-err", "{a:{b:error}}", "null"),
    ("obj-comma-out", "({a:1},{b:2})", "null"),
    ("obj-if", "if true then {a:1} else {b:2} end", "null"),
    ("obj-bind", ". as $x | {a:$x}", "9"),
    ("obj-reduce", "reduce (1,2,3) as $i ({}; . + {a:$i})", "null"),
    ("obj-walk", "{a:{b:1}}|walk(if type==\"number\" then .+1 else . end)", "null"),
]

BOUNDARY = {
    "obj-wrap": "def f: if .>0 then {a:(.-1|f)}|.a else . end; %d|f",
    "obj-key-wrap": "def f: if .>0 then {((.-1|f|tostring)):1}|keys[0]|tonumber else . end; %d|f",
    "obj-two-pair": "def f: if .>0 then {a:(.-1|f),b:0}|.a else . end; %d|f",
    "obj-nested-wrap": "def f: if .>0 then {a:{b:(.-1|f)}}|.a.b else . end; %d|f",
}

def run(binpath, filt, inp):
    try:
        p = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=30)
        err = p.stderr.decode(errors="replace").strip()
        if "recursion" in err or "stack" in err.lower():
            err = "RECURSION-LIMIT"
        return (p.returncode, p.stdout, err[:80])
    except subprocess.TimeoutExpired:
        return ("TIMEOUT", b"", "timeout")

def main():
    fails = []
    for name, filt, inp in CELLS:
        gt = run(BINS["gt"], filt, inp)
        for be in ("llvm", "asm"):
            r = run(BINS[be], filt, inp)
            ok = (r[0] == 0) == (gt[0] == 0) and r[1] == gt[1]
            if gt[0] != 0:
                ok = ok and r[0] != 0
            if not ok:
                fails.append((name, be, gt, r))
                print("FAIL", name, be, "gt=", gt[0], gt[1][:60], gt[2], "| sajq=", r[0], r[1][:60], r[2])
    print("semantic cells:", len(CELLS), "fails:", len(fails))
    for name, tmpl in BOUNDARY.items():
        def ok(binpath, n):
            rc, out, err = run(binpath, tmpl % n, "null")
            return rc == 0 and out.strip() == b"0"
        res = {}
        for be in ("gt", "llvm", "asm"):
            lo, hi = 1, 20000
            if ok(BINS[be], hi):
                res[be] = ">20000"
                continue
            while lo + 1 < hi:
                mid = (lo + hi) // 2
                if ok(BINS[be], mid):
                    lo = mid
                else:
                    hi = mid
            res[be] = lo
        match = res["gt"] == res["llvm"] == res["asm"]
        print("boundary", name, res, "MATCH" if match else "DIFF")
        if not match:
            fails.append((name, "boundary", res, None))
    print("TOTAL fails:", len(fails))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

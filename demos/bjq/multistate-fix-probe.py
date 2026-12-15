#!/usr/bin/env python3
"""54553 multistate fix probes: reduce/foreach per-init chains, UPDATE last-output
state, empty-output null state, foreach per-output emission.
Oracle: bjq exact rc+stdout (muse 53448 atomic model)."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", str(ROOT / "sajq")), ("asm", str(ROOT / "sajq-asm"))]
def run(b, f, inp):
    p = subprocess.run([b, "-c", f], input=inp.encode(), capture_output=True)
    return p.returncode, p.stdout
CASES = [
 ("reduce-update-multi", "reduce .[] as $x (0; .+$x, .+100)", "[1,2]"),
 ("reduce-init-multi", "reduce .[] as $x (0,10; .+$x)", "[1,2]"),
 ("reduce-init-update-multi", "reduce .[] as $x (0,10; .+$x, .+100)", "[1,2]"),
 ("reduce-update-empty", "reduce .[] as $x (0; empty)", "[1,2]"),
 ("reduce-update-empty-mid", "reduce .[] as $x (0; if $x==2 then empty else .+$x end)", "[1,2,3]"),
 ("reduce-init-empty", "reduce .[] as $x (empty; .+$x)", "[1,2]"),
 ("foreach-update-multi", "[foreach .[] as $x (0; .+$x, .+100)]", "[1,2]"),
 ("foreach-init-multi", "[foreach .[] as $x (0,10; .+$x)]", "[1,2]"),
 ("foreach-extract-multi", "[foreach .[] as $x (0; .+$x; ., .+1000)]", "[1,2]"),
 ("reduce-gen-multi", "reduce (.[] , 10) as $x (0; .+$x)", "[1,2]"),
 ("reduce-update-3out", "reduce .[] as $x (0; .+$x, .+10, .+100)", "[1,2]"),
 ("foreach-update-empty-mid", "[foreach .[] as $x (0; if $x==2 then empty else .+$x end)]", "[1,2,3]"),
 ("reduce-update-out-then-empty", "reduce .[] as $x (0; .+$x, empty)", "[1,2]"),
 ("reduce-update-empty-then-out", "reduce .[] as $x (0; empty, .+100)", "[1,2]"),
 ("reduce-update-empty-empty", "reduce .[] as $x (0; empty, empty)", "[1,2]"),
 ("reduce-update-null-explicit", "reduce .[] as $x (0; null)", "[1,2]"),
 ("foreach-update-3out", "[foreach .[] as $x (0; .+$x, .+10, .+100)]", "[1,2]"),
 ("foreach-extract-empty", "[foreach .[] as $x (0; .+$x; empty)]", "[1,2]"),
 ("foreach-extract-update-multi", "[foreach .[] as $x (0; .+$x, .+100; .+1000)]", "[1,2]"),
 ("foreach-init-update-multi", "[foreach .[] as $x (0,10; .+$x, .+100)]", "[1,2]"),
 ("reduce-gen-empty-init-multi", "reduce .[] as $x (0,10; .+$x)", "[]"),
 ("foreach-gen-empty", "[foreach .[] as $x (0; .+$x)]", "[]"),
 ("reduce-update-array-state", "reduce .[] as $x ([]; .+[$x], .+[99])", "[1,2]"),
 ("reduce-update-obj-state", "reduce .[] as $x ({}; .+{a:$x}, .+{b:1})", "[1,2]"),
 ("reduce-destructure-multi", "reduce .[] as {$a} (0; .+$a, .+100)", "[{\"a\":1},{\"a\":2}]"),
 ("reduce-nested-multi", "reduce .[] as $x (0; . + (reduce [1,2][] as $y (0; .+$y, .+10)))", "[10,20]"),
 ("reduce-in-collect-multi", "[reduce .[] as $x (0; .+$x, .+100)]", "[1,2]"),
 ("foreach-top-multi", "foreach .[] as $x (0; .+$x, .+100)", "[1,2]"),
 ("reduce-error-mid", "reduce .[] as $x (0; if $x==3 then error else .+$x end)", "[1,2,3,4]"),
 ("reduce-error-chain2", "reduce .[] as $x (0,10; if .==10 and $x==1 then error else .+$x end)", "[1,2]"),
 ("foreach-error-mid", "foreach .[] as $x (0; if $x==3 then error else .+$x end)", "[1,2,3,4]"),
 ("foreach-error-collect", "[foreach .[] as $x (0; if $x==3 then error else .+$x end)]", "[1,2,3,4]"),
 ("foreach-error-chain2", "[foreach .[] as $x (0,10; if .==10 and $x==1 then error else .+$x end)]", "[1,2]"),
 ("foreach-extract-error", "[foreach .[] as $x (0; .+$x; if .==3 then error else . end)]", "[1,2,3]"),
 ("reduce-update-multi-error-later", "reduce .[] as $x (0; if $x==3 then error else .+$x, .+100 end)", "[1,2,3]"),
 ("reduce-try-multi", "try (reduce .[] as $x (0; if $x==2 then error else .+$x, .+100 end)) catch 99", "[1,2,3]"),
 ("first-reduce-multi", "first(reduce .[] as $x (0; .+$x, .+100))", "[1,2]"),
 ("first-foreach-init-multi", "first(foreach .[] as $x (0,10; .+$x))", "[1,2]"),
 ("limit-foreach-multi", "[limit(3; foreach .[] as $x (0; .+$x, .+100))]", "[1,2]"),
 ("limit-foreach-init-multi", "[limit(3; foreach .[] as $x (0,10; .+$x))]", "[1,2]"),
 ("limit-foreach-empty-mid", "[limit(5; foreach .[] as $x (0; if $x==2 then empty else .+$x end))]", "[1,2,3]"),
 ("first-reduce-empty", "first(reduce .[] as $x (0; empty))", "[1,2]"),
 ("limit-reduce-init-multi", "[limit(1; reduce .[] as $x (0,10; .+$x))]", "[1,2]"),
 ("reduce-update-string-state", "reduce .[] as $x (\"\"; .+$x, .+\"z\")", "[\"a\",\"b\"]"),
 ("foreach-extract-state-identity", "[foreach .[] as $x (0; .+$x, .+100; .)]", "[1,2]"),
 ("reduce-single-normal", "reduce .[] as $x (0; .+$x)", "[1,2,3]"),
 ("foreach-single-normal", "[foreach .[] as $x (0; .+$x)]", "[1,2,3]"),
 ("reduce-gen-bind-multi", "reduce (.[] as $y | $y*2) as $x (0; .+$x, .+100)", "[1,2]"),
 ("reduce-update-def-multi", "reduce .[] as $x (0; def f: $x; .+f, .+100)", "[1,2]"),
 ("foreach-error-chain2-top", "foreach .[] as $x (0,10; if .==10 and $x==1 then error else .+$x end)", "[1,2]"),
 ("reduce-generr-init-empty", "reduce (error) as $x (empty; .+$x)", "[1,2]"),
 ("reduce-generr", "reduce (error) as $x (0; .+$x)", "[1,2]"),
 ("first-reduce-generr-init-empty", "first(reduce (error) as $x (empty; .+$x))", "[1,2]"),
 ("limit-foreach-generr", "[limit(2; foreach (error) as $x (0; .+$x))]", "[1,2]"),
 ("foreach-update-multi-top-empty", "foreach .[] as $x (0; .+$x, empty)", "[1,2]"),
 ("reduce-update-last-is-state", "reduce .[] as $x (0; ., .+$x)", "[1,2]"),
 ("reduce-init-3chains", "reduce .[] as $x (0,10,100; .+$x, .+1000)", "[1]"),
 ("foreach-init-3chains", "[foreach .[] as $x (0,10,100; .+$x)]", "[1,2]"),
]
fails = []
total = 0
for name, f, inp in CASES:
    brc, bout = run(BJQ, f, inp)
    for bn, b in BINS:
        total += 1
        src, sout = run(b, f, inp)
        ok = (src == brc and sout == bout)
        print("%s %s %s rc=%d bjq_rc=%d out=%s bjq=%s" % (name, bn, "OK" if ok else "DIFF", src, brc, sout[:70], bout[:70]))
        if not ok:
            fails.append((name, bn, brc, bout[:120], src, sout[:120]))
print("cells=%d fails=%d" % (total, len(fails)))
for t in fails:
    print(t)
sys.exit(1 if fails else 0)

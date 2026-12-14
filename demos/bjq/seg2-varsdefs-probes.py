#!/usr/bin/env python3
"""Segment-two step1 acceptance: 50 GT-pin cells + counterexample extras.
Expectations live from bjq 0.1.1 (tier GT); jq recorded for divergence notes."""
import subprocess, os
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
JQ = os.environ.get("JQ_BIN", "jq")
J = "{\"a\":1,\"b\":[1,2,3],\"c\":{\"d\":\"x\",\"e\":[7,8]},\"s\":\"hi\",\"n\":null}"
EXTRA = [
 ("x-capture-env", ".a as  | def f: ; .b[0] as  | f", J),
 ("x-capture-gen", ".b[] as  | def f:  * 2; f", J),
 ("x-dollar-gen", "def f():  + 100; f(.b[])", J),
 ("x-filter-gen-multi", "def f(g): g, g; f(.b[])", J),
 ("x-var-postfix", ".b as  | [1] + [-1]", J),
 ("x-var-field", ".c as  | .d", J),
 ("x-objcons-dollar", ".a as  | {}", J),
 ("x-objcons-dollar-unbound", "{}", J),
 ("x-def-in-arrcons", "[def f: .a; f, f]", J),
 ("x-def-in-paren", "(.a | def f: . + 1; f)", J),
 ("x-as-in-objval", "{v: (.b[] as  | )}", J),
 ("x-reduce-pattern", "reduce .b[] as [] (0; . + )", "[ [1],[2] ]"),
 ("x-reduce-init-var", "reduce .b[] as  (; .)", J),
 ("x-reduce-multi-state", "reduce .b[] as  (0; . + , .)", J),
 ("x-foreach-dollar-extract", "foreach .b[] as  (0; . + ; [, .])", J),
 ("x-def-param-leak", "def f(g): g; f(.a) | g", J),
 ("x-def-dollar-leak", "def f(): ; f(1) | ", J),
 ("x-nested-def-capture", "def o: .a as  | def i: ; i; o", J),
 ("x-shadow-param", "def f(): .b[0] as  | ; f(9)", J),
 ("x-as-err-rhs-partial", ".b[] as  | (, error)", J),
 ("x-as-try", "try (.a as {} | ) catch .", J),
 ("x-def-err-try", "def f: .a | .b; try f catch .", J),
 ("x-recurse-deep", "def f: if . <= 0 then 0 else 1 + ((. - 1) | f) end; 50 | f", "null"),
 ("x-mutual", "def e: if . == 0 then true else (. - 1) | o end; def o: if . == 0 then false else (. - 1) | e end; 4 | e", "null"),
 ("x-add-empty", "[] | add", "null"),
 ("x-add-strings", "[\"a\",\"b\"] | add", "null"),
 ("x-add-null-elem", "[1,null,2] | add", "null"),
 ("x-add-nonarr", ".a | add", J),
 ("x-def-add-shadow0", "def add: 99; .b | add", J),
 ("x-pat-null-obj", ".n as {} | ", J),
 ("x-pat-null-arr", ".n as [] | ", J),
 ("x-pat-arr-on-obj", ".c as [] | ", J),
 ("x-pat-deep", ". as {c: {e: [, {}]}} | [, ]", "{\"c\":{\"e\":[7,{\"v\":8}]}}"),
 ("x-as-comma-scope", ".a as  | , ", J),
 ("x-def-comma-scope", "def f: 1; f, f", "null"),
 ("x-var-in-interp", ".a as $x | \"v=\\($x)\"", J),
 ("x-def-in-interp", "def f: .a; \"\\(f)\"", J),
 ("x-reduce-in-def", "def sum: reduce .[] as  (0; . + ); .b | sum", J),
 ("x-foreach-err-mid", "foreach (.b[], error) as  (0; . + )", J),
 ("x-reduce-err-mid", "reduce (.b[], error) as  (0; . + )", J),
]
def run(binp, filt, inp):
    p = subprocess.run([binp, "-c", filt], input=inp, capture_output=True, text=True, timeout=20)
    return p.returncode, p.stdout.strip()
def main():
    from importlib import util
    spec = util.spec_from_file_location("gt", "vars-defs-gtprobes.py")
    gt = util.module_from_spec(spec); spec.loader.exec_module(gt)
    cells = list(gt.CELLS) + EXTRA
    for binp in ["./sajq", "./sajq-asm"]:
        bad = []
        for name, filt, inp in cells:
            b = run(BJQ, filt, inp)
            s = run(binp, filt, inp)
            if s != b:
                bad.append((name, b, s, run(JQ, filt, inp)))
        print(binp, "cells", len(cells), "vs-bjq-diff", len(bad))
        for name, b, s, j in bad:
            print(" DIFF", name, "bjq=", b, "sajq=", s, "jq=", j)
if __name__ == "__main__":
    main()

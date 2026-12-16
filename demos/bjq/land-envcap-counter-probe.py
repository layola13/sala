#!/usr/bin/env python3
"""54353 envcap counterexample probes: env count rewind must not break
closure capture, shadowing restore, error paths, or multi-state reduce.
Oracle: bjq exact rc+stdout (muse 53448 atomic model)."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", str(ROOT / "sajq")), ("asm", str(ROOT / "sajq-asm"))]

def run(b, f, inp):
    if isinstance(inp, str):
        inp = inp.encode()
    p = subprocess.run([b, "-c", f], input=inp, capture_output=True)
    return p.returncode, p.stdout

SMALL = [
    ("def-capture-loopvar", ".[] as $x | def f: $x; [f, f]", "[1,2,3]"),
    ("closure-param-capture", "def apply(g): g; .[] as $x | apply($x)", "[1,2,3]"),
    ("closure-param-twice", "def apply(g): [g, g]; .[] as $x | apply($x+1)", "[1,2,3]"),
    ("def-in-reduce-update", "reduce .[] as $x (0; def f: $x; . + f + f)", "[1,2,3,4]"),
    ("dollar-param-each", "def f($a): $a*2; [.[] | f(.)]", "[1,2,3]"),
    ("shadow-nested", ".[] as $x | .[] as $x | $x", "[1,2]"),
    ("shadow-restore", ".[] as $x | ([.[] as $x | $x] | add) + $x", "[10,20]"),
    ("def-capture-outer", "5 as $y | def f: $y; [.[] as $x | f + $x]", "[1,2]"),
    ("recursive-dollar", "def f($n): if $n<=0 then 0 else $n + f($n-1) end; f(100)", "null"),
    ("reduce-multistate", "reduce .[] as $x (0; .+$x, .+100)", "[1,2]"),
    ("foreach-extract", "[foreach .[] as $x (0; .+$x; [$x, .])]", "[1,2,3]"),
    ("reduce-error-mid", "reduce .[] as $x (0; if $x==3 then error else .+$x end)", "[1,2,3,4]"),
    ("reduce-try-recover", "reduce .[] as $x (0; try (if $x==2 then error else .+$x end) catch 100)", "[1,2,3]"),
    ("destructure-nested", ".[] as {$a, b: [$c, {$d}]} | $a+$c+$d", '[{"a":1,"b":[2,{"d":3}]}]'),
    ("generator-with-bind", "reduce (.[] as $y | $y*2) as $x (0; .+$x)", "[1,2,3]"),
    ("dollar-generator-arg", "def f($a): [$a]; f(.[])", "[1,2,3]"),
    ("closure-two-levels", "def g(h): h; def f(g2): g(g2); 7 as $v | f($v)", "null"),
    ("first-reduce", "first(reduce .[] as $x (0; .+$x))", "[1,2,3]"),
    ("limit-foreach", "[limit(2; foreach .[] as $x (0; .+$x))]", "[1,2,3,4]"),
    ("as-error-restore", "try (.[] as $x | if $x==2 then error else $x end) catch 99", "[1,2,3]"),
    ("def-after-error-scope", "(try (1 as $x | error) catch 0) + (2 as $x | $x)", "null"),
    ("multi-param-mixed", "def f($a; g): [$a, g]; 3 as $v | f(10; $v+1)", "null"),
    ("reduce-init-bind", "reduce .[] as $x (1 as $s | $s; .+$x)", "[1,2,3]"),
    ("nested-reduce-small", "reduce .[] as $x (0; . + (reduce [1,2,3][] as $y (0; .+$y)))", "[10,20]"),
]

INTS500 = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
INTS200 = json.dumps([123456 + (i % 1000) for i in range(200000)]).encode()
LARGE = [
    ("def-capture-scale", "[.[] as $x | def f: $x; f] | add", INTS500),
    ("closure-scale", "def apply(g): g; [.[] as $x | apply($x)] | add", INTS500),
    ("cumulative-3reduce", "(reduce .[] as $x (0; .+$x)) + (reduce .[] as $x (0; .+$x)) + (reduce .[] as $x (0; .+$x))", INTS200),
    ("dollar-generator-scale", "def f($a): $a; [f(.[])] | length", INTS500),
    ("shadow-scale", "[.[] as $x | ([[1,2,3][] as $x | $x] | add) + $x] | add", INTS200),
]

fails = []
total = 0
for name, f, inp in SMALL + LARGE:
    brc, bout = run(BJQ, f, inp)
    for bn, b in BINS:
        total += 1
        src, sout = run(b, f, inp)
        ok = (src == brc and sout == bout)
        print("%s %s %s rc=%d bjq_rc=%d out=%s" % (name, bn, "OK" if ok else "DIFF", src, brc, sout[:60]))
        if not ok:
            fails.append((name, bn, brc, bout[:120], src, sout[:120]))
print("cells=%d fails=%d" % (total, len(fails)))
for t in fails:
    print(t)
sys.exit(1 if fails else 0)

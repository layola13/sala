#!/usr/bin/env python3
"""GT pinning probes for sajq segment-two step 1: vars/defs/reduce/foreach.

Runs each cell against jq-1.7 and bjq 0.1.1 (both GT), records rc/stdout/
stderr verbatim, flags GT-vs-GT divergences. Expectations come from the
GT binaries live, never from sajq behavior. Counterexample families:
silent-accept candidates (unbound var, arity mismatch), mistranslation
candidates (generator binding, filter-param input context, shadowing),
false-rejection candidates (alt patterns, nested destructuring).
"""
import subprocess, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
JQ = os.environ.get("JQ_BIN", "jq")
J = '{"a":1,"b":[1,2,3],"c":{"d":"x","e":[7,8]},"s":"hi","n":null}'
CELLS = [
 ("as-var", ".a as $x | $x + 1", J),
 ("as-identity", ". as $root | $root.c.d", J),
 ("as-gen", ".b[] as $x | $x * 10", J),
 ("as-gen-empty", ".zz[]? as $x | $x", J),
 ("as-gen-obj", ".b[] as $x | {v: $x, orig: .a}", J),
 ("as-shadow", ".a as $x | .b[0] as $x | $x", J),
 ("as-scope-after", "(.a as $x | $x), $x", J),
 ("as-unbound", "$y + 1", J),
 ("as-use-before", "$x | .a as $x | $x", J),
 ("as-in-arrcons", "[.b[] as $x | $x + 100]", J),
 ("as-expr-lhs", "(.a + .b[0]) as $x | $x", J),
 ("as-err-lhs", "(.a | .b) as $x | $x", J),
 ("as-multi", ".a as $x | .b[1] as $y | $x + $y", J),
 ("as-dollar-name", ".a as $_x1 | $_x1", J),
 ("destr-obj", ".c as {$d} | $d", J),
 ("destr-rename", ".c as {d: $v} | $v", J),
 ("destr-missing", ".c as {$zz} | $zz", J),
 ("destr-arr", ".b as [$p, $q] | $p + $q", J),
 ("destr-arr-short", ".b as [$p, $q, $r, $s] | [$p, $q, $r, $s]", J),
 ("destr-nested", ". as {c: {$d}} | $d", J),
 ("destr-nested-arr", ".c as {e: [$u, $v]} | $u + $v", J),
 ("destr-nonobj", ".a as {$d} | $d", J),
 ("destr-alt", ".c as {$d} ?// {$e} | [$d, $e]", J),
 ("destr-alt2", ". as {$d} ?// [$d] | $d", "[5]"),
 ("destr-alt3", ". as {$d} ?// [$d] | $d", '{"d":9}'),
 ("destr-strkey", '.c as {"d": $v} | $v', J),
 ("def-simple", "def inc: . + 1; .a | inc", J),
 ("def-chain", "def inc: . + 1; def dbl: . * 2; .a | inc | dbl", J),
 ("def-use-before", "inc | def inc: . + 1; .", J),
 ("def-param-filter", "def add(f): . + f; .a | add(.b[0])", J),
 ("def-param-inputctx", "def wrap(f): {in: ., out: f}; .c | wrap(.d)", J),
 ("def-param-dollar", "def addv($v): . + $v; .a | addv(10)", J),
 ("def-param-dollar-expr", "def addv($v): . + $v; .a | addv(.b[1])", J),
 ("def-2param", "def m(f; g): f + g; m(.a; .b[0])", J),
 ("def-arity-mismatch", "def add(f): . + f; .a | add", J),
 ("def-arity-extra", "def inc: . + 1; .a | inc(2)", J),
 ("def-recurse", "def f: if . <= 1 then 1 else . * ((. - 1) | f) end; 5 | f", "null"),
 ("def-shadow-builtin", "def not: 42; .n | not", J),
 ("def-redefine", "def f: 1; def f: 2; f", "null"),
 ("def-local-var", "def f: .a as $x | $x * 2; f", J),
 ("def-var-leak", "def f: .a as $x | $x; f | $x", J),
 ("def-gen-param", "def each(f): .b[] | f; each(. + 1)", J),
 ("def-empty-gen", "def e: empty; e", J),
 ("def-in-def", "def outer: def inner: . + 1; inner; .a | outer", J),
 ("reduce-basic", "reduce .b[] as $x (0; . + $x)", J),
 ("reduce-obj", "reduce .b[] as $x ({}; . + {k: $x})", J),
 ("reduce-empty", "reduce .zz[]? as $x (0; . + $x)", J),
 ("foreach-basic", "foreach .b[] as $x (0; . + $x)", J),
 ("foreach-extract", "foreach .b[] as $x (0; . + $x; . * 10)", J),
 ("foreach-empty", "foreach .zz[]? as $x (0; . + $x)", J),
]
def run(binpath, filt, inp):
    p = subprocess.run([binpath, "-c", filt], input=inp, capture_output=True, text=True, timeout=20)
    return p.returncode, p.stdout.strip(), p.stderr.strip()
def main():
    out = []
    div = 0
    for name, filt, inp in CELLS:
        jrc, jout, jerr = run(JQ, filt, inp)
        brc, bout, berr = run(BJQ, filt, inp)
        same = (jrc == brc and jout == bout)
        if not same: div += 1
        out.append(f"## {name}\nfilter: {filt}\ninput: {inp}\n"
                   f"jq rc={jrc} out={jout!r} err={jerr[:200]!r}\n"
                   f"bjq rc={brc} out={bout!r} err={berr[:200]!r}\n"
                   f"GT-agree: {same}\n")
    out.append(f"TOTAL cells={len(CELLS)} GT-divergent={div}")
    print("\n".join(out))
if __name__ == "__main__":
    main()

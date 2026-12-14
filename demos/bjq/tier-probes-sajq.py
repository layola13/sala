#!/usr/bin/env python3
"""sajq tier determination: differential probes vs bjq (GT) and jq.

Each cell: (name, argv_filter_and_flags, stdin). Expectations are produced
live by bjq/jq each run, never copied from sajq behavior.
Classification per sajq binary vs bjq:
  MATCH / OUT-DIFF / RC-DIFF / MISSING(sajq err, bjq ok) /
  SILENT-ACCEPT(sajq ok, bjq err) / STDERR-DIFF
"""
import subprocess, sys

import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def _find_bjq():
    env = os.environ.get("BJQ_BIN")
    if env:
        return env
    for cand in (ROOT / "bin" / "bjq", ROOT.parent / "bin" / "bjq"):
        if cand.exists():
            return str(cand)
    return "bjq"
BJQ = _find_bjq()
JQ = os.environ.get("JQ_BIN", "jq")
SAJQ_L = str(ROOT / "sajq")
SAJQ_A = str(ROOT / "sajq-asm")

J = '{"a":1,"b":[1,2,3],"c":{"d":"x"},"s":"Hello World","n":null,"t":true,"f":false,"num":3.5}'
ARR = '[3,1,2,{"k":2},{"k":1},"a","b",null,true]'
ND = '{"id":1,"v":10}\n{"id":2,"v":20}\n{"id":3,"v":5}\n'

CELLS = [
 # core filters
 ("identity", ["."], J), ("field", [".a"], J), ("field-missing", [".zz"], J),
 ("field-opt", [".zz?"], J), ("nested", [".c.d"], J), ("index", [".b[1]"], J),
 ("index-neg", [".b[-1]"], J), ("slice", [".b[1:3]"], J), ("slice-open", [".b[:2]"], J),
 ("iterate", [".b[]"], J), ("iterate-opt", [".zz[]?"], J), ("recurse", [".."], '{"a":{"b":1}}'),
 ("pipe", [".b | .[0]"], J), ("comma", [".a, .s"], J), ("parens", ["(.a + 1) * 2"], J),
 ("obj-cons", ["{x: .a, y: .b[0]}"], J), ("obj-cons-shorthand", ["{a, s}"], J),
 ("arr-cons", ["[.b[] | . + 1]"], J), ("str-interp", ['"v=\\(.a)"'], J),
 ("str-interp-expr", ['"v=\\(.a + 2)"'], J),
 # operators
 ("add", [".a + 2"], J), ("add-str", [".s + \"!\""], J), ("add-arr", [".b + [4]"], J),
 ("add-obj", [".c + {e: 9}"], J), ("sub", [".a - 2"], J), ("sub-arr", [".b - [2]"], J),
 ("mul", [".num * 2"], J), ("mul-obj", ["{a:1} * {b:2}"], J), ("div", [".a / 4"], J),
 ("mod", ["10 % 3"], "null"), ("eq", [".a == 1"], J), ("ne", [".a != 1"], J),
 ("lt", [".a < 2"], J), ("gt-str-num", ['"a" > 1'], "null"), ("le", [".a <= 1"], J),
 ("ge", [".a >= 2"], J), ("and", [".t and .f"], J), ("or", [".t or .f"], J),
 ("not", [".f | not"], J), ("alt", [".n // \"dflt\""], J), ("alt-false", [".f // 9"], J),
 ("neg", ["-.a"], J), ("optional-err", ["(.a | .b)?"], J),
 # control
 ("if", ["if .a > 0 then \"pos\" else \"neg\" end"], J),
 ("if-elif", ["if .a == 1 then 1 elif .a == 2 then 2 else 3 end"], J),
 ("try", ["try (.a | .b) catch \"err\""], J), ("try-nocatch", ["try error"], "null"),
 ("error-msg", ['error("boom")'], "null"), ("select", ["select(.a == 1)"], J),
 ("select-false", ["select(.a == 2)"], J),
 # variables / defs / reduce / foreach
 ("as-var", [".a as $x | $x + 1"], J), ("as-destr", [".c as {$d} | $d"], J),
 ("def-simple", ["def inc: . + 1; .a | inc"], J),
 ("def-param", ["def add(f): . + f; .a | add(10)"], J),
 ("def-2param", ["def f(g; h): g + h; f(1; 2)"], "null"),
 ("reduce", ["reduce .b[] as $i (0; . + $i)"], J),
 ("foreach", ["foreach .b[] as $i (0; . + $i)"], J),
 ("foreach-extract", ["foreach .b[] as $i (0; . + $i; .) "], J),
 # assignment family
 ("assign", [".a = 5"], J), ("assign-expr", [".a = .a + 1"], J),
 ("assign-select", ["select(.a = 1)"], J), ("update", [".a |= . + 1"], J),
 ("update-plus", [".a += 10"], J), ("update-minus", [".a -= 1"], J),
 ("update-mul", [".a *= 3"], J), ("update-div", [".a /= 2"], J),
 ("update-mod", [".a %= 2"], J), ("update-alt", [".n //= 7"], J),
 ("assign-nested", [".c.d = \"y\""], J), ("assign-new", [".new = 1"], J),
 ("update-iter", [".b[] |= . * 2"], J), ("del", ["del(.s)"], J),
 ("del-nested", ["del(.c.d)"], J), ("del-idx", ["del(.b[0])"], J),
 # builtins: type/length/keys
 ("type", [".b | type"], J), ("length-str", [".s | length"], J),
 ("length-arr", [".b | length"], J), ("length-obj", [".c | length"], J),
 ("length-null", [".n | length"], J), ("length-num", [".num | length"], J),
 ("keys", ["keys"], J), ("keys-unsorted", ["keys_unsorted"], J),
 ("has", ['has("a")'], J), ("contains", ['contains({"c":{}})'], J),
 ("inside", ['"ell" | inside("hello")'], "null"),
 ("utf8bytelength", [".s | utf8bytelength"], J),
 # array/object ops
 ("map", [".b | map(. + 1)"], J), ("map-values", [".c | map_values(. + \"!\")"], J),
 ("select-arr", [".b | map(select(. > 1))"], J), ("sort", ["sort"], ARR),
 ("sort-by", ["sort_by(.k // 0)"], ARR), ("group-by", ["group_by(.k // 0)"], ARR),
 ("unique", ["unique"], "[1,1,2,2,3]"), ("unique-by", ["unique_by(.k // 0)"], ARR),
 ("min", ["min"], ARR), ("max", ["max"], ARR), ("min-by", ["min_by(.k // 0)"], ARR),
 ("reverse", [".b | reverse"], J), ("add-builtin", [".b | add"], J),
 ("any", ["[.t, .f] | any"], J), ("all", ["[.t, .f] | all"], J),
 ("flatten", ["flatten"], "[[1,[2]],3]"), ("flatten1", ["flatten(1)"], "[[1,[2]],3]"),
 ("range", ["range(3)"], "null"), ("range2", ["range(1; 4)"], "null"),
 ("range3", ["range(0; 10; 3)"], "null"), ("transpose", ["transpose"], "[[1,2],[3]]"),
 ("combinations", ["combinations"], "[[1,2],[\"a\"]]"),
 ("to-entries", [".c | to_entries"], J), ("from-entries", ["from_entries"], '[{"key":"a","value":1}]'),
 ("with-entries", [".c | with_entries(.value += \"!\")"], J),
 ("walk", ["walk(if type == \"number\" then . + 1 else . end)"], J),
 ("recurse-fn", ["recurse"], '{"a":{"b":1}}'),
 ("limit", ["limit(2; range(10))"], "null"), ("first", ["first(range(5))"], "null"),
 ("last", ["last(range(5))"], "null"), ("nth", ["nth(2; range(5))"], "null"),
 ("isempty", ["isempty(empty)"], "null"), ("empty", ["empty"], J),
 ("repeat-limit", ["limit(3; repeat(1))"], "null"),
 ("while", ["while(. < 3; . + 1)"], "0"), ("until", ["until(. >= 3; . + 1)"], "0"),
 ("recurse-while", ["recurse(if . < 3 then . + 1 else empty end)"], "0"),
 # type filters
 ("numbers", ["numbers"], ARR), ("strings", ["strings"], ARR),
 ("arrays", ["arrays"], ARR), ("objects", ["objects"], ARR),
 ("booleans", ["booleans"], ARR), ("nulls", ["nulls"], ARR),
 ("values", ["values"], ARR), ("scalars", ["scalars"], ARR),
 ("iterables", ["iterables"], ARR), ("select-type", [".[] | numbers"], ARR),
 # math
 ("floor", ["floor"], "3.7"), ("ceil", ["ceil"], "3.2"), ("round", ["round"], "3.5"),
 ("sqrt", ["sqrt"], "16"), ("pow", ["pow(2; 10)"], "null"), ("log", ["log"], "10"),
 ("exp", ["exp"], "1"), ("fabs", ["fabs"], "-2.5"), ("tostring", [".a | tostring"], J),
 ("tonumber", ['"42" | tonumber'], "null"), ("tonumber-err", ['"x" | tonumber'], "null"),
 # strings
 ("ascii-down", [".s | ascii_downcase"], J), ("ascii-up", [".s | ascii_upcase"], J),
 ("split", [".s | split(\" \")"], J), ("join", ['["a","b"] | join("-")'], "null"),
 ("startswith", [".s | startswith(\"He\")"], J), ("endswith", [".s | endswith(\"ld\")"], J),
 ("ltrimstr", [".s | ltrimstr(\"Hello \")"], J), ("rtrimstr", [".s | rtrimstr(\" World\")"], J),
 ("explode", ['"ab" | explode'], "null"), ("implode", ["[97,98] | implode"], "null"),
 ("tojson", [".c | tojson"], J), ("fromjson", ['"{\\"a\\":1}" | fromjson'], "null"),
 ("text-format", ["@text"], J), ("json-format", ["@json"], J),
 ("csv-format", ["@csv"], '[1,"a",true,null]'), ("tsv-format", ["@tsv"], '[1,"a"]'),
 ("base64", ['"hi" | @base64'], "null"), ("base64d", ['"aGk=" | @base64d'], "null"),
 ("uri", ['"a b" | @uri'], "null"), ("html", ['"<b>" | @html'], "null"),
 ("sh-format", ["@sh"], '["a b", 1]'),
 # regex
 ("test-re", [".s | test(\"^He\")"], J), ("match-re", [".s | match(\"[0-9]+\")"], '"a123b"'),
 ("capture", ['capture("(?<x>[0-9]+)")'], '"a123b"'),
 ("sub", ['sub("[0-9]+"; "N")'], '"a123b"'), ("gsub", ['gsub("[0-9]"; "N")'], '"a1b2"'),
 ("scan", ['scan("[0-9]+")'], '"a1b22c333"'), ("splits", ['splits("[0-9]+")'], '"a1b2"'),
 ("test-flags", ['test("he"; "i")'], '"Hello"'),
 ("sub-named", ['sub("(?<x>[0-9]+)"; "<\\(.x)>")'], '"a12b"'),
 # bjq documented limits: expect reject (probe acceptance parity)
 ("limit-paths", ["paths"], J), ("limit-getpath", ['getpath(["a"])'], J),
 ("limit-setpath", ['setpath(["a"]; 9)'], J), ("limit-input", ["input"], J),
 ("limit-env", ["$ENV"], J), ("limit-label", ["label $x | 1"], J),
 ("limit-builtins", ["builtins"], J),
 # multi-value / streaming inputs
 ("ndjson", [".id"], ND), ("ndjson-select", ["select(.v > 8) | .id"], ND),
 ("empty-input", ["."], ""), ("ws-input", ["."], "  \n "),
 ("multi-scalars", ["."], "1 2 3"), ("trailing-ws", [".a"], '{"a":1}\n\n'),
 # input errors (silent-accept / false-reject hunting)
 ("bad-json", ["."], "{bad"), ("leading-zero", ["."], "0123"),
 ("trailing-comma", ["."], '{"a":1,}'), ("bare-control", ["."], '"a\x01b"'),
 ("bad-escape", ["."], '"\\q"'), ("lone-surrogate", ["."], '"\\ud83d"'),
 ("deep-100", ["."], "[" * 100 + "1" + "]" * 100),
 ("deep-600", ["."], "[" * 600 + "1" + "]" * 600),
 ("dup-keys", ["."], '{"a":1,"a":2}'), ("big-int", ["."], "123456789012345678901234567890"),
 ("num-exp", ["."], "1e2"), ("num-neg-exp", ["."], "-12.5e2"), ("num-trailzero", ["."], "1.50"),
 ("filter-garbage", [".a @@@"], J), ("filter-unclosed", ["{a: .a"], J),
 ("unknown-fn", ["nosuchfn"], J), ("type-err", [".a | .b"], J),
 ("div-zero", ["1 / 0"], "null"), ("mod-zero", ["1 % 0"], "null"),
 ("index-str", [".s[0]"], J), ("iterate-num", [".a[]"], J),
 # flags
 ("flag-c", ["-c", "."], J), ("flag-r", ["-r", ".s"], J), ("flag-j", ["-j", ".s"], J),
 ("flag-S", ["-S", "."], '{"b":1,"a":2}'), ("flag-s", ["-s", "length"], ND),
 ("flag-s-add", ["-s", "map(.v) | add"], ND), ("flag-R", ["-R", "."], "hello\nworld\n"),
 ("flag-Rs", ["-R", "-s", "."], "hello\nworld\n"), ("flag-n", ["-n", "1 + 2"], ""),
 ("flag-e-true", ["-e", ".t"], J), ("flag-e-false", ["-e", ".f"], J),
 ("flag-e-null", ["-e", ".n"], J), ("flag-M", ["-M", "."], J),
 ("flag-raw0", ["--raw-output0", ".s"], J),
 ("flag-arg", ["--arg", "x", "hi", "$x"], "null"),
 ("flag-argjson", ["--argjson", "x", '{"k":1}', "$x.k"], "null"),
 ("flag-args", ["--args", "$ARGS.positional", "--", "a", "b"], "null"),
 ("flag-jsonargs", ["--jsonargs", "$ARGS.positional", "--", "1", '"s"'], "null"),
 ("flag-stream", ["--stream", "."], J), ("flag-tab", ["--tab", "."], J),
 ("flag-seq", ["--seq", "."], J), ("flag-a", ["-a", "."], J),
 ("flag-C", ["-C", "."], J), ("flag-badflag", ["--nosuchflag", "."], J),
 ("halt", ["halt"], J), ("halt-error", ['halt_error(3)'], '"msg"'),
]

def run(cmd, inp):
    try:
        p = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -99, b"", b"TIMEOUT"

def classify(sajq, bjq):
    src, sout, serr = sajq; brc, bout, berr = bjq
    if src != 0 and brc == 0: return "MISSING"
    if src == 0 and brc != 0: return "SILENT-ACCEPT"
    if src != 0 and brc != 0:
        return "MATCH" if src == brc else "RC-DIFF"
    if sout != bout: return "OUT-DIFF"
    if serr != berr: return "STDERR-DIFF"
    return "MATCH"

def main():
    counts = {"llvm": {}, "asm": {}}
    rows = []
    for name, args, inp in CELLS:
        b = run([BJQ] + args, inp); j = run([JQ] + args, inp)
        sl = run([SAJQ_L] + args, inp); sa = run([SAJQ_A] + args, inp)
        cl = classify(sl, b); ca = classify(sa, b)
        counts["llvm"][cl] = counts["llvm"].get(cl, 0) + 1
        counts["asm"][ca] = counts["asm"].get(ca, 0) + 1
        agree = "bjq=jq" if (b[0] == j[0] and b[1] == j[1]) else "bjq!=jq"
        rows.append((name, cl, ca, agree, sl[0], b[0], j[0]))
        if cl != "MATCH" or ca != "MATCH":
            print(f"{name:22s} llvm={cl:14s} asm={ca:14s} {agree:8s} rc sajq={sl[0]} bjq={b[0]} jq={j[0]}")
    print("---")
    print(f"cells={len(CELLS)}")
    print("llvm:", counts["llvm"])
    print("asm: ", counts["asm"])
    div = [r for r in rows if r[1] != r[2]]
    print("backend-divergent cells:", [r[0] for r in div])

if __name__ == "__main__":
    main()

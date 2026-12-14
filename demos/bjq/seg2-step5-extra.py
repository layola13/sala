#!/usr/bin/env python3
"""sajq step5 counterexample sweep: silent-accept / mistranslation / false-reject hunting."""
import subprocess, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
def run(cmd, inp):
    try:
        p = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -99, b"", b"TIMEOUT"
CELLS = [
 ("csv-nan-elem",["[\"nan\" | tonumber] | @csv"],"null"),
 ("tsv-nan-elem",["[\"nan\" | tonumber] | @tsv"],"null"),
 ("sh-nan-elem",["[\"nan\" | tonumber] | @sh"],"null"),
 ("join-nan-elem",["[\"nan\" | tonumber] | join(\",\")"],"null"),
 ("join-inf-elem",["[\"inf\" | tonumber] | join(\",\")"],"null"),
 ("implode-huge",["implode"],"[1e21]"),
 ("round-2p52",["round"],"4503599627370496.5"),
 ("floor-negzero-computed",["(0 * -1) | floor"],"null"),
 ("round-negzero-computed",["(0 * -1) | round"],"null"),
 ("tn-precise",["tonumber"],'"0.30000000000000004"'),
 ("tn-exp-zeros2",["tonumber"],'"1e+07"'),
 ("tn-neg-exp-zeros",["tonumber"],'"1e-007"'),
 ("fj-deep200",["try fromjson catch ."],'"' + "["*200 + "1" + "]"*200 + '"'),
 ("fj-deep100",["fromjson | type"],'"' + "["*100 + "1" + "]"*100 + '"'),
 ("fj-obj-dup",["fromjson"],'"{"a":1,"a":2}"'.replace('{"a":1,"a":2}','{\\"a\\":1,\\"a\\":2}')),
 ("explode-combining",["explode"],'"e\\u0301"'),
 ("starts-uni",["startswith(\"é\")"],'"éclair"'),
 ("ends-uni",["endswith(\"😀\")"],'"a😀"'),
 ("ltrim-overlap",["ltrimstr(\"aa\")"],'"aaa"'),
 ("rtrim-overlap",["rtrimstr(\"aa\")"],'"aaa"'),
 ("split-sep-longer",["split(\"abcd\")"],'"ab"'),
 ("split-nul",["split(\"\\u0000\")"],'"a\\u0000b"'),
 ("join-nul-sep",["join(\"\\u0000\")"],'["a","b"]'),
 ("uri-all-ascii",["@uri"],'"' + "".join("\\u%04x" % i for i in range(1,128)) + '"'),
 ("b64-long",["@base64 | length"],'"' + "x"*10000 + '"'),
 ("b64-roundtrip-long",["@base64 | @base64d == ."],'"' + "héllo "*500 + '"'),
 ("explode-long",["explode | length"],'"' + "é"*3000 + '"'),
 ("implode-long",["implode | length"],"[" + ",".join(["97"]*3000) + "]"),
 ("split-long",["split(\" \") | length"],'"' + "a "*3000 + '"'),
 ("join-long",["join(\"\") | length"],"[" + ",".join(['"ab"']*2000) + "]"),
 ("fmt-nested-csv",["[@csv] | @csv"],'[1,2]'),
 ("sh-nested-arr",["try @sh catch ."],"[[1,2]]"),
 ("csv-bool-num-mix",["@csv"],'[true,false,null,0,-0,1e-7]'),
 ("tostring-nested",["tostring"],'{"a":[1,{"b":"x\\ny"}]}'),
 ("tojson-unicode",["tojson"],'"é😀"'),
 ("fromjson-unicode",["fromjson"],'"\\"é😀\\""'),
 ("floor-str-try-msg",["try floor catch ."],'"x"'),
 ("ceil-arr-try-msg",["try ceil catch ."],"[1]"),
 ("split-err-partial-discard",["[split(\" \", 1)] | try . catch ."],'"a b"'),
 ("split-in-arr-cons",["[split(\" \")]"],'"a b"'),
 ("join-in-obj-cons",["{x: join(\"-\")}"],'["a","b"]'),
 ("fmt-in-arr-cons",["[@text, @json]"],'"x"'),
 ("floor-optional",["floor?"],'"x"'),
 ("tonumber-optional",["tonumber?"],'"x"'),
 ("b64d-optional",["@base64d?"],'"!!!"'),
 ("split-optional2",["split(\" \")?"],"[1]"),
 ("def-floor-param",["def floor(x): x; floor(7)"],"3.7"),
 ("def-split0",["def split: 1; split"],'"a b"'),
 ("floor-shadow-param",["def f(floor): floor; f(9)"],"3.7"),
 ("split-as-path",["split(\" \")[0]"],'"a b"'),
 ("join-as-path",["join(\"-\") | ascii_upcase"],'["a","b"]'),
 ("fmt-as-key",["{@base64: 1}"],'"hi"'),
 ("interp-fmt2",['"\\(@csv) \\(@sh)"'],"[1,\"a b\"]"),
 ("interp-tonumber",['"\\(tonumber + 1)"'],'"41"'),
 ("assign-floor",[".a |= floor"],'{"a":3.7}'),
 ("update-split",[".s |= split(\" \")"],'{"s":"a b"}'),
 ("del-after-floor",["del(.a) | floor"],'{"a":1}'),
 ("floor-in-cond",["if floor > 2 then \"y\" else \"n\" end"],"3.7"),
 ("split-in-select",["select(split(\" \") | length > 1)"],'"a b"'),
 ("reduce-join",["reduce .[] as $i (\"\"; . + $i)"],'["a","b"]'),
 ("foreach-floor",["foreach .[] as $i (0; . + ($i | floor))"],"[1.5,2.5]"),
 ("walk-floor",["walk(if type == \"number\" then floor else . end)"],'{"a":1.9,"b":[2.9]}'),
 ("map-tostring",["map(tostring)"],'[1,"a",null]'),
 ("sortby-floor",["sort_by(floor)"],"[2.9,1.1,2.1]"),
 ("groupby-floor",["group_by(floor)"],"[1.9,1.1,2.5]"),
 ("minby-tonumber",["min_by(tonumber)"],'["10","9","100"]'),
 ("uniqueby-floor",["unique_by(floor)"],"[1.9,1.1,2.5]"),
 ("contains-after-split",["split(\" \") | contains([\"b\"])"],'"a b"'),
 ("has-after-fromjson",["fromjson | has(\"a\")"],'"{"a":1}"'.replace('{"a":1}','{\\"a\\":1}')),
 ("keys-after-fromjson",["fromjson | keys"],'"{"b":1,"a":2}"'.replace('{"b":1,"a":2}','{\\"b\\":1,\\"a\\":2}')),
 ("b64d-of-b64-obj",["@base64 | @base64d"],'{"a":1}'),
 ("uri-of-obj",["@uri"],'{"a":"b c"}'),
 ("html-of-arr",["@html"],'["<x>"]'),
 ("sh-of-obj-val",["@sh"],'{"a":1}'),
 ("csv-of-obj-val",["try @csv catch ."],'{"a":1}'),
 ("tonumber-of-tostring-floor",["floor | tostring | tonumber"],"3.7"),
 ("split-join-roundtrip",["split(\" \") | join(\" \")"],'"a b  c"'),
 ("explode-implode-emoji",["explode | implode"],'"a😀b"'),
 ("ascii-roundtrip",["ascii_downcase | ascii_upcase"],'"HeLLo"'),
 ("ltrim-rtrim-both",["ltrimstr(\"a\") | rtrimstr(\"c\")"],'"abc"'),
 ("starts-ends-both",["startswith(\"a\") and endswith(\"c\")"],'"abc"'),
 ("floor-ceil-round-sum",["floor + ceil + round"],"3.5"),
 ("tn-leading-plus-exp",["tonumber"],'"+1e2"'),
 ("tn-neg-dot5",["tonumber"],'"-.5"'),
 ("tn-5dot-e",["tonumber"],'"5.e-3"'),
 ("tn-zero-many",["tonumber"],'"000"'),
 ("tn-neg-zero-many",["tonumber"],'"-000.00"'),
 ("fj-num-negzero",["fromjson"],'"-0"'),
 ("fj-str-esc-surrogate",["fromjson"],'"\\"\\\\ud83d\\\\ude00\\""'),
 ("b64d-quantum-boundary",["@base64d"],'"aGk"'),
 ("b64d-two-quanta",["@base64d"],'"aGkhaGk="'),
 ("fmt-text-computed-nan",["\"nan\" | tonumber | @text"],"null"),
 ("csv-computed-inf",["[1e999 + 0] | @csv"],"null"),
 ("join-computed-negzero",["[0 * -1] | join(\",\")"],"null"),
]
fails = []
for name, args, inp in CELLS:
    b = run([BJQ]+args, inp)
    sl = run([os.path.join(ROOT,"sajq")]+args, inp)
    sa = run([os.path.join(ROOT,"sajq-asm")]+args, inp)
    for tag, s in (("llvm", sl), ("asm", sa)):
        if s[0] != b[0] or s[1] != b[1]:
            fails.append((name, tag, args, inp, b, s))
    if sl != sa:
        fails.append((name, "backend-divergence", args, inp, sl, sa))
print(f"cells={len(CELLS)} fails={len(fails)}")
for name, tag, args, inp, b, s in fails[:30]:
    print(f"FAIL {name} [{tag}] args={args} in={inp!r}")
    print(f"  bjq : rc={b[0]} out={b[1]!r} err={b[2]!r}")
    print(f"  sajq: rc={s[0]} out={s[1]!r} err={s[2]!r}")
sys.exit(1 if fails else 0)

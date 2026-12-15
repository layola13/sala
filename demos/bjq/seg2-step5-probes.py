#!/usr/bin/env python3
"""sajq step5 acceptance (muse 53701): differential vs bjq GT, live expectations.
Fails = rc diff or stdout diff or (try/catch-pinned) message diff. Top-level
stderr wording counted separately (sajq generic), not a fail."""
import subprocess, os, base64, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ_L = os.path.join(ROOT, "sajq"); SAJQ_A = os.path.join(ROOT, "sajq-asm")
def run(cmd, inp):
    try:
        p = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -99, b"", b"TIMEOUT"
J = '{"a":1,"b":[1,2,3],"c":{"d":"x"},"s":"Hello World","n":null,"t":true,"f":false,"num":3.5}'
def b64s(bs): return '"' + base64.b64encode(bs).decode() + '"'
CELLS = []
TYPES = [("null","null"),("true","true"),("false","false"),("num","3"),("str",'"x"'),("arr","[1]"),("obj",'{"a":1}')]
for fn in ["floor","ceil","round","tostring","tonumber","ascii_downcase","ascii_upcase","explode","implode","tojson","fromjson","@text","@json","@csv","@tsv","@base64","@base64d","@uri","@html","@sh"]:
    for tn, tv in TYPES:
        CELLS.append((f"m-{fn}-{tn}", [f"try {fn} catch ."], tv))
        CELLS.append((f"mt-{fn}-{tn}", [fn], tv))
for fn, arg in [("split",'" "'),("join",'"-"'),("startswith",'"x"'),("endswith",'"x"'),("ltrimstr",'"x"'),("rtrimstr",'"x"')]:
    for tn, tv in TYPES:
        CELLS.append((f"m-{fn}-{tn}", [f"try {fn}({arg}) catch ."], tv))
for fn, inp in [("split",'"a b"'),("join",'["a"]'),("startswith",'"Hello"'),("endswith",'"Hello"'),("ltrimstr",'"Hello"'),("rtrimstr",'"Hello"')]:
    for tn, tv in TYPES:
        CELLS.append((f"a-{fn}-{tn}", [f"try {fn}({tv}) catch ."], inp))
CELLS += [
 ("floor-pos",["floor"],"3.7"), ("floor-neg",["floor"],"-3.2"), ("floor-int",["floor"],"4"),
 ("ceil-pos",["ceil"],"3.2"), ("ceil-neg",["ceil"],"-3.7"),
 ("round-half",["round"],"3.5"), ("round-half2",["round"],"2.5"), ("round-neghalf",["round"],"-2.5"),
 ("round-down",["round"],"3.4"), ("round-neghalf2",["round"],"-0.5"),
 ("round-just-below",["round"],"0.49999999999999994"), ("floor-negfrac",["floor"],"-0.5"),
 ("fmt-floor-big",["floor"],"1e21"), ("fmt-floor-bigint",["floor"],"123456789012345678901234567890"),
 ("fmt-round-big",["round"],"9007199254740993"), ("fmt-floor-negzero",["floor"],"-0"),
 ("fmt-round-negzero",["round"],"-0.4"), ("fmt-ceil-negzero",["ceil"],"-0.4"),
 ("fmt-floor-inf",["floor"],"1e999"), ("floor-pipe",[".x | floor"],'{"x":2.9}'),
 ("floor-in-arr",["[floor, ceil]"],"3.5"), ("floor-bracket",["floor[0]"],"3.7"),
 ("sqrt-reject",["sqrt"],"16"), ("pow-reject",["pow(2; 10)"],"null"), ("log-reject",["log"],"10"),
 ("exp-reject",["exp"],"1"), ("trunc-reject",["trunc"],"3.7"),
 ("sin-reject",["sin"],"0"), ("log10-reject",["log10"],"100"),
 ("tostring-num",["tostring"],"3.5"), ("tostring-arr",["tostring"],'[1,"a"]'),
 ("tostring-big",["tostring"],"1e21"), ("tostring-small",["tostring"],"1e-7"),
 ("tostring-literal",["tostring"],"1.50"), ("tostring-gen",[".[] | tostring"],'[1,"a"]'),
 ("tonumber-int",["tonumber"],'"42"'), ("tonumber-float",["tonumber"],'"3.5"'),
 ("tonumber-exp",["tonumber"],'"1e3"'), ("tonumber-num",["tonumber"],"7"),
 ("tn-plus",["try tonumber catch ."],'"+1"'), ("tn-dot5",["try tonumber catch ."],'".5"'),
 ("tn-5dot",["try tonumber catch ."],'"5."'), ("tn-leading0",["try tonumber catch ."],'"0123"'),
 ("tn-inf",["try tonumber catch ."],'"inf"'), ("tn-neginf",["try tonumber catch ."],'"-Infinity"'),
 ("tn-nan-lc",["try tonumber catch ."],'"nan"'), ("tn-overflow",["try tonumber catch ."],'"1e999"'),
 ("tn-negoverflow",["try tonumber catch ."],'"-1e999"'), ("tn-underflow",["try tonumber catch ."],'"1e-999"'),
 ("tn-hex",["try tonumber catch ."],'"0x10"'), ("tn-underscore",["try tonumber catch ."],'"1_0"'),
 ("tn-trail",["try tonumber catch ."],'"42abc"'), ("tn-1e",["try tonumber catch ."],'"1e"'),
 ("tn-dot",["try tonumber catch ."],'"."'), ("tn-minus",["try tonumber catch ."],'"-"'),
 ("tn-ws-only",["try tonumber catch ."],'"  "'), ("tn-ws-inner",["try tonumber catch ."],'"4 2"'),
 ("tn-negzero",["try tonumber catch ."],'"-0"'), ("tn-exp-plus",["try tonumber catch ."],'"1E+3"'),
 ("tn-big",["try tonumber catch ."],'"123456789012345678901234567890"'),
 ("tn-tab",["try tonumber catch ."],'"\\t42\\n"'), ("tn-cr",["try tonumber catch ."],'"\\r42\\r"'),
 ("tn-vtab",["try tonumber catch ."],'"\\u000b42"'), ("tn-ff",["try tonumber catch ."],'"\\u000c42"'),
 ("tn-plusdot5",["try tonumber catch ."],'"+.5"'), ("tn-5e3",["try tonumber catch ."],'"5.e3"'),
 ("tn-INF",["try tonumber catch ."],'"INF"'), ("tn-InFiNiTy",["try tonumber catch ."],'"InFiNiTy"'),
 ("tn-plusinf",["try tonumber catch ."],'"+inf"'), ("tn-negnan",["try tonumber catch ."],'"-nan"'),
 ("tn-plusnan",["try tonumber catch ."],'"+NaN"'),
 ("tn-hugeexp",["try tonumber catch ."],'"1e99999999999999999999"'),
 ("tn-hugeexp-neg",["try tonumber catch ."],'"1e-99999999999999999999"'),
 ("tn-manydigits",["try tonumber catch ."],'"' + "9"*400 + '"'),
 ("tn-zeroexp",["try tonumber catch ."],'"0e999"'), ("tn-zerofrac",["try tonumber catch ."],'"0.00"'),
 ("tn-negzeroexp",["try tonumber catch ."],'"-0e5"'), ("tn-exp-zeros",["try tonumber catch ."],'"1e007"'),
 ("tn-ws",["tonumber"],'" 42 "'), ("tn-empty",["try tonumber catch ."],'""'),
 ("down-uni",["ascii_downcase"],'"ÄÖÜ"'), ("up-uni",["ascii_upcase"],'"äöüß"'),
 ("split-sp",["split(\" \")"],'"a b c"'), ("split-empty",["split(\"\")"],'"abc"'),
 ("split-nomatch",["split(\"z\")"],'"abc"'), ("split-leading",["split(\"a\")"],'"abc"'),
 ("split-trailing",["split(\"c\")"],'"abc"'), ("split-multi",["split(\"aa\")"],'"aaaa"'),
 ("split-empty-in",["split(\"x\")"],'""'), ("split-empty-both",["split(\"\")"],'""'),
 ("split-empty-uni",["split(\"\")"],'"é😀a"'), ("split-overlap",["split(\"aa\")"],'"aaa"'),
 ("split-gen",["split(\" \")[]"],'"a b"'), ("split-then-iter",["split(\" \")[] | ascii_upcase"],'"a b"'),
 ("gen-split",["split(\" \", \"b\")"],'"a b c"'), ("gen-split-empty",["split(empty)"],'"a b"'),
 ("gen-split-err2",["try split(\" \", error(\"boom\")) catch ."],'"a b"'),
 ("split-err2nd",["try split(\" \", 1) catch ."],'"a b"'),
 ("ord-split-in",["try split(error(\"boom\")) catch ."],"3"),
 ("split-arg-expr",["split(.s)"],'{"s":" "}'), ("split-in-def",["def s: split(\" \"); s"],'"a b"'),
 ("join-dash",["join(\"-\")"],'["a","b"]'), ("join-num",["join(\",\")"],'[1,2.5,null,true,false]'),
 ("join-empty",["join(\"-\")"],"[]"), ("join-obj2",["join(\",\")"],'{"a":1,"b":2}'),
 ("join-obj-order",["join(\",\")"],'{"b":2,"a":1}'), ("join-numfmt",["join(\",\")"],'[1e21,1e-7,100,0.5,-0]'),
 ("join-nan",["join(\",\")"],'[1e999]'), ("join-literal",["join(\",\")"],"[1.50]"),
 ("gen-join",["join(\"-\", \"+\")"],'["a","b"]'), ("join-err2nd",["try join(\"-\", 1) catch ."],'["a"]'),
 ("join-arg-expr",["join(.sep)"],'{"sep":"-"}'),
 ("starts-y",["startswith(\"He\")"],'"Hello"'), ("starts-empty",["startswith(\"\")"],'"Hello"'),
 ("starts-long",["startswith(\"Hello!\")"],'"Hello"'), ("ends-y",["endswith(\"lo\")"],'"Hello"'),
 ("ends-empty",["endswith(\"\")"],'"Hello"'), ("gen-starts",["startswith(\"H\", \"x\")"],'"Hello"'),
 ("starts-err2nd",["try startswith(\"H\", 1) catch ."],'"Hello"'),
 ("ord-starts-in",["try startswith(error(\"boom\")) catch ."],"3"),
 ("ltrim-y",["ltrimstr(\"Hello \")"],'"Hello World"'), ("ltrim-all",["ltrimstr(\"Hello\")"],'"Hello"'),
 ("rtrim-y",["rtrimstr(\" World\")"],'"Hello World"'), ("rtrim-all",["rtrimstr(\"Hello\")"],'"Hello"'),
 ("gen-ltrim",["ltrimstr(\"He\", \"x\")"],'"Hello"'), ("ltrim-gen-num",["ltrimstr(\"x\", \"y\")"],"3"),
 ("ltrim-err2nd",["try ltrimstr(\"H\", 1) catch ."],'"Hello"'),
 ("ord-ltrim-in",["try ltrimstr(error(\"boom\")) catch ."],"3"),
 ("explode",["explode"],'"ab"'), ("explode-uni",["explode"],'"é😀"'),
 ("explode-empty",["explode"],'""'), ("explode-ctrl",["explode"],'"a\\u0001b"'),
 ("implode",["implode"],"[97,98]"), ("implode-uni",["implode"],"[233,128512]"),
 ("implode-empty",["implode"],"[]"), ("implode-neg",["implode"],"[-1]"),
 ("implode-big",["implode"],"[1114112]"), ("implode-surrogate",["implode"],"[55296]"),
 ("implode-float",["implode"],"[97.5]"), ("implode-zerocp",["implode"],"[0]"),
 ("implode-trunc",["implode"],"[65.9]"), ("implode-negfrac",["implode"],"[-0.5]"),
 ("implode-max",["implode"],"[1114111]"), ("implode-d7ff",["implode"],"[55295]"),
 ("implode-e000",["implode"],"[57344]"),
 ("implode-null-elem",["try implode catch ."],"[null]"),
 ("implode-bool-elem",["try implode catch ."],"[true]"),
 ("implode-obj-elem",["try implode catch ."],'[{"a":1}]'),
 ("explode-then-implode",["explode | implode"],'"héllo"'),
 ("tojson-obj",["tojson"],'{"a":1}'), ("tojson-esc",["tojson"],'"a\\nb"'),
 ("tojson-literal",["tojson"],"1.50"),
 ("fj-obj",["fromjson"],'"{"a":1}"'.replace('{"a":1}','{\\"a\\":1}')),
 ("fj-arr",["fromjson"],'"[1,2]"'), ("fj-deep",["fromjson | .a.b.c"],'"{"a":{"b":{"c":7}}}"'.replace('{"a":{"b":{"c":7}}}','{\\"a\\":{\\"b\\":{\\"c\\":7}}}')),
 ("fj-num-big",["fromjson"],'"123456789012345678901234567890"'),
 ("fj-then-floor",["fromjson | floor"],'"3.7"'), ("fj-trail-ws",["fromjson"],'"[1]  \\n"'),
 ("fj-two",["try fromjson catch ."],'"1 2"'), ("fj-nested-fj",["fromjson | fromjson"],'"\\"42\\""'),
 ("fj-num-exp",["fromjson"],'"1e3"'), ("fj-ws",["fromjson"],'" 42 "'),
 ("fj-trail",["try fromjson catch ."],'"42 43"'), ("fj-empty",["try fromjson catch ."],'""'),
 ("fj-trail-comma",["try fromjson catch ."],'"[1,]"'),
 ("tojson-then-fromjson",["tojson | fromjson"],'{"a":[1,2.5,"x",null,true]}'),
 ("fmt-text-obj",["@text"],'{"a":1}'), ("fmt-json-str",["@json"],'"x"'),
 ("fmt-csv",["@csv"],'[1,"a",true,null]'), ("fmt-csv-esc",["@csv"],'["a\\"b","c,d","e\\nf"]'),
 ("fmt-csv-float",["@csv"],"[3.5,-0]"), ("fmt-csv-num",["@csv"],"[1e21,1.50]"),
 ("csv-empty-arr",["@csv"],"[]"), ("csv-negzero",["@csv"],"[-0]"),
 ("csv-str-ctrl",["@csv"],'["a\\u0001b"]'), ("csv-nested-str",["@csv"],'["a\\"\\"b"]'),
 ("fmt-tsv",["@tsv"],'[1,"a"]'), ("fmt-tsv-esc",["@tsv"],'["a\\tb","c\\nd","e\\\\f","g\\rh"]'),
 ("fmt-tsv-types",["@tsv"],"[null,true,3.5]"), ("tsv-empty-arr",["@tsv"],"[]"),
 ("fmt-b64",["@base64"],'"hi"'), ("fmt-b64-pad1",["@base64"],'"h"'),
 ("fmt-b64-pad2",["@base64"],'"hi!"'), ("fmt-b64-uni",["@base64"],'"é"'),
 ("b64-empty",["@base64"],'""'),
 ("fmt-b64d",["@base64d"],'"aGk="'), ("fmt-b64d-nopad",["@base64d"],'"aGk"'),
 ("b64d-ws",["try @base64d catch ."],'"aG k="'), ("b64d-nl",["try @base64d catch ."],'"aGk=\\n"'),
 ("b64d-extrapad",["try @base64d catch ."],'"aGk=="'), ("b64d-onlypad",["try @base64d catch ."],'"===="'),
 ("b64d-midpad",["try @base64d catch ."],'"a=Gk"'), ("b64d-urlsafe",["try @base64d catch ."],'"-_8="'),
 ("b64d-badutf8",["try @base64d catch ."],'"/w=="'), ("b64d-empty",["try @base64d catch ."],'""'),
 ("b64d-len2",["try @base64d catch ."],'"aG"'), ("b64d-len5",["try @base64d catch ."],'"aGk=a"'),
 ("b64d-pad-mismatch",["try @base64d catch ."],'"aA="'), ("b64d-nopad1",["try @base64d catch ."],'"aA"'),
 ("b64d-midnl",["try @base64d catch ."],'"aG\\nk="'), ("b64d-junkafterpad",["try @base64d catch ."],'"aGk=!!!"'),
 ("b64d-5th",["try @base64d catch ."],'"aGkha"'), ("b64d-4pad",["try @base64d catch ."],'"aGkh===="'),
 ("b64d-2pad",["try @base64d catch ."],'"aG=="'), ("b64d-1data-badchar",["try @base64d catch ."],'"a!"'),
 ("b64d-badchar-first",["try @base64d catch ."],'"!a"'), ("b64d-pad-then-data2",["try @base64d catch ."],'"aGk=aGk="'),
 ("b64d-eq3",["try @base64d catch ."],'"a==="'), ("b64d-eq4data",["try @base64d catch ."],'"===a"'),
 ("b64d-cr",["try @base64d catch ."],'"aGk=\\r\\n"'), ("b64d-tab-mid",["try @base64d catch ."],'"aG\\tk="'),
 ("lossy-trunc2",["try @base64d catch ."], b64s(b"\xe2\x82")),
 ("lossy-trunc3",["try @base64d catch ."], b64s(b"\xf0\x9f\x98")),
 ("lossy-badcont",["try @base64d catch ."], b64s(b"\xe2\x28\xa1")),
 ("lossy-overlong",["try @base64d catch ."], b64s(b"\xc0\x80")),
 ("lossy-surrogate",["try @base64d catch ."], b64s(b"\xed\xa0\x80")),
 ("lossy-fffe",["try @base64d catch ."], b64s(b"\xff\xfe\xfd")),
 ("lossy-mixed",["try @base64d catch ."], b64s(b"a\xc3\xa9b\x80c")),
 ("lossy-e0",["try @base64d catch ."], b64s(b"\xe0\x80\x80")),
 ("lossy-f4",["try @base64d catch ."], b64s(b"\xf4\x90\x80\x80")),
 ("lossy-f5",["try @base64d catch ."], b64s(b"\xf5\x80\x80\x80")),
 ("fmt-uri",["@uri"],'"a b"'), ("fmt-uri-res",["@uri"],'"a/b?c=d&e"'),
 ("fmt-uri-uni",["@uri"],'"é"'), ("uri-punct",["@uri"],'"!*\'();:@&=+$,/?#[]~.-_"'),
 ("uri-ctrl",["@uri"],'"a\\u0001b"'), ("uri-tilde",["@uri"],'"~"'),
 ("fmt-html",["@html"],'"<b>&\\"x\\""'), ("html-quote",["@html"],'"\'<>&\\""'),
 ("html-uni",["@html"],'"é"'), ("html-amp-first",["@html"],'"&lt;"'),
 ("fmt-sh",["@sh"],'["a b",1]'), ("fmt-sh-quote",["@sh"],'["a\'b"]'),
 ("fmt-sh-types",["@sh"],'[true,null,3.5]'), ("sh-empty-arr",["@sh"],"[]"),
 ("sh-arr-elem",["try @sh catch ."],"[[1]]"), ("sh-empty-str",["@sh"],'[""]'),
 ("sh-newline",["@sh"],'["a\\nb"]'), ("fmt-sh-num",["@sh"],"[1e21]"),
 ("fmt-in-interp",['"v=\\(@base64)"'],'"hi"'), ("fmt-csv-interp",['"\\(@csv)"'],"[1,2]"),
 ("fmt-unknown",["@nosuchfmt"],'"x"'), ("fmt-in-obj",["{x: @base64}"],'"hi"'),
 ("fmt-pipe",["@text | ascii_upcase"],'"hi"'), ("fmt-path-suffix",["@base64 | length"],'"hi"'),
 ("fmt-bracket",["@csv[0]"],'[1,2]'), ("fmt-optional",["@csv?"],"[1]"),
 ("fmt-optional-err",["@csv?"],'"x"'), ("split-optional",["split(\" \")?"],"3"),
 ("def-shadow-floor",["def floor: 99; floor"],"3.7"),
 ("def-shadow-split",["def split(x): [x]; split(\"z\")"],'"a b"'),
 ("floor-arity1",["floor(1)"],"3.7"), ("split-arity0",["split"],'"a b"'),
 ("split-arity2",["split(\" \"; \"x\")"],'"a b"'), ("tostring-arity1",["tostring(1)"],"3"),
 ("nan-floor",["\"nan\" | tonumber | floor"],"null"),
 ("nan-implode",["[\"nan\" | tonumber] | implode"],"null"),
 ("nan-tostring",["\"nan\" | tonumber | tostring"],"null"),
 ("inf-floor",["\"inf\" | tonumber | floor"],"null"),
 ("inf-implode",["[\"inf\" | tonumber] | implode"],"null"),
 ("tostring-then-tonumber",["tostring | tonumber"],"3.50"),
 ("id-0e999",["."],"0e999"), ("id-neg0e5",["."],"-0e5"), ("id-0frac-e5",["."],"0.00e5"),
 ("id-0e-3",["."],"0e-3"), ("id-0e-100",["."],"0e-100"),
 ("id-hugeexp",["."],"1e99999999999999999999"), ("id-hugeexp-neg",["."],"1e-99999999999999999999"),
 ("id-0-hugeexp",["."],"0e99999999999999999999"), ("id-0-hugeexp-neg",["."],"0e-99999999999999999999"),
 ("id-exp-boundary",["."],"1e-1147483646"), ("id-exp-under",["."],"1e-1147483647"),
 ("id-exp-max",["."],"1e999999999"), ("id-exp-over",["."],"1e1000000000"),
 ("cmp-inf-eq",["1e1000000000 == 1.7976931348623157e308"],"null"),
 ("cmp-inf-gt",["1e1000000000 > 1e999999999"],"null"),
 ("cmp-under-zero",["1e-1500000000 == 0"],"null"),
 ("cmp-tn-inf",["\"1e1000000000\" | tonumber == 1.7976931348623157e308"],"null"),
 ("cmp-tn-under",["\"1e-1147483648\" | tonumber == 0"],"null"),
 ("csv-computed",["[1e21 + 0] | @csv"],"null"), ("sh-computed",["[1e21 + 0] | @sh"],"null"),
 ("join-computed",["[1e21 + 0] | join(\",\")"],"null"),
 ("floor-computed-nan",["(0/0) | floor"],"null"),
 ("split-div-parity",["\"a/b\" / \"/\""],"null"),
 ("div-empty-str",["\"\" / \"x\""],"null"),
 ("fmt-then-path",["@base64 | .[0]"],'"hi"'),
 ("big-explode",["explode | length"],'"' + "a"*5000 + '"'),
 ("big-split",["split(\" \") | length"],'"' + "a "*2000 + '"'),
 ("b64-roundtrip",["@base64 | @base64d"],'"héllo wörld"'),
 ("csv-roundtrip-types",["@csv"],"[1e999,-1e999]"),
]
fails = []
stderr_diffs = 0
for name, args, inp in CELLS:
    b = run([BJQ]+args, inp)
    sl = run([SAJQ_L]+args, inp)
    sa = run([SAJQ_A]+args, inp)
    for tag, s in (("llvm", sl), ("asm", sa)):
        if s[0] != b[0] or s[1] != b[1]:
            fails.append((name, tag, args, inp, b, s))
        elif s[2] != b[2]:
            stderr_diffs += 1
    if sl != sa:
        fails.append((name, "backend-divergence", args, inp, sl, sa))

# fabs (kind124, landed 54551): jq-surface builtin that bjq GT rejects as
# non-builtin -- intentional divergence, pinned to jq-1.7 instead (muse 55102
# folds this probe update into the de-recursion pricing segment).
# Numeric cells must match jq rc+stdout on both backends. Error cells:
# sajq wording ("a string has no absolute value") vs jq ("string (\"a\")
# number required") is a recorded wording residual, not a fail; backend
# divergence is a fail. bjq rejection is asserted as the documented state.
JQ = "/usr/bin/jq"
FABS_NUM = [("fabs-neg",["fabs"],"-2.5"),("fabs-zero",["fabs"],"0"),
 ("fabs-negzero",["fabs"],"-0"),("fabs-big",["fabs"],"1e21"),
 ("fabs-small",["fabs"],"-1e-7"),("fabs-type",["fabs|type"],"-3"),
 ("fabs-map",["[1,-2.5,0]|map(fabs)"],"null"),
 ("fabs-inf",["[1e308*10,-1e308*10]|map(fabs)"],"null")]
FABS_ERR = [("fabs-err-str",'"a"'),("fabs-err-null","null"),
 ("fabs-err-bool","true"),("fabs-err-arr","[1]"),("fabs-err-obj","{}")]
fabs_fails = []
for name, args, inp in FABS_NUM:
    j = run([JQ]+args, inp)
    for tag, b in (("llvm", SAJQ_L), ("asm", SAJQ_A)):
        s = run([b]+args, inp)
        if s[0] != j[0] or s[1] != j[1]:
            fabs_fails.append((name, tag, j, s))
for name, inp in FABS_ERR:
    j = run([JQ, "try fabs catch ."], inp)
    sl = run([SAJQ_L, "try fabs catch ."], inp)
    sa = run([SAJQ_A, "try fabs catch ."], inp)
    if sl != sa:
        fabs_fails.append((name, "backend-divergence", sl, sa))
    if sl[0] != 0 or b"has no absolute value" not in sl[1]:
        fabs_fails.append((name, "sajq-wording-changed", j, sl))
    print(f"FABS-WORDING-RESIDUAL {name}: jq={j[1]!r} sajq={sl[1]!r}")
b = run([BJQ, "fabs"], "-2.5")
if b[0] == 0:
    fabs_fails.append(("fabs-bjq-now-accepts", "gt-changed", b, b))
print(f"fabs cells={len(FABS_NUM)+len(FABS_ERR)} fails={len(fabs_fails)}")
for name, tag, j, s in fabs_fails:
    print(f"FABS-FAIL {name} [{tag}] ref={j!r} sajq={s!r}")
fails.extend(fabs_fails)

print(f"cells={len(CELLS)} fails={len(fails)} stderr_diffs={stderr_diffs}")
for name, tag, args, inp, b, s in fails[:40]:
    print(f"FAIL {name} [{tag}] args={args} in={inp!r}")
    print(f"  bjq : rc={b[0]} out={b[1]!r} err={b[2]!r}")
    print(f"  sajq: rc={s[0]} out={s[1]!r} err={s[2]!r}")
sys.exit(1 if fails else 0)

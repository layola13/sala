#!/usr/bin/env python3
"""sajq step5 GT pin round2: error-message matrix + edge semantics (bjq only)."""
import subprocess, os
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode('utf-8','replace'), p.stderr.decode('utf-8','replace')
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
TYPES = [("null","null"),("true","true"),("false","false"),("num","3"),("str",'"x"'),("arr","[1]"),("obj",'{"a":1}')]
CELLS = []
# error message matrix via try/catch (message values)
for fn in ["floor","ceil","round","tostring","tonumber","ascii_downcase","ascii_upcase","explode","implode","tojson","fromjson","@text","@json","@csv","@tsv","@base64","@base64d","@uri","@html","@sh"]:
    for tn, tv in TYPES:
        CELLS.append((f"m-{fn}-{tn}", [f"try {fn} catch ."], tv))
for fn, arg in [("split",'" "'),("join",'"-"'),("startswith",'"x"'),("endswith",'"x"'),("ltrimstr",'"x"'),("rtrimstr",'"x"')]:
    for tn, tv in TYPES:
        CELLS.append((f"m-{fn}-{tn}", [f"try {fn}({arg}) catch ."], tv))
# arg-type matrix (input string/array valid, arg varies)
for fn, inp in [("split",'"a b"'),("join",'["a"]'),("startswith",'"Hello"'),("endswith",'"Hello"'),("ltrimstr",'"Hello"'),("rtrimstr",'"Hello"')]:
    for tn, tv in TYPES:
        CELLS.append((f"a-{fn}-{tn}", [f"try {fn}({tv}) catch ."], inp))
# eval order: input error vs arg error
CELLS += [
 ("ord-split-in",["try split(error(\"boom\")) catch ."],"3"),
 ("ord-split-arg",["try split(error(\"boom\")) catch ."],'"a b"'),
 ("ord-join-in",["try join(error(\"boom\")) catch ."],'"ab"'),
 ("ord-starts-in",["try startswith(error(\"boom\")) catch ."],"3"),
 ("ord-ltrim-in",["try ltrimstr(error(\"boom\")) catch ."],"3"),
 ("ord-ltrim-argnum-innum",["try ltrimstr(1) catch ."],"3"),
 ("ord-rtrim-argnum-innum",["try rtrimstr(1) catch ."],"3"),
 ("ord-starts-argnum-innum",["try startswith(1) catch ."],"3"),
 ("ord-split-argnum-innum",["try split(1) catch ."],"3"),
 ("ord-join-argnum-instr",["try join(1) catch ."],'"ab"'),
 # arg generators: multiple outputs / empty
 ("gen-split",["split(\" \", \"b\")"],'"a b c"'),
 ("gen-split-empty",["split(empty)"],'"a b"'),
 ("gen-join",["join(\"-\", \"+\")"],'["a","b"]'),
 ("gen-starts",["startswith(\"H\", \"x\")"],'"Hello"'),
 ("gen-ltrim",["ltrimstr(\"He\", \"x\")"],'"Hello"'),
 ("gen-split-err2",["try split(\" \", error(\"boom\")) catch ."],'"a b"'),
 ("gen-join-err2",["try join(\"-\", error(\"boom\")) catch ."],'["a"]'),
 # join input semantics
 ("join-obj2",["join(\",\")"],'{"a":1,"b":2}'),
 ("join-obj-str",["join(\",\")"],'{"a":"x","b":"y"}'),
 ("join-num-in",["try join(\",\") catch ."],"3"),
 ("join-null-in",["try join(\",\") catch ."],"null"),
 ("join-bool-in",["try join(\",\") catch ."],"true"),
 ("join-numfmt",["join(\",\")"],"[1e21,1e-7,100,0.5,-0]"),
 ("join-nan",["join(\",\")"],'[1e999]'),
 # split edges
 ("split-empty-in",["split(\"x\")"],'""'),
 ("split-empty-both",["split(\"\")"],'""'),
 ("split-empty-uni",["split(\"\")"],'"é😀a"'),
 ("split-overlap",["split(\"aa\")"],'"aaa"'),
 ("div-empty",["/ \"x\""],'""'),
 ("div-empty-sep",["/ \"\""],'"ab"'),
 ("split-ws-sep",["split(\"\\n\")"],'"a\\nb"'),
 # tonumber grammar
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
 # number formatting of computed
 ("fmt-add-big",[". + 0"],"1e21"), ("fmt-add-small",[". + 0"],"1e-7"),
 ("fmt-add-1e3",[". + 0"],"1e3"), ("fmt-floor-big",["floor"],"1e21"),
 ("fmt-floor-bigint",["floor"],"123456789012345678901234567890"),
 ("fmt-round-big",["round"],"9007199254740993"),
 ("fmt-floor-negzero",["floor"],"-0"), ("fmt-round-negzero",["round"],"-0.4"),
 ("fmt-ceil-negzero",["ceil"],"-0.4"), ("fmt-floor-inf",["floor"],"1e999"),
 ("fmt-tostring-literal",["tostring"],"1.50"), ("fmt-tojson-literal",["tojson"],"1.50"),
 ("fmt-csv-num",["@csv"],"[1e21,1.50]"), ("fmt-tsv-types",["@tsv"],"[null,true,3.5]"),
 ("fmt-sh-num",["@sh"],"[1e21]"), ("fmt-join-literal",["join(\",\")"],"[1.50]"),
 # fromjson
 ("fj-obj",["fromjson"],'"{"a":1}"'.replace("{a}",'{"a":1}')),
 ("fj-arr",["fromjson"],'"[1,2]"'), ("fj-nested",["fromjson"],'"{"a":[1,{"b":2}]}"'.replace("{a}",'{"a":[1,{"b":2}]}')),
 ("fj-null",["fromjson"],'"null"'), ("fj-bool",["fromjson"],'"true"'),
 ("fj-badobj",["try fromjson catch ."],'"{"a":}"'.replace("{a}",'{"a":}')),
 ("fj-trail-comma",["try fromjson catch ."],'"[1,]"'),
 ("fj-num-exp",["fromjson"],'"1e3"'), ("fj-esc",["fromjson"],'"\\"a\\\\nb\\""'),
 # base64d edges
 ("b64d-ws",["try @base64d catch ."],'"aG k="'), ("b64d-nl",["try @base64d catch ."],'"aGk=\\n"'),
 ("b64d-extrapad",["try @base64d catch ."],'"aGk=="'), ("b64d-onlypad",["try @base64d catch ."],'"===="'),
 ("b64d-midpad",["try @base64d catch ."],'"a=Gk"'), ("b64d-urlsafe",["try @base64d catch ."],'"-_8="'),
 ("b64d-badutf8",["try @base64d catch ."],'"/w=="'), ("b64d-empty",["try @base64d catch ."],'""'),
 ("b64d-len2",["try @base64d catch ."],'"aG"'), ("b64d-len5",["try @base64d catch ."],'"aGk=a"'),
 ("b64d-pad-mismatch",["try @base64d catch ."],'"aA="'), ("b64d-nopad1",["try @base64d catch ."],'"aA"'),
 # uri/html sets
 ("uri-punct",["@uri"],'"!*\'();:@&=+$,/?#[]~.-_"'),
 ("uri-ctrl",["@uri"],'"a\\u0001b"'),
 ("html-quote",["@html"],'"\'<>&\\""'),
 ("html-uni",["@html"],'"é"'),
 # sh/csv/tsv edges
 ("sh-empty-arr",["@sh"],"[]"), ("sh-arr-elem",["try @sh catch ."],"[[1]]"),
 ("sh-null-in",["@sh"],"null"), ("sh-bool-in",["@sh"],"true"),
 ("sh-empty-str",["@sh"],'[""]'), ("sh-newline",["@sh"],'["a\\nb"]'),
 ("csv-empty-arr",["@csv"],"[]"), ("tsv-empty-arr",["@tsv"],"[]"),
 ("csv-nested-str",["@csv"],'["a\\"\\"b"]'),
 # explode/implode edges
 ("implode-zerocp",["implode"],"[0]"), ("implode-trunc",["implode"],"[65.9]"),
 ("implode-negfrac",["implode"],"[-0.5]"), ("implode-max",["implode"],"[1114111]"),
 ("implode-d7ff",["implode"],"[55295]"), ("implode-e000",["implode"],"[57344]"),
 ("implode-null-elem",["try implode catch ."],"[null]"),
 ("implode-bool-elem",["try implode catch ."],"[true]"),
 ("implode-obj-elem",["try implode catch ."],'[{"a":1}]'),
 ("explode-ctrl",["explode"],'"a\\u0001b"'),
 # misc compositions
 ("fmt-in-obj",["{x: @base64}"],'"hi"'), ("fmt-pipe",["@text | ascii_upcase"],'"hi"'),
 ("floor-in-arr",["[floor, ceil]"],"3.5"), ("split-in-def",["def s: split(\" \"); s"],'"a b"'),
 ("def-shadow-floor",["def floor: 99; floor"],"3.7"),
 ("def-shadow-split",["def split(x): [x]; split(\"z\")"],'"a b"'),
 ("floor-arity1",["floor(1)"],"3.7"), ("split-arity0",["split"],'"a b"'),
 ("split-arity2",["split(\" \"; \"x\")"],'"a b"'), ("tostring-arity1",["tostring(1)"],"3"),
 ("fmt-then-path",["@base64 | .[0]"],'"hi"'),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print(f"== {name} args={args} in={inp!r}")
    print(f"   bjq rc={b[0]} out={b[1]!r} err={b[2]!r}")

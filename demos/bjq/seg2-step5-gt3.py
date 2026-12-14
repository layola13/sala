#!/usr/bin/env python3
"""sajq step5 GT pin round3: remaining edges (bjq only)."""
import subprocess, os, base64
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode('utf-8','replace'), p.stderr.decode('utf-8','replace')
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
def b64s(bs): return '"' + base64.b64encode(bs).decode() + '"'
CELLS = [
 # base64d model
 ("b64d-midnl",["try @base64d catch ."],'"aG\\nk="'),
 ("b64d-junkafterpad",["try @base64d catch ."],'"aGk=!!!"'),
 ("b64d-5th",["try @base64d catch ."],'"aGkha"'),
 ("b64d-4pad",["try @base64d catch ."],'"aGkh===="'),
 ("b64d-2pad",["try @base64d catch ."],'"aG=="'),
 ("b64d-1data-badchar",["try @base64d catch ."],'"a!"'),
 ("b64d-badchar-first",["try @base64d catch ."],'"!a"'),
 ("b64d-pad-then-data2",["try @base64d catch ."],'"aGk=aGk="'),
 ("b64d-eq3",["try @base64d catch ."],'"a==="'),
 ("b64d-eq4data",["try @base64d catch ."],'"===a"'),
 ("b64d-cr",["try @base64d catch ."],'"aGk=\\r\\n"'),
 ("b64d-tab-mid",["try @base64d catch ."],'"aG\\tk="'),
 # lossy utf8 granularity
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
 # tonumber grammar rest
 ("tn-tab",["try tonumber catch ."],'"\\t42\\n"'),
 ("tn-cr",["try tonumber catch ."],'"\\r42\\r"'),
 ("tn-vtab",["try tonumber catch ."],'"\\u000b42"'),
 ("tn-ff",["try tonumber catch ."],'"\\u000c42"'),
 ("tn-plusdot5",["try tonumber catch ."],'"+.5"'),
 ("tn-5e3",["try tonumber catch ."],'"5.e3"'),
 ("tn-INF",["try tonumber catch ."],'"INF"'),
 ("tn-InFiNiTy",["try tonumber catch ."],'"InFiNiTy"'),
 ("tn-plusinf",["try tonumber catch ."],'"+inf"'),
 ("tn-negnan",["try tonumber catch ."],'"-nan"'),
 ("tn-plusnan",["try tonumber catch ."],'"+NaN"'),
 ("tn-hugeexp",["try tonumber catch ."],'"1e99999999999999999999"'),
 ("tn-hugeexp-neg",["try tonumber catch ."],'"1e-99999999999999999999"'),
 ("tn-manydigits",["try tonumber catch ."],'"' + "9"*400 + '"'),
 ("tn-zeroexp",["try tonumber catch ."],'"0e999"'),
 ("tn-zerofrac",["try tonumber catch ."],'"0.00"'),
 ("tn-negzeroexp",["try tonumber catch ."],'"-0e5"'),
 ("tn-exp-zeros",["try tonumber catch ."],'"1e007"'),
 # computed NaN paths
 ("nan-floor",["\"nan\" | tonumber | floor"],"null"),
 ("nan-implode",["[\"nan\" | tonumber] | implode"],"null"),
 ("nan-tostring",["\"nan\" | tonumber | tostring"],"null"),
 ("inf-floor",["\"inf\" | tonumber | floor"],"null"),
 ("inf-implode",["[\"inf\" | tonumber] | implode"],"null"),
 ("round-neghalf2",["round"],"-0.5"),
 ("round-just-below",["round"],"0.49999999999999994"),
 ("floor-negfrac",["floor"],"-0.5"),
 # arg application error discarding
 ("split-err2nd",["try split(\" \", 1) catch ."],'"a b"'),
 ("join-err2nd",["try join(\"-\", 1) catch ."],'["a"]'),
 ("starts-err2nd",["try startswith(\"H\", 1) catch ."],'"Hello"'),
 ("ltrim-gen-num",["ltrimstr(\"x\", \"y\")"],"3"),
 ("ltrim-err2nd",["try ltrimstr(\"H\", 1) catch ."],'"Hello"'),
 # fromjson rest
 ("fj-obj2",["fromjson"],'"{"a":1}"'.replace('{"a":1}','{\\"a\\":1}')),
 ("fj-deep",["fromjson | .a.b.c"],'"{"a":{"b":{"c":7}}}"'.replace('{"a":{"b":{"c":7}}}','{\\"a\\":{\\"b\\":{\\"c\\":7}}}')),
 ("fj-num-big",["fromjson"],'"123456789012345678901234567890"'),
 ("fj-then-floor",["fromjson | floor"],'"3.7"'),
 ("fj-trail-ws",["fromjson"],'"[1]  \\n"'),
 ("fj-two",["try fromjson catch ."],'"1 2"'),
 ("fj-nested-fj",["fromjson | fromjson"],'"\\"42\\""'),
 # formats rest
 ("csv-computed",["@csv"],"[1e21+0]"),
 ("sh-computed",["@sh"],"[1e21+0]"),
 ("csv-negzero",["@csv"],"[-0]"),
 ("csv-str-ctrl",["@csv"],'["a\\u0001b"]'),
 ("tsv-cr-only",["@tsv"],'["a\\rb"]'),
 ("b64-empty",["@base64"],'""'),
 ("uri-tilde",["@uri"],'"~"'),
 ("html-amp-first",["@html"],'"&lt;"'),
 ("fmt-path-suffix",["@base64 | length"],'"hi"'),
 ("fmt-bracket",["@csv[0]"],'[1,2]'),
 ("floor-bracket",["floor[0]"],"3.7"),
 ("fmt-optional",["@csv?"],"[1]"),
 ("fmt-optional-err",["@csv?"],'"x"'),
 ("split-optional",["split(\" \")?"],"3"),
 ("split-then-iter",["split(\" \")[] | ascii_upcase"],'"a b"'),
 ("join-obj-order",["join(\",\")"],'{"b":2,"a":1}'),
 ("explode-then-implode",["explode | implode"],'"héllo"'),
 ("tostring-then-tonumber",["tostring | tonumber"],"3.50"),
 ("tojson-then-fromjson",["tojson | fromjson"],'{"a":[1,2.5,"x",null,true]}'),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print(f"== {name} args={args} in={inp!r}")
    print(f"   bjq rc={b[0]} out={b[1]!r} err={b[2]!r}")

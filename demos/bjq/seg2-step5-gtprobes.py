#!/usr/bin/env python3
"""sajq step5 (muse 53701) GT pin: bjq ground truth for math/string/format builtins.
Prints bjq rc/stdout/stderr per cell; expectations never copied from sajq."""
import subprocess, os
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
JQ = os.environ.get("JQ_BIN", "jq")
def run(cmd, inp):
    try:
        p = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode('utf-8','replace'), p.stderr.decode('utf-8','replace')
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
CELLS = [
 # math happy + edges
 ("floor-pos",["floor"],"3.7"), ("floor-neg",["floor"],"-3.2"), ("floor-int",["floor"],"4"),
 ("floor-str",["floor"],'"x"'), ("floor-null",["floor"],"null"), ("floor-arr",["floor"],"[1]"),
 ("ceil-pos",["ceil"],"3.2"), ("ceil-neg",["ceil"],"-3.7"), ("ceil-str",["ceil"],'"x"'),
 ("round-half",["round"],"3.5"), ("round-half2",["round"],"2.5"), ("round-neghalf",["round"],"-2.5"),
 ("round-down",["round"],"3.4"), ("round-up",["round"],"3.6"), ("round-str",["round"],'"x"'),
 ("sqrt16",["sqrt"],"16"), ("sqrt2",["sqrt"],"2"), ("sqrt0",["sqrt"],"0"), ("sqrt-neg",["sqrt"],"-1"),
 ("sqrt-str",["sqrt"],'"x"'),
 ("pow2",["pow(2; 10)"],"null"), ("pow-frac",["pow(9; 0.5)"],"null"), ("pow-neg",["pow(-2; 3)"],"null"),
 ("pow-input",["pow(3)"],"2"), ("pow0",["pow(0; 0)"],"null"), ("pow-str",["pow(2; 3)"],'"x"'),
 ("log10in",["log"],"10"), ("log1",["log"],"1"), ("log0",["log"],"0"), ("log-neg",["log"],"-1"),
 ("log-str",["log"],'"x"'), ("log10fn",["log10"],"100"), ("log2fn",["log2"],"8"),
 ("exp1",["exp"],"1"), ("exp0",["exp"],"0"), ("exp-neg",["exp"],"-1"), ("exp-str",["exp"],'"x"'),
 ("exp10fn",["exp10"],"2"), ("exp2fn",["exp2"],"10"),
 ("fabs-neg",["fabs"],"-2.5"), ("fabs-pos",["fabs"],"2.5"), ("fabs0",["fabs"],"0"), ("fabs-str",["fabs"],'"x"'),
 ("trunc",["trunc"],"3.7"), ("trunc-neg",["trunc"],"-3.7"),
 ("sin",["sin"],"0"), ("cos",["cos"],"0"), ("tan",["tan"],"0"),
 ("asin",["asin"],"0"), ("acos",["acos"],"1"), ("atan",["atan"],"0"),
 ("sinh",["sinh"],"0"), ("tanh",["tanh"],"0"),
 ("fabs-alias",[". | fabs"],"3"),
 # tostring / tonumber
 ("tostring-num",["tostring"],"3.5"), ("tostring-str",["tostring"],'"x"'),
 ("tostring-bool",["tostring"],"true"), ("tostring-null",["tostring"],"null"),
 ("tostring-arr",["tostring"],"[1,\"a\"]"), ("tostring-obj",["tostring"],'{"a":1}'),
 ("tostring-big",["tostring"],"1e21"), ("tostring-small",["tostring"],"1e-7"),
 ("tonumber-int",["tonumber"],'"42"'), ("tonumber-float",["tonumber"],'"3.5"'),
 ("tonumber-exp",["tonumber"],'"1e3"'), ("tonumber-num",["tonumber"],"7"),
 ("tonumber-err",["tonumber"],'"x"'), ("tonumber-empty",["tonumber"],'""'),
 ("tonumber-ws",["tonumber"],'" 42 "'), ("tonumber-null",["tonumber"],"null"),
 ("tonumber-bool",["tonumber"],"true"), ("tonumber-arr",["tonumber"],"[1]"),
 ("tonumber-obj",["tonumber"],'{"a":1}'), ("tonumber-errmsg",["try tonumber catch ."],'"x"'),
 ("tonumber-nan",["tonumber"],'"NaN"'), ("tonumber-inf",["tonumber"],'"Infinity"'),
 # ascii case
 ("down",["ascii_downcase"],'"HeLLo"'), ("up",["ascii_upcase"],'"HeLLo"'),
 ("down-uni",["ascii_downcase"],'"ÄÖÜ"'), ("up-uni",["ascii_upcase"],'"äöüß"'),
 ("down-num",["ascii_downcase"],"3"), ("up-null",["ascii_upcase"],"null"),
 # split / join
 ("split-sp",["split(\" \")"],'"a b c"'), ("split-empty",["split(\"\")"],'"abc"'),
 ("split-nomatch",["split(\"z\")"],'"abc"'), ("split-leading",["split(\"a\")"],'"abc"'),
 ("split-trailing",["split(\"c\")"],'"abc"'), ("split-multi",["split(\"aa\")"],'"aaaa"'),
 ("split-numarg",["split(1)"],'"a1b"'), ("split-num-in",["split(\" \")"],"3"),
 ("join-dash",["join(\"-\")"],'["a","b"]'), ("join-num",["join(\",\")"],'[1,2.5,null,true,false]'),
 ("join-empty",["join(\"-\")"],"[]"), ("join-obj",["join(\"-\")"],'[{"a":1}]'),
 ("join-arr-elem",["join(\"-\")"],"[[1]]"), ("join-str-in",["join(\"-\")"],'"ab"'),
 ("join-numarg",["join(1)"],'["a"]'),
 # startswith/endswith/ltrimstr/rtrimstr
 ("starts-y",["startswith(\"He\")"],'"Hello"'), ("starts-n",["startswith(\"x\")"],'"Hello"'),
 ("starts-empty",["startswith(\"\")"],'"Hello"'), ("starts-long",["startswith(\"Hello!\")"],'"Hello"'),
 ("starts-numarg",["startswith(1)"],'"Hello"'), ("starts-num-in",["startswith(\"H\")"],"3"),
 ("ends-y",["endswith(\"lo\")"],'"Hello"'), ("ends-n",["endswith(\"x\")"],'"Hello"'),
 ("ends-empty",["endswith(\"\")"],'"Hello"'),
 ("ltrim-y",["ltrimstr(\"Hello \")"],'"Hello World"'), ("ltrim-n",["ltrimstr(\"x\")"],'"Hello"'),
 ("ltrim-empty",["ltrimstr(\"\")"],'"Hello"'), ("ltrim-all",["ltrimstr(\"Hello\")"],'"Hello"'),
 ("ltrim-numarg",["ltrimstr(1)"],'"Hello"'), ("ltrim-num-in",["ltrimstr(\"H\")"],"3"),
 ("rtrim-y",["rtrimstr(\" World\")"],'"Hello World"'), ("rtrim-n",["rtrimstr(\"x\")"],'"Hello"'),
 ("rtrim-all",["rtrimstr(\"Hello\")"],'"Hello"'),
 # explode/implode
 ("explode",["explode"],'"ab"'), ("explode-uni",["explode"],'"é😀"'),
 ("explode-empty",["explode"],'""'), ("explode-num",["explode"],"3"),
 ("implode",["implode"],"[97,98]"), ("implode-uni",["implode"],"[233,128512]"),
 ("implode-empty",["implode"],"[]"), ("implode-neg",["implode"],"[-1]"),
 ("implode-big",["implode"],"[1114112]"), ("implode-surrogate",["implode"],"[55296]"),
 ("implode-float",["implode"],"[97.5]"), ("implode-str-elem",["implode"],'["a"]'),
 ("implode-str-in",["implode"],'"ab"'),
 # tojson/fromjson
 ("tojson-obj",["tojson"],'{"a":1}'), ("tojson-str",["tojson"],'"x"'),
 ("tojson-arr",["tojson"],"[1,\"a\"]"), ("tojson-num",["tojson"],"3.5"),
 ("tojson-null",["tojson"],"null"), ("tojson-esc",["tojson"],'"a\\nb"'),
 ("fromjson-obj",["fromjson"],'"{"a":1}"'), ("fromjson-num",["fromjson"],'"42"'),
 ("fromjson-str",["fromjson"],'"\\"x\\""'), ("fromjson-err",["fromjson"],'"x"'),
 ("fromjson-errmsg",["try fromjson catch ."],'"x"'), ("fromjson-num-in",["fromjson"],"3"),
 ("fromjson-ws",["fromjson"],'" 42 "'), ("fromjson-trail",["fromjson"],'"42 43"'),
 ("fromjson-empty",["fromjson"],'""'),
 # formats
 ("fmt-text-obj",["@text"],'{"a":1}'), ("fmt-text-str",["@text"],'"x"'),
 ("fmt-text-num",["@text"],"3.5"), ("fmt-text-null",["@text"],"null"),
 ("fmt-text-arr",["@text"],"[1,2]"), ("fmt-text-bool",["@text"],"true"),
 ("fmt-json-obj",["@json"],'{"a":1}'), ("fmt-json-str",["@json"],'"x"'),
 ("fmt-csv",["@csv"],'[1,"a",true,null]'), ("fmt-csv-esc",["@csv"],'["a\\"b","c,d","e\\nf"]'),
 ("fmt-csv-float",["@csv"],"[3.5,-0]"), ("fmt-csv-obj",["@csv"],'[{"a":1}]'),
 ("fmt-csv-arr",["@csv"],"[[1]]"), ("fmt-csv-str-in",["@csv"],'"x"'), ("fmt-csv-num-in",["@csv"],"3"),
 ("fmt-tsv",["@tsv"],'[1,"a"]'), ("fmt-tsv-esc",["@tsv"],'["a\\tb","c\\nd","e\\\\f","g\\rh"]'),
 ("fmt-tsv-obj",["@tsv"],'[{"a":1}]'), ("fmt-tsv-str-in",["@tsv"],'"x"'),
 ("fmt-b64",["@base64"],'"hi"'), ("fmt-b64-pad1",["@base64"],'"h"'),
 ("fmt-b64-pad2",["@base64"],'"hi!"'), ("fmt-b64-uni",["@base64"],'"é"'),
 ("fmt-b64-num",["@base64"],"3"), ("fmt-b64-obj",["@base64"],'{"a":1}'),
 ("fmt-b64d",["@base64d"],'"aGk="'), ("fmt-b64d-nopad",["@base64d"],'"aGk"'),
 ("fmt-b64d-bad",["@base64d"],'"!!!"'), ("fmt-b64d-badlen",["@base64d"],'"a"'),
 ("fmt-b64d-errmsg",["try @base64d catch ."],'"!!!"'),
 ("fmt-uri",["@uri"],'"a b"'), ("fmt-uri-res",["@uri"],'"a/b?c=d&e"'),
 ("fmt-uri-uni",["@uri"],'"é"'), ("fmt-uri-num",["@uri"],"3"),
 ("fmt-html",["@html"],'"<b>&\\"x\\""'), ("fmt-html-num",["@html"],"3"),
 ("fmt-sh",["@sh"],'["a b",1]'), ("fmt-sh-quote",["@sh"],'["a\'b"]'),
 ("fmt-sh-types",["@sh"],'[true,null,3.5]'), ("fmt-sh-obj",["@sh"],'[{"a":1}]'),
 ("fmt-sh-str-in",["@sh"],'"x"'), ("fmt-sh-num-in",["@sh"],"3"),
 ("fmt-in-interp",['"v=\\(@base64)"'],'"hi"'), ("fmt-csv-interp",['"\\(@csv)"'],"[1,2]"),
 ("fmt-unknown",["@nosuchfmt"],'"x"'),
 # compositions / generator contexts
 ("split-gen",["split(\" \")[]"],'"a b"'), ("floor-pipe",[".x | floor"],'{"x":2.9}'),
 ("tostring-gen",[".[] | tostring"],'[1,"a"]'), ("join-arg-expr",["join(.sep)"],'{"sep":"-"}'),
 ("pow-gen",["pow(2; .)"],"3"), ("split-arg-gen",["split(.s)"],'{"s":" "}'),
 ("tonumber-try",["try tonumber catch \"bad\""],'"x"'),
 ("floor-try",["try floor catch \"bad\""],'"x"'),
 ("b64d-try",["try @base64d catch \"bad\""],'"!!!"'),
]
for name, args, inp in CELLS:
    b = run([BJQ]+args, inp); j = run([JQ]+args, inp)
    agree = "bjq=jq" if (b[0]==j[0] and b[1]==j[1]) else "bjq!=jq"
    print(f"== {name} args={args} in={inp!r} {agree}")
    print(f"   bjq rc={b[0]} out={b[1]!r} err={b[2]!r}")
    if agree == "bjq!=jq":
        print(f"   jq  rc={j[0]} out={j[1]!r} err={j[2]!r}")

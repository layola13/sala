import subprocess, json, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
JQ = "/usr/bin/jq"
SL = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq"
SA = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq-asm"

def Q(s): return '"' + s + '"'

# (group, filter, input) or (group, filter, input, mode) mode in c/r
CELLS = [
    # basic interpolation + tostring surface
    ("basic", Q("x\\(.a)y"), '{"a":5}'),
    ("basic", Q("\\(1+2)"), "null"),
    ("basic", Q("\\(.[])"), "[1,2]"),
    ("basic", Q("a\\(.b)c\\(.d)e"), '{"b":1,"d":2}'),
    ("basic", Q("\\(null)"), "null"),
    ("basic", Q("\\(true)\\(false)"), "null"),
    ("basic", Q("\\([1,\"a\"])"), "null"),
    ("basic", Q("\\({\"k\":1})"), "null"),
    ("basic", Q("\\(\"str\")"), "null"),
    ("basic", Q("\\(1.5)"), "null"),
    ("basic", Q("\\(100000000000000000000)"), "null"),
    ("basic", Q("\\(.missing)"), "{}"),
    ("basic", Q("\\(.[])"), "[]"),
    ("basic", Q("\\(1e3)"), "null"),
    ("basic", Q("\\(-0)"), "null"),
    ("basic", Q("\\(0.1+0.2)"), "null"),
    ("basic", Q("\\(1/3)"), "null"),
    ("basic", Q("\\(2e-5)"), "null"),
    ("basic", Q("\\(.a)"), '{"a":1.50}'),
    ("basic", Q("\\(.a)"), '{"a":1e2}'),
    ("basic", Q("\\(.a)"), '{"a":0.000001}'),
    ("basic", Q("\\(.a)"), '{"a":123456789012345678901234567890}'),
    ("basic", Q("\\([1+2, {\"k\": .a}])"), '{"a":[true,null]}'),
    ("basic", Q("\\(1e308*10)"), "null"),
    ("basic", Q("\\(.a)"), '{"a":"a\\tb"}'),
    ("basic", Q("\\(\"\\u0001\")"), "null"),
    ("basic", Q("\\(\"\\ud83d\\ude00\")"), "null"),
    ("basic", Q("\\(\"\\u00e9\")"), "null"),
    ("basic", Q("\\(.a)\\(.a)\\(.a)"), '{"a":"abcdefghij"}'),
    ("basic", Q("\\(..)"), "[1]"),
    ("basic", Q("\\(.a[1:])"), '{"a":[1,2,3]}'),
    ("basic", Q("\\(length)"), '"abcd"'),
    ("basic", Q("\\(.a|length)"), '{"a":[1,2,3]}'),
    ("basic", Q("\\({a:1})"), "null"),
    ("basic", Q("\\([.[]])"), "[1,2]"),
    ("basic", Q("\\(1==1)"), "null"),
    ("basic", Q("\\(.a and .b)"), '{"a":true,"b":false}'),
    ("basic", Q("\\(not)"), "false"),
    ("basic", Q("\\(1)"), "1\n2"),
    # combination order
    ("order", Q("\\(.[])\\(.[])"), "[1,2]"),
    ("order", Q("\\((1,2))\\((3,4))"), "null"),
    ("order", Q("\\((1,2))\\((3,4))\\((5,6))"), "null"),
    ("order", Q("a\\((1,2))b\\((3,4))c"), "null"),
    ("order", Q("\\(1) \\((2,3)) \\(4)"), "null"),
    ("order", Q("\\(.[])x\\(.[])"), "[1,2]"),
    ("order", Q("\\(1,2)"), "null"),
    ("order", Q("\\(1, (2,3))"), "null"),
    # nesting
    ("nest", Q("\\(\"\\(.a)\")"), '{"a":7}'),
    ("nest", Q("\\(\"x\\(1)y\")"), "null"),
    ("nest", Q("\\(\"\\(\"\\(1)\")\")"), "null"),
    ("nest", Q("\\(\"\\(.[])x\")"), "[1,2]"),
    ("nest", Q("\\(.a|\"\\(.)\")"), '{"a":3}'),
    ("nest", Q("\\(\"}\")"), "null"),
    ("nest", Q("\\(\"\")"), "null"),
    # atomic model: errors, opt, pipe, collecting parents
    ("atomic", Q("\\((1,(1/0),2))"), "null"),
    ("atomic", Q("\\((1,(1/0),2)?)"), "null"),
    ("atomic", Q("\\((1,(1/0)))\\(.[])"), "[10,20]"),
    ("atomic", Q("\\(.[])\\((1,(1/0)))"), "[10,20]"),
    ("atomic", Q("\\((1,(1/0)))\\((3,(1/0)))"), "null"),
    ("atomic", Q("x\\((1,(1/0)))"), "null"),
    ("atomic", Q("\\((1,(1/0)))x"), "null"),
    ("atomic", Q("\\((1,(1/0)))"), "null"),
    ("atomic", Q("\\(1,(1/0))"), "null"),
    ("atomic", Q("x\\(1,(1/0))"), "null"),
    ("atomic", Q("\\(.a)\\((1/0))"), '{"a":1}'),
    ("atomic", Q("\\((1/0))\\(.a)"), '{"a":1}'),
    ("atomic", Q("\\(.[])\\((1/0))"), "[]"),
    ("atomic", Q("\\((1/0))\\(.[])"), "[]"),
    ("atomic", Q("x\\(.[])y\\((1/0))"), "[]"),
    ("atomic", Q("\\(((1,\"a\")+1))"), "null"),
    ("atomic", Q("\\(((1,\"a\")+1))\\(2)"), "null"),
    ("atomic", "(\"\\((1,(1/0)))\")?", "null"),
    ("atomic", "(\"\\((1,(1/0)))\\(2)\")?", "null"),
    ("atomic", "(\"x\\((1,(1/0)))\")?", "null"),
    ("atomic", "(\"\\(((1,\"a\")+1))\")?", "null"),
    ("atomic", "\"\\((1,(1/0)))\"?", "null"),
    ("atomic", "\"\\((1,(1/0)))\" | .+\"x\"", "null"),
    ("atomic", "(\"\\((1,(1/0)))\" | .+\"x\")?", "null"),
    ("atomic", "\"x\\((1,(1/0)))\" | .+\"y\"", "null"),
    ("atomic", "\"\\((1,(1/0)))\" + \"x\"", "null"),
    ("atomic", "(\"\\((1,(1/0)))\" + \"x\")?", "null"),
    ("atomic", "[\"\\((1,(1/0)))\"]", "null"),
    ("atomic", "{\"k\": \"\\((1,(1/0)))\"}", "null"),
    ("atomic", Q("\\(.a?)"), "5"),
    ("atomic", Q("\\(.a.b)"), '{"a":5}'),
    ("atomic", Q("\\((.a.b)?)"), '{"a":5}'),
    ("atomic", Q("\\(.[])"), '"abc"'),
    ("atomic", Q("\\(.a // \"d\")"), "{}"),
    # binop empty-right laziness (atomic model completion)
    ("binopempty", "(1/0)+(.[])", "[]"),
    ("binopempty", "(.[])+(1/0)", "[]"),
    ("binopempty", "(1,2)+(.[])", "[]"),
    ("binopempty", "((1/0))==(.[])", "[]"),
    ("binopempty", "(.[])==(1/0)", "[]"),
    ("binopempty", "(.[])<(1/0)", "[]"),
    ("binopempty", "(.[]) and (1/0)", "[]"),
    ("binopempty", "(.[]) or (1/0)", "[]"),
    ("binopempty", "(.[]) // (1/0)", "[]"),
    ("binopempty", "-(.[])", "[]"),
    ("binopempty", "select(.[])", "[]"),
    # interp in larger filters
    ("context", "{\"k\": \"\\(.a)\"}", '{"a":9}'),
    ("context", "[\"\\(.[])\" ]", "[1,2]"),
    ("context", "\"\\(.a)\" + \"x\"", '{"a":1}'),
    ("context", "\"\\(.a)\" == \"1\"", '{"a":1}'),
    ("context", "\"a\" + \"\\(1)\"", "null"),
    ("context", "\"\\(1)\" * 2", "null"),
    ("context", "\"\\(1)\" | length", "null"),
    ("context", "\"\\(.a)\" | . + \"!\"", '{"a":"hi"}'),
    ("context", ".[\"\\(.a)\"]", '{"a":"k","k":9}'),
    ("context", "select(\"\\(.a)\" == \"1\")", '{"a":1}'),
    ("context", "\"\\(.a)\" // \"d\"", "{}"),
    ("context", "\"\\(.[])\" // \"x\"", "[]"),
    ("context", "\"\\(1)\" and true", "null"),
    ("context", "-\"\\(1)\"", "null"),
    ("context", "\"\\(1)\" < \"2\"", "null"),
    ("context", "\"\\(1)\"[0]", "null"),
    ("context", "[\"\\(.[])\"] | .[0]", "[5,6]"),
    ("context", "\"\\(.a)\" | length", '{"a":"héllo"}'),
    ("context", "[\"\\(1)\", \"\\(2)\"]", "null"),
    ("context", "{\"k\":[\"\\(1)\"]}", "null"),
    ("context", ".[0:\"\\(1)\"]", "[1,2]"),
    # object keys: interp, computed, shorthand
    ("keys", "{\"\\(.a)\":1}", '{"a":"k"}'),
    ("keys", "{\"\\(.[])\":1}", '["a","b"]'),
    ("keys", "{\"\\(.[])\": .[]}", "[1,2]"),
    ("keys", "{\"\\((1/0))\":1}", "null"),
    ("keys", "{\"\\(.a)\":1, \"b\":2}", '{"a":"k"}'),
    ("keys", "{\"\\(.a)\":1}", '{"a":5}'),
    ("keys", "{\"\\(.a)\":1}", '{"a":null}'),
    ("keys", "{\"\\(.a)\":1}", '{"a":[1]}'),
    ("keys", "{\"\\(.a)\":1}", '{"a":true}'),
    ("keys", "{\"\\(1)\":1}", "null"),
    ("keys", "{\"\\(.a)\": .b}", '{"a":"k","b":3}'),
    ("keys", "{\"\\(.a)\", \"b\":2}", '{"a":"k","k":7,"b":2}'),
    ("keys", "{\"\\(.a)\"}", '{"a":"k","k":7}'),
    ("keys", "{\"\\(.[])\":1, \"z\":0}", '["a"]'),
    ("keys", "{\"\\(.a)\":1,\"k\":2}", '{"a":"k"}'),
    ("keys", "{\"\\(.a)\":1,\"\\(.b)\":2}", '{"a":"k","b":"k"}'),
    ("keys", "{(.a):1}", '{"a":"k"}'),
    ("keys", "{(.[]):1}", '["a","b"]'),
    ("keys", "{(.a):1}", '{"a":5}'),
    ("keys", "{(1,2):3}", "null"),
    ("keys", "{(\"k\"):1}", "null"),
    ("keys", "{(.[]):1}", "[]"),
    ("keys", "{((1,(1/0))):1}", "null"),
    ("keys", "{(.a):1}", "{}"),
    ("keys", "{(1+1):1}", "null"),
    ("keys", "{(.a|.b):1}", '{"a":{"b":"k"}}'),
    ("keys", "{\"a\":1, (.b):2}", '{"b":"x"}'),
    ("keys", "{(\"k\",5):1}", "null"),
    ("keys", "({(\"k\",5):1})?", "null"),
    ("keys", "{\"a\":1, (\"k\",5):2}", "null"),
    ("keys", "{(\"k\",\"j\"): (1,(1/0))}", "null"),
    ("keys", "({(\"k\",\"j\"): (1,(1/0))})?", "null"),
    ("keys", "{\"a\"}", '{"a":1}'),
    ("keys", "{\"a\", \"b\"}", '{"a":1,"b":2}'),
    ("keys", "{\"a\":1} | {\"a\"}", "null"),
    # silent acceptance: forms bjq rejects
    ("reject", Q("\\()"), "null"),
    ("reject", Q("\\( )"), "null"),
    ("reject", Q("\\(1"), "null"),
    ("reject", Q("unclosed\\(.a"), '{"a":1}'),
    ("reject", Q("x\\(.a"), '{"a":1}'),
    ("reject", Q("\\("), "null"),
    ("reject", Q("\\x(1)"), "null"),
    ("reject", Q("abc\\"), "null"),
    ("reject", Q("\\((1,2)"), "null"),
    ("reject", Q("\\([1,2)"), "null"),
    ("reject", Q("\\({a:1)"), "null"),
    ("reject", "{(.a)}", '{"a":"k","k":7}'),
    ("reject", "{(\"a\")}", '{"a":1}'),
    ("reject", "{(.[])}", '{"a":1}'),
    ("reject", "{(1+1)}", "null"),
    ("reject", "{():1}", "null"),
    ("reject", Q("\\(1))"), "null"),  # valid: trailing paren is text
    ("reject", Q("\\(1)\\\\(2)"), "null"),
    ("reject", Q("\\\\(1)"), "null"),
    # raw mode
    ("raw", Q("\\(.a)"), '{"a":"x\\ny"}', "r"),
    ("raw", Q("\\([1,2])"), "null", "r"),
    ("raw", Q("\\(null)"), "null", "r"),
    ("raw", Q("a\\(.[])b"), '["x","y"]', "r"),
]

# depth cells
for d in (63, 64, 65):
    f = "1"
    for _ in range(d): f = Q("\\(" + f + ")")
    CELLS.append(("depth", f, "null"))
for d in (62, 63, 64):
    f = "1"
    for _ in range(d): f = "(" + f + ")"
    CELLS.append(("depth", Q("\\(" + f + ")"), "null"))
    f2 = "1"
    for _ in range(d): f2 = Q("\\(" + f2 + ")")
    CELLS.append(("depth", "(" + f2 + ")", "null"))
for d in (62, 63):
    f = '"k"'
    for _ in range(d): f = "(" + f + ")"
    CELLS.append(("depth", "{(" + f + "):1}", "null"))
for d in (63, 64):
    f = "1"
    for _ in range(d): f = Q("\\(" + f + ")")
    CELLS.append(("depth", '{"k": ' + f + "}", "null"))

def run(binpath, filt, inp, mode):
    try:
        p = subprocess.run([binpath, "-" + mode, filt], input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"

counts = {"MATCH": 0, "MISSING": 0, "SILENT": 0, "DIFF": 0, "BDIV": 0}
bad = []
for cell in CELLS:
    grp, filt, inp = cell[0], cell[1], cell[2]
    mode = cell[3] if len(cell) > 3 else "c"
    rb, ob, eb = run(BJQ, filt, inp, mode)
    rl, ol, el = run(SL, filt, inp, mode)
    ra, oa, ea = run(SA, filt, inp, mode)
    bdiv = not (rl == ra and ol == oa)
    if bdiv: counts["BDIV"] += 1
    if rl == rb and ol == ob:
        cls = "MATCH"
    elif rb == 0 and rl != 0:
        cls = "MISSING"
    elif rb != 0 and rl == 0:
        cls = "SILENT"
    else:
        cls = "DIFF"
    counts[cls] += 1
    if cls != "MATCH" or bdiv:
        bad.append((grp, filt, inp, mode, rb, ob.strip().replace("\n", "|"), rl, ol.strip().replace("\n", "|"), ra, oa.strip().replace("\n", "|"), cls, "BDIV" if bdiv else ""))
for r in bad:
    print(" | ".join(str(x) for x in r))
print("SUMMARY", json.dumps(counts), "cells", len(CELLS))

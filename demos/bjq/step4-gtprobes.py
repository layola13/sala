import subprocess, json, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
JQ = "/usr/bin/jq"
SL = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq"
SA = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq-asm"

CELLS = [
    ("slice", ".[1:3]", "[0,1,2,3,4]"),
    ("slice", ".[-2:]", "[0,1,2,3,4]"),
    ("slice", ".[:2]", "[0,1,2,3,4]"),
    ("slice", ".[10:20]", "[0,1,2]"),
    ("slice", ".[2:1]", "[0,1,2,3]"),
    ("slice", ".[1:3]", '"abcdef"'),
    ("slice", ".[-3:-1]", '"abcdef"'),
    ("slice", ".[1:2:3]", "[0,1,2]"),
    ("slice", ".[1.5:2]", "[0,1,2]"),
    ("subscript", '.["a"]', '{"a":5}'),
    ("subscript", ".[0]", "[7,8]"),
    ("subscript", '.["a","b"]', '{"a":1,"b":2}'),
    ("subscript", ".[.k]", '{"k":"a","a":9}'),
    ("subscript", ".[1+1]", "[10,20,30]"),
    ("opt", ".a?", '{"a":1}'),
    ("opt", ".a.b?", '{"a":5}'),
    ("opt", ".[]?", "5"),
    ("opt", ".[]", "5"),
    ("opt", "(1/0)?", "null"),
    ("opt", ".a??", '{"a":1}'),
    ("recurse", "..", '{"a":[1,{"b":2}]}'),
    ("recurse", "..", "[1,[2,3]]"),
    ("recurse", ".a..", '{"a":{"b":1}}'),
    ("array", "[.[]]", "[1,2,3]"),
    ("array", "[.[]|.+1]", "[1,2]"),
    ("array", "[1,2]", "null"),
    ("array", "[.[]|select(.>1)]", "[1,2,3]"),
    ("array", "[]", "null"),
    ("array", "[.a]", "{}"),
    ("interp", '"x\\(.a)y"', '{"a":5}'),
    ("interp", '"\\(1+2)"', "null"),
    ("interp", '"\\(.[])"', "[1,2]"),
    ("interp", '"a\\(.b)c\\(.d)e"', '{"b":1,"d":2}'),
    ("interp", '"\\(null)"', "null"),
    ("interp", '"unclosed\\(.a"', '{"a":1}'),
    ("iftry", "if .a then 1 else 2 end", '{"a":true}'),
    ("iftry", "if .a then 1 elif .b then 2 else 3 end", '{"a":false,"b":true}'),
    ("iftry", "if .a then 1 end", '{"a":false}'),
    ("iftry", "try .a.b", '{"a":5}'),
    ("iftry", "try (1/0) catch .", "null"),
    ("iftry", "try error catch .", "null"),
    ("iftry", "if .[] then 1 else 2 end", "[true,false]"),
]

def run(binpath, filt, inp):
    try:
        p = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"

rows = []
counts = {"gt_agree":0, "gt_diverge":0, "sajq_match":0, "sajq_missing":0, "sajq_diff":0, "backend_div":0}
for step, filt, inp in CELLS:
    rb, ob, eb = run(BJQ, filt, inp)
    rj, oj, ej = run(JQ, filt, inp)
    rl, ol, el = run(SL, filt, inp)
    ra, oa, ea = run(SA, filt, inp)
    gt_agree = (rb == rj and ob == oj)
    counts["gt_agree" if gt_agree else "gt_diverge"] += 1
    backend_div = not (rl == ra and ol == oa)
    if backend_div: counts["backend_div"] += 1
    # sajq class vs bjq GT
    if rl == rb and ol == ob:
        cls = "MATCH"; counts["sajq_match"] += 1
    elif rb == 0 and rl != 0:
        cls = "MISSING(reject)"; counts["sajq_missing"] += 1
    elif rb != 0 and rl == 0:
        cls = "SILENT-ACCEPT"; counts["sajq_diff"] += 1
    else:
        cls = "DIFF"; counts["sajq_diff"] += 1
    rows.append((step, filt, inp, rb, ob.strip().replace("\n","|"), rj, oj.strip().replace("\n","|"), rl, ol.strip().replace("\n","|"), cls, "BDIV" if backend_div else ""))

for r in rows:
    print(" | ".join(str(x) for x in r))
print("SUMMARY", json.dumps(counts), "cells", len(CELLS))

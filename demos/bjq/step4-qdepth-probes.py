import subprocess, json

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
JQ = "/usr/bin/jq"
SL = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq"
SA = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq-asm"

CELLS = []
def add(filt, inp="null"):
    CELLS.append((filt, inp))

for n in (1, 63, 64, 65, 100):
    add("(" * n + "." + ")" * n, "5")
    add("[" * n + "1" + "]" * n)
    add("[" * n + "]" * n)
    add("{a:" * n + "1" + "}" * n)
    add("select(" * n + "true" + ")" * n, "5")
    add("- " * n + "1")
    add("-(" * n + "1" + ")" * n)
    add(".[" + "(" * n + "0" + ")" * n + "]", "[9]")
    add("." + "[." * n + "0" + "]" * n, "[9]")
    add(".[" + "(" * n + "0" + ")" * n + ":]", "[9]")
    add("{a:" + "(" * n + "1" + ")" * n + "}")
    add(".[" + "select(" * n + "true" + ")" * n + "]", "[9]")
for a, b in ((32, 32), (32, 33), (63, 1), (1, 63), (64, 1), (0, 64), (33, 32)):
    add("(" * a + "[" * b + "1" + "]" * b + ")" * a)
    add("[" * a + "(" * b + "1" + ")" * b + "]" * a)
for n in (63, 64, 65):
    add("[" + "(" * n + "1" + ")" * n + "," + "(" * n + "1" + ")" * n + "]")
    add("(" + "(" * n + "1" + ")" * n + "),(" + "(" * n + "1" + ")" * n + ")")
    add("{a:" * n + "{}" + "}" * n)
    add(".[" + "(" * n + "0" + ")" * n + ":" + "(" * n + "1" + ")" * n + "]", "[9]")
    add("(" * n + "1" + ")" * n + "+" + "(" * n + "1" + ")" * n)
# chains must not count
add("|".join(["."] * 200), "5")
add(",".join(["1"] * 200))
add("+".join(["1"] * 200))
add(".a" * 200, "{}")
add("." + "[0]" * 100, "[1]")
add("." + "?" * 100, "5")
add("//".join(["1"] * 100))
add(" and ".join(["true"] * 100))
add("-1")
add("- -5")
# dot-led number literals (found via sub_nested cells)
for f, i in [(".5", "null"), (".0", "null"), ("-.5", "null"), (".5e2", "null"),
             (".5+.5", "null"), ("2-.5", "null"), (".[.5]", "[9,8]"), (".[.0]", "[9]"),
             (".5==0.5", "null"), (".5<1", "null"), ("[.5,.25]", "null"),
             ("{a:.5}", "null"), (".e5", "null"), (".5e", "null"), ("..5", "null"),
             (".5.5", "null"), ("-.5e-1", "null"), (".007", "null")]:
    add(f, i)
add("-(1)")
add("{a:1,b:2}")
add("[]")
add("{}")
add(".[0][0][0]", "[[[7]]]")

def run(binpath, filt, inp):
    try:
        p = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return -99, "TIMEOUT"

counts = {"MATCH": 0, "MISSING": 0, "DIFF": 0, "BDIV": 0, "GTDIV": 0}
bad = []
for filt, inp in CELLS:
    rb, ob = run(BJQ, filt, inp)
    rj, oj = run(JQ, filt, inp)
    rl, ol = run(SL, filt, inp)
    ra, oa = run(SA, filt, inp)
    gtdiv = not (rb == rj and ob == oj)
    if gtdiv: counts["GTDIV"] += 1
    bdiv = not (rl == ra and ol == oa)
    if bdiv: counts["BDIV"] += 1
    if rl == rb and ol == ob:
        cls = "MATCH"; counts["MATCH"] += 1
    elif rb == 0 and rl != 0:
        cls = "MISSING"; counts["MISSING"] += 1
    else:
        cls = "DIFF"; counts["DIFF"] += 1
    if cls != "MATCH" or bdiv:
        bad.append((filt[:60], inp[:20], "bjq", rb, ob.strip()[:60],
                    "jq", rj, oj.strip()[:60], "sajq", rl, ol.strip()[:60], cls,
                    "BDIV" if bdiv else "", "GTDIV" if gtdiv else ""))
for b in bad:
    print(" | ".join(str(x) for x in b))
print("SUMMARY", json.dumps(counts), "cells", len(CELLS))

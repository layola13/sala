#!/usr/bin/env python3
# sajq cmp-family acceptance probe (muse 55515 segment 2): GT-first
# differential vs bjq. Classes: MATCH, CAP-RC5, CAPTRY-OK, GT-TIMEOUT
# (sajq dual-backend agree), DIFF.
import hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
GT_TIMEOUT = int(os.environ.get("GT_TIMEOUT", "180"))

def run(binpath, filt, timeout):
    try:
        p = subprocess.run([binpath, "-n", filt], input=b"", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "head": p.stdout[:40].decode("utf-8", "replace"),
                "err": p.stderr.decode("utf-8", "replace")[:100]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "head": "", "err": ""}

def mk(n, inner="0"):
    return "reduce range(%d) as $i (%s; [.])" % (n, inner)

def mko(n, inner="0"):
    return "reduce range(%d) as $i (%s; {a:.})" % (n, inner)

def mkm(n, a, b):
    return "def m(v): reduce range(%d) as $i (v; [.]) ; m(%s) %s m(%s)" % (n, a, "%s", b)

cells = []  # (name, filt, expect) expect in match/cap/captry
for n in (100, 5000, 9000, 50000, 600000, 1000000):
    cells.append(("arr-lt-eq-%d" % n, "def m: %s; m < m" % mk(n), "match"))
    cells.append(("arr-lt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(0) < m(1)" % n, "match"))
    cells.append(("arr-gt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(0) > m(1)" % n, "match"))
    cells.append(("arr-le-%d" % n, "def m: %s; m <= m" % mk(n), "match"))
    cells.append(("arr-ge-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(1) >= m(0)" % n, "match"))
cells.append(("arr-lt-1000001", "def m: %s; m < m" % mk(1000001), "cap"))
cells.append(("trycap-lt", "try (def m: %s; m < m) catch ." % mk(1000001), "captry"))
cells.append(("try-lt-50000", "try (def m: %s; m < m) catch ." % mk(50000), "match"))
for n in (100, 900, 9000):
    cells.append(("obj-lt-eq-%d" % n, "def m: %s; m < m" % mko(n), "match"))
    cells.append(("obj-lt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; {a:.}) ; m(0) < m(1)" % n, "match"))
    cells.append(("obj-keyord-lt-%d" % n, "def m: %s; m < (m | to_entries | reverse | from_entries)" % mko(n), "match"))
cells.append(("obj-lt-keys2", "[{b:1,a:2} < {a:9,b:0}, {a:1} < {a:1,b:0}, {a:2} > {a:1,b:9}, {b:0} > {a:9}]", "match"))
cells.append(("obj-lt-dupkey", "[{a:1,a:2} < {a:2}, {a:2,a:1} < {a:2}]", "match"))
cells.append(("sort-deep-9000", "def m: %s; [m, m] | sort | length" % mk(9000), "match"))
cells.append(("sort-deep-leaf-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(1), m(0)] | sort | .[0] == m(0)", "match"))
cells.append(("sort-deep-50000", "def m(a): reduce range(50000) as $i (a; [.]) ; [m(1), m(0)] | sort | .[0] == m(0)", "match"))
cells.append(("sortby-deep-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [{k:m(1)},{k:m(0)}] | sort_by(.k) | .[0].k == m(0)", "match"))
cells.append(("unique-deep-9000", "def m: %s; [m, m] | unique | length" % mk(9000), "match"))
cells.append(("unique-deep-leaf-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(0), m(1), m(0)] | unique | length", "match"))
cells.append(("bsearch-deep-9000", "def m: %s; [m] | bsearch(m)" % mk(9000), "match"))
cells.append(("bsearch-deep-leaf-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(0), m(1)] | bsearch(m(1))", "match"))
cells.append(("minmax-deep-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(1), m(0)] | [min == m(0), max == m(1)]", "match"))
cells.append(("groupby-deep-9000", "def m: %s; [m, m] | group_by(.) | length" % mk(9000), "match"))
cells.append(("nan-lt", "[(1e999) as $i | ($i-$i) < 1, 1 < ($i-$i), ($i-$i) < ($i-$i), ($i-$i) <= ($i-$i), ($i-$i) > 1, ($i-$i) == ($i-$i)]", "match"))
cells.append(("nan-sort", "[1, ((1e999) as $i | $i-$i), -1, ((1e999) as $i | $i-$i)] | sort | map(tostring)", "match"))
cells.append(("nan-deep-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; ((1e999) as $n | m($n-$n)) < m(0)", "match"))
cells.append(("typerank", "[null < false, false < true, true < 0, 0 < \"\", \"\" < [], [] < {}, [1] < [1,0], [1,0] < [2]]", "match"))
cells.append(("typerank-deep", "def m: %s; [m < \"x\", \"x\" < m, m < {}, m < [m]]" % mk(9000), "match"))
cells.append(("num-lt", "[1 < 1.0, 1.0 <= 1, 0 < -0, -0 <= 0, 1e2 > 99, 0.1 + 0.2 > 0.3]", "match"))
cells.append(("str-lt", "[\"a\" < \"b\", \"abc\" < \"abd\", \"ab\" < \"abc\", \"\" < \"a\", \"Z\" < \"a\"]", "match"))
cells.append(("str-lt-deep-9000", "def m: %s; m < m" % mk(9000, '"x"'), "match"))
cells.append(("str-leaf-deep-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; m(\"a\") < m(\"b\")", "match"))
cells.append(("mixed-lt-9000", "def m: reduce range(9000) as $i (0; if $i % 2 == 0 then [.] else {a:.} end); m < m", "match"))
cells.append(("wide-lt", "[range(100000)] < [range(100000)]", "match"))
cells.append(("wide-lt-leaf", "([range(100000)] | .[99999] = 99998) < [range(100000)]", "match"))
cells.append(("wideobj-lt", "def m: [range(2000) | {(\"k\" + (.|tostring)): .}] | add; m < m", "match"))
cells.append(("arrdiff-cmp-9000", "def m: %s; [m] - [m] | length" % mk(9000), "match"))
cells.append(("def-lt-9000", "def ltdeep: def m: %s; m < m; ltdeep" % mk(9000), "match"))
cells.append(("contains-9000", "def m: %s; m | contains(m)" % mk(9000), "match"))
cells.append(("contains-50000", "def m: %s; m | contains(m)" % mk(50000), "match"))
cells.append(("contains-obj-9000", "def m: %s; m | contains(m)" % mko(9000), "match"))
cells.append(("contains-leaf-false-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; m(0) | contains(m(1))", "match"))
cells.append(("contains-arr-search", "def m: %s; [0, m, 1] | contains([m])" % mk(9000), "match"))
cells.append(("contains-str", "[\"foobar\" | contains(\"oob\"), \"foo\" | contains(\"\"), \"foo\" | contains(\"x\")]", "match"))
cells.append(("contains-trycap", "try (def m: %s; m | contains(m)) catch ." % mk(1000001), "captry"))

fails = 0
for name, filt, expect in cells:
    g = run(BJQ, filt, GT_TIMEOUT)
    l = run(SAJQ, filt, 120)
    a = run(SAJQ_ASM, filt, 120)
    if expect == "cap":
        cls = "CAP-RC5" if (l["rc"] == 5 and a["rc"] == 5) else "DIFF"
    elif expect == "captry":
        ok = (l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"]
               and "recursion limit" in l["head"])
        cls = "CAPTRY-OK" if ok else "DIFF"
    elif g["rc"] == "TIMEOUT":
        cls = "GT-TIMEOUT" if (l["rc"] == a["rc"] and l["sha"] == a["sha"] and l["rc"] == 0) else "DIFF"
    else:
        cls = "MATCH" if (g["rc"] == l["rc"] == a["rc"] and g["sha"] == l["sha"] == a["sha"]) else "DIFF"
    if cls == "DIFF":
        fails += 1
    print(json.dumps({"cell": name, "expect": expect, "class": cls, "gt": g, "llvm": l, "asm": a},
                     ensure_ascii=False), flush=True)
print("CMP_PROBE_DONE fails=%d cells=%d" % (fails, len(cells)), flush=True)
sys.exit(1 if fails else 0)

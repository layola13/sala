#!/usr/bin/env python3
# sajq derec equal explicit-stack acceptance (muse 55515).
# Differential vs live bjq GT, both backends. AUTO cells: GT crash/timeout ->
# cross-backend sha equality + exact length; GT ok -> MATCH required.
# CAP cells: sajq rc5 both backends. CAPTRY: try catches the capacity
# error, both backends rc0 with identical output.
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
fails = []

def run(binpath, filt, timeout=180):
    try:
        p = subprocess.run([binpath, "-n", filt], input=b"", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "head": p.stdout[:60].decode("utf-8", "replace"),
                "err": p.stderr.decode("utf-8", "replace")[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "head": "", "err": ""}

def mk(n, inner="0"):
    return "reduce range(%d) as $i (%s; [.])" % (n, inner)

def mko(n, inner="0"):
    return "reduce range(%d) as $i (%s; {a:.})" % (n, inner)

def cell(name, filt, expect="MATCH", want_len=None, timeout=180):
    g = run(BJQ, filt, timeout=timeout)
    l = run(SAJQ, filt, timeout=timeout)
    a = run(SAJQ_ASM, filt, timeout=timeout)
    gt_crash = isinstance(g["rc"], int) and g["rc"] < 0
    if expect == "CAP":
        ok = (l["rc"] == 5 and a["rc"] == 5)
        cls = "CAP-RC5" if ok else "CAP/BAD"
    elif expect == "CAPTRY":
        ok = (l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"]
              and "recursion limit exceeded" in l["head"])
        cls = "CAPTRY-OK" if ok else "CAPTRY/BAD"
    elif expect == "AUTO" and (gt_crash or g["rc"] == "TIMEOUT"):
        ok = (l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"]
              and (want_len is None or l["len"] == want_len))
        cls = "GT-CRASH/SAJQ-OK" if ok else "GT-CRASH/BAD"
    elif expect == "XBACKEND":
        ok = (l["rc"] == 0 and a["rc"] == 0 and l["sha"] == a["sha"]
              and (want_len is None or l["len"] == want_len))
        cls = "XBACKEND-EQ" if ok else "XBACKEND/BAD"
    else:
        ok = (l["rc"] == g["rc"] and a["rc"] == g["rc"]
              and l["sha"] == g["sha"] and a["sha"] == g["sha"])
        cls = "MATCH" if ok else "DIFF"
    if not ok:
        fails.append("%s %s gt_rc=%s l_rc=%s a_rc=%s l_len=%s a_len=%s gt_len=%s l_head=%r a_head=%r g_head=%r" %
                     (name, cls, g["rc"], l["rc"], a["rc"], l["len"], a["len"], g["len"], l["head"], a["head"], g["head"]))
    print(json.dumps({"cell": name, "class": cls, "gt_rc": g["rc"],
                      "llvm_rc": l["rc"], "asm_rc": a["rc"], "len": l["len"]},
                     ensure_ascii=False), flush=True)

for n in (100, 5000, 9000, 50000, 200000, 600000):
    cell("arr-eq-%d" % n, "def m: %s; m == m" % mk(n))
    cell("arr-neq-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(0) == m(1)" % n)
cell("arr-eq-1000000", "def m: %s; m == m" % mk(1000000), expect="AUTO", want_len=5)
cell("arr-eq-1000001", "def m: %s; m == m" % mk(1000001), expect="CAP")
cell("trycap-eq", "try (def m: %s; m == m) catch ." % mk(1000001), expect="CAPTRY")
cell("try-eq-50000", "try (def m: %s; m == m) catch ." % mk(50000))
for n in (100, 900):
    cell("obj-eq-%d" % n, "def m: %s; m == m" % mko(n))
    cell("obj-keyorder-%d" % n, "def m: %s; m == (m | to_entries | reverse | from_entries)" % mko(n))
cell("obj-eq-9000", "def m: %s; m == m" % mko(9000), expect="AUTO", want_len=5)
cell("obj-eq-50000", "def m: %s; m == m" % mko(50000), expect="AUTO", want_len=5)
cell("obj-neq-900", "def m(a): reduce range(900) as $i (a; {a:.}) ; m(0) == m(1)")
cell("mixed-eq-9000", "def m: reduce range(9000) as $i (0; if $i % 2 == 0 then [.] else {a:.} end); m == m")
cell("mixed-neq-9000", "def m(a): reduce range(9000) as $i (a; if $i % 2 == 0 then [.] else {a:.} end); m(0) == m(1)")
cell("strdeep-50000", "def m: %s; m == m" % mk(50000, '"x"'))
cell("booldeep-50000", "def m: %s; m == m" % mk(50000, "true"))
cell("nulldeep-50000", "def m: %s; m == m" % mk(50000, "null"))
cell("emptyarr-deep-50000", "def m: %s; m == m" % mk(50000, "[]"))
cell("emptyobj-deep-50000", "def m: %s; m == m" % mk(50000, "{}"))
cell("neq-op-50000", "def m: %s; m != m" % mk(50000))
cell("arrdiff-50000", "def m: %s; [m] - [m]" % mk(50000))
cell("arrdiff-neq-50000", "def m(a): reduce range(50000) as $i (a; [.]) ; [m(0)] - [m(1)] | length")
cell("index-50000", "def m: %s; [m] | index(m)" % mk(50000))
cell("index-neq-50000", "def m(a): reduce range(50000) as $i (a; [.]) ; [m(0)] | index(m(1))")
cell("wide-eq", "[range(100000)] == [range(100000)]")
cell("wide-neq-last", "[range(100000)] == [range(99999), 7]")
cell("wideobj-eq", "([range(2000) | {key: (\"k\" + tostring), value: .}] | from_entries) == ([range(2000) | {key: (\"k\" + tostring), value: .}] | from_entries)")
cell("wideobj-neq", "([range(2000) | {key: (\"k\" + tostring), value: .}] | from_entries) == ([range(2000) | {key: (\"k\" + tostring), value: (. + 1)}] | from_entries)")
cell("dupkey", "[{a:1,a:2} == {a:2}, {a:1,a:2} == {a:1}, {a:1} == {a:1,a:1}]")
cell("nan-eq", "[(0/0) == (0/0), [0/0] == [0/0], (0/0) != (0/0)]")
cell("num-eq", "[1 == 1.0, 0 == -0, 1e2 == 100, 0.1 + 0.2 == 0.3]")
cell("scalar-mix", "[1 == \"1\", true == 1, null == false, [] == {}, \"\" == []]")
cell("def-eq-50000", "def m: %s; def e: m == m; e" % mk(50000))
cell("nested-eq", "def m: %s; [m == m, [m] == [m]]" % mk(9000))

print("EQUAL_PROBE_DONE fails=%d" % len(fails), flush=True)
for f in fails:
    print("FAIL", f, flush=True)

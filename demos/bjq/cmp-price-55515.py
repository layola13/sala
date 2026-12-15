#!/usr/bin/env python3
# sajq cmp-family pricing (muse 55515 segment 2): current guard behaviour
# vs live bjq GT. Records rc/sha per backend; pricing only, no judgement.
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, filt, timeout=90):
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

cells = []
for n in (100, 5000, 7900, 8000, 9000, 50000, 200000):
    cells.append(("arr-lt-eq-%d" % n, "def m: %s; m < m" % mk(n)))
    cells.append(("arr-lt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(0) < m(1)" % n))
    cells.append(("arr-gt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; [.]) ; m(1) > m(0)" % n))
    cells.append(("arr-le-%d" % n, "def m: %s; m <= m" % mk(n)))
for n in (100, 900, 9000):
    cells.append(("obj-lt-eq-%d" % n, "def m: %s; m < m" % mko(n)))
    cells.append(("obj-lt-leaf-%d" % n, "def m(a): reduce range(%d) as $i (a; {a:.}) ; m(0) < m(1)" % n))
    cells.append(("obj-keyord-lt-%d" % n, "def m: %s; m < (m | to_entries | reverse | from_entries)" % mko(n)))
cells.append(("sort-deep-9000", "def m: %s; [m, m] | sort | length" % mk(9000)))
cells.append(("sort-deep-leaf-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(1), m(0)] | sort | .[0] == m(0)"))
cells.append(("unique-deep-9000", "def m: %s; [m, m] | unique | length" % mk(9000)))
cells.append(("bsearch-deep-9000", "def m: %s; [m] | bsearch(m)" % mk(9000)))
cells.append(("minmax-deep-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; [m(1), m(0)] | [min == m(0), max == m(1)]"))
cells.append(("groupby-deep-9000", "def m: %s; [m, m] | group_by(.) | length" % mk(9000)))
cells.append(("contains-9000", "def m: %s; m | contains(m)" % mk(9000)))
cells.append(("contains-leaf-9000", "def m(a): reduce range(9000) as $i (a; [.]) ; m(0) | contains(m(0))"))
cells.append(("contains-obj-9000", "def m: %s; m | contains(m)" % mko(9000)))
cells.append(("try-lt-9000", "try (def m: %s; m < m) catch ." % mk(9000)))
cells.append(("nan-lt", "[(0/0) < 1, 1 < (0/0), (0/0) < (0/0), (0/0) <= (0/0)]"))
cells.append(("nan-sort", "[1, (0/0), -1, (0/0)] | sort | map(if . != . then \"nan\" else . end)"))
cells.append(("typerank", "[null < false, false < true, true < 0, 0 < \"\", \"\" < [], [] < {}]"))
cells.append(("str-lt-deep", "def m: %s; m < m" % mk(9000, '"x"')))
cells.append(("mixed-lt-9000", "def m: reduce range(9000) as $i (0; if $i % 2 == 0 then [.] else {a:.} end); m < m"))
cells.append(("wide-lt", "[range(100000)] < [range(100000)]"))
cells.append(("wide-lt-leaf", "([range(100000)] | .[99999] = 99998) < [range(100000)]"))

for name, filt in cells:
    g = run(BJQ, filt)
    l = run(SAJQ, filt)
    a = run(SAJQ_ASM, filt)
    print(json.dumps({"cell": name, "gt": g, "llvm": l, "asm": a}, ensure_ascii=False), flush=True)
print("PRICE_DONE", flush=True)

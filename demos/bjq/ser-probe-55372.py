#!/usr/bin/env python3
# sajq derec ser explicit-stack acceptance (muse 55372).
# Differential vs live bjq GT, both backends. AUTO cells: GT crash ->
# cross-backend sha equality + exact length; GT ok -> MATCH required.
# CAP cells: sajq rc5 both backends. CAPTRY: try catches the capacity
# error, both backends rc0 with identical output.
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
fails = []

def run(binpath, args, inp=b"null", timeout=180):
    try:
        p = subprocess.run([binpath] + args, input=inp, capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "len": len(p.stdout), "head": p.stdout[:60].decode("utf-8", "replace"),
                "err": p.stderr.decode("utf-8", "replace")[:120]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "head": "", "err": ""}

def build(n, inner="0"):
    return "reduce range(%d) as $i (%s; [.])" % (n, inner)

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def cell(name, args, expect="MATCH", want_len=None, timeout=180):
    g = run(BJQ, args, timeout=timeout)
    l = run(SAJQ, args, timeout=timeout)
    a = run(SAJQ_ASM, args, timeout=timeout)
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
        fails.append("%s %s gt_rc=%s l_rc=%s a_rc=%s l_len=%s a_len=%s gt_len=%s" %
                     (name, cls, g["rc"], l["rc"], a["rc"], l["len"], a["len"], g["len"]))
    print(json.dumps({"cell": name, "class": cls, "gt_rc": g["rc"],
                      "llvm_rc": l["rc"], "asm_rc": a["rc"], "len": l["len"]},
                     ensure_ascii=False), flush=True)

# tojson arr depth ladder (full-byte sha vs GT)
for n in (100, 9000, 50000, 200000):
    cell("tojson-arr-%d" % n, ["-c", build(n) + "|tojson"])
cell("tojson-arr-600000", ["-c", build(600000) + "|tojson"], expect="AUTO", timeout=300)
cell("tojson-arr-1000000", ["-c", build(1000000) + "|tojson|length"], expect="XBACKEND", timeout=300)
cell("tojson-arr-1000001", ["-c", build(1000001) + "|tojson|length"], expect="CAP", timeout=300)
# tostring / interp / @json share ser
cell("tostring-50000", ["-c", build(50000) + "|tostring|length"])
cell("interp-50000", ["-c", build(50000) + '|"\\(.)"|length'])
cell("atjson-50000", ["-r", build(50000) + "|@json"])
cell("tostring-str", ["-c", '"abc"|tostring'])
cell("tostring-num", ["-c", "1.5e300|tostring"])
# obj paths: key order, escaped keys, multi-key
cell("tojson-obj-9000", ["-c", buildobj(9000) + "|tojson"])
cell("tojson-obj-10000", ["-c", buildobj(10000) + "|tojson|length"])
cell("tojson-obj-100000", ["-c", buildobj(100000) + "|tojson|length"], expect="XBACKEND", timeout=300)
cell("tojson-obj-1000001", ["-c", buildobj(1000001) + "|tojson|length"], expect="CAP", timeout=300)
cell("tojson-obj2-2000", ["-c", "reduce range(2000) as $i (0; {b:.,a:1})|tojson"])
cell("tojson-esckey-1000", ["-c", 'reduce range(1000) as $i (0; {"a\\nb\\u0001":.})|tojson'])
cell("tojson-keyorder", ["-c", "{b:1,a:2,c:[3,{y:1,x:2}]}|tojson"])
# mixed nesting and scalar variety at depth
cell("tojson-mix-5000", ["-c", "reduce range(5000) as $i (0; if $i%2==0 then [.] else {a:.} end)|tojson"])
cell("tojson-numdeep-1000", ["-c", build(1000, "123456789012345678901234567890") + "|tojson"])
cell("tojson-strdeep-1000", ["-c", build(1000, '"x\\n\\u0001y"') + "|tojson"])
cell("tojson-emptydeep-1000", ["-c", build(1000, "[]") + "|tojson"])
cell("tojson-emptyobj-1000", ["-c", build(1000, "{}") + "|tojson"])
cell("tojson-booldeep-1000", ["-c", build(1000, "true") + "|tojson"])
cell("tojson-nulldeep-1000", ["-c", build(1000, "null") + "|tojson"])
# wide (breadth) ser
cell("tojson-wide", ["-c", "[range(10000)]|tojson|length"])
cell("tojson-wideobj", ["-c", "reduce range(2000) as $i ({}; .[\"k\"+($i|tostring)]=$i)|tojson|length"])
# try / error recovery around ser
cell("tojson-try-50000", ["-c", "try (%s|tojson) catch ." % build(50000)])
cell("tojson-trycap", ["-c", "try (%s|tojson|length) catch ." % build(1000001)], expect="CAPTRY", timeout=300)
cell("ser-recover", ["-c", "[(try (%s|tojson) catch .), (%s|tojson|length)]" % (build(1000001), build(100))], expect="CAPTRY", timeout=300)
# ser inside def and roundtrip
cell("ser-def-50000", ["-c", "def f: tojson; %s|f|length" % build(50000)])
cell("ser-roundtrip-100", ["-c", build(100) + "|tojson|fromjson|tojson|length"])
cell("ser-nested-ser", ["-c", build(1000) + "|tojson|tojson|length"])

print("SER_PROBE_DONE fails=%d" % len(fails))
for f in fails:
    print("FAIL", f)

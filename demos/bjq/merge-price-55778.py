#!/usr/bin/env python3
# sajq merge-family pricing probe (muse 55778): GT-first differential vs bjq.
# Classes: MATCH, GUARD-RC5 (sajq rc5, GT ok), CRASH (sajq rc<0), GT-SLOW
# (GT timeout/killed, sajq dual agree), DIFF.
import hashlib, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
GT_TIMEOUT = int(os.environ.get("GT_TIMEOUT", "120"))
def run(binpath, filt, timeout):
    t0=time.time()
    try:
        p = subprocess.run([binpath, "-n", filt], input=b"", capture_output=True, timeout=timeout)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:16], "len": len(p.stdout), "secs": round(time.time()-t0,1)}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "", "len": 0, "secs": round(time.time()-t0,1)}
def mko(n, inner="0"):
    return "reduce range(%d) as $i (%s; {a:.})" % (n, inner)
def mk2(n, a, b):
    return "def m(v): reduce range(%d) as $i (v; {a:.}) ; m(%s) * m(%s)" % (n, a, b)
cells=[]
for n in (100, 900, 2000, 9000, 50000):
    cells.append(("merge-deep-eq-%d"%n, mk2(n,"0","0")))
    cells.append(("merge-deep-leaf-%d"%n, mk2(n,"0","1")))
    cells.append(("merge-plus-deep-%d"%n, "def m(v): reduce range(%d) as $i (v; {a:.}) ; m(0) + m(1)"%n))
cells.append(("merge-wideobj", "def m: [range(2000) | {(\"k\" + (.|tostring)): .}] | add; m * m"))
cells.append(("merge-wideobj-plus", "def m: [range(2000) | {(\"k\" + (.|tostring)): .}] | add; m + {k1999: -1}"))
cells.append(("merge-semantics", "[{a:{b:1,c:2}} * {a:{b:9}}, {a:1} * {a:{b:2}}, {a:{b:2}} * {a:1}, {a:[1]} * {a:[2]}, {} * {a:1}, {a:1} * {}, {a:{b:{c:1}}} * {a:{b:{d:2}}}]"))
cells.append(("merge-keyord", "[{b:1,a:2} * {a:9,c:3}, {a:1,b:2} + {b:9,c:3}]"))
cells.append(("merge-try-deep", "try (def m(v): reduce range(9000) as $i (v; {a:.}) ; m(0) * m(1)) catch ."))
cells.append(("merge-arr-plus-deep", "def m(v): reduce range(9000) as $i (v; [.]) ; m(0) + m(1) | length"))
cells.append(("merge-add-deep", "def m(v): reduce range(900) as $i (v; {a:.}) ; [m(0), m(1)] | add"))
fails=0
for name, filt in cells:
    gt = run(BJQ, filt, GT_TIMEOUT)
    lv = run(SAJQ, filt, 60)
    asm = run(SAJQ_ASM, filt, 60)
    dual = (lv["rc"]==asm["rc"] and lv["sha"]==asm["sha"])
    if gt["rc"] in ("TIMEOUT",-9):
        cls = "GT-SLOW" if dual else "DIFF"
    elif lv["rc"]<0 or asm["rc"]<0:
        cls="CRASH"
    elif lv["rc"]==5 and gt["rc"]==0:
        cls="GUARD-RC5"
    elif lv["rc"]==gt["rc"] and lv["sha"]==gt["sha"] and dual:
        cls="MATCH"
    else:
        cls="DIFF"
    if cls in ("DIFF","CRASH"): fails+=1
    print(json.dumps({"cell":name,"class":cls,"gt":gt,"llvm":lv,"asm":asm}), flush=True)
print("PRICE_DONE fails=%d cells=%d"%(fails,len(cells)), flush=True)

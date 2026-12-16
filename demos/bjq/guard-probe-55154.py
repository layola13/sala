#!/usr/bin/env python3
# Frame-cost guard probes (muse 55154): fail-before = costprobe.out /
# costprobe2.out (asm rc-11 at crash bounds). Pass-after expectations:
#  - crash shapes at 4095: clean rc5 recursion-limit, no signal, both backends
#  - simple def shapes at 4095: rc0, stdout == GT (no false reject)
#  - mid depths below guard reject point: rc0 == GT
import subprocess, sys
ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
GT = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b, f):
    try:
        p = subprocess.run([b, "-c", f], input=b"null", capture_output=True, timeout=30)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return "TO", b""
# (name, template, depth, expect) expect: rc5 | match
CELLS = [
    ("big6", "def f: if .>0 then (.-1|f)+(.+1)+(.+2)+(.+3)+(.+4)+(.+5)+(.+6) else 0 end; %d|f", 4095, "rc5"),
    ("big6-mid", "def f: if .>0 then (.-1|f)+(.+1)+(.+2)+(.+3)+(.+4)+(.+5)+(.+6) else 0 end; %d|f", 1500, "match"),
    ("big3", "def f: if .>0 then (.-1|f)+(.+1)+(.+2)+(.+3) else 0 end; %d|f", 4095, "rc5"),
    ("arr", "def f: if .>0 then [.-1|f, .] | .[0]+1 else 0 end; %d|f", 4095, "rc5"),
    ("obj", "def f: if .>0 then {a:(.-1|f)} | .a+1 else 0 end; %d|f", 4095, "rc5"),
    ("binop2", "def f: if .>0 then ((.-1|f)+1)+2 else 0 end; %d|f", 4095, "rc5"),
    ("binop2-mid", "def f: if .>0 then ((.-1|f)+1)+2 else 0 end; %d|f", 3000, "match"),
    ("binop8", "def f: if .>0 then ((((((((.-1|f)+1)+2)+3)+4)+5)+6)+7)+8 else 0 end; %d|f", 4095, "rc5"),
    ("arr2", "def f: if .>0 then [[.-1|f]] | .[0][0] else 0 end; %d|f", 4095, "rc5"),
    ("obj2", "def f: if .>0 then {a:{b:(.-1|f)}} | .a.b else 0 end; %d|f", 4095, "rc5"),
    ("try2", "def f: if .>0 then try (try (.-1|f) catch 0) catch 0 else 0 end; %d|f", 4095, "match"),  # guard5: stack bound > defcall cap 4096, completes rc0 == GT (preguard bound 3616 crashed)
    ("comma", "def f: if .>0 then ((.-1|f),0) | . else 0 end; %d|f", 4095, "rc5"),
    ("neg", "def f: if .>0 then -(-(.-1|f)) else 0 end; %d|f", 4095, "rc5"),
    ("arrbinop", "def f: if .>0 then [((.-1|f)+1)+2] | .[0] else 0 end; %d|f", 4095, "rc5"),
    ("nontail1", "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f", 4095, "match"),
    ("tail", "def f: if .>0 then .-1|f else . end; %d|f", 4095, "match"),
    ("try1", "def f: if .>0 then try (.-1|f) catch 0 else 0 end; %d|f", 4095, "match"),
    ("if2", "def f: if .>0 then if .>1 then (.-1|f) else 0 end else 0 end; %d|f", 4095, "match"),
    ("binop1", "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f", 4095, "match"),
    ("reduce3", "def f: if .>0 then (.-1|f) + (reduce range(3) as $i (0; .+1)) else 0 end; %d|f", 4095, "match"),
    ("deepexpr", "def f: if .>0 then (.-1|f) + ((.+1)+((.+2)+((.+3)+(.+4)))) else 0 end; %d|f", 4095, "match"),
    ("strinterp", "def f: if .>0 then (.-1|f) + (\"x\\(.)\"|length) else 0 end; %d|f", 4095, "match"),
    ("nestedcall", "def g: .+1; def f: if .>0 then (.-1|f|g)+1 else 0 end; %d|f", 4095, "rc5"),
    ("pipechain", "def f: if .>0 then .-1|f|.+1|.+1|.+1|.+1|.+1 else 0 end; %d|f", 4095, "rc5"),
    ("sel", "def f: if .>0 then (.-1|f) | select(.>=0) else 0 end; %d|f", 4095, "rc5"),
    ("mutual", "def g: if .>0 then (.-1|f)+1 else 0 end; def f: if .>0 then (.-1|g)+1 else 0 end; %d|f", 4095, "match"),
    ("closure", "def f(g): if .>0 then (.-1|f(g))+1 else 0 end; 4095|f(.+0)", None, "match"),
    ("maprec", "def f: if .>0 then [.-1|f]|map(.+1)|.[0] else 0 end; %d|f", 4095, "rc5"),
    ("maprec-mid", "def f: if .>0 then [.-1|f]|map(.+1)|.[0] else 0 end; %d|f", 2000, "match"),
]
fails = 0
for name, tmpl, depth, expect in CELLS:
    f = tmpl % depth if depth is not None else tmpl
    grc, gout = run(GT, f)
    for tag, b in (("asm", ASM), ("llvm", LLVM)):
        rc, out = run(b, f)
        ok = False
        if expect == "rc5":
            ok = (rc == 5)
        else:
            ok = (rc == grc and out == gout)
        sig = rc if isinstance(rc, int) and rc < 0 else 0
        if sig: ok = False
        print("%s %s rc=%s gt_rc=%s expect=%s %s" % (name, tag, rc, grc, expect, "PASS" if ok else "FAIL"), flush=True)
        if not ok: fails += 1
print("GUARD_PROBE_DONE fails=%d cells=%d" % (fails, len(CELLS) * 2))
sys.exit(1 if fails else 0)

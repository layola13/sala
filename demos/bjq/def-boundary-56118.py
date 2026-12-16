#!/usr/bin/env python3
# muse 56118 def boundary pin: exact recursion-limit thresholds, GT vs sajq.
import json, os, subprocess

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = {"gt": BJQ, "llvm": os.path.join(HERE, "sajq"), "asm": os.path.join(HERE, "sajq-asm")}

FORMS = {
    "tail": "def f: if .>0 then .-1|f else . end; %d|f",
    "nontail": "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f",
    "gen-comma": "def f: if .>0 then (.-1|f),. else . end; %d|f|add",
    "mutual": "def even: if .==0 then true else .-1|odd end; def odd: if .==0 then false else .-1|even end; %d|even",
    "param": "def f(g): if .>0 then .-1|f(g) else g end; %d|f(7)",
    "dollar": "def f($x): if .>0 then .-1|f($x) else $x end; %d|f(9)",
    "try-tail": "def f: if .>0 then try (.-1|f) catch . else . end; %d|f",
    "arr": "def f: if .>0 then [.-1|f] else 0 end; %d|f|tojson|length",
    "nested-call": "def g: .+1; def f: if .>0 then .-1|g|f else . end; %d|f",
    "big6": "def f: if .>0 then . as $a|. as $b|. as $c|. as $d|. as $e|. as $g|($a-1|f) else . end; %d|f",
}

def rc(binpath, filt):
    try:
        p = subprocess.run([binpath, "-c", filt], input=b"null", capture_output=True, timeout=20)
        return p.returncode, p.stdout.decode(errors="replace").strip()[:40], p.stderr.decode(errors="replace").strip()[:80]
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", ""

def threshold(binpath, tmpl):
    # largest N with rc==0 and no limit-error output; search 1..20000
    def ok(n):
        r, out, err = rc(binpath, tmpl % n)
        if r != 0:
            return False
        if "recursion limit" in out or "recursion limit" in err:
            return False
        return True
    lo, hi = 1, 20000
    if ok(hi):
        return ">20000", rc(binpath, tmpl % hi)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return lo, rc(binpath, tmpl % hi)

for name, tmpl in FORMS.items():
    row = {"form": name}
    for bname, b in BINS.items():
        th, over = threshold(b, tmpl)
        row[bname] = {"max_ok": th, "over_rc": over[0], "over_out": over[1], "over_err": over[2]}
    print(json.dumps(row, ensure_ascii=False), flush=True)
print(json.dumps({"BOUNDARY_DONE": True}), flush=True)

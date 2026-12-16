#!/usr/bin/env python3
# muse 56118 def billing pin: GT frame-charge rules for closure params
# and wrapper constructs. GT only (bjq), bisection per form.
import json, subprocess

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"

FORMS = {
    "param1": "def f(g): if .>0 then .-1|f(g) else g end; %d|f(7)",
    "param2": "def f(g;h): if .>0 then .-1|f(g;h) else g+h end; %d|f(1;2)",
    "param3": "def f(g;h;k): if .>0 then .-1|f(g;h;k) else g end; %d|f(1;2;3)",
    "mix-dollar-closure": "def f($x;g): if .>0 then .-1|f($x;g) else g end; %d|f(1;2)",
    "closure-arg-expr": "def f(g): if .>0 then .-1|f(.+0) else g end; %d|f(7)",
    "closure-invoke-per-level": "def f(g): if .>0 then (.-1|f(g))+(g) else g end; %d|f(1)",
    "apply-closure": "def apply(g): g; def f: if .>0 then .-1|apply(f) else . end; %d|f",
    "map-wrap": "def f: if .>0 then [.-1]|map(f)|.[0] else . end; %d|f",
    "limit-wrap": "def f: if .>0 then limit(1;.-1|f) else . end; %d|f",
    "alt-wrap": "def f: if .>0 then (.-1|f) // 99 else . end; %d|f",
    "opt-wrap": "def f: if .>0 then (.-1|f)? else . end; %d|f",
    "obj-wrap": "def f: if .>0 then {a:(.-1|f)}|.a else . end; %d|f",
    "interp-wrap": "def f: if .>0 then \"\\(.-1|f)\"|tonumber else . end; %d|f",
    "comma-left": "def f: if .>0 then (.-1|f),. else . end; %d|f|last",
    "comma-right": "def f: if .>0 then .,(.-1|f) else . end; %d|f|last",
    "try-catch-recurse": "def f: if .>0 then try error catch (.-1|f) else . end; %d|f",
    "nested-defcall-arg": "def g: .+1; def f($x): if .>0 then .-1|f(g) else $x end; %d|f(0)",
    "reduce-wrap": "def f: if .>0 then reduce . as $i (.-1; f) else . end; %d|f",
    "while-wrap": "def f: if .>0 then [while(.>0;.-1)]|last|f else . end; %d|f",
    "defstmt-inner": "def f: if .>0 then def g: .-1; g|f else . end; %d|f",
}

def rc(filt):
    try:
        p = subprocess.run([BJQ, "-c", filt], input=b"null", capture_output=True, timeout=20)
        return p.returncode, p.stdout.decode(errors="replace").strip()[:40], p.stderr.decode(errors="replace").strip()[:80]
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", ""

def threshold(tmpl):
    def ok(n):
        r, out, err = rc(tmpl % n)
        if r != 0:
            return False
        if "recursion limit" in out or "recursion limit" in err:
            return False
        return True
    lo, hi = 1, 20000
    if ok(hi):
        return ">20000", rc(tmpl % hi)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return lo, rc(tmpl % hi)

for name, tmpl in FORMS.items():
    th, over = threshold(tmpl)
    print(json.dumps({"form": name, "gt_max_ok": th, "over_rc": over[0], "over_out": over[1], "over_err": over[2]}, ensure_ascii=False), flush=True)
print(json.dumps({"BILLING_DONE": True}), flush=True)

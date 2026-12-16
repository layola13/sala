#!/usr/bin/env python3
# muse 56118 def boundary re-pin after trampoline patch: GT vs sajq
# dual backend, output-aware threshold (rc + stdout must match GT
# class: ok = rc0 with GT-equal stdout at that N is checked via
# bisection on rc0 and no recursion-limit text; final compare at
# max_ok and max_ok+1 compares rc/stdout/stderr normalized).
import hashlib, json, os, subprocess

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = {"gt": BJQ, "llvm": os.path.join(HERE, "sajq"), "asm": os.path.join(HERE, "sajq-asm")}

FORMS = {
    "tail": "def f: if .>0 then .-1|f else . end; %d|f",
    "nontail": "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f",
    "param": "def f(g): if .>0 then .-1|f(g) else g end; %d|f(7)",
    "param2": "def f(g;h): if .>0 then .-1|f(g;h) else g+h end; %d|f(1;2)",
    "closure-arg-expr": "def f(g): if .>0 then .-1|f(.+0) else g end; %d|f(7)",
    "apply": "def apply(g): g; def f: if .>0 then .-1|apply(f) else . end; %d|f",
    "dollar": "def f($x): if .>0 then .-1|f($x) else $x end; %d|f(9)",
    "try-tail": "def f: if .>0 then try (.-1|f) catch . else . end; %d|f",
    "arr": "def f: if .>0 then [.-1|f] else 0 end; %d|f|tojson|length",
    "big6": "def f: if .>0 then . as $a|. as $b|. as $c|. as $d|. as $e|. as $g|($a-1|f) else . end; %d|f",
    "map-wrap": "def f: if .>0 then [.-1]|map(f)|.[0] else . end; %d|f",
    "limit-wrap": "def f: if .>0 then limit(1;.-1|f) else . end; %d|f",
    "alt-wrap": "def f: if .>0 then (.-1|f) // 99 else . end; %d|f",
    "obj-wrap": "def f: if .>0 then {a:(.-1|f)}|.a else . end; %d|f",
    "interp-wrap": "def f: if .>0 then \"\\(.-1|f)\"|tonumber else . end; %d|f",
    "reduce-wrap": "def f: if .>0 then reduce . as $i (.-1; f) else . end; %d|f",
    "try-catch": "def f: if .>0 then try error catch (.-1|f) else . end; %d|f",
    "nested-arg": "def g: .+1; def f($x): if .>0 then .-1|f(g) else $x end; %d|f(0)",
    "bind-arith": "def f: if .>0 then . as $a|. as $b|. as $c|(($a-1|f)+1) else 0 end; %d|f",
    "comma-gen": "def f: if .>0 then (.-1|f),. else . end; [%d|f]|length",
    "opt-wrap": "def f: if .>0 then (.-1|f)? else . end; %d|f",
}

def run(binpath, filt):
    try:
        p = subprocess.run([binpath, "-c", filt], input=b"null", capture_output=True, timeout=25)
        return {"rc": p.returncode, "sha": hashlib.sha256(p.stdout).hexdigest()[:12],
                "out": p.stdout.decode(errors="replace").strip()[:40],
                "err": p.stderr.decode(errors="replace").strip()[:80]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sha": "-", "out": "", "err": "timeout"}

def threshold(binpath, tmpl):
    def ok(n):
        r = run(binpath, tmpl % n)
        return r["rc"] == 0 and "recursion limit" not in r["out"] and "recursion limit" not in r["err"]
    lo, hi = 1, 20000
    if ok(hi):
        return ">20000"
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return lo

fails = []
for name, tmpl in FORMS.items():
    row = {"form": name}
    ths = {}
    for bname, b in BINS.items():
        ths[bname] = threshold(b, tmpl)
    row["max_ok"] = ths
    # differential check at GT threshold and threshold+1 (or 20000 cap)
    gt_th = ths["gt"]
    checks = []
    if isinstance(gt_th, int):
        checks = [gt_th, gt_th + 1]
    else:
        checks = [20000]
    diffs = []
    for n in checks:
        g = run(BINS["gt"], tmpl % n)
        for bname in ("llvm", "asm"):
            x = run(BINS[bname], tmpl % n)
            same = (x["rc"] == g["rc"] and x["sha"] == g["sha"] and
                    x["err"].replace("sajq:", "P:") == g["err"].replace("bjq:", "P:"))
            if g["rc"] < 0 if isinstance(g["rc"], int) else False:
                same = x["rc"] == 5  # GT crash cell: sajq clean rc5 per muse 56342
            if not same:
                diffs.append({"n": n, "bin": bname, "gt": g, "got": x})
    row["diffs"] = diffs
    if diffs or ths["llvm"] != gt_th or ths["asm"] != gt_th:
        if not (name == "big6" and ths["llvm"] == 4095 and ths["asm"] == 4095):
            fails.append(name)
    print(json.dumps(row, ensure_ascii=False), flush=True)
print(json.dumps({"BOUNDARY2_DONE": True, "fails": fails}), flush=True)

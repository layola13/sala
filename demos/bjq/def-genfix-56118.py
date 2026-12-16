#!/usr/bin/env python3
import subprocess, json
BINS = {"gt": "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq", "llvm": "./sajq", "asm": "./sajq-asm"}
def rc(b, f):
    try:
        p = subprocess.run([b, "-c", f], input=b"null", capture_output=True, timeout=20)
        return p.returncode, p.stdout.decode(errors="replace").strip()[:40], p.stderr.decode(errors="replace").strip()[:80]
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", ""
def th(b, tmpl):
    def ok(n):
        r, o, e = rc(b, tmpl % n)
        return r == 0 and "recursion limit" not in o and "recursion limit" not in e
    lo, hi = 1, 20000
    if ok(hi):
        return ">20000", rc(b, tmpl % hi)
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if ok(m):
            lo = m
        else:
            hi = m
    return lo, rc(b, tmpl % hi)
for name, tmpl in [("gen-collect", "def f: if .>0 then (.-1|f),. else . end; [%d|f]|add"),
                   ("gen-limit", "def f: if .>0 then (.-1|f),. else . end; limit(3;%d|f)"),
                   ("reduce-ctx", "def f: if .>0 then .-1|f else . end; reduce range(3) as $i (%d; f)")]:
    row = {"form": name}
    for bn, b in BINS.items():
        t, ov = th(b, tmpl)
        row[bn] = {"max_ok": t, "over_rc": ov[0], "over_out": ov[1], "over_err": ov[2]}
    print(json.dumps(row, ensure_ascii=False), flush=True)
print(json.dumps({"GENFIX_DONE": True}), flush=True)

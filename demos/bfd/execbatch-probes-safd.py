#!/usr/bin/env python3
"""Differential -x spawn-failure batch probes: bfd ground truth vs
safd (llvm+asm). Pinned rule (2026-12-14, muse 53180 F batch): -x
results are processed in batches of 8*threads; a spawn failure prints
once for the failing result and aborts the rest of its batch; exit
nonzero is silent and does not abort. Program-name identity is
normalized before comparing rc/stdout(sorted)/stderr.
Usage: python3 execbatch-probes-safd.py
"""
import subprocess, os, sys, shutil
ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bin", "bfd"); S = os.path.join(ROOT, "safd"); A = os.path.join(ROOT, "safd-asm")
def norm(x): return x.replace("bfd: ", "safd: ").replace("Usage: bfd", "Usage: safd")
def run(b, args, cwd):
    r = subprocess.run([b] + args, cwd=cwd, capture_output=True, text=True, timeout=60)
    return r.returncode, sorted(r.stdout.splitlines()), norm(r.stderr)
def build(base, spec):
    shutil.rmtree(base, ignore_errors=True); os.makedirs(base)
    for name, kind in spec:
        p = os.path.join(base, name); os.makedirs(os.path.dirname(p), exist_ok=True)
        if kind == "x0": open(p, "w").write("#!/bin/sh\necho RAN_" + name + "\n"); os.chmod(p, 0o755)
        elif kind == "x1": open(p, "w").write("#!/bin/sh\necho RAN_" + name + "\nexit 1\n"); os.chmod(p, 0o755)
        elif kind == "badinterp": open(p, "w").write("hi\n"); os.chmod(p, 0o755)
        else: open(p, "w").write("x")
CASES = []
# corpus A: 100 plain files (batch counts across threads)
build("/tmp/xhj-eb-a", [(f"f{i}", "f") for i in range(100)])
for j in ["1", "2", "4", "8", "0"]:
    CASES.append((f"A-j{j}-notfound", ["-j", j, "-x", "no-such-cmd-xyz"], "/tmp/xhj-eb-a"))
    CASES.append((f"A-j{j}-notfound-pat", ["-j", j, "f1", "-x", "no-such-cmd-xyz"], "/tmp/xhj-eb-a"))
CASES.append(("A-default-notfound", ["-x", "no-such-cmd-xyz"], "/tmp/xhj-eb-a"))
CASES.append(("A-j1-X-notfound", ["-j", "1", "-X", "no-such-cmd-xyz"], "/tmp/xhj-eb-a"))
CASES.append(("A-j1-ls", ["-j", "1", "-l"], "/tmp/xhj-eb-a"))
# corpus B: mixed executable / non-executable (batch abort semantics)
spec = []
for i in range(20):
    spec.append((f"m{i:02d}", "x0" if i % 5 == 3 else ("x1" if i % 5 == 1 else "f")))
build("/tmp/xhj-eb-b", spec)
for j in ["1", "2", "8"]:
    CASES.append((f"B-j{j}-selfexec", ["-j", j, "-x", "./{}"], "/tmp/xhj-eb-b"))
    CASES.append((f"B-j{j}-false", ["-j", j, "-x", "false"], "/tmp/xhj-eb-b"))
    CASES.append((f"B-j{j}-echo", ["-j", j, "-x", "echo", "hi"], "/tmp/xhj-eb-b"))
# corpus C: bad-interp scripts (os error 8) + subdirs + empty
build("/tmp/xhj-eb-c", [(f"s{i}", "badinterp") for i in range(10)] + [("sub/t0", "f"), ("sub/t1", "x0")])
for j in ["1", "3"]:
    CASES.append((f"C-j{j}-selfexec", ["-j", j, "-x", "./{}"], "/tmp/xhj-eb-c"))
    CASES.append((f"C-j{j}-runsh", ["-j", j, "-x", "./s0"], "/tmp/xhj-eb-c"))
build("/tmp/xhj-eb-empty", [])
CASES.append(("empty-notfound", ["-x", "no-such-cmd-xyz"], "/tmp/xhj-eb-empty"))
CASES.append(("empty-selfexec", ["-j", "1", "-x", "./{}"], "/tmp/xhj-eb-empty"))
# probe-corpus exec cells (293 F cells, default threads)
CASES.append(("pc-exec-notfound", ["-x", "no-such-cmd-xyz", "a.txt"], os.path.join(ROOT, "probe-corpus")))
bad = 0
for name, args, cwd in CASES:
    b = run(B, args, cwd); s = run(S, args, cwd); a = run(A, args, cwd)
    # stderr line order can vary under parallel GT for placeholder
    # argv0; compare sorted stderr lines for j>1 selfexec cases.
    if "selfexec" in name and "-j" in args and args[args.index("-j") + 1] not in ("1",):
        b = (b[0], b[1], sorted(b[2].splitlines())); s = (s[0], s[1], sorted(s[2].splitlines())); a = (a[0], a[1], sorted(a[2].splitlines()))
    if not (b == s == a):
        bad += 1
        print("DIFF", name, args)
        print(" BFD :", b[0], b[1][:6], repr(b[2])[:400])
        print(" SAFD:", s[0], s[1][:6], repr(s[2])[:400])
        if a != s: print(" ASM :", a[0], a[1][:6], repr(a[2])[:400])
print("cases", len(CASES), "diffs", bad)
sys.exit(1 if bad else 0)

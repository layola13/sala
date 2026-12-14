#!/usr/bin/env python3
"""Differential -X/-l chunking probes: bfd ground truth vs safd
(llvm+asm). Pinned rule (2026-12-14, xchunk probes): a -X/-l chunk
accepts results while sum(len(arg)+1) over argv0 + fixed args +
per-result expanded args stays < 128000 and the chunk holds < 4096
results; spawn errno 7 (E2BIG) is reported per chunk and later
chunks still run, any other spawn failure is reported once and
aborts the remaining chunks; nonzero exit never aborts. -X
placeholder rule: argv0 must not contain a placeholder and at most
one later arg may contain placeholders (any number within it).
Compares rc, stdout (exact, -j1), normalized stderr, and for -l
cells the strace ls execve count. Uniform-corpus cells also assert
the model chunk counts.
Usage: python3 xchunk-probes-safd.py
"""
import subprocess, os, sys, shutil, re
ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bin", "bfd"); S = os.path.join(ROOT, "safd"); A = os.path.join(ROOT, "safd-asm")
PY = "/usr/bin/python3"
BASE = "/tmp/xhj-xchunk"
def norm(x): return x.replace("bfd: ", "safd: ").replace("Usage: bfd", "Usage: safd").replace("`bfd", "`safd")
def run(b, args, cwd):
    r = subprocess.run([b] + args, cwd=cwd, capture_output=True, text=True, timeout=180)
    return r.returncode, r.stdout, norm(r.stderr)
def argcs(o): return [int(x) for x in re.findall(r"CALL argc=(\d+)", o)]
def collapse_e2big(e):
    lines = e.splitlines(True); out = []
    for l in lines:
        if "os error 7" in l and out and out[-1] == l: continue
        out.append(l)
    return "".join(out)
def model_counts(fixed, rcost, n):
    counts = []; cur = 0; cost = fixed
    for _ in range(n):
        if cur > 0 and (cur >= 4096 or cost + rcost >= 128000):
            counts.append(cur); cur = 0; cost = fixed
        cur += 1; cost += rcost
    if cur: counts.append(cur)
    return counts
shutil.rmtree(BASE, ignore_errors=True); os.makedirs(BASE)
HELPER = os.path.join(BASE, "showargv.py")
open(HELPER, "w").write("import sys\nprint('CALL argc=%d'%len(sys.argv))\nfor a in sys.argv[1:]:\n    print('  len=%d %s'%(len(a), a[:20]))\n")
FAILER = os.path.join(BASE, "failer.py")
open(FAILER, "w").write("import sys\nprint('CALL argc=%d'%len(sys.argv))\nsys.exit(3)\n")
NOEXEC = os.path.join(BASE, "noexec.sh")
open(NOEXEC, "w").write("echo hi\n"); os.chmod(NOEXEC, 0o644)
BADFMT = os.path.join(BASE, "badfmt")
open(BADFMT, "wb").write(b"not a script at all\n"); os.chmod(BADFMT, 0o755)
def corpus(name, files):
    d = os.path.join(BASE, name); os.makedirs(d)
    for f in files:
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").close()
    return d
small = corpus("small", ["f%d.txt" % i for i in range(3)])
bound = corpus("bound", ["%04d" % i + "_" + "n" * 88 + ".txt" for i in range(1300)])  # pathlen 99
cap30 = corpus("cap30", ["%05d" % i + "x" * 19 + ".txt" for i in range(9000)])  # pathlen 30
cap31 = corpus("cap31", ["%05d" % i + "x" * 20 + ".txt" for i in range(9000)])  # pathlen 31
big = corpus("big", ["file-%06d.txt" % i for i in range(20000)])  # pathlen 17
mixfiles = ["s%d.txt" % i for i in range(5)]
deep = ""
for i in range(60):
    deep = os.path.join(deep, "d%02d" % i + "x" * 60)
    mixfiles.append(deep)  # dirs are results too; created via makedirs below
mixfiles.append(os.path.join(deep, "long.txt"))
mix = os.path.join(BASE, "mix"); os.makedirs(mix)
for i in range(5): open(os.path.join(mix, "s%d.txt" % i), "w").close()
os.makedirs(os.path.join(mix, deep)); open(os.path.join(mix, deep, "long.txt"), "w").close()
kcorp = corpus("kcorp", ["f%02d.txt" % i for i in range(20)])
# storage stress: plen ~2010, basename short -> {/} cost ~12, count cap binds
deepdir = ""
for i in range(25):
    deepdir = os.path.join(deepdir, "d%02d" % i + "x" * 76)
slash = os.path.join(BASE, "slash"); os.makedirs(os.path.join(slash, deepdir))
for i in range(4500): open(os.path.join(slash, deepdir, "f%04d.txt" % i), "w").close()
FIXED = len(PY) + 1 + len(HELPER) + 1  # argv0 + helper arg
CASES = []
def C(name, args, cwd, model=None, strace_ls=None):
    CASES.append((name, args, cwd, model, strace_ls))
# validation cells
C("V1-multi-brace-arg", ["-j1", "-X", PY, HELPER, "{}{}"], small)
C("V2-two-brace-args", ["-j1", "-X", PY, HELPER, "{}", "{}"], small)
C("V3-two-slash-args", ["-j1", "-X", PY, HELPER, "{/}", "{/}"], small)
C("V4-brace+slash-args", ["-j1", "-X", PY, HELPER, "{}", "{/}"], small)
C("V5-mixed-one-arg", ["-j1", "-X", PY, HELPER, "{}{/}"], small)
C("V6-slash-slash-arg", ["-j1", "-X", PY, HELPER, "{/}{/}"], small)
C("V7-argv0-brace", ["-j1", "-X", "echo{}", "hi"], small)
C("V8-argv0-only-brace", ["-j1", "-X", "{}"], small)
C("V9-literal+ph", ["-j1", "-X", PY, HELPER, "{x}", "{}"], small)
C("V10-ph+literal", ["-j1", "-X", PY, HELPER, "{}", "{x}"], small)
C("V11-a-brace-b-brace-c", ["-j1", "-X", PY, HELPER, "a{}b{}c"], small)
C("V12-x-two-brace-args", ["-j1", "-x", PY, HELPER, "{}", "{}"], small)
C("V13-parent-parent", ["-j1", "-X", PY, HELPER, "{//}{//}"], small)
C("V14-plain-around-ph", ["-j1", "-X", PY, HELPER, "pre", "{}", "post"], small)
C("V15-argv0-slash", ["-j1", "-X", "echo{/}", "hi"], small)
C("V16-x-argv0-brace", ["-j1", "-x", "echo{}", "hi"], small)
# chunking cells (model: (fixed, rcost, n, plain_argc_offset))
C("C-bound", ["-j1", "-X", PY, HELPER, "{}"], bound, model=(FIXED, 100, 1300, 1))
C("C-bound-exact128000", ["-j1", "-X", PY, HELPER, "A" * 64, "{}"], bound, model=(FIXED + 65, 100, 1300, 2))
C("C-bound-127999", ["-j1", "-X", PY, HELPER, "A" * 63, "{}"], bound, model=(FIXED + 64, 100, 1300, 2))
C("C-cap30-countbinds", ["-j1", "-X", PY, HELPER, "{}"], cap30, model=(FIXED, 31, 9000, 1))
C("C-cap31-bytebinds", ["-j1", "-X", PY, HELPER, "{}"], cap31, model=(FIXED, 32, 9000, 1))
C("C-big", ["-j1", "-X", PY, HELPER, "{}"], big, model=(FIXED, 18, 20000, 1))
C("C-big-append", ["-j1", "-X", PY, HELPER], big, model=(FIXED, 18, 20000, 1))
C("C-big-default-threads", ["-X", PY, HELPER, "{}"], big)
C("C-fixed129k", ["-j1", "-X", PY, HELPER, "A" * 129000, "{}"], small, model=(FIXED + 129001, 9, 3, 2))
C("C-fixed127k", ["-j1", "-X", PY, HELPER, "A" * 127000, "{}"], small, model=(FIXED + 127001, 9, 3, 2))
C("C-dotexp", ["-j1", "-X", PY, HELPER, "{.}"], bound)
C("C-bracex2", ["-j1", "-X", PY, HELPER, "{}{}"], bound, model=(FIXED, 199, 1300, 1))
C("C-slash-longpaths", ["-j1", "-X", PY, HELPER, "{/}"], slash)
# spawn / exit cells
C("S-enoent", ["-j1", "-X", "/nonexistent-cmd-xyz", "{}"], big)
C("S-eacces", ["-j1", "-X", NOEXEC, "{}"], big)
C("S-enoexec", ["-j1", "-X", BADFMT, "{}"], big)
C("S-exit3", ["-j1", "-X", PY, FAILER, "{}"], big)
C("S-e2big-mix", ["-j1", "-X", PY, HELPER, "{}" * 40], mix)
C("S-e2big-each", ["-j1", "-X", PY, HELPER, "{}" * 20000], small)
C("S-x-e2big-batch", ["-j1", "-x", PY, HELPER, "{}" * 20000], kcorp)
C("S-zero-results", ["nomatch-zzz", "-X", PY, HELPER, "{}"], small)
# E2BIG ordering cells (sorted comparison: bfd parallel-walk order
# differs from safd DFS order on multi-dir corpora)
eover = os.path.join(BASE, "eover-first"); os.makedirs(eover)
deep = os.path.join(eover, "aaa")
for i in range(60):
    deep = os.path.join(deep, "d%02d" % i + "x" * 60)
os.makedirs(deep); open(os.path.join(deep, "long.txt"), "w").close()
os.makedirs(os.path.join(eover, "zzz"))
for i in range(5): open(os.path.join(eover, "zzz", "s%d.txt" % i), "w").close()
C("E-oversized-first", ["-j1", "-X", PY, HELPER, "{}" * 40], eover)
C("E-h-mixed-pattern", ["-j1", "d59x|long|s0", "-X", PY, HELPER, "{}" * 40], mix)
C("E-only-oversized", ["-j1", "d5[1-9]x|long", "-X", PY, HELPER, "{}" * 40], mix)
# -l cells
C("L-big", ["-j1", "-l"], big, strace_ls=5)
C("L-bound", ["-j1", "-l"], bound, strace_ls=2)
C("L-small", ["-j1", "-l"], small, strace_ls=1)
bad = 0
for name, args, cwd, model, strace_ls in CASES:
    b = run(B, args, cwd); s = run(S, args, cwd); a = run(A, args, cwd)
    if name.startswith("S-e2big") or name.startswith("E-"):
        b = (b[0], b[1], collapse_e2big(b[2])); s = (s[0], s[1], collapse_e2big(s[2])); a = (a[0], a[1], collapse_e2big(a[2]))
    ok = (b == s == a)
    detail = ""
    if name.startswith("E-"):
        ok = b[0] == s[0] == a[0] and sorted(b[1].splitlines()) == sorted(s[1].splitlines()) == sorted(a[1].splitlines()) and sorted(argcs(b[1])) == sorted(argcs(s[1])) == sorted(argcs(a[1])) and b[2] == s[2] == a[2]
    if name == "C-big-default-threads":
        ok = b[0] == s[0] == a[0] and sorted(argcs(b[1])) == sorted(argcs(s[1])) == sorted(argcs(a[1])) and b[2] == s[2] == a[2]
    if model:
        fixed, rcost, n, off = model
        want = [c + off for c in model_counts(fixed, rcost, n)]
        for tag, r in (("bfd", b), ("safd", s), ("asm", a)):
            if argcs(r[1]) != want:
                ok = False; detail += " model-%s want %s got %s;" % (tag, want, argcs(r[1]))
    if strace_ls is not None:
        for tag, binp in (("bfd", B), ("safd", S), ("asm", A)):
            tf = os.path.join(BASE, "strace.txt")
            subprocess.run(["strace", "-f", "-e", "trace=execve", "-o", tf, binp] + args, cwd=cwd, capture_output=True, timeout=180)
            cnt = sum(1 for l in open(tf) if 'execve(' in l and '/ls"' in l and l.rstrip().endswith('= 0'))
            if cnt != strace_ls:
                ok = False; detail += " strace-%s want %d got %d;" % (tag, strace_ls, cnt)
    print(("PASS " if ok else "FAIL ") + name + detail)
    if not ok:
        bad += 1
        print("  bfd rc=%d argcs=%s err=%r" % (b[0], argcs(b[1])[:6], b[2][:200]))
        print("  safd rc=%d argcs=%s err=%r" % (s[0], argcs(s[1])[:6], s[2][:200]))
        print("  asm rc=%d argcs=%s err=%r" % (a[0], argcs(a[1])[:6], a[2][:200]))
        if b[1] != s[1]:
            bl, sl = b[1].splitlines(), s[1].splitlines()
            for i, (x, y) in enumerate(zip(bl, sl)):
                if x != y:
                    print("  stdout first diff line %d: bfd=%r safd=%r" % (i, x[:120], y[:120])); break
            print("  stdout lines bfd=%d safd=%d" % (len(bl), len(sl)))
print("TOTAL %d cells, %d FAIL" % (len(CASES), bad))
sys.exit(1 if bad else 0)

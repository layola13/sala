#!/usr/bin/env python3
"""Segment-3 parallel-walk probes (muse 53078).

Differential oracle: the same binary with SAFD_THREADS=1 (serial
walk) and the segment-2 binary; stdout/stderr/rc must be byte
identical to the parallel run. A bfd ground-truth sorted compare
runs on a subset. Corpora are built fresh under /tmp/seg3-probes.
"""
import os
import pathlib
import shutil
import subprocess
import sys

BASE = pathlib.Path("/tmp/seg3-probes")
SAFD = "/media/vdb/xiaohuoji-work/safd-tier/demos/bfd/safd"
SAFD_ASM = "/media/vdb/xiaohuoji-work/safd-tier/demos/bfd/safd-asm"
SEG2 = "/media/vdb/xiaohuoji-work/safd-tier/demos/bfd/safd-seg2"
BFD = "/media/vdb/xiaohuoji-work/safd-tier/demos/bfd/bin/bfd"

fails = []
passes = 0

def run(binary, args, cwd, threads=None, user=None, env_extra=None):
    env = dict(os.environ)
    if threads is not None:
        env["SAFD_THREADS"] = str(threads)
    if env_extra:
        env.update(env_extra)
    cmd = [binary] + args
    if user:
        cmd = ["su", user, "-s", "/bin/sh", "-c",
               " ".join(["SAFD_THREADS=" + str(threads or 8)] + cmd)]
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                       timeout=300)
    return r.returncode, r.stdout, r.stderr

def check(name, args, cwd, asm=True, bfd=False, user=None, env_extra=None):
    global passes
    par = run(SAFD, args, cwd, threads=8, user=user, env_extra=env_extra)
    ser = run(SAFD, args, cwd, threads=1, user=user, env_extra=env_extra)
    g2 = run(SEG2, args, cwd, user=user, env_extra=env_extra)
    ok = par == ser == g2
    detail = ""
    if not ok:
        if par != ser:
            detail += " par!=serial"
        if ser != g2:
            detail += " serial!=seg2"
    if asm:
        pa = run(SAFD_ASM, args, cwd, threads=8, user=user, env_extra=env_extra)
        if pa != par:
            ok = False
            detail += " asm!=llvm-par"
    if bfd:
        rb = run(BFD, args, cwd, user=user, env_extra=env_extra)
        same = (rb[0] == par[0]
                and sorted(rb[1].split(b"\n")) == sorted(par[1].split(b"\n")))
        if not same:
            ok = False
            detail += " bfd-sorted-diff"
    if ok:
        passes += 1
        print(f"PASS {name}")
    else:
        fails.append(name + detail)
        print(f"FAIL {name}{detail} par_rc={par[0]} ser_rc={ser[0]} g2_rc={g2[0]} par_out={len(par[1])} ser_out={len(ser[1])}")

def w(p, text="x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)

def build():
    if BASE.exists():
        shutil.rmtree(BASE)
    # wide tree with nested ignores and a git repo boundary
    t = BASE / "wide"
    for d in range(40):
        for sd in range(5):
            for f in range(7):
                w(t / f"d{d:02d}" / f"s{sd}" / f"f{f}.txt", "y" * f)
            w(t / f"d{d:02d}" / f"s{sd}" / "skip.log")
    w(t / ".gitignore", "*.log\n")
    w(t / "d05" / ".ignore", "f2.txt\n!f2.txt\nf3.txt\n")
    w(t / "d05" / "s1" / ".fdignore", "f0.txt\n")
    w(t / "d07" / ".git" / "HEAD", "ref: refs/heads/main\n")
    w(t / "d07" / ".gitignore", "f1.txt\n")
    w(t / "d07" / "s0" / "keep.txt")
    # deep chain
    deep = BASE / "deep"
    cur = deep
    for i in range(150):
        cur = cur / f"n{i:03d}"
        w(cur / "leaf.txt")
    w(deep / ".ignore", "n075/\n")
    # symlink cycle + diamond
    cyc = BASE / "cycle"
    for d in ["a", "b", "c"]:
        for f in range(4):
            w(cyc / d / f"f{f}.txt")
    os.symlink(cyc / "a", cyc / "b" / "to-a")
    os.symlink(cyc, cyc / "a" / "to-root")
    os.symlink(cyc / "c", cyc / "a" / "to-c")
    os.symlink(cyc / "c", cyc / "b" / "to-c")
    # entry-heavy single dir
    heavy = BASE / "heavy"
    for f in range(6000):
        w(heavy / f"e{f:05d}.dat")
    w(heavy / "sub" / "x.txt")
    # exec batch corpus: crosses the 4MB batch flush boundary
    batch = BASE / "batch"
    for d in range(200):
        for f in range(400):
            w(batch / f"dir{d:03d}" / f"file-{f:04d}-with-a-fairly-long-name.txt")
    # unreadable subtree (used as nobody)
    perm = BASE / "perm"
    for d in ["open1", "locked", "open2"]:
        for f in range(5):
            w(perm / d / f"f{f}.txt")
    os.chmod(perm / "locked", 0)
    os.chmod(BASE, 0o755)
    for p in BASE.rglob("*"):
        if p.is_dir() and p != perm / "locked":
            os.chmod(p, 0o755)
    # parent-of-root ignore: repo + .gitignore above the search root
    par = BASE / "parroot"
    w(par / ".git" / "HEAD", "ref: refs/heads/main\n")
    w(par / ".gitignore", "*.log\nbuild/\n")
    w(par / "sub" / "x.log")
    w(par / "sub" / "y.txt")
    w(par / "sub" / "build" / "z.txt")
    w(par / "sub" / "deep" / "w.log")
    w(par / "sub" / "deep" / "v.txt")
    # global ignore via HOME gitconfig excludesFile
    home = BASE / "fakehome"
    w(home / ".gitconfig", "[core]\n\texcludesFile = " + str(home / "globalignore") + "\n")
    w(home / "globalignore", "*.tmp\n")
    glob = BASE / "glob"
    w(glob / ".git" / "HEAD", "ref: refs/heads/main\n")
    w(glob / "x.tmp")
    w(glob / "y.txt")
    w(glob / "sub" / "z.tmp")
    # git worktree: .git file with relative gitdir
    wt = BASE / "wt"
    w(wt / "realgit" / "info" / "exclude", "*.bin\n")
    w(wt / "realgit" / "HEAD", "ref: refs/heads/main\n")
    w(wt / "tree" / ".git", "gitdir: ../realgit\n")
    w(wt / "tree" / ".gitignore", "*.log\n")
    w(wt / "tree" / "x.log")
    w(wt / "tree" / "y.bin")
    w(wt / "tree" / "z.txt")
    # CRLF ignore file
    crlf = BASE / "crlf"
    w(crlf / ".git" / "HEAD", "ref: refs/heads/main\n")
    (crlf / ".gitignore").write_bytes(b"a.tmp\r\nb.tmp\r\n")
    w(crlf / "a.tmp")
    w(crlf / "b.tmp")
    w(crlf / "c.txt")
    print("corpora built")

def main():
    build()
    wide = str(BASE / "wide")
    deep = str(BASE / "deep")
    cyc = str(BASE / "cycle")
    heavy = str(BASE / "heavy")
    batch = str(BASE / "batch")
    perm = str(BASE / "perm")
    check("wide-plain", [], wide, bfd=True)
    check("wide-pattern", ["f3"], wide, bfd=True)
    check("wide-ignore-negation", [], wide)
    check("wide-noignore", ["-I"], wide)
    check("wide-cap-mid", ["--max-results", "333"], wide)
    check("wide-cap-1", ["-1"], wide)
    check("wide-cap-exact-total", ["--max-results", "99999"], wide)
    check("wide-quiet-hit", ["-q", "f5"], wide)
    check("wide-quiet-miss", ["-q", "zzz-absent"], wide)
    check("wide-prune", ["--prune", "s2"], wide, bfd=True)
    check("wide-color", ["-c", "always", "f4"], wide)
    check("wide-fullpath-color", ["-p", "-c", "always", "d11/s3"], wide)
    check("wide-print0", ["-0"], wide)
    check("wide-exec", ["-x", "echo", "{}"], wide)
    check("wide-exec-batch", ["-X", "echo", "{}"], wide)
    check("wide-exec-placeholders", ["-x", "echo", "{//}", "{/}", "{.}", "{/.}"], wide)
    check("wide-listdetails", ["-l"], wide)
    check("wide-two-roots", [".", "d00", "d39"], wide)
    check("wide-absroot", ["-a", "f6"], wide)
    check("wide-maxdepth0", ["-d", "0"], wide)
    check("wide-exactdepth", ["--exact-depth", "3"], wide)
    check("deep-plain", [], deep)
    check("deep-ignore-cut", ["leaf"], deep)
    check("deep-cap", ["--max-results", "40", "leaf"], deep)
    # bfd suppresses loop-forming symlink entries entirely; safd (seg2
    # and seg3 serial alike) emits the entry but does not descend.
    # Pre-existing parity gap, not a seg3 regression: oracle here is
    # par == serial == seg2 byte equality.
    check("cycle-follow", ["-L"], cyc)
    check("cycle-nofollow", [], cyc)
    check("cycle-follow-cap", ["-L", "--max-results", "9"], cyc)
    check("heavy-plain", [], heavy)
    check("heavy-cap", ["--max-results", "2500"], heavy)
    check("batch-exec-flush", ["-X", "echo", "{}"], batch, asm=False)
    check("batch-exec-per", ["-x", "echo", "{/}"], batch, asm=False)
    check("perm-showerrors", ["--show-errors"], perm, user="nobody")
    check("perm-cap-before-locked", ["--show-errors", "--max-results", "3"], perm, user="nobody")
    check("perm-cap-after-locked", ["--show-errors", "--max-results", "14"], perm, user="nobody")
    par = str(BASE / "parroot")
    check("parroot-from-sub", [], str(BASE / "parroot" / "sub"), bfd=True)
    check("parroot-explicit-sub", [".", "sub"], par, bfd=True)
    check("parroot-cap", ["--max-results", "2"], str(BASE / "parroot" / "sub"))
    home_env = {"HOME": str(BASE / "fakehome"), "XDG_CONFIG_HOME": str(BASE / "fakehome" / "xdg-none")}
    check("global-ignore", [], str(BASE / "glob"), bfd=True, env_extra=home_env)
    check("global-ignore-subroot", [".", "sub"], str(BASE / "glob"), env_extra=home_env)
    check("basedir-root", ["-C", wide], str(BASE), bfd=True)
    check("basedir-pattern", ["-C", wide, "f3"], str(BASE))
    check("basedir-exclude", ["-C", wide, "-E", "*.log", "f3"], str(BASE))
    check("basedir-subroot", ["-C", par, ".", "sub"], str(BASE), bfd=True)
    check("wt-gitfile", [], str(BASE / "wt" / "tree"), bfd=True)
    check("crlf-ignore", [], str(BASE / "crlf"), bfd=True)
    # determinism: 8 parallel runs byte-identical
    global passes
    outs = set()
    for _ in range(8):
        outs.add(run(SAFD, ["-L", "-H"], wide, threads=8))
    if len(outs) == 1:
        passes += 1
        print("PASS determinism-8x")
    else:
        fails.append("determinism-8x")
        print(f"FAIL determinism-8x variants={len(outs)}")
    # odd thread counts
    for th in (2, 3, 5, 16, 64):
        par = run(SAFD, [], wide, threads=th)
        ser = run(SAFD, [], wide, threads=1)
        if par == ser:
            passes += 1
            print(f"PASS threads-{th}")
        else:
            fails.append(f"threads-{th}")
            print(f"FAIL threads-{th}")
    print(f"RESULT passes={passes} fails={len(fails)}")
    for f in fails:
        print("FAILDETAIL", f)
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

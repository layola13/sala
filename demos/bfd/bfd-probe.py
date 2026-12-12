#!/usr/bin/env python3
"""Behavioral probes for bfd (and fd) semantics. Builds a corpus and runs
cells, printing rc, sorted stdout, stderr. Usage: bfd-probe.py BINARY [LABEL]
Run from the corpus parent dir; corpus built under ./probe-corpus if missing
(--rebuild to force)."""
import os, shutil, socket, subprocess, sys, time

BIN = os.path.abspath(sys.argv[1])
LABEL = sys.argv[2] if len(sys.argv) > 2 else BIN
ROOT = os.path.abspath("probe-corpus")

def build():
    if os.path.exists(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    def w(p, data=b"x", mode=None, mtime=None):
        fp = os.path.join(ROOT, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "wb") as f:
            f.write(data)
        if mode is not None:
            os.chmod(fp, mode)
        if mtime is not None:
            os.utime(fp, (mtime, mtime))
    now = int(time.time())
    w("a.txt"); w("B.TXT"); w("c.rs"); w("d.tar.gz"); w(".hidden"); w(".hidden.txt")
    w("noext"); w("exec.sh", b"#!/bin/sh\n", 0o755); w("empty.txt", b"")
    w("big.bin", b"x" * 2048); w("s1000.bin", b"x" * 1000); w("s1024.bin", b"x" * 1024)
    w("s1.bin", b"x"); w("s0.bin", b"")
    w("sub/e.txt"); w("sub/F.rs"); w("sub/deep/g.txt"); w("sub/deep/deeper/h.txt")
    w(".hdir/i.txt"); w("sub/.hfile"); w("name with space.txt")
    w("uni-\u00e9.txt"); w("new\nline.txt"); w("dir with space/j.txt")
    os.makedirs(os.path.join(ROOT, "emptydir"))
    os.makedirs(os.path.join(ROOT, "sub/emptydir2"))
    os.symlink("a.txt", os.path.join(ROOT, "link-file"))
    os.symlink("sub", os.path.join(ROOT, "link-dir"))
    os.symlink("nonexistent", os.path.join(ROOT, "link-broken"))
    os.symlink("exec.sh", os.path.join(ROOT, "link-exec"))
    os.symlink("../a.txt", os.path.join(ROOT, "sub/link-up"))
    os.makedirs(os.path.join(ROOT, "loopdir"))
    os.symlink(".", os.path.join(ROOT, "loopdir/self"))
    os.mkfifo(os.path.join(ROOT, "fifo1"))
    s = socket.socket(socket.AF_UNIX)
    s.bind(os.path.join(ROOT, "sock1"))
    s.close()
    # times
    w("old.txt", b"x", mtime=1577836800)  # 2020-01-01 UTC
    w("hour.txt", b"x", mtime=now - 3600)
    w("day.txt", b"x", mtime=now - 86400)
    w("recent.txt", b"x", mtime=now - 10)
    # ignore subtrees
    w("ig1/.gitignore", b"*.log\n"); w("ig1/x.log"); w("ig1/x.txt")
    w("ig2/.gitignore", b"*.log\n"); w("ig2/x.log"); w("ig2/x.txt"); w("ig2/secret.txt")
    os.makedirs(os.path.join(ROOT, "ig2/.git/info"), exist_ok=True)
    w("ig2/.git/info/exclude", b"secret.txt\n")
    w("ig2/.git/HEAD", b"ref: refs/heads/main\n")
    w("ig3/.ignore", b"a.txt\n"); w("ig3/.fdignore", b"!a.txt\nb.txt\n")
    w("ig3/a.txt"); w("ig3/b.txt"); w("ig3/c.txt")
    w("ig4/.gitignore", b"*.txt\n!keep.txt\nbuild/\n!build/keep2.txt\n/root.txt\n**/deep2/\n")
    w("ig4/keep.txt"); w("ig4/drop.txt"); w("ig4/root.txt"); w("ig4/sub/root.txt")
    w("ig4/build/keep2.txt"); w("ig4/build/other.txt")
    w("ig4/a/deep2/f.txt"); w("ig4/a/ok.txt")
    w("ig5/.ignore", b"FOO\n"); w("ig5/foo"); w("ig5/FOO")
    w("ig6/sub/.ignore", b"*.tmp\n"); w("ig6/sub/x.tmp"); w("ig6/x.tmp"); w("ig6/sub/y.txt")
    # git repo for --tracked
    repo = os.path.join(ROOT, "repo")
    os.makedirs(os.path.join(repo, "sub"), exist_ok=True)
    def gw(p, data=b"x"):
        with open(os.path.join(repo, p), "wb") as f:
            f.write(data)
    gw("a.txt"); gw("sub/b.txt"); gw(".dotfile"); gw("c.txt"); gw("d.log"); gw("e.txt")
    gw(".gitignore", b"*.log\n")
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", HOME=ROOT)
    subprocess.run(["git", "init", "-q", repo], env=env, check=False)
    subprocess.run(["git", "-C", repo, "add", "a.txt", "sub/b.txt", ".dotfile", "e.txt", ".gitignore"], env=env, check=False)
    os.remove(os.path.join(repo, "e.txt"))
    # deep tree 260 levels
    deep = ROOT
    for i in range(260):
        deep = os.path.join(deep, "d")
    os.makedirs(deep, exist_ok=True)
    with open(os.path.join(deep, "leaf.txt"), "wb") as f:
        f.write(b"x")

CELLS = [
    ("noargs", [], "."),
    ("empty-pat", [""], "."),
    ("dot-pat", ["."], "."),
    ("pat-txt", ["txt"], "."),
    ("pat-TXT", ["TXT"], "."),
    ("pat-i", ["-i", "TXT"], "."),
    ("pat-s", ["-s", "txt"], "."),
    ("fixed", ["-F", ".txt"], "."),
    ("fixed-case", ["-F", "TXT"], "."),
    ("regex-anchor", [r"\.txt$"], "."),
    ("regex-start", ["^a"], "."),
    ("regex-slash", ["sub/e"], "."),
    ("regex-fullpath", ["-p", "sub/e"], "."),
    ("regex-fullpath-abs", ["-p", "^/media"], "."),
    ("glob", ["-g", "*.txt"], "."),
    ("glob-case", ["-g", "*.TXT"], "."),
    ("glob-q", ["-g", "?.txt"], "."),
    ("glob-brace", ["-g", "*.{txt,rs}"], "."),
    ("glob-path", ["-g", "sub/*.txt"], "."),
    ("glob-fullpath", ["-p", "-g", "*/sub/*.txt"], "."),
    ("ext", ["-e", "txt"], "."),
    ("ext-case", ["-e", "TXT"], "."),
    ("ext-dot", ["-e", ".txt"], "."),
    ("ext-gz", ["-e", "gz"], "."),
    ("ext-targz", ["-e", "tar.gz"], "."),
    ("ext-multi", ["-e", "txt", "-e", "rs"], "."),
    ("type-f", ["-t", "f", ""], "."),
    ("type-d", ["-t", "d", ""], "."),
    ("type-l", ["-t", "l", ""], "."),
    ("type-x", ["-t", "x", ""], "."),
    ("type-e", ["-t", "e", ""], "."),
    ("type-p", ["-t", "p", ""], "."),
    ("type-s", ["-t", "s", ""], "."),
    ("type-fd", ["-t", "f", "-t", "d", ""], "."),
    ("type-long", ["--type=file", ""], "."),
    ("type-bad", ["-t", "z", ""], "."),
    ("hidden", ["-H", ""], "."),
    ("noignore", ["-I", ""], "."),
    ("unrestricted", ["-u", ""], "."),
    ("uu", ["-uu", ""], "."),
    ("follow", ["-L", "-t", "f", "txt"], "."),
    ("follow-l", ["-L", "-t", "l", ""], "."),
    ("depth1", ["-d", "1", ""], "."),
    ("depth0", ["-d", "0", ""], "."),
    ("mindepth2", ["--min-depth", "2", ""], "."),
    ("exactdepth2", ["--exact-depth", "2", ""], "."),
    ("exclude", ["-E", "*.txt", ""], "."),
    ("exclude-path", ["-E", "sub/*.txt", ""], "."),
    ("exclude-dir", ["-E", "sub", ""], "."),
    ("prune", ["--prune", "sub"], "."),
    ("size-plus1k", ["-S", "+1k", ""], "."),
    ("size-plus1000b", ["-S", "+1000b", ""], "."),
    ("size-1000b", ["-S", "1000b", ""], "."),
    ("size-minus1k", ["-S", "-1k", ""], "."),
    ("size-plus1ki", ["-S", "+1ki", ""], "."),
    ("size-bad", ["-S", "10z", ""], "."),
    ("changed-within-1h", ["--changed-within", "1h", "txt"], "."),
    ("changed-before-1h", ["--changed-before", "1h", "txt"], "."),
    ("changed-within-date", ["--changed-within", "2021-01-01", "txt"], "."),
    ("changed-before-date", ["--changed-before", "2021-01-01", "txt"], "."),
    ("changed-bad", ["--changed-within", "soon", ""], "."),
    ("maxres3", ["--max-results", "3", ""], "."),
    ("one", ["-1", ""], "."),
    ("quiet-hit", ["-q", "a.txt"], "."),
    ("quiet-miss", ["-q", "zzz-nope"], "."),
    ("has-results-miss", ["--has-results", "zzz-nope"], "."),
    ("nomatch", ["zzz-nope"], "."),
    ("bad-regex", ["["], "."),
    ("bad-opt", ["--frobnicate"], "."),
    ("owner", ["-o", "root", ""], "."),
    ("missing-root", ["", "no-such-dir"], "."),
    ("mixed-roots", ["txt", "sub", "no-such-dir"], "."),
    ("file-root", ["", "a.txt"], "."),
    ("file-root-nomatch", ["rs", "a.txt"], "."),
    ("symlink-root", ["", "link-dir"], "."),
    ("symlink-root-L", ["-L", "", "link-dir"], "."),
    ("trailing-slash", ["txt", "sub/"], "."),
    ("dot-root-explicit", ["txt", "."], "."),
    ("abs", ["-a", "txt", "sub"], "."),
    ("abs-dotdot", ["-a", "txt", "sub/../sub"], "."),
    ("strip-never", ["--strip-cwd-prefix=never", "txt"], "."),
    ("strip-always-explicit", ["--strip-cwd-prefix=always", "txt", "."], "."),
    ("print0", ["-0", "a.txt"], "."),
    ("print0-strip", ["-0", "txt"], "."),
    ("and", ["txt", "--and", "e"], "."),
    ("and-fixed", ["-F", "txt", "--and", "sub"], "."),
    ("base-dir", ["-C", "sub", "txt"], "."),
    ("base-dir-missing", ["-C", "nope", "txt"], "."),
    ("base-dir-abs", ["-C", "sub", "-a", "txt"], "."),
    ("dup-roots", ["a.txt", ".", "."], "."),
    ("opts-after-pat", ["txt", "-H"], "."),
    ("dashdash", ["--", "-hidden"], "."),
    ("pat-is-dir", ["sub"], "."),
    ("exec-echo", ["-x", "echo", "X:{}"], "."),
    ("exec-noplaceholder", ["-x", "echo", "X"], "."),
    ("exec-parts", ["-x", "echo", "{/}|{//}|{.}|{/.}", "a.txt"], "."),
    ("exec-batch", ["-X", "echo", "B:", "{}"], "."),
    ("exec-batch-noplaceholder", ["-X", "echo", "B:"], "."),
    ("exec-fail", ["-x", "false", "a.txt"], "."),
    ("exec-notfound", ["-x", "no-such-cmd-xyz", "a.txt"], "."),
    ("list-details", ["-l", "a.txt"], "."),
    ("list-details-empty", ["-l", "zzz-nope"], "."),
    ("quiet-exec", ["-q", "-x", "echo", "a.txt"], "."),
    ("threads0", ["-j", "0", "a.txt"], "."),
    ("threads-bad", ["-j", "abc", "a.txt"], "."),
    ("search-path", ["--search-path", "sub", "txt"], "."),
    ("hidden-root", ["", ".hdir"], "."),
    ("hidden-root-H", ["-H", "", ".hdir"], "."),
    ("ig1", ["", "ig1"], "."),
    ("ig2", ["", "ig2"], "."),
    ("ig2-HI", ["-H", "-I", "", "ig2"], "."),
    ("ig2-novcs", ["--no-ignore-vcs", "", "ig2"], "."),
    ("ig3", ["", "ig3"], "."),
    ("ig4", ["", "ig4"], "."),
    ("ig5", ["", "ig5"], "."),
    ("ig6", ["", "ig6"], "."),
    ("ig6-subroot", ["", "ig6/sub"], "."),
    ("repo-tracked", ["--tracked", ""], "repo"),
    ("repo-tracked-H", ["--tracked", "-H", ""], "repo"),
    ("repo-tracked-sub", ["--tracked", "", "sub"], "repo"),
    ("repo-tracked-type-d", ["--tracked", "-t", "d", ""], "repo"),
    ("repo-tracked-pat", ["--tracked", "a"], "repo"),
    ("tracked-norepo", ["--tracked", ""], "ig1"),
    ("repo-parent-ignore", ["", "repo/sub"], "."),
    ("deep260", ["leaf"], "."),
    ("color-always", ["-c", "always", "a.txt"], "."),
    ("color-bad", ["-c", "sometimes", "a.txt"], "."),
    ("unicode-dot", ["^.$", "uni"], "."),
    ("unicode-class", [r"\w+\.txt$"], "."),
    ("newline-name", ["line"], "."),
    ("show-errors", ["--show-errors", ""], "."),
    ("onefs", ["--one-file-system", "-d", "2", "-t", "d", ""], "/"),
    ("dev-types", ["-t", "c", "-d", "1", ""], "/dev"),
    ("version", ["-V"], "."),
    ("help", ["-h"], "."),
]

def main():
    if "--rebuild" in sys.argv or not os.path.exists(ROOT):
        build()
    print(f"### {LABEL} bin={BIN}")
    for name, args, cwdsub in CELLS:
        cwd = ROOT if cwdsub == "." else (cwdsub if cwdsub.startswith("/") else os.path.join(ROOT, cwdsub))
        env = dict(os.environ, HOME=ROOT, GIT_CONFIG_NOSYSTEM="1")
        try:
            r = subprocess.run([BIN] + args, cwd=cwd, env=env, capture_output=True, timeout=60)
            out = r.stdout
            if b"\x00" in out:
                parts = sorted(out.split(b"\x00"))
                out_s = "NUL:" + "|".join(p.decode("utf-8", "backslashreplace") for p in parts if p)
            else:
                lines = sorted(out.split(b"\n"))
                out_s = "\n".join(l.decode("utf-8", "backslashreplace") for l in lines if l)
            err = r.stderr.decode("utf-8", "backslashreplace").strip().replace("\n", " / ")[:300]
            print(f"== {name} rc={r.returncode}")
            print(out_s if out_s else "(no stdout)")
            if err:
                print(f"--stderr: {err}")
        except subprocess.TimeoutExpired:
            print(f"== {name} TIMEOUT")

if __name__ == "__main__":
    main()

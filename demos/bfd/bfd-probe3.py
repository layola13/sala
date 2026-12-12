#!/usr/bin/env python3
"""Round-3 targeted probes. Usage: bfd-probe3.py BINARY LABEL"""
import os, shutil, subprocess, sys, time

BIN = os.path.abspath(sys.argv[1])
LABEL = sys.argv[2] if len(sys.argv) > 2 else BIN
BASE = os.path.abspath("probe3-corpus")

def build():
    if os.path.exists(BASE):
        for dp, dn, fn in os.walk(BASE):
            os.chmod(dp, 0o755)
        shutil.rmtree(BASE)
    os.makedirs(BASE)
    def w(p, data=b"x", mode=None, mtime=None):
        fp = os.path.join(BASE, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "wb") as f:
            f.write(data)
        if mode is not None:
            os.chmod(fp, mode)
        if mtime is not None:
            os.utime(fp, (mtime, mtime))
    now = int(time.time())
    w("\u00e9.txt"); w("caf\u00c9.txt"); w("a@b.txt"); w("a[b.txt"); w("new\nline.txt")
    w("t1t.txt")
    # changed boundaries: exact epoch 2020-01-01T00:00:00Z = 1577836800
    w("epoch.txt", b"x", mtime=1577836800)
    w("epochplus.txt", b"x", mtime=1577836801)
    w("epochminus.txt", b"x", mtime=1577836799)
    w("d30.txt", b"x", mtime=now - 30 * 86400)
    w("d31.txt", b"x", mtime=now - 31 * 86400)
    # symlink mtime: target old, link fresh
    w("oldtarget.txt", b"x", mtime=1577836800)
    os.symlink("oldtarget.txt", os.path.join(BASE, "freshlink"))
    # locked dir for nobody runs
    w("locked/secret.txt"); w("open.txt")
    os.chmod(os.path.join(BASE, "locked"), 0o000)
    # clean exclude-base tree
    w("ex/sub/a.txt"); w("ex/sub/b.log"); w("ex/other/a.txt"); w("ex/top.txt")
    # prune ext tree
    w("pr/sub/x.txt"); w("pr/sub/y.log"); w("pr/top.txt")
    # deep 600
    deep = BASE
    for i in range(600):
        deep = os.path.join(deep, "d")
    os.makedirs(deep, exist_ok=True)
    with open(os.path.join(deep, "leaf.txt"), "wb") as f:
        f.write(b"x")
    # git worktree .git file
    os.makedirs(os.path.join(BASE, "realgit"), exist_ok=True)
    w("realgit/HEAD", b"ref: refs/heads/main\n")
    os.makedirs(os.path.join(BASE, "wt"), exist_ok=True)
    w("wt/.git", b"gitdir: ../realgit\n")
    w("wt/.gitignore", b"*.log\n")
    w("wt/x.log"); w("wt/x.txt")
    # CRLF ignore
    w("crlf/.ignore", b"*.tmp\r\n")
    w("crlf/a.tmp"); w("crlf/a.txt")
    # tracked repo
    repo = os.path.join(BASE, "repo")
    os.makedirs(repo)
    with open(os.path.join(repo, "a.txt"), "wb") as f: f.write(b"x")
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", HOME=BASE)
    subprocess.run(["git", "init", "-q", repo], env=env, check=False)
    subprocess.run(["git", "-C", repo, "add", "a.txt"], env=env, check=False)
    # dir with extension + sizes
    os.makedirs(os.path.join(BASE, "dir.d"), exist_ok=True)
    w("dir.d/inner.txt")

CELLS = [
    ("regex-dot-unicode", [r"^.\.txt$"], ".", None),
    ("regex-literal-unicode", ["^\u00e9\\.txt$"], ".", None),
    ("regex-multiline", ["(?m)^line"], ".", None),
    ("regex-neglook1", ["t(?!3)"], ".", None),
    ("regex-neglook2", ["t(?![0-9])"], ".", None),
    ("regex-neglook3", ["t(?!36)"], ".", None),
    ("regex-poslook", ["t(?=3)"], ".", None),
    ("fold-at", ["-F", "-i", "a`b"], ".", None),
    ("fold-bracket", ["-F", "-i", "a{b"], ".", None),
    ("smart-unicode-upper", ["\u00c9"], ".", None),
    ("changed-epoch-within", ["--changed-within", "2020-01-01T00:00:00Z", "epoch"], ".", None),
    ("changed-epoch-before", ["--changed-before", "2020-01-01T00:00:00Z", "epoch"], ".", None),
    ("changed-month", ["--changed-within", "1mo", "^d3"], ".", None),
    ("changed-link", ["--changed-within", "1h", "freshlink"], ".", None),
    ("changed-link-before", ["--changed-before", "2021-01-01", "freshlink"], ".", None),
    ("locked-nobody", ["secret"], ".", "nobody"),
    ("locked-nobody-show", ["--show-errors", "secret"], ".", "nobody"),
    ("locked-root-nobody", [""], "locked", "nobody"),
    ("exclude-root1", ["-E", "sub/*.txt", ""], "ex", None),
    ("exclude-root2", ["-E", "ex/sub/*.txt", ""], "ex", None),
    ("exclude-root3", ["-E", "*/a.txt", ""], "ex", None),
    ("exclude-root4", ["-E", "a.txt", ""], "ex", None),
    ("exclude-root5", ["-E", "sub", ""], "ex", None),
    ("prune-ext", ["--prune", "-e", "txt", "sub"], "pr", None),
    ("prune-typed", ["--prune", "-t", "d", "sub"], "pr", None),
    ("deep600", ["leaf"], ".", None),
    ("deep600-count", ["-t", "d", ""], ".", None),
    ("wt-gitfile", [""], "wt", None),
    ("crlf-ignore", [""], "crlf", None),
    ("tracked-fullpath", ["--tracked", "-p", "repo/a"], "repo", None),
    ("tracked-exec", ["--tracked", "-x", "echo", "T:{}"], "repo", None),
    ("size-dir", ["-t", "d", "-S", "+1b", ""], ".", None),
    ("ext-dir", ["-e", "d", ""], ".", None),
    ("size-kb", ["-S", "1kb", ""], ".", None),
    ("type-alias-dir", ["-t", "dir", ""], ".", None),
    ("type-alias-file", ["-t", "file", ""], ".", None),
    ("type-alias-symlink", ["-t", "symlink", ""], ".", None),
    ("color-multispan", ["-c", "always", "t"], ".", None),
    ("color-prefix-match", ["-c", "always", "-p", "probe3-corpus"], ".", None),
    ("color-print0", ["-c", "always", "-0", "t1t"], ".", None),
    ("color-and", ["-c", "always", "t1", "--and", "txt"], ".", None),
    ("abs-dotroot", ["-a", "inner", "./dir.d"], ".", None),
    ("abs-trailroot", ["-a", "inner", "dir.d/"], ".", None),
    ("exact-min-conflict", ["--exact-depth", "1", "--min-depth", "1", ""], ".", None),
    ("opt-regex-override", ["-g", "--regex", "t1t"], ".", None),
    ("opt-no-hidden", ["--no-hidden", ""], ".", None),
    ("opt-ignore-override", ["-I", "--ignore", ""], ".", None),
    ("root-symlink-file", ["", "freshlink"], ".", None),
    ("execbatch-trueempty", ["zzz-nope", "-X", "echo", "B:"], ".", None),
    ("execbatch-empty-ph", ["zzz-nope", "-X", "echo", "B:", "{}"], ".", None),
    ("exec-hidden-ph", ["-H", "-x", "echo", "{/}|{/.}", ".txt"], ".", None),
    ("glob-case-unicode", ["-i", "-g", "CAF\u00e9.TXT"], ".", None),
    ("size-exact-multi", ["-S", "+1b", "-S", "-10b", ""], ".", None),
    ("changed-multi", ["--changed-within", "1h", "--changed-before", "2021-01-01", ""], ".", None),
    ("maxres-print0", ["--max-results", "2", "-0", ""], ".", None),
]

def main():
    build()
    print(f"### {LABEL} bin={BIN}")
    for name, args, cwdsub, user in CELLS:
        cwd = BASE if cwdsub == "." else os.path.join(BASE, cwdsub)
        env = dict(os.environ, HOME=BASE, GIT_CONFIG_NOSYSTEM="1")
        cmd = [BIN] + args
        if user:
            cmd = ["setpriv", f"--reuid={user}", f"--regid={user}", "--clear-groups"] + cmd
        try:
            r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=60)
            out = r.stdout
            if b"\x00" in out:
                parts = sorted(out.split(b"\x00"))
                out_s = "NUL:" + "|".join(p.decode("utf-8", "backslashreplace") for p in parts if p)
            else:
                lines = sorted(out.split(b"\n"))
                out_s = "\n".join(l.decode("utf-8", "backslashreplace") for l in lines if l)
            if name == "deep600-count":
                out_s = f"<{len(out.splitlines())} lines>"
            err = r.stderr.decode("utf-8", "backslashreplace").strip().replace("\n", " / ")[:300]
            print(f"== {name} rc={r.returncode}")
            print(out_s if out_s else "(no stdout)")
            if err:
                print(f"--stderr: {err}")
        except subprocess.TimeoutExpired:
            print(f"== {name} TIMEOUT")
    try:
        os.chmod(os.path.join(BASE, "locked"), 0o755)
    except OSError:
        pass

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Round-2 behavioral probes: edge semantics. Usage: bfd-probe2.py BINARY LABEL"""
import os, shutil, subprocess, sys, time

BIN = os.path.abspath(sys.argv[1])
LABEL = sys.argv[2] if len(sys.argv) > 2 else BIN
BASE = os.path.abspath("probe2-corpus")

def build():
    if os.path.exists(BASE):
        # restore perms first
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
    # gitignore semantics tree (with .git)
    os.makedirs(os.path.join(BASE, "g/.git"), exist_ok=True)
    w("g/.git/HEAD", b"ref: refs/heads/main\n")
    w("g/.gitignore", b"*.txt\n!keep.txt\nbuild/\n!build/keep2.txt\n/root.txt\nsub2/*.log\n**/deep2/\na/**/mid.txt\nfoo/**\nspaced.txt \n\\#hash.txt\n")
    for p in ["g/keep.txt","g/drop.txt","g/root.txt","g/sub/root.txt","g/build/keep2.txt",
              "g/build/other.bin","g/sub2/a.log","g/sub2/deep/a.log","g/a/deep2/f.bin",
              "g/a/mid.txt","g/a/b/mid.txt","g/a/b/c/mid.txt","g/foo/x.bin","g/foo/bar/y.bin",
              "g/spaced.txt","g/#hash.txt","g/ok.bin"]:
        w(p)
    # parent ignore: par/.ignore, root par/sub
    w("par/.ignore", b"*.tmp\n")
    w("par/sub/x.tmp"); w("par/sub/y.txt"); w("par/top.tmp")
    # parent gitignore in repo, root sub
    os.makedirs(os.path.join(BASE, "parg/.git"), exist_ok=True)
    w("parg/.git/HEAD", b"ref: refs/heads/main\n")
    w("parg/.gitignore", b"*.tmp\n")
    w("parg/sub/x.tmp"); w("parg/sub/y.txt")
    # global gitignore via HOME
    w("home/.config/git/ignore", b"glob*.txt\n")
    os.makedirs(os.path.join(BASE, "grepo/.git"), exist_ok=True)
    w("grepo/.git/HEAD", b"ref: refs/heads/main\n")
    w("grepo/glob1.txt"); w("grepo/keep.txt")
    w("gnorepo/glob2.txt"); w("gnorepo/keep.txt")
    # symlink size/type variants
    w("big2.bin", b"x" * 5000)
    w("empty2.txt", b"")
    w("run.sh", b"x", 0o755)
    os.symlink("big2.bin", os.path.join(BASE, "link-big"))
    os.symlink("empty2.txt", os.path.join(BASE, "link-empty"))
    os.symlink("run.sh", os.path.join(BASE, "link-run"))
    os.makedirs(os.path.join(BASE, "realdir"))
    w("realdir/inner.txt")
    os.symlink("realdir", os.path.join(BASE, "link-rdir"))
    os.symlink("loop-b", os.path.join(BASE, "loop-a"))
    os.symlink("loop-a", os.path.join(BASE, "loop-b"))
    # unreadable dir
    w("locked/secret.txt")
    os.chmod(os.path.join(BASE, "locked"), 0o000)
    # dotfile extension edges
    w(".txt"); w(".hidden.txt"); w("UPPER.TXT")
    # unicode names
    w("uni-\u00e9.txt"); w("caf\u00c9.txt"); w("\u00e9.txt")
    w("new\nline.txt")
    # deep 300
    deep = BASE
    for i in range(300):
        deep = os.path.join(deep, "d")
    os.makedirs(deep, exist_ok=True)
    with open(os.path.join(deep, "leaf.txt"), "wb") as f:
        f.write(b"x")
    # changed boundary files set right before cells run (mtimes relative)
    w("t3599.txt", b"x", mtime=now - 3599)
    w("t3600.txt", b"x", mtime=now - 3600)
    w("t3601.txt", b"x", mtime=now - 3601)
    # exec placeholder edges
    w("ph/.hidden.txt"); w("ph/noext"); w("ph/a.b.c")
    os.makedirs(os.path.join(BASE, "ph/dir.d"), exist_ok=True)
    # tracked variants: repo with index v4 + submodule-less
    repo = os.path.join(BASE, "repo4")
    os.makedirs(repo)
    with open(os.path.join(repo, "a.txt"), "wb") as f: f.write(b"x")
    with open(os.path.join(repo, "b.bin"), "wb") as f: f.write(b"x" * 100)
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", HOME=BASE)
    subprocess.run(["git", "init", "-q", repo], env=env, check=False)
    subprocess.run(["git", "-C", repo, "-c", "index.version=4", "add", "a.txt", "b.bin"], env=env, check=False)
    os.remove(os.path.join(repo, "b.bin"))

CELLS = [
    ("g-ignore", [""], "g"),
    ("g-ignore-subroot", [""], "g/sub"),
    ("g-ignore-buildroot", [""], "g/build"),
    ("par-ignore", [""], "par/sub"),
    ("parg-ignore", [""], "parg/sub"),
    ("global-repo", [""], "grepo"),
    ("global-norepo", [""], "gnorepo"),
    ("size-linkbig", ["-S", "+1k", "link"], "."),
    ("size-linkbig-minus", ["-S", "-1k", "link"], "."),
    ("type-e-link", ["-t", "e", "link"], "."),
    ("type-x-linkL", ["-L", "-t", "x", "link"], "."),
    ("type-f-linkL", ["-L", "-t", "f", "link"], "."),
    ("type-d-linkL", ["-L", "-t", "d", "link"], "."),
    ("type-f-link", ["-t", "f", "link"], "."),
    ("follow-loop", ["-L", "loop"], "."),
    ("follow-rdir", ["-L", "inner"], "."),
    ("locked", ["secret"], "."),
    ("locked-show", ["--show-errors", "secret"], "."),
    ("locked-root", [""], "locked"),
    ("ext-dotfile", ["-H", "-e", "txt", ""], "."),
    ("regex-unicode-dot", [r"^uni-.$"], "."),
    ("regex-unicode-dot2", [r"^uni-..$"], "."),
    ("regex-unicode-w", [r"^\w+\.txt$"], "."),
    ("regex-case-unicode", ["-i", "caf\u00e9"], "."),
    ("regex-dot-newline", ["new.line"], "."),
    ("regex-dotall", ["(?s)new.line"], "."),
    ("regex-word-boundary", [r"\bline\b"], "."),
    ("regex-repeat", [r"^t\d{4}\.txt$"], "."),
    ("regex-alt", ["^(t3599|t3600)"], "."),
    ("regex-backref", [r"(t)\1"], "."),
    ("regex-lookahead", ["t(?=3)"], "."),
    ("regex-empty-match", ["x*"], "."),
    ("regex-inline-i", ["(?i)upper"], "."),
    ("glob-star-dotfile", ["-H", "-g", "*"], "."),
    ("glob-class-neg", ["-g", "[!a]*.txt"], "."),
    ("glob-quest-dot", ["-H", "-g", "?.txt"], "."),
    ("fixed-slash", ["-F", "g/ok"], "."),
    ("fixed-empty", ["-F", ""], "."),
    ("changed-boundary-within", ["--changed-within", "1h", "^t36"], "."),
    ("changed-boundary-before", ["--changed-before", "1h", "^t36"], "."),
    ("changed-spaced", ["--changed-within", "2 hours", "^t36"], "."),
    ("changed-datetime", ["--changed-before", "2020-01-01T12:00:00Z", ""], "."),
    ("changed-badunit", ["--changed-within", "1x", ""], "."),
    ("exec-semi", ["-x", "echo", "{}", ";", "t3599"], "."),
    ("exec-self", ["-x", "./run.sh", "run"], "."),
    ("execbatch-empty", ["-X", "echo", "B:", "zzz-nope"], "."),
    ("execbatch-twice", ["-X", "echo", "{}", "{}", "t3599"], "."),
    ("exec-ph", ["-x", "echo", "{/}|{//}|{.}|{/.}"], "ph"),
    ("exec-ph-root", ["-x", "echo", "{/}|{//}|{.}|{/.}", "noext"], "ph"),
    ("list-big", ["-l", "big2"], "."),
    ("list-dir", ["-l", "-t", "d", "realdir"], "."),
    ("list-link", ["-l", "link-rdir"], "."),
    ("color-partial", ["-c", "always", "txt"], "."),
    ("color-alt", ["-c", "always", "t3599|t3600"], "."),
    ("color-dir", ["-c", "always", "-t", "d", "realdir"], "."),
    ("color-fullpath", ["-c", "always", "-p", "realdir/inner"], "."),
    ("color-fixed", ["-c", "always", "-F", "inner"], "."),
    ("color-glob", ["-c", "always", "-g", "*.txt"], "."),
    ("color-nocolor-env", ["-c", "always", "t3599"], "."),
    ("strip-never-explicit", ["--strip-cwd-prefix=never", "t3599", "."], "."),
    ("strip-auto-explicit", ["--strip-cwd-prefix=auto", "t3599", "."], "."),
    ("strip-bare", ["--strip-cwd-prefix", "t3599"], "."),
    ("abs-linkroot", ["-a", "inner", "link-rdir"], "."),
    ("abs-slashroot", ["-a", "-d", "1", "etc"], "/"),
    ("root-dotdot", ["inner", "realdir/.."], "."),
    ("root-empty", ["", ""], "."),
    ("root-doubleslash", ["inner", "realdir//"], "."),
    ("base-dir-root", ["-C", "g", "", "sub"], "."),
    ("opt-forms1", ["-tf", "t3599"], "."),
    ("opt-forms2", ["-etxt", "t3599"], "."),
    ("opt-forms3", ["--type", "f", "--extension=txt", "t3599"], "."),
    ("opt-forms4", ["-d=1", "t3599"], "."),
    ("opt-forms5", ["-S+1k", ""], "."),
    ("opt-forms6", ["-HI", "t3599"], "."),
    ("opt-missing-val", ["-t"], "."),
    ("opt-maxres0", ["--max-results", "0", ""], "."),
    ("opt-depth-neg", ["-d", "-1", ""], "."),
    ("opt-depth-abc", ["-d", "abc", ""], "."),
    ("opt-minmax", ["--min-depth", "3", "-d", "1", ""], "."),
    ("opt-exact-max", ["--exact-depth", "2", "-d", "3", ""], "."),
    ("opt-quiet-maxres", ["-q", "--max-results", "1", ""], "."),
    ("opt-exec-maxres", ["-x", "echo", "{}", "--max-results", "1"], "."),
    ("opt-list-quiet", ["-l", "-q", ""], "."),
    ("opt-fd-exact", ["--exact", "t3599.txt"], "."),
    ("opt-fd-format", ["--format", "{path}", ""], "."),
    ("opt-fd-norequiregit", ["--no-require-git", ""], "g"),
    ("opt-fd-noignoreparent", ["--no-ignore-parent", ""], "par/sub"),
    ("tracked4", ["--tracked", ""], "repo4"),
    ("tracked4-size", ["--tracked", "-S", "+10b", ""], "repo4"),
    ("tracked4-x", ["--tracked", "-t", "x", ""], "repo4"),
    ("tracked-parent", ["--tracked", "", "repo4"], "."),
    ("tracked-fullpath", ["--tracked", "-p", "repo4/a"], "."),
    ("deep300", ["leaf"], "."),
    ("deep300-count", ["-t", "d", "-d", "400", ""], "."),
    ("prune-typef", ["--prune", "-t", "f", "g"], "."),
    ("exclude-baseroot", ["-E", "sub/*.txt", ""], "g"),
    ("exclude-baseroot2", ["-E", "g/sub/*.txt", ""], "g"),
    ("exclude-starpath", ["-E", "*/root.txt", ""], "g"),
    ("order-j1", ["-j", "1", ""], "g"),
    ("regex-dollar-newline", ["line$"], "."),
    ("regex-caret-newline", ["^line"], "."),
    ("glob-doublestar-name", ["-g", "**/inner.txt"], "."),
    ("glob-doublestar-full", ["-p", "-g", "**/inner.txt"], "."),
]

def main():
    build()
    print(f"### {LABEL} bin={BIN}")
    for name, args, cwdsub in CELLS:
        cwd = BASE if cwdsub == "." else (cwdsub if cwdsub.startswith("/") else os.path.join(BASE, cwdsub))
        env = dict(os.environ, HOME=os.path.join(BASE, "home"), GIT_CONFIG_NOSYSTEM="1")
        if name == "color-nocolor-env":
            env["NO_COLOR"] = "1"
        try:
            r = subprocess.run([BIN] + args, cwd=cwd, env=env, capture_output=True, timeout=60)
            out = r.stdout
            if name == "order-j1":
                lines = out.split(b"\n")
                out_s = "ORDER:" + "|".join(l.decode("utf-8", "backslashreplace") for l in lines if l)
            elif b"\x00" in out:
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
    # restore locked perms for cleanup
    try:
        os.chmod(os.path.join(BASE, "locked"), 0o755)
    except OSError:
        pass

if __name__ == "__main__":
    main()

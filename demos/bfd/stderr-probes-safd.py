#!/usr/bin/env python3
"""Differential stderr probes: bfd ground truth vs safd (llvm+asm).

Program-name identity (bfd: prefix, Usage: bfd, `bfd -h`) is normalized
to safd before comparing rc/stdout/stderr byte-for-byte.
Usage: python3 stderr-probes-safd.py [corpus-dir]
"""
import subprocess, os, sys
CORPUS = sys.argv[1] if len(sys.argv) > 1 else "/tmp/xhj-stderr-probe"
os.chdir(CORPUS)
ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bin", "bfd")
S = os.path.join(ROOT, "safd")
A = os.path.join(ROOT, "safd-asm")
def norm(x):
    return x.replace("bfd: ", "safd: ").replace("Usage: bfd", "Usage: safd").replace("`bfd -h`", "`safd -h`")
def run(b, args):
    r = subprocess.run([b] + args, capture_output=True, text=True, timeout=30)
    return r.returncode, r.stdout, norm(r.stderr)
CASES = [
["--frobnicate"],["-o"],["--search-path"],["--exact"],["--format"],["--no-require-git"],["--no-ignore-parent"],["--regex"],["--no-hidden"],["--ignore"],["--no-hidde"],["--hid"],["--thre"],["--exact-de"],["--prin"],["--no-ignore-v"],["--hidxn"],["--extens"],["--extensx"],["--gl"],["--max-count"],["--frobnicate=1"],["-O"],["-z"],["-m"],
["-j","abc"],["-c","sometimes"],["-d=1"],["-d","abc"],["--min-depth","abc"],["--max-results","abc"],["--exact-depth","abc"],["--max-depth="],["--color="],["-t","z"],["-S","10z"],["--type="],["--size="],["-d-1"],["--threads=-1"],
["--strip-cwd-prefix=always","txt","."],["--strip-cwd-prefix=never","t","."],["--strip-cwd-prefix=auto","t","."],["-q","-x","echo","a.txt"],["-l","-q"],["--max-results","3","-x","echo"],["--max-results","3","-l"],["-l","-x","echo"],["-l","-X","echo"],["-X","echo","{}","{}","t"],["--exact-depth","2","-d","3"],["--exact-depth","1","--min-depth","1"],
["--changed-within","soon"],["--changed-before","1x"],["--changed-within="],["-C","nope"],["-C","abc.txt"],["-C",""],["--base-directory="],
["--max-depth"],["--size"],["-S"],["--extension"],["-e"],["--exclude"],["-E"],["-d"],["--type"],
["-i","-s","abc"],["-s","-i","abc"],["--hidden=true"],["--hidden=false"],["-H","--hidden=false"],["--hidden=false","-H"],["--hidden=1"],["--hidden=TRUE"],["--quiet=1"],["--help=1"],["--version=false"],["--ignore-case=false","ABC"],["-i","--ignore-case=false","abc"],["--strip-cwd-prefix=foo"],["--strip-cwd-prefix="],["--strip-cwd-prefix=always","--strip-cwd-prefix=foo"],
["--hiden"],["--max-dep"],["--colr"],["--quite2"],["--exact-"],["--changed-wi"],["--changed-wit"],["--one-file-sy"],["--absolute-px"],["--no-ignore-vc"],["--siz"],["--versio"],["--exec-batc"],["--threds"],["--print"],["--andx"],
]
bad = 0
for args in CASES:
    b = run(B, args); s = run(S, args); a = run(A, args)
    if not (b == s == a):
        bad += 1
        print("DIFF", args)
        print(" BFD :", b)
        print(" SAFD:", s)
        if a != s: print(" ASM :", a)
print("cases", len(CASES), "diffs", bad)
sys.exit(1 if bad else 0)

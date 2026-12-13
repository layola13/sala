#!/usr/bin/env python3
"""Path-escaping probes (control / DEL / invalid UTF-8 / NBSP /
emoji filenames) vs recorded bdu ground truth gt/escape-gt.txt
(regenerate with --record BDU_BIN). Compares normalized output
lines mentioning .bin across default/json/export/tree views."""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ROOT, "escape-corpus")
GTFILE = os.path.join(ROOT, "gt/escape-gt.txt")
NAMES = [b"a\xa0b.bin", b"a\x80b.bin", b"a\x9fb.bin", b"a\xffb.bin",
         b"a\xc3\xa9b.bin", b"a\xe4\xb8\xadb.bin", b"a\xc2\xa0b.bin",
         b"a\xf0\x9f\x98\x80b.bin", b"a\x7fb.bin"]

def build():
    if os.path.exists(CORPUS):
        shutil.rmtree(CORPUS)
    os.makedirs(CORPUS)
    for i, n in enumerate(NAMES):
        with open(os.path.join(os.fsencode(CORPUS), n), "wb") as f:
            f.write(b"x" * (1000 + i))

def norm(b):
    s = b.decode("utf-8", "backslashreplace")
    s = re.sub(r"scan=\d+ms", "scan=Xms", s)
    s = re.sub(r'"scan_ms":\d+', '"scan_ms":0', s)
    s = re.sub(r'"timestamp":\d+', '"timestamp":0', s)
    s = re.sub(r'"mtime":\d+', '"mtime":0', s)
    s = re.sub(r'"ino":\d+', '"ino":0', s)
    s = re.sub(r'"dev":\d+', '"dev":0', s)
    s = s.replace('"progname":"bdu"', '"progname":"P"').replace('"progname":"sadu"', '"progname":"P"')
    return s

def collect(binpath):
    lines = []
    for args in [[], ["--json"], ["-o", "-"], ["--tree"]]:
        r = subprocess.run([os.path.abspath(binpath)] + args + ["."],
                           cwd=CORPUS, capture_output=True)
        lines.append(f"ARGS {args} rc {r.returncode}")
        for line in norm(r.stdout).split("\n"):
            if ".bin" in line:
                lines.append(line)
    return lines

def main():
    build()
    if len(sys.argv) > 2 and sys.argv[1] == "--record":
        lines = collect(sys.argv[2])
        open(GTFILE, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"recorded {len(lines)} lines -> {GTFILE}")
        return 0
    cand = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sadu")
    got = collect(cand)
    exp = open(GTFILE, encoding="utf-8").read().splitlines()
    same = got == exp
    print(f"ESCAPE {'PASS' if same else 'DIFF'} lines={len(got)}/{len(exp)}")
    if not same:
        for x, y in zip(exp, got):
            if x != y:
                print(" GT  ", x); print(" SADU", y)
    return 0 if same else 1

if __name__ == "__main__":
    sys.exit(main())

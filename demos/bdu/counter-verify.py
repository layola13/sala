#!/usr/bin/env python3
"""Counterexample probes for sadu vs bdu ground truth (47 cases,
three classes: silent acceptance / mistranslation / false
rejection). Expectations are recorded from bdu 0.1.1 in
gt/counter-gt.json (regenerate with --record BDU_BIN); default
mode needs no bdu binary. Byte compare after identity+volatile
normalization (progname, version, scan_ms, timestamp, mtime,
ino, dev)."""
import base64, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ROOT, "counter-corpus")
GTJSON = os.path.join(ROOT, "gt/counter-gt.json")

def build():
    if os.path.exists(CORPUS):
        shutil.rmtree(CORPUS)
    os.makedirs(CORPUS)
    def w(p, data=b"x" * 100):
        fp = os.path.join(CORPUS, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "wb") as f:
            f.write(data)
    w("a.bin", b"x" * 5000); w("B.BIN", b"x" * 3000); w("c.tar.gz", b"x" * 2000)
    w(".dotfile", b"x" * 100); w("noext", b"x" * 100)
    w("with\nnewline.bin", b"x" * 700); w("with\ttab.bin", b"x" * 800)
    w("-dash.bin", b"x" * 900); w("uni.bin", b"x" * 600)
    w("d1/shared.bin", b"y" * 4000)
    for d in ("d2", "d3"):
        os.makedirs(os.path.join(CORPUS, d), exist_ok=True)
        os.link(os.path.join(CORPUS, "d1/shared.bin"), os.path.join(CORPUS, d, "shared.bin"))
    os.link(os.path.join(CORPUS, "d1/shared.bin"), os.path.join(CORPUS, "top-shared.bin"))
    w("d1/only.bin", b"z" * 100)
    with open(os.path.join(CORPUS, "sparse.bin"), "wb") as f:
        f.truncate(1 << 20)
    os.symlink("d1", os.path.join(CORPUS, "linkdir"))
    os.symlink("a.bin", os.path.join(CORPUS, "linkfile"))
    os.symlink("linkdir", os.path.join(CORPUS, "linkchain"))
    deep = CORPUS
    for i in range(60):
        deep = os.path.join(deep, "n")
    os.makedirs(deep, exist_ok=True)
    with open(os.path.join(deep, "leaf.bin"), "wb") as f:
        f.write(b"x" * 1234)
    w("imports/garbage.json", b"not json at all {{{")
    w("imports/ver2.json", b'[2,0,{"progname":"x","progver":"1","timestamp":1},[{"name":"r","dsize":4096}]]')
    w("imports/empty.json", b"")
    w("imports/ok.json", b'[1,0,{"progname":"ncdu","progver":"1","timestamp":1},[{"name":"r","dsize":4096,"dev":1},{"name":"f.bin","asize":100,"dsize":4096,"mtime":1}]]')
    w("imports/truncated.json", b'[1,0,{"progname":"ncdu"')

CASES = [
    ("sa-unknown-long", ["--frobnicate", "."]),
    ("sa-top-neg", ["--top", "-1", "."]),
    ("sa-top-alpha", ["--top", "abc", "."]),
    ("sa-top-float", ["--top", "1.5", "."]),
    ("sa-depth-neg", ["-d", "-2", "."]),
    ("sa-depth-alpha", ["-d", "x", "."]),
    ("sa-minbytes-123k", ["--min-bytes", "1.2.3K", "."]),
    ("sa-thr-garbage", ["-t", "zz", "."]),
    ("sa-import-garbage", ["-f", "imports/garbage.json"]),
    ("sa-import-ver2", ["-f", "imports/ver2.json"]),
    ("sa-import-empty", ["-f", "imports/empty.json"]),
    ("sa-import-truncated", ["-f", "imports/truncated.json"]),
    ("sa-import-missing", ["-f", "imports/nope.json"]),
    ("sa-export-baddir", ["-o", "/nonexistent-dir-xyz/out.json", "."]),
    ("sa-both-b-m", ["-b", "-m", "-s", "."]),
    ("sa-sort-bad", ["--sort", "bogus", "."]),
    ("sa-empty-arg", ["-s", ""]),
    ("sa-dashdash-file", ["-s", "--", "-dash.bin"]),
    ("mt-newline-paths0", ["--paths-only", "-0", "."]),
    ("mt-newline-json", ["--json", "."]),
    ("mt-hl-3dirs-d1", ["-d", "1", "-k", "."]),
    ("mt-hl-3dirs-l", ["-l", "-d", "1", "-k", "."]),
    ("mt-hl-json", ["--json", "."]),
    ("mt-sparse-json", ["--json", "-a", "sparse.bin"]),
    ("mt-linkdir-L-d2", ["-L", "-d", "2", "-k", "."]),
    ("mt-linkchain-L", ["-L", "-s", "linkchain"]),
    ("mt-byext", ["--json", "--by-ext", "."]),
    ("mt-deep60", ["-s", "n"]),
    ("mt-deep60-json", ["--json", "n"]),
    ("mt-export-hl4", ["-o", "-", "."]),
    ("mt-import-ok", ["-f", "imports/ok.json"]),
    ("mt-import-ok-json", ["-f", "imports/ok.json", "--json"]),
    ("mt-import-ok-tree", ["-f", "imports/ok.json", "--tree"]),
    ("mt-exclude-star", ["-E", "*", "-s", "."]),
    ("mt-exclude-dirname", ["-E", "d1", "-s", "-k", "."]),
    ("mt-top1-tie", ["--top", "1", "."]),
    ("fr-top0", ["--top", "0", "."]),
    ("fr-d0", ["-d", "0", "."]),
    ("fr-minbytes0", ["--min-bytes", "0", "."]),
    ("fr-thr0", ["-t", "0", "-k", "."]),
    ("fr-linkfile-L", ["-L", "-s", "linkfile"]),
    ("fr-file-trailslash", ["-s", "a.bin/"]),
    ("fr-dot-slash", ["-s", "./a.bin"]),
    ("fr-dashfile-dot", ["-s", "./-dash.bin"]),
    ("fr-multi-same", ["-s", "a.bin", "a.bin", "a.bin"]),
    ("fr-root-is-file-json", ["--json", "a.bin"]),
    ("fr-import-ok-sum", ["-f", "imports/ok.json", "-s"]),
]

def norm(b):
    s = b.decode("utf-8", "backslashreplace")
    s = re.sub(r"scan=\d+ms", "scan=Xms", s)
    s = re.sub(r'"scan_ms":\d+', '"scan_ms":0', s)
    s = re.sub(r'"timestamp":\d+', '"timestamp":0', s)
    s = re.sub(r'"mtime":\d+', '"mtime":0', s)
    s = re.sub(r'"ino":\d+', '"ino":0', s)
    s = re.sub(r'"dev":\d+', '"dev":0', s)
    s = s.replace('"progname":"bdu"', '"progname":"P"').replace('"progname":"sadu"', '"progname":"P"')
    s = s.replace("bdu:", "P:").replace("sadu:", "P:")
    s = s.replace("bdu 0.1.1", "P V").replace("sadu 0.1.0", "P V")
    s = s.replace("bdu [OPTIONS]", "P [OPTIONS]").replace("sadu [OPTIONS]", "P [OPTIONS]")
    return s.encode()

def run(binpath, args):
    try:
        r = subprocess.run([binpath] + args, cwd=CORPUS, capture_output=True, timeout=60)
        return r.returncode, norm(r.stdout), norm(r.stderr)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

def main():
    build()
    if len(sys.argv) > 2 and sys.argv[1] == "--record":
        gt = {}
        for name, args in CASES:
            rc, out, err = run(os.path.abspath(sys.argv[2]), args)
            gt[name] = {"rc": rc,
                        "out": base64.b64encode(out).decode(),
                        "err": base64.b64encode(err).decode()}
        json.dump(gt, open(GTJSON, "w"), indent=1)
        print(f"recorded {len(gt)} cases -> {GTJSON}")
        return 0
    cand = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "sadu")
    gt = json.load(open(GTJSON))
    results = []
    for name, args in CASES:
        crc, cout, cerr = run(cand, args)
        g = gt[name]
        same = (g["rc"] == crc and base64.b64decode(g["out"]) == cout
                and base64.b64decode(g["err"]) == cerr)
        results.append((name, same))
        print(f"{'PASS' if same else 'DIFF'} {name} gt_rc={g['rc']} cand_rc={crc}")
        if not same:
            print("  gt_out :", base64.b64decode(g["out"])[:400])
            print("  cand_out:", cout[:400])
    npass = sum(1 for _, s in results if s)
    print(json.dumps({"total": len(results), "pass": npass,
                      "diff_cases": [n for n, s in results if not s]}))
    return 0 if npass == len(results) else 1

if __name__ == "__main__":
    sys.exit(main())

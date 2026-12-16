#!/usr/bin/env python3
import subprocess, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", str(ROOT / "sajq")), ("asm", str(ROOT / "sajq-asm"))]
def run(b, f, inp=b"null"):
    t0 = time.time()
    p = subprocess.run([b, "-c", f], input=inp, capture_output=True)
    return p.returncode, p.stdout[:80], p.stderr[:120], round(time.time() - t0, 2)

# cache trap without binds
for f in ["[range(3000000)] | map(. + 777) | .[2999999]",
          "[range(3000000)] | map(tostring + \"abc\") | .[2999999]",
          "[range(3000000)] | map(. + 777) | add"]:
    print(f, "llvm", run(BINS[0][1], f), "asm", run(BINS[1][1], f), "bjq", run(BJQ, f), flush=True)

# object parse correctness at 200k (quadratic finalization is pre-existing)
data = ("{" + ",".join('"k%d":%d' % (i, i % 100) for i in range(200000)) + "}").encode()
for bn, b in BINS:
    print("obj200k", bn, run(b, "length", data), run(b, ".k199999", data), flush=True)
print("obj200k bjq", run(BJQ, "length", data), flush=True)

# object parse overflow: 3M keys -> scratch cap (3 slots/pair, cap 8388608)
data3 = ("{" + ",".join('"k%d":%d' % (i, i % 100) for i in range(3000000)) + "}").encode()
for bn, b in BINS:
    print("obj3m-overflow", bn, run(b, "length", data3), flush=True)

# pairs path via from_entries 1M
for bn, b in BINS:
    print("fromentries1m", bn, run(b, '[range(1000000)] | map({key: ("k"+tostring), value: .}) | from_entries | length'), flush=True)
print("fromentries1m bjq", run(BJQ, '[range(1000000)] | map({key: ("k"+tostring), value: .}) | from_entries | length'), flush=True)

# strs repeat rc boundary
for n in [536870800, 536870850, 536870860, 536870870, 536870880, 536870885, 536870888, 536870900]:
    print("repeat", n, run(BINS[0][1], '"x"*%d|length' % n), flush=True)
print("repeat2char", run(BINS[0][1], '"xy"*268435444|length'), flush=True)
print("repeat-over-out", run(BINS[0][1], '"x"*536870889|length'), flush=True)
print("DONE")

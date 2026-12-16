#!/usr/bin/env python3
import subprocess, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", str(ROOT / "sajq")), ("asm", str(ROOT / "sajq-asm"))]
def run(b, f, inp=b"null"):
    t0 = time.time()
    p = subprocess.run([b, "-c", f], input=inp, capture_output=True)
    return p.returncode, p.stdout[:80], p.stderr[:100], round(time.time() - t0, 2)

# string literal cache trap (node id > 2097152, total nodes < cap)
f = "[range(2200000)] | map(tostring + \"abc\") | .[2199999]"
print(f, "llvm", run(BINS[0][1], f), "asm", run(BINS[1][1], f), "bjq", run(BJQ, f), flush=True)

# from_entries pairs path 200k
f = '[range(200000)] | map({key: ("k"+tostring), value: .}) | from_entries | length'
for bn, b in BINS:
    print("fromentries200k", bn, run(b, f), flush=True)
print("fromentries200k bjq", run(BJQ, f), flush=True)

# object parse asm 100k
data = ("{" + ",".join('"k%d":%d' % (i, i % 100) for i in range(100000)) + "}").encode()
print("obj100k asm", run(BINS[1][1], "length", data), run(BINS[1][1], ".k99999", data), flush=True)
print("obj100k bjq", run(BJQ, "length", data), flush=True)

# object parse overflow 3M (scratch 3 slots/pair)
data3 = ("{" + ",".join('"k%d":%d' % (i, i % 100) for i in range(3000000)) + "}").encode()
for bn, b in BINS:
    print("obj3m-overflow", bn, run(b, "length", data3), flush=True)

# strs repeat boundary (strscap window: total strs len cap-24 rc0, above rc5 after output)
for n in [536870880, 536870885, 536870887, 536870888, 536870900]:
    print("repeat", n, run(BINS[0][1], '"x"*%d|length' % n), flush=True)
print("repeat-asm-887", run(BINS[1][1], '"x"*536870887|length'), flush=True)
print("repeat2char", run(BINS[0][1], '"xy"*268435443|length'), flush=True)
print("DONE")

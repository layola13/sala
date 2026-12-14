#!/usr/bin/env python3
"""sajq seg3 prep-7: serialize-phase bench, buf3 vs buf2 vs llvm vs bjq.
Gate: rc + stdout sha vs bjq first (rc must be 0), then min-of-9.
Cells isolate the serialize path (tostring/tojson) on the prep-6
corpora, plus print-path controls that must not move.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
BUF2 = "/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2"
BUF3 = "/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq-asm-buf3"
REPS = 9

INTS = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
FLOATS = json.dumps([123456.789 + (i % 1000) * 0.001 for i in range(500000)]).encode()
OBJS = json.dumps([{"a": i % 100, "b": i % 7} for i in range(220000)]).encode()
DEEP = json.dumps([{"n": {"n": {"n": [i % 9, {"s": "y" * (i % 20)}]}}} for i in range(120000)]).encode()

CELLS = [
    ("ints-tostring-len", ["tostring|length"], INTS),
    ("ints-tojson-len", ["tojson|length"], INTS),
    ("floats-tostring-len", ["tostring|length"], FLOATS),
    ("objs-tostring-len", ["tostring|length"], OBJS),
    ("deep-tostring-len", ["tostring|length"], DEEP),
    ("ints-map-tostring", ["-c", "[.[]|tostring]|length"], INTS),
    ("ints-id-compact", ["-c", "."], INTS),
    ("ints-empty", ["empty"], INTS),
]

def run(b, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([b] + args, input=data, capture_output=True)
    return time.perf_counter() - t0, p.returncode, p.stdout

bins = [("bjq", BJQ), ("llvm", LLVM), ("buf2", BUF2), ("buf3", BUF3)]
print("== ser bench: gate vs bjq, min-of-%d ==" % REPS)
for name, args, data in CELLS:
    ref = None
    ok = True
    times = {}
    for bn, b in bins:
        best = None
        for _ in range(REPS):
            dt, rc, out = run(b, args, data)
            h = hashlib.sha256(out).hexdigest()
            if bn == "bjq":
                if rc != 0:
                    ok = False
                ref = (rc, h)
            else:
                if (rc, h) != ref:
                    ok = False
            if best is None or dt < best:
                best = dt
        times[bn] = best
    print("%-22s gate=%s bjq=%.4f llvm=%.4f buf2=%.4f buf3=%.4f buf3/buf2=%.3f buf3/llvm=%.2f" % (
        name, "PASS" if ok else "FAIL", times["bjq"], times["llvm"],
        times["buf2"], times["buf3"], times["buf3"] / times["buf2"],
        times["buf3"] / times["llvm"]))

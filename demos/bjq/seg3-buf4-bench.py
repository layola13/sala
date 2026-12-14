#!/usr/bin/env python3
"""sajq seg3 prep-8: serialize-phase bench, buf4 vs buf3 vs llvm vs bjq.
Gate: rc + stdout sha vs bjq first (rc must be 0), then min-of-9.
String-heavy cells isolate ser_escaped; prep-7 cells carried for
regression comparison; print-path controls must not move.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
BUF3 = "/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq-asm-buf3"
BUF4 = "/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354/sajq-asm-buf4"
REPS = 9

INTS = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
FLOATS = json.dumps([123456.789 + (i % 1000) * 0.001 for i in range(500000)]).encode()
OBJS = json.dumps([{"a": i % 100, "b": i % 7} for i in range(220000)]).encode()
DEEP = json.dumps([{"n": {"n": {"n": [i % 9, {"s": "y" * (i % 20)}]}}} for i in range(120000)]).encode()
STRS = json.dumps(["value-%d-abcdefghijklmnopqrstuvwxyz" % (i % 10000) for i in range(300000)]).encode()
ESC = json.dumps(["a\"b\\c\nd\te" * 8 for i in range(150000)]).encode()
KEYS = json.dumps([{"alpha": i % 100, "beta": "x" * (i % 30), "gamma": i % 2 == 0, "delta": None} for i in range(200000)]).encode()
LONG = json.dumps(["z" * 5000] * 4000).encode()

CELLS = [
    ("strs-tostring-len", ["tostring|length"], STRS),
    ("esc-tostring-len", ["tostring|length"], ESC),
    ("keys-tostring-len", ["tostring|length"], KEYS),
    ("long-tostring-len", ["tostring|length"], LONG),
    ("objs-tostring-len", ["tostring|length"], OBJS),
    ("deep-tostring-len", ["tostring|length"], DEEP),
    ("ints-tostring-len", ["tostring|length"], INTS),
    ("floats-tostring-len", ["tostring|length"], FLOATS),
    ("ints-id-compact", ["-c", "."], INTS),
    ("ints-empty", ["empty"], INTS),
]

def run(b, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([b] + args, input=data, capture_output=True)
    return time.perf_counter() - t0, p.returncode, p.stdout

bins = [("bjq", BJQ), ("llvm", LLVM), ("buf3", BUF3), ("buf4", BUF4)]
print("== ser bench buf4: gate vs bjq, min-of-%d ==" % REPS)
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
    print("%-22s gate=%s bjq=%.4f llvm=%.4f buf3=%.4f buf4=%.4f buf4/buf3=%.3f buf4/llvm=%.2f" % (
        name, "PASS" if ok else "FAIL", times["bjq"], times["llvm"],
        times["buf3"], times["buf4"], times["buf4"] / times["buf3"],
        times["buf4"] / times["llvm"]), flush=True)

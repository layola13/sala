import hashlib, json, subprocess, time
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
B5 = "/media/vdb/xiaohuoji-work/sajq-buf5-proto-53354/sajq-asm-buf5"
B7 = "/media/vdb/xiaohuoji-work/sajq-buf7-proto-53354/sajq-asm-buf7"
B8 = "/media/vdb/xiaohuoji-work/sajq-buf8-proto-53354/sajq-asm-buf8"
B9 = "/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-asm-buf9"
INTS = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
FLOATS = json.dumps([123456.789 + (i % 1000) * 0.001 for i in range(500000)]).encode()
OBJS = json.dumps([{"a": i % 100, "b": i % 7} for i in range(220000)]).encode()
DEEP = json.dumps([{"n": {"n": {"n": [i % 9, {"s": "y" * (i % 20)}]}}} for i in range(120000)]).encode()
STRS = json.dumps(["value-%d-abcdefghijklmnopqrstuvwxyz" % (i % 10000) for i in range(300000)]).encode()
ESC = json.dumps(['a"b\\c\nd\te' * 8 for i in range(150000)]).encode()
KEYS = json.dumps([{"alpha": i % 100, "beta": "x" * (i % 30), "gamma": i % 2 == 0, "delta": None} for i in range(200000)]).encode()
LONG = json.dumps(["z" * 5000] * 4000).encode()
CELLS = [
    ("strs-tostring-len", ["tostring|length"], STRS), ("esc-tostring-len", ["tostring|length"], ESC),
    ("keys-tostring-len", ["tostring|length"], KEYS), ("long-tostring-len", ["tostring|length"], LONG),
    ("objs-tostring-len", ["tostring|length"], OBJS), ("deep-tostring-len", ["tostring|length"], DEEP),
    ("ints-tostring-len", ["tostring|length"], INTS), ("floats-tostring-len", ["tostring|length"], FLOATS),
    ("ints-id-compact", ["-c", "."], INTS), ("ints-empty", ["empty"], INTS),
    ("ints-map-add", ["map(.+1)|length"], INTS), ("ints-select-sum", ["[.[]|select(.>123900)]|length"], INTS),
    ("objs-map-ab", ["map(.a+.b)|length"], OBJS), ("keys-map-alpha", ["map(.alpha)|length"], KEYS),
    ("ints-reduce", ["reduce .[] as $x (0; .+$x)"], INTS),
]
def run(b, args, data):
    t0 = time.perf_counter(); p = subprocess.run([b] + args, input=data, capture_output=True)
    return time.perf_counter() - t0, p.returncode, p.stdout
print("== buf9 bench: gate vs bjq, min-of-9, buf5/buf7/buf8/buf9 ==", flush=True)
for name, args, data in CELLS:
    res = {}
    for bn, b in [("bjq", BJQ), ("buf5", B5), ("buf7", B7), ("buf8", B8), ("buf9", B9)]:
        ts = []; rc = None; out = None
        for _ in range(9):
            t, rc, out = run(b, args, data); ts.append(t)
        res[bn] = (min(ts), rc, hashlib.sha256(out).hexdigest()[:12])
    eq = res["buf5"][2] == res["buf7"][2] == res["buf8"][2] == res["buf9"][2] == res["bjq"][2] and res["buf9"][1] == 0
    note = "eq" if eq else ("DIFF b9rc=%d b7rc=%d bjqrc=%d" % (res["buf9"][1], res["buf7"][1], res["bjq"][1]))
    print("%-20s %s bjq=%.4f buf5=%.4f buf7=%.4f buf8=%.4f buf9=%.4f b9/b7=%.3f b9/b5=%.3f b9/bjq=%.2f" % (
        name, note, res["bjq"][0], res["buf5"][0], res["buf7"][0], res["buf8"][0], res["buf9"][0],
        res["buf9"][0] / res["buf7"][0], res["buf9"][0] / res["buf5"][0], res["buf9"][0] / res["bjq"][0]), flush=True)
print("BENCH_DONE", flush=True)

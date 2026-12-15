import hashlib, json, subprocess, time
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
B5 = "/media/vdb/xiaohuoji-work/sajq-buf5-proto-53354/sajq-asm-buf5"
B7 = "/media/vdb/xiaohuoji-work/sajq-buf7-proto-53354/sajq-asm-buf7"
B8 = "/media/vdb/xiaohuoji-work/sajq-buf8-proto-53354/sajq-asm-buf8"
B9 = "/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-asm-buf9"
STRS = json.dumps(["value-%d-abcdefghijklmnopqrstuvwxyz" % (i % 10000) for i in range(300000)]).encode()
ESC = json.dumps(['a"b\\c\nd\te' * 8 for i in range(150000)]).encode()
KEYS = json.dumps([{"alpha": i % 100, "beta": "x" * (i % 30), "gamma": i % 2 == 0, "delta": None} for i in range(200000)]).encode()
OBJS = json.dumps([{"a": i % 100, "b": i % 7} for i in range(220000)]).encode()
INTS = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
CELLS = [
    ("strs-empty(parse)", ["empty"], STRS), ("strs-tostring-len", ["tostring|length"], STRS),
    ("esc-empty(parse)", ["empty"], ESC), ("esc-tostring-len", ["tostring|length"], ESC),
    ("keys-empty(parse)", ["empty"], KEYS), ("keys-tostring-len", ["tostring|length"], KEYS),
    ("objs-empty(parse)", ["empty"], OBJS), ("objs-tostring-len", ["tostring|length"], OBJS),
    ("ints-empty(parse)", ["empty"], INTS), ("ints-tostring-len", ["tostring|length"], INTS),
]
def run(b, args, data):
    t0 = time.perf_counter(); p = subprocess.run([b] + args, input=data, capture_output=True)
    return time.perf_counter() - t0, p.returncode, p.stdout
print("== buf9 phase split: 3 windows x min-of-9 ==", flush=True)
for w in (1, 2, 3):
    print("-- window %d --" % w, flush=True)
    for name, args, data in CELLS:
        res = {}
        for bn, b in [("bjq", BJQ), ("buf5", B5), ("buf7", B7), ("buf8", B8), ("buf9", B9)]:
            ts = []; rc = None; out = None
            for _ in range(9):
                t, rc, out = run(b, args, data); ts.append(t)
            res[bn] = (min(ts), rc, hashlib.sha256(out).hexdigest()[:12])
        eq = res["buf5"][2] == res["buf7"][2] == res["buf8"][2] == res["buf9"][2] == res["bjq"][2] and res["buf9"][1] == 0
        print("w%d %-20s %s bjq=%.4f buf5=%.4f buf7=%.4f buf8=%.4f buf9=%.4f b9/b7=%.3f b9/b5=%.3f b8/b7=%.3f" % (
            w, name, "eq" if eq else "DIFF", res["bjq"][0], res["buf5"][0], res["buf7"][0], res["buf8"][0], res["buf9"][0],
            res["buf9"][0] / res["buf7"][0], res["buf9"][0] / res["buf5"][0], res["buf8"][0] / res["buf7"][0]), flush=True)
print("PHASE_DONE", flush=True)

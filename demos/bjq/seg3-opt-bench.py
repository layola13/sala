#!/usr/bin/env python3
"""sajq seg3 prep-3b: asm-opt levels on inline source. Correctness gates timing."""
import hashlib, json, subprocess, time
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
P = "/media/vdb/xiaohuoji-work/sajq-inline-proto-53354/"
BINS = [("bjq", BJQ), ("llvm", LLVM), ("inline-off", P+"sajq-asm-inline"),
        ("inline-rt", P+"sajq-asm-optrt"), ("inline-basic", P+"sajq-asm-optbasic")]
def ints(n): return json.dumps([123456 + (i % 1000) for i in range(n)]).encode()
CELLS = [
    ("ints-500k-len", ["length"], ints(500000)),
    ("ints-500k-id", ["."], ints(500000)),
    ("strings-300k-len", ["length"], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("flat-objects-220k-len", ["length"], json.dumps([{"a": i%100, "b": i%7} for i in range(220000)]).encode()),
    ("nested-350k-len", ["length"], json.dumps([[i%5, i%3, i%11] for i in range(350000)]).encode()),
    ("deep-120k-len", ["length"], json.dumps([{"n": {"n": {"n": [i%9, {"s": "y"*(i%20)}]}}} for i in range(120000)]).encode()),
    ("floats-450k-len", ["length"], json.dumps([(i%1000)/7.0 for i in range(450000)]).encode()),
    ("dup-keys-id", ["."], b'[{"a":1,"b":2,"a":3},{"x":[1,2,{"y":null}],"x":true}]'),
    ("unicode-id", ["."], json.dumps(["héllo", "𝄞", "a/b", "tab\there"], ensure_ascii=False).encode()),
    ("numbers-id", ["."], b"[0,-0,1e10,1.5e-7,123456789012345678,0.1,-2.5E+3]"),
    ("mapfield-20k", [".[] | .a"], json.dumps([{"a": i%100, "b": i%7} for i in range(20000)]).encode()),
    ("filter-mix", ["map(select(.a>50)) | length"], json.dumps([{"a": i%100} for i in range(50000)]).encode()),
    ("err-leading-zero", ["length"], b"[012]"),
    ("err-bad-escape", ["length"], b'["a\\q"]'),
]
def run(b, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([b]+args, input=data, capture_output=True)
    return time.perf_counter()-t0, p.returncode, p.stdout, p.stderr
def main():
    for name, args, data in CELLS:
        ref = None; ok = True; keys = {}
        for bn, bp in BINS:
            _, rc, out, err = run(bp, args, data)
            keys[bn] = (rc, hashlib.sha256(out).hexdigest()[:12], len(out))
            if ref is None: ref = keys[bn]
            elif keys[bn] != ref:
                ok = False; print("  MISMATCH %s on %s ref=%s got=%s" % (name, bn, ref, keys[bn]))
        mins = {bn: min(run(bp, args, data)[0] for _ in range(5)) for bn, bp in BINS}
        print("%-22s equal=%s llvm=%.4f off=%.4f rt=%.4f basic=%.4f  off/basic=%.2fx basic/llvm=%.2fx" % (
            name, ok, mins["llvm"], mins["inline-off"], mins["inline-rt"], mins["inline-basic"],
            mins["inline-off"]/mins["inline-basic"], mins["inline-basic"]/mins["llvm"]))
if __name__ == "__main__":
    main()

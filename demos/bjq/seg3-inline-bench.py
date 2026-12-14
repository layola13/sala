#!/usr/bin/env python3
"""sajq seg3 prep-3: bench inline prototype vs base asm vs llvm vs bjq GT.

Correctness gates timing: per cell rc+stdout sha256+len must match bjq (valid
cells) and base==inline on stdout+rc+stderr(normalized) for error cells.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
BASE = "/media/vdb/xiaohuoji-work/sajq-inline-proto-53354/sajq-asm-base"
INL = "/media/vdb/xiaohuoji-work/sajq-inline-proto-53354/sajq-asm-inline"
REPS = 7

def ints(n): return json.dumps([123456 + (i % 1000) for i in range(n)]).encode()
CELLS = [
    ("ints-500k-len", ["length"], ints(500000)),
    ("ints-500k-id", ["."], ints(500000)),
    ("ints-500k-empty", ["empty"], ints(500000)),
    ("nulls-700k-len", ["length"], json.dumps([None]*700000).encode()),
    ("bools-700k-len", ["length"], json.dumps([True, False]*350000).encode()),
    ("empty-arrays-500k-len", ["length"], ("["+",".join(["[]"]*500000)+"]").encode()),
    ("strings-300k-len", ["length"], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("strings-300k-id", ["."], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("one-long-string-4M-len", ["length"], json.dumps("x"*4000000).encode()),
    ("esc-strings-len", ["length"], json.dumps(["a\\n\\u00e9"+str(i%10) for i in range(200000)]).encode()),
    ("flat-objects-220k-len", ["length"], json.dumps([{"a": i%100, "b": i%7} for i in range(220000)]).encode()),
    ("flat-objects-220k-id", ["."], json.dumps([{"a": i%100, "b": i%7} for i in range(220000)]).encode()),
    ("nested-350k-len", ["length"], json.dumps([[i%5, i%3, i%11] for i in range(350000)]).encode()),
    ("deep-120k-len", ["length"], json.dumps([{"n": {"n": {"n": [i%9, {"s": "y"*(i%20)}]}}} for i in range(120000)]).encode()),
    ("floats-450k-len", ["length"], json.dumps([(i%1000)/7.0 for i in range(450000)]).encode()),
    ("ws-padded-100k-len", ["length"], ("[ " + " , ".join(str(123456+(i%1000)) for i in range(100000)) + " ]").encode()),
    ("dup-keys-id", ["."], b'[{"a":1,"b":2,"a":3},{"x":[1,2,{"y":null}],"x":true}]'),
    ("unicode-id", ["."], json.dumps(["héllo", "𝄞", "a/b", "tab\there"], ensure_ascii=False).encode()),
    ("numbers-id", ["."], b"[0,-0,1e10,1.5e-7,123456789012345678,0.1,-2.5E+3]"),
    ("mapfield-20k", [".[] | .a"], json.dumps([{"a": i%100, "b": i%7} for i in range(20000)]).encode()),
]
ERR_CELLS = [
    ("err-trailing-comma", ["length"], b"[1,2,]"),
    ("err-leading-zero", ["length"], b"[012]"),
    ("err-bad-literal", ["length"], b"[tru]"),
    ("err-unterminated-string", ["length"], b'["abc]'),
    ("err-bad-escape", ["length"], b'["a\\q"]'),
    ("err-control-in-string", ["length"], b'["a\x01b"]'),
    ("err-missing-colon", ["length"], b'[{"a" 1}]'),
    ("err-bad-number", ["length"], b"[1e]"),
    ("err-minus-only", ["length"], b"[-]"),
    ("err-deep-129", ["length"], ("["*129 + "]"*129).encode()),
    ("err-garbage-after", ["length"], b"[1] x"),
    ("err-empty-input", ["length"], b""),
]

def run(b, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([b]+args, input=data, capture_output=True)
    return time.perf_counter()-t0, p.returncode, p.stdout, p.stderr

def main():
    bins = [("bjq", BJQ), ("llvm", LLVM), ("base", BASE), ("inline", INL)]
    print("== valid cells: correctness vs bjq, then min-of-%d ==" % REPS)
    nbad = 0
    for name, args, data in CELLS:
        ref = None; ok = True
        for bn, bp in bins:
            _, rc, out, _ = run(bp, args, data)
            key = (rc, hashlib.sha256(out).hexdigest()[:12], len(out))
            if ref is None: ref = key
            elif key != ref:
                ok = False; print("  MISMATCH %s on %s ref=%s got=%s" % (name, bn, ref, key))
        if not ok: nbad += 1
        mins = {}
        for bn, bp in bins:
            mins[bn] = min(run(bp, args, data)[0] for _ in range(REPS))
        print("%-24s equal=%s bjq=%.4f llvm=%.4f base=%.4f inline=%.4f  base/inline=%.2fx inline/llvm=%.2fx" % (
            name, ok, mins["bjq"], mins["llvm"], mins["base"], mins["inline"],
            mins["base"]/mins["inline"], mins["inline"]/mins["llvm"]))
    print("valid mismatch cells:", nbad)
    print("\n== error cells: base vs inline byte-equal (rc+stdout+stderr normalized) ==")
    ebad = 0
    for name, args, data in ERR_CELLS:
        _, rcb, outb, errb = run(BASE, args, data)
        _, rci, outi, erri = run(INL, args, data)
        nb = errb.replace(b"sajq-asm-base", b"SAJQ"); ni = erri.replace(b"sajq-asm-inline", b"SAJQ")
        same = (rcb == rci and outb == outi and nb == ni)
        _, rcg, outg, _ = run(BJQ, args, data)
        if not same: ebad += 1
        print("%-24s base==inline=%s rc base=%d inline=%d bjq=%d stdout_len=%d" % (name, same, rcb, rci, rcg, len(outb)))
        if not same:
            print("   base err=%r inline err=%r" % (errb[:200], erri[:200]))
    print("error mismatch cells:", ebad)

if __name__ == "__main__":
    main()

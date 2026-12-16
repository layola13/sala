#!/usr/bin/env python3
"""sajq seg3 prep-4: bench buffered-output prototype vs inline asm vs llvm vs bjq GT.

Correctness gates timing: per valid cell rc+stdout sha256+len must match bjq;
error cells buf vs inline byte-equal (rc+stdout+stderr normalized).
Extra cells: pretty-print identity (indent path), -r raw strings, sort-keys
object identity, error-value stderr path, multi-output map, unbuffered flag,
help/version exits, giant number token digits (scratch crossing), 9MB string
output (buffer flush boundary), nested escapes.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
INL = "/media/vdb/xiaohuoji-work/sajq-inline-proto-53354/sajq-asm-inline"
BUF = "/media/vdb/xiaohuoji-work/sajq-buf-proto-53354/sajq-asm-buf"
REPS = 7

def ints(n): return json.dumps([123456 + (i % 1000) for i in range(n)]).encode()
CELLS = [
    ("ints-500k-len", ["length"], ints(500000)),
    ("ints-500k-id", ["."], ints(500000)),
    ("ints-500k-id-compact", ["-c", "."], ints(500000)),
    ("ints-500k-empty", ["empty"], ints(500000)),
    ("strings-300k-id", ["."], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("strings-300k-id-compact", ["-c", "."], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("strings-300k-raw", ["-r", ".[]"], json.dumps(["x"*10+str(i%10) for i in range(300000)]).encode()),
    ("flat-objects-220k-id", ["."], json.dumps([{"a": i%100, "b": i%7} for i in range(220000)]).encode()),
    ("flat-objects-220k-sortkeys", ["-S", "-c", "."], json.dumps([{"b": i%7, "a": i%100} for i in range(220000)]).encode()),
    ("esc-strings-id", ["-c", "."], json.dumps(["a\né\"\\"+str(i%10) for i in range(200000)]).encode()),
    ("one-long-string-9M-id", ["-c", "."], json.dumps("x"*9000000).encode()),
    ("floats-450k-id", ["-c", "."], json.dumps([(i%1000)/7.0 for i in range(450000)]).encode()),
    ("nulls-700k-id", ["-c", "."], json.dumps([None]*700000).encode()),
    ("mapfield-20k", [".[] | .a"], json.dumps([{"a": i%100, "b": i%7} for i in range(20000)]).encode()),
    ("mapfield-20k-unbuf", ["--unbuffered", ".[] | .a"], json.dumps([{"a": i%100, "b": i%7} for i in range(20000)]).encode()),
    ("deep-120k-id", ["."], json.dumps([{"n": {"n": {"n": [i%9, {"s": "y"*(i%20)}]}}} for i in range(120000)]).encode()),
    ("giant-number-id", ["."], ("[" + "1"*200000 + "]").encode()),
    ("giant-number-exp", ["."], ("[" + "9"*5000 + "e-4999]").encode()),
    ("numbers-id", ["."], b"[0,-0,1e10,1.5e-7,123456789012345678,0.1,-2.5E+3,0.000001,1E-7,100e2]"),
    ("unicode-id", ["."], json.dumps(["héllo", "𝄞", "a/b", "tab\there", "\u0001\u001f"], ensure_ascii=False).encode()),
    ("dup-keys-id", ["."], b'[{"a":1,"b":2,"a":3},{"x":[1,2,{"y":null}],"x":true}]'),
    ("raw0-strings", ["--raw-output0", ".[]"], json.dumps(["ab", "cd", "ef"]).encode()),
]
ERR_CELLS = [
    ("err-trailing-comma", ["length"], b"[1,2,]"),
    ("err-bad-escape", ["length"], b'["a\\q"]'),
    ("err-control-in-string", ["length"], b'["a\x01b"]'),
    ("err-empty-input", ["length"], b""),
    ("err-value-string", ["error"], b'"boom"'),
    ("err-value-object", ["error"], b'{"code":7,"msg":"x"}'),
    ("err-value-number", ["error(42)"], b"null"),
    ("err-after-output", [".[] | if . > 2 then error else . end"], b"[1,2,3,4]"),
    ("err-raw0-nul", ["--raw-output0", ".[]"], json.dumps(["ok", "a" + chr(0) + "b", "later"]).encode()),
]
CLI_CELLS = [
    ("help", ["--help"], b""),
    ("version", ["--version"], b""),
]

def run(b, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([b]+args, input=data, capture_output=True)
    return time.perf_counter()-t0, p.returncode, p.stdout, p.stderr

def main():
    bins = [("bjq", BJQ), ("llvm", LLVM), ("inline", INL), ("buf", BUF)]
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
        print("%-28s equal=%s bjq=%.4f llvm=%.4f inline=%.4f buf=%.4f  inline/buf=%.2fx buf/llvm=%.2fx" % (
            name, ok, mins["bjq"], mins["llvm"], mins["inline"], mins["buf"],
            mins["inline"]/mins["buf"], mins["buf"]/mins["llvm"]))
    print("valid mismatch cells:", nbad)
    print("\n== error cells: inline vs buf byte-equal (rc+stdout+stderr normalized) ==")
    ebad = 0
    for name, args, data in ERR_CELLS:
        _, rci, outi, erri = run(INL, args, data)
        _, rcb, outb, errb = run(BUF, args, data)
        ni = erri.replace(b"sajq-asm-inline", b"SAJQ"); nb = errb.replace(b"sajq-asm-buf", b"SAJQ")
        same = (rci == rcb and outi == outb and ni == nb)
        _, rcg, outg, _ = run(BJQ, args, data)
        if not same: ebad += 1
        print("%-24s inline==buf=%s rc inline=%d buf=%d bjq=%d stdout_len=%d stderr_len=%d" % (name, same, rci, rcb, rcg, len(outb), len(errb)))
        if not same:
            print("   inline out=%r err=%r" % (outi[:200], erri[:200]))
            print("   buf    out=%r err=%r" % (outb[:200], errb[:200]))
    print("error mismatch cells:", ebad)
    print("\n== cli cells: inline vs buf byte-equal ==")
    cbad = 0
    for name, args, data in CLI_CELLS:
        _, rci, outi, erri = run(INL, args, data)
        _, rcb, outb, errb = run(BUF, args, data)
        same = (rci == rcb and outi == outb and erri == errb)
        if not same: cbad += 1
        print("%-24s inline==buf=%s rc=%d stdout_len=%d" % (name, same, rcb, len(outb)))
    print("cli mismatch cells:", cbad)

if __name__ == "__main__":
    main()

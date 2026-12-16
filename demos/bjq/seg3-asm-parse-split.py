#!/usr/bin/env python3
"""sajq seg3 prep: split asm parse cost by JSON value type (byte-matched corpora).

Filter is length (parse + count, negligible print) except one identity cell.
Correctness: rc+stdout sha256+len equal across bjq/llvm/asm before timing.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
SAJQ_ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
REPS = 7

def mk(elem_fn, n):
    return json.dumps([elem_fn(i) for i in range(n)]).encode()

CORPORA = [
    ("ints", mk(lambda i: 123456 + (i % 1000), 500000)),
    ("floats", mk(lambda i: (i % 1000) / 7.0, 450000)),
    ("strings", mk(lambda i: "x" * 10 + str(i % 10), 300000)),
    ("bools-null", mk(lambda i: [True, False, None][i % 3], 700000)),
    ("flat-objects", mk(lambda i: {"a": i % 100, "b": i % 7}, 220000)),
    ("nested-arrays", mk(lambda i: [i % 5, i % 3, i % 11], 350000)),
    ("deep-nest", mk(lambda i: {"n": {"n": {"n": [i % 9, {"s": "y" * (i % 20)}]}}}, 120000)),
]

CELLS = [(name + "-len", ["length"], data) for name, data in CORPORA]
CELLS.append(("ints-id", ["."], CORPORA[0][1]))
CELLS.append(("strings-id", ["."], CORPORA[2][1]))

def run(binpath, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, input=data, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12], len(p.stdout)

def main():
    bins = [("bjq", BJQ), ("llvm", SAJQ), ("asm", SAJQ_ASM)]
    for name, data in CORPORA:
        print("corpus %-14s bytes=%d" % (name, len(data)))
    results = {}
    for name, args, data in CELLS:
        ref = None
        ok = True
        for bn, bp in bins:
            _, rc, h, ln = run(bp, args, data)
            if rc != 0:
                ok = False
                print("  WARN %s rc=%d on %s" % (name, rc, bn))
            if ref is None:
                ref = (rc, h, ln)
            elif (rc, h, ln) != ref:
                ok = False
                print("  MISMATCH %s on %s ref=%s got=%s" % (name, bn, ref, (rc, h, ln)))
        times = {bn: [] for bn, _ in bins}
        order = list(range(len(bins)))
        for r in range(REPS):
            rot = order[r % len(bins):] + order[:r % len(bins)]
            for idx in rot:
                bn, bp = bins[idx]
                dt, rc, h, ln = run(bp, args, data)
                times[bn].append(dt)
        mins = {bn: min(v) for bn, v in times.items()}
        results[name] = (ok, mins)
        mb = len(data) / 1048576.0
        print("%-18s equal=%s bjq=%.4f llvm=%.4f asm=%.4f  asm/llvm=%.2fx asm_us_per_byte=%.3f llvm_us_per_byte=%.3f" % (
            name, ok, mins["bjq"], mins["llvm"], mins["asm"],
            mins["asm"] / mins["llvm"],
            mins["asm"] * 1e6 / len(data), mins["llvm"] * 1e6 / len(data)))
    bad = [n for n, (ok, _) in results.items() if not ok]
    print("cells=%d mismatch=%d %s" % (len(results), len(bad), bad))

if __name__ == "__main__":
    main()

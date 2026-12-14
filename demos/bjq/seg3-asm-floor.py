#!/usr/bin/env python3
"""sajq seg3 prep: decompose the asm-backend fixed-cost floor (~1.6-2.6s/cell).

Cells isolate: process startup, filter-compile cost, JSON parse slope,
print cost. Correctness: stdout sha256+len+rc equal across bjq/llvm/asm
before timing counts. Timing: min of REPS, interleaved rotation.
"""
import hashlib, json, subprocess, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
SAJQ_ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
REPS = 7

def corpus(n):
    rows = []
    for i in range(n):
        rows.append({
            "id": i, "name": "user-%d" % (i % 500), "score": (i * 37) % 1000,
            "tags": ["t%d" % (i % 7), "t%d" % (i % 13)],
            "nested": {"a": i % 97, "b": [i % 5, i % 3, i % 11], "s": "x" * (i % 40)},
            "active": i % 3 != 0, "price": (i % 1000) / 7.0,
        })
    return json.dumps(rows).encode()

TINY = b"1"
C200 = corpus(200)
C2000 = corpus(2000)
C20000 = corpus(20000)

CELLS = [
    ("startup-tiny-dot", ["."], TINY),
    ("compile-heavy-tiny", ["def f(x): x + 1; def g(x): f(x) * 2; [range(0; 50)] | map(g(.)) | add"], TINY),
    ("parse-200-id", ["."], C200),
    ("parse-2000-id", ["."], C2000),
    ("parse-20000-id", ["."], C20000),
    ("parse-20000-empty", ["empty"], C20000),
    ("parse-20000-length", ["length"], C20000),
    ("parse-20000-mapfield", ["[.[] | .score]"], C20000),
]

def run(binpath, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, input=data, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12], len(p.stdout)

def main():
    bins = [("bjq", BJQ), ("llvm", SAJQ), ("asm", SAJQ_ASM)]
    print("sizes tiny=%d c200=%d c2000=%d c20000=%d reps=%d" % (len(TINY), len(C200), len(C2000), len(C20000), REPS))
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
        meds = {bn: sorted(v)[len(v) // 2] for bn, v in times.items()}
        results[name] = (ok, mins)
        print("%-22s equal=%s bjq=%.4f llvm=%.4f asm=%.4f  asm_med=%.4f asm-bjq=%.4f asm-llvm=%.4f" % (
            name, ok, mins["bjq"], mins["llvm"], mins["asm"], meds["asm"],
            mins["asm"] - mins["bjq"], mins["asm"] - mins["llvm"]))
    # startup-only probes (no correctness claim): --help exit path
    for bn, bp in bins:
        ts = []
        rc = None
        for _ in range(REPS):
            t0 = time.perf_counter()
            p = subprocess.run([bp, "--help"], input=b"", capture_output=True)
            ts.append(time.perf_counter() - t0)
            rc = p.returncode
        print("help-probe %-5s rc=%s min=%.4f med=%.4f" % (bn, rc, min(ts), sorted(ts)[len(ts) // 2]))
    bad = [n for n, (ok, _) in results.items() if not ok]
    print("cells=%d mismatch=%d %s" % (len(results), len(bad), bad))

if __name__ == "__main__":
    main()

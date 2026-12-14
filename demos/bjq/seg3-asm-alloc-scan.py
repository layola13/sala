#!/usr/bin/env python3
"""sajq seg3 prep-3: split asm parse cost into allocation vs scan vs per-value construct.

Cells vary (values V, bytes B) independently so time can be fit as a*B + b*V:
 - scaling series (50k..500k ints in ONE array) exposes quadratic append/copy
 - chunked arrays (same V, short containers) isolate container-append cost
 - nulls / empty arrays: many values, minimal scan per value
 - one long string / whitespace padding / long-digit numbers: many bytes, few values
Correctness: rc+stdout sha256+len equal across bjq/llvm/asm before any timing counts.
Also: LD_PRELOAD malloc counter (counts + bytes) and perf cpu-clock flat profile.
"""
import hashlib, json, os, re, subprocess, sys, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
SAJQ_ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
SHIM = "/tmp/mcount.so"
REPS = 5

def ints(n):
    return json.dumps([123456 + (i % 1000) for i in range(n)]).encode()

# name, data, values (incl. outer container), note
CELLS = []
for n in (50000, 100000, 200000, 500000):
    CELLS.append(("ints-%dk" % (n // 1000), ints(n), n + 1))
chunked = json.dumps([[123456 + (i % 1000) for i in range(100)] for _ in range(5000)]).encode()
CELLS.append(("ints-chunked-5kx100", chunked, 500000 + 5000 + 1))
CELLS.append(("nulls-700k", json.dumps([None] * 700000).encode(), 700001))
CELLS.append(("bools-700k", json.dumps([True, False] * 350000).encode(), 700001))
CELLS.append(("empty-arrays-500k", ("[" + ",".join(["[]"] * 500000) + "]").encode(), 500001))
CELLS.append(("strings-300k", json.dumps(["x" * 10 + str(i % 10) for i in range(300000)]).encode(), 300001))
CELLS.append(("one-long-string-4M", json.dumps("x" * 4000000).encode(), 1))
CELLS.append(("ws-padded-ints-100k", ("[ " + (" , ".join(str(123456 + (i % 1000)) for i in range(100000))) + " ]").encode(), 100001))
# long-digit numbers: 40000 numbers x 100 digits (jq parses as double; length only counts)
CELLS.append(("longdigits-40k", ("[" + ",".join(["1" + "7" * 99] * 40000) + "]").encode(), 40001))
CELLS.append(("flat-objects-220k", json.dumps([{"a": i % 100, "b": i % 7} for i in range(220000)]).encode(), 220000 * 3 + 1))

def run(binpath, data, env=None):
    t0 = time.perf_counter()
    p = subprocess.run([binpath, "length"], input=data, capture_output=True, env=env)
    return time.perf_counter() - t0, p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12], len(p.stdout), p.stderr.decode(errors="replace")

def main():
    bins = [("bjq", BJQ), ("llvm", SAJQ), ("asm", SAJQ_ASM)]
    print("== cells: correctness (bjq GT) then min-of-%d timing ==" % REPS)
    rows = []
    for name, data, vals in CELLS:
        ref = None; ok = True
        for bn, bp in bins:
            _, rc, h, ln, _ = run(bp, data)
            if ref is None: ref = (rc, h, ln)
            elif (rc, h, ln) != ref:
                ok = False; print("  MISMATCH %s on %s ref=%s got=%s" % (name, bn, ref, (rc, h, ln)))
        mins = {}
        for bn, bp in bins:
            ts = []
            for _ in range(REPS):
                dt, rc, h, ln, _ = run(bp, data)
                ts.append(dt)
            mins[bn] = min(ts)
        rows.append((name, len(data), vals, ok, mins))
        print("%-22s bytes=%8d vals=%8d equal=%s bjq=%.4f llvm=%.4f asm=%.4f asm/llvm=%.2f asm_us/val=%.3f asm_us/byte=%.3f" % (
            name, len(data), vals, ok, mins["bjq"], mins["llvm"], mins["asm"],
            mins["asm"] / mins["llvm"], mins["asm"] * 1e6 / vals, mins["asm"] * 1e6 / len(data)))
    print("mismatch cells:", [r[0] for r in rows if not r[3]])

    print("\n== scaling exponent (ints single array, asm) ==")
    sc = [(r[2] - 1, r[4]["asm"], r[4]["llvm"]) for r in rows if re.match(r"ints-\d+k$", r[0])]
    for (n1, a1, l1), (n2, a2, l2) in zip(sc, sc[1:]):
        import math
        print("  %d->%d asm x%.2f (exp %.2f) llvm x%.2f (exp %.2f)" % (
            n1, n2, a2 / a1, math.log(a2 / a1) / math.log(n2 / n1), l2 / l1, math.log(l2 / l1) / math.log(n2 / n1)))

    print("\n== linear fit time = a*bytes + b*values + c (asm, equal cells only) ==")
    pts = [(r[1], r[2], r[4]["asm"]) for r in rows if r[3]]
    # normal equations 3x3 solve by hand
    import itertools
    def fit(pts):
        n = len(pts)
        S = [[0.0] * 3 for _ in range(3)]; y = [0.0] * 3
        for B, V, t in pts:
            x = [B, V, 1.0]
            for i in range(3):
                y[i] += x[i] * t
                for j in range(3): S[i][j] += x[i] * x[j]
        # gaussian elimination
        M = [S[i] + [y[i]] for i in range(3)]
        for c in range(3):
            piv = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[piv] = M[piv], M[c]
            for r in range(3):
                if r != c:
                    f = M[r][c] / M[c][c]
                    for k in range(c, 4): M[r][k] -= f * M[c][k]
        return [M[i][3] / M[i][i] for i in range(3)]
    a, b, c = fit(pts)
    print("  asm: a=%.4f us/byte  b=%.4f us/value  c=%.4fs" % (a * 1e6, b * 1e6, c))
    for name, B, V, ok, mins in rows:
        if ok:
            pred = a * B + b * V + c
            print("    %-22s actual=%.4f pred=%.4f resid=%+.1f%%" % (name, mins["asm"], pred, 100 * (mins["asm"] - pred) / mins["asm"]))
    pts_l = [(r[1], r[2], r[4]["llvm"]) for r in rows if r[3]]
    a2, b2, c2 = fit(pts_l)
    print("  llvm: a=%.4f us/byte  b=%.4f us/value  c=%.4fs" % (a2 * 1e6, b2 * 1e6, c2))

    print("\n== malloc counter (LD_PRELOAD) ==")
    if os.path.exists(SHIM):
        env = dict(os.environ); env["LD_PRELOAD"] = SHIM
        for name, data, vals in CELLS:
            if name not in ("ints-500k", "nulls-700k", "empty-arrays-500k", "strings-300k", "flat-objects-220k", "one-long-string-4M"):
                continue
            for bn, bp in (("llvm", SAJQ), ("asm", SAJQ_ASM)):
                _, rc, h, ln, err = run(bp, data, env=env)
                m = re.search(r"MCOUNT malloc=(\d+) calloc=(\d+) realloc=(\d+) free=(\d+) bytes=(\d+)", err)
                if m:
                    mc, cc, rcnt, fr, by = map(int, m.groups())
                    print("  %-20s %-5s malloc=%d calloc=%d realloc=%d free=%d bytes=%d allocs/value=%.3f" % (
                        name, bn, mc, cc, rcnt, fr, by, (mc + cc + rcnt) / vals))
                else:
                    print("  %-20s %-5s NO MCOUNT rc=%d err=%s" % (name, bn, rc, err[:200]))
    else:
        print("  shim missing")

    print("\n== strace -c (ints-500k) ==")
    data = dict((n, d) for n, d, v in CELLS)["ints-500k"]
    open("/tmp/allocscan-ints.json", "wb").write(data)
    for bn, bp in (("llvm", SAJQ), ("asm", SAJQ_ASM)):
        p = subprocess.run(["strace", "-c", "-o", "/tmp/strace-%s.txt" % bn, bp, "length"],
                           stdin=open("/tmp/allocscan-ints.json", "rb"), capture_output=True)
        txt = open("/tmp/strace-%s.txt" % bn).read()
        keep = [l for l in txt.splitlines() if any(k in l for k in ("brk", "mmap", "munmap", "mprotect", "total"))]
        print("  %s:\n    %s" % (bn, "\n    ".join(keep)))

    print("\n== perf cpu-clock flat profile (ints-500k, asm then llvm) ==")
    for bn, bp in (("asm", SAJQ_ASM), ("llvm", SAJQ)):
        perfdata = "/tmp/perf-%s.data" % bn
        p = subprocess.run(["perf", "record", "-e", "cpu-clock", "-o", perfdata, "--", bp, "length"],
                           stdin=open("/tmp/allocscan-ints.json", "rb"), capture_output=True)
        if p.returncode != 0:
            print("  %s perf record FAILED rc=%d: %s" % (bn, p.returncode, p.stderr.decode(errors="replace")[:300])); continue
        r = subprocess.run(["perf", "report", "-i", perfdata, "--stdio", "--sort", "symbol", "--percent-limit", "0.5"],
                           capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if l.strip() and not l.startswith("#")]
        print("  %s top symbols:" % bn)
        for l in lines[:22]:
            print("    " + l.rstrip())

if __name__ == "__main__":
    main()

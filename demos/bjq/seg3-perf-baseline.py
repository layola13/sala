#!/usr/bin/env python3
"""sajq perf-segment prep: same-window baseline census vs bjq GT.
Outputs verified equal (sha256 of stdout) before timing counts.
Timing: min of REPS wall-clock runs, same window, interleaved order rotated.
"""
import hashlib, json, os, subprocess, sys, time

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
SAJQ_ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
REPS = 5

def corpus():
    rows = []
    for i in range(20000):
        rows.append({
            "id": i, "name": "user-%d" % (i % 500), "score": (i * 37) % 1000,
            "tags": ["t%d" % (i % 7), "t%d" % (i % 13)],
            "nested": {"a": i % 97, "b": [i % 5, i % 3, i % 11], "s": "x" * (i % 40)},
            "active": i % 3 != 0, "price": (i % 1000) / 7.0,
        })
    return json.dumps(rows).encode()

DATA = corpus()

CELLS = [
    ("identity", ["."]),
    ("map-field", ["[.[] | .score]"]),
    ("select-count", ["[.[] | select(.active and .score > 500)] | length"]),
    ("sort-by", ["sort_by(.score) | .[0:5]"]),
    ("group-by", ["group_by(.name) | map({k: .[0].name, n: length}) | .[0:3]"]),
    ("reduce-sum", ["reduce .[] as $r (0; . + $r.score)"]),
    ("interp", [".[] | \"\\(.id):\\(.name):\\(.score)\""]),
    ("recurse-count", ["[..] | length"]),
    ("keys-vals", ["[.[] | {id, s: .nested.s, t: (.tags | join(\",\"))}] | length"]),
    ("arith", ["[.[] | (.price * 2 + .score / 3) | floor] | add"]),
    ("unique", ["[.[] | .name] | unique | length"]),
    ("minmax", ["{mn: (min_by(.score) | .id), mx: (max_by(.score) | .id)}"]),
]

def run(binpath, args, data):
    t0 = time.perf_counter()
    p = subprocess.run([binpath] + args, input=data, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12], len(p.stdout)

def main():
    bins = [("bjq", BJQ), ("sajq-llvm", SAJQ), ("sajq-asm", SAJQ_ASM)]
    print("corpus bytes=%d reps=%d" % (len(DATA), REPS))
    results = {}
    for name, args in CELLS:
        # correctness first
        ref = None
        ok = True
        for bn, bp in bins:
            _, rc, h, ln = run(bp, args, DATA)
            if rc != 0:
                ok = False
                print("  WARN %s rc=%d on %s (error cell, perf invalid)" % (name, rc, bn))
            if ref is None:
                ref = (rc, h, ln)
            elif (rc, h, ln) != ref:
                ok = False
        times = {bn: [] for bn, _ in bins}
        order = list(range(len(bins)))
        for r in range(REPS):
            rot = order[r % len(bins):] + order[:r % len(bins)]
            for idx in rot:
                bn, bp = bins[idx]
                dt, rc, h, ln = run(bp, args, DATA)
                times[bn].append(dt)
        mins = {bn: min(v) for bn, v in times.items()}
        results[name] = (ok, mins)
        print("%-14s out_equal=%s bjq=%.3fs llvm=%.3fs (%.2fx) asm=%.3fs (%.2fx)" % (
            name, ok, mins["bjq"], mins["sajq-llvm"], mins["sajq-llvm"]/mins["bjq"],
            mins["sajq-asm"], mins["sajq-asm"]/mins["bjq"]))
    bad = [n for n,(ok,_) in results.items() if not ok]
    print("cells=%d out_mismatch=%d %s" % (len(results), len(bad), bad))
    llvm_wins = sum(1 for _,m in results.values() if m["sajq-llvm"] < m["bjq"])
    asm_wins = sum(1 for _,m in results.values() if m["sajq-asm"] < m["bjq"])
    print("llvm_faster_cells=%d/%d asm_faster_cells=%d/%d" % (llvm_wins, len(results), asm_wins, len(results)))

if __name__ == "__main__":
    main()

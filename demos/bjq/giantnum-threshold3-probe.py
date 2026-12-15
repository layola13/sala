#!/usr/bin/env python3
"""Final pin cells: nested-scratch mark effect on 2097152 cap, exponent-form
giants near decNumber adj clamp, negative truncation, computed use of
cap-truncated literal. Differential vs bjq GT, both sajq backends.
"""
import subprocess, json, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-llvm"
ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-asm"

def G(n): return ("1" + "7" * (n - 1)).encode()

def run(b, f, i):
    p = subprocess.run([b, f], input=i, capture_output=True, timeout=120)
    return p.returncode, p.stdout

def cell(name, filt, inp):
    rcb, ob = run(BJQ, filt, inp)
    rcl, ol = run(LLVM, filt, inp)
    rca, oa = run(ASM, filt, inp)
    match = (rcb == rcl == rca and ob == ol == oa)
    fd = -1
    if ob != ol:
        n = min(len(ob), len(ol))
        fd = next((i for i in range(n) if ob[i] != ol[i]), n)
    print(f"{name:30s} {'MATCH' if match else 'DIFF'} rc={rcb}/{rcl}/{rca} "
          f"len={len(ob)}/{len(ol)}/{len(oa)} fd={fd} "
          f"bjq={ob[:36]!r} sajq={ol[:36]!r}", flush=True)
    return {"cell": name, "match": match, "fd": fd,
            "bjq_head": ob[:64].decode("utf-8", "replace"),
            "sajq_head": ol[:64].decode("utf-8", "replace"),
            "rc": [rcb, rcl, rca], "len": [len(ob), len(ol), len(oa)]}

rows = []
rows.append(cell("nested-arr-giant2097153", ".", b"[[" + G(2097153) + b"]]"))
rows.append(cell("nested-obj-giant2097153", ".", b'{"a":' + G(2097153) + b"}"))
rows.append(cell("two-giants", ".", b"[" + G(2097152) + b"," + G(2097152) + b"]"))
rows.append(cell("exp-1e2097153-id", ".", b"1e2097153"))
rows.append(cell("exp-1e999999999-id", ".", b"1e999999999"))
rows.append(cell("exp-1e1000000000-id", ".", b"1e1000000000"))
rows.append(cell("exp-0e2097153-id", ".", b"0e2097153"))
rows.append(cell("neg-trunc2097153", ".", b"-" + G(2097153)))
rows.append(cell("trunc-plus1", ".+1", G(2097153)))
rows.append(cell("trunc-tostrlen", "tostring|length", G(2097153)))
rows.append(cell("frac-shift2", ".", b"0." + b"3" * 2097153))
rows.append(cell("intfrac-cap", ".", G(1048576) + b"." + b"7" * 1048577))

out = sys.argv[1] if len(sys.argv) > 1 else "giantnum-threshold3-results.jsonl"
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
nm = sum(1 for r in rows if r["match"])
print(f"SUMMARY cells={len(rows)} match={nm} diff={len(rows)-nm}")

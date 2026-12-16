#!/usr/bin/env python3
"""Threshold pin for sajq giant-number mistranslations found by giantnum-pin-probe.
Ladder A: long integer literal -> computed (.+1 / .+0) f64 conversion divergence.
Ladder B: long fraction literal -> identity print divergence.
Differential vs bjq GT, both sajq backends.
"""
import subprocess, hashlib, json, sys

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
    print(f"{name:28s} {'MATCH' if match else 'DIFF'} rc={rcb}/{rcl}/{rca} "
          f"len={len(ob)}/{len(ol)}/{len(oa)} fd={fd} "
          f"bjq={ob[:32]!r} sajq={ol[:32]!r}", flush=True)
    return {"cell": name, "match": match, "fd": fd,
            "bjq_head": ob[:48].decode("utf-8", "replace"),
            "sajq_head": ol[:48].decode("utf-8", "replace"),
            "rc": [rcb, rcl, rca], "len": [len(ob), len(ol), len(oa)]}

rows = []
for n in (50, 100, 200, 300, 308, 309, 310, 320, 400, 500, 1000, 10000, 100000, 1000000):
    rows.append(cell(f"plus1-{n}d", ".+1", G(n)))
for n in (309, 400, 1000, 100000):
    rows.append(cell(f"plus0-{n}d", ".+0", G(n)))
    rows.append(cell(f"negplus1-{n}d", ".+1", b"-" + G(n)))
for n in (100, 1000, 10000, 100000, 1000000, 2097150, 2097151, 2097152):
    rows.append(cell(f"frac{n}-id", ".", b"0." + b"3" * n))
for n in (1000000, 2097151, 2097152):
    rows.append(cell(f"frac{n}-tostr", "tostring", b"0." + b"3" * n))
for n in (2097152, 2097153, 2097154, 4194304):
    rows.append(cell(f"trunc{n}-id", ".", G(n)))
    rows.append(cell(f"trunc{n}-tostr", "tostring", G(n)))

out = sys.argv[1] if len(sys.argv) > 1 else "giantnum-threshold-results.jsonl"
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
nm = sum(1 for r in rows if r["match"])
print(f"SUMMARY cells={len(rows)} match={nm} diff={len(rows)-nm}")

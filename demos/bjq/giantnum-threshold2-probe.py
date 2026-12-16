#!/usr/bin/env python3
"""Pin exact scratch-truncation threshold for sajq long-literal f64 conversion,
fraction-literal f64 conversion, computed compare/sort impact, and truncation shape.
Differential vs bjq GT, both sajq backends.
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
            "bjq_tail": ob[-24:].decode("utf-8", "replace"),
            "sajq_tail": ol[-24:].decode("utf-8", "replace"),
            "rc": [rcb, rcl, rca], "len": [len(ob), len(ol), len(oa)]}

rows = []
for n in (150, 157, 158, 159, 160, 161, 162, 170):
    rows.append(cell(f"plus1-{n}d", ".+1", G(n)))
rows.append(cell("frac200-plus0", ".+0", b"0." + b"3" * 200))
rows.append(cell("frac400-plus0", ".+0", b"0." + b"3" * 400))
rows.append(cell("smallfrac200-plus0", ".+0", b"0." + b"0" * 199 + b"1"))
rows.append(cell("mixed200-plus1", ".+1", G(100) + b"." + b"7" * 100))
rows.append(cell("cmp200v201", ".[0]<.[1]", b"[" + G(200) + b"," + G(201) + b"]"))
rows.append(cell("sort200v201", "sort|map(tostring|length)", b"[" + G(201) + b"," + G(200) + b"]"))
rows.append(cell("eq200-self", ".==(.+0)", G(200)))
rows.append(cell("trunc-shape-int", ".", G(2097152) + b"12345"))
rows.append(cell("trunc-shape-frac", ".", b"0.1" + b"0" * 2097150 + b"5"))
rows.append(cell("trunc-shape-frac2", ".", b"0." + b"3" * 2097151 + b"9"))

out = sys.argv[1] if len(sys.argv) > 1 else "giantnum-threshold2-results.jsonl"
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
nm = sum(1 for r in rows if r["match"])
print(f"SUMMARY cells={len(rows)} match={nm} diff={len(rows)-nm}")

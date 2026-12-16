#!/usr/bin/env python3
"""sajq giant-number truncation + NUL passthrough pin probe (muse 54353 residual).
Differential vs bjq ground truth on current date-segment binaries.
Compares rc, stdout bytes (sha256+len+first-diff), stderr (prog-name normalized).
"""
import subprocess, hashlib, json, sys, os

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-llvm"
ASM = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-asm"
BINS = [("bjq", BJQ), ("llvm", LLVM), ("asm", ASM)]

def G(n):
    # n-digit integer, first digit 1, rest 7 (no leading-zero parse issue)
    return ("1" + "7" * (n - 1)).encode()

def run(binpath, filt, inp, timeout=120):
    try:
        p = subprocess.run([binpath, filt], input=inp, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -999, b"", b"TIMEOUT"

def norm_err(e, binpath):
    e = e.replace(binpath.encode(), b"BIN")
    e = e.replace(os.path.basename(binpath).encode(), b"BIN")
    return e

def first_diff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    if len(a) != len(b):
        return n
    return -1

def cell(name, filt, inp):
    res = {}
    for label, bp in BINS:
        rc, out, err = run(bp, filt, inp)
        res[label] = {
            "rc": rc,
            "out_len": len(out),
            "out_sha": hashlib.sha256(out).hexdigest()[:12],
            "err": norm_err(err, bp).decode("utf-8", "backslashreplace")[:200],
            "_out": out,
        }
    gt = res["bjq"]
    verdicts = {}
    for label in ("llvm", "asm"):
        r = res[label]
        fd = first_diff(r["_out"], gt["_out"])
        match = (r["rc"] == gt["rc"] and fd == -1 and r["err"] == gt["err"])
        verdicts[label] = {"match": match, "first_diff": fd,
                           "rc_eq": r["rc"] == gt["rc"], "err_eq": r["err"] == gt["err"]}
    par = (res["llvm"]["rc"] == res["asm"]["rc"] and
           res["llvm"]["_out"] == res["asm"]["_out"] and
           res["llvm"]["err"] == res["asm"]["err"])
    for label in res:
        del res[label]["_out"]
    return {"cell": name, "filter": filt, "in_len": len(inp),
            "res": res, "verdicts": verdicts, "llvm_eq_asm": par}

cells = []
# giant integer digit-count ladder around the known 2^21 cap
for n in (1000, 100000, 1000000, 2097150, 2097151, 2097152, 2097153, 3000000):
    cells.append((f"giant{n}-id", ".", G(n)))
for n in (2097151, 2097152, 2097153):
    cells.append((f"giant{n}-tostr", "tostring", G(n)))
    cells.append((f"giant{n}-tostrlen", "tostring|length", G(n)))
    cells.append((f"giant{n}-plus1", ".+1", G(n)))
    cells.append((f"giant{n}-roundtrip", "tostring|fromjson", G(n)))
cells.append(("giant2097152-neg", ".", b"-" + G(2097152)))
cells.append(("giant2097152-mul2", ".*2", G(2097152)))
cells.append(("giant2097152-cmp", ".<.", G(2097152)))
cells.append(("exp2097152-id", ".", b"1e2097152"))
cells.append(("exp2097152-tostr", "tostring", b"1e2097152"))
cells.append(("frac2097152-id", ".", b"0." + b"3" * 2097152))
cells.append(("frac2097152-tostr", "tostring", b"0." + b"3" * 2097152))
cells.append(("leadzero-007", ".", b"007"))
cells.append(("giant-in-obj", ".a", b'{"a":' + G(2097152) + b"}"))
cells.append(("giant-in-arr-len", "length", b"[" + G(2097152) + b"]"))
# NUL passthrough cells
cells.append(("nul-str-id", ".", b'"a\\u0000b"'))
cells.append(("nul-str-tostr", "tostring", b'"a\\u0000b"'))
cells.append(("nul-implode", "[0,97,0,98]|implode", b"null"))
cells.append(("nul-implode-explode", "[0,97,0,98]|implode|explode", b"null"))
cells.append(("nul-key", "keys", b'{"a\\u0000b":1}'))
cells.append(("nul-tonumber-err", "tonumber", b'"\\u0000"'))
cells.append(("nul-fromdate-err", "fromdate", b'"\\u0000"'))
cells.append(("nul-contains", 'contains("\\u0000")', b'"a\\u0000b"'))
cells.append(("nul-split", 'split("\\u0000")', b'"a\\u0000b"'))

out_path = sys.argv[1] if len(sys.argv) > 1 else "giantnum-pin-results.jsonl"
rows = []
with open(out_path, "w") as f:
    for name, filt, inp in cells:
        r = cell(name, filt, inp)
        rows.append(r)
        f.write(json.dumps(r) + "\n")
        f.flush()
        lv, av = r["verdicts"]["llvm"], r["verdicts"]["asm"]
        print(f"{name:26s} llvm={'MATCH' if lv['match'] else 'DIFF'} asm={'MATCH' if av['match'] else 'DIFF'} "
              f"par={'Y' if r['llvm_eq_asm'] else 'N'} rc={r['res']['bjq']['rc']}/{r['res']['llvm']['rc']}/{r['res']['asm']['rc']} "
              f"outlen={r['res']['bjq']['out_len']}/{r['res']['llvm']['out_len']}/{r['res']['asm']['out_len']} "
              f"fd={lv['first_diff']}/{av['first_diff']}", flush=True)

nmatch = sum(1 for r in rows if r["verdicts"]["llvm"]["match"] and r["verdicts"]["asm"]["match"])
print(f"SUMMARY cells={len(rows)} both-match={nmatch} diff={len(rows)-nmatch}")
for r in rows:
    if not (r["verdicts"]["llvm"]["match"] and r["verdicts"]["asm"]["match"]):
        print("DIFF", r["cell"], json.dumps(r["res"])[:400])

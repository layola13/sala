#!/usr/bin/env python3
# Defect2 (ser_number 2097152 cap) path-surface widening probe, 54353.
# GT = bjq live run. Compares rc, stdout (sha256+len+firstdiff), stderr (progname-normalized).
import subprocess, hashlib, json, sys

GT = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = {"llvm": "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq",
        "asm": "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"}
CAP = 2097152

def digits(n, tail="12345"):
    pat = "1234567890" * (n // 10 + 1)
    s = pat[:n - len(tail)] + tail
    assert len(s) == n
    return s

GI = digits(CAP + 1)          # 2097153-digit integer
GF = "0." + digits(CAP + 1)   # frac digits = CAP+1
GI_AT = digits(CAP)           # exactly at cap

# (name, args, filter, input)
CELLS = [
    ("interp-giant-int", [], r'"\(.)"', GI),
    ("interp-prefix-suffix", [], r'"x\(.)y"', GI),
    ("interp-giant-frac", [], r'"\(.)"', GF),
    ("tojson-giant", [], "tojson", GI),
    ("atjson-giant", [], "@json", GI),
    ("raw-tostring", ["-r"], "tostring", GI),
    ("raw-identity", ["-r"], ".", GI),
    ("compact-two-giants", ["-c"], "[.,.]", GI),
    ("array-second-giant", ["-c"], "[0,.]", GI),
    ("object-value-giant", ["-c"], '{"a":.}', GI),
    ("neg-giant-int", [], ".", "-" + GI),
    ("neg-giant-frac", [], ".", "-" + GF),
    ("frac-tostring", [], "tostring", GF),
    ("obj-tostring", [], '{"a":.}|tostring', GI),
    ("concat-tostring", [], '"x"+tostring', GI),
    ("join-tostring", [], "[tostring]|join(\",\")", GI),
    ("exp-giant-identity", [], ".", "1e2097153"),
    ("atcap-interp", [], r'"\(.)"', GI_AT),
    ("error-giant", [], "error", GI),
    ("keys-giant-obj", ["-c"], "keys", '{"' + "k" * 10 + '":' + GI + "}"),
]

def run(binpath, args, filt, inp):
    p = subprocess.run([binpath] + args + [filt], input=inp.encode(),
                       capture_output=True, timeout=120)
    return p.returncode, p.stdout, p.stderr

def norm_err(b, binpath):
    s = b.decode("utf-8", "replace")
    for tok in (binpath, binpath.split("/")[-1], "sajq", "bjq", "jq"):
        s = s.replace(tok, "PROG")
    return s

def firstdiff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return n if len(a) != len(b) else -1

rows = []
for name, args, filt, inp in CELLS:
    grc, gout, gerr = run(GT, args, filt, inp)
    row = {"cell": name, "gt_rc": grc, "gt_len": len(gout),
           "gt_sha": hashlib.sha256(gout).hexdigest()[:16]}
    for bk, bp in BINS.items():
        rc, out, err = run(bp, args, filt, inp)
        match = (rc == grc and out == gout and norm_err(err, bp) == norm_err(gerr, GT))
        row[bk] = {"rc": rc, "len": len(out), "sha": hashlib.sha256(out).hexdigest()[:16],
                   "firstdiff": firstdiff(out, gout), "match": match,
                   "err_head": norm_err(err, bp)[:120]}
    row["par_equal"] = row["llvm"]["sha"] == row["asm"]["sha"] and row["llvm"]["rc"] == row["asm"]["rc"]
    rows.append(row)
    print(name, "gt_rc", grc, "gt_len", len(gout),
          "llvm", row["llvm"]["rc"], row["llvm"]["len"], "fd", row["llvm"]["firstdiff"], "M" if row["llvm"]["match"] else "DIFF",
          "asm", row["asm"]["rc"], row["asm"]["len"], "fd", row["asm"]["firstdiff"], "M" if row["asm"]["match"] else "DIFF",
          "par", row["par_equal"], flush=True)

outp = "/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sercap-widen-rehearse-20261215.json"
json.dump(rows, open(outp, "w"), indent=1)
nm = sum(1 for r in rows if r["llvm"]["match"] and r["asm"]["match"])
print("TOTAL", len(rows), "MATCH", nm, "DIFF", len(rows) - nm, "->", outp)

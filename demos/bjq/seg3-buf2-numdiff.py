#!/usr/bin/env python3
"""sajq seg3 prep-5: number-token differential for the span-based
print_number. Each token is fed as identity input (bare and in an
array, pretty and compact). buf2 must byte-match buf (prep-4) and
match bjq rc+stdout. Includes scratch-cap boundary cells: digit
counts around 2097152, and a sort-keys object whose giant value is
printed while scratch holds sort indices (mark > 0)."""
import hashlib, subprocess, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BUF = "/media/vdb/xiaohuoji-work/sajq-buf-proto-53354/sajq-asm-buf"
BUF2 = "/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2"

TOKS = [
    "0", "-0", "0.0", "-0.0", "0.00", "0e0", "0E5", "0e-5", "0e-6", "0e-7",
    "0.000", "0.000001", "0.0000001", "1", "-1", "10", "100e2", "1e10",
    "1E10", "1e+10", "1.5e-7", "123456789012345678", "9007199254740993",
    "0.1", "-2.5E+3", "1E-7", "5e-324", "1e400", "-1e400", "1e-400",
    "123.456e7", "123.456e-7", "0.000001234", "1000000e-6", "999999999999999999999",
    "1e999999999", "1e-999999999", "0e999999999", "0e-999999999",
    "123456789.123456789e10", "7.0", "7.00", "70.0", "700e-2", "0.5",
    "0.50", "5e-1", "50e-2", "500e-3", "3.141592653589793238462643383279",
    "1e21", "1e20", "123e18", "123e19", "0.00000000000000001",
    "9" * 100, "1" + "0" * 100, "0." + "0" * 50 + "1",
    "0." + "0" * 50 + "1e60", "1234567890" * 20,
    "1" * 2097152, "1" * 2097153, "1" * 2100000,
    "0." + "0" * 100 + "1" * 2100000,
    "9" * 5000 + "e-4999", "9" * 5000 + "e4999",
]

def run(b, args, data):
    p = subprocess.run([b] + args, input=data, capture_output=True)
    return p.returncode, p.stdout, p.stderr

def key(rc, out):
    return (rc, hashlib.sha256(out).hexdigest()[:12], len(out))

bad = 0
n = 0
for tok in TOKS:
    for args, data in [(["."], tok.encode()), (["-c", "."], ("[" + tok + "]").encode())]:
        n += 1
        brc, bout, _ = run(BJQ, args, data)
        frc, fout, ferr = run(BUF, args, data)
        src, sout, serr = run(BUF2, args, data)
        ok_bjq = key(brc, bout) == key(src, sout)
        ok_buf = (frc == src and fout == sout and
                  ferr.replace(b"sajq-asm-buf", b"S") == serr.replace(b"sajq-asm-buf2", b"S"))
        if not (ok_bjq and ok_buf):
            bad += 1
            print("DIFF tok=%s args=%s bjq=%s buf=%s buf2=%s buf_eq=%s" % (
                tok[:40], args, key(brc, bout), key(frc, fout), key(src, sout), ok_buf))

# mark > 0 cap cells: sort-keys printing holds sort indices in scratch.
giant = "1" * 2100000
for name, args, data in [
    ("sortkeys-giant", ["-S", "-c", "."], ('{"b":' + giant + ',"a":1}').encode()),
    ("sortkeys-giant-pretty", ["-S", "."], ('{"b":' + giant + ',"a":1}').encode()),
    ("nested-giant", ["."], ('[[[' + giant + ']]]') .encode()),
    ("two-giants", ["-c", "."], ('[' + giant + ',' + giant + ']').encode()),
]:
    n += 1
    frc, fout, ferr = run(BUF, args, data)
    src, sout, serr = run(BUF2, args, data)
    ok_buf = (frc == src and fout == sout and
              ferr.replace(b"sajq-asm-buf", b"S") == serr.replace(b"sajq-asm-buf2", b"S"))
    if not ok_buf:
        bad += 1
        print("DIFF cell=%s buf=%s buf2=%s" % (name, key(frc, fout), key(src, sout)))

print("numdiff cells=%d diffs=%d" % (n, bad))
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""sajq seg3 prep-7: serialize-path differential for buf3 ser_number.

Every cell runs through filters that force ser_number (tostring,
tojson, interpolation, @text, object/array nesting, fromjson round
trip). Gates:
  buf3-asm  vs buf2-asm : rc + stdout byte-exact (regression gate)
  buf3-asm  vs bjq      : rc + stdout byte-exact (ground truth)
  buf3-llvm vs buf3-asm : rc + stdout byte-exact (backend parity)
Includes scratch-cap boundary tokens (digit counts around 2097152)
through tostring, giant-exponent zero runs, decNumber clamp edges,
and a strs-cap probe (1e150000000: zero run past the 134217728-byte
strs capacity; buf3 must byte-match buf2's per-byte clamp behavior).
"""
import hashlib, subprocess, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BUF2 = "/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2"
BUF3 = "/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq-asm-buf3"
BUF3L = "/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq-llvm-buf3"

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
    "1e100000", "1e-100000", "123e-5000", "0e-5000", "5e-5000",
    "9" * 5000 + "e-4999", "9" * 5000 + "e4999",
    "1" * 2097152, "1" * 2097153, "1" * 2100000,
    "0." + "0" * 100 + "1" * 2100000,
]

FILTERS = ["tostring", "tojson", '"\\(.)"', "@text", "[tostring]",
           "{v:tostring}", "tostring|fromjson|tostring"]

STRUCTS = [
    ('tostring', '[1.50,2e3,0.000001,-0,1e21]'),
    ('tostring', '{"b":1.50,"a":[2e3,{"c":0.000001}]}'),
    ('tojson', '{"b":1.50,"a":[2e3,{"c":0.000001}]}'),
    ('.[]|tostring', '[1.50,2e3,0.000001,-0]'),
    ('tostring', '{"b":' + "7" * 3000000 + ',"a":1}'),
    ('tostring', '[' + ",".join(str(i) + ".5" for i in range(2000)) + ']'),
    ('tostring|length', '[' + ",".join(str(i) + ".5" for i in range(2000)) + ']'),
    ('[..|numbers|tostring]', '{"a":[1.5,{"b":2e3}],"c":0.000001}'),
    ('tostring', '1e150000000'),
]

def run(b, args, data, timeout=180):
    try:
        p = subprocess.run([b] + args, input=data, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b""

def cell(args, data, label):
    rb, ob = run(BJQ, args, data)
    r2, o2 = run(BUF2, args, data)
    r3, o3 = run(BUF3, args, data)
    r3l, o3l = run(BUF3L, args, data)
    fails = []
    if (r3, o3) != (r2, o2):
        fails.append("buf3!=buf2 rc %s/%s len %d/%d sha %s/%s" % (
            r3, r2, len(o3), len(o2),
            hashlib.sha256(o3).hexdigest()[:12], hashlib.sha256(o2).hexdigest()[:12]))
    if (r3, o3) != (rb, ob):
        fails.append("buf3!=bjq rc %s/%s len %d/%d sha %s/%s" % (
            r3, rb, len(o3), len(ob),
            hashlib.sha256(o3).hexdigest()[:12], hashlib.sha256(ob).hexdigest()[:12]))
    if (r3l, o3l) != (r3, o3):
        fails.append("llvm!=asm rc %s/%s len %d/%d" % (r3l, r3, len(o3l), len(o3)))
    return fails

total = 0
bad = 0
for tok in TOKS:
    for f in FILTERS:
        total += 1
        fails = cell(["-c", f], tok.encode(), tok[:20])
        if fails:
            bad += 1
            print("FAIL tok=%s filter=%s: %s" % (tok[:30], f, "; ".join(fails)))
for f, data in STRUCTS:
    total += 1
    fails = cell(["-c", f], data.encode(), data[:20])
    if fails:
        bad += 1
        print("FAIL struct filter=%s data=%s: %s" % (f, data[:30], "; ".join(fails)))

print("serdiff cells=%d fail=%d" % (total, bad))
sys.exit(1 if bad else 0)

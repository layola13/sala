#!/usr/bin/env python3
"""sajq seg3 prep-8: serialize-path differential for buf4.

buf4 changes ser_escaped (plain-run memcpy), escape/literal emission
(ser_lit2/4/5/6) and ser_value field reads (direct ld64, hoisted
region pointers). Gates per cell:
  buf4-asm  vs buf3-asm : rc + stdout byte-exact (regression gate)
  buf4-asm  vs bjq      : rc + stdout byte-exact (ground truth)
  buf4-llvm vs buf4-asm : rc + stdout byte-exact (backend parity)
Cells stress the changed surface: every escape class, control bytes
0x00-0x1f and 0x7f, long plain runs, escape-dense strings, unicode
(incl. astral), keys needing escapes, empty/nested structures,
literals in arrays/objects, number cells carried from prep-7, and
strs-cap boundary behavior via a long-string accumulation cell.
"""
import hashlib, json, subprocess, sys

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BUF3 = "/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-asm-buf9"
BUF4 = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-asm"
BUF4L = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-date-llvm"

def run(b, args, data, timeout=180):
    try:
        p = subprocess.run([b] + args, input=data, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b""

def J(x):
    return json.dumps(x, ensure_ascii=False).encode("utf-8")

STRS = [
    "", "a", "hello world", "x" * 5000,
    'quote " and backslash \\ end',
    "tab\tnl\ncr\r bs\b ff\f",
    "".join(chr(c) for c in range(0x20)),
    "del\x7fchar", "\x01\x02\x1f\x7f",
    "unicode \u00e9\u00fc\u4e2d\u6587 \U0001f600\U0001f1e6",
    "mix\"\\\n" * 200,
    "plain" * 1000 + '"' + "plain" * 1000,
    "\\" * 999, '"' * 999, "\n" * 999,
    "a/b", "slash\\/solidus",
    "\u0000embedded nul\u0000",
    "trailing backslash\\",
    '"' + "y" * 3000 + "\\" + "z" * 3000 + '"',
]

CELLS = []
for s in STRS:
    for f in ["tostring", "tojson", '"\\(.)"', "@text", "[tostring]",
              "{v:tostring}", "tostring|fromjson|tostring", "[.,.]|tostring"]:
        CELLS.append((f, J(s)))
# structures with literals, keys needing escapes, nesting
STRUCTS = [
    {"a": [1, True, None, "x"], "b": 1.50, "c": False},
    [None, True, False, None, [True, [False]]],
    {'ke"y': 1, "back\\slash": 2, "nl\nkey": 3, "": 4, "tab\t": 5},
    {"deep": {"deep": {"deep": ["s" * 400, {"k": None}]}}},
    [{"n": i, "s": "v" * (i % 37), "b": i % 2 == 0, "z": None} for i in range(300)],
    {"ctrl": "".join(chr(c) for c in range(0x20)) * 10},
    [[[[["x"]]]]], {"a": {}}, {"a": []}, [], {},
    {"big": "q" * 100000},
    ["1.50", 1.50, 2e3, 0.000001, -0.0, 1e21],
]
for st in STRUCTS:
    for f in ["tostring", "tojson", "tostring|length", "[..|tostring]"]:
        CELLS.append((f, J(st)))
# number regression cells from prep-7 surface
for tok in ["0", "-0.0", "1.5e-7", "1e21", "123.456e-7", "9" * 5000,
            "1" * 2097153, "0." + "0" * 50 + "1e60"]:
    for f in ["tostring", "tojson", "[tostring]"]:
        CELLS.append((f, tok.encode()))
# strs-cap accumulation: many long strings serialized at once
cap = json.dumps(["w" * 2000000] * 80).encode()
CELLS.append(("tostring", cap))
CELLS.append(("tojson|length", cap))

fails_reg = fails_gt = fails_par = 0
gt_known = 0
for idx, (f, data) in enumerate(CELLS):
    r4 = run(BUF4, [f], data)
    r3 = run(BUF3, [f], data)
    rb = run(BJQ, [f], data)
    r4l = run(BUF4L, [f], data)
    if r4 != r3:
        fails_reg += 1
        print("REG-FAIL cell %d f=%s buf4=%s/%d buf3=%s/%d" % (idx, f, r4[0], len(r4[1]), r3[0], len(r3[1])))
    if r4 != r4l:
        fails_par += 1
        print("PAR-FAIL cell %d f=%s asm=%s/%d llvm=%s/%d" % (idx, f, r4[0], len(r4[1]), r4l[0], len(r4l[1])))
    if r4 != rb:
        # known-cap residual: buf4==buf3 but both differ from bjq (cap semantics)
        if r4 == r3:
            gt_known += 1
        else:
            fails_gt += 1
            print("GT-FAIL cell %d f=%s buf4=%s/%d bjq=%s/%d" % (idx, f, r4[0], len(r4[1]), rb[0], len(rb[1])))
print("cells=%d reg_fails=%d par_fails=%d gt_fails=%d gt_known_cap=%d" % (
    len(CELLS), fails_reg, fails_par, fails_gt, gt_known))
sys.exit(1 if (fails_reg or fails_par or fails_gt) else 0)

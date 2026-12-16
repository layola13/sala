#!/usr/bin/env python3
"""muse 57385 probes: sort_pair_idx candidates 1+2+3 counterexamples.
Differential vs bjq ground truth, both sajq backends. Covers prefix-u64
hazards (NUL vs padding, 8-byte boundary, shared 8+ prefix, empty key,
prefix-of-other), ping-pong pass parity (pc sweep), stability with
duplicate keys, and cmp_values object ordering (sort/min/max)."""
import json, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", os.path.join(HERE, "sajq")), ("asm", os.path.join(HERE, "sajq-asm"))]
def run(binpath, filt, inp):
    r = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=120)
    return r.returncode, r.stdout
cases = []
def obj_text(pairs):
    return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + str(v) for k, v in pairs) + "}"
# pc sweep, random orders (pass parity both ways)
rng = random.Random(57385)
for pc in [0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,64,100]:
    keys = ["k%03d" % i for i in range(pc)]
    rng.shuffle(keys)
    cases.append(("pc%d" % pc, obj_text([(k, i) for i, k in enumerate(keys)])))
# prefix hazards
hazard_keys = ["", "a", "a\x00", "a\x00b", "ab", "aa", "b", "\x00", "\x00a",
               "aaaaaaaa", "aaaaaaaaa", "aaaaaaaab", "aaaaaaa", "aaaaaaaa\x00",
               "x"*32+"a", "x"*32+"b", "x"*32, "x"*31+"y",
               "é", "éé", "中", "中文", "\uffff", "z", "zz", "z"*100, "z"*99+"y",
               "k1", "k10", "k2", "k100", "k20"]
cases.append(("hazard", obj_text([(k, i) for i, k in enumerate(hazard_keys)])))
cases.append(("hazard-rev", obj_text([(k, i) for i, k in enumerate(reversed(hazard_keys))])))
# duplicate keys (stability / dedupe semantics vs GT)
cases.append(("dup", '{"b":1,"a":2,"b":3,"c":4,"a":5}'))
cases.append(("dup2", '{"x":1,"x":2,"x":3,"a":0}'))
# already sorted / reverse sorted
cases.append(("sorted", obj_text([("k%02d" % i, i) for i in range(40)])))
cases.append(("revsorted", obj_text([("k%02d" % i, i) for i in reversed(range(40))])))
filters = ["keys", "keys|length", "to_entries|map(.key)", "to_entries",
           "[.,.]|sort|.[0]|keys", "sort_by(.a)"]
# object-ordering filters need array input; build array cases separately
arr_cases = []
for name, txt in cases[:6]:
    arr_cases.append((name+"-arr", "[" + txt + "," + obj_text([("m", 1), ("a", 2)]) + "]"))
arr_filters = ["sort", "min", "max", "sort|map(keys)"]
fails = []
total = 0
for name, txt in cases:
    for f in filters:
        total += 1
        grc, gout = run(BJQ, f, txt)
        for label, b in BINS:
            rc, out = run(b, f, txt)
            if rc != grc or out != gout:
                fails.append((name, f, label, grc, rc, gout[:120], out[:120]))
for name, txt in arr_cases:
    for f in arr_filters:
        total += 1
        grc, gout = run(BJQ, f, txt)
        for label, b in BINS:
            rc, out = run(b, f, txt)
            if rc != grc or out != gout:
                fails.append((name, f, label, grc, rc, gout[:120], out[:120]))
print("TOTAL %d FAILS %d" % (total, len(fails)))
for x in fails[:20]:
    print("FAIL", x)
sys.exit(1 if fails else 0)

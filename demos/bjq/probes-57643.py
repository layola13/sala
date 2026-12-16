#!/usr/bin/env python3
"""muse 57643 probes: v3 hybrid selection (radix only pc>=512 and
17<=lmax<=64; lmax<=16 or >64 merge). Differential vs bjq, both
backends. Straddles the new lmax 16/17 boundary, single-long-key
engagement, common prefixes at 16/17, NUL at lmax17, and the
cmp_values path with lmax16/17 big objects."""
import json, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("llvm", os.path.join(HERE, "sajq")), ("asm", os.path.join(HERE, "sajq-asm"))]
def run(binpath, filt, inp):
    r = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=180)
    return r.returncode, r.stdout
def obj_text(pairs):
    return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + str(v) for k, v in pairs) + "}"
cases = []
rng = random.Random(57643)
# lmax exactly 16 (merge) and 17 (radix), pc 600
for L in [16, 17]:
    keys = ["x"*(L-5) + "%05d" % i for i in range(600)]
    rng.shuffle(keys)
    cases.append(("lmax%d" % L, obj_text([(k, i) for i, k in enumerate(keys)])))
# pc boundary at lmax16 and lmax17
for L in [16, 17]:
    for pc in [511, 512]:
        keys = ["y"*(L-5) + "%05d" % i for i in range(pc)]
        rng.shuffle(keys)
        cases.append(("lmax%dpc%d" % (L, pc), obj_text([(k, i) for i, k in enumerate(keys)])))
# single long key engages radix (599 short + 1 len17) vs stays merge (len16)
keys = ["k%04d" % i for i in range(599)] + ["z"*17]
rng.shuffle(keys)
cases.append(("one17", obj_text([(k, i) for i, k in enumerate(keys)])))
keys = ["k%04d" % i for i in range(599)] + ["z"*16]
rng.shuffle(keys)
cases.append(("one16", obj_text([(k, i) for i, k in enumerate(keys)])))
# common prefixes landing lmax on 16 / 17 / 32
for plen, suf in [(12, 4), (13, 4), (28, 4)]:
    keys = ["p"*plen + "%04d" % i for i in range(1500)]
    rng.shuffle(keys)
    cases.append(("cp%d" % (plen+suf), obj_text([(k, i) for i, k in enumerate(keys)])))
# NUL / empty / prefix keys with one len17 key forcing radix
keys = ["k%04d" % i for i in range(600)] + ["", "a", "a\x00", "a\x00b", "aa", "\x00", "\x00a", "k", "k\x00", "q"*17]
rng.shuffle(keys)
cases.append(("nul17", obj_text([(k, i) for i, k in enumerate(keys)])))
# len64 radix edge and len65 merge fallback at v3 selection
keys = ["a"*63 + chr(33 + (i % 90)) for i in range(600)]
rng.shuffle(keys)
cases.append(("len64", obj_text([(k, i) for i, k in enumerate(keys)])))
keys = ["a"*64 + chr(33 + (i % 90)) for i in range(600)]
rng.shuffle(keys)
cases.append(("len65", obj_text([(k, i) for i, k in enumerate(keys)])))
# mixed lengths crossing 16/17 within one object
keys = ["m"*(i % 20) + "%03d" % i for i in range(1200)]
rng.shuffle(keys)
cases.append(("mixed20", obj_text([(k, i) for i, k in enumerate(keys)])))
filters = ["keys", "keys|length", "to_entries|map(.key)", "to_entries"]
arr_cases = []
for L in [16, 17]:
    big = obj_text([("x"*(L-5) + "%05d" % i, i) for i in range(700)])
    big2 = obj_text([("x"*(L-5) + "%05d" % i, i) for i in range(700)] + [("zz", 1)])
    arr_cases.append(("bigobj%d" % L, "[" + big2 + "," + big + "]"))
arr_filters = ["sort", "min", "max", "sort|.[0]|keys"]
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

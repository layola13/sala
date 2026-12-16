#!/usr/bin/env python3
"""muse 57643 focused commonprefix confirm: prev(merge) vs v2(radix)
vs v3(hybrid), numorder and shuffled cp32/cp60, len24 control.
Min-of-11 rotated, sha equality required."""
import hashlib, json, os, random, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = [("prev-asm", os.path.join(HERE, "sajq-asm-prev-57541")),
        ("v2-asm", os.path.join(HERE, "sajq-asm-v2-57643")),
        ("v3-asm", os.path.join(HERE, "sajq-asm")),
        ("bjq", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
def obj(n, order):
    if order == "cp32-num":
        ks = ["x"*32 + "k%d" % i for i in range(n)]
    elif order == "cp32-shuf":
        ks = ["x"*32 + "k%d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "cp60-shuf":
        ks = ["x"*56 + "%04d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "cp17-shuf":
        ks = ["x"*12 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len24-shuf":
        ks = ["x"*19 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    return "{" + ",".join(json.dumps(k) + ":1" for k in ks) + "}"
def run(b, f, inp):
    t0 = time.perf_counter()
    r = subprocess.run([b, "-c", f], input=inp.encode(), capture_output=True, timeout=300)
    return time.perf_counter() - t0, hashlib.sha256(r.stdout).hexdigest()[:12]
for order in ["cp32-num", "cp32-shuf", "cp60-shuf", "cp17-shuf", "len24-shuf"]:
    inp = obj(50000, order)
    best = {}; shas = {}
    for rep in range(11):
        for label, b in BINS[rep % 4:] + BINS[:rep % 4]:
            dt, sha = run(b, "keys|length", inp)
            shas[label] = sha
            if label not in best or dt < best[label]:
                best[label] = dt
    eq = len(set(shas.values())) == 1
    print("%s prev=%.4f v2=%.4f v3=%.4f bjq=%.4f v2/prev=%.3f v3/prev=%.3f v3/v2=%.3f out_eq=%s" % (
        order, best["prev-asm"], best["v2-asm"], best["v3-asm"], best["bjq"],
        best["v2-asm"]/best["prev-asm"], best["v3-asm"]/best["prev-asm"], best["v3-asm"]/best["v2-asm"], eq), flush=True)
print("CP_CONFIRM_DONE")

#!/usr/bin/env python3
"""muse 57643: same-window confirm for v3 hybrid. Bins: prev-asm
(57385 merge), v2-asm (radix pc>=512 lmax<=64), v3-asm (hybrid),
v3-llvm, bjq. Min-of-7 rotated; sha equality required per cell.
Short-key cells expect v3 ~= prev; len17+/commonprefix cells expect
v3 ~= v2 and v3 < prev."""
import hashlib, json, os, random, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = [("prev-asm", os.path.join(HERE, "sajq-asm-prev-57541")),
        ("v2-asm", os.path.join(HERE, "sajq-asm-v2-57643")),
        ("v3-asm", os.path.join(HERE, "sajq-asm")),
        ("v3-llvm", os.path.join(HERE, "sajq")),
        ("bjq", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
def obj(n, order):
    if order == "numorder":
        ks = ["k%d" % i for i in range(n)]
    elif order == "shuffled":
        ks = ["k%d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "commonprefix":
        ks = ["x"*32 + "k%d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len16":
        ks = ["x"*11 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len17":
        ks = ["x"*12 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len24":
        ks = ["x"*19 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    return "{" + ",".join(json.dumps(k) + ":1" for k in ks) + "}"
def run(b, f, inp):
    t0 = time.perf_counter()
    r = subprocess.run([b, "-c", f], input=inp.encode(), capture_output=True, timeout=300)
    return time.perf_counter() - t0, r.returncode, hashlib.sha256(r.stdout).hexdigest()[:12]
for n, order, f in [(50000,"numorder","keys|length"),(50000,"shuffled","keys|length"),
                    (100000,"shuffled","keys|length"),(50000,"commonprefix","keys|length"),
                    (50000,"len16","keys|length"),(50000,"len17","keys|length"),
                    (50000,"len24","keys|length"),(50000,"numorder","keys")]:
    inp = obj(n, order)
    best = {}; shas = {}
    for rep in range(7):
        for label, b in BINS[rep % 5:] + BINS[:rep % 5]:
            dt, rc, sha = run(b, f, inp)
            shas[label] = sha
            if label not in best or dt < best[label]:
                best[label] = dt
    eq = len(set(shas.values())) == 1
    print("%s n=%d %s prev=%.4f v2=%.4f v3=%.4f llvm=%.4f bjq=%.4f v3/prev=%.3f v3/v2=%.3f v3/bjq=%.2f out_eq=%s" % (
        f, n, order, best["prev-asm"], best["v2-asm"], best["v3-asm"], best["v3-llvm"], best["bjq"],
        best["v3-asm"]/best["prev-asm"], best["v3-asm"]/best["v2-asm"], best["v3-asm"]/best["bjq"], eq), flush=True)
print("CONFIRM_DONE")

#!/usr/bin/env python3
"""muse 57385: interleaved prev-asm vs new-asm vs bjq on keys cells.
Isolates candidates 1+2+3 effect same-window (min-of-7 rotated)."""
import hashlib, json, os, random, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
BINS = [("prev-asm", os.path.join(HERE, "sajq-asm-prev-57385")),
        ("new-asm", os.path.join(HERE, "sajq-asm")),
        ("new-llvm", os.path.join(HERE, "sajq")),
        ("bjq", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
def obj(n, order):
    ks = ["k%d" % i for i in range(n)]
    if order == "shuffled":
        random.Random(42).shuffle(ks)
    if order == "commonprefix":
        ks = ["x"*32 + "k%d" % i for i in range(n)]
    return "{" + ",".join(json.dumps(k) + ":1" for k in ks) + "}"
def run(b, f, inp):
    t0 = time.perf_counter()
    r = subprocess.run([b, "-c", f], input=inp.encode(), capture_output=True, timeout=300)
    return time.perf_counter() - t0, r.returncode, hashlib.sha256(r.stdout).hexdigest()[:12]
for n, order, f in [(50000,"numorder","keys|length"),(50000,"shuffled","keys|length"),
                    (50000,"commonprefix","keys|length"),(100000,"shuffled","keys|length"),
                    (50000,"numorder","keys"),(50000,"shuffled","keys_unsorted|length")]:
    inp = obj(n, order)
    best = {}
    shas = {}
    for rep in range(7):
        for label, b in BINS[rep % 4:] + BINS[:rep % 4]:
            dt, rc, sha = run(b, f, inp)
            shas[label] = sha
            if label not in best or dt < best[label]:
                best[label] = dt
    eq = len(set(shas.values())) == 1
    print("%s n=%d %s prev=%.4f new=%.4f llvm=%.4f bjq=%.4f new/prev=%.3f new/bjq=%.2f out_eq=%s" % (
        f, n, order, best["prev-asm"], best["new-asm"], best["new-llvm"], best["bjq"],
        best["new-asm"]/best["prev-asm"], best["new-asm"]/best["bjq"], eq), flush=True)
print("CONFIRM_DONE")

#!/usr/bin/env python3
"""57954 next asm residual pricing: fresh profile of landed sajq-asm
(post 57385 candidates 1+2+3 and radix cap24). Four-segment decomp
(parse/build/sort/print) asm vs llvm vs bjq, interleaved reps min+med,
plus perf record cycles profile on 100k shuffled/commonprefix.
Prices remaining candidates: 4 presorted early-exit, 5 small-run
insertion, parse floor, order-sensitive radix gate ceiling."""
import hashlib, json, os, random, statistics, subprocess, time
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
ASM = os.path.join(HERE, "sajq-asm")
LLVM = os.path.join(HERE, "sajq")
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS = [("asm", ASM), ("llvm", LLVM), ("bjq", BJQ)]
def load1():
    return float(open("/proc/loadavg").read().split()[0])
def keys_for(n, order):
    if order == "numorder": return ["k%d" % i for i in range(n)]
    if order == "lexsorted": return sorted("k%d" % i for i in range(n))
    if order == "shuffled":
        ks = ["k%d" % i for i in range(n)]; random.Random(57954).shuffle(ks); return ks
    if order == "commonprefix":
        ks = ["commonprefix_aaaaaaaaaaaaaaaa_%06d" % i for i in range(n)]
        random.Random(57954).shuffle(ks); return ks
    raise ValueError(order)
def run_once(b, q, inp):
    t = time.perf_counter()
    p = subprocess.run([b, "-c", q], input=inp, capture_output=True, timeout=300)
    return time.perf_counter() - t, hashlib.sha256(p.stdout).hexdigest()[:12], p.returncode
print("NEXTRES57954 start load1=%.2f" % load1(), flush=True)
QUERIES = ["length", "keys_unsorted|length", "keys|length", "keys"]
res = {}
for n in (50000, 100000):
    for order in ("numorder", "lexsorted", "shuffled", "commonprefix"):
        inp = json.dumps({k: 1 for k in keys_for(n, order)}).encode()
        for q in QUERIES:
            ts = {name: [] for name, _ in BINS}; shas = {}
            for rep in range(4):
                bins = BINS if rep % 2 == 0 else list(reversed(BINS))
                for name, b in bins:
                    dt, sha, rc = run_once(b, q, inp)
                    if rep > 0: ts[name].append(dt)
                    shas[name] = sha
            eq = len(set(shas.values())) == 1
            for name, _ in BINS:
                res[(n, order, q, name)] = (min(ts[name]), statistics.median(ts[name]))
                print("n=%d %s q=%s bin=%s min=%.4f med=%.4f sha=%s eq=%s load1=%.1f" % (
                    n, order, q, name, min(ts[name]), statistics.median(ts[name]), shas[name], eq, load1()), flush=True)
print("DECOMP bin n order parse build sort print total_keys sort_share parse_ratio_vs_llvm sort_ratio_vs_llvm", flush=True)
for n in (50000, 100000):
    for order in ("numorder", "lexsorted", "shuffled", "commonprefix"):
        for name in ("asm", "llvm", "bjq"):
            L = res[(n, order, "length", name)][0]; U = res[(n, order, "keys_unsorted|length", name)][0]
            K = res[(n, order, "keys|length", name)][0]; KF = res[(n, order, "keys", name)][0]
            print("DECOMP %s %d %s parse=%.4f build=%.4f sort=%.4f print=%.4f total=%.4f sort_share=%.1f%%" % (
                name, n, order, L, U-L, K-U, KF-K, KF, (K-U)/K*100 if K else 0), flush=True)
        la = res[(n, order, "length", "asm")][0]; ll = res[(n, order, "length", "llvm")][0]
        sa = res[(n, order, "keys|length", "asm")][0] - res[(n, order, "keys_unsorted|length", "asm")][0]
        sl = res[(n, order, "keys|length", "llvm")][0] - res[(n, order, "keys_unsorted|length", "llvm")][0]
        ka = res[(n, order, "keys|length", "asm")][0]; kb = res[(n, order, "keys|length", "bjq")][0]
        print("RATIO %d %s parse_asm/llvm=%.2f sort_asm/llvm=%.2f keyslen_asm/bjq=%.2f" % (
            n, order, la/ll if ll else 0, sa/sl if sl > 0 else 0, ka/kb if kb else 0), flush=True)
# perf profile, landed asm, 100k
for order in ("shuffled", "commonprefix"):
    inp = json.dumps({k: 1 for k in keys_for(100000, order)}).encode()
    f = "/tmp/obj100k-57954-%s.json" % order
    open(f, "wb").write(inp)
    data = "/tmp/perf-57954-asm-%s.data" % order
    cmd = ["perf", "record", "-q", "-o", data, "-e", "cycles", "--", "bash", "-c",
           "for i in $(seq 1 15); do %s -c 'keys|length' < %s >/dev/null; done" % (ASM, f)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    print("PERF %s record rc=%d err=%s" % (order, r.returncode, r.stderr[-200:]), flush=True)
    r2 = subprocess.run(["perf", "report", "-i", data, "--stdio", "--no-children"], capture_output=True, text=True, timeout=300)
    print("===PERF ASM %s===" % order, flush=True)
    lines = [l for l in r2.stdout.splitlines() if "%" in l][:30]
    for l in lines: print(l, flush=True)
print("NEXTRES57954_DONE load1=%.2f" % load1(), flush=True)

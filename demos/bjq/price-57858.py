#!/usr/bin/env python3
"""muse 57858 asm sort residual pricing.
Why did cp shuffled cells flip between two windows (cap24/prev cp32-shuf
1.169 vs 0.682) when cp32/cp60 take the merge path in BOTH builds?
Design: 4 arms (prev57385-merge, cap64, cap24, prev-copy noise control),
ABBA interleaved paired rounds, per-rep load1 + wall, taskset -c 7.
Paired within-round ratios cancel window load; prev-copy/prev prices the
noise floor; perf cycles on cp32-shuf/cp17-shuf separates contention
(wall flips, cycles flat) from real layout cost (cycles track wall).
sha vs bjq required per cell."""
import hashlib, json, os, random, statistics, subprocess, time
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
ARMS = [("prev", os.path.join(HERE, "sajq-asm-prev-57541")),
        ("cap64", os.path.join(HERE, "sajq-asm-v3cap64-57742")),
        ("cap24", os.path.join(HERE, "sajq-asm")),
        ("prevcopy", os.path.join(HERE, "sajq-asm-prevcopy-57858"))]
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
REPS = 15
def obj(n, order):
    if order == "cp32-num": ks = ["x"*32 + "k%d" % i for i in range(n)]
    elif order == "cp32-shuf": ks = ["x"*32 + "k%d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "cp60-shuf": ks = ["x"*56 + "%04d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "cp17-shuf": ks = ["x"*12 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len24-shuf": ks = ["x"*19 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    elif order == "len16-shuf": ks = ["x"*11 + "%05d" % i for i in range(n)]; random.Random(42).shuffle(ks)
    return "{" + ",".join(json.dumps(k) + ":1" for k in ks) + "}"
def load1():
    return float(open("/proc/loadavg").read().split()[0])
def run(b, inp, perf=False):
    cmd = ["taskset", "-c", "7", b, "-c", "keys|length"]
    if perf:
        cmd = ["perf", "stat", "-e", "cycles,instructions,task-clock", "-x", ","] + cmd
    t0 = time.perf_counter()
    r = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=300)
    dt = time.perf_counter() - t0
    sha = hashlib.sha256(r.stdout).hexdigest()[:12]
    cyc = None
    if perf:
        for line in r.stderr.decode(errors="ignore").splitlines():
            parts = line.split(",")
            if len(parts) > 2 and parts[2].strip() == "cycles":
                try: cyc = int(parts[0])
                except: pass
    return dt, sha, cyc
out = open(os.path.join(HERE, "price-57858.jsonl"), "w")
print("PRICE57858 start load1=%.2f reps=%d" % (load1(), REPS), flush=True)
for order in ["cp32-shuf", "cp17-shuf", "len24-shuf", "cp60-shuf", "cp32-num", "len16-shuf"]:
    inp = obj(50000, order)
    _, gt_sha, _ = run(BJQ, inp)
    times = {a: [] for a, _ in ARMS}
    paired = {"cap24/prev": [], "cap64/prev": [], "prevcopy/prev": []}
    shas = set()
    for rep in range(REPS):
        arms = ARMS if rep % 2 == 0 else list(reversed(ARMS))
        rot = rep % 4
        arms = arms[rot:] + arms[:rot]
        rd = {}
        for label, b in arms:
            l0 = load1()
            dt, sha, _ = run(b, inp)
            shas.add(sha); times[label].append(dt); rd[label] = dt
            out.write(json.dumps({"cell": order, "rep": rep, "arm": label, "dt": round(dt,4), "load1": l0, "sha": sha})+"\n"); out.flush()
        paired["cap24/prev"].append(rd["cap24"]/rd["prev"])
        paired["cap64/prev"].append(rd["cap64"]/rd["prev"])
        paired["prevcopy/prev"].append(rd["prevcopy"]/rd["prev"])
    eq = shas == {gt_sha}
    def med(xs): return statistics.median(xs)
    def q(xs, p): return sorted(xs)[min(len(xs)-1, int(p*len(xs)))]
    print("%s out_eq=%s load_med=%.1f | prev med=%.3f min=%.3f | cap24 med=%.3f min=%.3f | cap64 med=%.3f min=%.3f | paired cap24/prev med=%.3f q25=%.3f q75=%.3f | cap64/prev med=%.3f | noise prevcopy/prev med=%.3f q25=%.3f q75=%.3f" % (
        order, eq, med([json.loads(l)["load1"] for l in open(os.path.join(HERE,"price-57858.jsonl")) if json.loads(l)["cell"]==order]),
        med(times["prev"]), min(times["prev"]), med(times["cap24"]), min(times["cap24"]), med(times["cap64"]), min(times["cap64"]),
        med(paired["cap24/prev"]), q(paired["cap24/prev"],0.25), q(paired["cap24/prev"],0.75),
        med(paired["cap64/prev"]), med(paired["prevcopy/prev"]), q(paired["prevcopy/prev"],0.25), q(paired["prevcopy/prev"],0.75)), flush=True)
    if order in ("cp32-shuf", "cp17-shuf"):
        cycs = {a: [] for a, _ in ARMS}; walls = {a: [] for a, _ in ARMS}
        for rep in range(5):
            for label, b in (ARMS if rep % 2 == 0 else list(reversed(ARMS))):
                dt, sha, cyc = run(b, inp, perf=True)
                if cyc: cycs[label].append(cyc)
                walls[label].append(dt)
        if all(cycs[a] for a, _ in ARMS):
            print("  PERF %s cycles med: prev=%d cap64=%d cap24=%d prevcopy=%d | cyc cap24/prev=%.3f cap64/prev=%.3f noise=%.3f | wall cap24/prev=%.3f" % (
                order, med(cycs["prev"]), med(cycs["cap64"]), med(cycs["cap24"]), med(cycs["prevcopy"]),
                med(cycs["cap24"])/med(cycs["prev"]), med(cycs["cap64"])/med(cycs["prev"]), med(cycs["prevcopy"])/med(cycs["prev"]),
                med(walls["cap24"])/med(walls["prev"])), flush=True)
print("PRICE57858_DONE load1=%.2f" % load1(), flush=True)

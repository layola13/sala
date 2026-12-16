#!/usr/bin/env python3
"""57858 supplement: perf cycles <not supported> on 25027 (paranoid=4, no PMU).
Use task-clock (CPU ms) vs wall paired ratios to separate contention
(wall flips, cpu flat) from real cost (cpu tracks wall)."""
import hashlib, json, os, random, statistics, subprocess, time
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
ARMS = [("prev", os.path.join(HERE, "sajq-asm-prev-57541")),
        ("cap64", os.path.join(HERE, "sajq-asm-v3cap64-57742")),
        ("cap24", os.path.join(HERE, "sajq-asm")),
        ("prevcopy", os.path.join(HERE, "sajq-asm-prevcopy-57858"))]
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
REPS = 9
def obj(n, order):
    if order == "cp32-shuf": ks = ["x"*32 + "k%d" % i for i in range(n)]
    elif order == "cp17-shuf": ks = ["x"*12 + "%05d" % i for i in range(n)]
    random.Random(42).shuffle(ks)
    return "{" + ",".join(json.dumps(k) + ":1" for k in ks) + "}"
def load1():
    return float(open("/proc/loadavg").read().split()[0])
def run(b, inp):
    cmd = ["perf", "stat", "-e", "task-clock", "-x", ",", "taskset", "-c", "7", b, "-c", "keys|length"]
    t0 = time.perf_counter()
    r = subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=300)
    dt = time.perf_counter() - t0
    sha = hashlib.sha256(r.stdout).hexdigest()[:12]
    cpu = None
    for line in r.stderr.decode(errors="ignore").splitlines():
        parts = line.split(",")
        if len(parts) > 2 and parts[2].strip() == "task-clock":
            try: cpu = float(parts[0])
            except Exception: pass
    return dt, sha, cpu
out = open(os.path.join(HERE, "price-57858-cpu.jsonl"), "w")
print("PRICE57858CPU start load1=%.2f reps=%d" % (load1(), REPS), flush=True)
for order in ["cp32-shuf", "cp17-shuf"]:
    inp = obj(50000, order)
    gt = subprocess.run([BJQ, "-c", "keys|length"], input=inp.encode(), capture_output=True, timeout=300)
    gt_sha = hashlib.sha256(gt.stdout).hexdigest()[:12]
    wall = {a: [] for a, _ in ARMS}; cpu = {a: [] for a, _ in ARMS}
    pw = {"cap24/prev": [], "cap64/prev": [], "prevcopy/prev": []}
    pc = {"cap24/prev": [], "cap64/prev": [], "prevcopy/prev": []}
    shas = set()
    for rep in range(REPS):
        arms = ARMS if rep % 2 == 0 else list(reversed(ARMS))
        rot = rep % 4
        arms = arms[rot:] + arms[:rot]
        rd = {}; rc = {}
        for label, b in arms:
            l0 = load1()
            dt, sha, c = run(b, inp)
            shas.add(sha); wall[label].append(dt); rd[label] = dt
            if c: cpu[label].append(c); rc[label] = c
            out.write(json.dumps({"cell": order, "rep": rep, "arm": label, "dt": round(dt, 4), "cpu_ms": c, "load1": l0, "sha": sha}) + "\n"); out.flush()
        for k, a in (("cap24/prev", "cap24"), ("cap64/prev", "cap64"), ("prevcopy/prev", "prevcopy")):
            pw[k].append(rd[a] / rd["prev"])
            if a in rc and "prev" in rc: pc[k].append(rc[a] / rc["prev"])
    med = statistics.median
    print("%s out_eq=%s | wall paired cap24/prev=%.3f cap64/prev=%.3f noise=%.3f | cpu paired cap24/prev=%.3f cap64/prev=%.3f noise=%.3f | cpu med prev=%.0f cap64=%.0f cap24=%.0f prevcopy=%.0f" % (
        order, shas == {gt_sha}, med(pw["cap24/prev"]), med(pw["cap64/prev"]), med(pw["prevcopy/prev"]),
        med(pc["cap24/prev"]), med(pc["cap64/prev"]), med(pc["prevcopy/prev"]),
        med(cpu["prev"]), med(cpu["cap64"]), med(cpu["cap24"]), med(cpu["prevcopy"])), flush=True)
print("PRICE57858CPU_DONE load1=%.2f" % load1(), flush=True)

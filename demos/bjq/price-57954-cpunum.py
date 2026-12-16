#!/usr/bin/env python3
"""57954 supplement: cp32-num CPU window. Closes 57858 residual #4:
cp32-num cap24 wall paired 1.199 (sign 9/15) merge-vs-merge, no CPU
window run. task-clock CPU paired vs wall separates contention from
real cost; prevcopy arm is same-binary noise control."""
import hashlib, json, os, statistics, subprocess, time
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
ARMS = [("prev", os.path.join(HERE, "sajq-asm-prev-57541")),
        ("cap64", os.path.join(HERE, "sajq-asm-v3cap64-57742")),
        ("cap24", os.path.join(HERE, "sajq-asm")),
        ("prevcopy", os.path.join(HERE, "sajq-asm-prevcopy-57858"))]
BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
REPS = 15
def obj(n):
    ks = ["x"*32 + "k%d" % i for i in range(n)]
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
    return dt, sha, cpu, r.returncode
out = open(os.path.join(HERE, "price-57954-cpunum.jsonl"), "w")
print("PRICE57954CPUNUM start load1=%.2f reps=%d" % (load1(), REPS), flush=True)
order = "cp32-num"
inp = obj(50000)
gt = subprocess.run([BJQ, "-c", "keys|length"], input=inp.encode(), capture_output=True, timeout=300)
gt_sha = hashlib.sha256(gt.stdout).hexdigest()[:12]
wall = {a: [] for a, _ in ARMS}; cpu = {a: [] for a, _ in ARMS}
pw = {"cap24/prev": [], "cap64/prev": [], "prevcopy/prev": []}
pc = {"cap24/prev": [], "cap64/prev": [], "prevcopy/prev": []}
shas = set(); rcs = set()
for rep in range(REPS):
    arms = ARMS if rep % 2 == 0 else list(reversed(ARMS))
    rot = rep % 4
    arms = arms[rot:] + arms[:rot]
    rd = {}; rc = {}
    for label, b in arms:
        l0 = load1()
        dt, sha, c, rcode = run(b, inp)
        shas.add(sha); rcs.add(rcode); wall[label].append(dt); rd[label] = dt
        if c: cpu[label].append(c); rc[label] = c
        out.write(json.dumps({"cell": order, "rep": rep, "arm": label, "dt": round(dt, 4), "cpu_ms": c, "load1": l0, "sha": sha, "rc": rcode}) + "\n"); out.flush()
    for k, a in (("cap24/prev", "cap24"), ("cap64/prev", "cap64"), ("prevcopy/prev", "prevcopy")):
        pw[k].append(rd[a] / rd["prev"])
        if a in rc and "prev" in rc: pc[k].append(rc[a] / rc["prev"])
def q(v, p):
    s = sorted(v); return s[min(len(s)-1, int(p*len(s)))]
med = statistics.median
print("%s out_eq=%s rcs=%s gt_sha=%s" % (order, shas == {gt_sha}, sorted(rcs), gt_sha), flush=True)
for k in pw:
    print("%s wall paired med=%.3f q25=%.3f q75=%.3f sign>1=%d/%d | cpu paired med=%.3f q25=%.3f q75=%.3f sign>1=%d/%d" % (
        k, med(pw[k]), q(pw[k], .25), q(pw[k], .75), sum(1 for x in pw[k] if x > 1), len(pw[k]),
        med(pc[k]), q(pc[k], .25), q(pc[k], .75), sum(1 for x in pc[k] if x > 1), len(pc[k])), flush=True)
print("cpu med prev=%.0f cap64=%.0f cap24=%.0f prevcopy=%.0f | wall med prev=%.3f cap64=%.3f cap24=%.3f prevcopy=%.3f" % (
    med(cpu["prev"]), med(cpu["cap64"]), med(cpu["cap24"]), med(cpu["prevcopy"]),
    med(wall["prev"]), med(wall["cap64"]), med(wall["cap24"]), med(wall["prevcopy"])), flush=True)
print("min-ratio wall cap24/prev=%.3f cap64/prev=%.3f noise=%.3f" % (
    min(wall["cap24"])/min(wall["prev"]), min(wall["cap64"])/min(wall["prev"]), min(wall["prevcopy"])/min(wall["prev"])), flush=True)
print("PRICE57954CPUNUM_DONE load1=%.2f" % load1(), flush=True)

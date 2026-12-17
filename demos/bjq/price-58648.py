import hashlib, json, random, re, statistics, subprocess
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BINS = {"new": HERE + "/sajq-asm", "main": HERE + "/sajq-asm-main58648",
        "prev": HERE + "/sajq-asm-prev-58351"}
rng = random.Random(58354)

def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"

def mk(cp, kind, n=100000):
    ks = ["a" * cp + "%06d" % i for i in range(n)]
    if kind == "shuf": rng.shuffle(ks)
    elif kind == "rev": ks.reverse()
    elif kind == "near1":
        for _ in range(n // 100):
            i = rng.randrange(n); j = rng.randrange(n); ks[i], ks[j] = ks[j], ks[i]
    elif kind.startswith("runs"):
        b = int(kind[4:]); bl = [ks[i:i+b] for i in range(0, n, b)]; rng.shuffle(bl)
        ks = [k for x in bl for k in x]
    return obj(ks)

SHAPES = {}
for cp, kind in [(54, "runs16"), (120, "near1"), (54, "runs32"), (54, "runs8"),
                 (120, "rev"), (54, "near1"), (54, "runs256"), (54, "shuf"),
                 (26, "near1"), (26, "runs64"), (26, "shuf")]:
    SHAPES["%s-cp%d" % (kind, cp)] = mk(cp, kind)
SHAPES["shuf-cp26-n5000"] = mk(26, "shuf", 5000)
ks = [("x" * (i % 37)) + "%03d" % i for i in range(100000)]; rng.shuffle(ks)
SHAPES["mixedlen"] = obj(ks)

Q = "keys|length"
def cpu_run(bp, data):
    p = subprocess.run(["perf", "stat", "-e", "task-clock", "--", bp, Q],
                       input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock", p.stderr)
    return float(m.group(1).decode().replace(",", "")) / 1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]

out = open(HERE + "/price-58648.jsonl", "w")
for name, data in SHAPES.items():
    rows = {k: [] for k in BINS}; shas = set()
    for rep in range(10):
        order = list(BINS) if rep % 2 == 0 else list(reversed(list(BINS)))
        for bn in order:
            t, sha = cpu_run(BINS[bn], data); rows[bn].append(t); shas.add(sha)
    def med(k): return statistics.median(rows[k][1:])
    def ratio(a, b):
        rs = [x / y for x, y in zip(rows[a][1:], rows[b][1:])]
        return round(statistics.median(rs), 3), sum(1 for r in rs if r < 1)
    nm, nms = ratio("new", "main"); np_, nps = ratio("new", "prev")
    rec = {"shape": name, "eq": len(shas) == 1, "pairs": 9,
           "new_over_main": nm, "sign_vs_main": nms,
           "new_over_prev": np_, "sign_vs_prev": nps,
           "new_med": round(med("new"), 4), "main_med": round(med("main"), 4),
           "prev_med": round(med("prev"), 4)}
    out.write(json.dumps(rec) + "\n"); out.flush(); print(rec, flush=True)
print("DONE")

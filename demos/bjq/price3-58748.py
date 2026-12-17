import hashlib, json, random, re, statistics, subprocess
HERE = "/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq"
BINS = {"new": HERE + "/sajq-asm", "landed": HERE + "/sajq-asm-land58748",
        "v3": "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm-main58648"}
def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"
def mk(cp, kind, n, seed):
    rng = random.Random(seed)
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
for cp, kind in [(54,"runs16"),(54,"runs32"),(54,"runs64"),(26,"runs64"),(54,"runs8"),(120,"runs32"),(26,"runs16"),(26,"runs8"),(54,"near1"),(54,"runs256"),(120,"rev"),(54,"shuf")]:
    SHAPES["%s-cp%d" % (kind, cp)] = mk(cp, kind, 100000, 58748)
SHAPES["shuf-cp26-n5000"] = mk(26, "shuf", 5000, 58748)
SHAPES["shuf-cp26-n32768"] = mk(26, "shuf", 32768, 58748)
SHAPES["shuf-cp26-n65536"] = mk(26, "shuf", 65536, 58748)
SHAPES["shuf-cp54-n16384"] = mk(54, "shuf", 16384, 58748)
SHAPES["shuf-cp54-n32768"] = mk(54, "shuf", 32768, 58748)
ks = [("x" * (i % 37)) + "%03d" % i for i in range(100000)]; random.Random(58748).shuffle(ks)
SHAPES["mixedlen"] = obj(ks)
ks5 = [("x" * (i % 37)) + "%03d" % i for i in range(5000)]; random.Random(58748).shuffle(ks5)
SHAPES["mixedlen-n5000"] = obj(ks5)
Q = "keys|length"
def cpu_run(bp, data):
    p = subprocess.run(["perf", "stat", "-e", "task-clock", "--", bp, Q],
                       input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock", p.stderr)
    return float(m.group(1).decode().replace(",", "")) / 1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]
out = open(HERE + "/price3-58748.jsonl", "w")
for name, data in SHAPES.items():
    rows = {k: [] for k in BINS}; shas = set()
    for rep in range(11):
        keys = list(BINS); rot = keys[rep % 3:] + keys[:rep % 3]
        for bn in rot:
            t, sha = cpu_run(BINS[bn], data); rows[bn].append(t); shas.add(sha)
    def med(k): return statistics.median(rows[k][1:])
    def ratio(a, b):
        rs = [x / y for x, y in zip(rows[a][1:], rows[b][1:])]
        return round(statistics.median(rs), 3), sum(1 for r in rs if r < 1)
    rec = {"shape": name, "eq": len(shas) == 1, "pairs": 10}
    for bn in BINS: rec[bn + "_med"] = round(med(bn), 4)
    for a, b in [("new","landed"),("new","v3"),("landed","v3")]:
        r, s = ratio(a, b); rec[a + "_over_" + b] = r; rec["sign_" + a + "_vs_" + b] = s
    out.write(json.dumps(rec) + "\n"); out.flush(); print(rec, flush=True)
print("DONE3")

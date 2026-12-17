import hashlib, json, random, re, statistics, subprocess
HERE = "/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq"
BINS = {"v3": HERE + "/sajq-asm-v3m", "v2": HERE + "/sajq-asm-v2", "land": HERE + "/sajq-asm-land10b1f2e",
        "fradix": HERE + "/sajq-asm-fradix", "fmerge": HERE + "/sajq-asm-fmerge"}
def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"
def mk(cp, kind, n, seed):
    rng = random.Random(seed)
    ks = ["a" * cp + "%06d" % i for i in range(n)]
    if kind == "shuf": rng.shuffle(ks)
    elif kind == "near1":
        for _ in range(n // 100):
            i = rng.randrange(n); j = rng.randrange(n); ks[i], ks[j] = ks[j], ks[i]
    elif kind.startswith("runs"):
        b = int(kind[4:]); bl = [ks[i:i+b] for i in range(0, n, b)]; rng.shuffle(bl)
        ks = [k for x in bl for k in x]
    return ks
SHAPES = {}
for cp, kind in [(54,"runs8"),(54,"runs16"),(54,"runs20"),(54,"runs24"),(120,"runs32"),(54,"runs32"),(84,"runs32"),(54,"runs64"),(26,"runs64"),(120,"runs64"),(54,"near1"),(120,"near1"),(26,"runs16")]:
    SHAPES["%s-cp%d" % (kind, cp)] = mk(cp, kind, 100000, 58872)
SHAPES["shuf-cp26-n5000"] = mk(26, "shuf", 5000, 58872)
SHAPES["shuf-cp54-n16384"] = mk(54, "shuf", 16384, 58872)
ks = ["x" * (i % 37) + "%03d" % i for i in range(100000)]; random.Random(58872).shuffle(ks)
SHAPES["mixedlen"] = ks
Q = "keys_unsorted"
def cpu_run(bp, data):
    p = subprocess.run(["perf", "stat", "-e", "task-clock", "--", bp, Q], input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock", p.stderr)
    return float(m.group(1).decode().replace(",", "")) / 1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]
def cpl(a, b):
    n = min(len(a), len(b)); i = 0
    while i < n and a[i] == b[i]: i += 1
    return i
def feats(ks):
    pc = len(ks); lmax = max(len(k) for k in ks)
    asc = sum(1 for i in range(pc-1) if ks[i] < ks[i+1]); desc = sum(1 for i in range(pc-1) if ks[i] > ks[i+1])
    tot = asc + desc; mx = max(asc, desc); brk = sum(1 for i in range(pc-1) if (ks[i] < ks[i+1]) != (asc >= desc) and ks[i] != ks[i+1])
    lag = [cpl(ks[i], ks[i+64]) for i in range(pc-64)]
    return {"pc": pc, "lmax": lmax, "ord_full": round(mx/tot, 4) if tot else 1.0, "meanrun_full": round(tot/brk, 2) if brk else float(pc), "lag64mean_full": round(statistics.mean(lag), 2)}
def med(k): return statistics.median(rows[k][1:])
def ratio(a, b):
    rs = [x / y for x, y in zip(rows[a][1:], rows[b][1:])]
    return round(statistics.median(rs), 3), sum(1 for r in rs if r < 1)
out = open(HERE + "/price8-59065.jsonl", "w")
for name, ks in SHAPES.items():
    data = obj(ks); rows = {k: [] for k in BINS}; shas = set()
    for rep in range(11):
        keys = list(BINS); rot = keys[rep % 5:] + keys[:rep % 5]
        for bn in rot:
            t, sha = cpu_run(BINS[bn], data); rows[bn].append(t); shas.add(sha)
    rec = {"shape": name, "eq": len(shas) == 1, "pairs": 10}
    rec.update(feats(ks))
    for bn in BINS: rec[bn + "_med"] = round(med(bn), 4)
    for a, b in [("v3","land"),("v3","v2"),("v3","fradix"),("v3","fmerge"),("fradix","fmerge")]:
        r, s = ratio(a, b); rec[a + "_over_" + b] = r; rec["sign_" + a + "_vs_" + b] = s
    out.write(json.dumps(rec) + "\n"); out.flush()
    print(name, rec["v3_over_land"], rec["sign_v3_vs_land"], "v3/v2", rec["v3_over_v2"], "eq", rec["eq"], flush=True)
out.close()
print("PRICE8_DONE")

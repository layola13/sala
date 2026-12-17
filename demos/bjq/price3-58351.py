import hashlib, json, random, re, statistics, subprocess
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
RADIX = HERE + "/sajq-asm-radixall-58351"
MERGE = HERE + "/sajq-asm-mergeall-58351"
N = 100000
rng = random.Random(58353)

def keys(cp):
    return ["a" * cp + "%06d" % i for i in range(N)]

def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"

def orderedness(ks):
    a = d = 0
    for i in range(len(ks) - 1):
        if ks[i] < ks[i+1]: a += 1
        elif ks[i] > ks[i+1]: d += 1
    return round(max(a, d) / max(a + d, 1), 3)

def shuf(cp):
    ks = keys(cp); rng.shuffle(ks); return ks

def rev(cp):
    ks = keys(cp); ks.reverse(); return ks

def near(cp, frac):
    ks = keys(cp)
    for _ in range(int(N * frac)):
        i = rng.randrange(N); j = rng.randrange(N)
        ks[i], ks[j] = ks[j], ks[i]
    return ks

def runs(cp, block):
    ks = keys(cp)
    blocks = [ks[i:i+block] for i in range(0, N, block)]
    rng.shuffle(blocks)
    return [k for b in blocks for k in b]

RAW = {
    "runs8-cp34": runs(34, 8), "runs8-cp40": runs(40, 8),
    "near5-cp40": near(40, 0.05), "near5-cp54": near(54, 0.05),
    "near-cp120": near(120, 0.01), "rev-cp120": rev(120),
    "runs256-cp120": runs(120, 256), "shuf-cp120": shuf(120),
    "runs32-cp54": runs(54, 32), "runs32-cp34": runs(34, 32),
}
Q = "keys|length"
def cpu_run(bp, data):
    p = subprocess.run(["perf", "stat", "-e", "task-clock", "--", bp, Q],
                       input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock", p.stderr)
    return float(m.group(1).decode().replace(",", "")) / 1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]

out = open(HERE + "/price3-58351.jsonl", "w")
for name, ks in RAW.items():
    data = obj(ks)
    pairs = []; shas = set()
    for rep in range(10):
        order = [("radix", RADIX), ("merge", MERGE)] if rep % 2 == 0 else [("merge", MERGE), ("radix", RADIX)]
        got = {}
        for bn, bp in order:
            t, sha = cpu_run(bp, data); got[bn] = t; shas.add(sha)
        if rep > 0:
            pairs.append((got["radix"], got["merge"]))
    ratios = [r / m for r, m in pairs]
    rec = {"shape": name, "ord": orderedness(ks), "eq": len(shas) == 1, "pairs": len(pairs),
           "radix_over_merge_med": round(statistics.median(ratios), 3),
           "sign_radix_faster": sum(1 for r in ratios if r < 1),
           "radix_med": round(statistics.median([r for r, _ in pairs]), 4),
           "merge_med": round(statistics.median([m for _, m in pairs]), 4)}
    out.write(json.dumps(rec) + "\n"); out.flush(); print(rec, flush=True)
print("DONE")

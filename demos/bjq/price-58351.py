import hashlib, json, random, re, statistics, subprocess, sys
HERE = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
RADIX = HERE + "/sajq-asm-radixall-58351"
MERGE = HERE + "/sajq-asm-mergeall-58351"
N = 100000
rng = random.Random(58351)

def keys(cp):
    return ["a" * cp + "%06d" % i for i in range(N)]

def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"

def shuf(cp):
    ks = keys(cp); rng.shuffle(ks); return obj(ks)

def lex(cp):
    return obj(keys(cp))

def rev(cp):
    ks = keys(cp); ks.reverse(); return obj(ks)

def near(cp):
    ks = keys(cp)
    for _ in range(N // 100):
        i = rng.randrange(N); j = rng.randrange(N)
        ks[i], ks[j] = ks[j], ks[i]
    return obj(ks)

def runs(cp, block=64):
    ks = keys(cp)
    blocks = [ks[i:i+block] for i in range(0, N, block)]
    rng.shuffle(blocks)
    return obj([k for b in blocks for k in b])

SHAPES = {
    "shuf-cp8": shuf(8), "shuf-cp12": shuf(12), "shuf-cp18": shuf(18),
    "shuf-cp26": shuf(26), "shuf-cp42": shuf(42), "shuf-cp54": shuf(54),
    "lex-cp26": lex(26), "rev-cp26": rev(26),
    "near-cp26": near(26), "runs64-cp26": runs(26),
    "near-cp12": near(12), "runs64-cp12": runs(12),
}
Q = "keys|length"

def cpu_run(bp, data):
    p = subprocess.run(["perf", "stat", "-e", "task-clock", "--", bp, Q],
                       input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock", p.stderr)
    return float(m.group(1).decode().replace(",", "")) / 1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]

out = open(HERE + "/price-58351.jsonl", "w")
only = sys.argv[1] if len(sys.argv) > 1 else None
for name, data in SHAPES.items():
    if only and name != only:
        continue
    pairs = []; shas = set()
    reps = 3 if only else 10
    for rep in range(reps):
        order = [("radix", RADIX), ("merge", MERGE)] if rep % 2 == 0 else [("merge", MERGE), ("radix", RADIX)]
        got = {}
        for bn, bp in order:
            t, sha = cpu_run(bp, data); got[bn] = t; shas.add(sha)
        if rep > 0:
            pairs.append((got["radix"], got["merge"]))
    ratios = [r / m for r, m in pairs]
    rec = {"shape": name, "eq": len(shas) == 1, "pairs": len(pairs),
           "radix_over_merge_med": round(statistics.median(ratios), 3),
           "sign_radix_faster": sum(1 for r in ratios if r < 1),
           "radix_med": round(statistics.median([r for r, _ in pairs]), 4),
           "merge_med": round(statistics.median([m for _, m in pairs]), 4)}
    out.write(json.dumps(rec) + "\n"); out.flush(); print(rec, flush=True)
print("DONE")

import hashlib, json, random, subprocess
HERE = "/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq"
BINS = [("asm", HERE + "/sajq-asm"), ("llvm", HERE + "/sajq"),
        ("landed", HERE + "/sajq-asm-land58748"),
        ("bjq", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
rng = random.Random(58351)
def run(bp, data, q):
    p = subprocess.run([bp, q], input=data.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12]
def obj(ks):
    return "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(ks)) + "}"
def shapes(n):
    out = {}
    ks = ["k%06d" % i for i in range(n)]; rng.shuffle(ks); out["shuf"] = ks
    ks = ["a" * 26 + "%06d" % i for i in range(n)]; rng.shuffle(ks); out["shufcp26"] = ks
    ks = ["a" * 26 + "%06d" % i for i in range(n)]; ks.reverse(); out["revcp26"] = ks
    ks = ["a" * 54 + "%06d" % i for i in range(n)]
    for _ in range(max(1, n // 20)):
        i = rng.randrange(n); j = rng.randrange(n); ks[i], ks[j] = ks[j], ks[i]
    out["near5cp54"] = ks
    ks = ["a" * 54 + "%06d" % i for i in range(n)]
    bl = [ks[i:i+8] for i in range(0, n, 8)]; rng.shuffle(bl)
    out["runs8cp54"] = [k for b in bl for k in b]
    ks = ["dup%02d" % (i % 50) for i in range(n)]; rng.shuffle(ks); out["dup"] = ks
    ks = [("x" * (i % 37)) + "%03d" % i for i in range(n)]; rng.shuffle(ks); out["mixedlen"] = ks
    return out
cases = []
for n in [0, 1, 2, 3, 511, 512, 513, 4095, 4096, 4097, 5000]:
    for sname, ks in shapes(max(n, 1)).items():
        if n == 0:
            cases.append((sname + "0", "{}", "keys")); continue
        cases.append(("%s-%d" % (sname, n), obj(ks[:n]), "keys"))
        cases.append(("%s-%d" % (sname, n), obj(ks[:n]), "to_entries|length"))
        cases.append(("%s-%d" % (sname, n), obj(ks[:n]), ". == ."))
for n in [5000, 20000]:
    for sname, ks in shapes(n).items():
        cases.append(("%s-%d" % (sname, n), obj(ks), "keys"))
        cases.append(("%s-%d" % (sname, n), obj(ks), "tojson|length"))
cases.append(("prefix", '{"ab":1,"a":2,"abc":3,"abd":4,"aa":5,"b":6}', "keys"))
cases.append(("uni", '{"\\u00e9":1,"e":2,"\\u4e2d":3,"a":4}', "keys"))
cases.append(("arrsort", '[{"k":3},{"k":1},{"k":2}]', "sort_by(.k)"))
cases.append(("arrgrp", '[{"k":1,"v":1},{"k":1,"v":2},{"k":2,"v":3}]', "group_by(.k)"))
cases.append(("arruniq", '[3,1,2,1,3]', "unique"))
cases.append(("minmax", '{"b":1,"a":2}', "[min,max]"))
fails = 0
for name, data, q in cases:
    results = {}
    for bn, bp in BINS:
        results[bn] = run(bp, data, q)
    ref = results["bjq"]
    ok = all(results[bn] == ref for bn in ("asm", "llvm", "landed"))
    if not ok:
        fails += 1
        print("FAIL", name, q, results, flush=True)
print("GATE cases=%d fails=%d" % (len(cases), fails))

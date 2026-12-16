import json, statistics
rows = [json.loads(l) for l in open("/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/price-57858.jsonl")]
cells = []
for r in rows:
    if r["cell"] not in cells: cells.append(r["cell"])
for c in cells:
    by = {}
    for r in rows:
        if r["cell"] == c: by.setdefault(r["rep"], {})[r["arm"]] = r["dt"]
    reps = sorted(by)
    def paired(a):
        return [by[i][a] / by[i]["prev"] for i in reps]
    def mins(a):
        return min(by[i][a] for i in reps)
    p24, p64, pn = paired("cap24"), paired("cap64"), paired("prevcopy")
    print("%s reps=%d sign cap24>prev %d/%d cap64>prev %d/%d noise>1 %d/%d | minratio cap24/prev %.3f cap64/prev %.3f noise %.3f | paired med cap24 %.3f cap64 %.3f noise %.3f" % (
        c, len(reps), sum(1 for x in p24 if x > 1), len(reps), sum(1 for x in p64 if x > 1), len(reps), sum(1 for x in pn if x > 1), len(reps),
        mins("cap24") / mins("prev"), mins("cap64") / mins("prev"), mins("prevcopy") / mins("prev"),
        statistics.median(p24), statistics.median(p64), statistics.median(pn)))
rows2 = [json.loads(l) for l in open("/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/price-57858-cpu.jsonl")]
for c in ("cp32-shuf", "cp17-shuf"):
    by = {}
    for r in rows2:
        if r["cell"] == c: by.setdefault(r["rep"], {})[r["arm"]] = r
    reps = sorted(by)
    def pc(a): return [by[i][a]["cpu_ms"] / by[i]["prev"]["cpu_ms"] for i in reps]
    def pw(a): return [by[i][a]["dt"] / by[i]["prev"]["dt"] for i in reps]
    print("CPU %s sign cpu cap24>prev %d/%d cap64>prev %d/%d noise>1 %d/%d | cpu paired range cap24 %.3f-%.3f cap64 %.3f-%.3f noise %.3f-%.3f | wall paired range cap24 %.3f-%.3f" % (
        c, sum(1 for x in pc("cap24") if x > 1), len(reps), sum(1 for x in pc("cap64") if x > 1), len(reps), sum(1 for x in pc("prevcopy") if x > 1), len(reps),
        min(pc("cap24")), max(pc("cap24")), min(pc("cap64")), max(pc("cap64")), min(pc("prevcopy")), max(pc("prevcopy")),
        min(pw("cap24")), max(pw("cap24"))))

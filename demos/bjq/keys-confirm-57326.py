import subprocess, time, json, hashlib, random, statistics
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS=[("llvm",SAJQ),("asm",ASM),("bjq",BJQ)]
def keys_for(n,order):
    if order=="numorder": return [f"k{i}" for i in range(n)]
    if order=="lexsorted": return sorted(f"k{i}" for i in range(n))
    if order=="shuffled":
        ks=[f"k{i}" for i in range(n)]; random.Random(57326).shuffle(ks); return ks
    if order=="commonprefix": return [f"commonprefix_aaaaaaaaaaaaaaaa_{i:06d}" for i in range(n)]
# interleaved round-robin reps to share load window across bins
for n in (50000,100000):
    for order in ("numorder","lexsorted","shuffled","commonprefix"):
        inp=json.dumps({k:i for i,k in enumerate(keys_for(n,order))}).encode()
        for q in ("length","keys_unsorted|length","keys|length","keys"):
            times={name:[] for name,_ in BINS}; shas={}
            for rep in range(7):
                for name,b in BINS:
                    t=time.perf_counter()
                    p=subprocess.run([b,q],input=inp,capture_output=True,timeout=180)
                    dt=time.perf_counter()-t
                    if rep>0: times[name].append(dt)
                    shas[name]=hashlib.sha256(p.stdout).hexdigest()[:12]
            eq=len(set(shas.values()))==1
            for name,_ in BINS:
                ts=times[name]
                print(f"CONF n={n} order={order} q={q} bin={name} min={min(ts):.4f} med={statistics.median(ts):.4f} out_eq={eq}",flush=True)
print("CONFIRM57326_DONE")

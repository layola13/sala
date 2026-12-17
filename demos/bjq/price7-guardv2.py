import subprocess, json, random, time, statistics
NEW="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
LAND="/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq/sajq-asm-land10b1f2e"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def wall(b,q,inp):
    t=time.perf_counter()
    r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout
def runs_keys(runlen, cp, n):
    keys=[]
    base=["p"*cp+"%06d"%i for i in range(n)]
    for s in range(0,n,runlen):
        keys.extend(base[s:s+runlen])
    # runs shape: sorted runs of runlen, run order shuffled
    chunks=[base[s:s+runlen] for s in range(0,n,runlen)]
    random.Random(11).shuffle(chunks)
    return [k for c in chunks for k in c]
def cell(name, keys):
    obj={k:i for i,k in enumerate(keys)}
    inp=json.dumps(obj); q="keys|length"
    pairs=[]; eq=True
    for i in range(10):
        t1,o1=wall(NEW,q,inp); t2,o2=wall(LAND,q,inp)
        pairs.append((t1,t2)); eq=eq and o1==o2
    ratios=[a/b for a,b in pairs]; sign=sum(1 for a,b in pairs if a<b)
    print({'shape':name,'eq':eq,'new_over_land':round(statistics.median(ratios),3),'sign_new_wins':sign},flush=True)
cell("runs8-cp54", runs_keys(8,54,100000))
cell("runs16-cp54", runs_keys(16,54,100000))
cell("runs32-cp54", runs_keys(32,54,100000))
cell("runs64-cp54", runs_keys(64,54,100000))
cell("runs32-cp120", runs_keys(32,120,100000))
cell("runs64-cp26", runs_keys(64,26,100000))
k=["p"*26+"%06d"%i for i in range(5000)]; random.Random(7).shuffle(k); cell("shuf-cp26-n5000",k)
k=["p"*54+"%06d"%i for i in range(16384)]; random.Random(7).shuffle(k); cell("shuf-cp54-n16384",k)
k=["p"*54+"%06d"%i for i in range(100000)]; random.Random(7).shuffle(k); cell("shuf-cp54-n100000",k)
print("DONE7")

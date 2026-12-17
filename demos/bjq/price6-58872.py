import subprocess, json, random, time, statistics
FRADIX="/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq/sajq-asm-fradix"
FMERGE="/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq/sajq-asm-fmerge"
def wall(b,q,inp):
    t=time.perf_counter()
    r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout
def cell(name, keys):
    obj={k:i for i,k in enumerate(keys)}
    inp=json.dumps(obj)
    q="keys|length"
    pairs=[]
    eq=True
    for i in range(10):
        t1,o1=wall(FRADIX,q,inp); t2,o2=wall(FMERGE,q,inp)
        pairs.append((t1,t2)); eq = eq and o1==o2
    ratios=[a/b for a,b in pairs]
    sign=sum(1 for a,b in pairs if a<b)
    print({'shape':name,'eq':eq,'fradix_over_fmerge':round(statistics.median(ratios),3),'sign_radix_wins':sign},flush=True)
for pc in (5000,20000,50000,100000):
    keys=["p"*26+"%06d"%i for i in range(pc)]
    random.Random(7).shuffle(keys)
    cell("shuf-cp26-n%d"%pc, keys)
for pc in (16384,32768,65536,100000):
    keys=["p"*54+"%06d"%i for i in range(pc)]
    random.Random(7).shuffle(keys)
    cell("shuf-cp54-n%d"%pc, keys)
print("DONE6")

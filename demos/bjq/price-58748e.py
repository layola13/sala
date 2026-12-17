import subprocess, json, random, time
NEW="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
PRE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm-pre58748"
def wall(b, inp):
    t=time.perf_counter()
    r=subprocess.run([b,"keys|length"],input=inp.encode(),capture_output=True,timeout=300)
    return time.perf_counter()-t, r.stdout
def cell(name, obj):
    inp=json.dumps(obj)
    ratios=[]; eq=True
    for i in range(16):
        if i%2==0: a,oa=wall(NEW,inp); m,om=wall(PRE,inp)
        else: m,om=wall(PRE,inp); a,oa=wall(NEW,inp)
        if oa!=om: eq=False
        ratios.append(a/m)
    ratios.sort()
    print({'shape':name,'eq':eq,'new_over_pre_med':round(ratios[len(ratios)//2],3),'sign_new_faster':sum(1 for r in ratios if r<1)}, flush=True)
def shufcp(n,cp):
    ks=[("p"*cp+"%05d"%i) for i in range(n)]; random.Random(7).shuffle(ks)
    return {k:i for i,k in enumerate(ks)}
def runsrev(n,runlen,cp):
    base=[("p"*cp+"%05d"%i) for i in range(n)]; ks=[]
    for s in range(0,n,runlen): ks.extend(reversed(base[s:s+runlen]))
    return {k:i for i,k in enumerate(ks)}
def near1(n,cp):
    ks=[("p"*cp+"%05d"%i) for i in range(n)]
    for i in range(0,n-1,97): ks[i],ks[i+1]=ks[i+1],ks[i]
    return {k:i for i,k in enumerate(ks)}
cell("shuf-cp26-n50000", shufcp(50000,21))
cell("shuf-cp54-n50000", shufcp(50000,49))
cell("runs64rev-cp26-n200000", runsrev(200000,64,21))
cell("near1-cp26-n50000", near1(50000,21))
print("DONE")

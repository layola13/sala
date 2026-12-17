import subprocess, json, random, statistics, time
CUR="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
MAIN="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm-main58648"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def cpu(b, inp):
    r=subprocess.run(["/usr/bin/time","-f","%U",b,"keys|length"],input=inp.encode(),capture_output=True,timeout=300)
    return float(r.stderr.decode().strip().splitlines()[-1]), r.stdout
def cell(name, obj):
    inp=json.dumps(obj)
    ratios=[]; eq=True
    for i in range(12):
        a,oa=cpu(CUR,inp); m,om=cpu(MAIN,inp)
        if oa!=om: eq=False
        if m>0: ratios.append(a/m)
    ratios.sort()
    med=ratios[len(ratios)//2]
    faster=sum(1 for r in ratios if r<1)
    print({'shape':name,'eq':eq,'pairs':len(ratios),'cur_over_main_med':round(med,3),'sign_cur_faster':faster}, flush=True)
def shufcp(n, cp, seed=7):
    ks=[("p"*cp+"%05d"%i) for i in range(n)]; random.Random(seed).shuffle(ks)
    return {k:i for i,k in enumerate(ks)}
def runs(n, runlen, cp):
    ks=[]
    base=[("p"*cp+"%05d"%i) for i in range(n)]
    for s in range(0,n,runlen):
        chunk=base[s:s+runlen]; ks.extend(reversed(chunk))
    return {k:i for i,k in enumerate(ks)}
def mixedlen(n):
    ks=[]
    for i in range(n):
        L=[3,7,16,26,40][i%5]
        ks.append(("k%05d"%i).ljust(L,"x"))
    random.Random(3).shuffle(ks)
    return {k:i for i,k in enumerate(ks)}
cell("shuf-cp26-n5000", shufcp(5000,21))
cell("shuf-cp26-n20000", shufcp(20000,21))
cell("shuf-cp26-n50000", shufcp(50000,21))
cell("mixedlen-n5000", mixedlen(5000))
cell("mixedlen-n20000", mixedlen(20000))
cell("mixedlen-n50000", mixedlen(50000))
cell("runs64-cp26-n20000", runs(20000,64,21))
cell("runs64-cp26-n50000", runs(50000,64,21))
cell("runs64-cp26-n5000", runs(5000,64,21))
print("DONE")

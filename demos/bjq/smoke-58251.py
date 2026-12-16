import hashlib, json, random, subprocess
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BINS=[("asm",HERE+"/sajq-asm"),("llvm",HERE+"/sajq"),("prev",HERE+"/sajq-asm-prev-58251"),("bjq","/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
rng=random.Random(58251)
def run(bp,data,q):
    p=subprocess.run([bp,q],input=data.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12]
cases=[]
for n in [0,1,2,3,15,16,17,31,32,33,63,64,100,257,1000]:
    ks=["k%04d"%i for i in range(n)]; rng.shuffle(ks)
    cases.append(("shuf%d"%n, "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks))+"}", "keys"))
    ks2=["abcdefgh%04d"%i for i in range(n)]; rng.shuffle(ks2)
    cases.append(("cp12_%d"%n, "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks2))+"}", "keys"))
    ks3=["k%04d"%i for i in range(n)]; ks3.reverse()
    cases.append(("rev%d"%n, "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks3))+"}", "keys|length"))
    ks4=["k%04d"%i for i in range(n)]
    if n>3: ks4[1],ks4[2]=ks4[2],ks4[1]
    cases.append(("oneinv%d"%n, "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks4))+"}", "keys"))
# equal-prefix / prefix-of-other / NUL-ish via unicode escapes
cases.append(("prefix", '{"ab":1,"a":2,"abc":3,"abd":4,"aa":5,"b":6}', "keys"))
cases.append(("eqcmp", '{"b":1,"a":2}', ". == {\"a\":2,\"b\":1}"))
cases.append(("eqcmp2", '{"b":1,"a":2}', ". == {\"a\":2,\"b\":9}"))
fails=0
for name,data,q in cases:
    res={}
    for bn,bp in BINS: res[bn]=run(bp,data,q)
    ok = len(set(res.values()))==1
    if not ok:
        fails+=1; print("FAIL",name,q,res)
print("SMOKE cases=%d fails=%d"%(len(cases),fails))

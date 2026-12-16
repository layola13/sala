#!/usr/bin/env python3
import subprocess, hashlib, json
GT="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS={"llvm":"/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq","asm":"/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"}
CAP=2097152
def d(n):
    p="1234567890"*(n//10+1); return p[:n-5]+"12345"
GI=d(CAP+1)
CELLS=[
 ("zeros-lead-giant-id",[],".","0."+"0"*(CAP+1)+"1"),
 ("zeros-lead-giant-tostring",[],"tostring","0."+"0"*(CAP+1)+"1"),
 ("zeros-only-giant",[],".","0."+"0"*(CAP+1)),
 ("trailzeros-giant",[],".","1"+"0"*(CAP+1)),
 ("nested-array-tostring",[],"[.,.]|tostring",GI),
 ("deep-obj-print",["-c"],'{"a":[{"b":.}]}',GI),
 ("giant-exp-frac",[],".","1."+"0"*(CAP+1)+"1e10"),
 ("giant-neg-exp",[],".",d(CAP+1)+"e-2097153"),
]
def run(b,args,f,inp):
    p=subprocess.run([b]+args+[f],input=inp.encode(),capture_output=True,timeout=120)
    return p.returncode,p.stdout,p.stderr
def ne(b,bp):
    s=b.decode("utf-8","replace")
    for t in (bp,bp.split("/")[-1],"sajq","bjq"): s=s.replace(t,"PROG")
    return s
def fd(a,b):
    n=min(len(a),len(b))
    for i in range(n):
        if a[i]!=b[i]: return i
    return n if len(a)!=len(b) else -1
rows=[]
for name,args,f,inp in CELLS:
    grc,gout,gerr=run(GT,args,f,inp)
    r={"cell":name,"gt_rc":grc,"gt_len":len(gout)}
    for bk,bp in BINS.items():
        rc,out,err=run(bp,args,f,inp)
        m=(rc==grc and out==gout and ne(err,bp)==ne(gerr,GT))
        r[bk]={"rc":rc,"len":len(out),"fd":fd(out,gout),"match":m,"err":ne(err,bp)[:100]}
    rows.append(r)
    print(name,"gt",grc,len(gout),"llvm",r["llvm"]["rc"],r["llvm"]["len"],r["llvm"]["fd"],"M" if r["llvm"]["match"] else "DIFF","asm",r["asm"]["rc"],r["asm"]["len"],r["asm"]["fd"],"M" if r["asm"]["match"] else "DIFF",flush=True)
json.dump(rows,open("/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sercap-counter-20261215.json","w"),indent=1)
nm=sum(1 for r in rows if r["llvm"]["match"] and r["asm"]["match"])
print("TOTAL",len(rows),"MATCH",nm,"DIFF",len(rows)-nm)

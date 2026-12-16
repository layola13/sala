import hashlib, json, random, re, statistics, subprocess
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
NEW=HERE+"/sajq-asm"; PREV=HERE+"/sajq-asm-prev-58116"
N=100000
rng=random.Random(58116)
def obj_num():
    ks=["k%06d"%i for i in range(N)]; rng.shuffle(ks)
    return "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks))+"}"
def obj_str():
    ks=["k%06d"%i for i in range(N)]; rng.shuffle(ks)
    return "{"+",".join('"%s":"v%06d"'%(k,i) for i,k in enumerate(ks))+"}"
def arr_str(): return "["+",".join('"s%06d"'%i for i in range(N))+"]"
def arr_obj(): return "["+",".join('{"a":%d,"b":"x%d","c":[1,2]}'%(i,i) for i in range(N//2))+"]"
def arr_nested(): return "["+",".join("[%d,%d,%d]"%(i,i,i) for i in range(N//3))+"]"
SHAPES={"obj_num":(obj_num,"length"),"obj_num_keys":(obj_num,"keys|length"),"obj_str":(obj_str,"length"),"arr_str":(arr_str,"length"),"arr_obj":(arr_obj,"length"),"arr_nested":(arr_nested,"length")}
def cpu_run(bp,data,q):
    p=subprocess.run(["perf","stat","-e","task-clock","--",bp,q],input=data.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    m=re.search(rb"([\d,]+\.\d+)\s+msec\s+task-clock",p.stderr)
    return float(m.group(1).decode().replace(",",""))/1000.0, hashlib.sha256(p.stdout).hexdigest()[:12]
out=open(HERE+"/cpu-58116.jsonl","w")
for name,(gen,q) in SHAPES.items():
    data=gen()
    pairs=[]; shas=set()
    for rep in range(16):
        order=[("new",NEW),("prev",PREV)] if rep%2==0 else [("prev",PREV),("new",NEW)]
        got={}
        for bn,bp in order:
            t,sha=cpu_run(bp,data,q); got[bn]=t; shas.add(sha)
        if rep>0: pairs.append((got["new"],got["prev"]))
    ratios=[n/p for n,p in pairs]
    rec={"shape":name,"q":q,"eq":len(shas)==1,"pairs":len(pairs),
         "paired_med":round(statistics.median(ratios),3),
         "sign_new_faster":sum(1 for r in ratios if r<1),
         "new_med":round(statistics.median([n for n,_ in pairs]),4),
         "prev_med":round(statistics.median([p for _,p in pairs]),4),
         "q25":round(sorted(ratios)[len(ratios)//4],3),"q75":round(sorted(ratios)[3*len(ratios)//4],3)}
    out.write(json.dumps(rec)+"\n"); out.flush(); print(rec,flush=True)
print("DONE")

import hashlib, json, random, subprocess, time
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BINS=[("new",HERE+"/sajq-asm"),("prev",HERE+"/sajq-asm-prev-58116"),("llvm",HERE+"/sajq"),("bjq","/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
N=100000
rng=random.Random(58116)
def obj_num():
    ks=["k%06d"%i for i in range(N)]; rng.shuffle(ks)
    return "{"+",".join('"%s":%d'%(k,i) for i,k in enumerate(ks))+"}"
def obj_str():
    ks=["k%06d"%i for i in range(N)]; rng.shuffle(ks)
    return "{"+",".join('"%s":"v%06d"'%(k,i) for i,k in enumerate(ks))+"}"
def arr_num(): return "["+",".join(str(i) for i in range(N))+"]"
def arr_str(): return "["+",".join('"s%06d"'%i for i in range(N))+"]"
def arr_obj(): return "["+",".join('{"a":%d,"b":"x%d","c":[1,2]}'%(i,i) for i in range(N//2))+"]"
def arr_nested(): return "["+",".join("[%d,%d,%d]"%(i,i,i) for i in range(N//3))+"]"
def esc_str(): return "["+",".join('"a\\u00e9b\\n%06d"'%i for i in range(N//2))+"]"
def ws_obj():
    ks=["k%06d"%i for i in range(N//2)]
    return "{\n  "+",\n  ".join('"%s" : %d'%(k,i) for i,k in enumerate(ks))+"\n}"
SHAPES={"obj_num":obj_num,"obj_str":obj_str,"arr_num":arr_num,"arr_str":arr_str,"arr_obj":arr_obj,"arr_nested":arr_nested,"esc_str":esc_str,"ws_obj":ws_obj}
def run(bp,data,q):
    t0=time.perf_counter()
    p=subprocess.run([bp,q],input=data.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return time.perf_counter()-t0, hashlib.sha256(p.stdout).hexdigest()[:12]
out=open(HERE+"/reprice-58116.jsonl","w")
for name,gen in SHAPES.items():
    data=gen()
    qs=("length","keys|length") if (name.startswith("obj") or name=="ws_obj") else ("length",)
    for q in qs:
        ts={n:[] for n,_ in BINS}; shas={}
        for rep in range(7):
            order=BINS if rep%2==0 else list(reversed(BINS))
            for bn,bp in order:
                dt,sha=run(bp,data,q)
                if rep>0: ts[bn].append(dt)
                shas.setdefault(bn,set()).add(sha)
        eq=len(set(next(iter(v)) for v in shas.values()))==1
        rec={"shape":name,"q":q,"eq":eq,"min":{k:round(min(v),4) for k,v in ts.items()},
             "med":{k:round(sorted(v)[len(v)//2],4) for k,v in ts.items()}}
        rec["new_prev_min"]=round(rec["min"]["new"]/rec["min"]["prev"],3)
        rec["new_prev_med"]=round(rec["med"]["new"]/rec["med"]["prev"],3)
        rec["new_llvm"]=round(rec["min"]["new"]/rec["min"]["llvm"],2)
        rec["new_bjq"]=round(rec["min"]["new"]/rec["min"]["bjq"],2)
        out.write(json.dumps(rec)+"\n"); out.flush(); print(rec,flush=True)
print("DONE")

import subprocess, time, json, hashlib, random, sys
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS=[("llvm",SAJQ),("asm",ASM),("bjq",BJQ)]
def run(b,f,inp,reps,to=180):
    ts=[]; sha=None; rc=None
    for r in range(reps+1):
        t=time.perf_counter()
        try:
            p=subprocess.run([b,f],input=inp,capture_output=True,timeout=to)
            dt=time.perf_counter()-t
        except subprocess.TimeoutExpired:
            return None,None,None
        if r==0: continue
        ts.append(dt); sha=hashlib.sha256(p.stdout).hexdigest()[:12]; rc=p.returncode
    return min(ts),sha,rc
def keys_for(n,order):
    if order=="numorder": return [f"k{i}" for i in range(n)]
    if order=="lexsorted": return sorted(f"k{i}" for i in range(n))
    if order=="lexreversed": return sorted((f"k{i}" for i in range(n)),reverse=True)
    if order=="shuffled":
        ks=[f"k{i}" for i in range(n)]; random.Random(57326).shuffle(ks); return ks
    if order=="commonprefix": return [f"commonprefix_aaaaaaaaaaaaaaaa_{i:06d}" for i in range(n)]
    if order=="longkey": return [f"k{i:06d}_"+"x"*40 for i in range(n)]
    raise ValueError(order)
QUERIES=["length","keys_unsorted|length","keys|length","keys_unsorted","keys","."]
results={}
for n in (5000,20000,50000,100000):
    reps=5 if n<=20000 else 3
    for order in ("numorder","lexsorted","lexreversed","shuffled","commonprefix"):
        ks=keys_for(n,order)
        inp=json.dumps({k:i for i,k in enumerate(ks)}).encode()
        for q in QUERIES:
            shas={}
            for name,b in BINS:
                t,sha,rc=run(b,q,inp,reps)
                shas[name]=sha
                results[(n,order,q,name)]=t
                print(f"n={n} order={order} q={q} bin={name} t={None if t is None else round(t,4)} sha={sha} rc={rc}",flush=True)
            eq=len(set(shas.values()))==1
            print(f"  EQ n={n} order={order} q={q} out_eq={eq} shas={shas}",flush=True)
# string-array sort reference (generic sort engine vs keys pair sort)
for n in (50000,100000):
    for order in ("lexreversed","shuffled"):
        inp=json.dumps(keys_for(n,order)).encode()
        for q in ("length","sort|length","sort"):
            shas={}
            for name,b in BINS:
                t,sha,rc=run(b,q,inp,3)
                shas[name]=sha
                print(f"STRARR n={n} order={order} q={q} bin={name} t={None if t is None else round(t,4)} sha={sha} rc={rc}",flush=True)
            print(f"  EQ strarr n={n} order={order} q={q} out_eq={len(set(shas.values()))==1}",flush=True)
# decomposition summary for asm and llvm at each n/order
print("DECOMP bin n order parse(length) unsorted_delta sort_delta print_delta(keys-keys|length) total_keys")
for n in (5000,20000,50000,100000):
    for order in ("numorder","lexsorted","lexreversed","shuffled","commonprefix"):
        for name in ("llvm","asm","bjq"):
            L=results.get((n,order,"length",name)); U=results.get((n,order,"keys_unsorted|length",name))
            K=results.get((n,order,"keys|length",name)); KF=results.get((n,order,"keys",name))
            if None in (L,U,K,KF): continue
            print(f"DECOMP {name} n={n} {order} parse={L:.4f} unsorted_delta={U-L:.4f} sort_delta={K-U:.4f} print_delta={KF-K:.4f} total_keys={KF:.4f} sort_share_of_keyslen={(K-U)/K*100:.1f}%",flush=True)
print("PRICE57326_DONE")

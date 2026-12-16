import subprocess, time, json
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,f,inp,to=120):
    ts=[]
    for _ in range(3):
        t=time.perf_counter()
        try:
            r=subprocess.run([b,f],input=inp.encode(),capture_output=True,timeout=to)
            ts.append(time.perf_counter()-t)
        except subprocess.TimeoutExpired:
            return None
    return min(ts)
for n in (1000,5000,20000,50000):
    obj={f"k{i}":i for i in range(n)}
    inp=json.dumps(obj)
    for f in ("length","keys|length","keys_unsorted|length"):
        tl=run(SAJQ,f,inp); tb=run(BJQ,f,inp)
        print(f"n={n} {f} llvm={tl if tl is None else round(tl,4)} bjq={tb if tb is None else round(tb,4)}",flush=True)
for n in (1000,5000):
    obj={f"k{i}":i for i in range(n)}
    inp=json.dumps(obj)
    for f in ("length","keys|length","keys_unsorted|length"):
        ta=run(ASM,f,inp); tb=run(BJQ,f,inp)
        print(f"n={n} {f} asm={ta if ta is None else round(ta,4)} bjq={tb if tb is None else round(tb,4)}",flush=True)
# sort of plain string array, to separate sort cost
for n in (5000,50000):
    inp=json.dumps([f"k{i}" for i in range(n)])
    tl=run(SAJQ,"sort|length",inp); tb=run(BJQ,"sort|length",inp)
    print(f"strarr n={n} sort|length llvm={tl if tl is None else round(tl,4)} bjq={tb if tb is None else round(tb,4)}",flush=True)
print("PRICE_DONE")

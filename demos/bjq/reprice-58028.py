import subprocess, json, time, statistics
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,inp):
    t=time.perf_counter()
    r=subprocess.run([b,"keys|length"],input=inp.encode(),capture_output=True,timeout=300)
    return time.perf_counter()-t, r.stdout
def cell(name, obj):
    inp=json.dumps(obj)
    ta=[]; tb=[]
    for i in range(9):
        x,oa=run(ASM,inp); ta.append(x)
        y,ob=run(BJQ,inp); tb.append(y)
        assert oa==ob, name
    print(f"{name} asm_min={min(ta):.4f} asm_med={statistics.median(ta):.4f} bjq_min={min(tb):.4f} ratio_min={min(ta)/min(tb):.3f} out_eq=True", flush=True)
cell("lexsorted-50k", {f"k{i:05d}":i for i in range(50000)})
cell("lexsorted-100k", {f"k{i:06d}":i for i in range(100000)})
import random
ks=[f"k{i:05d}" for i in range(50000)]; random.Random(7).shuffle(ks)
cell("shuffled-50k", {k:i for i,k in enumerate(ks)})
cell("numorder-50k", {f"k{i}":i for i in range(50000)})
cell("commonprefix-sorted-50k", {("p"*32+"%05d"%i):i for i in range(50000)})
print("REPRICE58028_DONE")

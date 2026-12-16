import subprocess, time, json, os, statistics
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
arr=list(range(200000))
obj={f"k{i}":i for i in range(50000)}
deep={"a":{"b":{"c":{"d":list(range(1000))}}}}
strs=["hello world foo bar baz"]*20000
cells=[
 ("identity-arr200k", ".", json.dumps(arr)),
 ("add-arr200k", "add", json.dumps(arr)),
 ("map-select", "map(select(.%3==0))|length", json.dumps(arr)),
 ("sort-arr", "sort|length", json.dumps(arr[::-1])),
 ("keys-obj50k", "keys|length", json.dumps(obj)),
 ("tojson-deep", "tojson|length", json.dumps(deep)),
 ("str-ops", "map(ascii_upcase)|length", json.dumps(strs)),
 ("groupby", "group_by(.%10)|map(length)", json.dumps(arr)),
]
def run(binpath, filt, inp):
    ts=[]
    out=None
    for _ in range(5):
        t=time.perf_counter()
        r=subprocess.run([binpath,filt],input=inp.encode(),capture_output=True,timeout=300)
        ts.append(time.perf_counter()-t)
        out=r.stdout
    return min(ts), out
print("cell sajq_llvm sajq_asm bjq ratio_llvm ratio_asm out_eq")
for name,filt,inp in cells:
    tl,ol=run(SAJQ,filt,inp)
    ta,oa=run(ASM,filt,inp)
    tb,ob=run(BJQ,filt,inp)
    eq = (ol==ob) and (oa==ob)
    print(f"{name} {tl:.4f} {ta:.4f} {tb:.4f} {tl/tb:.3f} {ta/tb:.3f} {eq}", flush=True)
print("BENCH_DONE")

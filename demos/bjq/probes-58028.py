import subprocess, json
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,f,inp):
    r=subprocess.run([b,f],input=inp.encode(),capture_output=True,timeout=300)
    return r.returncode, r.stdout
fails=0; total=0
def cell(name, obj, filt="keys"):
    global fails,total
    total+=1
    inp=json.dumps(obj)
    rcl,ol=run(SAJQ,filt,inp); rca,oa=run(ASM,filt,inp); rcb,ob=run(BJQ,filt,inp)
    if not (ol==ob and oa==ob and rcl==rcb and rca==rcb):
        fails+=1; print("FAIL",name, rcl,rca,rcb, flush=True)
# presorted inputs (early-exit path)
cell("sorted-600", {f"k{i:04d}":i for i in range(600)})
cell("sorted-600-len", {f"k{i:04d}":i for i in range(600)}, "keys|length")
cell("sorted-50000", {f"k{i:05d}":i for i in range(50000)}, "keys|length")
cell("sorted-desc-input", {f"k{i:04d}":i for i in range(600,0,-1)})
cell("nearly-sorted", {**{f"k{i:04d}":i for i in range(600)}, "k0000x":1})
cell("sorted-dupvals", {f"k{i:04d}":0 for i in range(600)})
cell("sorted-longprefix", {("p"*32+"%04d"%i):i for i in range(600)})
cell("sorted-longprefix-desc", {("p"*32+"%04d"%i):i for i in range(600,0,-1)})
cell("sorted-nul", {f"k{i:04d}\u0000":i for i in range(600)})
cell("sorted-unicode", {f"é{i:04d}":i for i in range(600)})
cell("empty", {})
cell("single", {"a":1})
cell("two-sorted", {"a":1,"b":2})
cell("two-reversed", {"b":2,"a":1})
cell("sorted-len17", {("k%05d"%i).ljust(17,"x"):i for i in range(600)})
cell("sorted-len24", {("k%05d"%i).ljust(24,"x"):i for i in range(600)})
cell("sorted-len65", {("k%05d"%i).ljust(65,"x"):i for i in range(600)})
# stability: equal keys impossible in JSON objects; check sort builtin paths too
cell("sort-sorted-arr", list(range(2000)), "sort")
cell("sort-reversed-arr", list(range(2000,0,-1)), "sort")
cell("sort-strings-sorted", [f"s{i:04d}" for i in range(2000)], "sort")
print(f"PROBES58028 total={total} fails={fails}")

import subprocess, json, random, time
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def wall(b, q, inp):
    t=time.perf_counter()
    r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout
def cell(name, q, inp):
    res={}
    for nm,b in [("llvm",LLVM),("asm",ASM),("bjq",BJQ)]:
        ts=[]; out=None
        for i in range(7):
            t,o=wall(b,q,inp); ts.append(t); out=o
        res[nm]=(min(ts),out)
    eq = res["llvm"][1]==res["bjq"][1]==res["asm"][1]
    print({'cell':name,'eq':eq,'llvm_over_bjq':round(res["llvm"][0]/res["bjq"][0],3),'asm_over_bjq':round(res["asm"][0]/res["bjq"][0],3),'llvm_s':round(res["llvm"][0],4),'asm_s':round(res["asm"][0],4),'bjq_s':round(res["bjq"][0],4)}, flush=True)
arr=json.dumps(list(range(200000)))
objs=json.dumps([{"a":i,"b":i*2,"c":"x"*10} for i in range(50000)])
obj5k=json.dumps({("k%05d"%i):i for i in range(50000)})
deep=json.dumps({"a":{"b":{"c":{"d":[1,2,3,{"e":"f"}]}}}})
strs=json.dumps(["hello world %d"%i for i in range(50000)])
cell("identity-arr",".",arr)
cell("add-arr","add",arr)
cell("map-select","[.[] | select(.a > 25000)]",objs)
cell("sort-obj","sort_by(.b)",objs)
cell("keys-obj50k","keys|length",obj5k)
cell("tojson-deep","tojson",deep*50)
cell("str-ops","[.[] | ascii_upcase]",strs)
cell("groupby","group_by(.a % 100) | length",objs)
print("DONE")

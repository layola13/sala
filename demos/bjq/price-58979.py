import subprocess, json, time
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def wall(b,q,inp):
    t=time.perf_counter()
    r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout
def cell(name,q,inp):
    res={}
    for nm,b in [("llvm",LLVM),("asm",ASM),("bjq",BJQ)]:
        ts=[]; out=None
        for i in range(9):
            t,o=wall(b,q,inp); ts.append(t); out=o
        res[nm]=(min(ts),out)
    eq=res["llvm"][1]==res["bjq"][1]==res["asm"][1]
    print({'cell':name,'eq':eq,'llvm_over_bjq':round(res["llvm"][0]/res["bjq"][0],3),'asm_over_bjq':round(res["asm"][0]/res["bjq"][0],3),'llvm_s':round(res["llvm"][0],4),'asm_s':round(res["asm"][0],4),'bjq_s':round(res["bjq"][0],4)},flush=True)
ints=json.dumps(list(range(200000)))
floats=json.dumps([i*0.5 for i in range(200000)])
big=json.dumps([i*123456789 for i in range(200000)])
cell("len-ints","length",ints)
cell("len-floats","length",floats)
cell("len-bigints","length",big)
cell("first-ints",".[0]",ints)
cell("sum-ints","add",ints)
cell("id-ints",".",ints)
print("DONE")

import subprocess, json, time
T="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def wall(b,q,inp):
    t=time.perf_counter(); r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout, r.returncode
N=200000
ints=json.dumps(list(range(N))); fdec=json.dumps([i/3.0 for i in range(N)])
fexp="["+",".join("%d.%06de%d"%(i%1000,(i*37)%1000000,(i%41)-20) for i in range(N))+"]"
flong="["+",".join("0.%017d"%((i*1234567)%(10**17)) for i in range(N))+"]"
cells=[("mapadd-floats-dec","map(.+1)",fdec),("mapadd-ints","map(.+1)",ints),("sum-floats-dec","add",fdec),("len-floats-exp","length",fexp),("sum-ints","add",ints),("len-floats-longfrac","length",flong)]
for name,q,inp in cells:
    res={}; outs={}
    for nm,b in [("new-llvm",T+"/sajq"),("pre-llvm",T+"/sajq-prefloat"),("new-asm",T+"/sajq-asm"),("pre-asm",T+"/sajq-asm-prefloat"),("bjq",BJQ)]:
        ts=[]
        for i in range(5):
            t,o,c=wall(b,q,inp); ts.append(t); outs[nm]=o
        res[nm]=round(min(ts),4)
    eq=len(set(outs.values()))==1
    print(name, res, "eq=",eq, "llvm_new/pre=", round(res["new-llvm"]/res["pre-llvm"],3), "asm_new/pre=", round(res["new-asm"]/res["pre-asm"],3), flush=True)
print("PAIR_DONE",flush=True)

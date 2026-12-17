import subprocess, json, time, sys, random
T="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
LLVM=T+"/sajq"; ASM=T+"/sajq-asm"; BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
OUT="/tmp/price-59199-new.jsonl"
open(OUT,"w").close()
def wall(b,q,inp):
    t=time.perf_counter(); r=subprocess.run([b,q],input=inp.encode(),capture_output=True,timeout=600)
    return time.perf_counter()-t, r.stdout, r.returncode
def cell(name,q,inp):
    res={}
    for nm,b in [("llvm",LLVM),("asm",ASM),("bjq",BJQ)]:
        ts=[]
        for i in range(9):
            t,o,c=wall(b,q,inp); ts.append(t); out=o; rc=c
        res[nm]=(min(ts),out,rc)
    eq=res["llvm"][1]==res["bjq"][1]==res["asm"][1] and res["llvm"][2]==res["bjq"][2]==res["asm"][2]
    row={'cell':name,'eq':eq,'llvm_over_bjq':round(res["llvm"][0]/res["bjq"][0],3),'asm_over_bjq':round(res["asm"][0]/res["bjq"][0],3),'llvm_s':round(res["llvm"][0],4),'asm_s':round(res["asm"][0],4),'bjq_s':round(res["bjq"][0],4)}
    print(row,flush=True)
    with open(OUT,"a") as f: f.write(json.dumps(row)+"\n")
N=200000
ints=json.dumps(list(range(N))); fshort=json.dumps([i*0.5 for i in range(N)]); fdec=json.dumps([i/3.0 for i in range(N)])
fexp="["+",".join("%d.%06de%d"%(i%1000,(i*37)%1000000,(i%41)-20) for i in range(N))+"]"
flong="["+",".join("0.%017d"%((i*1234567)%(10**17)) for i in range(N))+"]"
fmix="["+",".join((str(i) if i%3==0 else ("%d.%06de%d"%(i%1000,(i*37)%1000000,(i%41)-20) if i%3==1 else "%.17g"%(i/7.0))) for i in range(N))+"]"
big=json.dumps([i*123456789 for i in range(N)])
cell("len-ints","length",ints); cell("len-floats-short","length",fshort); cell("len-floats-dec","length",fdec)
cell("len-floats-exp","length",fexp); cell("len-floats-longfrac","length",flong); cell("len-floats-mixed","length",fmix)
cell("len-bigints","length",big); cell("sum-floats-dec","add",fdec); cell("sum-floats-exp","add",fexp); cell("sum-floats-mixed","add",fmix)
cell("sum-ints","add",ints); cell("sum-bigints","add",big); cell("sum-floats-short","add",fshort)
cell("sum-floats-longfrac","add",flong); cell("first-floats-dec",".[0]",fdec)
cell("mapadd-floats-dec","map(.+1)",fdec); cell("mapadd-ints","map(.+1)",ints)
print("PRICE_NEW_DONE",flush=True)
# fuzz differential vs jq+bjq, arithmetic filters force f64 value
random.seed(59199)
def run(cmd, inp):
    p=subprocess.run(cmd, input=inp.encode(), capture_output=True, timeout=20); return p.returncode, p.stdout.decode().strip()
bad=0; tot=0
for k in range(400):
    nd=random.randint(1,25); digs="".join(random.choice("0123456789") for _ in range(nd))
    form=random.randint(0,3)
    if form==0: tok=digs
    elif form==1:
        cut=random.randint(1,nd); tok=digs[:cut]+"."+digs[cut:] if cut<nd else digs+".0"
    elif form==2: tok=digs+"e"+str(random.randint(-40,40))
    else:
        cut=random.randint(1,nd); tok=(digs[:cut]+"."+digs[cut:] if cut<nd else digs+".0")+"e"+str(random.randint(-40,40))
    if tok.startswith("0") and len(tok)>1 and tok[1].isdigit(): tok="1"+tok[1:]
    if random.random()<0.2: tok="-"+tok
    for filt in [".+0",".*1"]:
        tot+=1
        r1=run([LLVM,"-c",filt],tok+"\n"); r2=run([BJQ,"-c",filt],tok+"\n"); r3=run(["jq","-c",filt],tok+"\n")
        if r1!=r2:
            bad+=1; print("FUZZDIFF",tok,filt,r1,r2,r3,flush=True)
print("FUZZ total",tot,"bad",bad,flush=True)
print("ALL_DONE",flush=True)

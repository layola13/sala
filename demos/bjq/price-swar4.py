import subprocess,time,statistics,os
NEW="/media/vdb/xiaohuoji-work/sajq-landfloat2/demos/bjq/sajq"
OLD="/media/vdb/xiaohuoji-work/sajq-landfloat2/demos/bjq/sajq-mainbase"
NEWA="/media/vdb/xiaohuoji-work/sajq-landfloat2/demos/bjq/sajq-asm"
OLDA="/media/vdb/xiaohuoji-work/sajq-landfloat2/demos/bjq/sajq-asm-mainbase"
def gen(kind,n):
    if kind=="floats": return "["+",".join("%d.%02d"%(i%1000,i%97) for i in range(n))+"]"
    if kind=="ints": return "["+",".join(str(i*37%100000) for i in range(n))+"]"
    if kind=="bigints": return "["+",".join(str(1000000000000000000+i*7919) for i in range(n))+"]"
    if kind=="expfloats": return "["+",".join("%d.%de%d"%(i%100,i%10,i%20-10) for i in range(n))+"]"
cells=[("len-ints",gen("ints",200000),"length"),("len-floats",gen("floats",200000),"length"),("len-bigints",gen("bigints",200000),"length"),("len-expfloats",gen("expfloats",200000),"length")]
def run(b,inp,q):
    t=time.perf_counter(); r=subprocess.run([b,q],input=inp.encode(),capture_output=True); return time.perf_counter()-t,r
print("load",os.getloadavg(),flush=True)
for name,inp,q in cells:
    ratios=[];ratiosA=[];eq=True
    for i in range(12):
        tn,rn=run(NEW,inp,q); to,ro=run(OLD,inp,q); to2,ro2=run(OLD,inp,q); tn2,rn2=run(NEW,inp,q)
        eq=eq and rn.stdout==ro.stdout
        ratios.append((tn+tn2)/(to+to2))
        tna,rna=run(NEWA,inp,q); toa,roa=run(OLDA,inp,q)
        eq=eq and rna.stdout==roa.stdout
        ratiosA.append(tna/toa)
    print(name,"eq",eq,"llvm_swar4_over_main",round(statistics.median(ratios),3),"asm",round(statistics.median(ratiosA),3),"load",round(os.getloadavg()[0],1),flush=True)
print("DONE")

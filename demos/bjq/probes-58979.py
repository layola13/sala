import subprocess
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
cases=[]
for n in ["0","-0","1","-1","123456789012345","999999999999999","1234567890123456","9007199254740993","1.5","1e3","-2.5e-3","1000000000000000","12345678901234567890","0.1","5e-1"]:
    cases.append(("[%s,1]"%n,"add"))
    cases.append(("[%s,2]"%n,".[0]+.[1]"))
    cases.append(("[%s,3,1]"%n,"sort"))
fails=0
for inp,q in cases:
    outs=[]
    for b in (LLVM,ASM,BJQ):
        r=subprocess.run([b,q],input=inp.encode(),capture_output=True)
        outs.append((r.returncode,r.stdout))
    if not (outs[0]==outs[2] and outs[1]==outs[2]):
        fails+=1; print("FAIL",inp,q,outs)
print("PROBES58979 total=%d fails=%d"%(len(cases),fails))

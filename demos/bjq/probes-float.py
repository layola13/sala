import subprocess
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
nums=["0.1","0.2","0.30000000000000004","1.5","-2.25","3.141592653589793","1e10","1e-10","1.5e300","1e22","1e23","9.999999999999999e22","123456789.123456789","0.000001","5e-324","2.2250738585072014e-308","1.7976931348623157e308","12345678901234567890.5","0.5","100.0","1E+02","7e-5","9007199254740993.0","0.123456789012345678","4.9e-324","2.5e-1","6.02e23","1.0e-22","1.0e-23","123.456e7"]
cases=[]
for n in nums:
    cases.append(("[%s,1]"%n,"add"))
    cases.append(("[%s,2]"%n,".[0]*.[1]"))
    cases.append(("[%s]"%n,".[0]+0"))
    cases.append(("[%s,0.5,2]"%n,"sort"))
fails=0
for inp,q in cases:
    outs=[]
    for b in (LLVM,ASM,BJQ):
        r=subprocess.run([b,q],input=inp.encode(),capture_output=True)
        outs.append((r.returncode,r.stdout))
    if not (outs[0]==outs[2] and outs[1]==outs[2]):
        fails+=1; print("FAIL",inp,q,outs)
print("PROBESFLOAT total=%d fails=%d"%(len(cases),fails))

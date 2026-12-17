import subprocess, json
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
cases=[
 ("[]","add"),("[1,2,3]","add"),("[1.5,2.25,-0.75]","add"),("[1e308,1e308]","add"),
 ("[0.1,0.2,0.3]","add"),("[9007199254740993,1]","add"),("[1,null,2]","add"),
 ("[null,null]","add"),('["a","b"]',"add"),("[[1],[2]]","add"),('[{"a":1},{"b":2}]',"add"),
 ("[1,\"x\"]","add"),("{\"a\":1,\"b\":2}","add"),("{\"a\":1.5,\"b\":2.5}","add"),
 ("[5]","add"),("[-0,0]","add"),("[1e-10,2e-10]","add"),("[3,4]","add+10"),
 ("[[1,2],[3]]","add"),("[true]","add"),("5","add"),("\"x\"","add"),
]
fails=0
for inp,q in cases:
    outs=[]
    for b in (LLVM,ASM,BJQ):
        r=subprocess.run([b,q],input=inp.encode(),capture_output=True)
        outs.append((r.returncode,r.stdout,r.stderr))
    ok = outs[0][0]==outs[2][0] and outs[1][0]==outs[2][0] and outs[0][1]==outs[2][1] and outs[1][1]==outs[2][1]
    if not ok:
        fails+=1
        print("FAIL",inp,q,outs)
print("PROBES58872 total=%d fails=%d"%(len(cases),fails))

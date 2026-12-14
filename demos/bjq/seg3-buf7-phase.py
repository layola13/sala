import hashlib, json, subprocess, time
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
B4="/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354/sajq-asm-buf4"
B5="/media/vdb/xiaohuoji-work/sajq-buf5-proto-53354/sajq-asm-buf5"
B6="/media/vdb/xiaohuoji-work/sajq-buf7-proto-53354/sajq-asm-buf7"
STRS=json.dumps(["value-%d-abcdefghijklmnopqrstuvwxyz"%(i%10000) for i in range(300000)]).encode()
KEYS=json.dumps([{"alpha":i%100,"beta":"x"*(i%30),"gamma":i%2==0,"delta":None} for i in range(200000)]).encode()
OBJS=json.dumps([{"a":i%100,"b":i%7} for i in range(220000)]).encode()
INTS=json.dumps([123456+(i%1000) for i in range(500000)]).encode()
CELLS=[
 ("strs-empty(parse)",["empty"],STRS),("strs-tostring-len",["tostring|length"],STRS),
 ("keys-empty(parse)",["empty"],KEYS),("keys-tostring-len",["tostring|length"],KEYS),
 ("objs-empty(parse)",["empty"],OBJS),("objs-tostring-len",["tostring|length"],OBJS),
 ("ints-empty(parse)",["empty"],INTS),("ints-tostring-len",["tostring|length"],INTS),
]
def run(b,args,data):
    t0=time.perf_counter(); p=subprocess.run([b]+args,input=data,capture_output=True)
    return time.perf_counter()-t0,p.returncode,p.stdout
print("== buf7 phase split: min-of-9 ==",flush=True)
for name,args,data in CELLS:
    res={}
    for bn,b in [("bjq",BJQ),("buf4",B4),("buf5",B5),("buf6",B6)]:
        ts=[]; rc=None; out=None
        for _ in range(9):
            t,rc,out=run(b,args,data); ts.append(t)
        res[bn]=(min(ts),rc,hashlib.sha256(out).hexdigest()[:12])
    eq = res["buf4"][2]==res["buf5"][2]==res["buf6"][2]==res["bjq"][2] and res["buf6"][1]==0
    print("%-20s %s bjq=%.4f buf4=%.4f buf5=%.4f buf6=%.4f b5/b4=%.3f b7/b5=%.3f"%(name,"eq" if eq else "DIFF",res["bjq"][0],res["buf4"][0],res["buf5"][0],res["buf6"][0],res["buf5"][0]/res["buf4"][0],res["buf6"][0]/res["buf5"][0]),flush=True)
print("PHASE_DONE",flush=True)

import json, subprocess, time, hashlib
B4="/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354/sajq-asm-buf4"
B5="/media/vdb/xiaohuoji-work/sajq-buf5-proto-53354/sajq-asm-buf5"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
INTS=json.dumps([123456+(i%1000) for i in range(500000)]).encode()
OBJS=json.dumps([{"a":i%100,"b":i%7} for i in range(220000)]).encode()
KEYS=json.dumps([{"alpha":i%100,"beta":"x"*(i%30),"gamma":i%2==0,"delta":None} for i in range(200000)]).encode()
CELLS=[("ints-map-add",["map(.+1)|length"],INTS),("ints-select-sum",["[.[]|select(.>123900)]|length"],INTS),
("objs-map-ab",["map(.a+.b)|length"],OBJS),("keys-map-alpha",["map(.alpha)|length"],KEYS),
("ints-reduce",["reduce .[] as $x (0; .+$x)"],INTS),("ints-empty",["empty"],INTS),
("ints-id-compact",["-c","."],INTS),("objs-tostring-len",["tostring|length"],OBJS)]
def run(b,args,data):
    t0=time.perf_counter(); p=subprocess.run([b]+args,input=data,capture_output=True)
    return time.perf_counter()-t0,p.returncode,p.stdout
for name,args,data in CELLS:
    res={}
    for bn,b in [("bjq",BJQ),("buf4",B4),("buf5",B5)]:
        ts=[]; rc=None; out=None
        for _ in range(9):
            t,rc,out=run(b,args,data); ts.append(t)
        res[bn]=(min(ts),rc,hashlib.sha256(out).hexdigest()[:12])
    eq = res["buf4"][2]==res["buf5"][2]==res["bjq"][2] and res["buf5"][1]==0
    print(name, "eq" if eq else "DIFF", "bjq=%.4f buf4=%.4f buf5=%.4f buf5/buf4=%.3f buf5/bjq=%.2f"%(res["bjq"][0],res["buf4"][0],res["buf5"][0],res["buf5"][0]/res["buf4"][0],res["buf5"][0]/res["bjq"][0]), flush=True)

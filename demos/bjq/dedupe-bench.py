#!/usr/bin/env python3
import subprocess, time, os
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; CWD="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(b,f,inp):
    p=subprocess.run([b,f],input=inp.encode(),capture_output=True,cwd=CWD,timeout=300); return p.returncode,p.stdout
def bench(name,f,inp):
    row={}
    for b in ["./sajq","./sajq-asm",BJQ]:
        ts=[]
        for _ in range(5):
            t=time.perf_counter(); rc,out=run(b,f,inp); ts.append(time.perf_counter()-t)
        row[b]=(min(ts),rc,out)
    ok=row["./sajq"][2]==row[BJQ][2]==row["./sajq-asm"][2] and row[BJQ][1]==0
    print(f"bench {name}: sajq={row['./sajq'][0]:.3f}s asm={row['./sajq-asm'][0]:.3f}s bjq={row[BJQ][0]:.3f}s ok={ok} out={row[BJQ][2][:20]!r}",flush=True)
print("load",os.getloadavg(),flush=True)
bench("ctor-objs1m","[range(1000000) | {k:., k:(.+1)}] | length","null")
bench("fromentries1m",'[range(1000000) | {key:("k"+(.%1000|tostring)), value:.}] | from_entries | length',"null")
bench("obj1m-uniq","length","{"+",".join(f'"k{i}":{i}' for i in range(1000000))+"}")
bench("dupmix1m","length","{"+",".join(f'"k{i%50000}":{i}' for i in range(1000000))+"}")
bench("obj100k-uniq","length","{"+",".join(f'"k{i}":{i}' for i in range(100000))+"}")
bench("samekey500k",".a","{"+",".join(f'"a":{i}' for i in range(500000))+"}")
print("DONE",flush=True)

#!/usr/bin/env python3
import subprocess, time, os
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; CWD="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(b,f,inp,timeout=600):
    p=subprocess.run([b,f],input=inp.encode(),capture_output=True,cwd=CWD,timeout=timeout)
    return p.returncode,p.stdout
# fallback: start=2.5M pairs, count=1.7M, tsize=4194304:
# start+count+tsize=8,394,304 > 8,388,608 -> quadratic fallback.
# scratch: 2.5M children + 1.7M*3 pair slots = 7.6M < 8,388,608 ok.
# nodes: 5M + 1.7M = 6.7M < 8,388,480 ok.
big = "{"+",".join(f'"k{i%1000}":{i}' for i in range(1700000))+"}"
inp = "["+",".join(['{"k":1}']*2500000+[big])+"]"
for f in [".[2500000] | length", ".[2500000].k999", "length"]:
    grc,gout=run(BJQ,f,inp)
    for b in ["./sajq","./sajq-asm"]:
        t=time.perf_counter(); rc,out=run(b,f,inp); dt=time.perf_counter()-t
        print(f"fallback {f} {b}: rc={rc} match={rc==grc and out==gout} out={out[:30]!r} t={dt:.2f}s",flush=True)
# hash-path neighbour: same shape, count=1.6M (tsize 4194304):
# 2.5M+1.6M+4.19M=8.29M < cap -> hash path.
big2 = "{"+",".join(f'"k{i%1000}":{i}' for i in range(1600000))+"}"
inp2 = "["+",".join(['{"k":1}']*2500000+[big2])+"]"
for f in [".[2500000] | length", ".[2500000].k999"]:
    grc,gout=run(BJQ,f,inp2)
    for b in ["./sajq","./sajq-asm"]:
        t=time.perf_counter(); rc,out=run(b,f,inp2); dt=time.perf_counter()-t
        print(f"hashpath {f} {b}: rc={rc} match={rc==grc and out==gout} out={out[:30]!r} t={dt:.2f}s",flush=True)
print("load:",os.getloadavg(),flush=True)
def bench(name,f,inp):
    row={}
    for b in ["./sajq","./sajq-asm",BJQ]:
        ts=[]
        for _ in range(5):
            t=time.perf_counter(); rc,out=run(b,f,inp); ts.append(time.perf_counter()-t)
        row[b]=(min(ts),rc,out)
    ok = row["./sajq"][2]==row[BJQ][2]==row["./sajq-asm"][2]
    print(f"bench {name}: sajq={row['./sajq'][0]:.3f}s asm={row['./sajq-asm'][0]:.3f}s bjq={row[BJQ][0]:.3f}s out_equal={ok} out={row[BJQ][2][:20]!r}",flush=True)
bench("ctor-objs1m","length","[range(1000000) | {k:., k:(.+1)}]")
bench("fromentries1m","length","[range(1000000) | {key:(\"k\"+(.%1000|tostring)), value:.}] | from_entries")
bench("obj100k-uniq","length","{"+",".join(f'"k{i}":{i}' for i in range(100000))+"}")
print("DONE",flush=True)

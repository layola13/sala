import subprocess, time, json
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
arr=list(range(200000))
obj={f"k{i}":i for i in range(5000)}
deep={"a":{"b":{"c":{"d":list(range(1000))}}}}
strs=["hello world foo bar baz"]*20000
cells=[
 ("keys-obj5k", "keys|length", json.dumps(obj)),
 ("tojson-deep", "tojson|length", json.dumps(deep)),
 ("str-ops", "map(ascii_upcase)|length", json.dumps(strs)),
 ("groupby", "group_by(.%10)|map(length)", json.dumps(arr)),
]
def run(binpath, filt, inp):
    ts=[]; out=None
    for _ in range(3):
        t=time.perf_counter()
        try:
            r=subprocess.run([binpath,filt],input=inp.encode(),capture_output=True,timeout=120)
            ts.append(time.perf_counter()-t); out=r.stdout
        except subprocess.TimeoutExpired:
            return None, b"TIMEOUT"
    return min(ts), out
for name,filt,inp in cells:
    tl,ol=run(SAJQ,filt,inp)
    ta,oa=run(ASM,filt,inp)
    tb,ob=run(BJQ,filt,inp)
    def f(x): return f"{x:.4f}" if x is not None else "TIMEOUT"
    rl = f"{tl/tb:.3f}" if tl and tb else "-"
    ra = f"{ta/tb:.3f}" if ta and tb else "-"
    eq = (ol==ob) and (oa==ob)
    print(f"{name} {f(tl)} {f(ta)} {f(tb)} {rl} {ra} {eq}", flush=True)
print("BENCH_DONE")

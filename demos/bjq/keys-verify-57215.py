import subprocess, time, json
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,f,inp,to=180):
    t=time.perf_counter()
    try:
        r=subprocess.run([b,f],input=inp.encode(),capture_output=True,timeout=to)
        return time.perf_counter()-t, r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return None, None, b"TIMEOUT", b""
fails=0; total=0
cases=[]
# correctness cases
objs=[
 {},
 {"b":1,"a":2,"c":3},
 {f"k{i}":i for i in range(100)},
 {"é":1,"e":2,"Z":3,"a":4,"":5},
 {"aa":1,"a":2,"aaa":3,"A":4,"0":5,"_":6},
 {"x":{"z":1,"y":2},"a":[3,2,1]},
 {f"k{i:05d}":i for i in range(2000)},
 {f"key-{i}":i for i in range(500,0,-1)},
]
for o in objs:
    for f in ("keys","keys_unsorted","to_entries|map(.key)"):
        cases.append((f,json.dumps(o)))
# keys on arrays / errors
for f,inp in [("keys","[10,20,30]"),("keys","[]"),("keys","5"),("keys","null"),("keys",'"s"')]:
    cases.append((f,inp))
for f,inp in cases:
    total+=1
    _,rcl,ol,_=run(SAJQ,f,inp); _,rca,oa,_=run(ASM,f,inp); _,rcb,ob,_=run(BJQ,f,inp)
    ok = (ol==ob) and (oa==ob) and (rcl==rcb) and (rca==rcb)
    if not ok:
        fails+=1
        print(f"FAIL {f} inp={inp[:60]} rcl={rcl} rca={rca} rcb={rcb} ol={ol[:80]} oa={oa[:80]} ob={ob[:80]}",flush=True)
print(f"CORRECT total={total} fails={fails}",flush=True)
# bench keys after fix
for n in (5000,20000,50000):
    inp=json.dumps({f"k{i}":i for i in range(n)})
    tl,_,ol,_=run(SAJQ,"keys|length",inp); ta,_,oa,_=run(ASM,"keys|length",inp); tb,_,ob,_=run(BJQ,"keys|length",inp)
    eq=(ol==ob)and(oa==ob)
    def f(x): return f"{x:.4f}" if x is not None else "TIMEOUT"
    print(f"BENCH n={n} llvm={f(tl)} asm={f(ta)} bjq={f(tb)} eq={eq}",flush=True)
print("VERIFY_DONE")

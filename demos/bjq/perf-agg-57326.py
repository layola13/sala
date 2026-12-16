import subprocess, re, collections
for tag,data in [("asm-shuf","/tmp/perf-asm-shuf.data"),("asm-cp","/tmp/perf-asm-cp.data"),("llvm-shuf","/tmp/perf-llvm-shuf.data")]:
    try:
        out=subprocess.run(["perf","report","-i",data,"--stdio","--no-children"],capture_output=True,text=True,timeout=120).stdout
    except Exception as e:
        print(tag,"ERR",e); continue
    agg=collections.defaultdict(float); total=0.0
    for line in out.splitlines():
        m=re.match(r"\s*([\d.]+)%\s+\S+\s+\S+\s+\[.\]\s+(\S+)",line)
        if not m: continue
        pct=float(m.group(1)); sym=m.group(2)
        fam=re.split(r"_L_",sym)[0]
        agg[fam]+=pct; total+=pct
    print(f"=== {tag} total={total:.1f}% ===")
    for fam,pct in sorted(agg.items(),key=lambda kv:-kv[1])[:18]:
        print(f"{pct:6.2f}%  {fam}")
print("AGG_DONE")

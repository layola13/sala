#!/usr/bin/env python3
# sajq de-recursion pricing v2 (muse 55102). v1 families walk/paths/merge/
# recurse used numbers/paths which bjq+sajq both reject (vacuous); v2 uses
# only filters valid on bjq GT. GT timeout 12s; GT-TO recorded as GT-SLOW.
import hashlib, json, os, subprocess
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; JQ="/usr/bin/jq"
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
SAJQ=os.path.join(HERE,"sajq"); ASM=os.path.join(HERE,"sajq-asm")
def run(b,args,inp="null",to=12):
    try:
        p=subprocess.run([b]+args,input=inp.encode(),capture_output=True,timeout=to)
        rc=p.returncode
        return {"rc":rc,"sig":-rc if rc<0 else 0,"len":len(p.stdout),
                "sha":hashlib.sha256(p.stdout).hexdigest()[:12],
                "err":p.stderr.decode(errors="replace").strip()[:100]}
    except subprocess.TimeoutExpired:
        return {"rc":"TO","sig":0,"len":-1,"sha":"-","err":"timeout"}
def build(n): return "reduce range(%d) as $i (0; [.])"%n
def buildobj(n): return "reduce range(%d) as $i (0; {a:.})"%n
def cell(name,filt,inp="null"):
    g=run(BJQ,["-c",filt],inp); l=run(SAJQ,["-c",filt],inp); a=run(ASM,["-c",filt],inp)
    def cls(x):
        if x["sig"]: return "CRASH"+str(x["sig"])
        if x["rc"]=="TO": return "TIMEOUT"
        if g["rc"]=="TO": return "GT-SLOW sajq_rc=%s"%x["rc"]
        if x["rc"]==g["rc"] and x["sha"]==g["sha"] and x["len"]==g["len"]: return "MATCH"
        if x["rc"]==5 and "recursion limit" in x["err"]: return "GUARD5"
        return "DIFF rc=%s err=%s"%(x["rc"],x["err"][:60])
    print(json.dumps({"cell":name,"gt_rc":g["rc"],"gt_len":g["len"],
        "llvm":cls(l),"asm":cls(a)},ensure_ascii=False),flush=True)
DEPTHS=[1000,3000,7000,9000,20000,30000,60000,120000,200000]
FAM={
 "print": lambda n: build(n),
 "tojsonlen": lambda n: build(n)+"|tojson|length",
 "eq": lambda n: "[%s,%s]|.[0]==.[1]"%(build(n),build(n)),
 "lt": lambda n: "[%s,%s]|.[0]<.[1]"%(build(n),build(n)),
 "contains": lambda n: "%s as $v|$v|contains($v)"%build(n),
 "sortlen": lambda n: "[%s,%s]|sort|length"%(build(n),build(n+1)),
 "walklen": lambda n: build(n)+"|walk(.)|tojson|length",
 "walkadd": lambda n: build(n)+"|walk(if type==\"number\" then .+1 else . end)|[..|select(type==\"number\")]|add",
 "mergeobj": lambda n: "[%s,%s]|.[0]*.[1]|tojson|length"%(buildobj(n),buildobj(n)),
 "plusobj": lambda n: "[%s,%s]|.[0]+.[1]|tojson|length"%(buildobj(n),buildobj(n)),
 "recurse": lambda n: build(n)+"|[..]|length",
 "updatepath": lambda n: build(n)+"|("+(".[0]"*min(n,3000))+") |= 1|tojson|length",
}
for fam,f in FAM.items():
    for n in DEPTHS: cell("%s-%d"%(fam,n), f(n))
for n in [1000,3000,7000,9000,20000]:
    cell("pathchain-%d"%n, build(n)+"|"+(".[0]"*n))
for n in [100,200,500,1000,2000,4095,4096,4097,5000]:
    cell("deftail-%d"%n, "def f: if .>0 then .-1|f else . end; %d|f"%n)
    cell("defnontail-%d"%n, "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f"%n)
for n in [10,50,100,500,1000]:
    cell("pattern-%d"%n, "%s as %s | $x"%(build(n),"["*n+"$x"+"]"*n))
# jq secondary GT for obj-print acceptance (bjq obj print is slow)
for n in [7000,30000,60000,200000]:
    g=run(JQ,["-c",buildobj(n)],to=20); l=run(SAJQ,["-c",buildobj(n)],to=20)
    print(json.dumps({"cell":"printobj-jqgt-%d"%n,"jq_rc":g["rc"],"jq_len":g["len"],
        "llvm_rc":l["rc"],"llvm_len":l["len"],"sha_eq":g["sha"]==l["sha"]},ensure_ascii=False),flush=True)
print("PRICE2_DONE",flush=True)

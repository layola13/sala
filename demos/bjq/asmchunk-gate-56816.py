
import subprocess, time, hashlib, os, tempfile, json
B="/media/vdb/xiaohuoji-work/sajq-land-56794/demos/bjq/"
GT="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,f,timeout=120):
    args=[b,"-c",f]; tmp=None
    if len(f)>60000:
        fd,tmp=tempfile.mkstemp(suffix=".jq"); os.write(fd,f.encode()); os.close(fd); args=[b,"-c","-f",tmp]
    t=time.time()
    try:
        p=subprocess.run(args,input=b"null",capture_output=True,timeout=timeout)
        dt=time.time()-t
        err=p.stderr.decode(errors="replace").strip()
        for pre in ("sajq:","bjq:","jq:"): err=err.replace(pre,"PROG:")
        r={"rc":p.returncode,"t":round(dt,3),"sha":hashlib.sha256(p.stdout).hexdigest()[:12],"len":len(p.stdout),"err":err[:120]}
    except subprocess.TimeoutExpired:
        r={"rc":"TIMEOUT","t":timeout,"sha":"-","len":-1,"err":"timeout"}
    if tmp: os.unlink(tmp)
    return r
fails=[]
def cell(name,f,timeout=120):
    g=run(GT,f,timeout); l=run(B+"sajq",f,timeout); a=run(B+"sajq-asm",f,timeout)
    def ok(x): return x["rc"]==g["rc"] and x["sha"]==g["sha"] and x["len"]==g["len"] and x["err"]==g["err"]
    okl,oka=ok(l),ok(a)
    if not (okl and oka): fails.append(name)
    print(json.dumps({"cell":name,"llvm_ok":okl,"asm_ok":oka,"gt":[g["rc"],g["t"]],"llvm":[l["rc"],l["t"]],"asm":[a["rc"],a["t"]],"sha":g["sha"]}),flush=True)
    if not okl: print("  LLVM-DIFF",l,"GT",g,flush=True)
    if not oka: print("  ASM-DIFF",a,"GT",g,flush=True)
def lim(k,n,m): return "limit(%d; range(%d)|(.+1)"%(k,n)+"|(.+1)"*m+")"
cell("1-limit-chunked-5000", lim(5,1000000,5000))
cell("2-limit-spine", "limit(3; 0"+"|(.+1)"*20000+",7)")
cell("3-limit-filter", "limit(5; range(1000000)|select(.%1000==0)|(.+1)"+"|(.+1)"*500+")")
cell("4-limit-multi", "limit(5; range(1000000)|(.,.+1)|(.+1)"+"|(.+1)"*500+")")
cell("5-limit-err-before", "limit(5; range(3),error,range(3))")
cell("6-limit-err-beyond", "limit(2; 1,2,error)")
cell("7-foreach-limit", "limit(3; foreach range(1000000) as $x (0; .+1; .))")
cell("8-reduce-limit", "limit(1; reduce range(100000) as $x (0; .+1))")
cell("9-first-deep", "first(range(1000000)|(.+1)"+"|(.+1)"*5000+")")
cell("10-nth-deep", "nth(4; range(1000000)|(.+1)"+"|(.+1)"*5000+")")
cell("11-limit0", lim(0,1000000,5000))
cell("12-limit-empty-rhs", "limit(5; range(100000)|empty|(.+1)"+"|(.+1)"*100+")")
cell("13-nested-limit", "limit(2; limit(100; range(1000000)|(.+1)"+"|(.+1)"*500+"))")
cell("14-limit-collect", "[limit(3; range(1000000)|(.+1)"+"|(.+1)"*500+")]")
cell("15-limit-def", "def f: range(1000000)|(.+1)"+"|(.+1)"*500+"; limit(3; f)")
cell("16-limit-err-mid", "limit(5; range(1000000)|(.+1)"+"|(.+1)"*100+"|(if .==103 then error else . end)"+"|(.+1)"*100+")")
cell("17-limit-bigk", lim(2000,1000000,500))
cell("18-limit-obj", "limit(3; range(1000000)|{a:.}|(.a+=1)"+"|(.a+=1)"*200+"|.a)")
print("FAILS",fails)
print("DONE")

import subprocess, hashlib
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(b,f):
    try:
        p=subprocess.run([b,"-c",f],input=b"null",capture_output=True,timeout=25)
        return p.returncode, hashlib.sha256(p.stdout).hexdigest()[:10], p.stderr[:60]
    except subprocess.TimeoutExpired:
        return "TO","-","timeout"
cells=[]
for n in (1000,2000,4095):
    cells.append(("defbig-%d"%n,"def f: if .>0 then (.-1|f)+(.+1)+(.+2)+(.+3) else 0 end; %d|f"%n))
    cells.append(("defnest-%d"%n,"def g: if .>0 then (.-1|g)+1 else 0 end; def f: if .>0 then (.-1|f)+(2|g) else 0 end; %d|f"%n))
    cells.append(("defarr-%d"%n,"def f: if .>0 then [.-1|f, .] | .[0]+1 else 0 end; %d|f"%n))
def build(n): return "reduce range(%d) as $i (0; [.])"%n
for n in (3999,4000,9000,20000):
    cells.append(("updpath-%d"%n, build(n)+"|("+(".[0]"*n)+") |= 1|tojson|length"))
    cells.append(("pathchain2-%d"%n, build(n)+"|"+(".[0]"*n)+"|tojson|length"))
out=open("/tmp/defprobe.out","w")
for name,f in cells:
    g=run(BJQ,f); l=run(HERE+"/sajq",f); a=run(HERE+"/sajq-asm",f)
    out.write("%s gt=%s llvm=%s asm=%s\n"%(name,g,l,a)); out.flush()
out.write("DONE\n"); out.close()

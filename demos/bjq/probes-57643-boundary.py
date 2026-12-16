import subprocess, json
SAJQ="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
ASM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq-asm"
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
def run(b,f,inp):
    r=subprocess.run([b,f],input=inp.encode(),capture_output=True,timeout=300)
    return r.returncode, r.stdout
fails=0; total=0
def cell(name, obj, filt="keys"):
    global fails,total
    total+=1
    inp=json.dumps(obj)
    rcl,ol=run(SAJQ,filt,inp); rca,oa=run(ASM,filt,inp); rcb,ob=run(BJQ,filt,inp)
    if not (ol==ob and oa==ob and rcl==rcb and rca==rcb):
        fails+=1; print("FAIL",name, rcl,rca,rcb, flush=True)
for pc in (511,512,600):
    for L in (16,17,64,65):
        obj={("k%05d"%i).ljust(L,"x")[:L]:i for i in range(pc)}
        cell(f"pc{pc}-L{L}", obj)
        cell(f"pc{pc}-L{L}-len", obj, "keys|length")
obj={f"k{i}":i for i in range(600)}; obj["z"*40]=1
cell("mixed-one-long", obj)
obj={f"k{i}":i for i in range(600)}; obj["z"*16]=1
cell("mixed-lmax16", obj)
obj={f"k{i}":i for i in range(600)}; obj["z"*17]=1
cell("mixed-lmax17", obj)
obj={("p"*32+"%04d"%i):i for i in range(600,0,-1)}
cell("commonprefix32", obj)
obj={f"k{i}\u0000x":i for i in range(600)}
cell("nul-keys", obj)
obj={f"é{i:04d}":i for i in range(600)}
cell("unicode-keys", obj)
obj={("k%03d"%i).ljust(40,"y"):i for i in range(100)}
cell("smallpc-long", obj)
print(f"PROBES57643B total={total} fails={fails}")

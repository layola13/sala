#!/usr/bin/env python3
# rc5 capacity pin (sajq residual: beyond-capacity workloads return rc5).
# Pins exact arena-capacity thresholds vs bjq GT, the stderr wording bands
# (runtime error vs parse error masquerade), and first-failing-size stdout
# anomalies. Boundary mode verifies pinned cells; --bisect re-derives them.
# Arena caps (sajq.sla layout comment): nodes 8388480, pairs 8388608,
# strs 536870912, childs 16777216 slots, lists/scratch 8388608.
import subprocess, sys
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; CWD="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(b,f,inp):
    try:
        p=subprocess.run([b,f],input=inp,capture_output=True,cwd=CWD,timeout=180); return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT",b"",b""
def gen(dim,n):
    if dim=="arr-length": return "length",("["+",".join(["1"]*n)+"]").encode()
    if dim=="arr-dot": return ".",("["+",".join(["1"]*n)+"]").encode()
    if dim=="pairs-total": return "length",("["+",".join(['{"k":1}']*n)+"]").encode()
    if dim=="nest-depth": return ".",("["*n+"1"+"]"*n).encode()
    if dim=="gen-range": return f"[range({n})] | length",b"null"
    if dim=="gen-objs": return f"[range({n}) | {{k:.}}] | length",b"null"
    if dim=="str-repeat": return f'("a" * {n}) | length',b"null"
    if dim=="str-len": return "length",('"'+("a"*n)+'"').encode()
    if dim=="str-esc": return "length",('"'+("\\n"*n)+'"').encode()
    raise ValueError(dim)
def cls(rc,err):
    e=err.decode(errors="replace")
    if rc==0: return "ok"
    if "parse error" in e: return "parse"
    if "runtime error" in e: return "runtime"
    return f"other:{rc}"
fails=0
def check(name,cond,detail=""):
    global fails
    print(("PASS " if cond else "FAIL ")+name+(" "+detail if detail else ""),flush=True)
    if not cond: fails+=1
# controls: genuine parse errors, wording equal modulo program name
for name,inp in [("truncated-obj",b"{bad"),("bad-token",b"tru"),("trailing-comma",b"[1,]")]:
    for b in ["./sajq","./sajq-asm"]:
        rc,out,err=run(b,".",inp)
        check(f"ctrl-{name}-{b}", rc==5 and err==b"sajq: parse error: invalid JSON\n" and out==b"", f"rc={rc} err={err!r}")
    rc,out,err=run(BJQ,".",inp)
    check(f"ctrl-{name}-bjq", rc==5 and err==b"bjq: parse error: invalid JSON\n", f"rc={rc} err={err!r}")
for b in ["./sajq","./sajq-asm",BJQ]:
    rc,out,err=run(b,".",b"")
    check(f"ctrl-empty-{b}", rc==0 and out==b"" and err==b"", f"rc={rc}")
# pinned boundary cells: (dim, n, sajq_class, sajq_stdout, bjq_class)
CELLS=[
 ("arr-length",8388472,"ok",b"8388472\n","ok"),
 ("arr-length",8388473,"runtime",b"null\n","ok"),      # first-fail stdout leak
 ("arr-length",8388476,"runtime",b"","ok"),            # runtime band last
 ("arr-length",8388477,"parse",b"","ok"),              # parse masquerade first
 ("arr-length",9000000,"parse",b"","ok"),
 ("arr-dot",8388473,"ok",None,"ok"),
 ("arr-dot",8388474,"runtime",b"","ok"),
 ("gen-range",8388471,"ok",b"8388471\n","ok"),
 ("gen-range",8388472,"runtime",b"null\n","ok"),       # stdout leak band 72-73
 ("gen-range",8388473,"runtime",b"null\n","ok"),
 ("gen-range",8388474,"runtime",b"","ok"),
 ("pairs-total",4194236,"ok",b"4194236\n","ok"),
 ("pairs-total",4194237,"runtime",b"","ok"),
 ("pairs-total",4194238,"runtime",b"","ok"),
 ("pairs-total",4194239,"parse",b"","ok"),             # parse masquerade first
 ("gen-objs",4194235,"ok",b"4194235\n","ok"),
 ("gen-objs",4194236,"runtime",b"null\n","ok"),        # first-fail stdout leak
 ("gen-objs",4195236,"runtime",b"","ok"),
 ("str-repeat",536870887,"ok",b"536870887\n","ok"),
 ("str-repeat",536870888,"runtime",b"536870888\n","ok"),  # correct stdout + rc5
 ("str-repeat",536870889,"runtime",b"53687089\n","ok"),   # digit-prefix truncation
 ("str-repeat",536870897,"runtime",b"","ok"),             # truncation band ends
 ("str-repeat",536871888,"runtime",b"","ok"),
 ("nest-depth",128,"ok",None,"ok"),
 ("nest-depth",129,"parse",b"","parse"),               # MATCH bjq depth cap
 ("str-len",20000000,"ok",b"20000000\n","ok"),         # input span: no cap hit
 ("str-esc",40000000,"ok",b"40000000\n","ok"),         # decoded input: no cap hit
]
for dim,n,scls,sout,bcls in CELLS:
    f,inp=gen(dim,n)
    for b in ["./sajq","./sajq-asm"]:
        rc,out,err=run(b,f,inp)
        okc = cls(rc,err)==scls and (sout is None or out==sout)
        check(f"{dim}-{n}-{b}", okc, f"rc={rc} cls={cls(rc,err)} out={out[:30]!r} err={err.decode(errors='replace').strip()!r}")
    rc,out,err=run(BJQ,f,inp)
    check(f"{dim}-{n}-bjq", cls(rc,err)==bcls, f"rc={rc} cls={cls(rc,err)}")
print(f"fails={fails}",flush=True)
sys.exit(1 if fails else 0)

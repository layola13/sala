#!/usr/bin/env python3
# rc5 capacity pin, A+B segment edition (muse 54688: A capacity wording
# split, B stdout-on-error fix, C limits unchanged). Pins exact
# arena-capacity thresholds vs bjq GT and the post-fix contract:
# capacity failures report "capacity exceeded" (never parse-error
# masquerade, never generic runtime error), stdout is empty on
# capacity error paths (no null leak, no digit truncation), genuine
# parse errors and runtime errors keep bjq wording and partial-output
# semantics. Arena caps (sajq.sla layout comment): nodes 8388480,
# pairs 8388608, strs 536870912, childs 16777216 slots, lists/scratch
# 8388608.
import subprocess, sys, json, os
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; CWD="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(argv,inp):
    try:
        p=subprocess.run(argv,input=inp,capture_output=True,cwd=CWD,timeout=180); return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT",b"",b""
def gen(dim,n):
    if dim=="arr-length": return ["length"],("["+",".join(["1"]*n)+"]").encode()
    if dim=="arr-dot": return ["."],("["+",".join(["1"]*n)+"]").encode()
    if dim=="pairs-total": return ["length"],("["+",".join(['{"k":1}']*n)+"]").encode()
    if dim=="nest-depth": return ["."],("["*n+"1"+"]"*n).encode()
    if dim=="gen-range": return [f"[range({n})] | length"],b"null"
    if dim=="gen-objs": return [f"[range({n}) | {{k:.}}] | length"],b"null"
    if dim=="str-repeat": return [f'("a" * {n}) | length'],b"null"
    if dim=="str-len": return ["length"],('"'+("a"*n)+'"').encode()
    if dim=="str-esc": return ["length"],('"'+("\\n"*n)+'"').encode()
    raise ValueError(dim)
def cls(rc,err):
    e=err.decode(errors="replace")
    if rc==0: return "ok"
    if "capacity exceeded" in e: return "capacity"
    if "parse error" in e: return "parse"
    if "runtime error" in e: return "runtime"
    return f"other:{rc}"
fails=0
def check(name,cond,detail=""):
    global fails
    print(("PASS " if cond else "FAIL ")+name+(" "+detail if detail else ""),flush=True)
    if not cond: fails+=1
CAPERR=b"sajq: error: capacity exceeded\n"
# controls: genuine parse errors, wording equal modulo program name
for name,inp in [("truncated-obj",b"{bad"),("bad-token",b"tru"),("trailing-comma",b"[1,]")]:
    for b in ["./sajq","./sajq-asm"]:
        rc,out,err=run([b,"."],inp)
        check(f"ctrl-{name}-{b}", rc==5 and err==b"sajq: parse error: invalid JSON\n" and out==b"", f"rc={rc} err={err!r}")
    rc,out,err=run([BJQ,"."],inp)
    check(f"ctrl-{name}-bjq", rc==5 and err==b"bjq: parse error: invalid JSON\n", f"rc={rc} err={err!r}")
for b in ["./sajq","./sajq-asm",BJQ]:
    rc,out,err=run([b,"."],b"")
    check(f"ctrl-empty-{b}", rc==0 and out==b"" and err==b"", f"rc={rc}")
# pinned boundary cells: (dim, n, sajq_class, sajq_stdout, bjq_class).
# Thresholds unchanged from the 54553 pin (limits kept, muse 54688 C);
# every former runtime/parse-masquerade capacity cell now expects the
# capacity class with empty stdout.
CELLS=[
 ("arr-length",8388472,"ok",b"8388472\n","ok"),
 ("arr-length",8388473,"capacity",b"","ok"),      # was null leak
 ("arr-length",8388476,"capacity",b"","ok"),
 ("arr-length",8388477,"capacity",b"","ok"),      # was parse masquerade
 ("arr-length",9000000,"capacity",b"","ok"),
 ("arr-dot",8388473,"ok",None,"ok"),
 ("arr-dot",8388474,"capacity",b"","ok"),
 ("gen-range",8388471,"ok",b"8388471\n","ok"),
 ("gen-range",8388472,"capacity",b"","ok"),       # was null leak band
 ("gen-range",8388473,"capacity",b"","ok"),
 ("gen-range",8388474,"capacity",b"","ok"),
 ("pairs-total",4194236,"ok",b"4194236\n","ok"),
 ("pairs-total",4194237,"capacity",b"","ok"),
 ("pairs-total",4194238,"capacity",b"","ok"),
 ("pairs-total",4194239,"capacity",b"","ok"),     # was parse masquerade
 ("gen-objs",4194235,"ok",b"4194235\n","ok"),
 ("gen-objs",4194236,"capacity",b"","ok"),        # was null leak
 ("gen-objs",4195236,"capacity",b"","ok"),
 ("str-repeat",536870887,"ok",b"536870887\n","ok"),
 ("str-repeat",536870888,"capacity",b"","ok"),    # was correct stdout + rc5
 ("str-repeat",536870889,"capacity",b"","ok"),    # was digit truncation
 ("str-repeat",536870897,"capacity",b"","ok"),
 ("str-repeat",536871888,"capacity",b"","ok"),
 ("nest-depth",128,"ok",None,"ok"),
 ("nest-depth",129,"parse",b"","parse"),          # MATCH bjq depth cap
 ("str-len",20000000,"ok",b"20000000\n","ok"),    # input span: no cap hit
 ("str-esc",40000000,"ok",b"40000000\n","ok"),    # decoded input: no cap hit
]
for dim,n,scls,sout,bcls in CELLS:
    argv,inp=gen(dim,n)
    for b in ["./sajq","./sajq-asm"]:
        rc,out,err=run([b]+argv,inp)
        okc = cls(rc,err)==scls and (sout is None or out==sout)
        if scls=="capacity": okc = okc and rc==5 and err==CAPERR
        check(f"{dim}-{n}-{b}", okc, f"rc={rc} cls={cls(rc,err)} out={out[:30]!r} err={err.decode(errors='replace').strip()!r}")
    rc,out,err=run([BJQ]+argv,inp)
    check(f"{dim}-{n}-bjq", cls(rc,err)==bcls, f"rc={rc} cls={cls(rc,err)}")
# --- A+B segment cells ---
def both(name,argv,inp,exp):
    for b in ["./sajq","./sajq-asm"]:
        rc,out,err=run([b]+argv,inp)
        check(f"{name}-{b}", exp(rc,out,err), f"rc={rc} out={out[:40]!r} err={err[:80]!r}")
def gt(name,argv,inp,exp):
    rc,out,err=run([BJQ]+argv,inp)
    check(f"{name}-bjq", exp(rc,out,err), f"rc={rc} out={out[:40]!r} err={err[:80]!r}")
BIGARR=("["+",".join(["1"]*9000000)+"]").encode()
# capacity stays catchable by opt/try like a runtime error
both("opt-swallow-cap",["([range(8388473)] | length)?"],b"null",lambda rc,out,err: rc==0 and out==b"" and err==b"")
gt("opt-swallow-cap",["([range(8388473)] | length)?"],b"null",lambda rc,out,err: rc==0 and out==b"8388473\n")
# catch receives null: capacity carries no error message value (sajq-defined)
both("try-catch-cap",["try ([range(8388473)] | length) catch ."],b"null",lambda rc,out,err: rc==0 and out==b"null\n" and err==b"")
gt("try-catch-cap",["try ([range(8388473)] | length) catch ."],b"null",lambda rc,out,err: rc==0 and out==b"8388473\n")
# legit streaming prefix stands before a capacity error
both("prefix-cap",["1, ([range(8388473)] | length)"],b"null",lambda rc,out,err: rc==5 and out==b"1\n" and err==CAPERR)
# runtime-error partial semantics unchanged (guard is capacity-only)
both("rt-partial",["1, error"],b"null",lambda rc,out,err: rc==5 and out==b"1\n" and err==b"sajq: error: null\n")
gt("rt-partial",["1, error"],b"null",lambda rc,out,err: rc==5 and out==b"1\n" and err==b"bjq: error: null\n")
both("opt-rt-partial",["(1, error)?"],b"null",lambda rc,out,err: rc==0 and out==b"1\n" and err==b"")
gt("opt-rt-partial",["(1, error)?"],b"null",lambda rc,out,err: rc==0 and out==b"1\n" and err==b"")
# fromjson: capacity split, genuine bad JSON keeps bjq wording
both("fromjson-cap",["fromjson"],json.dumps(BIGARR.decode()).encode(),lambda rc,out,err: rc==5 and out==b"" and err==CAPERR)
both("fromjson-bad",["fromjson"],b'"[1,]"',lambda rc,out,err: rc==5 and out==b"" and err==b"sajq: error: invalid JSON in fromjson\n")
gt("fromjson-bad",["fromjson"],b'"[1,]"',lambda rc,out,err: rc==5 and out==b"" and err==b"bjq: error: invalid JSON in fromjson\n")
# slurp / file / slurpfile capacity rendering
both("slurp-cap",["-s","length"],BIGARR,lambda rc,out,err: rc==5 and out==b"" and err==CAPERR)
BIGF="/tmp/sajq-rc5-big.json"
with open(BIGF,"wb") as fh: fh.write(BIGARR)
both("file-cap",["length",BIGF],b"",lambda rc,out,err: rc==5 and out==b"" and err==CAPERR)
gt("file-cap",["length",BIGF],b"",lambda rc,out,err: rc==0 and out==b"9000000\n")
both("slurpfile-cap",["--slurpfile","x",BIGF,"$x | length"],b"null",lambda rc,out,err: rc==2 and out==b"" and err==f"sajq: {BIGF}: capacity exceeded\n".encode())
gt("slurpfile-cap",["--slurpfile","x",BIGF,"$x | length"],b"null",lambda rc,out,err: rc==0 and out==b"1\n")
os.unlink(BIGF)
# runtime error raised with nodes exactly full degrades to capacity
# (its message node cannot be allocated), never "error: null"
both("err-at-nodecap",["error"],("["+",".join(["1"]*8388476)+"]").encode(),lambda rc,out,err: rc==5 and out==b"" and err==CAPERR)
gt("err-at-nodecap",["error"],("["+",".join(["1"]*8388476)+"]").encode(),lambda rc,out,err: rc==5 and out==b"" and err.startswith(b"bjq: error: [1,1,"))
# serialization capacity: tojson of a near-cap string fails clean
both("tojson-cap",['("a" * 536870880) | tojson | length'],b"null",lambda rc,out,err: rc==5 and out==b"" and err==CAPERR)
gt("tojson-cap",['("a" * 536870880) | tojson | length'],b"null",lambda rc,out,err: rc==0 and out==b"536870882\n")
# compile-time capacity: ast arena overflow names capacity, rc3
# (filter via -f: 280KB exceeds the per-argument exec limit)
COMPF="/tmp/sajq-rc5-bigfilter.jq"
with open(COMPF,"w") as fh: fh.write(",".join(["1"]*140000))
both("compile-cap",["-f",COMPF],b"null",lambda rc,out,err: rc==3 and out==b"" and err==b"sajq: compile error: capacity exceeded\n")
gt("compile-cap",["-f",COMPF],b"null",lambda rc,out,err: rc==0)
os.unlink(COMPF)
both("compile-ctrl",["1+"],b"null",lambda rc,out,err: rc==3 and b"capacity" not in err)
print(f"fails={fails}",flush=True)
sys.exit(1 if fails else 0)

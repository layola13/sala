import json, os, subprocess
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BIN=os.path.join(HERE,"sajq")
FORMS={
 "bind3-tail":"def f: if .>0 then . as $a|. as $b|. as $c|($a-1|f) else . end; %d|f",
 "bind1-arith":"def f: if .>0 then . as $a|(($a-1|f)+1) else 0 end; %d|f",
 "bind2-arith":"def f: if .>0 then . as $a|. as $b|(($a-1|f)+1) else 0 end; %d|f",
 "bind3-arith-nopar":"def f: if .>0 then . as $a|. as $b|. as $c|($a-1|f)+1 else 0 end; %d|f",
 "arith-bind-after":"def f: if .>0 then ((.-1|f)+1) as $z|$z else 0 end; %d|f",
 "obj-nopipe":"def f: if .>0 then {a:(.-1|f)}|.a else . end; %d|f",
 "obj2":"def f: if .>0 then {a:(.-1|f),b:1}|.a else . end; %d|f",
 "arr-idx":"def f: if .>0 then [.-1|f]|.[0] else . end; %d|f",
 "obj-direct":"def f: if .>0 then {a:.-1|f}|.a else . end; %d|f",
 "pipe-obj":"def f: if .>0 then .-1|f|{a:.}|.a else . end; %d|f",
}
def run(filt):
    try:
        p=subprocess.run([BIN,"-c",filt],input=b"null",capture_output=True,timeout=25)
        return p.returncode, p.stdout.decode(errors="replace").strip()[:30], p.stderr.decode(errors="replace").strip()[:60]
    except subprocess.TimeoutExpired:
        return "TIMEOUT","",""
def ok(tmpl,n):
    rc,out,err=run(tmpl%n)
    return rc==0 and "recursion limit" not in out and "recursion limit" not in err
def threshold(tmpl):
    lo,hi=1,20000
    if ok(tmpl,hi): return ">20000"
    while lo+1<hi:
        mid=(lo+hi)//2
        if ok(tmpl,mid): lo=mid
        else: hi=mid
    return lo
for name,tmpl in FORMS.items():
    th=threshold(tmpl)
    print(json.dumps({"form":name,"llvm_max_ok":th}),flush=True)
print("ISOLATE_DONE")

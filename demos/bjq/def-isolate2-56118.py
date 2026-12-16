import json, os, subprocess
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BIN=os.path.join(HERE,"sajq")
FORMS={
 "bind1-pipeafter":"def f: if .>0 then . as $a|(($a-1|f)|.+1) else 0 end; %d|f",
 "bind-in-lhs":"def f: if .>0 then ((. as $a|$a-1|f)+1) else 0 end; %d|f",
 "bind1-rhsdef":"def f: if .>0 then . as $a|(1+($a-1|f)) else 0 end; %d|f",
 "bind1-paren":"def f: if .>0 then (. as $a|($a-1|f))+1 else 0 end; %d|f",
 "nontail2":"def f: if .>0 then ((.-1|f)+1)+1 else 0 end; %d|f",
 "bind1-nontail2":"def f: if .>0 then . as $a|((($a-1|f)+1)+1) else 0 end; %d|f",
 "obj-len":"def f: if .>0 then {a:(.-1|f)} else 0 end; %d|f|tojson|length",
 "obj-pipea":"def f: if .>0 then {a:(.-1|f)}|.a else . end; %d|f",
 "arr-obj":"def f: if .>0 then [{a:(.-1|f)}]|.[0].a else . end; %d|f",
 "bind1-obj":"def f: if .>0 then . as $a|{a:($a-1|f)}|.a else . end; %d|f",
 "cmp-wrap":"def f: if .>0 then ((.-1|f)>0) else false end; %d|f",
 "bind1-cmp":"def f: if .>0 then . as $a|(($a-1|f)>0) else false end; %d|f",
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
print("ISOLATE2_DONE")

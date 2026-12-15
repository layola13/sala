import subprocess, json
BINS = [("jq","jq"),("bjq","/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"),("pre-llvm","/media/vdb/xiaohuoji-work/sajq-sercap-rehearse-54353/sajq"),("envcap-llvm","./sajq"),("envcap-asm","./sajq-asm")]
CASES = [
 ("reduce-update-multi", "reduce .[] as $x (0; .+$x, .+100)", "[1,2]"),
 ("reduce-init-multi", "reduce .[] as $x (0,10; .+$x)", "[1,2]"),
 ("reduce-init-update-multi", "reduce .[] as $x (0,10; .+$x, .+100)", "[1,2]"),
 ("reduce-update-empty", "reduce .[] as $x (0; empty)", "[1,2]"),
 ("reduce-update-empty-mid", "reduce .[] as $x (0; if $x==2 then empty else .+$x end)", "[1,2,3]"),
 ("reduce-init-empty", "reduce .[] as $x (empty; .+$x)", "[1,2]"),
 ("foreach-update-multi", "[foreach .[] as $x (0; .+$x, .+100)]", "[1,2]"),
 ("foreach-init-multi", "[foreach .[] as $x (0,10; .+$x)]", "[1,2]"),
 ("foreach-extract-multi", "[foreach .[] as $x (0; .+$x; ., .+1000)]", "[1,2]"),
 ("reduce-gen-multi", "reduce (.[] , 10) as $x (0; .+$x)", "[1,2]"),
 ("reduce-update-3out", "reduce .[] as $x (0; .+$x, .+10, .+100)", "[1,2]"),
 ("foreach-update-empty-mid", "[foreach .[] as $x (0; if $x==2 then empty else .+$x end)]", "[1,2,3]"),
]
rows=[]
for name,f,inp in CASES:
    row={"case":name,"filter":f,"input":inp}
    for bn,b in BINS:
        p=subprocess.run([b,"-c",f],input=inp.encode(),capture_output=True)
        row[bn]=[p.returncode,p.stdout.decode().strip()]
    rows.append(row)
    print(name, {k:row[k] for k,_ in BINS})
json.dump(rows,open("multistate-pin-20261215.json","w"),indent=1)

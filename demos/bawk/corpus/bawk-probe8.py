import json, subprocess, os, tempfile, shutil
D='/media/vdb/xiaohuoji-work/bawk-51267'
BAWK=D+'/bin/bawk'
CASES=[]
def C(name,args,inp='',files=None): CASES.append((name,args,inp,files or {}))
C('u-order1',['BEGIN{nosuch(1); a=1; a[1]=2}'])
C('u-order2',['-safe','BEGIN{a=1; a[1]=2; system("x")}'])
C('u-order3',['function f(a){print a; a[1]=1} BEGIN{nosuch(1)}'])
C('u-order4',['BEGIN{a=1; a[1]=2} BEGIN{nosuch(1)}'])
C('u-param-missing-arr',['function f(a){a[1]=7; print a[1]} BEGIN{f()}'])
C('u-forin-mod',['BEGIN{a[1]=1;a[2]=2; c=0; for(k in a){c++; a[3]=3} print c}'])
C('u-pc1',['BEGIN{printf "%c\\n", 1114113}'])
C('u-pc2',['BEGIN{printf "%c\\n", 2228224}'])
C('u-pc3',['BEGIN{printf "%c\\n", 65.9}'])
C('u-pc4',['BEGIN{printf "%c\\n", 1e20}'])
C('u-upper-ss',['BEGIN{print toupper("ß"), length(toupper("ß"))}'])
C('u-field-kind1',['{$1=20; print ($1>9), ($1>"9")}'],'10\n')
C('u-field-kind2',['{$1="20"; print ($1>9), ($1>"9")}'],'10\n')
C('u-field-kind3',['{$1=$1+10; print ($1>9), ($1>"9")}'],'10\n')
C('u-srand0-seq',['BEGIN{srand(0); for(i=0;i<40;i++) printf "%.10f ", rand(); print ""}'])
C('u-srand-ret-wrap',['BEGIN{print srand(4294967297); print srand(5)}'])
C('u-argv-new',['BEGIN{ARGV[2]="in2.txt"; ARGC=3} {print FILENAME, $0}','in1.txt'],'',{'in1.txt':'a\n','in2.txt':'b\n'})
C('u-environ-delete',['BEGIN{delete ENVIRON["HOME"]; print ("HOME" in ENVIRON)}'])
C('u-nbsp-fs',['{print NF}'],'a\u00a0b\n')
C('u-para-dollar0',['BEGIN{RS=""} {print $2, NF}'],'a b\nc d\n\ne f\n')
C('u-getline-cmd-nr',['{ "echo zz" | getline v; print NR, v}'],'a\nb\n')
C('u-close-input',['BEGIN{getline x < "in1.txt"; close("in1.txt"); print (getline x < "in1.txt"), x}'],'',{'in1.txt':'one\ntwo\n'})
C('u-invalid-utf8',['{print length($0); print $0}'],'\xff\n')
C('u-invalid-re',['{print match($0, /./), RLENGTH}'],'\xff\n')
C('u-crlf-field',['{print length($1), "["$1"]"}'],'a\r\n')
C('u-srand-time-ret',['BEGIN{print srand() > 1000000000}'])
C('u-rand-range',['BEGIN{srand(3); m=0; for(i=0;i<1000;i++){r=rand(); if(r>=m) m=r} print m<1}'])
C('u-print-ors-file',['BEGIN{ORS=";"; print "x" > "o.txt"}'])
C('u-printf-ors',['BEGIN{ORS=";"; printf "x"}'])
C('u-substr-start0',['BEGIN{print substr("abc",0), substr("abc",0,1)}'])
C('u-index-empty2',['BEGIN{print index("",""), index("","a")}'])
C('u-split-empty-sep-empty',['BEGIN{print split("",a,"")}'])
C('u-match-anchor-nl',['BEGIN{RS=""} {print match($0,/^c/), match($0,/b$/)}'],'a b\nc d\n')
C('u-fs-regex-anchor',['-F','^a','{print NF, $1, $2}'],'aab\n')
C('u-gsub-dollar0-nf',['{gsub(/ /,"  "); print NF}'],'a b\n')
C('u-delete-then-in',['BEGIN{a[1]=1; delete a; print (1 in a), length(a)}'])
C('u-assign-chain-field',['{$1=$2="z"; print}'],'a b\n')
C('u-compound-field',['{$1+=5; print}'],'10 b\n')
C('u-postinc-val',['BEGIN{i=5; j=i++; print i, j}'])
C('u-ternary-assign',['BEGIN{x=1?2:3; print x}'])
C('u-pattern-range-expr',['NR==2, NR==3 {print}'],'a\nb\nc\nd\n')
C('u-range-same-line',['/a/,/a/ {print}'],'a\nb\na\n')
C('u-exit-in-pattern',['NR==2{exit} {print} END{print "E"}'],'a\nb\nc\n')
results=[]
for name,args,inp,files in CASES:
    td=tempfile.mkdtemp(dir=D)
    for fn,content in files.items():
        with open(os.path.join(td,fn),'w') as fh: fh.write(content)
    inp_b = inp.encode('utf-8', 'surrogateescape') if isinstance(inp,str) else inp
    try:
        p=subprocess.run([BAWK]+args,input=inp_b,capture_output=True,timeout=10,cwd=td)
        rc,out,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired:
        rc,out,err='timeout',b'',b''
    side={}
    for fn in sorted(os.listdir(td)):
        if fn not in files:
            try: side[fn]=open(os.path.join(td,fn),'rb').read().decode('utf-8','surrogateescape')
            except Exception: pass
    results.append({'case':name,'args':args,'stdin':inp,'files':files,'bawk':{'rc':rc,'stdout':out.decode('utf-8','surrogateescape'),'stderr':err.decode('utf-8','surrogateescape'),'side':side}})
    print(name, rc, repr(out[:110]), repr(err[:110]), side if side else '')
    shutil.rmtree(td,ignore_errors=True)
json.dump(results,open(D+'/probe8-results.json','w'),indent=1)
print('PROBE8DONE', len(results))

import json, subprocess, os, tempfile, shutil
D='/media/vdb/xiaohuoji-work/bawk-51267'
BAWK=D+'/bin/bawk'
CASES=[]
def C(name,args,inp='',files=None): CASES.append((name,args,inp,files or {}))
C('y-var-load1',['BEGIN{print 1; a=1; a[1]=2}'])
C('y-var-load2',['BEGIN{print 1; a[1]=2; print a}'])
C('y-var-load3',['{a[1]=2} BEGIN{print 1; a=1}'],'x\n')
C('y-var-load4',['BEGIN{a=1} {a[1]=2}'],'x\n')
C('y-var-func-order',['function f(){a[1]=2} BEGIN{print 1; a=1}'])
C('y-var-dead',['BEGIN{print 1; if(0){a=1; a[1]=2} print 2}'])
C('y-pc-neg',['BEGIN{printf "%c\\n", -1}'])
C('y-pc-big',['BEGIN{printf "%c\\n", 1114112}'])
C('y-pc-surrogate',['BEGIN{printf "%c\\n", 55296}'])
C('y-pc-str-uni',['BEGIN{s=sprintf("%c", "éx"); print length(s)}'])
C('y-pc-width-uni',['BEGIN{printf "[%5c]\\n", 256}'])
C('y-len-uni',['BEGIN{print length("héllo")}'])
C('y-substr-uni',['BEGIN{print substr("héllo",2,1), substr("héllo",3,2)}'])
C('y-index-uni',['BEGIN{print index("héllo","l")}'])
C('y-split-uni',['BEGIN{n=split("héllo",a,""); print n, a[2]}'])
C('y-fs-empty-uni',['-F','','{print NF, $2}'],'hé\n')
C('y-match-uni',['BEGIN{print match("héllo",/l/), RSTART, RLENGTH}'])
C('y-match-dot-uni',['BEGIN{print match("é",/./), RLENGTH}'])
C('y-upper-uni',['BEGIN{print toupper("é"), tolower("É")}'])
C('y-printf-s-uni',['BEGIN{printf "[%5s][%.1s]\\n", "é", "éx"}'])
C('y-srand-wrap0',['BEGIN{srand(4294967296); print rand()}'])
C('y-srand-frac15',['BEGIN{srand(1.5); print rand()}'])
C('y-srand-negfrac',['BEGIN{srand(-0.5); print rand()}'])
C('y-printf-redir-nofmt',['BEGIN{printf > "o.txt"}'])
C('y-scalar-to-arrparam',['function f(a){a[1]=1} BEGIN{x=1; f(x)}'])
C('y-arrparam-elem',['function f(a){a[1]=1} BEGIN{x[1]=0; f(x[1])}'])
C('y-getline-var-eof-nr',['{getline x; print NR}'],'a\n')
C('y-sub-repl-num',['BEGIN{s="a1"; sub(/1/, 22, s); print s}'])
C('y-gsub-field-kind',['{gsub(/1/,"2",$1); print ($1>9)}'],'10\n')
C('y-convfmt-subscript',['BEGIN{CONVFMT="%.2f"; a[1.2345]=1; for(k in a) print k}'])
C('y-ofmt-printf-s',['BEGIN{OFMT="%.2f"; printf "%s\\n", 1.2345}'])
C('y-print-strnum-ofmt',['BEGIN{OFMT="%.2f"} {print $1}'],'1.2345\n')
C('y-cmp-nan',['BEGIN{x=sqrt(-1); print (x==x), (x<1), (x>1), (x?1:0)}'])
C('y-mod-frac',['BEGIN{print 5.5%2, -5.5%2}'])
C('y-pow-neg-frac',['BEGIN{print (-8)^(1/3)}'])
C('y-field-assign-nf',['{print ($3="z"), NF, $0}'],'a b\n')
C('y-dollar0-rebuild-ofs',['BEGIN{OFS="-"} {$1=$1; print}'],'a b\n')
C('y-nf-same',['{NF=NF; print}'],'a  b\n')
C('y-assign-fs-field',['{FS=":"; print $2}'],'a:b\nc:d\n')
C('y-rs-assign-mid',['BEGIN{RS=";"} {print NR": "$0; RS="\\n"}'],'a;b\nc;d\n')
C('y-exit-code-neg',['BEGIN{exit -1}'])
C('y-print-empty-list',['{print}'],'\n')
C('y-pattern-expr-func',['function t(){return NR==2} t(){print}'],'a\nb\nc\n')
C('y-in-forin-mod',['BEGIN{a[1]=1;a[2]=2; for(k in a){a[3]=3} print length(a)}'])
C('y-sprintf-star-neg',['BEGIN{printf "[%*d]\\n", -5, 3}'])
C('y-sprintf-prec-neg',['BEGIN{printf "[%.*f]\\n", -1, 1.2345}'])
C('y-printf-hash',['BEGIN{printf "%#x %#o %#g\\n", 255, 8, 1.5}'])
C('y-length-num-convfmt',['BEGIN{CONVFMT="%.2f"; print length(1.2345)}'])
C('y-substr-num',['BEGIN{print substr(12345,2,2)}'])
C('y-split-numstr',['BEGIN{n=split(12321,a,"2"); print n, a[1], a[2]}'])
results=[]
for name,args,inp,files in CASES:
    td=tempfile.mkdtemp(dir=D)
    for fn,content in files.items():
        with open(os.path.join(td,fn),'w') as fh: fh.write(content)
    try:
        p=subprocess.run([BAWK]+args,input=inp,capture_output=True,text=True,timeout=10,cwd=td)
        rc,out,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired:
        rc,out,err='timeout','',''
    side={}
    for fn in sorted(os.listdir(td)):
        if fn not in files:
            try: side[fn]=open(os.path.join(td,fn)).read()
            except Exception: pass
    results.append({'case':name,'args':args,'stdin':inp,'files':files,'bawk':{'rc':rc,'stdout':out,'stderr':err,'side':side}})
    print(name, rc, repr(out[:90]), repr(err[:120]), side if side else '')
    shutil.rmtree(td,ignore_errors=True)
json.dump(results,open(D+'/probe7-results.json','w'),indent=1)
print('PROBE7DONE', len(results))

import json, subprocess, os, tempfile, shutil
D='/media/vdb/xiaohuoji-work/bawk-51267'
BAWK=D+'/bin/bawk'
CASES=[]
def C(name,args,inp='',files=None): CASES.append((name,args,inp,files or {}))
C('z-both1',['function f(a){print a[1]; print a} BEGIN{x[1]=9; f(x)}'])
C('z-both2',['function f(a){print a; a[1]=1} BEGIN{f(5)}'])
C('z-both3',['function f(a){print a; a[1]=1} BEGIN{f(x)}'])
C('z-both4',['function f(a){print a; a[1]=1} BEGIN{print 1}'])
C('z-both5',['function f(a){a[1]=1; print a} BEGIN{x[1]=9; f(x)}'])
C('z-length-mark',['BEGIN{print length(a); a=5; print a}'])
C('z-virgin-scalar-param',['function f(a){print a} BEGIN{f(x); x[1]=2; print x[1]}'])
C('z-split0',['BEGIN{print split()}'])
C('z-substr0',['BEGIN{print substr()}'])
C('z-printf0',['BEGIN{printf}'])
C('z-printf-paren0',['BEGIN{printf()}'])
C('z-sub-lit',['BEGIN{print sub(/a/,"b",1)}'])
C('z-split-elem',['BEGIN{split("a,b",x[1],",")}'])
C('z-param-substr',['function f(substr){return substr} BEGIN{print f(3)}'])
C('z-nextfile-func',['function f(){nextfile} {f()}'],'a\n')
C('z-getline-var-nr',['{getline x; print NR, FNR, $0, x}'],'a\nb\nc\n')
C('z-getline-begin-missing',['BEGIN{getline; print "got"}','nope.txt'])
C('z-pf-dotdot',['BEGIN{printf "%5.2.3f\\n", 1.234}'])
C('z-pf-n',['BEGIN{printf "%n\\n", 1}'])
C('z-parenlist-add',['BEGIN{print (1,2)+3}'])
C('z-print-dir',['BEGIN{print "x" > "/tmp"}'])
C('z-close-empty',['BEGIN{print close("")}'])
C('z-fflush-file',['BEGIN{print "x" > "o.txt"; print fflush("o.txt")}'])
C('z-srand-wrap',['BEGIN{srand(4294967297); print rand()}'])
C('z-srand1-first',['BEGIN{print rand()}'])
C('z-index-num',['BEGIN{print index(12321, 2)}'])
C('z-split-re-dot',['BEGIN{n=split("axb",a,/./); print n}'])
C('z-match-num',['BEGIN{print match("a1b", 1)}'])
C('z-tolower-num',['BEGIN{print tolower(123)}'])
C('z-elem-inc',['BEGIN{a[1]++; print a[1], length(a)}'])
C('z-delete-reuse',['BEGIN{a[1]=1; delete a; a[2]=2; print length(a), a[2]}'])
C('z-str-nul',['BEGIN{s="a\\x00b"; print length(s)}'])
C('z-pf-c256',['BEGIN{printf "%c\\n", 256}'])
C('z-pf-prec0',['BEGIN{printf "[%.0d][%5.0d]\\n", 0, 0}'])
C('z-f-stdin-err',['-f','-'],'BEGIN{\nprint 1+\n}\n')
C('z-range-in',['BEGIN{a[2]=1} NR in a, NR==3 {print}'],'x\ny\nz\nw\n')
C('z-getline-dir',['BEGIN{print (getline x < "/tmp")}'])
C('z-system-signal',['BEGIN{print system("kill -TERM $$")}'])
C('z-substr-neglen',['BEGIN{print "["substr("abc",0,-1)"]"}'])
C('z-print-redir-expr',['BEGIN{f="o.txt"; print "x" > f}'])
C('z-printf-redir-paren',['BEGIN{printf("%s\\n", "x") > "o.txt"}'])
C('z-length-call-arg',['BEGIN{a[1]=1; print length(a[1])}'])
C('z-in-parenlist-err',['BEGIN{a[1,2]=1; print (1,2) in a}'])
C('z-assign-arrayelem-chain',['BEGIN{a[1]=b[1]=5; print a[1], b[1]}'])
C('z-field-of-field',['{print $$1}'],'2 x\n')
C('z-dollar-paren-expr',['{print $(NF)}'],'a b c\n')
C('z-neg-field-assign',['{$-1="x"}'],'a b\n')
C('z-nf-neg-expr',['{NF=0-1}'],'a b\n')
C('z-exit-in-end-fatal2',['END{exit 3} END{print 1/0}'])
C('z-beginfile-var',['BEGIN{BEGINFILE=1} BEGINFILE{print "BF"}'],'x\n')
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
json.dump(results,open(D+'/probe6-results.json','w'),indent=1)
print('PROBE6DONE', len(results))

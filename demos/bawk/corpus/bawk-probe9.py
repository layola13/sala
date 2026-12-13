import json, subprocess, os, tempfile, shutil
D='/media/vdb/xiaohuoji-work/bawk-51267'
BAWK=D+'/bin/bawk'
CASES=[]
def C(name,args,inp='',files=None): CASES.append((name,args,inp,files or {}))
C('v-continue-out',['{continue}'],'a\n')
C('v-func-noname',['function (){return 1}'])
C('v-func-kwname',['function print(){return 1}'])
C('v-begin-nobrace',['BEGIN print 1'])
C('v-semi-top',[';'])
C('v-esc1',['BEGIN{s="\\x414"; print length(s)}'])
C('v-esc2',['BEGIN{s="\\x4"; print length(s)}'])
C('v-esc3',['BEGIN{s="\\400"; print length(s)}'])
C('v-esc4',['BEGIN{print "\\xff"}'])
C('v-esc5',['BEGIN{s="\\8"; print length(s), s}'])
C('v-esc6',['BEGIN{s="a\\\nb"; print length(s)}'])
C('v-re-caret-star',['BEGIN{print match("a", "^*")}'])
C('v-re-word-class',['BEGIN{print match("a", "[[:word:]]")}'])
C('v-fs-vtab',['{print NF}'],'a\vb\fc\n')
C('v-beyond-cmp',['{print ($5==0), ($5=="")}'],'a b\n')
C('v-field-uninit',['{$1=u; print ($1==0), ($1=="")}'],'x\n')
C('v-nf-val',['{print (NF=1.5), NF}'],'a b c\n')
C('v-nr-frac',['{NR=1.5; print NR}'],'a\nb\n')
C('v-v-array',['-v','a=1','BEGIN{a[1]=2; print a[1]}'])
C('v-f-then-v',['-f','prog.awk','-v','x=5','in1.txt'],'',{'prog.awk':'{print x}\n','in1.txt':'z\n'})
C('v-dashdash-alone',['--'])
C('v-pf-05s',['BEGIN{printf "[%05s]\\n", "x"}'])
C('v-pf-5pct',['BEGIN{printf "[%5%]\\n"}'])
C('v-repl-trail',['BEGIN{s="a"; sub(/a/,"x\\\\",s); print s}'])
C('v-repl-trail-posix',['--posix','BEGIN{s="a"; sub(/a/,"x\\\\",s); print s}'])
C('v-sub-empty',['BEGIN{s="ab"; print sub(/x*/,"-",s), s}'])
C('v-forin-key-kind',['BEGIN{a[10]=1; for(k in a) print (k>9), (k>"9")}'])
C('v-fatal-flush',['BEGIN{print "x" > "o.txt"; print 1/0}'])
C('v-getline-begin-var',['BEGIN{getline x; print NR, x} {print NR, $0}'],'a\nb\n')
C('v-sin-inf',['BEGIN{print sin(1e308*10)}'])
C('v-match-nul',['BEGIN{s="a\\x00b"; print match(s,/b/), match(s,/a.b/)}'])
C('v-empty-subscript',['BEGIN{a[]=1}'])
C('v-in-num',['BEGIN{print (1 in 5)}'])
C('v-split-numtarget',['BEGIN{split("a",1)}'])
C('v-convfmt-d',['BEGIN{CONVFMT="%d"; x=1.5; print x ""}'])
C('v-ofmt-x',['BEGIN{OFMT="%x"; print 255.5}'])
C('v-ofmt-lit',['BEGIN{OFMT="abc"; print 1.5}'])
C('v-ofmt-two',['BEGIN{OFMT="%f %f"; print 1.5}'])
C('v-convfmt-s',['BEGIN{CONVFMT="<%s>"; x=1.5; print x ""}'])
C('v-deep-recursion',['function f(n){return n<=0?0:f(n-1)+1} BEGIN{print f(5000)}'])
C('v-assign-target-order',['BEGIN{a=1; a[1]=nosuch(1)}'])
C('v-call-arg-order',['BEGIN{a=1; nosuch(a[1])}'])
C('v-print-printf-mix',['BEGIN{printf "a"; print "b"}'])
C('v-exit-noexpr-end',['{exit} END{print "E"}'],'a\nb\n')
C('v-getline-eof-var',['BEGIN{getline x < "in1.txt"; getline x < "in1.txt"; print "["x"]"}'],'',{'in1.txt':'only\n'})
C('v-close-stdout',['BEGIN{print close("/dev/stdout")}'])
C('v-fflush-stdout-name',['BEGIN{print fflush("/dev/stdout")}'])
C('v-system-cmd-out',['BEGIN{system("echo hi")}'])
C('v-rs-char-uni',['BEGIN{RS="é"} {print NR": "$0}'],'aébé')
C('v-fs-uni-sep',['BEGIN{FS="é"} {print NF, $2}'],'aéb\n')
C('v-length-convfmt-int',['BEGIN{print length(1000000)}'])
C('v-substr-start-frac-neg',['BEGIN{print substr("abcd",-1.5,2)}'])
results=[]
for name,args,inp,files in CASES:
    td=tempfile.mkdtemp(dir=D)
    for fn,content in files.items():
        with open(os.path.join(td,fn),'w') as fh: fh.write(content)
    try:
        p=subprocess.run([BAWK]+args,input=inp.encode(),capture_output=True,timeout=15,cwd=td)
        rc,out,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired:
        rc,out,err='timeout',b'',b''
    side={}
    for fn in sorted(os.listdir(td)):
        if fn not in files:
            try: side[fn]=open(os.path.join(td,fn),'rb').read().decode('utf-8','surrogateescape')
            except Exception: pass
    results.append({'case':name,'args':args,'stdin':inp,'files':files,'bawk':{'rc':rc,'stdout':out.decode('utf-8','surrogateescape'),'stderr':err.decode('utf-8','surrogateescape'),'side':side}})
    print(name, rc, repr(out[:100]), repr(err[:120]), side if side else '')
    shutil.rmtree(td,ignore_errors=True)
json.dump(results,open(D+'/probe9-results.json','w'),indent=1)
print('PROBE9DONE', len(results))

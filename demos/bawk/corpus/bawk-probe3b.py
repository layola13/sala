import subprocess,os,tempfile,json
B='/media/vdb/xiaohuoji-work/bawk-51267/bin/bawk'
def run(args,inp='',files=None):
    with tempfile.TemporaryDirectory() as d:
        for k,v in (files or {}).items():
            open(os.path.join(d,k),'w').write(v)
        p=subprocess.run([B]+args,input=inp,capture_output=True,text=True,timeout=10,cwd=d)
        side={f:open(os.path.join(d,f)).read() for f in os.listdir(d) if f not in (files or {})}
        return {'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'side':side}
cases=[
 ('forin-numkeys',['BEGIN{a[3]=1;a[1]=1;a[20]=1;a[100]=1;a[0]=1;a[-1]=1;a[2.5]=1;a[1.5]=1; for(k in a) print k}'],''),
 ('forin-insert-rev',['BEGIN{a["c"]=1;a["b"]=1;a["a"]=1;a["aa"]=1;a["A"]=1; for(k in a) print k}'],''),
 ('forin-mixed',['BEGIN{a["x1"]=1;a[5]=1;a["05"]=1;a["x"]=1; for(k in a) print k}'],''),
 ('srand-ret-seq',['BEGIN{print srand(42); print srand(7); print srand()}'],''),
 ('srand-noarg-seq',['BEGIN{srand(); print rand(),rand(),rand()}'],''),
 ('srand1-seq',['BEGIN{srand(1); print rand(),rand(),rand()}'],''),
 ('intfmt-thresh',['BEGIN{print 1e23; print 1e24; print 1.5e21; print 12345678901234567890; print 2^64; print 999999999999999999999}'],''),
 ('intfmt-ofmt',['BEGIN{OFMT="%.2f"; print 2.5; print 1e20; print 100000.5}'],''),
 ('intfmt-convfmt',['BEGIN{CONVFMT="%.2f"; print (1.5e20 ""); print (2.5 ""); print (0.00001 "")}'],''),
 ('empty-re-reuse',['BEGIN{print ("abc" ~ /b/); print ("xyz" ~ //); print ("b" ~ //)}'],''),
 ('fs-regex-val',['BEGIN{FS=/:/; print "["FS"]"} {print NF}'],'a0b\n'),
 ('sub-amp-posix2',['--posix',r'BEGIN{s="a"; sub(/a/,"\\&\\&",s); print s}'],''),
 ('sub-amp-nonposix2',[r'BEGIN{s="a"; sub(/a/,"\\&\\&",s); print s}'],''),
 ('sub-amp-plain-posix',['--posix',r'BEGIN{s="a"; sub(/a/,"&",s); print s}'],''),
 ('rs-regex-class',['BEGIN{RS="[0-9]"} {print NR": "$0}'],'a1b2c'),
 ('rs-regex-plus',['BEGIN{RS="a+"} {print NR": "$0}'],'xaay'),
 ('environ-read',['BEGIN{print (length(ENVIRON["HOME"])>0)}'],''),
 ('undef-partial',['BEGIN{print 1; nosuch()}'],''),
 ('safe-partial',['-safe','BEGIN{print 1; system("echo hi")}'],''),
 ('backslash-d-literal',[r'BEGIN{print match("d",/\d/), match("1",/\d/)}'],''),
 ('getline-eof-retain',['BEGIN{while((getline x < "in1.txt")>0){} print "["x"]"}'],'',{'in1.txt':'only\n'}),
 ('close-opened',['BEGIN{print "x" > "f"; print close("f"); print close("f")}'],''),
 ('file-truncate',['BEGIN{print "a" > "f"; close("f"); print "b" > "f"}'],''),
 ('file-append',['BEGIN{print "a" > "f"; close("f"); print "b" >> "f"}'],''),
 ('end-partial-err',['END{print 1; print 1/0; print 2}'],'x\n'),
 ('beginfile-var',['BEGIN{BEGINFILE=1} BEGINFILE{print "BF"} {print}'],'x\n'),
 ('printf-e-g',['BEGIN{printf "%e %E %g %G\\n", 12345.678, 12345.678, 0.0000123, 100000}'],''),
 ('numfmt-neg-int',['BEGIN{print -1e21; print -0.5; print 1e-7; print 123.456e10}'],''),
 ('strnum-field-assign',['-F:','{$1=$1; print ($1>"9")}'],'10:9\n'),
 ('strnum-concat',['-F:','{x=$1 ""; print (x>"9")}'],'10:9\n'),
 ('strnum-arith',['-F:','{x=$1+0; print (x>"9")}'],'10:9\n'),
 ('cmp-str-const-num',['BEGIN{print ("10" > 9), (10 > "9"), ("10" > "9")}'],''),
 ('match-empty-dynamic',['BEGIN{print match("abc",""), RSTART, RLENGTH}'],''),
 ('gsub-amp-repl',[r'BEGIN{s="ab"; gsub(/./,"[&]",s); print s}'],''),
 ('nr-in-end-empty',['END{print NR,FNR}'],''),
 ('printf-f-int',['BEGIN{printf "%f|%.0f|%g\\n", 2, 2.5, 1e20}'],''),
 ('convfmt-substr',['BEGIN{CONVFMT="%.2f"; print substr(1.2345,1,3)}'],''),
 ('field-assign-strnum',['-F:','{$2=9; print ($1>$2)}'],'10:9\n'),
 ('split-num-sep',['BEGIN{n=split("a1b",a,1); print n,a[1],a[2]}'],''),
 ('length-array',['BEGIN{a[1]=1; print length(a)}'],''),
]
out=[]
for name,args,inp,*rest in cases:
    r=run(args,inp,rest[0] if rest else None)
    out.append({'case':'x3b-'+name,'args':args,'stdin':inp,'bawk':r})
    print(name,'rc=',r['rc'],'out=',repr(r['stdout']),'err=',repr(r['stderr']),'side=',r['side'] if r['side'] else '')
json.dump(out,open('/media/vdb/xiaohuoji-work/bawk-51267/probe3b-results.json','w'),ensure_ascii=False,indent=1)
print('TOTAL',len(out))

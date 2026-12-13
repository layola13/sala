import subprocess,os,tempfile,json,time
B='/media/vdb/xiaohuoji-work/bawk-51267/bin/bawk'
def run(args,inp=''):
    with tempfile.TemporaryDirectory() as d:
        p=subprocess.run([B]+args,input=inp,capture_output=True,text=True,timeout=10,cwd=d)
        return {'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
cases=[
 ('rs-dot-axb',['BEGIN{RS="."} {print NR": "$0}'],'axb'),
 ('rs-ac-regex',['BEGIN{RS="a.c"} {print NR": "$0}'],'xabcYaxcZ'),
 ('rs-bad-regex',['BEGIN{RS="["} {print NR": "$0}'],'a[b'),
 ('rs-star-lit',['BEGIN{RS="*"} {print NR": "$0}'],'a*b'),
 ('forin-determinism1',['BEGIN{a["b"]=1;a["a"]=1;a[10]=1;a[2]=1;a["c"]=1;a[1.5]=1; for(k in a) print k}'],''),
 ('forin-determinism2',['BEGIN{a["b"]=1;a["a"]=1;a[10]=1;a[2]=1;a["c"]=1;a[1.5]=1; for(k in a) print k}'],''),
 ('length-array3',['BEGIN{a[1]=1;a[2]=1;a["x"]=1; print length(a)}'],''),
 ('srand-time1',['BEGIN{srand(); print rand()}'],''),
 ('fmt-boundary',['BEGIN{print 999999.5; print 9999999.5; print 0.0001; print 0.000123456; print 123456.7}'],''),
 ('key-third',['BEGIN{a[1/3]=1; for(k in a) print k}'],''),
 ('key-negzero',['BEGIN{a[-0]=1; for(k in a) print k}'],''),
 ('Ft-fsval',['-F','t','BEGIN{print length(FS), FS=="\\t"}'],''),
 ('Ft-fsval-posix',['--posix','-F','t','BEGIN{print length(FS), FS}'],''),
 ('sub-bs-posix',['--posix',r'BEGIN{s="a"; sub(/a/,"\\\\",s); print length(s)}'],''),
 ('sub-bs-nonposix',[r'BEGIN{s="a"; sub(/a/,"\\\\",s); print length(s)}'],''),
 ('sub-backref-posix',['--posix',r'BEGIN{s="ab"; sub(/(a)b/,"\\1x",s); print s}'],''),
 ('exitcode-syntax',['BEGIN{print 1 print}'],''),
 ('warn-rc',['BEGIN{print sqrt(-1)}'],''),
 ('printf-s-numfmt',['BEGIN{printf "%s|%s\\n", 1/3, 100000.5}'],''),
 ('print-integral-neg',['BEGIN{print -2.0; print 2.0; print 1e6+0.5}'],''),
 ('strnum-after-substr',['-F:','{x=substr($1,1,2); print (x>"9")}'],'10:9\n'),
 ('strnum-split',['BEGIN{split("10:9",a,":"); print (a[1]>"9"), (a[1]>9)}'],''),
 ('strnum-getline',['BEGIN{getline x < "in1.txt"; print (x>"9")}'],''),
 ('cmp-uninit-num',['BEGIN{print (u<1),(u<""),(u==0)}'],''),
 ('div-mod-neg',['BEGIN{print -7%3, 7%-3, -7/2}'],''),
]
out=[]
for name,args,inp in cases:
    r=run(args,inp)
    out.append({'case':'x3c-'+name,'args':args,'stdin':inp,'bawk':r})
    print(name,'rc=',r['rc'],'out=',repr(r['stdout']),'err=',repr(r['stderr']))
time.sleep(2)
r=run(['BEGIN{srand(); print rand()}'])
out.append({'case':'x3c-srand-time2','args':['BEGIN{srand(); print rand()}'],'stdin':'','bawk':r})
print('srand-time2 (after 2s)','rc=',r['rc'],'out=',repr(r['stdout']))
json.dump(out,open('/media/vdb/xiaohuoji-work/bawk-51267/probe3c-results.json','w'),ensure_ascii=False,indent=1)
print('TOTAL',len(out))

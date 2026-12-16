import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
CELLS = [
 ('1+2','null'),('0.1+0.2','null'),('1-2','null'),('2*3','null'),('7/2','null'),('1/0','null'),('0/0','null'),
 ('5%3','null'),('-5%3','null'),('5%-3','null'),('5.9%2','null'),('5%0','null'),('5%0.5','null'),('1e308*10','null'),('1e308+1e308','null'),('-1e308*10','null'),
 ('-0','null'),('-(0)','null'),('0*-1','null'),('-5','null'),('-(1+2)','null'),('- -5','null'),('-(length)','[1,2,3]'),
 ('null+1','null'),('1+null','null'),('null+null','null'),('"a"+"b"','null'),('[1,2]+[3]','null'),
 ('{a:1,b:2}+{b:3,c:4}','null'),('true+1','null'),('"a"+1','null'),('[1]+1','null'),
 ('[1,2,2,3]-[2]','null'),('[[1],[2]]-[[1]]','null'),('"a"-"b"','null'),('{}-{}','null'),
 ('"ab"*3','null'),('3*"ab"','null'),('"ab"*0','null'),('"ab"*-1','null'),('"ab"*2.5','null'),('"ab"*2.9','null'),
 ('{a:{x:1,y:2}}*{a:{y:3,z:4}}','null'),('{a:1}*{a:{b:2}}','null'),('"a/b/c"/"/"','null'),('"abc"/""','null'),('""/"/"','null'),('"a//b"/"/"','null'),('"/a"/"/"','null'),('"a/"/"/"','null'),('[1]/[2]','null'),
 ('1<2','null'),('2<=2','null'),('3>4','null'),('3>=3','null'),('1!=2','null'),('1==1.0','null'),('0.1+0.2==0.3','null'),('"a"<"b"','null'),('null<false','null'),('1<"a"','null'),('[1]<[1,0]','null'),('9007199254740993==9007199254740992','null'),('9007199254740993+0==9007199254740992','null'),
 ('1 and 2','null'),('false and 2','null'),('null or 2','null'),('1 or 2','null'),('(1,2) and (true,false)','null'),('(false,null) or (1,2)','null'),
 ('false // 5','null'),('null // 5','null'),('0 // 5','null'),('"" // 5','null'),('(false,3) // 5','null'),('(1,2) // 5','null'),('[] // 5','null'),
 ('(1,2)+(10,20)','null'),('[(1,2)+(10,20)]','null'),('1+2*3','null'),('(1+2)*3','null'),('10-4-3','null'),('2*3%4','null'),('1<2==true','null'),('2==2==true','null'),
 ('not','true'),('not','false'),('not','0'),('not','null'),('.a|not','{"a":false}'),
 ('select(.>1)','1'),('select(.>1)','2'),('select(.a)','{"a":1}'),('select(.[]==2)','[1,2]'),('select(.a>1 and .b<5)','{"a":2,"b":3}'),('select(.a>1 and .b<5)','{"a":2,"b":9}'),('.[]|select(.>1)','[1,2,3]'),('select((.a//0)>1)','{"a":null}'),
 ('{a:1+2}','null'),('{a:(1+2)}','null'),('{a:.x//9}','{"x":null}'),('{a:(.x//9)}','{"x":null}'),('[1+2,3*4]','null'),('.a+1','{"a":5}'),('.a+.b','{"a":1,"b":2}'),
 ('1 + -2','null'),('1+-2','null'),('length+1','[1,2]'),('.a==.b','{"a":[1,2],"b":[1,2]}'),
 ('9007199254740993+0','null'),('1e100*10','null'),('5/2*2','null'),('1//2//3','null'),('false//false//7','null'),('1e999','null'),('1e999+0','null'),('0.5+0.25','null'),('1/3','null'),('2/3','null'),('100000000*100000000','null'),('1e-7','null'),('1e-7+0','null'),('0.000001+0','null'),('123456789*9','null'),
 ('"a"*"b"','null'),('{}*[]','null'),('[]*2','null'),('true*2','null'),('null*2','null'),('null-1','null'),('1-null','null'),('null/null','null'),('null%2','null'),('2%null','null'),
 ('1+','null'),('1++2','null'),('*2','null'),('1 2','null'),('1 and','null'),('and','null'),('or','null'),('1 or or 2','null'),('.a+','{"a":1}'),('select()','1'),('-(.a)','{"a":"s"}'),('-.a','{"a":3}'),
 ('.a.b+1','{"a":{"b":2}}'),('(.a,.b)+10','{"a":1,"b":2}'),('[.[]+1]','[1,2]'),('{s:(.a+.b)}','{"a":1,"b":2}'),('1,2+3,4','null'),('1+2,3+4','null'),('.[]|select(.%2==0)','[1,2,3,4]'),
 ('"x"+"y"*2','null'),('1+2==3','null'),('1+2<4 and 5>3','null'),('false or true and false','null'),('true or false and false','null'),('1//2+3','null'),('null//2+3','null'),('-2*3','null'),('2*-3','null'),('10%3*2','null'),
 ('{a:1}+{a:2,b:3}','null'),('[[1,2],[3]]+[[4]]','null'),('"é"*2','null'),('"aé"/""','null'),('length','-5'),('length','-5.5'),('(-5.5)|length','null'),('(-(1+2))|length','null'),
 ('(1,2)+(.a,.b+1)','{"a":10,"b":"s"}'),('(.a,.b+1)+(10,20)','{"a":1,"b":"s"}'),
 ('(true,false) and (1,2)','null'),('(false,true) and (1,2)','null'),('(false,true) or (1,2)','null'),('(1,false) or (true,false)','null'),('(1,2) or (true,false)','null'),
 ('select(.a+1>2)','{"a":2}'),('select(.a+1>2)','{"a":0}'),
 ('[[1],[2]]','null'),('[[[1]]]','null'),('[[1,2],[3]]+[[4]]','null'),('[[1],[2]]-[[1]]','null'),
 ('(1,2)+(10,"x")','null'),('(1,"a")+(10,20)','null'),('(1,2,3)+(10,"x",20)','null'),
 ('0.1==(0.1+0)','null'),('0.30000000000000004==(0.1+0.2)','null'),('1e999==1e999','null'),('0.1+0.2>0.3','null'),
 ('-0==0','null'),('-0<0','null'),('(0*-1)==0','null'),('-(0)==0','null'),
 ('"a/b"/"/"|length','null'),('["a","b"]|.[0]+.[1]','null'),('(.[])+(.[])','["a","b"]'),
 ('1e308*10==1.7976931348623157e308','null'),('(1e308*10)+0','null'),('5%0.5','null'),('5.5%2.5','null'),
 ('{a:1}=={a:1}','null'),('{a:1,b:2}=={b:2,a:1}','null'),('[1,[2]]==[1,[2]]','null'),
 ('select(.[]|select(.>1))','[1,2]'),('select(.[]|select(.>5))','[1,2]'),
 ('1+2+3+4','null'),('100/10/2','null'),('2*3*4','null'),('1-2-3-4','null'),('16/4/2','null'),
 ('.a+.b+.c','{"a":1,"b":2,"c":3}'),('-(1+2)*3','null'),('-(1+2)+10','null'),
 ('(1e308*10)-(1e308*10)','null'),('(1e308*10)*0','null'),('(1e308*10)/(1e308*10)','null'),
 ('(1e308*10)==1e999','null'),('(1e308*10)==(1e308*10)','null'),('((1e308*10)*0)==((1e308*10)*0)','null'),
 ('((1e308*10)*0)<1','null'),('((1e308*10)*0)<((1e308*10)*0)','null'),('1<((1e308*10)*0)','null'),
 ('(1e308*10)%7','null'),('1e20%7','null'),('9007199254740993%7','null'),('((1e308*10)*0)%3','null'),('3%((1e308*10)*0)','null'),
 ('((1e308*10)*0)+1','null'),('-((1e308*10)*0)','null'),('((1e308*10)*0)|length','null'),
 ('"a"*((1e308*10)*0)','null'),('[((1e308*10)*0)]','null'),('select(((1e308*10)*0))','null'),('((1e308*10)*0)//5','null'),
 ('(1e308*10)/2','null'),('2/(1e308*10)','null'),('(1e308*10)>1e308','null'),('1e999<2e999','null'),
 ('((.a,.b+1)//5)','{"a":1,"b":"s"}'),('((.a,.b+1)//5)','{"a":false,"b":"s"}'),
 ('select((.a,.b+1))','{"a":1,"b":"s"}'),('(.a,.b+1)|.+1','{"a":1,"b":"s"}'),
 ('-(1,"a")','null'),('[(.a,.b+1)]','{"a":1,"b":"s"}'),('{v:(.a,.b+1)}','{"a":1,"b":"s"}'),
 ('(.[]|.a)','[{"a":1},2]'),('(.[]|select(.>1))','[1,"s"]'),
]
def run(binpath, f, inp):
    p = subprocess.run([str(binpath),'-c',f], input=inp.encode(), capture_output=True)
    return p.returncode, p.stdout
# Oracle: bjq is primary ground truth (muse 53448 atomic model); exact
# rc+stdout against bjq gates the run. jq is reported for information:
# jq-divergent cells are expected wherever bjq and jq disagree.
BJQ = '/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq'
fails = []
jq_fails = []
for name, binpath in [('asm', Path("/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-asm-buf9")), ('llvm', Path("/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-llvm-buf9"))]:
    for f, inp in CELLS:
        brc, bout = run(BJQ, f, inp)
        jrc, jout = run('jq', f, inp)
        src, sout = run(binpath, f, inp)
        if not (bout == sout and brc == src):
            fails.append((name, f, inp, brc, bout[:120], src, sout[:120]))
        if not (jout == sout and (jrc == 0) == (src == 0)):
            jq_fails.append((name, f, inp))
print(f'cells={len(CELLS)} backends=2 bjq_fails={len(fails)} jq_fails={len(jq_fails)}')
for t in fails:
    print(t)
sys.exit(1 if fails else 0)

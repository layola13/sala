#!/usr/bin/env python3
"""saawk five-self-check differential probes (bawk 51267).

Runs every probe case against bawk ground truth and both saawk
backends with identical argv[0] and compares rc/stdout/stderr
byte-for-byte. Cases are the counterexample probes for the 28
diff3 failures: field typing, printf %c/%s, negative zero, bare
printf, collating/equivalence classes, sub replacement models,
eval/compound order, in-list keys, srand seeds.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GT = os.environ.get('SAAWK_GT', os.path.join(ROOT, '..', 'bin', 'bawk'))
LLVM = os.path.join(ROOT, 'saawk')
ASM = os.path.join(ROOT, 'saawk-asm')
C = {'LC_ALL': 'C'}
U = {'LC_ALL': 'C.UTF-8'}

def run(binpath, args, inp=b'', env=None):
    e = dict(os.environ)
    if env: e.update(env)
    p = subprocess.run(['bawk'] + args, executable=binpath, input=inp,
                       capture_output=True, env=e, timeout=10)
    return p.returncode, p.stdout, p.stderr

CASES = []
def T(name, args, inp=b'', env=None): CASES.append((name, args, inp, env))
def B(name, prog, inp=b'', env=None): T(name, [prog], inp, env)

# field typing (strnum preservation through field assignment)
for nm, prog, inp in [
 ('field-missing', r'{print ($2==0),($2==""),($2+0),length($2),($2?1:0)}', b'x\n'),
 ('field-empty-fs', r'BEGIN{FS=":"}{print ($2==0),($2==""),($2+0),($2?1:0)}', b'a::b\n'),
 ('field-assign-str10', r'{$1="10"; print ($1>9),($1>"9"),($1==10)}', b'x\n'),
 ('field-assign-num10', r'{$1=10; print ($1>9),($1>"9"),($1==10)}', b'x\n'),
 ('field-assign-self', r'{$1=$1; print ($1>9),($1>"9"),($1==10)}', b'10\n'),
 ('field-assign-self-x', r'{$1=$1; print ($1=="10x"),($1>9)}', b'10x\n'),
 ('field-assign-uninit', r'{$1=u; print ($1==0),($1==""),($1+0),length($1),"["$0"]",NF}', b'x y\n'),
 ('field-assign-emptystr', r'{$1=""; print ($1==0),($1==""),($1+0),"["$0"]",NF}', b'x y\n'),
 ('field-assign-1e2str', r'{$1="1e2"; print ($1==100),($1>99),($1>"99")}', b'x\n'),
 ('field-assign-sp', r'{$1=" 10"; print ($1==10),($1>9)}', b'x\n'),
 ('field-assign-varstr', r'{v="10"; $1=v; print ($1>9),($1>"9")}', b'x\n'),
 ('field-assign-concat', r'{$1="1" "0"; print ($1>9),($1>"9")}', b'x\n'),
 ('field-assign-inputvar', r'{v=$2; $1=v; print ($1>9),($1>"9")}', b'a 10\n'),
 ('d0-assign10', r'{$0="10"; print ($1>9),($1>"9"),($0==10)}', b'x\n'),
 ('nf-extend', r'{NF=3; print ($3==0),($3=="")}', b'x\n'),
 ('field-set-beyond', r'{$3="10"; print NF,($2==0),($2==""),($3>9),($3>"9")}', b'x\n'),
 ('field-assign-numfrac', r'{$1=1.5; print ($1>1),($1>"1"),$1}', b'x\n'),
 ('field-assign-strfrac', r'{$1="1.5"; print ($1>1),($1>"1")}', b'x\n'),
 ('field-assign-order', r'function t(x){printf "t%s ",x; return x} {$(t(1))=t(2); print $1}', b'a b\n'),
]: B(nm, prog, inp)

# printf %c numeric model, both locales
for v in ['233','256','65','-1','-256','1114111','1114112','1114113','1114177',
          '1166408','1166473','2097152','2097217','2147483648','2147483713',
          '4294967295','4294967296','4294967361','8589934657','1e9','1e19',
          '1e20','1e21','2e19','9.3e18','9223372036854774784','9223372036854775808',
          '-0.5','-1.5','0.5','65.9','1e999','-1e999']:
    B('pc-'+v, 'BEGIN{printf "%%c",%s}' % v)
    B('pcC-'+v, 'BEGIN{printf "%%c",%s}' % v, b'', C)
B('pc-surr', r'BEGIN{printf "%c%c",55296,57343}')
B('pc-65535', r'BEGIN{printf "%c",65535}')
B('pc-65536', r'BEGIN{printf "%c",65536}')
B('pc-str', r'BEGIN{printf "%c","hello"}')
B('pc-str65', r'BEGIN{printf "%c","65"}')
B('pc-empty', r'BEGIN{printf "[%c]",""}')
B('pc-uninit', r'BEGIN{printf "[%c]",u}')
B('pc-nan', r'BEGIN{printf "%c",sqrt(-1)}')
B('pc-field', r'{printf "%c",$1}', b'65\n')
B('pc-utf8str', 'BEGIN{printf "%c","éx"}')
B('pc-utf8str-C', 'BEGIN{printf "%c","éx"}', b'', C)
B('pd-1e20', r'BEGIN{printf "%d",1e20}')
B('pd-neg1e20', r'BEGIN{printf "%d",-1e20}')

# negative zero formatting
B('nz-printf', r'BEGIN{printf "%g|%f|%e|%s|%d\n",-0.0,-0.0,-0.0,-0.0,-0.0}')
B('nz-print', r'BEGIN{print -0, 0/-1, int(-0.5)}')
B('nz-cat', r'BEGIN{print (-0.0) "x", (0/-1) "x"}')
B('nz-convfmt', r'BEGIN{CONVFMT="%.2f"; print (-0.0) "x"}')
B('nz-ofmt', r'BEGIN{OFMT="%.2f"; print -0.0}')
B('nz-sprintf', r'BEGIN{print sprintf("%g",-0.0)}')

# printf %s numeric conversion
B('ps-1e20', r'BEGIN{printf "%s\n",1e20}')
B('ps-numfmt', r'BEGIN{printf "%s|%s\n", 1/3, 100000.5}')
B('ps-convfmt', r'BEGIN{CONVFMT="%.2f"; printf "%s\n", 1.2345}')
B('ps-ofmt', r'BEGIN{OFMT="%.2f"; printf "%s\n", 1.2345}')
B('ps-arr', r'BEGIN{a["x"]=17; printf "%s=%s\n","x",a["x"]}')

# bare printf
B('printf0', r'BEGIN{printf}')
B('printf0-semi', r'BEGIN{printf; print 1}')
B('printf0-if', r'BEGIN{if(1) printf; print 2}')
B('printf0-action', r'{printf}', b'x\n')
B('printf0-paren', r'BEGIN{printf()}')
B('printf0-redir', r'BEGIN{printf > "f"}')
B('sprintf0', r'BEGIN{print sprintf()}')
B('printf-empty-fmt', r'BEGIN{printf ""}')

# eval / compound order, array keys
B('eval-order', r'function t(x){printf "t%s ",x; return x} BEGIN{print t(1)+t(2)*t(3)}')
B('compound-order', r'function t(x){printf "t%s ",x; return x} BEGIN{i=1; a[1]=10; a[t(1)]+=t(2); print a[1]}')
B('assign-order', r'function t(x){printf "t%s ",x; return x} BEGIN{a[t(1)]=t(2); print a[1]}')
B('assign-self-arr', r'function t(x){printf "t%s ",x; return x} BEGIN{a[1]=5; a[t(1)]=a[t(2)]; print a[1]}')
B('arr-order', r'BEGIN{split("banana cherry apple date fig grape kiwi lemon mango nut olive pear plum quince",w," "); for(i in w) a[w[i]]=i; for(k in a) printf "%s ",k; print ""}')
B('arr-order-num', r'BEGIN{for(i=1;i<=20;i++) a[i*7%13]=i; for(k in a) printf "%s=%s ",k,a[k]; print ""}')
B('p-array', r'{a[$1]++} END{for(k in a) print k, a[k]}', b'x\ny\nx\n')
B('in-list1', r'BEGIN{a["1" SUBSEP "2"]=1; print ((1,2) in a),((1,3) in a)}')
B('in-list2', r'BEGIN{a[1,2]=5; print a[1,2],((1,2) in a)}')
B('in-list3', r'BEGIN{a["1" SUBSEP "2"]=5; print a[1,2]}')
B('in-list4', r'BEGIN{a[1,2]=5; print a["1" SUBSEP "2"]}')
B('in-list5', r'BEGIN{a[1,2]=5; x=(1,2); print x}')
B('key-nested', r'BEGIN{w[10]="nut"; a[w[10]]=10; print a["nut"], ("nut" in a)}')
B('key-printf-sub', r'function t(x){printf "t%s ",x; return x} BEGIN{a[t(1)]=7; print a[1], (1 in a)}')

# srand
B('srand0-seq', r'BEGIN{srand(0); for(i=0;i<40;i++) printf "%.10f ", rand(); print ""}')
B('srand-wrap0', r'BEGIN{srand(4294967296); print rand()}')
B('srand-negfrac', r'BEGIN{srand(-0.5); print rand()}')
B('srand-neg1', r'BEGIN{srand(-1); print rand(), rand()}')
B('srand-42', r'BEGIN{srand(42); for(i=0;i<10;i++) printf "%.10f ", rand(); print ""}')
B('srand-max32', r'BEGIN{srand(4294967295); print rand(), rand()}')
B('srand-2p31m1', r'BEGIN{srand(2147483647); print rand(), rand()}')
B('srand-2p31p1', r'BEGIN{srand(2147483649); print rand(), rand()}')
B('srand-ret', r'BEGIN{print srand(42); print srand(0); print srand(7)}')
B('srand-str', r'BEGIN{srand("42"); print rand()}')

# collating / equivalence classes
for nm, prog in [
 ('coll1', r'BEGIN{print match("ch",/[[.ch.]]/),RLENGTH}'),
 ('coll2', r'BEGIN{print match("c",/[[.ch.]]/),match("h",/[[.ch.]]/),match("xchx",/[[.ch.]]/),RSTART}'),
 ('coll3', r'BEGIN{print match("a",/[[.a.]]/),match("b",/[[.a.]b]/)}'),
 ('coll4', r'BEGIN{print match("ch",/[[.ch.]x]/),match("x",/[[.ch.]x]/),match("c",/[[.ch.]x]/)}'),
 ('coll5', r'BEGIN{print match("a",/[[=a=]]/)}'),
 ('coll6', r'BEGIN{print match("ch",/[^[.ch.]]/),RLENGTH}'),
 ('coll7', r'BEGIN{s="chch"; print gsub(/[[.ch.]]/,"-",s),s}'),
 ('coll8', r'BEGIN{print match("ab",/[a[.b.]]/),RLENGTH}'),
 ('coll-ab1', r'BEGIN{print match("a",/[[.ab.]]/),match("b",/[[.ab.]]/),match("ab",/[[.ab.]]/),RLENGTH}'),
 ('coll-ba', r'BEGIN{print match("b",/[[.ba.]]/),match("a",/[[.ba.]]/)}'),
 ('coll-abc', r'BEGIN{print match("a",/[[.abc.]]/),match("b",/[[.abc.]]/),match("c",/[[.abc.]]/)}'),
 ('coll-eqab', r'BEGIN{print match("a",/[[=ab=]]/),match("b",/[[=ab=]]/)}'),
 ('coll-eq1', r'BEGIN{print match("b",/[[=a=]]/),match("a",/[[=a=]]/)}'),
 ('coll-mix', r'BEGIN{print match("x",/[x[.ab.]]/),match("a",/[x[.ab.]]/),match("b",/[x[.ab.]]/)}'),
 ('coll-neg', r'BEGIN{print match("b",/[^[.ab.]]/),match("a",/[^[.ab.]]/),match("c",/[^[.ab.]]/)}'),
 ('coll-star', r'BEGIN{print match("aaa",/[[.a.]]*/),RLENGTH}'),
 ('coll-range', r'BEGIN{print match("m",/[[.a.]-[.z.]]/)}'),
 ('coll-range2', r'BEGIN{print match("m",/[[.a.]-z]/),match("-",/[[.a.]-z]/),match("z",/[[.a.]-z]/)}'),
 ('coll-range3', r'BEGIN{print match("m",/[a-[.z.]]/),match("z",/[a-[.z.]]/),match("[",/[a-[.z.]]/),match(".",/[a-[.z.]]/)}'),
 ('coll-bad1', r'BEGIN{print match("a",/[[.a]]/)}'),
 ('coll-bad1b', r'BEGIN{print match("a]",/[[.a]]/),match("a",/[[.a]]/),match(".",/[[.a]]/),match("]",/[[.a]]/)}'),
 ('coll-bad2', r'BEGIN{print match("a",/[[..]]/)}'),
 ('coll-bad3', r'BEGIN{print match("a",/[[.]]/)}'),
 ('coll-dot', r'BEGIN{print match(".",/[[...]]/),match("a",/[[...]]/)}'),
 ('coll-rbrack', r'BEGIN{print match("]",/[[.].]]/)}'),
 ('coll-in-dyn', r'BEGIN{print match("a","[[.ab.]]"),match("b","[[.ab.]]")}'),
 ('coll-empty-gsub', r'BEGIN{s="abc"; print gsub(/[[..]]/,"-",s),s}'),
 ('coll-empty-neg', r'BEGIN{s="abc"; print gsub(/[^[..]]/,"-",s),s}'),
 ('coll-empty-z', r'BEGIN{print match("m",/[[..]z]/),match("z",/[[..]z]/),match("a",/[[..]z]/)}'),
 ('coll-empty2', r'BEGIN{print match("m",/[[..][..]]/),RLENGTH}'),
 ('coll-empty-a', r'BEGIN{print match("a",/[[..]a]/),RLENGTH}'),
 ('coll-empty-negz', r'BEGIN{print match("m",/[^[..]z]/),match("z",/[^[..]z]/)}'),
 ('coll-empty-range', r'BEGIN{print match("z",/[[..]-z]/),match("-",/[[..]-z]/),match("m",/[[..]-z]/),RLENGTH}'),
 ('coll-empty-str', r'BEGIN{print match("",/[[..]]/),RLENGTH}'),
 ('coll-neg-empty-str', r'BEGIN{print match("",/[^[..]]/),RLENGTH}'),
 ('coll-rev-elem', r'BEGIN{print match("m",/[[.z.]-a]/),RLENGTH; s="ab"; print gsub(/[[.z.]-a]/,"-",s),s}'),
 ('coll-xaz', r'BEGIN{print match("x",/[xa-[.z.]]/),match("a",/[xa-[.z.]]/),match("z",/[xa-[.z.]]/),match("m",/[xa-[.z.]]/)}'),
 ('coll-neg-poison', r'BEGIN{print match("x",/[^xa-[.z.]]/),match("m",/[^xa-[.z.]]/),RLENGTH}'),
 ('coll-posix-end', r'BEGIN{print match("5",/[a-[:digit:]]/),match("a",/[a-[:digit:]]/),match("m",/[a-[:digit:]]/)}'),
 ('coll-posix-end-bad', r'BEGIN{print match("a",/[a-[:foo:]]/)}'),
 ('coll-posix-start', r'BEGIN{print match("5",/[[:digit:]-z]/),match("m",/[[:digit:]-z]/),match("-",/[[:digit:]-z]/)}'),
 ('coll-posix-dash-range', r'BEGIN{print match("m",/[[:digit:]a-z]/),match("5",/[[:digit:]a-z]/)}'),
 ('coll-elem-posix-end', r'BEGIN{print match("5",/[[.a.]-[:digit:]]/),match("m",/[[.a.]-[:digit:]]/)}'),
 ('coll-eq-empty', r'BEGIN{print match("a",/[[==]]/),match("=",/[[==]]/),RLENGTH}'),
 ('coll-a-c', r'BEGIN{print match("b",/[a[.b.]c]/),match("c",/[a[.b.]c]/)}'),
 ('coll-dash-first', r'BEGIN{print match("m",/[-a]/),match("-",/[-a]/),match("a",/[-a]/),match(".",/[-a]/)}'),
 ('coll-dash-range', r'BEGIN{print match(".",/[--0]/),match("/",/[--0]/),match("1",/[--0]/)}'),
 ('coll-esc-dash', r'BEGIN{print match("m",/[a\-z]/),match("-",/[a\-z]/),match("z",/[a\-z]/)}'),
 ('coll-rev-range', r'BEGIN{print match("b",/[z-a]/),RLENGTH; s="ab"; print gsub(/[z-a]/,"-",s),s}'),
 ('coll-rev-range-neg', r'BEGIN{s="abc"; print gsub(/[^z-a]/,"-",s),s}'),
 ('coll-nl', r'BEGIN{print match("\n",/[[..]]/)}'),
]: B(nm, prog)

# sub/gsub replacement models
def subcase(nm, val, posix=False, gsub=False):
    src = val.replace('\\', '\\\\').replace('"', '\\"')
    fn = 'gsub' if gsub else 'sub'
    prog = 'BEGIN{s="z"; %s(/z/,"%s",s); print length(s) ":" s}' % (fn, src)
    T(nm, (['--posix'] if posix else []) + [prog])
for i, val in enumerate(['\\','\\\\','\\\\\\','\\&','\\\\&','\\\\\\&','&','\\n','x\\','\\&x','&\\&','\\z','\\\\z','&\\\\','\\&\\&','\\\\\\z','\\\\n']):
    subcase('sub-np-%d' % i, val)
    subcase('sub-px-%d' % i, val, posix=True)
for n in [5,6,7,8]:
    subcase('sub-np-run%d' % n, '\\'*n + '&')
    subcase('sub-px-run%d' % n, '\\'*n + '&', posix=True)
subcase('gsub-np-amp', '\\\\&', gsub=True)
subcase('gsub-px-amp', '\\&', posix=True, gsub=True)
B('sub-amp-esc-posix', r'BEGIN{s="a"; sub(/a/,"\\&",s); print s}')
T('sub-amp-esc-posix2', ['--posix', r'BEGIN{s="a"; sub(/a/,"\\&",s); print s}'])
T('sub-bs-posix', ['--posix', r'BEGIN{s="a"; sub(/a/,"\\\\",s); print length(s)}'])

B('concat-accum', r'BEGIN{s=""; for(i=1;i<=50000;i++) s=s i ","; n=split(s,a,","); t=0; for(i=1;i<=n;i++) t+=a[i]; print n, t}')
B('concat-shared', r'BEGIN{s="abc"; a=s; s=s "x"; print a, s}')
B('concat-field', r'{s=$2 "!"; print s, $2}', b'a b\n')
B('concat-num-right', r'BEGIN{s="v"; for(i=1;i<=100;i++) s=s i; print length(s), substr(s,1,5)}')
B('concat-self-num', r'BEGIN{s=1; s=s s; print s}')
# computed negative zero: printf float conversions keep the sign bit
# (muse 52772); print/%s/concat and integer conversions normalize to 0
for nm, prog in [
 ('nz-mul-g', r'BEGIN{x=0*-1; printf "%g|%f|%e\n", x, x, x}'),
 ('nz-mul2-g', r'BEGIN{x=-1*0; printf "%g\n", x}'),
 ('nz-div-g', r'BEGIN{x=0/-1; printf "%g\n", x}'),
 ('nz-mul1', r'BEGIN{x=0*-1; printf "%g\n", x*1}'),
 ('nz-div1', r'BEGIN{x=0*-1; printf "%g\n", x/1}'),
 ('nz-a', r'BEGIN{x=0*-1; printf "%a\n", x}'),
 ('nz-width', r'BEGIN{x=0*-1; printf "%5.1f|\n", x}'),
 ('nz-prec0', r'BEGIN{x=0*-1; printf "%.0f\n", x}'),
 ('nz-plus', r'BEGIN{x=0*-1; printf "%+d|% d|%+g\n", x, x, x}'),
 ('nz-sprintf', r'BEGIN{x=0*-1; s=sprintf("%g", x); print s}'),
 ('nz-print', r'BEGIN{x=0*-1; print x}'),
 ('nz-str', r'BEGIN{x=0*-1; printf "%s\n", x}'),
 ('nz-concat', r'BEGIN{x=0*-1; print x ""}'),
 ('nz-add0', r'BEGIN{x=0*-1; y=x+0; printf "%g\n", y}'),
 ('nz-lit', r'BEGIN{printf "%g\n", -0}'),
 ('nz-unary', r'BEGIN{x=0; printf "%g\n", -x}'),
 ('nz-neg04', r'BEGIN{x=-0.4; printf "%.0f\n", x}'),
 ('nz-int', r'BEGIN{x=0*-1; printf "%d\n", x}'),
]: B(nm, prog)

# extra right paren: stray ')' after a complete statement reports
# extra ) (muse 52772); ')' where a statement or operand is expected
# stays illegal statement
for nm, prog in [
 ('xp-print', r'BEGIN{print 1)}'),
 ('xp-assign', r'BEGIN{x=(1))}'),
 ('xp-paren', r'BEGIN{print (1))}'),
 ('xp-call', r'BEGIN{print length(1))}'),
 ('xp-list', r'BEGIN{print (1,2))}'),
 ('xp-nested', r'BEGIN{{print 1)}}'),
 ('xp-while', r'BEGIN{while(0) print 1)}'),
 ('xp-if', r'BEGIN{if(1) print 1)}'),
 ('xp-do', r'BEGIN{do print 1; while(0))}'),
 ('xp-action', r'{print 1)}'),
 ('xp-stmt-start', r'BEGIN{)}'),
 ('xp-operand', r'BEGIN{x=1+)}'),
 ('xp-comma', r'BEGIN{print 1,)}'),
 ('xp-semi', r'BEGIN{print 1;)}'),
 ('xp-ifcond', r'BEGIN{if (1)) print 1}'),
 ('xp-for', r'BEGIN{for(i=0;i<1;i++)) print i}'),
 ('xp-prog', r')'),
 ('xp-pattern', r'x==1)'),
 ('xp-pattern-brace', r'x==1 }'),
 ('xp-range', r'x==1,2,3'),
 ('xp-range-paren', r'1,2)'),
]: B(nm, prog)

def main():
    fails = []
    for name, args, inp, env in CASES:
        gt = run(GT, args, inp, env)
        for tag, b in (('llvm', LLVM), ('asm', ASM)):
            r = run(b, args, inp, env)
            if r != gt:
                fails.append((name, tag, gt, r))
    print('TOTAL %d  fail %d' % (len(CASES), len(fails)))
    for name, tag, gt, r in fails:
        print('FAIL', name, tag)
        print('  gt  ', gt)
        print('  ours', r)
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main())

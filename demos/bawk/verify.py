#!/usr/bin/env python3
"""Differential harness: saawk (LLVM + asm backends) vs bawk 0.1.1 ground truth.

Corpus: gt-all.json (883 recorded GT cases from probe1..probe9).
Inputs missing from gt-all (probe1/probe2 stdin/files, probe4+ env)
are recovered by AST-parsing the probe scripts' literal case calls.
Every case is first re-run on the GT binary (corpus hygiene: positive
examples must pass GT judgment; expectations are never copied from
saawk behavior). The live GT result is the differential oracle;
live-vs-recorded mismatches are reported as volatile/corpus issues.
Comparison is byte-exact on rc, stdout, stderr and side-effect files.
Extra counterexample probes (EXTRA) cover PROBE10-NOTES claims and
are tagged by class: silent-acceptance / mistranslation / false-rejection.
Usage: python3 verify.py [--gt PATH] [--llvm PATH] [--asm PATH]
       [--only SUBSTR] [--extra-only] [--jobs N] [--report PATH]
Exit 0 iff both backends match GT on every non-volatile case.
"""
import ast, json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(ROOT)  # bawk-51267 dir (gt-all.json, probe scripts)
# Repo layout: corpus (gt-all.json + probes) lives in corpus/ beside
# verify.py; work-dir layout keeps it in WORK. Use whichever holds it.
CORPUS = WORK if os.path.exists(os.path.join(WORK, 'gt-all.json')) else os.path.join(ROOT, 'corpus')
GT = os.path.join(WORK, 'bin', 'bawk')
LLVM = os.path.join(ROOT, 'saawk')
ASM = os.path.join(ROOT, 'saawk-asm')

# Cases whose GT output is inherently volatile (wall clock). For these
# the differential still runs, but a mismatch is reported separately.
VOLATILE = {'x3-s-systime'}

def lit(node):
    try: return ast.literal_eval(node)
    except Exception: return None

def recover_inputs():
    """case -> (stdin, files, env) from probe scripts' literal calls."""
    out = {}
    for fn in sorted(os.listdir(CORPUS)):
        if not (fn.startswith('bawk-probe') and fn.endswith('.py')): continue
        try: tree = ast.parse(open(os.path.join(CORPUS, fn)).read())
        except Exception: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and getattr(node.targets[0],'id','')=='CASES':
                v = lit(node.value)
                if isinstance(v, list):
                    for t in v:
                        if isinstance(t, tuple) and len(t) >= 3 and isinstance(t[0], str):
                            out[t[0]] = (t[2], t[3] if len(t)>3 else {}, None)
            if isinstance(node, ast.Call) and getattr(node.func,'id','') in ('C','B'):
                a = [lit(x) for x in node.args]
                if not a or not isinstance(a[0], str): continue
                if node.func.id == 'B':
                    out[a[0]] = (a[2] if len(a)>2 else '', a[3] if len(a)>3 else {}, None)
                else:
                    out[a[0]] = (a[2] if len(a)>2 else '', a[3] if len(a)>3 else {},
                                 a[4] if len(a)>4 else None)
    return out

def load_cases():
    rec = json.load(open(os.path.join(CORPUS, 'gt-all.json')))
    inputs = recover_inputs()
    cases = []
    for e in rec:
        name = e['case']
        stdin, files, env = inputs.get(name, ('', {}, None))
        if e.get('stdin') is not None: stdin = e['stdin']
        if e.get('files'): files = e['files']
        if name.startswith('io-') and 'in1.txt' in str(e['args']) and 'in1.txt' not in files:
            files = dict(files); files['in1.txt'] = 'z\n'
        cases.append({'case': name, 'args': e['args'], 'stdin': stdin or '',
                      'files': files or {}, 'env': env, 'recorded': e['bawk'],
                      'cls': 'mistranslation'})
    return cases

EXTRA = []
def X(cls, name, args, stdin='', files=None, env=None):
    EXTRA.append({'case':'X-'+name,'args':args,'stdin':stdin,'files':files or {},
                  'env':env,'recorded':None,'cls':cls})
def XB(cls, name, prog, stdin='', files=None, env=None): X(cls, name, [prog], stdin, files, env)
# --- silent acceptance: GT rejects, saawk must reject identically ---
XB('silent-acceptance','syn-unterm-str','BEGIN{print "abc}')
XB('silent-acceptance','syn-unterm-re',r'BEGIN{print match("a",/a\/)}')
XB('silent-acceptance','syn-bad-class','BEGIN{print match("x",/[/)}')
XB('silent-acceptance','syn-bad-posix','BEGIN{print match("x",/[[:foo:]]/)}')
XB('silent-acceptance','syn-undef-fn','BEGIN{nosuch(1)}')
XB('silent-acceptance','syn-undef-dead','BEGIN{if(0) nosuch(1); print 1}')
XB('silent-acceptance','syn-break-out','BEGIN{break}')
XB('silent-acceptance','syn-next-begin','BEGIN{next}')
XB('silent-acceptance','syn-return-main','{return 1}')
XB('silent-acceptance','syn-dup-func','function f(){return 1} function f(){return 2} BEGIN{print f()}')
XB('silent-acceptance','syn-func-as-var','function f(){return 1} BEGIN{f=2}')
XB('silent-acceptance','syn-arr-as-scalar','BEGIN{a[1]=1; print a}')
XB('silent-acceptance','syn-scalar-as-arr','BEGIN{a=1; print a[1]}')
XB('silent-acceptance','syn-bad-assign','BEGIN{1=2}')
XB('silent-acceptance','syn-missing-brace','BEGIN{print 1')
XB('silent-acceptance','syn-extra-brace','BEGIN{print 1}}')
XB('silent-acceptance','syn-bad-printf-args','BEGIN{printf}')
XB('silent-acceptance','dyn-bad-re1','BEGIN{print match("x","[")}')
XB('silent-acceptance','dyn-bad-re2','BEGIN{print match("x","(")}')
XB('silent-acceptance','dyn-bad-re3','BEGIN{print match("x","a)")}')
XB('silent-acceptance','dyn-bad-re4','BEGIN{print match("x","*a")}')
XB('silent-acceptance','dyn-bad-re5','BEGIN{print match("x","[[:word:]]")}')
XB('silent-acceptance','div-zero','BEGIN{print 1; print 1/0}')
XB('silent-acceptance','mod-zero','BEGIN{print 1%0}')
XB('silent-acceptance','substr-args','BEGIN{print substr("a")}')
XB('silent-acceptance','split-args','BEGIN{print split("a")}')
XB('silent-acceptance','length-arr','BEGIN{a[1]=1; print length(a)}')
XB('silent-acceptance','call-stack','function f(n){return f(n+1)} BEGIN{print f(0)}')
X('silent-acceptance','cli-bad-opt',['-Z','{print}'],'x\n')
X('silent-acceptance','cli-v-bad',['-v','1x=5','BEGIN{print 1}'])
X('silent-acceptance','cli-f-nonexist',['-f','nope.awk'])
X('silent-acceptance','cli-missing-file',['{print}','nope.txt'])
X('silent-acceptance','safe-mode-system',['-safe','BEGIN{system("echo hi")}'])
X('silent-acceptance','safe-mode-pipe',['-safe','BEGIN{print "x" | "cat"}'])
X('silent-acceptance','safe-mode-file',['-safe','BEGIN{print "x" > "f"}'])
# --- false rejection: GT accepts edge syntax, saawk must accept ---
XB('false-rejection','re-empty-alt','BEGIN{print match("b",/(a|)/),RSTART,RLENGTH}')
XB('false-rejection','re-nested-quant','BEGIN{print match("aaa",/a**/),RLENGTH}')
XB('false-rejection','re-interval-literal','BEGIN{print match("a{257}",/a{257}/),RLENGTH}')
XB('false-rejection','re-interval-256','BEGIN{s=""; for(i=0;i<256;i++) s=s "a"; print match(s,/a{256}/),RLENGTH}')
XB('false-rejection','re-reverse-class','BEGIN{print match("b",/[z-a]/),RSTART,RLENGTH; s="ab"; print gsub(/[z-a]/,"-",s),s}')
XB('false-rejection','re-class-rbrack','BEGIN{print match("]",/[]a]/),match("a",/[]a]/)}')
XB('false-rejection','re-quant-anchor','BEGIN{print match("a",/$+/),RSTART,RLENGTH}')
XB('false-rejection','re-empty-prog','')
XB('false-rejection','re-empty-re','BEGIN{print match("ab",//),RSTART,RLENGTH}')
XB('false-rejection','syntax-semi',';;;BEGIN{print 1};;;')
XB('false-rejection','syntax-nl','BEGIN\n{\nprint 1\n}')
XB('false-rejection','syntax-comment','BEGIN{print 1} # hi\nBEGIN{print 2}')
XB('false-rejection','syntax-continuation','BEGIN{print 1+\\\n2}')
XB('false-rejection','func-kw','func f(){return 7} BEGIN{print f()}')
XB('false-rejection','range-pat','NR==1,NR==2{print NR}','a\nb\nc\n')
XB('false-rejection','ternary-nest','BEGIN{print 1?2:3?4:5}')
XB('false-rejection','concat-call','function f(){return "x"} BEGIN{print f() "y"}')
XB('false-rejection','getline-var','BEGIN{getline x; print x}','hi\n')
XB('false-rejection','print-paren','BEGIN{print (1+2)}')
XB('false-rejection','printf-noparen','BEGIN{printf "%d\\n", 3}')
XB('false-rejection','delete-arr','BEGIN{a[1]=1; delete a; print length(a)}')
XB('false-rejection','in-list','BEGIN{a["1" SUBSEP "2"]=1; print ((1,2) in a)}')
XB('false-rejection','field-expr','{print $(NF)}','a b c\n')
XB('false-rejection','neg-field','{print $(-1)}','a b\n')
XB('false-rejection','frac-field','{print $(1.9)}','a b\n')
X('false-rejection','f-split-token',['-f','p1.awk','-f','p2.awk'],'',{'p1.awk':'BEGIN{pri','p2.awk':'nt 1}\n'})
X('false-rejection','f-split-str',['-f','p1.awk','-f','p2.awk'],'',{'p1.awk':'BEGIN{print "a','p2.awk':'b"}\n'})
X('false-rejection','end-only-input',['END{print NR}'],'x\ny\n')
X('false-rejection','dashdash',['--','BEGIN{print 7}'])
X('false-rejection','operand-assign',['{print v}','v=9','in1.txt'],'',{'in1.txt':'z\n'})
# --- mistranslation: precise semantic models from PROBE10 ---
XB('mistranslation','re-leftmost','BEGIN{print match("ab",/a|ab/),RLENGTH; s="ababa"; print gsub(/a|ab/,"-",s),s}')
XB('mistranslation','re-greedy','BEGIN{print match("aaab",/a*ab/),RLENGTH}')
XB('mistranslation','re-lazy','BEGIN{print match("aaa",/a+?/),RLENGTH}')
XB('mistranslation','re-anchor-nl',r'BEGIN{print match("a\nb",/^b/),match("a\nb",/a$/)}')
XB('mistranslation','re-dot-nul',r'BEGIN{print match("a\x00b",/a.b/),RLENGTH}')
XB('mistranslation','re-esc-d',r'BEGIN{print match("d",/\d/),match("1",/\d/)}')
XB('mistranslation','re-esc-oct',r'BEGIN{print match("A",/\101/),match("A",/\x41/)}')
XB('mistranslation','re-dyn-esc',r'BEGIN{print match("x","\\."),match("a.c","\\."),RSTART}')
XB('mistranslation','re-posix-all','BEGIN{print match("a",/[[:alpha:]]/),match("1",/[[:digit:]]/),match(" ",/[[:space:]]/),match("!",/[[:punct:]]/),match("f",/[[:xdigit:]]/)}')
XB('mistranslation','re-collating','BEGIN{print match("ch",/[[.ch.]]/),RLENGTH}')
XB('mistranslation','num-int30g','BEGIN{print 1234567890123456789; print 1e21; print 2^63; print 9007199254740993}')
XB('mistranslation','num-convfmt-int','BEGIN{CONVFMT="%.2f"; print (2 ""); print 2}')
XB('mistranslation','printf-s-convfmt',r'BEGIN{CONVFMT="%.2f"; printf "%s\n", 1.2345}')
XB('mistranslation','printf-int-model',r'BEGIN{printf "%d %x %o\n", -1, -1, -1}')
XB('mistranslation','printf-big',r'BEGIN{printf "%d\n", 1e20}')
XB('mistranslation','printf-c',r'BEGIN{printf "%c%c\n", 65, 233}')
XB('mistranslation','strnum-overflow','BEGIN{x="1e999"; print (x==0),(x?1:0),(x>9)}')
XB('mistranslation','strnum-underflow','BEGIN{x="1e-999"; print (x==0),(x?1:0)}')
XB('mistranslation','field-assign-str','{$1=$1; print ($1>9),($1>"9")}','10\n')
XB('mistranslation','fs-regex-empty','BEGIN{FS="x*"} {print NF,$1,$2}','axb\n')
XB('mistranslation','rs-regex','BEGIN{RS="[0-9]+"} {print NR":"$0}','a1b22c')
XB('mistranslation','arr-order','BEGIN{split("banana cherry apple date fig grape kiwi lemon mango nut olive pear plum quince",w," "); for(i in w) a[w[i]]=i; for(k in a) printf "%s ",k; print ""}')
XB('mistranslation','arr-order-num','BEGIN{for(i=1;i<=20;i++) a[i*7%13]=i; for(k in a) printf "%s=%s ",k,a[k]; print ""}')
XB('mistranslation','eval-order','function t(x){printf "t%s ",x; return x} BEGIN{print t(1)+t(2)*t(3)}')
XB('mistranslation','compound-order','function t(x){printf "t%s ",x; return x} BEGIN{i=1; a[1]=10; a[t(1)]+=t(2); print a[1]}')
XB('mistranslation','concat-prec','BEGIN{print 1 2+3; print -1 2}')
XB('mistranslation','pow-prec','BEGIN{print -2^2, 2^3^2, 2^-2}')
XB('mistranslation','substr-edges','BEGIN{print substr("abc",0,2),substr("abc",-1,2),substr("abc",2,0)}')
XB('mistranslation','split-empty','BEGIN{n=split("",a," "); print n; n=split("a b",a," "); print n,a[2]}')
XB('mistranslation','split-fs','BEGIN{n=split(" a  b ",a," "); print n,a[1],a[2]}')
XB('mistranslation','gsub-amp','BEGIN{s="ab"; gsub(/b/,"[&]",s); print s}')
XB('mistranslation','gsub-empty','BEGIN{s="ab"; print gsub(/x*/,"-",s),s}')
XB('mistranslation','sub-target','BEGIN{s="aaa"; print sub(/a/,"b"),s; print sub(/a/,"b",s),s}')
XB('mistranslation','match-rstart','BEGIN{print match("abc","x"),RSTART,RLENGTH}')
XB('mistranslation','nr-assign','{NR=10; print NR}','a\nb\n')
XB('mistranslation','nf-assign','{NF=1; print NF,$0}','a b c\n')
XB('mistranslation','d0-assign','{$0="x y"; print NF,$2}','a b\n')
XB('mistranslation','exit-begin','BEGIN{print 1; exit 3} {print 2} END{print 4}','x\n')
XB('mistranslation','exit-end','BEGIN{exit} END{print 9; exit 5}')
XB('mistranslation','nextfile','{print FILENAME,$0; nextfile}','a\n')
XB('mistranslation','getline-eof','BEGIN{print getline x; print getline x}','only\n')
XB('mistranslation','getline-file','BEGIN{while((getline x < "f.txt")>0) print x; print "r="getline x < "f.txt"}','',{'f.txt':'l1\nl2\n'})
XB('mistranslation','getline-cmd',r'BEGIN{while(("printf a\\nb\\n" | getline x)>0) print x}')
XB('mistranslation','print-badpath','BEGIN{print "x" > "/nonexist-dir-xyz/f"; print "after"}')
XB('mistranslation','printf-missing',r'BEGIN{printf "%d %d\n", 1}')
XB('mistranslation','printf-extra',r'BEGIN{printf "%d\n", 1, 2}')
XB('mistranslation','sprintf-star','BEGIN{print sprintf("[%*d]",5,3)}')
XB('mistranslation','rand-seed','BEGIN{srand(42); print rand(), rand()}')
XB('mistranslation','srand-ret','BEGIN{print srand(1); print srand(2)}')
XB('mistranslation','environ-set','BEGIN{ENVIRON["ZZQ"]="v"; print ENVIRON["ZZQ"]; system("echo $ZZQ")}')
XB('mistranslation','argv','BEGIN{print ARGC, ARGV[1]}','',{'in1.txt':'z\n'})
X('mistranslation','argv-operands',['BEGIN{print ARGC; for(i=0;i<ARGC;i++) print i,ARGV[i]}','in1.txt','v=1'],'',{'in1.txt':'z\n'})
XB('mistranslation','toupper-utf','BEGIN{print toupper("abc"), tolower("ABC")}','',None,{'LC_ALL':'C.UTF-8'})
XB('mistranslation','len-utf','BEGIN{print length("é")}','',None,{'LC_ALL':'C.UTF-8'})
XB('mistranslation','len-bytes','BEGIN{print length("é")}','',None,{'LC_ALL':'C'})
XB('mistranslation','nul-str',r'BEGIN{s="a\x00b"; print length(s), index(s,"b"), match(s,/b/)}')
XB('mistranslation','ofs-ors',r'BEGIN{OFS="-"; ORS="!\n"} {print $1,$2}','a b\n')
XB('mistranslation','fs-assign-mid','{print NF; FS=":"; print NF}','a:b\nc:d\n')
XB('mistranslation','forin-delete','BEGIN{a[1]=1;a[2]=2;a[3]=3; for(k in a){delete a[k]} print length(a)}')
XB('mistranslation','func-local-arr','function f(a){a[1]=9; return a[1]} BEGIN{x[1]=1; print f(x), x[1]}')
XB('mistranslation','func-extra-param','function f(a,b){print (b==""),(b==0)} BEGIN{f(1)}')
XB('mistranslation','recursion','function f(n){return n<=1?1:n*f(n-1)} BEGIN{print f(10)}')
XB('mistranslation','while-cond-assign','BEGIN{i=0; while((i=i+1)<3) print i}')
XB('mistranslation','do-while','BEGIN{i=0; do print i; while(++i<2)}')
XB('mistranslation','for-empty','BEGIN{for(i=0;;i++){if(i>1)break; print i}}')
XB('mistranslation','str-cmp','BEGIN{print ("a"<"B"),("10"<"9"),(10<"9")}')

def run_one(binpath, case):
    td = tempfile.mkdtemp(prefix='saawk-diff.')
    try:
        for k, v in case['files'].items():
            p = os.path.join(td, k); os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as fh: fh.write(v.encode())
        def snap():
            out = {}
            for root, _, fns in os.walk(td):
                for f in fns:
                    p = os.path.join(root, f)
                    out[os.path.relpath(p, td)] = open(p,'rb').read()
            return out
        before = snap()
        env = dict(os.environ)
        if case.get('env'): env.update(case['env'])
        try:
            p = subprocess.run(['bawk']+case['args'], executable=binpath, input=case['stdin'].encode(),
                               capture_output=True, timeout=10, cwd=td, env=env)
            rc, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            rc, out, err = 'timeout', b'', b''
        after = snap()
        side = {k: v for k, v in after.items() if k not in before or before[k] != v}
        return {'rc': rc, 'stdout': out, 'stderr': err, 'side': side}
    finally:
        shutil.rmtree(td, ignore_errors=True)

def enc(r):
    if r is None: return None
    return {'rc': r['rc'],
            'stdout': r['stdout'].decode('utf-8','backslashreplace'),
            'stderr': r['stderr'].decode('utf-8','backslashreplace'),
            'side': {k: v.decode('utf-8','backslashreplace') for k, v in r['side'].items()}}

def same(a, b):
    return a['rc']==b['rc'] and a['stdout']==b['stdout'] and a['stderr']==b['stderr'] and a['side']==b['side']

def check_case(case):
    gt = run_one(GT, case)
    gt2 = run_one(GT, case)
    nondet = not same(gt, gt2)
    res = {'case': case['case'], 'cls': case['cls'], 'gt': enc(gt), 'nondet': nondet}
    rec = case.get('recorded')
    if rec is not None:
        recb = {'rc': rec['rc'], 'stdout': rec['stdout'].encode('utf-8','surrogateescape'), 'stderr': rec['stderr'].encode('utf-8','surrogateescape'),
                'side': {k: v.encode('utf-8','surrogateescape') for k, v in rec.get('side',{}).items()}}
        res['gt_matches_recorded'] = same(gt, recb)
    for tag, b in (('llvm', LLVM), ('asm', ASM)):
        r = run_one(b, case)
        res[tag] = enc(r); res[tag+'_ok'] = same(r, gt)
    return res

def main(argv):
    global GT, LLVM, ASM
    only = None; extra_only = False; jobs = 8; report = None
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--gt': GT = argv[i+1]; i += 2
        elif a == '--llvm': LLVM = argv[i+1]; i += 2
        elif a == '--asm': ASM = argv[i+1]; i += 2
        elif a == '--only': only = argv[i+1]; i += 2
        elif a == '--jobs': jobs = int(argv[i+1]); i += 2
        elif a == '--report': report = argv[i+1]; i += 2
        elif a == '--extra-only': extra_only = True; i += 1
        else: print('unknown arg', a, file=sys.stderr); return 2
    cases = [] if extra_only else load_cases()
    cases = cases + EXTRA
    if only: cases = [c for c in cases if only in c['case']]
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        results = list(ex.map(check_case, cases))
    n = len(results)
    llvm_ok = sum(1 for r in results if r['llvm_ok'])
    asm_ok = sum(1 for r in results if r['asm_ok'])
    rec_mismatch = [r['case'] for r in results if r.get('gt_matches_recorded') is False]
    fails = [r for r in results if not (r['llvm_ok'] and r['asm_ok'])]
    print('TOTAL %d  llvm %d/%d  asm %d/%d  gt-vs-recorded-mismatch %d' %
          (n, llvm_ok, n, asm_ok, n, len(rec_mismatch)))
    if rec_mismatch: print('GT!=RECORDED:', ', '.join(rec_mismatch[:40]))
    for r in fails[:60]:
        tags = []
        if not r['llvm_ok']: tags.append('llvm')
        if not r['asm_ok']: tags.append('asm')
        print('FAIL %s [%s] %s' % (r['case'], r['cls'], '+'.join(tags)))
        print('  gt  ', repr(r['gt'])[:300])
        if not r['llvm_ok']: print('  llvm', repr(r['llvm'])[:300])
        if not r['asm_ok']: print('  asm ', repr(r['asm'])[:300])
    if len(fails) > 60: print('... and %d more fails' % (len(fails)-60))
    if report:
        json.dump({'total': n, 'llvm_ok': llvm_ok, 'asm_ok': asm_ok,
                   'gt_recorded_mismatch': rec_mismatch, 'results': results},
                  open(report,'w'), indent=1)
        print('report:', report)
    nondet = [r['case'] for r in results if r.get('nondet')]
    if nondet: print('NONDET (GT differs across two runs):', ', '.join(nondet))
    hard = [r for r in fails if r['case'] not in VOLATILE and not r.get('nondet')]
    return 0 if not hard else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv))

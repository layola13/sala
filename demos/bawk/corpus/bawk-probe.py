#!/usr/bin/env python3
"""bawk 51267 initial differential probe: bawk 0.1.1 vs mawk 1.3.4.
Records rc/stdout/stderr per case; classifies identical vs diff."""
import subprocess, json, os, sys

BAWK = "/media/vdb/xiaohuoji-work/bawk-51267/bin/bawk"
MAWK = "/usr/bin/mawk"
WORK = "/media/vdb/xiaohuoji-work/bawk-51267"
os.chdir(WORK)

# (name, prog_args, stdin, files) files: {name: content}
CASES = [
    ("p-print-field", ["{print $2}"], "a b c\n1 2 3\n", {}),
    ("p-nf-nr", ["{print NR, NF, $0}"], "x\ny z\n", {}),
    ("p-begin-end", ["BEGIN{s=0} {s+=$1} END{print s}"], "1\n2\n3\n", {}),
    ("p-pattern-re", ["/b/ {print}"], "a\nb\nc\n", {}),
    ("p-pattern-range", ["/a/,/c/ {print}"], "a\nb\nc\nd\n", {}),
    ("p-arith", ["BEGIN{print 1+2*3, 7%3, 2^10, -5, 1/4}"], "", {}),
    ("p-concat", ["BEGIN{x=\"ab\"; print x \"cd\", length(x)}"], "", {}),
    ("p-printf", ["BEGIN{printf \"%d|%5.2f|%-6s|%x|%%\\n\", 42, 3.14159, \"hi\", 255}"], "", {}),
    ("p-fs-colon", ["-F:", "{print $2}"], "a:b:c\n", {}),
    ("p-fs-re", ["-F", "[0-9]+", "{print $1, $2}"], "ab12cd34\n", {}),
    ("p-array", ["{a[$1]++} END{for(k in a) print k, a[k]}"], "x\ny\nx\n", {}),
    ("p-split", ["BEGIN{n=split(\"a,b,c\", p, \",\"); print n, p[2]}"], "", {}),
    ("p-substr", ["BEGIN{print substr(\"hello\",2,3), index(\"hello\",\"ll\"), toupper(\"ab\"), tolower(\"AB\")}"], "", {}),
    ("p-sub-gsub", ["{gsub(/o/,\"0\"); print}"], "foo boo\n", {}),
    ("p-match", ["BEGIN{print match(\"abc123\", /[0-9]+/), RSTART, RLENGTH}"], "", {}),
    ("p-if-while", ["BEGIN{i=0; while(i<3){print i; i++}}"], "", {}),
    ("p-for", ["BEGIN{for(i=1;i<=3;i++) printf \"%d \", i; print \"\"}"], "", {}),
    ("p-func", ["function f(x){return x*x} BEGIN{print f(7)}"], "", {}),
    ("p-v-assign", ["-v", "x=5", "BEGIN{print x+1}"], "", {}),
    ("p-file-arg", ["{print FILENAME, $0}", "in1.txt"], "", {"in1.txt": "hello\n"}),
    ("p-multi-file", ["{print FNR, $0}", "in1.txt", "in2.txt"], "", {"in1.txt": "a\nb\n", "in2.txt": "c\n"}),
    ("p-dash-stdin", ["{print}", "-"], "via stdin\n", {}),
    ("p-assign-file", ["{print v}", "v=9", "in1.txt"], "", {"in1.txt": "z\n"}),
    ("p-rs", ["BEGIN{RS=\";\"} {print NR\": \"$0}"], "a;b;c", {}),
    ("p-ofs", ["BEGIN{OFS=\"-\"} {print $1, $2}"], "a b\n", {}),
    ("p-numfmt", ["BEGIN{print 1000000, 0.1+0.2, 1e20, 3.0}"], "", {}),
    ("p-strnum-cmp", ["BEGIN{a=\"10\"; b=9; print (a>b), (a==10), (\"abc\"<\"abd\")}"], "", {}),
    ("p-in-op", ["BEGIN{a[\"x\"]=1; print (\"x\" in a), (\"y\" in a)}"], "", {}),
    ("p-delete", ["BEGIN{a[1]=1; a[2]=2; delete a[1]; for(k in a) print k}"], "", {}),
    ("p-next", ["{if($1==\"skip\") next; print}"], "keep\nskip\nkeep2\n", {}),
    ("p-exit", ["{print} NR==1{exit}"], "a\nb\n", {}),
    ("p-getline", ["BEGIN{getline line < \"in1.txt\"; print line}"], "", {"in1.txt": "first\nsecond\n"}),
    ("p-print-redir", ["BEGIN{print \"out\" > \"o.txt\"}"], "", {}),
    ("p-ternary", ["BEGIN{print (1<2 ? \"yes\" : \"no\")}"], "", {}),
    ("p-incdec", ["BEGIN{i=5; print i++, ++i, i--, --i}"], "", {}),
    ("p-compound-assign", ["BEGIN{x=10; x+=5; x*=2; x-=3; x/=3; x%=4; print x}"], "", {}),
    ("p-regex-ops", ["BEGIN{print (\"abc\" ~ /^a/), (\"abc\" !~ /z/)}"], "", {}),
    ("p-empty-prog", [""], "x\n", {}),
    ("p-syntax-err", ["{print "], "x\n", {}),
    ("p-missing-file", ["{print}", "nope.txt"], "", {}),
    ("p-bad-opt", ["-Z", "{print}"], "x\n", {}),
    ("p-f-progfile", ["-f", "prog.awk", "in1.txt"], "", {"prog.awk": "{print $1}\n", "in1.txt": "hi there\n"}),
    ("p-posix-flag", ["--posix", "{print}"], "x\n", {}),
    ("p-safe-flag", ["-safe", "{print}"], "x\n", {}),
    ("p-version", ["--version"], "", {}),
    ("p-help", ["--help"], "", {}),
    ("p-noargs", [], "x\n", {}),
    ("p-field-assign", ["{$2=\"X\"; print}"], "a b c\n", {}),
    ("p-nf-assign", ["{NF=2; print}"], "a b c d\n", {}),
    ("p-sprintf", ["BEGIN{s=sprintf(\"%03d-%s\", 7, \"x\"); print s}"], "", {}),
    ("p-rand-srand", ["BEGIN{srand(42); print rand()}"], "", {}),
    ("p-systime", ["BEGIN{print systime() > 0}"], "", {}),
    ("p-system", ["BEGIN{print system(\"true\")}"], "", {}),
    ("p-close", ["BEGIN{print \"x\" > \"o2.txt\"; print close(\"o2.txt\")}"], "", {}),
    ("p-fflush", ["BEGIN{print \"x\"; fflush()}"], "", {}),
    ("p-substr-edge", ["BEGIN{print substr(\"abc\",0,2), substr(\"abc\",5), substr(\"abc\",2,99)}"], "", {}),
    ("p-split-re", ["BEGIN{n=split(\"a1b22c\", p, /[0-9]+/); print n, p[1], p[2], p[3]}"], "", {}),
    ("p-multiline-rs", ["BEGIN{RS=\"\"} {print NR\": \"NF}"], "a b\n\nc d e\n", {}),
    ("p-env", ["BEGIN{print ENVIRON[\"HOME\"] != \"\"}"], "", {}),
    ("p-argc-argv", ["BEGIN{print ARGC, ARGV[1]}", "in1.txt"], "", {"in1.txt": "z\n"}),
]

def run(binpath, args, stdin, files):
    for name, content in files.items():
        with open(name, "w") as f:
            f.write(content)
    for extra in ("o.txt", "o2.txt"):
        if os.path.exists(extra):
            os.remove(extra)
    try:
        r = subprocess.run([binpath] + args, input=stdin, capture_output=True,
                           text=True, timeout=10)
        rc, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        rc, out, err = "TIMEOUT", "", ""
    side = {}
    for extra in ("o.txt", "o2.txt"):
        if os.path.exists(extra):
            side[extra] = open(extra).read()
    return {"rc": rc, "stdout": out, "stderr": err, "side": side}

results = []
for name, args, stdin, files in CASES:
    b = run(BAWK, args, stdin, files)
    m = run(MAWK, args, stdin, files)
    same = (b["rc"] == m["rc"] and b["stdout"] == m["stdout"] and b["side"] == m["side"])
    results.append({"case": name, "args": args, "identical": same, "bawk": b, "mawk": m})
    print(f"{'SAME' if same else 'DIFF'} {name} bawk_rc={b['rc']} mawk_rc={m['rc']}")
    if not same:
        print(f"  bawk out={b['stdout']!r} err={b['stderr'][:120]!r} side={b['side']}")
        print(f"  mawk out={m['stdout']!r} err={m['stderr'][:120]!r} side={m['side']}")

n_same = sum(1 for r in results if r["identical"])
print(f"SUMMARY identical={n_same}/{len(results)} diff={len(results)-n_same}")
json.dump(results, open("probe-results.json", "w"), indent=1)
print("PROBEDONE")

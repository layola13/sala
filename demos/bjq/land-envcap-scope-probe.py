import json, subprocess
INTS = json.dumps([123456 + (i % 1000) for i in range(500000)]).encode()
INTS200 = json.dumps([123456 + (i % 1000) for i in range(200000)]).encode()
OBJS = json.dumps([{"a": i % 100} for i in range(300000)]).encode()
def run(b, filt, data):
    p = subprocess.run([b, filt], input=data, capture_output=True)
    return p.returncode, p.stdout[:60].decode(errors="replace").strip(), p.stderr[:60].decode(errors="replace").strip()
CASES = [
 ("reduce500k", "reduce .[] as $x (0; .+$x)", INTS),
 ("as-iter500k", "[.[] as $x | $x] | length", INTS),
 ("as-iter-sum500k", "[.[] as $x | $x+1] | add", INTS),
 ("def-noparam500k", "def f: .+1; map(f) | length", INTS),
 ("def-param500k", "def f($a): .+$a; map(f(1)) | length", INTS),
 ("def-closure500k", "def g: .+1; def f(h): map(h); f(g) | length", INTS),
 ("foreach500k", "[foreach .[] as $x (0; .+$x)] | length", INTS),
 ("two-reduce200k", "(reduce .[] as $x (0; .+$x)) + (reduce .[] as $x (0; .+$x))", INTS200),
 ("destructure300k", "reduce .[] as {$a} (0; .+$a)", OBJS),
 ("first-reduce500k", "first(reduce .[] as $x (0; .+$x))", INTS),
 ("limit-reduce500k", "[limit(3; foreach .[] as $x (0; .+$x))] | length", INTS),
 ("nested-reduce", "reduce .[] as $x (0; . + (reduce [1,2,3][] as $y (0; .+$y)))", INTS200),
]
for name, filt, data in CASES:
    print(name, "llvm", run("./sajq", filt, data), "asm", run("./sajq-asm", filt, data), "bjq", run("/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq", filt, data))

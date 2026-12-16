import subprocess, sys
BJQ = '/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq'
SAJQ = './sajq'
def run(binpath, args, inp):
    try:
        p = subprocess.run([binpath] + args, input=inp, capture_output=True, timeout=10)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -99, b'', b'TIMEOUT'
def norm(err):
    return err.replace(b'bjq: ', b'PROG: ').replace(b'sajq: ', b'PROG: ')
fails = 0
cells = 0
def check(name, args, inp=b'{"a":{"b":2},"c":[10,20],"s":"hi"}'):
    global fails, cells
    cells += 1
    b = run(BJQ, args, inp); s = run(SAJQ, args, inp)
    if b[0] != s[0] or b[1] != s[1] or norm(b[2]) != norm(s[2]):
        fails += 1
        print('FAIL', name, 'args=%r' % (args,))
        print('  bjq : rc=%s out=%r err=%r' % (b[0], b[1][:120], b[2][:160]))
        print('  sajq: rc=%s out=%r err=%r' % (s[0], s[1][:120], s[2][:160]))

COMPILE = ['', ' ', '#c', '#c\n', '.', '.a', '.a.', '.a..', '.a..b', '.a. b', '.a."b"', '."b"', '.a."b".c', '."b"[0]', '."b"?', '."a\\(1)b"', '.a."b"?', '.["a"]', '.a[', '.a[]', '.a[1', '.a[1:', '.[:]', '.[::2]', '.[1:2:3]', '.[1,]', '.a?', '.a??', '.a?b', '..', '...', '..a', '1', '1.', '1.+2', '1. + 2', '1..2', '1.2.3', '.5', '.5x', '-.5', '-.e3', '1e', '1e+', '1e5x', '1a', '1_0', '1.foo', '2e3e4', '0x10', '1e999', '-1e999', '"abc', '"a\\q"', '"a\\u12"', '"a\\ud800"', '"a\\ud800x"', '"a\\udc00"', '"a\\ud800\\udc00"', '"a\\ud800\\u0041"', '"\\(1"', '"\\(1)"', '"\\()"', '"\\(1 2)"', '[1,2', '[1,2]]', '[,]', '{', '{a}', '{a:1', '{a:1,}', '{,}', '{a:1 b:2}', '{a 1}', '{"a"}', '{"a":1}', '{("a")}', '{("a"):1}', '{(1)}', '{(1):2}', '{(1,2)}', '{(true):2}', '{(null):2}', '{(-1):2}', '{([1]):2}', '{(1+2):3}', '{(.5):2}', '{$x}', '{$x:1}', '{$}', '{$1}', '{$1:1}', '{a:}', '{:1}', '{1:2}', '{a:1,}', '{a:1,,}', 'if', 'if . then', 'if . then 1', 'if . then 1 else', 'if . then 1 end', 'if . 1 end', 'if . then 1 elif . then 2 end', 'if . then 1 elif . then 2 else 3 end', 'try', 'try .a catch', 'try .a catch .b catch .c', 'def', 'def f', 'def f:', 'def f: 1', 'def f: 1;', 'def f: 1; f', 'def 1: 1; .', 'def .a: 1; .', 'def f(: 1; .', 'def f(): 1; f', 'def f(): 1; f()', 'def f(x): x; f', 'def f(x): x; f(1;2)', 'def f(x;y): x; f(1)', 'def f($x): $x; f(1)', 'def f($1): $1; f(5)', 'def f(1x): 1; .', 'def f(.a): 1; .', 'def f("x"): 1; .', 'def f(-): 1; .', 'def f(@): 1; .', 'def f(x y): 1; .', 'def f(x;;y): 1; .', 'def f(;): 1; .', 'def f: 1; f(1)', 'def f(g): g; f(.)', 'def f(g): g(); f(.)', 'def f(g): g(1); f(.)', 'def f: 1; f()', 'f', 'f()', 'f(1)', 'foo', 'foo(1)', 'foo(1;2)', '$', '$1', '$.', '$a', '$a.b', '$ARGS', '$__loc__', '$ENV', '@', '@x', '@text', '@jsonx', '@csv', 'select', 'select()', 'select(.)', 'select(.;.)', 'error', 'error()', 'error(1;2)', 'range', 'range()', 'range(1;2;3;4)', 'limit', 'limit(1)', 'limit(1;.;.)', 'until', 'until(.)', 'while', 'while(.)', 'repeat', 'repeat(1)', 'nth', 'nth()', 'nth(1;2;3)', 'isempty', 'isempty(1;2)', 'first', 'first(.)', 'last', 'last(.)', 'del', 'del()', 'del(.a;.b)', 'test', 'test()', 'test("a";"b";"c")', 'sub', 'sub("a")', 'sub("a";"b";"c";"d")', 'gsub', 'gsub("a")', 'capture', 'capture("a";"b";"c")', 'match', 'scan', 'splits', 'split', 'split("a";"b")', 'join', 'join("a";"b")', 'indices', 'index', 'rindex', 'bsearch', 'abs', 'abs(1)', 'add', 'add(1)', 'length(1)', 'not(1)', 'empty(1)', 'recurse', 'getpath', 'paths', 'pow', 'sqrt', 'ascii', '.a as', '.a as $x', '.a as $x |', '.a as [$x] | .', '.a as [] | .', '.a as [$x,] | .', '.a as {} | .', '.a as {$x,} | .', '.a as {1: $x} | .', '.a as {$} | .', '.a as {$$x} | .', '.a as $1 | $1', '.a as [$x] ?// [$y] | .', '.a as [$x] ?// [$y] ?// [$z] | .', 'reduce', 'reduce .', 'reduce . $x (0;.)', 'reduce . as $x 0', 'reduce . as $x (0;.)', 'reduce . as $x (0;.;.)', 'reduce . as $x (0)', 'reduce . as $x (0;', 'foreach . as $x (0;.)', 'foreach . as $x (0;.;.)', 'foreach . as $x (0;.;.;.)', '.a # comment', '.a #c\n.b', '.#c\nb', '.a.#c\nb', '[1, #c\n2]', '"\\(1 #c\n)"', '1 #c\n+ 2', '.a |', '| .a', '.a | | .b', '.a +', '+ .a', '- .a', '--1', '1 + * 2', '.a //', '.a ?', '?', '(', ')', '(.)', '(.a', '(.a))', '.a)', '.[0]a', '.a b', '1 2', '"a" "b"', '.a as $x | {$x: 1}', '.a as $x | {$x}', '.a as $x | {$x: $x}', 'def f: .a; {f}', '{a: .a, b}', '{a: .a, "b"}', '.a as [$x, [$y]] | .', '.a as {b: [$x]} | .', '.a as {"b": $x} | .', '.a as {b: $x} | .']
for f in COMPILE:
    check('compile', [f])
RUNTIME = [
    ('.a.b', b'{"a":1}'), ('.a[0]', b'{"a":{}}'), ('.a + 1', b'{"a":"x"}'), ('. + 1', b'"x"'), ('1 + .', b'"x"'), ('. - 1', b'"x"'), ('. * 2', b'"x"'), ('. / 2', b'1'), ('1 / 0', b'null'), ('1 % 0', b'null'), ('.a | error', b'{"a":1}'), ('error("msg")', b'null'), ('error(1)', b'null'), ('error([1,2])', b'null'), ('error({"b":1,"a":2})', b'null'), ('error(null)', b'null'), ('error(true)', b'null'), ('error', b'null'), ('.[]', b'5'), ('.[]', b'null'), ('.a[]', b'{"a":5}'), ('add', b'5'), ('add', b'"x"'), ('add', b'{"a":1,"b":2}'), ('add', b'{}'), ('add', b'{"a":"x","b":1}'), ('abs', b'"x"'), ('abs', b'null'), ('abs', b'[1]'), ('abs', b'{}'), ('abs', b'true'), ('abs', b'-0'), ('abs', b'-0.0'), ('abs', b'1e2'), ('abs', b'-1e2'), ('abs', b'-1e999'), ('abs', b'-1e-999'), ('abs', b'-9007199254740993'), ('indices("a")', b'5'), ('indices("a")', b'null'), ('indices(1)', b'"abc"'), ('indices(null)', b'"abc"'), ('indices([])', b'"abc"'), ('indices("")', b'"abc"'), ('indices("aa")', b'"aaa"'), ('indices("b")', b'"\\u00e9b\\u00e9b"'), ('index("z")', b'"abc"'), ('rindex("a")', b'"banana"'), ('indices(2)', b'[1,2,2,3]'), ('indices([2,2])', b'[1,2,2,2]'), ('indices([])', b'[1]'), ('index([])', b'[1]'), ('indices("a")', b'[1]'), ('indices(1)', b'{"a":1}'), ('bsearch(1)', b'5'), ('bsearch(1)', b'"x"'), ('bsearch(2)', b'[2,2,2]'), ('bsearch(2)', b'[1,2,2,3]'), ('bsearch(4)', b'[1,3,5]'), ('bsearch(1)', b'[]'), ('bsearch("b")', b'["a","c"]'), ('bsearch(null)', b'[null,1]'), ('length', b'5'), ('keys', b'5'), ('sort', b'5'), ('.a as [$x] | .', b'{"a":{}}'), ('.a as [$x] | .', b'{"a":5}'), ('def f: f; f', b'null'), ('def f: f; try f catch .', b'null'), ('.a.b.c', b'{"a":null}'), ('.[1:2]', b'{"a":1}'), ('.[1:2]', b'5'), ('.[0]', b'"abc"'), ('.["a"]', b'[1]'), ('.a = 1', b'[1]'), ('.a += 1', b'{"a":"x"}'), ('{(.a): 1}', b'{"a":5}'), ('{(.a): 1}', b'{"a":null}'), ('test(1)', b'"abc"'), ('test("[")', b'"abc"'), ('split(1)', b'"abc"'), ('join(1)', b'[1]'), ('join(",")', b'[1,"a"]'), ('tonumber', b'"x"'), ('tostring', b'1'), ('ascii_downcase', b'5'), ('explode', b'5'), ('implode', b'[1114112]'), ('implode', b'[-1]'), ('implode', b'[55296]'), ('floor', b'"x"'), ('sqrt', b'4'), ('.a | .b', b'{"a":1}'), ('.x, error("e")', b'{"x":1}'), ('error("e"), .x', b'{"x":1}'), ('.[] | error(.)', b'[1,2]'), ('try error("x") catch .', b'null'), ('try (1/0) catch .', b'null'),
]
for f, inp in RUNTIME:
    check('runtime', [f], inp)
check('err-S', ['-S', 'error({"b":1,"a":2})'], b'null')
check('err-compact', ['-c', 'error([1,2])'], b'null')
check('err-raw', ['-r', 'error("x")'], b'null')
check('err-raw0', ['--raw-output0', 'error("x")'], b'null')
check('nul-multi', ['--raw-output0', '.x, .s'], b'{"s":"ok","x":"a\\u0000b"}')
check('nul-e', ['-e', '--raw-output0', '.x'], b'{"x":"a\\u0000b"}')
check('nul-then-err', ['--raw-output0', '.x, error("e")'], b'{"x":"a\\u0000b"}')
check('nul-two-inputs', ['--raw-output0', '.x'], b'{"x":"a\\u0000b"}\n{"x":"y"}\n')
check('usage-badopt', ['-Z', '.'], b'null')
check('usage-argjson', ['--argjson', 'a', '{bad', '.'], b'null')
check('usage-jsonargs', ['--jsonargs', '.', '{bad'], b'null')
check('usage-nofilter-file', ['-f', '/nonexistent-xyz', '.'], b'null')
check('file-missing', ['.', '/nonexistent-xyz'], b'null')
check('file-dir', ['.', '/tmp'], b'null')
check('slurpfile-missing', ['--slurpfile', 'm', '/nonexistent-xyz', '.'], b'null')
check('rawfile-missing', ['--rawfile', 'm', '/nonexistent-xyz', '.'], b'null')
check('arg-1x', ['--arg', '1x', 'v', '$1x'], b'null')
check('arg-dup', ['--arg', 'a', '1', '--arg', 'a', '2', '$a'], b'null')
check('named-mixed', ['--arg', 'z', '1', '--slurpfile', 'm', '/tmp/s7m.json', '$ARGS.named'], b'null')
check('jsonargs-arr', ['--jsonargs', '$ARGS.positional', '[1,2]', '[3]'], b'null')
check('bom-stdin', ['.'], b'\xef\xbb\xbf{"a":1}')
check('bom-mid', ['.'], b'1 \xef\xbb\xbf 2')
check('bom-double', ['.'], b'\xef\xbb\xbf\xef\xbb\xbf1')
check('bom-argjson', ['--argjson', 'a', '\xef\xbb\xbf[1]', '$a'], b'null')
check('badutf-str', ['.'], b'"\xff"')
check('badutf-key', ['.'], b'{"\xff":1}')
check('badutf-overlong', ['.'], b'"\xc0\xaf"')
check('badutf-surrogate', ['.'], b'"\xed\xa0\x80"')
check('badutf-trunc', ['.'], b'"\xe2\x82"')
check('scalar-1x', ['.'], b'1x')
check('scalar-1m2', ['.'], b'1-2')
check('scalar-true1', ['.'], b'true1')
check('scalar-1str', ['.'], b'1"a"')
check('scalar-1arr', ['.'], b'1[2]')
check('scalar-1ff', ['.'], b'1\xff')
check('scalar-inarr', ['.'], b'[1x]')
check('scalar-inarr2', ['.'], b'[1 2]')
check('scalar-obj', ['.'], b'{"a":1x}')
check('str-then-junk', ['.'], b'"a"x')
check('filter-badutf', ['"\xff"'], b'null')
check('filter-rawctl', ['"a\x01b"'], b'null')
check('filter-rawlf', ['"a\nb"'], b'null')
check('filter-lone-surr', ['"\\ud800"'], b'null')
check('filter-pair', ['"\\ud83d\\ude00"'], b'null')
check('filter-surr-nonlow', ['"\\ud800\\u0041"'], b'null')
check('argv-badutf-path', ['.', b'bad\xff.json'.decode('latin1')], b'null')
print('cells=%d fails=%d' % (cells, fails))
sys.exit(1 if fails else 0)

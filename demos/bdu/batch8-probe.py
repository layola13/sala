#!/usr/bin/env python3
import os, shutil, subprocess, sys
BIN = os.path.abspath(sys.argv[1])
ROOT = os.path.abspath('batch8-corpus')
if os.path.exists(ROOT): shutil.rmtree(ROOT)
os.makedirs(os.path.join(ROOT, 'd1'))
for p, n in [('a.bin', 5000), ('d1/b.bin', 3000), ('d1/c.txt', 2000), ('x.t\tb', 1500), ('y.ctl\x01ext', 1200)]:
    with open(os.path.join(ROOT, p), 'wb') as f: f.write(b'x' * n)
os.symlink('missing-target', os.path.join(ROOT, 'link-broken'))
os.symlink('a.bin', os.path.join(ROOT, 'link-file'))
os.symlink('d1', os.path.join(ROOT, 'link-dir'))
def run(name, args, cwd=ROOT):
    r = subprocess.run([BIN] + args, cwd=cwd, capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace')
    err = r.stderr.decode('utf-8', 'backslashreplace')
    import re
    out = re.sub(r'scan=\d+ms', 'scan=Xms', out)
    out = re.sub(r'"scan_ms":\d+', '"scan_ms":0', out)
    out = re.sub(r'"timestamp":\d+', '"timestamp":0', out)
    out = re.sub(r'"mtime":\d+', '"mtime":0', out)
    out = out.replace('bdu', 'P').replace('sadu', 'P')
    err = err.replace('bdu', 'P').replace('sadu', 'P')
    print(f"== {name} rc={r.returncode}\nOUT:{out}\nERR:{err}")
cases = [
    ('flat-top0', ['--flat', '--top', '0', '.']),
    ('ranked-top0', ['--top', '0', '.']),
    ('byext-top0', ['--by-ext', '--top', '0', '.']),
    ('paths-top0', ['--paths-only', '--top', '0', '.']),
    ('deref-excl-broken', ['-L', '-E', 'link-broken', '-s', '.']),
    ('deref-excl-glob', ['-L', '-E', 'link-*', '-s', '.']),
    ('export-dir', ['-o', '/tmp', '.']),
    ('import-dir', ['-f', '/tmp']),
    ('export-nodir', ['-o', '/nonexistent-dir-xyz/x.json', '.']),
    ('deref-broken-json', ['-L', '--json', 'link-broken']),
    ('deref-broken-ranked', ['-L', 'link-broken']),
    ('deref-broken-du', ['-L', '-k', 'link-broken']),
    ('top-neg', ['--top', '-1', '.']),
    ('top-abc', ['--top', 'abc', '.']),
    ('depth-neg', ['-d', '-1', '.']),
    ('minbytes-neg', ['--min-bytes', '-5', '.']),
    ('minbytes-4K', ['--min-bytes', '4K', '-s', '.']),
    ('minbytes-1M', ['--min-bytes', '1M', '-s', '.']),
    ('minbytes-B', ['--min-bytes', '1024B', '-s', '.']),
    ('minbytes-float', ['--min-bytes', '1.5K', '-s', '.']),
    ('multi-missing', ['-s', '.', 'missing-xyz']),
    ('multi-missing-first', ['-s', 'missing-xyz', '.']),
    ('linkfile-du', ['-k', 'link-file']),
    ('linkfile-L-du', ['-L', '-k', 'link-file']),
    ('linkdir-export', ['-o', '-', 'link-dir']),
    ('byext-ctl', ['--by-ext', '.']),
    ('import-reexport', ['-f', 'imp1.json', '-o', '-']),
    ('import-du', ['-f', 'imp1.json', '-s']),
    ('import-paths', ['-f', 'imp1.json', '--paths-only']),
    ('import-byext', ['-f', 'imp1.json', '--by-ext']),
    ('import-tree', ['-f', 'imp1.json', '--tree']),
    ('import-json', ['-f', 'imp1.json', '--json']),
]
with open(os.path.join(ROOT, 'imp1.json'), 'w') as f:
    f.write('[1,0,{},[{"name":"root\\tdir","dsize":4096},{"name":"a.bin","asize":5000,"dsize":8192},{"name":"sub","dsize":4096},{"name":"b.bin","asize":100,"dsize":4096}]]')
for name, args in cases:
    run(name, args)
imp_cases = [
    ('imp-rootleaf-emptyname', '[1,0,{},{"name":"","dsize":1}]'),
    ('imp-rootleaf-nulname', '[1,0,{},{"name":"a\\u0000b"}]'),
    ('imp-rootleaf-noname', '[1,0,{},{}]'),
    ('imp-dup-names', '[1,0,{},[{"name":"r","dsize":4096},{"name":"x","dsize":4096},{"name":"x","dsize":8192}]]'),
    ('imp-name-slash', '[1,0,{},[{"name":"r","dsize":4096},{"name":"a/b","dsize":4096}]]'),
    ('imp-name-dotdot', '[1,0,{},[{"name":"r","dsize":4096},{"name":"..","dsize":4096}]]'),
    ('imp-name-trailslash', '[1,0,{},[{"name":"r","dsize":4096},{"name":"d/","dsize":4096}]]'),
    ('imp-name-dot', '[1,0,{},[{"name":"r","dsize":4096},{"name":".","dsize":4096}]]'),
    ('imp-rootname-ctl', '[1,0,{},[{"name":"a\\u0001b","dsize":4096},{"name":"x","dsize":4096}]]'),
    ('imp-name-fffd', '[1,0,{},[{"name":"r","dsize":4096},{"name":"\\ufffd","dsize":4096}]]'),
]
for name, content in imp_cases:
    with open(os.path.join(ROOT, 'imp2.json'), 'w') as f: f.write(content)
    run(name, ['-f', 'imp2.json'])
    run(name + '-json', ['-f', 'imp2.json', '--json'])
print('BATCH8DONE')

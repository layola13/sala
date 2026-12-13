#!/usr/bin/env python3
import os, subprocess, sys, json
BIN = sys.argv[1]
os.makedirs('import-probe-tmp', exist_ok=True)
def run(name, data, args):
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p] + args, capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    if '--json' in args and r.returncode == 0:
        try:
            d = json.loads(out)
            out = 'entries=' + ','.join(f"{e['path']}:{e['disk_bytes']}" for e in d['entries'])
        except Exception as e:
            out = f'jsonerr {e} {out[:200]}'
    print(f"{name}: rc={r.returncode} out={out!r} err={r.stderr.decode('utf-8','backslashreplace').strip()!r}")
def F(name, extra): return ('{"name":"%s","asize":100,"dsize":4096%s}' % (name, extra)).encode()
def T(*fs): return b'[1,0,{},[{"name":"r","dsize":4096},' + b','.join(fs) + b']]'
run('hl-nlink1-absent', T(F('a',',"ino":9,"nlink":1'), F('b',',"ino":9,"nlink":1')), ['-s'])
run('hl-nlink1-true', T(F('a',',"ino":9,"nlink":1,"hlnkc":true'), F('b',',"ino":9,"nlink":1,"hlnkc":true')), ['-s'])
run('hl-nlink0-true', T(F('a',',"ino":9,"hlnkc":true'), F('b',',"ino":9,"hlnkc":true')), ['-s'])
run('hl-nlink0-absent', T(F('a',',"ino":9'), F('b',',"ino":9')), ['-s'])
run('hl-mixed-nlink', T(F('a',',"ino":9,"nlink":2'), F('b',',"ino":9,"nlink":1')), ['-s'])
run('hl-dev-diff', T(F('a',',"ino":9,"nlink":2,"dev":1'), F('b',',"ino":9,"nlink":2,"dev":2')), ['-s'])
run('hl-dev-same', T(F('a',',"ino":9,"nlink":2,"dev":1'), F('b',',"ino":9,"nlink":2,"dev":1')), ['-s'])
run('hl-winner-za', T(F('z',',"ino":9,"nlink":2,"hlnkc":true'), F('a',',"ino":9,"nlink":2,"hlnkc":true')), ['--json'])
run('hl-winner-nested', b'[1,0,{},[{"name":"r","dsize":4096},[{"name":"s","dsize":4096},{"name":"z","asize":100,"dsize":4096,"ino":9,"nlink":2,"hlnkc":true}],{"name":"a","asize":100,"dsize":4096,"ino":9,"nlink":2,"hlnkc":true}]]', ['--json'])
run('hl-three', T(F('m',',"ino":9,"nlink":3,"hlnkc":true'), F('a',',"ino":9,"nlink":3,"hlnkc":true'), F('z',',"ino":9,"nlink":3,"hlnkc":true')), ['--json'])
run('symlink-only', T(F('l',',"symlink":true')), ['--json'])
run('notreg-only', T(F('p',',"notreg":true')), ['--json'])
run('hl-dir-ino', b'[1,0,{},[{"name":"r","dsize":4096},[{"name":"s","dsize":4096,"ino":9,"nlink":2,"hlnkc":true},{"name":"f","asize":100,"dsize":4096,"ino":9,"nlink":2,"hlnkc":true}]]', ['-s'])
run('hl-single-true-exp', T(F('a',',"ino":9,"nlink":1,"hlnkc":true')), ['-o','-'])
run('hl-single-nlink2-exp', T(F('a',',"ino":9,"nlink":2')), ['-o','-'])
run('hl-single-nlink0true-exp', T(F('a',',"ino":9,"hlnkc":true')), ['-o','-'])
print('IMPORTPROBE7DONE')

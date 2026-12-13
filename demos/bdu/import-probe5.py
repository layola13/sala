#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
cases = {
 'obj-eof-nested': b'[1,0,{},[{"name":"r","dsize":4096},{"',
 'rootleaf-obj-eof': b'[1,0,{}, {',
 'rootleaf-comma-eof': b'[1,0,{}, {"name":"f",',
 'dirarr-obj-ws-eof': b'[1,0,{},[{ ',
 'dirarr-obj-comma-eof': b'[1,0,{},[{"name":"r",',
 'elem-obj-eof': b'[1,0,{},[{"name":"r","dsize":4096},[{"name":"s","dsize":4096},{',
 'hdr-obj-eof2': b'[1,0,{"a":1',
 'info-obj-eof-after-pair': b'[1,0,{},[{"name":"r","dsize":4096',
}
os.makedirs('import-probe-tmp', exist_ok=True)
for name, data in cases.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-s'], capture_output=True)
    print(f"{name}: rc={r.returncode} out={r.stdout.decode('utf-8','backslashreplace').strip()!r} err={r.stderr.decode('utf-8','backslashreplace').strip()!r}")
for name, data in {
 'exp-mtime-u64max': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":18446744073709551615},{"name":"f","asize":1,"dsize":4096,"mtime":9223372036854775808}]]',
 'exp-hl-false': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":7,"ino":9,"nlink":2,"hlnkc":false}]]',
 'exp-ino-nlink1': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":7,"ino":9,"nlink":1}]]',
 'exp-ino-nonlink': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":7,"ino":9}]]',
 'exp-hl-nlink1': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"ino":9,"nlink":1,"hlnkc":true}]]',
 'exp-symlink0': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"l","asize":0,"dsize":0,"mtime":5,"notreg":true,"symlink":true}]]',
 'exp-symlink-dsize': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"l","asize":3,"dsize":4096,"mtime":5,"notreg":true,"symlink":true}]]',
 'exp-notreg-fields': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"p","asize":5,"dsize":4096,"mtime":5,"notreg":true}]]',
 'exp-file-empty-mtime': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":0,"dsize":0,"mtime":5}]]',
 'exp-dir-dsize0': b'[1,0,{},[{"name":"r","dsize":0,"mtime":5,"dev":0}]]',
 'exp-dir-hl': b'[1,0,{},[{"name":"r","dsize":4096,"ino":9,"nlink":2,"hlnkc":true}]]',
 'exp-file-dev': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"dev":7}]]',
}.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-o', '-'], capture_output=True)
    print(f"{name}: rc={r.returncode} out={r.stdout.decode('utf-8','backslashreplace').strip()!r} err={r.stderr.decode('utf-8','backslashreplace').strip()!r}")
print('IMPORTPROBE5DONE')

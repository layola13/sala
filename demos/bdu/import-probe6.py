#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
os.makedirs('import-probe-tmp', exist_ok=True)
def run(name, data, args):
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p] + args, capture_output=True)
    print(f"{name}: rc={r.returncode} out={r.stdout.decode('utf-8','backslashreplace').strip()!r} err={r.stderr.decode('utf-8','backslashreplace').strip()!r}")
run('exp-file-mtime-2p32m1', b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":4294967295}]]', ['-o','-'])
run('exp-file-mtime-2p32', b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":4294967296}]]', ['-o','-'])
run('exp-file-mtime-5e9', b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"mtime":5000000000}]]', ['-o','-'])
run('exp-dir-mtime-2p32', b'[1,0,{},[{"name":"r","dsize":4096,"mtime":4294967296}]]', ['-o','-'])
run('exp-dir-mtime-2p63', b'[1,0,{},[{"name":"r","dsize":4096,"mtime":9223372036854775808}]]', ['-o','-'])
run('exp-sym-mtime-2p63', b'[1,0,{},[{"name":"r","dsize":4096},{"name":"l","asize":1,"dsize":0,"mtime":9223372036854775808,"notreg":true,"symlink":true}]]', ['-o','-'])
run('exp-notreg-mtime-2p63', b'[1,0,{},[{"name":"r","dsize":4096},{"name":"p","asize":0,"dsize":0,"mtime":9223372036854775808,"notreg":true}]]', ['-o','-'])
HL = b'[1,0,{},[{"name":"r","dsize":4096},{"name":"a","asize":100,"dsize":4096,"ino":9,"nlink":2%s},{"name":"b","asize":100,"dsize":4096,"ino":9,"nlink":2%s}]]'
run('hl-dedup-true', HL % (b',"hlnkc":true', b',"hlnkc":true'), ['-s'])
run('hl-dedup-false', HL % (b',"hlnkc":false', b',"hlnkc":false'), ['-s'])
run('hl-dedup-absent', HL % (b'', b''), ['-s'])
run('hl-dedup-true-exp', HL % (b',"hlnkc":true', b',"hlnkc":true'), ['-o','-'])
run('hl-dedup-false-exp', HL % (b',"hlnkc":false', b',"hlnkc":false'), ['-o','-'])
HL0 = b'[1,0,{},[{"name":"r","dsize":4096},{"name":"a","asize":100,"dsize":4096,"ino":0,"nlink":2,"hlnkc":true},{"name":"b","asize":100,"dsize":4096,"ino":0,"nlink":2,"hlnkc":true}]]'
run('hl-ino0', HL0, ['-s'])
run('hl-ino0-exp', HL0, ['-o','-'])
HLN = b'[1,0,{},[{"name":"r","dsize":4096},{"name":"a","asize":100,"dsize":4096,"nlink":2,"hlnkc":true},{"name":"b","asize":100,"dsize":4096,"nlink":2,"hlnkc":true}]]'
run('hl-noino', HLN, ['-s'])
run('hl-noino-exp', HLN, ['-o','-'])
run('hl-countlinks', HL % (b',"hlnkc":true', b',"hlnkc":true'), ['-l','-s'])
print('IMPORTPROBE6DONE')

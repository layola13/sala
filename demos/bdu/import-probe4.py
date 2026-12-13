#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
R = b'[{"name":"r","dsize":4096}]'
cases = {
 'mtime-i64max-plus1': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":9223372036854775808}]]',
 'mtime-u64max': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":18446744073709551615}]]',
 'mtime-neg-float': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-1.5}]]',
 'mtime-neg-leading0': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-01}]]',
 'mtime-neg0': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-0}]]',
 'mtime-neg-exp': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-1e3}]]',
 'dirarr-eof': b'[1,0,{},[',
 'dirarr-obj-eof': b'[1,0,{},[{',
 'dirarr-objkey-eof': b'[1,0,{},[{"',
 'info-unk-tru': b'[1,0,{},[{"name":"r","dsize":4096,"u":tru}]]',
 'info-unk-01': b'[1,0,{},[{"name":"r","dsize":4096,"u":01}]]',
 'info-unk-arr-trunc': b'[1,0,{},[{"name":"r","dsize":4096,"u":[1,2}]]',
 'info-unk-obj-trunc': b'[1,0,{},[{"name":"r","dsize":4096,"u":{"a":1}]]',
 'hdr-val-eof': b'[1,0,{"a":',
 'hdr-key-eof': b'[1,0,{',
 'hdr-colon-eof': b'[1,0,{"a"',
 'hdr-arr-elem-eof': b'[1,0,{"a":[',
 'dsize-arr': b'[1,0,{},[{"name":"r","dsize":[]}]]',
 'name-arr': b'[1,0,{},[{"name":[],"dsize":4096}]]',
 'bool-arr': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"hlnkc":[]}]]',
 'bool-null': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"hlnkc":null}]]',
 'ver-01': b'[01,0,{},' + R + b']',
 'ver-neg0': b'[-0,0,{},' + R + b']',
 'minor-neg': b'[1,-1,{},' + R + b']',
 'minor-float': b'[1,0.5,{},' + R + b']',
 'hdr-notobj-str': b'[1,0,"x",' + R + b']',
 'hdr-notobj-null': b'[1,0,null,' + R + b']',
 'tree-after-hdr-eof': b'[1,0,{},',
 'comma-after-ver-eof': b'[1,',
 'obj-pair-eof2': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":5',
 'obj-comma-eof': b'[1,0,{},[{"name":"r",',
 'name-empty-esc': b'[1,0,{},[{"name":"\\u0000","dsize":4096}]]',
 'name-nul-byte': b'[1,0,{},[{"name":"r\\u0000x","dsize":4096}]]',
}
os.makedirs('import-probe-tmp', exist_ok=True)
for name, data in cases.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-s'], capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    err = r.stderr.decode('utf-8', 'backslashreplace').strip()
    print(f"{name}: rc={r.returncode} out={out!r} err={err!r}")
# export roundtrips
for name, data in {
 'exp-mtime0': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":0,"dev":3},{"name":"f","asize":1,"dsize":4096,"mtime":0}]]',
 'exp-mtime5': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":5,"dev":3},{"name":"f","asize":1,"dsize":4096,"mtime":7,"ino":9,"nlink":2,"hlnkc":true}]]',
 'exp-nomtime': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096}]]',
 'exp-symlink': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"l","asize":3,"dsize":0,"notreg":true,"symlink":true}]]',
 'exp-notreg': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"p","asize":0,"dsize":0,"notreg":true}]]',
}.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-o', '-'], capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    err = r.stderr.decode('utf-8', 'backslashreplace').strip()
    print(f"{name}: rc={r.returncode} out={out!r} err={err!r}")
print('IMPORTPROBE4DONE')

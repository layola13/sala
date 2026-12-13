#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
R = b'[{"name":"r","dsize":4096}]'
def H(inner): return b'[1,0,{' + inner + b'},' + R + b']'
def L(inner): return b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,' + inner + b'}]]'
cases = {
 'hdr-arr-trunc': b'[1,0,{"a":[1,2',
 'hdr-arr-trunc-comma': b'[1,0,{"a":[1,2,',
 'hdr-arr-missing-comma': H(b'"a":[1 2]'),
 'hdr-obj-missing-comma': H(b'"a":1 "b":2'),
 'hdr-obj-missing-colon': H(b'"a" 1'),
 'hdr-obj-key-num': H(b'5:1'),
 'hdr-arr-trailing-comma': H(b'"a":[1,]'),
 'hdr-truex': H(b'"a":truex'),
 'hdr-true-comma': H(b'"a":true,"b":2'),
 'hdr-nul': H(b'"a":nul'),
 'hdr-nullx': H(b'"a":nullx'),
 'hdr-num-5dot': H(b'"a":5.'),
 'hdr-num-dot5': H(b'"a":.5'),
 'hdr-num-plus': H(b'"a":+5'),
 'hdr-num-5e': H(b'"a":5e'),
 'hdr-num-5eplus': H(b'"a":5e+'),
 'hdr-num-neg0': H(b'"a":-0'),
 'hdr-num-big': H(b'"a":99999999999999999999999999999'),
 'hdr-str-ctrl': H(b'"a":"x\x01y"'),
 'hdr-nested-trunc': b'[1,0,{"a":{"b":[1,{"c":2}',
 'mtime-float': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":1.5}]]',
 'mtime-exp': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":1e3}]]',
 'mtime-over': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":99999999999999999999999}]]',
 'mtime-min': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-9223372036854775808}]]',
 'mtime-under': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-9223372036854775809}]]',
 'mtime-leading0': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":01}]]',
 'mtime-str': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":"5"}]]',
 'bool-truex': L(b'"hlnkc":truex'),
 'bool-True': L(b'"hlnkc":True'),
 'bool-1': L(b'"symlink":1'),
 'dsize-4096x': b'[1,0,{},[{"name":"r","dsize":4096x}]]',
 'dsize-4096e': b'[1,0,{},[{"name":"r","dsize":4096e}]]',
 'name-true': b'[1,0,{},[{"name":true,"dsize":4096}]]',
 'key-num': b'[1,0,{},[{5:"r","dsize":4096}]]',
 'obj-empty': b'[1,0,{},[{}]]',
 'dir-arr-obj-only': b'[1,0,{},[{"name":"r","dsize":4096}]]',
 'dir-arr-two-obj': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"s","dsize":4096}]]',
 'leaf-arr-child': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096},[{"name":"s","dsize":4096},{"name":"g","asize":1,"dsize":4096}]]]',
 'root-arr-num': b'[1,0,{},[5]]',
 'root-str': b'[1,0,{},"x"]',
 'root-num': b'[1,0,{},5]',
 'root-null': b'[1,0,{},null]',
 'root-true': b'[1,0,{},true]',
 'elem-str': b'[1,0,{},[{"name":"r","dsize":4096},"x"]]',
 'elem-arr-empty': b'[1,0,{},[{"name":"r","dsize":4096},[]]]',
 'elem-arr-num': b'[1,0,{},[{"name":"r","dsize":4096},[5]]]',
 'name-slash-only': b'[1,0,{},[{"name":"/","dsize":4096}]]',
 'name-dotdot': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"..","asize":1,"dsize":4096}]]',
 'dsize-ws': b'[1,0,{},[{"name":"r","dsize": 4096 }]]',
 'ver-ws': b'[ 1 , 0 , {} , ' + R + b']',
 'final-bracket-ws': b'[1,0,{},' + R + b' ]',
 'extra-close': b'[1,0,{},' + R + b']]',
 'two-trees': b'[1,0,{},' + R + b',' + R + b']',
}
os.makedirs('import-probe-tmp', exist_ok=True)
for name, data in cases.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-s'], capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    err = r.stderr.decode('utf-8', 'backslashreplace').strip()
    print(f"{name}: rc={r.returncode} out={out!r} err={err!r}")
# export after import with negative mtime
p = os.path.join('import-probe-tmp', 'mtime-neg-export.json')
with open(p, 'wb') as f: f.write(b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-5},{"name":"f","asize":1,"dsize":4096,"mtime":-9223372036854775808}]]')
r = subprocess.run([BIN, '-f', p, '-o', '-'], capture_output=True)
print(f"mtime-neg-export: rc={r.returncode} out={r.stdout.decode('utf-8','backslashreplace').strip()!r} err={r.stderr.decode('utf-8','backslashreplace').strip()!r}")
print('IMPORTPROBE3DONE')

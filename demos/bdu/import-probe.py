#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
cases = {
 'empty': b'',
 'space': b' ',
 'lbrack': b'[',
 'v1': b'[1',
 'v1c': b'[1,',
 'v10': b'[1,0',
 'v10c': b'[1,0,',
 'hdr-empty': b'[1,0,{}',
 'hdr-empty-c': b'[1,0,{},',
 'hdr-tree-emptyarr': b'[1,0,{},[]]',
 'hdr-tree-obj': b'[1,0,{},{}]',
 'ver2': b'[2,0,{},[]]',
 'ver0': b'[0,0,{},[]]',
 'ver19': b'[1,9,{},[]]',
 'ver-neg': b'[-1,0,{},[]]',
 'garbage': b'x',
 'garbage2': b'[[',
 'hdr-num': b'[1,0,5,[]]',
 'hdr-arr': b'[1,0,[],[]]',
 'tree-noname': b'[1,0,{},[{"dsize":4096}]]',
 'tree-nodsize': b'[1,0,{},[{"name":"r"}]]',
 'tree-neg-asize': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":-5,"dsize":4096}]]',
 'tree-str-dsize': b'[1,0,{},[{"name":"r","dsize":"4096"}]]',
 'tree-float-dsize': b'[1,0,{},[{"name":"r","dsize":4096.5}]]',
 'trailing': b'[1,0,{},[{"name":"r","dsize":4096}]]xyz',
 'trailing-ws': b'[1,0,{},[{"name":"r","dsize":4096}]]  \n',
 'ws-prefix': b'  [1,0,{},[{"name":"r","dsize":4096}]]',
 'hdr-progver-num': b'[1,0,{"progname":"x","progver":3,"timestamp":1},[{"name":"r","dsize":4096}]]',
 'hdr-extra': b'[1,0,{"progname":"x","progver":"1","timestamp":1,"extra":{"a":[1,2,{"b":true}]}},[{"name":"r","dsize":4096}]]',
 'leaf-extra': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":10,"dsize":4096,"unknown":[1,{"x":2}]}]]',
 'name-num': b'[1,0,{},[{"name":5,"dsize":4096}]]',
 'dup-name-key': b'[1,0,{},[{"name":"r","name":"q","dsize":4096}]]',
 'hl-noino': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":10,"dsize":4096,"hlnkc":true,"nlink":2}]]',
 'symlink-leaf': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"l","asize":3,"dsize":0,"notreg":true,"symlink":true}]]',
 'empty-name': b'[1,0,{},[{"name":"","dsize":4096}]]',
 'slash-name': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"a/b","asize":1,"dsize":4096}]]',
 'deep-arr': b'[1,0,{},[{"name":"r","dsize":4096},[{"name":"s","dsize":4096},{"name":"f","asize":1,"dsize":4096}]]]',
 'arr-in-arr-bad': b'[1,0,{},[{"name":"r","dsize":4096},[5]]]',
 'obj-then-arr': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096},[{"name":"s","dsize":4096}]]]',
 'missing-comma': b'[1,0,{},[{"name":"r" "dsize":4096}]]',
 'missing-colon': b'[1,0,{},[{"name" "r","dsize":4096}]]',
 'single-quote': b"[1,0,{},[{'name':'r','dsize':4096}]]",
 'unclosed-str': b'[1,0,{},[{"name":"r,"dsize":4096}]]',
 'bad-escape': b'[1,0,{},[{"name":"r\\q","dsize":4096}]]',
 'unicode-esc': b'[1,0,{},[{"name":"r\\u4e2d","dsize":4096}]]',
 'surrogate': b'[1,0,{},[{"name":"r\\ud83d\\ude00","dsize":4096}]]',
 'ctrl-in-str': b'[1,0,{},[{"name":"r\x01","dsize":4096}]]',
 'big-num': b'[1,0,{},[{"name":"r","dsize":99999999999999999999999}]]',
 'exp-num': b'[1,0,{},[{"name":"r","dsize":4e3}]]',
}
os.makedirs('import-probe-tmp', exist_ok=True)
for name, data in cases.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-s'], capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    err = r.stderr.decode('utf-8', 'backslashreplace').strip()
    print(f"{name}: rc={r.returncode} out={out!r} err={err!r}")
print('IMPORTPROBEDONE')

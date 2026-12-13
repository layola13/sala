#!/usr/bin/env python3
import os, subprocess, sys
BIN = sys.argv[1]
R = b'[{"name":"r","dsize":4096}]'
cases = {
 'minor2': b'[1,2,{},' + R + b']',
 'minor-big': b'[1,999,{},' + R + b']',
 'root-leaf': b'[1,0,{}, {"name":"f","asize":1,"dsize":4096}]',
 'root-leaf-noname': b'[1,0,{}, {"asize":1}]',
 'trunc-after-elem': b'[1,0,{},[{"name":"r","dsize":4096}',
 'trunc-after-elem-comma': b'[1,0,{},[{"name":"r","dsize":4096},',
 'trunc-in-obj-key': b'[1,0,{},[{"na',
 'trunc-in-obj-colon': b'[1,0,{},[{"name"',
 'trunc-in-obj-val': b'[1,0,{},[{"name":',
 'trunc-in-str': b'[1,0,{},[{"name":"r',
 'trunc-after-hdr-obj': b'[1,0,{"progname":"x"',
 'trunc-after-hdr-pair': b'[1,0,{"progname":"x",',
 'trunc-after-tree': b'[1,0,{},[{"name":"r","dsize":4096}]',
 'trunc-mid-num': b'[1,0,{},[{"name":"r","dsize":409',
 'trunc-esc': b'[1,0,{},[{"name":"r\\',
 'trunc-uesc': b'[1,0,{},[{"name":"r\\u4e',
 'obj-trailing-comma': b'[1,0,{},[{"name":"r","dsize":4096,}]]',
 'arr-trailing-comma': b'[1,0,{},[{"name":"r","dsize":4096},]]',
 'hdr-trailing-comma': b'[1,0,{"a":1,},' + R + b']',
 'lone-high-surr': b'[1,0,{},[{"name":"r\\ud83d","dsize":4096}]]',
 'lone-low-surr': b'[1,0,{},[{"name":"r\\ude00","dsize":4096}]]',
 'surr-high-then-a': b'[1,0,{},[{"name":"r\\ud83da","dsize":4096}]]',
 'bad-hex': b'[1,0,{},[{"name":"r\\u4ezz","dsize":4096}]]',
 'esc-slash': b'[1,0,{},[{"name":"r\\/x","dsize":4096}]]',
 'hlnkc-num': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"hlnkc":5}]]',
 'hlnkc-str': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"hlnkc":"x"}]]',
 'hlnkc-false': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"hlnkc":false,"ino":7,"nlink":2}]]',
 'dsize-bool': b'[1,0,{},[{"name":"r","dsize":true}]]',
 'asize-null': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":null,"dsize":4096}]]',
 'mtime-neg': b'[1,0,{},[{"name":"r","dsize":4096,"mtime":-1}]]',
 'ino-float': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"ino":1.5}]]',
 'unk-neg': b'[1,0,{},[{"name":"r","dsize":4096,"u":-5}]]',
 'unk-exp': b'[1,0,{},[{"name":"r","dsize":4096,"u":4e3}]]',
 'unk-float': b'[1,0,{},[{"name":"r","dsize":4096,"u":1.5}]]',
 'unk-true': b'[1,0,{},[{"name":"r","dsize":4096,"u":true}]]',
 'unk-tru': b'[1,0,{},[{"name":"r","dsize":4096,"u":tru}]]',
 'unk-null': b'[1,0,{},[{"name":"r","dsize":4096,"u":null}]]',
 'unk-badesc': b'[1,0,{},[{"name":"r","dsize":4096,"u":"a\\q"}]]',
 'unk-leading0': b'[1,0,{},[{"name":"r","dsize":4096,"u":01}]]',
 'dsize-leading0': b'[1,0,{},[{"name":"r","dsize":01}]]',
 'dsize-plus': b'[1,0,{},[{"name":"r","dsize":+5}]]',
 'dsize-dot5': b'[1,0,{},[{"name":"r","dsize":.5}]]',
 'dsize-5dot': b'[1,0,{},[{"name":"r","dsize":5.}]]',
 'dsize-zero': b'[1,0,{},[{"name":"r","dsize":0}]]',
 'ws-garbage': b'  x',
 'bom': b'\xef\xbb\xbf[1,0,{},' + R + b']',
 'crlf': b'[1,0,{},\r\n' + R + b']',
 'tab-ws': b'[\t1,0,{},' + R + b']',
 'ver-float': b'[1.0,0,{},' + R + b']',
 'ver-str': b'["1",0,{},' + R + b']',
 'name-esc-key': b'[1,0,{},[{"na\\u006de":"r","dsize":4096}]]',
 'key-case': b'[1,0,{},[{"Name":"r","dsize":4096}]]',
 'asize-big': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":18446744073709551615,"dsize":4096}]]',
 'asize-over': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":18446744073709551616,"dsize":4096}]]',
 'dev-neg': b'[1,0,{},[{"name":"r","dsize":4096,"dev":-1}]]',
 'notreg-num': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"notreg":1}]]',
 'symlink-false-notreg': b'[1,0,{},[{"name":"r","dsize":4096},{"name":"f","asize":1,"dsize":4096,"notreg":true,"symlink":false}]]',
}
os.makedirs('import-probe-tmp', exist_ok=True)
for name, data in cases.items():
    p = os.path.join('import-probe-tmp', name + '.json')
    with open(p, 'wb') as f: f.write(data)
    r = subprocess.run([BIN, '-f', p, '-s'], capture_output=True)
    out = r.stdout.decode('utf-8', 'backslashreplace').strip()
    err = r.stderr.decode('utf-8', 'backslashreplace').strip()
    print(f"{name}: rc={r.returncode} out={out!r} err={err!r}")
print('IMPORTPROBE2DONE')

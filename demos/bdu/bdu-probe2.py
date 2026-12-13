#!/usr/bin/env python3
import os, shutil, subprocess, sys
BIN = os.path.abspath(sys.argv[1]); LABEL = sys.argv[2] if len(sys.argv)>2 else BIN
ROOT = os.path.abspath('probe2-corpus')
def build():
    if os.path.exists(ROOT): shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    def w(p, data=b'x'):
        fp=os.path.join(ROOT,p); os.makedirs(os.path.dirname(fp),exist_ok=True)
        with open(fp,'wb') as f: f.write(data)
    # human boundaries (apparent sizes)
    for n in [0,1,512,1023,1024,1025,1536,1048575,1048576,1572864,1073741824//1024]:
        w(f'hb/s{n}.bin', b'x'*n if n<2000000 else b'x')
    with open(os.path.join(ROOT,'hb/s1073741824.bin'),'wb') as f: f.truncate(1073741824)
    with open(os.path.join(ROOT,'hb/s1099511627776.bin'),'wb') as f: f.truncate(1099511627776)
    # LCA hardlinks: inode in x/y, x/z, and w (LCA=x for first two, root for w)
    w('x/y/shared.bin', b'y'*5000); w('x/y/ya.bin', b'a'*100)
    os.makedirs(os.path.join(ROOT,'x/z')); os.link(os.path.join(ROOT,'x/y/shared.bin'), os.path.join(ROOT,'x/z/shared.bin'))
    w('x/z/zb.bin', b'b'*200)
    os.makedirs(os.path.join(ROOT,'w')); os.link(os.path.join(ROOT,'x/y/shared.bin'), os.path.join(ROOT,'w/shared.bin'))
    w('x/xfile.bin', b'c'*300)
    # extensions
    w('ext/a.TXT', b'x'*10); w('ext/b.tar.gz', b'x'*20); w('ext/c.tar', b'x'*30)
    w('ext/.hiddenrc', b'x'*40); w('ext/noext', b'x'*50); w('ext/d.', b'x'*60)
    w('ext/e.txt', b'x'*70); w('ext/f.TXT', b'x'*80)
    # cache tag variants
    w('cacheok/CACHEDIR.TAG', b'Signature: 8a477f597d28d172789f06886806bc55\n'); w('cacheok/big.bin', b'x'*9000)
    w('cachebad/CACHEDIR.TAG', b'not a signature'); w('cachebad/big.bin', b'x'*9000)
    w('cacheempty/CACHEDIR.TAG', b''); w('cacheempty/big.bin', b'x'*9000)
    # exclude glob targets
    w('ex/keep.bin', b'x'*100); w('ex/drop.bin', b'x'*200); w('ex/sub/drop.bin', b'x'*300); w('ex/sub/keep.txt', b'x'*400)
    # symlink loop
    os.makedirs(os.path.join(ROOT,'loop')); os.symlink('..', os.path.join(ROOT,'loop/up')); os.symlink('.', os.path.join(ROOT,'loop/self'))
    w('loop/f.bin', b'x'*111)
    # sizes for min-bytes units
    w('units/u999.bin', b'x'*999); w('units/u1000.bin', b'x'*1000); w('units/u1024.bin', b'x'*1024); w('units/u1500.bin', b'x'*1500)
    # tie sizes for sort stability
    w('tie/b.bin', b'x'*4096); w('tie/a.bin', b'x'*4096); w('tie/c.bin', b'x'*4096)
    w('tie/sub/z.bin', b'x'*4096)
CELLS = [
    ('lca-d1', ['-d','1','-k','.'], '.', 0),
    ('lca-d2', ['-d','2','-k','x'], '.', 0),
    ('lca-json', ['--json','-d','2','x'], '.', 0),
    ('lca-sum-x', ['-s','-k','x'], '.', 0),
    ('lca-sum-xw', ['-s','-k','x','w'], '.', 0),
    ('lca-countlinks', ['-l','-d','2','-k','x'], '.', 0),
    ('hb-apparent', ['-a','--flat','--top','30','hb'], '.', 1),
    ('hb-si', ['--si','-a','--flat','--top','30','hb'], '.', 1),
    ('hb-json', ['--json','hb'], '.', 0),
    ('ext-byext', ['--json','--by-ext','ext'], '.', 0),
    ('ext-byext-view', ['--by-ext','ext'], '.', 0),
    ('cacheok', ['--exclude-caches','-s','cacheok'], '.', 0),
    ('cachebad', ['--exclude-caches','-s','cachebad'], '.', 0),
    ('cacheempty', ['--exclude-caches','-s','cacheempty'], '.', 0),
    ('cache-all', ['--exclude-caches','-s','.'], '.', 0),
    ('ex-name', ['-E','drop.bin','-s','ex'], '.', 0),
    ('ex-star', ['-E','*.bin','-s','ex'], '.', 0),
    ('ex-path', ['-E','ex/sub','-s','.'], '.', 0),
    ('ex-doublestar', ['-E','**/drop.bin','-s','ex'], '.', 0),
    ('ex-q', ['-E','drop.bi?','-s','ex'], '.', 0),
    ('loop-L', ['-L','-s','loop'], '.', 0),
    ('loop-noderef', ['-s','loop'], '.', 0),
    ('loop-json-L', ['--json','-L','loop'], '.', 0),
    ('units-1k', ['--min-bytes','1K','--paths-only','units'], '.', 1),
    ('units-1kb', ['--min-bytes','1KB','--paths-only','units'], '.', 1),
    ('units-1000', ['--min-bytes','1000','--paths-only','units'], '.', 1),
    ('units-1.5k', ['--min-bytes','1.5K','--paths-only','units'], '.', 1),
    ('units-1m', ['--min-bytes','1M','--paths-only','units'], '.', 1),
    ('units-0', ['--min-bytes','0','--paths-only','units'], '.', 1),
    ('units-badunit', ['--min-bytes','5X','units'], '.', 0),
    ('units-neg', ['--min-bytes','-5K','units'], '.', 0),
    ('thr-neg', ['-t','-5K','-k','.'], '.', 0),
    ('thr-pos', ['-t','5K','-k','.'], '.', 0),
    ('thr-apparent', ['-t','5K','-a','-k','.'], '.', 0),
    ('tie-flat', ['--flat','tie'], '.', 1),
    ('tie-tree', ['--tree','tie'], '.', 1),
    ('tie-sortname', ['--sort','name','tie'], '.', 1),
    ('export-file', ['-o','../export-out.json','.'], '.', 0),
    ('export-hl', ['-o','-','x'], '.', 0),
    ('conflict-flat-tree', ['--flat','--tree','.'], '.', 0),
    ('conflict-json-tree', ['--json','--tree','.'], '.', 0),
    ('conflict-sum-depth', ['-s','-d','1','.'], '.', 0),
    ('conflict-sum-top', ['-s','--top','3','.'], '.', 0),
    ('conflict-k-m', ['-k','-m','-s','.'], '.', 0),
    ('conflict-b-k', ['-b','-k','-s','.'], '.', 0),
    ('conflict-json-sum', ['--json','-s','.'], '.', 0),
    ('conflict-paths-json', ['--paths-only','--json','.'], '.', 0),
    ('conflict-export-import', ['-o','-','-f','-','.'], '.', 0),
    ('total-ranked', ['-c','.'], '.', 1),
    ('h-ranked', ['-h','.'], '.', 1),
    ('k-ranked', ['-k','.'], '.', 1),
    ('apparent-ranked', ['-a','.'], '.', 1),
    ('si-ranked', ['--si','.'], '.', 1),
    ('json-multi', ['--json','x','w'], '.', 0),
    ('json-apparent', ['--json','-a','.'], '.', 0),
    ('json-minbytes', ['--json','--min-bytes','5K','.'], '.', 0),
    ('json-exclude', ['--json','-E','*.bin','.'], '.', 0),
    ('deref-json-broken', ['--json','-L','.'], '.', 0),
    ('selfupdate-check', ['--self-update','--check'], '.', 0),
    ('version-xyz', ['--version','1.2.3'], '.', 0),
    ('opt-eq', ['--top=2','.'], '.', 1),
    ('opt-depth-eq', ['--max-depth=1','-k','.'], '.', 0),
    ('opt-missing-val', ['--top'], '.', 0),
    ('opt-j-joined', ['-j1','-s','.'], '.', 0),
    ('opt-d-joined', ['-d1','-k','.'], '.', 0),
    ('opt-bundle', ['-sk','.'], '.', 0),
    ('opt-bundle2', ['-sL','.'], '.', 0),
    ('empty-root-json', ['--json','x/z'], '.', 0),
    ('root-trailslash', ['-s','x/'], '.', 0),
    ('root-dotdot', ['-s','x/../w'], '.', 0),
    ('abs-root', ['-s', os.path.join(ROOT,'x')], '.', 0),
]
def main():
    if '--rebuild' in sys.argv or not os.path.exists(ROOT): build()
    print(f'### {LABEL} bin={BIN}')
    for name,args,cwdsub,ordered in CELLS:
        cwd = ROOT if cwdsub=='.' else cwdsub
        try:
            r = subprocess.run([BIN]+args, cwd=cwd, capture_output=True, timeout=60)
            out=r.stdout
            if b'\x00' in out:
                parts=[p.decode('utf-8','backslashreplace') for p in out.split(b'\x00') if p]
                out_s='NUL:'+'|'.join(parts if ordered else sorted(parts))
            else:
                lines=[l.decode('utf-8','backslashreplace') for l in out.split(b'\n') if l]
                out_s=('ORDER:'+'|'.join(lines)) if ordered else '\n'.join(sorted(lines))
            err=r.stderr.decode('utf-8','backslashreplace').strip().replace('\n',' / ')[:300]
            print(f'== {name} rc={r.returncode}'); print(out_s if out_s else '(no stdout)')
            if err: print(f'--stderr: {err}')
        except subprocess.TimeoutExpired:
            print(f'== {name} TIMEOUT')
if __name__=='__main__': main()

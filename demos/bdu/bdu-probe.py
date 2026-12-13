#!/usr/bin/env python3
"""Behavioral probes for bdu (and GNU du) semantics. Usage: bdu-probe.py BINARY [LABEL]
Cells run in probe-corpus; ORDER cells keep raw order, others sorted."""
import os, shutil, subprocess, sys

BIN = os.path.abspath(sys.argv[1])
LABEL = sys.argv[2] if len(sys.argv) > 2 else BIN
ROOT = os.path.abspath('probe-corpus')

def build():
    if os.path.exists(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    def w(p, data=b'x', mode=None):
        fp = os.path.join(ROOT, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, 'wb') as f: f.write(data)
        if mode is not None: os.chmod(fp, mode)
    w('f0.bin', b''); w('f1.bin', b'x'); w('f100.bin', b'x'*100)
    w('f4k.bin', b'x'*4096); w('f100k.bin', b'x'*100000)
    with open(os.path.join(ROOT,'sparse.bin'),'wb') as f:
        f.truncate(1048576)
    w('a.txt', b'x'*500); w('b.txt', b'x'*1500); w('c.log', b'x'*2500)
    w('d.tar.gz', b'x'*3500); w('noext', b'x'*450)
    w('.hidden', b'x'*10); w('.hdir/i.txt', b'x'*20)
    w('sub/e.txt', b'x'*600); w('sub/F.bin', b'x'*6000)
    w('sub/deep/g.txt', b'x'*700); w('sub/deep/deeper/h.txt', b'x'*800)
    os.makedirs(os.path.join(ROOT,'emptydir'))
    # hardlinks: same inode in two dirs + top
    w('hlA/shared.bin', b'y'*5000)
    os.link(os.path.join(ROOT,'hlA/shared.bin'), os.path.join(ROOT,'hlB/shared.bin')) if os.path.isdir(os.path.join(ROOT,'hlB')) else None
    os.makedirs(os.path.join(ROOT,'hlB'), exist_ok=True)
    try: os.link(os.path.join(ROOT,'hlA/shared.bin'), os.path.join(ROOT,'hlB/shared.bin'))
    except FileExistsError: pass
    os.link(os.path.join(ROOT,'hlA/shared.bin'), os.path.join(ROOT,'shared-top.bin'))
    w('hlA/only-a.bin', b'z'*300); w('hlB/only-b.bin', b'z'*400)
    # symlinks
    os.symlink('f100k.bin', os.path.join(ROOT,'link-file'))
    os.symlink('sub', os.path.join(ROOT,'link-dir'))
    os.symlink('nonexistent', os.path.join(ROOT,'link-broken'))
    os.symlink('/etc/hostname', os.path.join(ROOT,'link-abs'))
    os.mkfifo(os.path.join(ROOT,'fifo1'))
    # cache dir
    w('cache/CACHEDIR.TAG', b'Signature: 8a477f597d28d172789f06886806bc55')
    w('cache/big.bin', b'x'*20000); w('cache/sub/c.txt', b'x'*100)
    # many files for top-N
    for i in range(1, 26):
        w(f'many/m{i:02d}.bin', b'x'*(i*100))
    # deep
    deep = ROOT
    for i in range(12): deep = os.path.join(deep, 'd')
    os.makedirs(deep, exist_ok=True)
    with open(os.path.join(deep,'leaf.bin'),'wb') as f: f.write(b'x'*1234)
    # exec file, name with space
    w('exec.sh', b'#!/bin/sh\n', 0o755)
    w('name with space.bin', b'x'*777)

# (name, args, cwdsub, ordered)
CELLS = [
    ('noargs', [], '.', 0),
    ('dot', ['.'], '.', 0),
    ('sum', ['-s', '.'], '.', 0),
    ('sum-k', ['-s', '-k', '.'], '.', 0),
    ('sum-m', ['-s', '-m', '.'], '.', 0),
    ('sum-b', ['-b', '-s', '.'], '.', 0),
    ('sum-apparent', ['-a', '-s', '.'], '.', 0),
    ('sum-apparent-k', ['-a', '-s', '-k', '.'], '.', 0),
    ('sum-h', ['-h', '-s', '.'], '.', 0),
    ('sum-si', ['--si', '-s', '.'], '.', 0),
    ('total', ['-s', '-c', 'sub', 'many'], '.', 0),
    ('total-nonsum', ['-c', '-k', 'sub'], '.', 0),
    ('file-root', ['-s', 'f100k.bin'], '.', 0),
    ('file-root-b', ['-b', 'f100k.bin'], '.', 0),
    ('multi-roots', ['-s', 'sub', 'hlA', 'hlB'], '.', 0),
    ('overlap-roots', ['-s', '.', 'sub'], '.', 0),
    ('dup-roots', ['-s', 'sub', 'sub'], '.', 0),
    ('missing', ['-s', 'nope-xyz'], '.', 0),
    ('mixed-roots', ['-s', 'sub', 'nope-xyz'], '.', 0),
    ('empty-dir', ['-s', 'emptydir'], '.', 0),
    ('depth0', ['-d', '0', '.'], '.', 0),
    ('depth1', ['-d', '1', '.'], '.', 0),
    ('depth2', ['-d', '2', '.'], '.', 0),
    ('depth1-k', ['-d', '1', '-k', '.'], '.', 0),
    ('depth-bad', ['-d', 'abc', '.'], '.', 0),
    ('depth-neg', ['-d', '-1', '.'], '.', 0),
    ('top3', ['--top', '3', '.'], '.', 1),
    ('top0', ['--top', '0', '.'], '.', 1),
    ('top1', ['--top', '1', 'many'], '.', 1),
    ('top-bad', ['--top', 'abc', '.'], '.', 0),
    ('flat', ['--flat', '.'], '.', 1),
    ('flat-top5', ['--flat', '--top', '5', '.'], '.', 1),
    ('tree', ['--tree', '.'], '.', 1),
    ('tree-d1', ['--tree', '-d', '1', '.'], '.', 1),
    ('paths-only', ['--paths-only', '.'], '.', 1),
    ('paths-top3', ['--paths-only', '--top', '3', '.'], '.', 1),
    ('print0', ['-0', '.'], '.', 1),
    ('json', ['--json', '.'], '.', 0),
    ('json-byext', ['--json', '--by-ext', '.'], '.', 0),
    ('byext', ['--by-ext', '.'], '.', 0),
    ('json-d1', ['--json', '-d', '1', '.'], '.', 0),
    ('json-file', ['--json', 'f100k.bin'], '.', 0),
    ('minbytes-1k', ['--min-bytes', '1K', '.'], '.', 1),
    ('minbytes-10k', ['--min-bytes', '10K', '.'], '.', 1),
    ('minbytes-1m', ['--min-bytes', '1M', '.'], '.', 1),
    ('minbytes-bad', ['--min-bytes', 'abc', '.'], '.', 0),
    ('threshold-5k', ['-t', '5K', '-s', '.'], '.', 0),
    ('threshold-neg', ['-t', '-5K', '.'], '.', 0),
    ('exclude-bin', ['-E', '*.bin', '-s', '.'], '.', 0),
    ('exclude-sub', ['-E', 'sub', '-s', '.'], '.', 0),
    ('exclude-multi', ['-E', '*.bin', '-E', '*.log', '-s', '.'], '.', 0),
    ('exclude-caches', ['--exclude-caches', '-s', '.'], '.', 0),
    ('caches-nocache', ['--exclude-caches', '-s', 'cache'], '.', 0),
    ('onefs', ['-x', '-s', '.'], '.', 0),
    ('kernfs', ['--exclude-kernfs', '-s', '-d', '1', '/proc'], '/', 0),
    ('deref', ['-L', '-s', '.'], '.', 0),
    ('deref-linkdir', ['-L', '-s', 'link-dir'], '.', 0),
    ('linkdir-noderef', ['-s', 'link-dir'], '.', 0),
    ('linkfile', ['-s', 'link-file'], '.', 0),
    ('linkfile-L', ['-L', '-s', 'link-file'], '.', 0),
    ('count-links', ['-l', '-s', '.'], '.', 0),
    ('count-links-hl', ['-l', '-s', 'hlA', 'hlB'], '.', 0),
    ('hl-default', ['-s', 'hlA', 'hlB'], '.', 0),
    ('hl-d1', ['-d', '1', '-k', '.'], '.', 0),
    ('sparse-a', ['-a', '-s', '-k', 'sparse.bin'], '.', 0),
    ('sparse-blocks', ['-s', '-k', 'sparse.bin'], '.', 0),
    ('sort-name', ['--sort', 'name', '.'], '.', 1),
    ('sort-count', ['--sort', 'count', '.'], '.', 1),
    ('sort-size', ['--sort', 'size', '.'], '.', 1),
    ('sort-bad', ['--sort', 'bogus', '.'], '.', 0),
    ('threads1', ['-j', '1', '-s', '.'], '.', 0),
    ('threads0', ['-j', '0', '-s', '.'], '.', 0),
    ('threads-bad', ['-j', 'abc', '.'], '.', 0),
    ('export-stdout', ['-o', '-', '.'], '.', 0),
    ('export-d1', ['-o', '-', '-d', '1', '.'], '.', 0),
    ('readonly', ['-r', '-s', '.'], '.', 0),
    ('notui', ['--no-tui', '.'], '.', 0),
    ('bad-opt', ['--bogus-opt', '.'], '.', 0),
    ('dashdash', ['-s', '--', '-hidden'], '.', 0),
    ('version', ['-V'], '.', 0),
    ('version-long', ['--version'], '.', 0),
    ('help', ['--help'], '.', 0),
    ('si-h', ['--si', '-h', '-s', '.'], '.', 0),
    ('apparent-b', ['-b', '-s', 'sparse.bin'], '.', 0),
    ('deep-sum', ['-s', 'd'], '.', 0),
    ('deep-d3', ['-d', '3', '-k', 'd'], '.', 0),
    ('many-top10', ['--top', '10', 'many'], '.', 1),
    ('many-paths', ['--paths-only', 'many'], '.', 1),
    ('json-top', ['--json', '--top', '2', '.'], '.', 0),
    ('flat-minbytes', ['--flat', '--min-bytes', '5K', '.'], '.', 1),
    ('tree-top', ['--tree', '--top', '3', '.'], '.', 1),
]

def main():
    if '--rebuild' in sys.argv or not os.path.exists(ROOT):
        build()
    print(f'### {LABEL} bin={BIN}')
    for name, args, cwdsub, ordered in CELLS:
        cwd = ROOT if cwdsub == '.' else cwdsub
        try:
            r = subprocess.run([BIN] + args, cwd=cwd, capture_output=True, timeout=60)
            out = r.stdout
            if b'\x00' in out:
                parts = [p.decode('utf-8','backslashreplace') for p in out.split(b'\x00') if p]
                out_s = 'NUL:' + '|'.join(parts if ordered else sorted(parts))
            else:
                lines = [l.decode('utf-8','backslashreplace') for l in out.split(b'\n') if l]
                if ordered:
                    out_s = 'ORDER:' + '|'.join(lines)
                else:
                    out_s = '\n'.join(sorted(lines))
            err = r.stderr.decode('utf-8','backslashreplace').strip().replace('\n',' / ')[:300]
            print(f'== {name} rc={r.returncode}')
            print(out_s if out_s else '(no stdout)')
            if err: print(f'--stderr: {err}')
        except subprocess.TimeoutExpired:
            print(f'== {name} TIMEOUT')

if __name__ == '__main__':
    main()

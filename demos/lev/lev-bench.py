#!/usr/bin/env python3
"""Same-machine same-corpus Levenshtein bench: slev (LLVM), slev-asm,
C baseline. Scalar (DP) and bit-vector reported separately.
Corpora (batch A<TAB>B lines):
  short   20000 pairs, len 4..32, alphabet abcd
  medium  5000 pairs, len 64..256, alphabet abcd
  long    200 pairs, len 1000..4000, alphabet abcd
  unicode 5000 pairs, mixed CJK/emoji/latin, len 4..40 symbols
Each binary x algo (dp, bit, auto) x corpus: verify output checksum
matches across binaries, time 5 reps, report min wall seconds.
"""
import hashlib, os, random, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
def _bin(name):
    flat = os.path.join(ROOT, name)
    return flat if os.path.isfile(flat) else os.path.join(ROOT, 'slev', name)
_clev = os.path.join(ROOT, 'lev-c')
if not os.path.exists(_clev):
    subprocess.run(['cc', '-O2', '-o', _clev, os.path.join(ROOT, 'lev.c')], check=True)
BINS = {
    'slev-llvm': _bin('slev'),
    'slev-asm': _bin('slev-asm'),
    'c-lev': _clev,
}

def gen_corpus(name):
    rng = random.Random(hash(name) & 0xffffffff)
    lines = []
    if name == 'short':
        for _ in range(20000):
            la, lb = rng.randrange(4, 33), rng.randrange(4, 33)
            a = ''.join(rng.choice('abcd') for _ in range(la))
            b = ''.join(rng.choice('abcd') for _ in range(lb))
            lines.append(f'{a}\t{b}')
    elif name == 'medium':
        for _ in range(5000):
            la, lb = rng.randrange(64, 257), rng.randrange(64, 257)
            a = ''.join(rng.choice('abcd') for _ in range(la))
            b = ''.join(rng.choice('abcd') for _ in range(lb))
            lines.append(f'{a}\t{b}')
    elif name == 'long':
        for _ in range(200):
            la, lb = rng.randrange(1000, 4001), rng.randrange(1000, 4001)
            a = ''.join(rng.choice('abcd') for _ in range(la))
            b = ''.join(rng.choice('abcd') for _ in range(lb))
            lines.append(f'{a}\t{b}')
    elif name == 'unicode':
        pool = '中文测试学习语言abcé😀🚀'
        for _ in range(5000):
            la, lb = rng.randrange(4, 41), rng.randrange(4, 41)
            a = ''.join(rng.choice(pool) for _ in range(la))
            b = ''.join(rng.choice(pool) for _ in range(lb))
            lines.append(f'{a}\t{b}')
    return ('\n'.join(lines) + '\n').encode()

def run(binpath, algo, data):
    args = [binpath, '--batch']
    if algo != 'auto':
        args += ['--algo', algo]
    t0 = time.perf_counter()
    r = subprocess.run(args, input=data, capture_output=True)
    dt = time.perf_counter() - t0
    return dt, hashlib.md5(r.stdout).hexdigest(), r.returncode

results = []
for corpus in ('short', 'medium', 'long', 'unicode'):
    data = gen_corpus(corpus)
    for algo in ('dp', 'bit', 'auto'):
        hashes = {}
        times = {}
        for bname, bpath in BINS.items():
            ts = []
            h = None
            reps = 2 if corpus == 'long' else 5
            for _ in range(reps):
                dt, hh, rc = run(bpath, algo, data)
                ts.append(dt)
                h = hh
                assert rc == 0, (bname, algo, corpus, rc)
            times[bname] = min(ts)
            hashes[bname] = h
        ok = len(set(hashes.values())) == 1
        print(f'{corpus:8s} algo={algo:4s} outputs_match={ok} ' +
              ' '.join(f'{k}={v:.3f}s' for k, v in times.items()) +
              f" llvm/c={times['slev-llvm']/times['c-lev']:.2f}x asm/c={times['slev-asm']/times['c-lev']:.2f}x", flush=True)
        results.append((corpus, algo, ok, times))
print('BENCHDONE')

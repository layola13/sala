#!/usr/bin/env python3
"""Differential verify for slev vs Python reference implementations.

Ground truth: classic DP Levenshtein over Unicode code points
(default) or bytes (--bytes). Invalid UTF-8 bytes count as single
symbols (mirrors the documented slev decoding). --max N prints '>'
when distance > N.
"""
import os, random, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
def _bin(name):
    flat = os.path.join(ROOT, name)
    return flat if os.path.isfile(flat) else os.path.join(ROOT, 'slev', name)
SLEV = _bin('slev')
SLEV_ASM = _bin('slev-asm')

def decode(bs, bytes_mode):
    if bytes_mode:
        return list(bs)
    out = []
    i = 0
    n = len(bs)
    while i < n:
        b0 = bs[i]
        if b0 < 128:
            out.append(b0); i += 1
        elif 194 <= b0 <= 223 and i + 1 < n and 128 <= bs[i+1] <= 191:
            out.append((b0 - 192) * 64 + (bs[i+1] - 128)); i += 2
        elif 224 <= b0 <= 239 and i + 2 < n and 128 <= bs[i+1] <= 191 and 128 <= bs[i+2] <= 191:
            out.append((b0 - 224) * 4096 + (bs[i+1] - 128) * 64 + (bs[i+2] - 128)); i += 3
        elif 240 <= b0 <= 244 and i + 3 < n and all(128 <= bs[i+k] <= 191 for k in (1, 2, 3)):
            out.append((b0 - 240) * 262144 + (bs[i+1] - 128) * 4096 + (bs[i+2] - 128) * 64 + (bs[i+3] - 128)); i += 4
        else:
            out.append(b0); i += 1
    return out

def lev(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + (0 if ca == cb else 1)))
        prev = cur
    return prev[-1]

def expected(a: bytes, b: bytes, bytes_mode=False, maxv=None):
    d = lev(decode(a, bytes_mode), decode(b, bytes_mode))
    if maxv is not None and d > maxv:
        return '>'
    return str(d)

def run(binpath, args, inp=None):
    r = subprocess.run([binpath] + args, input=inp, capture_output=True)
    return r.returncode, r.stdout.decode('utf-8', 'backslashreplace').strip(), r.stderr.decode('utf-8', 'backslashreplace').strip()

fails = []
total = 0

def check(binpath, label, args, exp, inp=None):
    global total
    total += 1
    rc, out, err = run(binpath, args, inp)
    if out != exp or rc != 0:
        fails.append((label, args, exp, out, rc, err[:120]))
        print('FAIL', label, args[:4], 'exp', exp, 'got', out, 'rc', rc, err[:80])

def both(label, args, exp, inp=None):
    check(SLEV, label + '/llvm', args, exp, inp)
    check(SLEV_ASM, label + '/asm', args, exp, inp)

# basic pairs (argv form)
pairs = [
    (b'', b''), (b'', b'a'), (b'a', b''), (b'a', b'a'), (b'a', b'b'),
    (b'kitten', b'sitting'), (b'flaw', b'lawn'), (b'abc', b'abc'),
    (b'abc', b'abd'), (b'abc', b'ab'), (b'abc', b'xyz'),
    (b'aaaaaaaaaa', b'aaaaaaaaab'), (b'xyz', b'xyzxyz'),
    ('héllo'.encode(), 'hello'.encode()),
    ('中文测试'.encode(), '中文测式'.encode()),
    ('😀😀a'.encode(), '😀a'.encode()),
    ('café'.encode(), 'cafe'.encode()),
]
for a, b in pairs:
    both('argv', [a.decode('utf-8', 'surrogateescape'), b.decode('utf-8', 'surrogateescape')], expected(a, b))
    both('argv-bytes', ['--bytes', a.decode('utf-8', 'surrogateescape'), b.decode('utf-8', 'surrogateescape')], expected(a, b, True))
    for algo in ('dp', 'bit', 'auto'):
        both(f'algo-{algo}', ['--algo', algo, a.decode('utf-8', 'surrogateescape'), b.decode('utf-8', 'surrogateescape')], expected(a, b))
    for mx in (0, 1, 2, 3, 5):
        both(f'max{mx}', ['--max', str(mx), a.decode('utf-8', 'surrogateescape'), b.decode('utf-8', 'surrogateescape')], expected(a, b, False, mx))

# random strings over small alphabet (bit-path heavy: len<=64)
rng = random.Random(20261213)
alpha = 'abcd'
for t in range(120):
    la = rng.randrange(0, 40); lb = rng.randrange(0, 40)
    a = ''.join(rng.choice(alpha) for _ in range(la)).encode()
    b = ''.join(rng.choice(alpha) for _ in range(lb)).encode()
    # mutate b from a half the time
    if t % 2 == 0 and la > 0:
        bb = bytearray(a)
        for _ in range(rng.randrange(0, 5)):
            if bb:
                bb[rng.randrange(len(bb))] = rng.choice(alpha.encode())
        b = bytes(bb)
    both(f'rand{t}', [a.decode(), b.decode()], expected(a, b))
    both(f'rand{t}-bit', ['--algo', 'bit', a.decode(), b.decode()], expected(a, b))

# long strings (dp path, >64)
for t in range(10):
    la = rng.randrange(65, 300); lb = rng.randrange(65, 300)
    a = ''.join(rng.choice(alpha) for _ in range(la)).encode()
    b = ''.join(rng.choice(alpha) for _ in range(lb)).encode()
    both(f'long{t}', [a.decode(), b.decode()], expected(a, b))
    both(f'long{t}-bitfb', ['--algo', 'bit', a.decode(), b.decode()], expected(a, b))

# batch mode
lines = []
exps = []
for a, b in pairs:
    lines.append(a + b'\t' + b)
    exps.append(expected(a, b))
inp = b'\n'.join(lines) + b'\n'
both('batch', ['--batch'], '\n'.join(exps), inp)
exps_m = [expected(a, b, False, 2) for a, b in pairs]
both('batch-max2', ['--batch', '--max', '2'], '\n'.join(exps_m), inp)

# file mode
fa = os.path.join(ROOT, 'fa.bin'); fb = os.path.join(ROOT, 'fb.bin')
open(fa, 'wb').write('kitten\n'.encode())
open(fb, 'wb').write('sitting\n'.encode())
both('file', ['-f', fa, fb], expected(b'kitten\n', b'sitting\n'))
open(fa, 'wb').write(bytes(range(256)))
open(fb, 'wb').write(bytes(range(255, -1, -1)))
both('file-bytes', ['--bytes', '-f', fa, fb], expected(bytes(range(256)), bytes(range(255, -1, -1)), True))

# error cases
for label, args, exprc in [
    ('noargs', [], 2),
    ('onearg', ['only'], 2),
    ('badopt', ['--nope', 'a', 'b'], 2),
    ('badmax', ['--max', 'x', 'a', 'b'], 2),
    ('badalgo', ['--algo', 'zz', 'a', 'b'], 2),
    ('missingfile', ['-f', '/nonexistent-xyz', fb], 2),
]:
    total += 1
    rc, out, err = run(SLEV, args)
    if rc != exprc:
        fails.append((label, args, exprc, rc, out, err[:120]))
        print('FAIL', label, 'exp rc', exprc, 'got', rc, err[:80])

print(f'LEVVERIFY total={total} fails={len(fails)}')

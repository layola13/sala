#!/usr/bin/env python3
"""Benchmark sajq-asm / sajq-llvm against bjq and jq on NDJSON cells.

Generates a deterministic 150k-record NDJSON access log (bjq spec scale:
22.7 MB / 150k records) plus a 50k-element array document, verifies output
equality per cell first, then times each binary with repeated runs and
reports medians. Load on the box is recorded with the results.
"""
import hashlib
import json
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / 'corpus'
REPEATS = 5

CELLS = [
    ('headline-select-construct', ['-c'], 'select(.status >= 400) | {id: .user.id, path, ms}', 'access.ndjson'),
    ('extract-field', ['-c'], '.user.id', 'access.ndjson'),
    ('select-count-path', ['-c'], 'select(.status >= 400) | .path', 'access.ndjson'),
    ('identity-compact', ['-c'], '.', 'access.ndjson'),
    ('collect-names', ['-c'], '[.[] | .name]', 'users.json'),
    ('array-length', ['-c'], 'length', 'users.json'),
]

def _find_bjq():
    import os
    env = os.environ.get('BJQ_BIN')
    if env:
        return env
    for cand in (ROOT / 'bin' / 'bjq', ROOT.parent / 'bin' / 'bjq',
                 Path('/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq')):
        if cand.exists():
            return cand
    return 'bjq'


BJQ = _find_bjq()

BINARIES = [
    ('sajq-asm', ROOT / 'sajq-asm'),
    ('sajq-llvm', ROOT / 'sajq'),
    ('bjq', BJQ),
    ('jq', 'jq'),
]


def gen_corpus():
    CORPUS.mkdir(exist_ok=True)
    access = CORPUS / 'access.ndjson'
    users = CORPUS / 'users.json'
    if access.exists() and users.exists():
        return
    rng = random.Random(50517)
    paths = ['/api/users', '/api/orders', '/static/app.js', '/health', '/api/search', '/login', '/api/items/42', '/metrics']
    with access.open('w') as f:
        for i in range(150000):
            rec = {
                'status': rng.choice([200, 200, 200, 301, 404, 500, 403, 201]),
                'user': {'id': rng.randrange(1, 50000), 'name': f'user{rng.randrange(10000)}'},
                'path': rng.choice(paths),
                'ms': rng.randrange(1, 900),
                'bytes': rng.randrange(100, 50000),
            }
            f.write(json.dumps(rec, separators=(',', ':')) + '\n')
    arr = [{'name': f'user{i}', 'age': rng.randrange(18, 80), 'tags': ['t' + str(rng.randrange(20))]} for i in range(50000)]
    users.write_text(json.dumps(arr, separators=(',', ':')) + '\n')


def run_timed(cmd, flags, filt, data):
    start = time.perf_counter()
    p = subprocess.run([str(cmd)] + flags + [filt], input=data, capture_output=True)
    return time.perf_counter() - start, p.returncode, p.stdout


def main():
    gen_corpus()
    load = Path('/proc/loadavg').read_text().split()[:3]
    print(f'loadavg at bench start: {" ".join(load)}')
    for name, flags, filt, fname in CELLS:
        data = (CORPUS / fname).read_bytes()
        print(f'\n== {name}: {filt} on {fname} ({len(data)} bytes)')
        results = {}
        hashes = {}
        for label, cmd in BINARIES:
            times = []
            out = b''
            rc = -1
            for _ in range(REPEATS):
                t, rc, out = run_timed(cmd, flags, filt, data)
                times.append(t)
            results[label] = statistics.median(times)
            hashes[label] = hashlib.sha256(out).hexdigest()[:12]
            print(f'  {label:10s} median {results[label]*1000:9.1f} ms  rc={rc} sha={hashes[label]} out={len(out)}B')
        agree = len(set(hashes.values())) == 1
        print(f'  outputs agree: {agree}')
        base = results['bjq']
        for label in ('sajq-asm', 'sajq-llvm', 'jq'):
            print(f'  {label}/bjq time ratio: {results[label]/base:.3f}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

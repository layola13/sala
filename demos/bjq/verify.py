#!/usr/bin/env python3
"""Differential verification for sajq against bjq and jq ground truths.

Each cell: (name, flags, filter, input_bytes, kind)
kind: 'eq'    -> stdout must byte-match bjq (and jq where they agree)
      'err'   -> sajq must fail (nonzero exit), matching ground-truth failure
      'probe' -> report-only cell (known-gap candidate), never fails the run
Exit-code classes are compared loosely: 0 vs nonzero, plus exact code
reported for the record.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAJQ = ROOT / 'sajq-asm'
SAJQ_LLVM = ROOT / 'sajq'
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
JQ = 'jq'

USERS = b'[{"name":"ann","age":31,"tags":["x","y"]},{"name":"bob","age":25,"tags":[]},{"name":"cy","age":40,"tags":["z"]}]\n'
ACCESS = (
    b'{"status":200,"user":{"id":1},"path":"/a","ms":12}\n'
    b'{"status":404,"user":{"id":2},"path":"/b","ms":3}\n'
    b'{"status":500,"user":{"id":3},"path":"/c","ms":99}\n'
    b'{"status":301,"user":{"id":4},"path":"/d","ms":7}\n'
)
NESTED = b'{"a":{"b":{"c":[10,20,30]}},"s":"hi\\n\\u00e9","n":null,"t":true,"f":false,"num":-12.5e2}\n'

CELLS = [
    # Headline cell from the bjq spec page verify example.
    ('headline-bjq-verify', ['-c'], 'select(.status >= 400) | {id: .user.id, path, ms}', ACCESS, 'eq'),
    ('identity-pretty', [], '.', NESTED, 'eq'),
    ('identity-compact', ['-c'], '.', NESTED, 'eq'),
    ('field-chain', ['-c'], '.a.b.c', NESTED, 'eq'),
    ('field-missing', ['-c'], '.nope.deeper', NESTED, 'eq'),
    ('index', ['-c'], '.a.b.c[1]', NESTED, 'eq'),
    ('index-neg', ['-c'], '.a.b.c[-1]', NESTED, 'eq'),
    ('index-oob', ['-c'], '.a.b.c[9]', NESTED, 'eq'),
    ('iterate', ['-c'], '.[]', b'[1,"two",true,null]\n', 'eq'),
    ('iterate-field', ['-c'], '.[].name', USERS, 'eq'),
    ('collect', ['-c'], '[.[] | .name]', USERS, 'eq'),
    ('collect-empty', ['-c'], '[]', USERS, 'eq'),
    ('pipe-length', ['-c'], '.a.b.c | length', NESTED, 'eq'),
    ('length-string', ['-c'], '.s | length', NESTED, 'eq'),
    ('length-null', ['-c'], '.n | length', NESTED, 'eq'),
    ('length-num', ['-c'], '.num | length', NESTED, 'eq'),
    ('select-truthy', ['-c'], '.[] | select(.age > 28) | .name', USERS, 'eq'),
    ('select-eq-str', ['-c'], '.[] | select(.name == "bob")', USERS, 'eq'),
    ('select-ne-null', ['-c'], '.[] | select(.tags != null) | .name', USERS, 'eq'),
    ('select-le', ['-c'], '.[] | select(.age <= 25) | .name', USERS, 'eq'),
    ('objcons', ['-c'], '{name, years: .age}', b'{"name":"ann","age":31,"x":1}\n', 'eq'),
    ('objcons-multi', ['-c'], '{v: (.a, .b)}', b'{"a":1,"b":2}\n', 'eq'),
    ('objcons-dupkey', ['-c'], '{a: 1, a: 2}', b'{}\n', 'eq'),
    ('comma', ['-c'], '.a, .b', b'{"a":1,"b":2}\n', 'eq'),
    ('raw-string', ['-r'], '.s', NESTED, 'eq'),
    ('raw-nonstring', ['-r'], '.a.b.c[0]', NESTED, 'eq'),
    ('literal-num', ['-c'], '42', b'{}\n', 'eq'),
    ('literal-str', ['-c'], '"hi"', b'{}\n', 'eq'),
    ('literal-bool', ['-c'], 'true', b'{}\n', 'eq'),
    ('bracket-field', ['-c'], '.["a"]["b"]', NESTED, 'eq'),
    ('iterate-object', ['-c'], '.[]', b'{"x":1,"y":2}\n', 'eq'),
    ('dup-keys-input', ['-c'], '.', b'{"a":1,"b":2,"a":3}\n', 'eq'),
    ('pretty-obj', [], '.', b'{"a":[1,{"b":2}],"c":{}}\n', 'eq'),
    ('empty-obj', ['-c'], '.', b'{}\n', 'eq'),
    ('empty-arr', ['-c'], '.', b'[]\n', 'eq'),
    ('escapes', ['-c'], '.', b'{"s":"a\\"b\\\\c\\u0001d\\ud83d\\ude00"}\n', 'eq'),
    ('multi-value-stream', ['-c'], '.x', b'{"x":1} {"x":2}\n{"x":3}\n', 'eq'),
    ('select-lt-num', ['-c'], '.[] | select(. < 3)', b'[1,5,2,8]\n', 'eq'),
    ('nested-construct', ['-c'], '{items: [.[] | {n: .name}], total: length}', USERS, 'eq'),
    # Counterexamples: silent acceptance / mistranslation / false rejection.
    ('err-field-on-array', ['-c'], '.a', b'[1,2]\n', 'err'),
    ('err-iterate-null', ['-c'], '.n[]', NESTED, 'err'),
    ('err-iterate-number', ['-c'], '.[]', b'5\n', 'err'),
    ('err-bad-json', ['-c'], '.', b'{"a":}\n', 'err'),
    ('err-leading-zero', ['-c'], '.', b'0123\n', 'err'),
    ('err-trailing-comma-json', ['-c'], '.', b'[1,2,]\n', 'err'),
    ('err-control-in-string', ['-c'], '.', b'{"s":"a\x01b"}\n', 'err'),
    ('err-bad-escape', ['-c'], '.', b'{"s":"a\\qb"}\n', 'err'),
    ('err-lone-surrogate', ['-c'], '.', b'{"s":"\\ud83d x"}\n', 'probe'),
    ('err-filter-trailing', ['-c'], '.a b', b'{"a":1}\n', 'err'),
    ('err-filter-empty', ['-c'], '', b'{"a":1}\n', 'err'),
    ('gap-assign-op', ['-c'], 'select(.a = 1)', b'{"a":1}\n', 'probe'),
    ('err-filter-unclosed', ['-c'], '{a: .x', b'{"x":1}\n', 'err'),
    ('err-length-bool', ['-c'], 'length', b'true\n', 'err'),
    ('deep-nest-ok', ['-c'], '.', b'[' * 100 + b'1' + b']' * 100 + b'\n', 'eq'),
    ('deep-nest-over', ['-c'], '.', b'[' * 600 + b'1' + b']' * 600 + b'\n', 'probe'),
    ('num-forms', ['-c'], '.', b'[0,-0,1e2,0.5,123456789012345678]\n', 'eq'),
    ('num-trailing-zero', ['-c'], '.', b'[1.50,2.500,100,0.0,-0.0]\n', 'probe'),
    ('num-exponents', ['-c'], '.', b'[1e16,1E+21,0.000001,0.0000001,5e-7,123.456e3]\n', 'probe'),
    ('num-length-forms', ['-c'], 'length', b'-0.1\n', 'probe'),
    ('num-length-big', ['-c'], 'length', b'1e21\n', 'probe'),
    ('num-length-16', ['-c'], 'length', b'-1e16\n', 'probe'),
    ('nested-objcons', ['-c'], '{a: [{n: 1}]}', b'{}\n', 'eq'),
    ('nested-objcons2', ['-c'], '{a: {b: {c: .x}}}', b'{"x":9}\n', 'eq'),
    ('num-length-17', ['-c'], 'length', b'1e17\n', 'probe'),
    ('num-length-5e16', ['-c'], 'length', b'5e16\n', 'probe'),
    ('num-length-small', ['-c'], 'length', b'0.00001\n', 'probe'),
    ('num-length-mid', ['-c'], 'length', b'1234567890e10\n', 'probe'),
    ('num-length-15e16', ['-c'], 'length', b'1.5e16\n', 'probe'),
    ('unicode-length', ['-c'], 'length', '"caf\\u00e9\\ud83d\\ude00"\n'.encode(), 'eq'),
    ('select-cross-type', ['-c'], '.[] | select(.v > 3) | .id', b'[{"id":1,"v":"x"},{"id":2,"v":9},{"id":3,"v":null}]\n', 'eq'),
    ('obj-eq-select', ['-c'], 'select(.a == 1)', b'{"a":1}\n{"a":2}\n', 'eq'),
]


def run(cmd, flags, filt, data):
    p = subprocess.run([str(cmd)] + flags + [filt], input=data,
                       capture_output=True, timeout=30)
    return p.returncode, p.stdout, p.stderr


def main():
    use_llvm = '--llvm' in sys.argv
    sajq = SAJQ_LLVM if use_llvm else SAJQ
    label = 'sajq-llvm' if use_llvm else 'sajq-asm'
    fails = 0
    probes = 0
    for name, flags, filt, data, kind in CELLS:
        rc_s, out_s, _ = run(sajq, flags, filt, data)
        rc_b, out_b, _ = run(BJQ, flags, filt, data)
        rc_j, out_j, _ = run(JQ, flags, filt, data)
        agree_bj = (out_b == out_j) and ((rc_b == 0) == (rc_j == 0))
        if kind == 'probe':
            probes += 1
            match = 'MATCH' if out_s == out_b and (rc_s == 0) == (rc_b == 0) else 'DIFF'
            print(f'PROBE {name}: sajq_rc={rc_s} bjq_rc={rc_b} jq_rc={rc_j} out_vs_bjq={match} bjq_jq_agree={agree_bj}')
            if match == 'DIFF':
                print(f'  sajq={out_s!r}\n  bjq ={out_b!r}\n  jq  ={out_j!r}')
            continue
        ok = True
        if kind == 'eq':
            if out_s != out_b or (rc_s == 0) != (rc_b == 0):
                ok = False
            if agree_bj and out_s != out_j:
                ok = False
        if kind == 'err':
            if rc_s == 0 or rc_b == 0:
                ok = False
        status = 'PASS' if ok else 'FAIL'
        if not ok:
            fails += 1
        print(f'{status} {name}: sajq_rc={rc_s} bjq_rc={rc_b} jq_rc={rc_j} bjq_jq_agree={agree_bj}')
        if not ok:
            print(f'  sajq={out_s!r}\n  bjq ={out_b!r}\n  jq  ={out_j!r}')
    print(f'{label}: {len(CELLS)} cells, {fails} FAIL, {probes} probe cells')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())

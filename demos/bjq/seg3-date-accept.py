#!/usr/bin/env python3
"""sajq seg3 date segment acceptance: SA implementation vs live bjq GT.

Cells: seg3-date-gtpin.py CELLS (87) + seg3-date-counter.py A/B/C (54)
= the 141-cell acceptance set named by muse 54353, plus seg3-date-proto.py
EXTRA (22) and NEW counterexamples added at implementation time (NaN/inf
todate, arity, def shadowing, NUL embedding, double application).
Expected outputs come from bjq at run time; nothing is copied from sajq.
Compares rc/stdout/stderr (program-name normalized) on bjq vs sajq LLVM
vs sajq asm; all three must agree.
Env: BJQ_BIN, SAJQ_BIN, SAJQ_ASM_BIN.
"""
import os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", "./sajq")
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", "./sajq-asm")
HERE = os.path.dirname(os.path.abspath(__file__))


def read_lists(fname, names):
    src = open(os.path.join(HERE, fname)).read()
    out = {}
    for name in names:
        start = src.index(name + " = [")
        depth = 0
        i = src.index("[", start)
        j = i
        while True:
            if src[j] == "[":
                depth += 1
            elif src[j] == "]":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out[name] = eval(src[i:j + 1])
    return out


GTPIN = read_lists("seg3-date-gtpin.py", ["CELLS"])["CELLS"]
COUNTER = read_lists("seg3-date-counter.py", ["A", "B", "C"])
EXTRA = read_lists("seg3-date-proto.py", ["EXTRA"])["EXTRA"]

NEW = [
    # NaN / infinity reach todate only through computed numbers
    ("(0*1e999)|todate", "null"), ("1e999|todate", "null"),
    ("-1e999|todate", "null"), ("(1e308*10)|todate", "null"),
    ("todate", "253402300799.999"), ("todate", "-62135596800.1"),
    # arity: bare builtins take no arguments
    ("fromdate(1)", '"2023-01-01T00:00:00Z"'), ("todate(1)", "0"),
    ("[fromdate(1)]", '"2023-01-01T00:00:00Z"'),
    ("fromdateiso8601(1,2)", '"2023-01-01T00:00:00Z"'),
    ("todateiso8601()", "0"),
    # def shadowing and def composition
    ("def fromdate: 42; fromdate", '"x"'), ("def todate: 42; todate", "0"),
    ("def f: fromdate; f", '"2023-01-01T00:00:00Z"'),
    ("def f: todate; f", "0"),
    # raw embedding: NUL and quote inside the format-error message
    ("fromdate", '"a\\u0000b"'), ("try fromdate catch .", '"a\\u0000b"'),
    ("fromdate", '"2023-01-01T00:00:00Z\\u0000"'),
    ("try fromdate catch .", '"a\\"b"'),
    # double application and arithmetic composition
    ("todate|todate", "0"),
    ("fromdate|fromdate", '"1970-01-01T00:00:00Z"'),
    ("fromdate+1", '"1970-01-01T00:00:00Z"'),
    ("map(todate)", "[0,-1]"),
    ("[.[]|fromdate]", '["1970-01-01T00:00:00Z"]'),
    ("fromdate|todate|fromdate", '"0000-06-15T12:00:00Z"'),
]

CELLS = []
for group_name, group in [("gtpin", GTPIN), ("counterA", COUNTER["A"]),
                          ("counterB", COUNTER["B"]), ("counterC", COUNTER["C"]),
                          ("extra", EXTRA), ("new", NEW)]:
    for cell in group:
        CELLS.append((group_name,) + tuple(cell))


def run(binpath, filt, inp):
    p = subprocess.run([binpath, filt], input=inp.encode(),
                       capture_output=True, timeout=10)
    err = p.stderr.decode(errors="replace").strip()
    for name in ("bjq", "sajq", "sajq-asm", "jq"):
        err = err.replace(name + ": ", "PROG: ")
    return p.returncode, p.stdout.decode(errors="replace").strip(), err


def main():
    diffs = 0
    for i, (group, filt, inp) in enumerate(CELLS):
        b = run(BJQ, filt, inp)
        s = run(SAJQ, filt, inp)
        a = run(SAJQ_ASM, filt, inp)
        tag = "MATCH" if (b == s == a) else "DIFF"
        if tag == "DIFF":
            diffs += 1
            print(f"{i:03d} {tag} [{group}] filt={filt!r} in={inp}")
            print(f"   bjq  rc={b[0]} out={b[1]!r} err={b[2]!r}")
            print(f"   sajq rc={s[0]} out={s[1]!r} err={s[2]!r}")
            print(f"   asm  rc={a[0]} out={a[1]!r} err={a[2]!r}")
    print(f"cells={len(CELLS)} diff={diffs} match={len(CELLS)-diffs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

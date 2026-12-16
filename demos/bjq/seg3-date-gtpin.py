#!/usr/bin/env python3
"""sajq seg3 date family: pin remaining GT wording/edges vs bjq 0.1.1.

Cells cover type errors for all JSON types, field rollover/overflow,
leap rules, range ends, fractional/negative seconds, and composition.
Expected output is whatever bjq prints live; nothing is copied from sajq.
Env: BJQ_BIN, SAJQ_BIN, SAJQ_ASM_BIN.
"""
import os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", "./sajq")
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", "./sajq-asm")

CELLS = [
    # type errors: fromdate family, every JSON type
    ("fromdate", "true"), ("fromdate", "false"), ("fromdate", "[]"),
    ("fromdate", "[1]"), ("fromdate", "{}"), ("fromdate", '{"a":1}'),
    ("fromdate", "0"), ("fromdate", "null"), ("fromdate", '""'),
    ("fromdateiso8601", "true"), ("fromdateiso8601", "[]"),
    ("fromdateiso8601", "{}"),
    # type errors: todate family, every JSON type
    ("todate", "true"), ("todate", "false"), ("todate", "[]"),
    ("todate", "[0]"), ("todate", "{}"), ("todate", "null"),
    ("todate", '"0"'), ("todateiso8601", "true"),
    ("todateiso8601", "[]"), ("todateiso8601", "{}"),
    ("todateiso8601", "null"),
    # field validity / rollover
    ("fromdate", '"2024-02-29T00:00:00Z"'),   # leap year, valid
    ("fromdate", '"1900-02-29T00:00:00Z"'),   # century non-leap
    ("fromdate", '"2000-02-29T00:00:00Z"'),   # 400-year leap
    ("fromdate", '"2023-04-31T00:00:00Z"'),   # Apr 31 roll?
    ("fromdate", '"2023-01-32T00:00:00Z"'),
    ("fromdate", '"2023-00-01T00:00:00Z"'),
    ("fromdate", '"2023-01-00T00:00:00Z"'),
    ("fromdate", '"2023-01-01T24:00:00Z"'),
    ("fromdate", '"2023-01-01T23:60:00Z"'),
    ("fromdate", '"2023-01-01T23:59:60Z"'),   # leap second
    ("fromdate", '"2023-01-01T23:59:61Z"'),
    ("fromdate", '"0000-01-01T00:00:00Z"'),
    ("fromdate", '"0001-01-01T00:00:00Z"'),
    ("fromdate", '"9999-12-31T23:59:59Z"'),
    ("fromdate", '"10000-01-01T00:00:00Z"'),
    ("fromdate", '"2023-1-01T00:00:00Z"'),    # non-padded month
    ("fromdate", '"2023-01-01t00:00:00z"'),   # lowercase t/z
    ("fromdate", '"2023-01-01 00:00:00Z"'),   # space separator
    ("fromdate", '"2023-01-01T00:00:00.000Z"'),
    ("fromdate", '"2023-01-01T00:00:00+00:00"'),
    ("fromdate", '" 2023-01-01T00:00:00Z"'),  # leading space
    ("fromdate", '"2023-01-01T00:00:00Z "'),  # trailing space
    # todate range / fractional / negative
    ("todate", "0"), ("todate", "-1"), ("todate", "-0.5"),
    ("todate", "0.999"), ("todate", "-62135596800"),
    ("todate", "-62135596801"), ("todate", "253402300799"),
    ("todate", "253402300800"), ("todate", "253402300799.9"),
    ("todate", "1e20"), ("todate", "-1e20"), ("todate", "1.5e9"),
    ("todate", "1767323045.5"),
    # roundtrip / composition / error propagation
    ("fromdate|todate", '"2024-02-29T12:34:56Z"'),
    ("todate|fromdate", "1709210096"),
    ("map(fromdate)", '["1970-01-01T00:00:00Z","1970-01-02T00:00:00Z"]'),
    ("try fromdate catch .", '"bad"'),
    ("try todate catch .", '"x"'),
    ("[fromdate,todate]", '"1970-01-01T00:00:01Z"'),
    (". as $x | [$x|fromdate, ($x|fromdate)+86400|todate]", '"2023-06-15T00:00:00Z"'),
    ("fromdateiso8601 == fromdate", '"2023-01-01T00:00:00Z"'),
    ("todateiso8601 == todate", "0"),
]

def run(binpath, filt, inp):
    p = subprocess.run([binpath, filt], input=inp.encode(),
                       capture_output=True, timeout=10)
    err = p.stderr.decode(errors="replace").strip()
    # normalize program name prefix variants
    for name in ("bjq", "sajq", "sajq-asm", "jq"):
        err = err.replace(name + ": ", "PROG: ")
    return p.returncode, p.stdout.decode(errors="replace").strip(), err

def main():
    diffs = 0
    for i, (filt, inp) in enumerate(CELLS):
        b = run(BJQ, filt, inp)
        s = run(SAJQ, filt, inp)
        a = run(SAJQ_ASM, filt, inp)
        tag = "MATCH" if (b == s == a) else "DIFF"
        if tag == "DIFF":
            diffs += 1
        print(f"{i:02d} {tag} filt={filt!r} in={inp}")
        print(f"   bjq  rc={b[0]} out={b[1]!r} err={b[2]!r}")
        if tag == "DIFF":
            print(f"   sajq rc={s[0]} out={s[1]!r} err={s[2]!r}")
            print(f"   asm  rc={a[0]} out={a[1]!r} err={a[2]!r}")
    print(f"cells={len(CELLS)} diff={diffs} match={len(CELLS)-diffs}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

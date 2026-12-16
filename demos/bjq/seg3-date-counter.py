#!/usr/bin/env python3
"""sajq seg3 date segment: counterexample probes beyond the 87-cell GT pin.
Three kinds per standing self-check rule:
 A silent acceptance - malformed/out-of-range inputs GT must reject
 B mistranslation    - rollover/bounds edges where a wrong model diverges
 C false rejection   - valid edge inputs GT must accept
Expected output is whatever bjq prints live; nothing copied from sajq.
Env: BJQ_BIN.
"""
import os, subprocess, sys
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
A = [  # silent acceptance candidates
 ("fromdate", '"2023-01-01"'), ("fromdate", '"2023-01-01T00:00:00"'),
 ("fromdate", '"2023-01-01T00:00Z"'), ("fromdate", '"2023-01-01T00:00:00+01:00"'),
 ("fromdate", '"2023-01-01T00:00:00-05:00"'), ("fromdate", '"2023-13-01T00:00:00Z"'),
 ("fromdate", '"2023-01-01T25:00:00Z"'), ("fromdate", '"2023-01-01T00:61:00Z"'),
 ("fromdate", '"2023-01-01T00:00:62Z"'), ("fromdate", '"-0001-01-01T00:00:00Z"'),
 ("fromdate", '"2023-01-01T00:00:00ZZ"'), ("fromdate", '"2023/01/01T00:00:00Z"'),
 ("fromdate", '"20230101T000000Z"'), ("fromdate", '"2023-01-01T00:00:00.5Z"'),
 ("fromdate", '"2023-01-01T00:00:00,5Z"'), ("fromdate", '"2023-02-30T00:00:00Z"'),
 ("todate", "253402300800"), ("todate", "-62135596801"),
 ("todate", "253402300799.5"), ("todate", "-62135596800.5"),
 ("todate", "1e20"), ("todate", "-1e20"),
]
B = [  # mistranslation candidates
 ("fromdate", '"2024-02-31T00:00:00Z"'), ("fromdate", '"2023-02-31T00:00:00Z"'),
 ("fromdate", '"2023-12-31T23:59:60Z"'), ("fromdate", '"9999-12-31T23:59:60Z"'),
 ("fromdate", '"0000-02-29T00:00:00Z"'), ("fromdate", '"0000-12-31T23:59:60Z"'),
 ("fromdate", '"2023-06-31T12:00:00Z"'), ("fromdate", '"2023-11-31T00:00:00Z"'),
 ("todate", "253402300799"), ("todate", "-62135596800"),
 ("todate", "-0.5"), ("todate", "-1.5"), ("todate", "0.9"), ("todate", "-62167219200"),
 ("todate", "253402300799.9"), ("todate", "-62135596800.9"),
 (".|todate|fromdate", "0"), (".|todate|fromdate", "-62135596800"),
 (".|todate|fromdate", "253402300799"), (".|fromdate|todate", '"0000-01-01T00:00:00Z"'),
 (".|fromdate|todate", '"9999-12-31T23:59:60Z"'), (".|fromdate|todate", '"2023-02-31T00:00:00Z"'),
]
C = [  # false rejection candidates
 ("fromdate", '"2023-01-01T23:59:60Z"'), ("fromdate", '"0000-01-01T00:00:00Z"'),
 ("fromdate", '"2000-02-29T00:00:00Z"'), ("fromdate", '"2400-02-29T00:00:00Z"'),
 ("todate", "0"), ("todate", "-1"), ("todateiso8601", "253402300799"),
 ("fromdateiso8601", '"0000-06-15T12:30:45Z"'), ("fromdate", '"9999-01-01T00:00:00Z"'),
 ("todate", "4102444800"),
]
def run(filt, inp):
    p = subprocess.run([BJQ, "-c", filt], input=inp, capture_output=True, text=True, timeout=10)
    return p.returncode, p.stdout.strip(), p.stderr.strip()
total = ok = 0
for kind, cells in (("A-silent-acceptance", A), ("B-mistranslation", B), ("C-false-rejection", C)):
    print(f"## {kind} ({len(cells)} cells)")
    for filt, inp in cells:
        total += 1
        rc, out, err = run(filt, inp)
        shown = out if rc == 0 else ("ERR: " + err.splitlines()[-1] if err else "ERR")
        print(f"{filt} | {inp} | rc={rc} | {shown}")
print(f"TOTAL {total} cells pinned live vs bjq")

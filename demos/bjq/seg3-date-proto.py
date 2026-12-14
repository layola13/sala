#!/usr/bin/env python3
"""sajq seg3 date segment: algorithm prototype vs bjq GT (prep, pending muse ruling).

Implements the pinned model from RESULT-SAJQ-SEG3-DATE-GTPIN-53354.md and
RESULT-SAJQ-SEG3-DATE-COUNTER-53354.md in pure Python (Hinnant civil-date
algorithms, floor division), then differentially compares against live bjq
on every pinned cell plus extra counterexamples. Expected outputs come from
bjq at run time; nothing is copied from sajq. Purpose: prove the algorithm
before SA implementation, so the segment risk reduces to SA plumbing.
Env: BJQ_BIN.
"""
import importlib.util, json, os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))

def load_cells(fname, names):
    spec = importlib.util.spec_from_file_location("m_" + fname.replace("-", "_").replace(".", "_"), os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    # prevent main() execution: modules guard with __main__ or run at import;
    # seg3-date-counter.py runs at import, so read its lists textually instead.
    return None

def read_lists(fname, names):
    src = open(os.path.join(HERE, fname)).read()
    out = {}
    for name in names:
        start = src.index(name + " = [")
        depth = 0; i = src.index("[", start)
        j = i
        while True:
            if src[j] == "[": depth += 1
            elif src[j] == "]":
                depth -= 1
                if depth == 0: break
            j += 1
        out[name] = eval(src[i:j+1])
    return out

GTPIN = read_lists("seg3-date-gtpin.py", ["CELLS"])["CELLS"]
COUNTER = read_lists("seg3-date-counter.py", ["A", "B", "C"])

EXTRA = [
    ("fromdate", '"a\\"b"'), ("fromdate", '"a\\\\b"'), ("fromdate", '"2023-01-01T00:00:00\\nZ"'),
    ("fromdate", '"T"'), ("fromdate", '"0000-02-30T00:00:00Z"'),
    ("fromdate", '"1900-02-30T00:00:00Z"'), ("fromdate", '"9999-02-31T00:00:00Z"'),
    ("fromdate", '"2023-02-29T00:00:00Z"'), ("fromdate", '"2400-02-30T00:00:00Z"'),
    ("fromdate", '"0001-01-01T00:00:60Z"'), ("fromdate", '"0000-12-31T23:59:59Z"'),
    ("fromdate", '"2023-12-31T23:59:60Z"'), ("fromdate", '"2100-02-29T00:00:00Z"'),
    ("todate", "-0.0"), ("todate", "253402300798.9"), ("todate", "-62135596799.9"),
    ("todate", "-62135596800.0"), ("todate", "253402300799.0"),
    ("todate", "951782400"), ("todate", "-2203891200"),
    (".|fromdate|todate", '"0000-12-31T23:59:59Z"'),
    (".|todate|fromdate", "-62135596799"),
]

class Err(Exception): pass

def type_name(v):
    if v is None: return "null"
    if isinstance(v, bool): return "a boolean"
    if isinstance(v, list): return "an array"
    if isinstance(v, dict): return "an object"
    if isinstance(v, str): return "a string"
    return "a number"

def days_from_civil(y, m, d):
    y -= 1 if m <= 2 else 0
    era = y // 400
    yoe = y - era * 400
    mp = (m + 9) % 12
    doy = (153 * mp + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468

def civil_from_days(z):
    z += 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    return y + (1 if m <= 2 else 0), m, d

def fromdate(v):
    if not isinstance(v, str):
        raise Err(f"{type_name(v)} is not a date string")
    s = v
    ok = (len(s) == 20 and s[4] == "-" and s[7] == "-" and s[10] == "T"
          and s[13] == ":" and s[16] == ":" and s[19] == "Z"
          and all(s[i].isdigit() for i in (0,1,2,3,5,6,8,9,11,12,14,15,17,18)))
    if ok:
        y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        h, mi, sec = int(s[11:13]), int(s[14:16]), int(s[17:19])
        ok = 1 <= mo <= 12 and 1 <= d <= 31 and h <= 23 and mi <= 59 and sec <= 60
    if not ok:
        raise Err(f'date "{s}" does not match "%Y-%m-%dT%H:%M:%SZ"')
    return days_from_civil(y, mo, 1) * 86400 + (d - 1) * 86400 + h * 3600 + mi * 60 + sec

def todate(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise Err(f"{type_name(v)} is not a number of seconds")
    x = float(v)
    if x < -62135596800 or x > 253402300799:
        raise Err("the date's seconds are out of range")
    t = int(x)  # truncates toward zero
    days, secs = t // 86400, t % 86400
    y, mo, d = civil_from_days(days)
    return f"{y:04d}-{mo:02d}-{d:02d}T{secs//3600:02d}:{(secs//60)%60:02d}:{secs%60:02d}Z"

def evaluate(filt, v):
    """Return Python value or raise Err. Only the filter shapes in the cell sets."""
    f = filt.replace(" ", "")
    if f in ("fromdate", "fromdateiso8601"): return fromdate(v)
    if f in ("todate", "todateiso8601"): return todate(v)
    if f in (".|todate|fromdate", "todate|fromdate"): return fromdate(todate(v))
    if f in (".|fromdate|todate", "fromdate|todate"): return todate(fromdate(v))
    if f == "map(fromdate)": return [fromdate(e) for e in v]
    if f == "tryfromdatecatch.":
        try: return fromdate(v)
        except Err as e: return str(e)
    if f == "trytodatecatch.":
        try: return todate(v)
        except Err as e: return str(e)
    if f == "[fromdate,todate]":
        a = fromdate(v); b = todate(v); return [a, b]
    if f == ".as$x|[$x|fromdate,($x|fromdate)+86400|todate]":
        a = fromdate(v); return [todate(a), todate(a + 86400)]
    if f == "fromdateiso8601==fromdate": return fromdate(v) == fromdate(v)
    if f == "todateiso8601==todate": return todate(v) == todate(v)
    raise AssertionError(f"unhandled filter {filt!r}")

def run_bjq(filt, inp):
    p = subprocess.run([BJQ, "-c", filt], input=inp.encode(), capture_output=True, timeout=10)
    err = p.stderr.decode(errors="replace").strip()
    msg = err.split("error: ", 1)[1] if "error: " in err else err
    return p.returncode, p.stdout.decode(errors="replace").strip(), msg

def main():
    cells = ([("gtpin", f, i) for f, i in GTPIN]
             + [("counterA", f, i) for f, i in COUNTER["A"]]
             + [("counterB", f, i) for f, i in COUNTER["B"]]
             + [("counterC", f, i) for f, i in COUNTER["C"]]
             + [("extra", f, i) for f, i in EXTRA])
    bad = 0
    for idx, (src, filt, inp) in enumerate(cells):
        rc, out, msg = run_bjq(filt, inp)
        try:
            val = evaluate(filt, json.loads(inp))
            mine = (0, json.dumps(val, separators=(",", ":"), ensure_ascii=False), "")
        except Err as e:
            mine = (5, "", str(e))
        gt = (rc, out, msg if rc != 0 else "")
        if mine != gt:
            bad += 1
            print(f"MISMATCH {idx} [{src}] filt={filt!r} in={inp}")
            print(f"  bjq   rc={gt[0]} out={gt[1]!r} err={gt[2]!r}")
            print(f"  proto rc={mine[0]} out={mine[1]!r} err={mine[2]!r}")
    print(f"cells={len(cells)} match={len(cells)-bad} mismatch={bad}")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

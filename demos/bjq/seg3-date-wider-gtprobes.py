#!/usr/bin/env python3
"""sajq seg3 date segment: wider date surface GT pinning (prep, pending muse ruling).

Question: beyond fromdate/fromdateiso8601/todate/todateiso8601 (already pinned,
143 cells), does bjq 0.1.1 support any other jq date builtins (mktime, gmtime,
localtime, strftime, strflocaltime, strptime, dateadd, datesub, now)?
Each cell runs live against bjq GT, jq-1.7 (classification only) and sajq
both backends (current state). Expected outputs come from bjq at run time.
TZ pinned to UTC for localtime/strflocaltime determinism.
Env: BJQ_BIN, SAJQ_BIN, SAJQ_ASM_BIN.
"""
import json, os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
JQ = os.environ.get("JQ_BIN", "/usr/bin/jq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

ENV = dict(os.environ, TZ="UTC")

def run(binary, filt, inp):
    try:
        p = subprocess.run([binary, filt], input=inp.encode(),
                           capture_output=True, timeout=10, env=ENV)
        return p.returncode, p.stdout.decode(errors="replace").strip(), p.stderr.decode(errors="replace").strip()
    except Exception as e:
        return -999, "", str(e)

# (label, filter, input-json)
CELLS = [
    # mktime: broken-down UTC array -> epoch
    ("mktime-basic", "mktime", "[2023,0,1,0,0,0,0,0]"),
    ("mktime-epoch", "mktime", "[1970,0,1,0,0,0,4,0]"),
    ("mktime-y0", "mktime", "[0,0,1,0,0,0,6,0]"),
    ("mktime-rollover", "mktime", "[2023,1,31,0,0,0,0,0]"),
    ("mktime-type-num", "mktime", "0"),
    ("mktime-type-str", "mktime", "\"2023-01-01T00:00:00Z\""),
    ("mktime-short", "mktime", "[2023,0,1]"),
    ("mktime-frac", "mktime", "[2023,0,1,0,0,0.5,0,0]"),
    # gmtime / localtime: epoch -> broken-down
    ("gmtime-epoch", "gmtime", "0"),
    ("gmtime-neg", "gmtime", "-1"),
    ("gmtime-max", "gmtime", "253402300799"),
    ("gmtime-min", "gmtime", "-62135596800"),
    ("gmtime-type-str", "gmtime", "\"0\""),
    ("localtime-epoch", "localtime", "0"),
    ("localtime-neg", "localtime", "-1"),
    # strftime / strflocaltime
    ("strftime-basic", "strftime(\"%Y-%m-%dT%H:%M:%SZ\")", "0"),
    ("strftime-arr", "gmtime | strftime(\"%Y-%m-%d\")", "0"),
    ("strftime-type", "strftime(\"%Y\")", "\"0\""),
    ("strftime-badfmt-type", "strftime(1)", "0"),
    ("strflocaltime-basic", "strflocaltime(\"%Y-%m-%dT%H:%M:%SZ\")", "0"),
    # strptime
    ("strptime-basic", "strptime(\"%Y-%m-%dT%H:%M:%SZ\")", "\"2023-01-01T00:00:00Z\""),
    ("strptime-date", "strptime(\"%Y-%m-%d\")", "\"2023-02-28\""),
    ("strptime-type-num", "strptime(\"%Y\")", "2023"),
    ("strptime-bad", "strptime(\"%Y-%m-%d\")", "\"not-a-date\""),
    # dateadd / datesub (jq 1.7: dateadd(duration), datesub(duration) on ISO strings)
    ("dateadd-day", "dateadd(\"P1D\")", "\"2023-01-01T00:00:00Z\""),
    ("dateadd-month", "dateadd(\"P1M\")", "\"2023-01-31T00:00:00Z\""),
    ("datesub-day", "datesub(\"P1D\")", "\"2023-01-02T00:00:00Z\""),
    ("dateadd-type", "dateadd(\"P1D\")", "0"),
    ("dateadd-bad-dur", "dateadd(\"bogus\")", "\"2023-01-01T00:00:00Z\""),
    # now / date-adjacent
    ("now", "now", "null"),
    ("dateadd-num", "dateadd(86400)", "\"2023-01-01T00:00:00Z\""),
    # compositions that would matter if supported
    ("roundtrip-mktime-gmtime", "gmtime | mktime", "1672531200"),
    ("roundtrip-strptime-mktime", "strptime(\"%Y-%m-%dT%H:%M:%SZ\") | mktime", "\"2023-01-01T00:00:00Z\""),
    ("fromdate-mktime-equiv", "[fromdate, (strptime(\"%Y-%m-%dT%H:%M:%SZ\") | mktime)]", "\"2023-01-01T00:00:00Z\""),
    # arity / unknown-name shape for the wider names
    ("mktime-arg", "mktime(1)", "[2023,0,1,0,0,0,0,0]"),
    ("gmtime-arg", "gmtime(1)", "0"),
    ("strftime-noarg", "strftime", "0"),
    ("strptime-noarg", "strptime", "\"2023\""),
    ("dateadd-noarg", "dateadd", "\"2023-01-01T00:00:00Z\""),
]

def norm_err(e):
    # program-name identity normalization (bjq: vs sajq: prefix), same口径
    # as the safd stderr segment identity cells
    for p in ("bjq: ", "sajq: "):
        if e.startswith(p):
            return e[len(p):]
    return e

def classify(gt, jq, sj):
    grc, gout, gerr = gt
    src, sout, serr = sj
    if grc == 3 and "not a builtin" in gerr:
        base = "BJQ-MISSING"
    elif grc == 0:
        base = "BJQ-SUPPORTS"
    else:
        base = "BJQ-REJECTS-RUNTIME"
    if (grc, gout) == (src, sout) and (grc == 0 or norm_err(gerr) == norm_err(serr)):
        rel = "MATCH"
    elif grc == 0 and src != 0:
        rel = "SAJQ-REJECTS"
    elif grc != 0 and src == 0:
        rel = "SAJQ-ACCEPTS-DIFF"
    else:
        rel = "DIFF"
    return base, rel

def main():
    counts = {}
    rows = []
    for label, filt, inp in CELLS:
        gt = run(BJQ, filt, inp)
        jq = run(JQ, filt, inp)
        sj = run(SAJQ, filt, inp)
        sja = run(SAJQ_ASM, filt, inp)
        base, rel = classify(gt, jq, sj)
        bdiv = "BDIV" if (sj[0], sj[1]) != (sja[0], sja[1]) else ""
        key = (base, rel, bdiv)
        counts[key] = counts.get(key, 0) + 1
        rows.append((label, filt, inp, gt, jq, sj, sja, base, rel, bdiv))
        print(f"{label:28s} {base:20s} sajq={rel:18s} {bdiv} bjq_rc={gt[0]} out={gt[1][:60]!r} err={gt[2][:90]!r} | jq_rc={jq[0]} | sajq_rc={sj[0]}")
    print("---SUMMARY---")
    for k in sorted(counts):
        print(k, counts[k])
    print("total", len(CELLS))
    # detailed dump for the RESULT file
    with open(os.path.join(HERE, "seg3-date-wider-raw.json"), "w") as f:
        json.dump([{"label": r[0], "filter": r[1], "input": r[2],
                    "bjq": r[3], "jq": r[4], "sajq": r[5], "sajq_asm": r[6],
                    "base": r[7], "rel": r[8], "bdiv": r[9]} for r in rows], f, indent=1)

if __name__ == "__main__":
    main()

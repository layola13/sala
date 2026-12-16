# sajq seg3 date segment counterexample probes (prep, pending muse ruling)

Machine 25027, branch sajq-seg1-53354, harness demos/bjq/seg3-date-counter.py,
log seg3-date-counter-run1.log. 54 cells pinned live vs bjq 0.1.1 GT;
expected outputs are GT prints, nothing copied from sajq. Extends the
87-cell pin (84eab72) with the three counterexample kinds.

## A silent acceptance (22 cells)
All malformed strings rejected rc=5 with one wording: date "..." does not
match "%Y-%m-%dT%H:%M:%SZ" - covers date-only, missing Z, missing seconds,
nonzero offsets, month 13, hour 25, minute 61, second 62, negative year,
trailing ZZ, slash separators, compact form, fractional seconds (.5 and ,5).
Field-range failures fold into the same format wording (no separate range
message). Exception consistent with the rollover model: 2023-02-30 accepted
-> 1677715200 (day 1-31 field check, then civil rollover to Mar 2).
todate: 253402300800, -62135596801, 1e20, -1e20 all rc=5 out of range;
253402300799.5 and -62135596800.5 also rejected, confirming the bounds check
runs on the raw value before truncation.

## B mistranslation (22 cells)
Rollover: 2024-02-31 -> 1709337600 (Mar 3 leap), 2023-02-31 -> 1677801600
(Mar 3), 2023-06-31 -> Jul 1 noon, 2023-11-31 -> Dec 1, 2023-12-31T23:59:60
-> 1704067200 (2024-01-01), 9999-12-31T23:59:60 -> 253402300800,
0000-02-29 -> -62162121600, 0000-12-31T23:59:60 -> -62135596800 (exactly
the todate lower bound).
todate truncation toward zero: -0.5 -> epoch, -1.5 -> 1969-12-31T23:59:59Z,
0.9 -> epoch. Bounds exact: 253402300799 -> 9999-12-31T23:59:59Z,
-62135596800 -> 0001-01-01T00:00:00Z; -62167219200 (year 0000 epoch) rejected.
Roundtrips: todate|fromdate identity at 0, lower bound, upper bound;
fromdate|todate rejects both year-0000 and 9999-second-60 results
(asymmetry both ends), 2023-02-31 -> 2023-03-03T00:00:00Z.

## C false rejection (10 cells)
All accepted: second 60, year 0000, Feb 29 in 2000 and 2400, todate 0/-1,
todateiso8601 upper bound, fromdateiso8601 year 0000 mid-year
-> -62152831755, 9999-01-01, todate 4102444800 -> 2100-01-01.

## Use
On muse ruling to open the date segment, these 54 cells join the 87-cell
pin as the acceptance set (141 cells); implementation steps per
DATE-IMPL-PLAN-53354.md (6df3580). No sajq behavior claimed here.

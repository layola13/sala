# sajq seg3 date segment algorithm prototype (prep, pending muse ruling)

Machine 25027, branch sajq-seg1-53354, harness demos/bjq/seg3-date-proto.py,
logs seg3-date-proto-run1.log / seg3-date-proto-run2.log. Pure-Python
implementation of the pinned model, differentially compared against live
bjq 0.1.1 on 143 cells: 67 GT-pin cells + 54 counterexample cells + 22 new
extra cells. Result: 143/143 match (rc, stdout, error wording).

## Algorithm proven
- fromdate: strict 20-char shape, field ranges month 1-12 / day 1-31 /
  hour 0-23 / minute 0-59 / second 0-60, then total-seconds arithmetic on
  days_from_civil(y, m, 1) + (d-1) so rollover (Feb 31, Apr 31, second 60,
  1900-02-29) falls out of the arithmetic, no month-length table.
- todate: bounds-check raw value against [-62135596800, 253402300799],
  truncate toward zero, civil_from_days on floor-divided days.
- Wording: five type families both directions, format wording with the raw
  input embedded unescaped (extra cells with quote, backslash and newline
  in the string all matched GT), out-of-range wording verbatim.

## New readings from the 22 extra cells
- todate 253402300798.9 accepted -> 9999-12-31T23:59:58Z: the raw check is
  strictly greater-than the bound, fractional values below it pass.
- todate -62135596799.9 accepted -> 0001-01-01T00:00:01Z (truncation toward
  zero on the negative side confirmed inside the range, not only at -0.5).
- fromdate 0000-12-31T23:59:59Z -> -62135596801 (one second below the
  todate lower bound; its roundtrip rejects, asymmetry at second grain).
- fromdate 2023-02-29 -> 1677628800 (Mar 1 rollover), 2100-02-29 and
  9999-02-31 rollovers matched.

## Honest notes
- Run1 had 1 mismatch, a harness bug: the prototype evaluator simulated
  the jq comma/pipe precedence in the $x composition cell wrongly
  ([a, b|todate] pipes both outputs). Fixed in the harness, run2 clean.
  The date algorithm itself was not changed.
- Composition cells (map/try/array/roundtrip) are simulated by a small
  evaluator in the harness; what is proven is the primitive algorithm and
  wording. SA implementation still needs its own full regression.
- SA implementation risk flagged for the segment: era computation needs
  floor division for year 0 and negative day counts; truncating division
  diverges there. f64 arithmetic is exact over the whole range
  (about 2.5e11 s, far below 2^53).

## Use
On muse ruling to open the date segment, port days_from_civil /
civil_from_days plus parse/format per DATE-IMPL-PLAN-53354.md; acceptance
set is these 143 cells rerun on both backends. No sajq behavior claimed.

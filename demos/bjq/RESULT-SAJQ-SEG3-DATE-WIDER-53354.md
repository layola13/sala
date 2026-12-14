# sajq seg3 date segment: wider date surface GT pinning (prep, pending muse ruling)

Machine 25027, branch sajq-seg1-53354, harness demos/bjq/seg3-date-wider-gtprobes.py,
logs seg3-date-wider-run1.log / seg3-date-wider-run2.log, raw seg3-date-wider-raw.json.
TZ pinned to UTC. Expected outputs come from live bjq 0.1.1 at run time;
jq-1.7 run for classification only; sajq both backends run for current state.

## Question
DATE-IMPL-PLAN-53354.md scopes the date segment to four builtins
(fromdate, fromdateiso8601, todate, todateiso8601). Does bjq support any
other jq date builtins that would widen the segment claim surface?

## Result: 39/39 BJQ-MISSING, sajq already MATCH
Probed names: mktime, gmtime, localtime, strftime, strflocaltime, strptime,
dateadd, datesub, now — basic use, type errors, arity errors, rollovers,
bounds, and compositions (gmtime|mktime, strptime|mktime,
[fromdate, strptime|mktime]).

- Every cell: bjq rc=3, stderr "bjq: compile error: a name that is not a
  builtin". None of the wider names exists in bjq 0.1.1, in any arity.
- sajq (LLVM and asm backends): rc=3 with the same wording modulo the
  program-name prefix (sajq: vs bjq:), i.e. MATCH under the identity
  normalization used in the safd stderr segment. Backend divergence 0.
- jq-1.7 classification: supports mktime/gmtime/localtime/strftime/
  strflocaltime/strptime/now (rc=0 on basic cells); dateadd/datesub rc=3
  on this jq build. jq support does not widen the claim surface: the
  segment oracle is bjq, per the segment-one atomic口径 ruling.

Sanity recheck in the same round: the four in-scope builtins are live in
bjq (fromdate "2023-01-01T00:00:00Z" -> 1672531200; todate 0 ->
"1970-01-01T00:00:00Z"; type errors rc=5 with the pinned wording).

## Consequence for the segment
Date segment scope is exactly the four builtins. No scope leak, no extra
acceptance set. On muse ruling to open the date segment, acceptance stays
the 143 prototype cells (RESULT-SAJQ-SEG3-DATE-PROTO-53354.md) rerun on
both backends, plus these 39 wider cells as a no-regression guard that the
wider names stay compile-time rejected with identical wording.

## Honest notes
- Run1 classifier labelled the cells BJQ-REJECTS-RUNTIME/DIFF because it
  matched on jq-style "not defined" wording and compared stderr without
  program-name normalization. Run2 fixes both; the underlying readings
  (rc, stdout, stderr) are identical across runs.
- localtime/strflocaltime cells ran under TZ=UTC; since bjq rejects the
  names at compile time, no timezone semantics are pinned or needed.

# RESULT sajq segment-two step 2: generator control (53354)

Machine 25027, 2026-12-14 19:3x-20:2x CST watch rounds. Implemented
ahead of the segment-order ruling, following the 53503 proposal order
(generator control after vars/defs). GT pin set: six probe rounds,
286 cells, bjq 0.1.1 as tier GT with jq-1.7 cross-checked
(genctrl-gt-raw.txt md5 34fb951e, genctrl-gt2-raw.txt md5 5ae0c7fd,
plus gt3-gt6 rounds in /root/kit-relay-xiaohuoji/). Source:
sci-sajq-53354 demos/bjq/sajq.sla md5 a3d87910, platform.c md5
18051955 (error codes 15-20 added). Dual-backend builds rc=0
(build-genctrl-llvm.log, build-genctrl-asm.log, binaries rebuilt
20:19 CST).

## Implementation

New AST kinds 61-72: limit, nth, range, while, until, repeat, first,
last, isempty, and chunked-pull plumbing. Pinned bjq semantics:
limit/nth negative or NaN count errors rc5, non-number count yields
empty (limit) or index 0 (nth); range zero step yields empty and
from-validation continues after a limit cutoff; while/until are
single-state (first cond output, last update output), until swallows
update errors/emptiness and emits the current state; while/until/
repeat carry a 1000000 iteration cap; bare first/last and
single-arg nth use index semantics; repeat collects per round;
same-name different-arity user defs fall back to the builtin.
Evaluation uses sel3 budget early-stop with chunked pulls through
pipes and foreach/reduce so infinite generators stop under limit;
literal nodes are cached so million-iteration while/until do not hit
the node cap; arena caps raised to region maxima (nodes 2097024,
list/pair 2097152) and a million-iteration object-update while
matches bjq line for line (3000000 lines).

## Readings (expectations live from bjq, never from sajq)

- seg2-genctrl-probes.py md5 9319289c: 392 cells, fails=0 on rc and
  stdout for both backends (genctrl-accept7-raw.txt md5 aee6eb0e;
  fresh rerun in genctrl-final-regress-raw.txt md5 18191990).
  stderr_diffs=234 are wording-only: sajq emits the generic runtime
  type error where bjq names the specific cause; rc and stdout match.
- Tier 234 cells: MATCH 130 -> 141, MISSING 96 -> 85, RC-DIFF 8
  unchanged, backend-divergent 0 on both backends.
- Full regression fresh on the final binaries, all green: verify 71
  cells 0 FAIL, op 249 bjq_fails=0, slice 89, opt 280, recurse 118,
  atomic 139, qdepth 122, interp 191, iftry 256, gtprobes 42,
  varsdefs 90 dual-backend diff 0, vars-defs GT 50 cells.

## Open rulings

?// claim surface; segment-two remaining order (next per 53503
proposal: core/array builtins, assign/update/del, conversions,
regex, CLI flags); warehousing push still awaits 53391 release
(local checkpoint commit made, no push); safd E2BIG; EXPAND hold.
stderr specific-cause wording remains a known wording-only gap.

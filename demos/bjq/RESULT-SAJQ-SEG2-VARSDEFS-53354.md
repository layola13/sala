# RESULT sajq segment-two step 1: vars/defs/reduce/foreach (53354)

Machine 25027, 2026-12-14 19:0x-19:2x CST watch rounds. Implemented on
the GT pin set of RESULT-SAJQ-VARSDEFS-GTPIN-53354.md (50 cells, dual
GT jq-1.7 + bjq 0.1.1) ahead of the segment-order ruling, following
the 53503 proposal order (vars/defs first). Source:
sci-sajq-53354 demos/bjq/sajq.sla md5 ce027ed6 (platform.c unchanged
19be484c). Dual-backend builds rc=0 (build-seg2-llvm.log,
build-seg2-asm.log).

## Implementation

New AST kinds 38-48: varref, asbind, defcall, defnode, pat_var,
pat_arr, pat_obj, add builtin, reduce, foreach, closure call.
Compile-time var/def scope stacks in a new arena region give rc3 on
unbound vars, use-before-bind, scope leaks and arity mismatches
(silent-acceptance class stays rejected). Runtime env is a persistent
linked list (slot 59 head): asbind pushes pattern bindings per LHS
output with the RHS input unchanged; def calls run the body on the
def-site captured env, filter params as closures over the call-site
env evaluated at the use-site input, $params collected at the
call-site input per output. Name resolution is arity-keyed with
builtin fallback (def add(f) leaves bare add on the new add builtin;
def not shadows). def is accepted at pipe start, after a pipe and
after a comma, matching both GT; objcons values still reject def
(both GT rc3). ?// patterns compile-reject, matching bjq (tier GT);
the 3 GT-divergent cells score MATCH against bjq and remain recorded
as jq divergence pending muse ruling. reduce/foreach share the
binding machinery; foreach emits per item (extract with the pattern
still bound), reduce emits final states only and stays silent on a
generator error. One more GT divergence found live: 1 + def f: 2; f
is rc3 in bjq, rc0 in jq; sajq matches bjq.

## Readings (expectations live from bjq, never from sajq)

- seg2-varsdefs-probes.py md5 29163b00: 90 cells (50 GT-pin + 40
  counterexample extras: capture/shadowing/leaks, multi-state reduce,
  error-mid-stream, deep recursion, mutual recursion, add edges,
  null patterns, interp) vs bjq diff 0 on both backends.
- Tier 234 cells: MATCH 121 -> 130, MISSING 105 -> 96, RC-DIFF 8
  unchanged, backend-divergent 0 (tier-seg2-raw.txt md5 00086a56).
- Regressions all green: verify 71, op 249 (bjq_fails 0), slice 89,
  opt 280, recurse 118, atomic 139, qdepth 122, interp 191,
  iftry 256, gtprobes 42.

## Open rulings

?// claim surface; segment-two remaining order (next per 53503
proposal: generator control, core/array builtins, assign/update/del,
conversions, regex, CLI flags); warehousing push still awaits 53391
release (local checkpoint commit made, no push); safd E2BIG;
EXPAND hold.

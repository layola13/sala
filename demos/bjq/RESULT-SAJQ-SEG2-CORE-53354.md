# RESULT sajq segment-two step 3: core/array builtins (53354)

Machine 25027, 2026-12-14 20:3x-20:5x CST watch round. Follows the 53503
proposal order (core/array builtins after generator control). GT pinning:
two rounds, 361 cells, bjq 0.1.1 as tier GT with jq-1.7 cross-checked
(seg2-core-gt-raw.txt md5 55b1b8c7, seg2-core-gt2-raw.txt md5 fa0b12e1,
in /root/kit-relay-xiaohuoji/). Source: sci-sajq-53354 demos/bjq/sajq.sla
md5 8594ea03, platform.c md5 d90e56d8 (error codes 21-29 added).
Dual-backend builds rc=0 (build-core-llvm.log, build-core-asm.log;
asm backend needs SA_NATIVE with build-asm, the sa-g1 frontend binary
lacks that verb; frontend output verified byte-identical across the
three sa candidates on the pre-patch source).

## Implementation

New AST kinds 73-93: type, keys, keys_unsorted, has, contains/inside,
utf8bytelength, map, map_values, sort, sort_by, group_by, unique,
unique_by, min/max/min_by/max_by, reverse, transpose, combinations
(bare and counted), to_entries, from_entries, walk, values. Pinned bjq
semantics: has/contains fully collecting (an application error on a
later arg discards earlier results, unlike jq streaming); has truncates
numeric keys toward zero, NaN key is false, has on null is false;
contains type mismatch errors at the top level but is false when nested;
map_values takes the first output per element and drops on empty;
sort_by-family keys are the collected output arrays ([f]); stable merge
sort; min takes the first minimum, max the last maximum (observable on
-0); unique/group_by dedupe by equality so NaN keys stay separate;
combinations count truncates, any negative or NaN count errors, a
non-number count yields one empty combination, and counted combinations
stream per count; from_entries key chain is .key // .Key // .name //
.Name while the value is presence-based (.value else .Value else null);
to_entries also works on arrays with numeric keys; walk is children
first with map semantics on arrays and map_values semantics on objects;
reverse on any non-array (null included) is an index error. Object
ordering in cmp_values was fixed to jq semantics (sorted key arrays,
then values in sorted-key order); the old per-pair walk returned the
wrong sign for cases like {"a":1} vs {"b":1}. bjq lacks with_entries
and the scalars/numbers/... type filters (compile error), so they stay
unimplemented and keep matching bjq as unknown names.

## Readings (expectations live from bjq, never from sajq)

- seg2-core-probes.py md5 6fd4853f (cells embedded, self-contained):
  424 cells, fails=0 on rc and stdout for both backends
  (core-accept4-raw.txt). stderr_diffs=310 are the generic top-level
  stderr wording; message wording is pinned through try/catch cells in
  the same harness (codes 21-29 reproduce bjq messages there).
- Tier 234 cells: MATCH 141 -> 166, MISSING 85 -> 64, RC-DIFF 8 -> 4,
  backend-divergent 0. The four sort_by-family RC-DIFF cells now match
  (rc5 reproduced); remaining RC-DIFF are tonumber-err, match-re and
  the two flag-e cells, all outside this segment.
- Full regression fresh on the final binaries, all green: verify 71
  cells 0 FAIL, op 249 bjq_fails=0, slice 89, opt 280, recurse 118,
  atomic 139, qdepth 122, interp 191, iftry 256, gtprobes 42,
  varsdefs 90 dual-backend diff 0, vars-defs GT 50, genctrl 392
  fails=0.

## Self-check (user five checks, 2026-12-09)

1. Differential: every acceptance expectation is bjq run live in the
   harness; jq cross-checked in GT pinning (47 + 11 divergences, all
   resolved toward bjq and recorded in the GT raw files).
2. Counterexamples: silent-acceptance probes (keys/sort/has/contains/
   transpose/combinations error cells), mistranslation probes (object
   ordering, has collector semantics, max -0 tie, NaN grouping),
   false-rejection probes (arity rc3 cells matching bjq).
3. Corpus hygiene: no expected output was copied from sajq behavior;
   the two initial acceptance fails were fixed in sajq, not in the
   corpus.
4. Harness in repo: seg2-core-probes.py committed with embedded cells.
5. Claim surface: every builtin claimed above has dedicated probes;
   with_entries and the extra type filters are explicitly not claimed.

## Open rulings

?// claim surface; segment-two remaining order (next per 53503
proposal: assign/update/del, conversions, regex, CLI flags);
warehousing push still awaits 53391 release (local checkpoint commit
made, no push); safd E2BIG; EXPAND hold. stderr specific-cause wording
at top level remains generic by design.

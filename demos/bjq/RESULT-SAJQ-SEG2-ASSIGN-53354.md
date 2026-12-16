# RESULT sajq segment-two step 4: assign/update/del (53354, muse 53621)

Machine 25027, 2026-12-14 21:0x-22:0x CST watch rounds. Step 4 of the
53503 order, assigned by muse 53621. GT pinning: two rounds, 246 cells,
bjq 0.1.1 as tier GT with jq-1.7 cross-checked (seg2-assign-gt-raw.txt
md5 bcba8687, seg2-assign-gt2-raw.txt md5 f9add32c, in
/root/kit-relay-xiaohuoji/); 31 bjq/jq divergences all landed on the bjq
side. Source: sci-sajq-53354 demos/bjq/sajq.sla, platform.c (error
codes 30-34 added). Dual-backend builds rc=0 (assign4-build-llvm.log,
assign4-build-asm.log; SA_SLA item0 toolchain, SA_NATIVE cb-seg94-land).

## Implementation

New AST kinds 94-97 (assign, update, compound, del) with a parse_assign
layer between parse_alt and parse_comma (right-associative chains,
assignment binds looser than // and tighter than comma), path
collection (paths_of/paths_seg/paths_recurse) and a sequential modify
engine (mod_rec/mod_child/mod_rebuild/mod_leaf). Pinned bjq semantics:
RHS evaluated once against the original root, one output per RHS value;
compound assignment applies against the evolving value at the path
((.a,.a) += .a gives 3) while the RHS stream comes from the original;
update takes the first f output and deletes on empty; deleting through
an absent component is a no-op that never materializes intermediates,
while a present null stays null; path subscript and slice-bound
expressions evaluate against the original root (.b[.a] = 9 sets b[1]);
pipe paths compose, but a pipe-right term whose first segment is a
bracket form (literal index, iterate, slice, or a numeric expression
subscript) or a recurse composes as an absolute path and double-counts
the left components, reproducing bjq errors such as (.b | .[0]) = 0 ->
Cannot index an array with a string, while field-first and
string-subscript pipe-right terms compose relatively. First acceptance
run found 38/309 failures in five classes (assign results truncated
when nested under pipe/collect contexts, del materializing missing
intermediates, compound duplicate paths, expression subscripts in
paths, pipe-right absolute composition); all fixed at the structural
layer (results buffered in list2 and transferred at finish, absent-
component delete propagation with a swallow marker, evolving-value
compound leaf, root-evaluated path expressions, absolute-base path
threading).

## Readings (expectations live from bjq)

- seg2-assign-probes.py: 309 cells, fails=0 on both backends,
  stderr_diffs=184 (top-level generic wording; message wording pinned
  by try/catch cells inside the set). assign-accept4-raw.txt.
- seg2-assign-extra-probes.py: 20 counterexample cells (present-null
  delete, nested missing update-empty, mixed pipe-right comma,
  computed string subscript, assign under binop/neg, try-pipe-path),
  fails=0.
- Full regression on the final binaries: verify 71 cells 0 FAIL;
  op 249 (bjq_fails=0), slice 89, opt 280, recurse 118, atomic 139,
  qdepth 122, interp 191, iftry 256, gtprobes 42, varsdefs 90,
  genctrl 392, core 424, all 0 fails; backend divergence 0.
- Tier 234 cells: MATCH 166 -> 182, MISSING 64 -> 48, RC-DIFF 4
  (tonumber-err, match-re, flag-e x2, all outside this segment),
  llvm and asm identical.

## Five self-checks (user rule 43564)

1. Differential: every cell runs bjq live as ground truth and compares
   rc and stdout byte-for-byte on both backends; no author expectation
   is the judge.
2. Counterexamples: silent acceptance (pipe-right bracket paths,
   .[0] after pipe), mistranslation (assign under pipe/select/objcons,
   compound duplicate paths, del through missing intermediates,
   present-null delete), false rejection (expression subscripts,
   slice bounds from root, computed string subscripts) each have
   dedicated cells in the two harnesses.
3. Corpus hygiene: expectations come from live bjq runs inside the
   harness, never copied from sajq output; GT rounds recorded raw
   bjq and jq outputs before implementation.
4. Harness in repo: seg2-assign-probes.py and
   seg2-assign-extra-probes.py are committed under demos/bjq and run
   standalone against ./sajq and ./sajq-asm.
5. Claim surface: assign/update/compound/del each probed across
   paths (field, index, iterate, slice, expr subscript, recurse,
   comma, pipe, select), RHS streams (multi, empty, error), nesting
   contexts (pipe, if, select, objcons, array, as-binding, chains)
   and error faces (type errors, negative index, slice assignment).

## Residuals

- stderr wording diffs 184/309 at top level (generic runtime type
  error text); try/catch-pinned messages match. Same class as earlier
  segments, left for a wording pass if muse orders one.
- Tier RC-DIFF 4 cells unchanged (tonumber-err, match-re, flag-e x2).
- Push of branch sajq-seg1-53354 still awaits the 53391 release;
  checkpoint commit only, ls-remote not claimed.

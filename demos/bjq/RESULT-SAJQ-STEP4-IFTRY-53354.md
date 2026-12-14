# RESULT sajq step4 if/try/error/empty (53354)

Machine 25027. Tree /media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq
(branch sajq-seg1-53354, base bcc5e456; warehousing commit/push still
awaiting muse 53391 release). GT = bjq 0.1.1 (rc + stdout compared;
stderr wording is sajq-generic by design and not compared).

## Scope landed this small step

- kind 32 if: `if C then B (elif C then B)* (else B)? end`. Cond is a
  collecting generator (atomic, like select): per cond value the
  matching branch streams; cond error yields no branch output; missing
  else is identity. elif chains do not consume query depth (GT accepts
  500-elif chains); nested ifs do (depth 70 rejected by both).
- kind 33 try: body and catch handler are unary-level (GT: `try .a
  catch 1 + 2` on {"a":5} is 7, the +2 applies outside the try).
  Body outputs stream; on error, partials release (origin 1) or the
  erroring collector's output range drops (origin 2, see below), then
  the handler runs with the error value as input. No catch = suppress.
- kind 19 error: error/0 raises the input value; error(EXPR) collects
  EXPR (generator error wins over earlier outputs), raises its first
  output, and raises nothing when EXPR is empty.
- kind 37 empty: no outputs (was MISSING; interacts with error/try).
- Error-value plumbing: slot 56 carries the error value node.
  runtime_err_msg raises bjq-style messages via platform.c
  fmt_err_msg (codes: index/iterate/slice/slice-bound/add/sub/mul/
  div/div-zero/mod/mod-zero/negate/length/object-key), with bjq
  article rules (a number, an array, null bare). All pre-existing
  runtime error sites now carry messages: seg field/index/iterate/
  subscript, slice bound and slice type, binop combine, neg, length,
  computed object key.

## Discard-range model (fixes a pre-existing divergence)

Probing try exposed that opt (kind 29) blanket-truncated its body's
outputs on any collector error, swallowing streamed outputs GT keeps:
`(1,[.a.b])?` on {"a":5} gave empty, GT gives 1. GT model pinned by
matrix probes: streamed outputs are always printed at top level;
under opt/try, only the outputs of the collector construct whose
sub-generator errored are dropped (pipe-left, alt-left, interp part,
and buffered collectors whose outputs never reach the output list).
Implemented as slots 57/58 (discard outsel + start): each collector
records its owned output range when converting an error to origin 2
(discard_set at every err_collect site, plus pipe/alt/interp entry
marks with post-compact starts for list2); opt/try truncate to that
range on origin 2 and release partials on origin 1; top-level output
ignores the range.

## Verification (all dual-backend, backend divergence 0)

- step4-iftry-probes.py: 256 cells, MATCH 256 (if/elif/else streaming
  and atomic cond, try/catch messages for every error site, error
  variants, empty, discard-range interactions, compile-error cells,
  depth cells incl. 500-elif).
- Regressions: verify 71 cells 0 FAIL; op-probes 249 bjq_fails=0;
  slice 89/89; opt 280/280; recurse 118/118; atomic 139/139;
  qdepth 122/122; interp 191/191; gtprobes 42/42 sajq_match.
- Tier: MATCH 112 -> 121, MISSING 105, RC-DIFF 8 (both backends).
- Builds: llvm rc=0, asm rc=0 (SA_SLA item0 toolchain, SA_NATIVE
  cb-seg94-land). sajq.sla md5 2f9f09fa, platform.c md5 19be484c,
  platform.sai md5 7bb5dde8, step4-iftry-probes.py md5 12f46982.

## Five self-checks

1. Differential: every probe cell runs bjq GT side by side, rc+stdout
   byte-compared; no author-expectation judging.
2. Counterexamples: silent-acceptance cells (missing end/then,
   catch without try, try 1+2, stray else/end/then) all reject rc=3;
   mistranslation hunted via catch-message cells for every error
   site and discard-range matrix (pipe/alt/interp/comma under
   top/opt/try); false-rejection hunted via valid-form cells
   (postfix on if, handler operators, 500-elif, error with space).
3. Corpus hygiene: probe inputs are hand-written JSON; expected
   outputs come only from bjq at run time, never from sajq behavior.
4. Harness in repo tree: step4-iftry-probes.py sits in demos/bjq
   beside the other step4 harnesses and reruns standalone.
5. Claim surface: if (cond/elif/else/missing-else/postfix/depth),
   try (body level, handler level, streaming, no-catch), error
   (0/1 arg, empty arg, erroring arg), empty, and each error message
   site each have at least one falsifiable cell.

## Residuals / next

- Step 4 is now complete (slice, subscript, opt, recurse, atomic,
  qdepth, interp, if/try). Segment-one warehousing still awaits the
  muse 53391 release for in-repo build/commit/push; sources, harness
  and this RESULT are synced in demos/bjq and the seg1 build tree.
- Tier MISSING 105 / RC-DIFF 8 remain for later segments (builtins
  such as keys/sort/tonumber are out of the current subset).
- Capacity-overflow errors carry a generic message value
  ("sajq: capacity exceeded"); bjq has no equivalent reachable cell.

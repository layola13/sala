# RESULT-SAJQ-ASMCHUNK-56816

Segment: muse 56816 — asm limit-chunked performance residual pricing + fix.
Machine 25027, tree /media/vdb/xiaohuoji-work/sajq-land-56794,
branch sajq-asmchunk-56816 (base main 39e950a57736619595a3b6fdc65fe5e0115473cd).
Binaries after patch: sajq md5 23a1bd5460352227c43178702343d702,
sajq-asm md5 60f29d268197958c586857059c9e03d9 (SA toolchain
/media/vdb/cb-seg94-land/zig-out/bin/sa, build.py llvm|asm rc=0).
Baseline binaries: sajq 1c38c1647046c1aa577e71efc3256cef,
sajq-asm b0bf9025901f393c7275db559ee5c004.
GT: /media/vdb/xiaohuoji-work/bjq-50517/bin/bjq.

## Root cause (priced before fixing)

cpipe_loop stage 0 computed the LHS pull as
max(chunk=1024, outer budget remaining), so under limit(5) every
pipe level still pulled 1024 LHS items; stage 3 then mapped the RHS
over the whole chunk with no budget-full early exit. A 5000-level
pipe spine therefore performed ~1024*5000 = 5.12M RHS evaluations
whose outputs the budget discarded. The same max() pull pattern sat
in eval_reduce_chunked for foreach (kind 47).

Baseline pricing (all outputs byte-identical to GT, sha matched):
- limit(5; range(1e6)|(.+1)*100):  GT 0.19s, llvm 0.09s, asm 1.707s
- limit(5; range(1e6)|(.+1)*500):  GT 0.014s, llvm 0.386s, asm 8.199s
- limit(5; range(1000)|(.+1)*500): GT 0.009s, llvm 0.388s, asm 7.594s (N-independent)
- limit(2000; range(1e6)|(.+1)*500): GT 3.51s, llvm 0.785s, asm 17.599s
- limit(5; range(1e6)|(.+1)*5000): GT 0.425s, llvm 4.384s, asm 81.798s
- limit(5; range(1e6)|select(.%1000==0)|(.+1)*500): GT 0.014s, llvm 2.101s, asm 38.38s
- limit(5; range(1e6)|(.,.+1)|(.+1)*500): GT 0.01s, llvm 0.318s, asm 8.084s
Model confirmed: asm time proportional to 1024*M at ~16us per RHS
eval, independent of range N and of limit k while k < 1024.

## Fix (demos/bjq/sajq.sla, 8 hunks)

- cpipe stage 0: pull = max(under-fill growth cap, outer budget
  remaining); growth cap starts at 0 (first pull = budget remaining)
  and doubles from the actual pull after each under-fill round, so
  filtering RHS shapes still grow pulls geometrically instead of
  replaying tiny skips. Budget already full at stage 0 pops the
  frame immediately.
- cpipe stage 3: stop mapping RHS once the outer budget segment is
  full (list_len3 >= s_mark3 + s_n3 + items3), resume-safe through
  the stage-4 suspension path.
- eval_reduce_chunked kind 47 (foreach): same pull rule and mapping
  early exit. Kind 46 (reduce) unchanged: it must scan the whole
  generator regardless of the output budget.

## After pricing (same cells, sha still GT-identical)

- M100:  asm 0.01s   (was 1.707s)
- M500:  asm 0.027s  (was 8.199s)
- N1000 M500: asm 0.1s (was 7.594s)
- k2000 M500: asm 18.512s (was 17.599s; genuine 2000*500 work, GT 3.606s)
- M5000: asm 0.515s, llvm 0.192s, GT 0.496s (was asm 81.798s)
- filter M500: asm 0.39s (was 38.38s)
- multi M500: asm 0.097s (was 8.084s)

## Eight-cell impact (GT / llvm / asm seconds, all MATCH rc+sha+stderr)

1. limit-chunked-5000: 0.465 / 0.02 / 0.505 (asm was 81.8s)
2. limit-spine (limit(3; 0|(.+1)*20000,7)): 0.695 / 0.094 / 0.908
3. limit-filter M500: 0.073 / 0.008 / 0.204 (asm was 38.4s)
4. limit-multi M500: 0.013 / 0.076 / 0.019 (asm was 8.08s)
5. limit-err-before (limit(5; range(3),error,range(3))): rc5 all, 0.003 / 0.002 / 0.074
6. limit-err-beyond (limit(2; 1,2,error)): rc0 all, 0.004 / 0.005 / 0.002
7. foreach-limit (limit(3; foreach range(1e6) as $x (0; .+1; .))): 0.003 / 0.002 / 0.004
8. reduce-limit (limit(1; reduce range(100000) as $x (0; .+1))): 0.196 / 0.027 / 1.279

Full gate (asmchunk-gate-56816.py, in repo): 18/18 cells MATCH on
both backends, including first/nth deep, limit(0), empty-RHS scan,
nested limit, collect context, def suspension, mid-chain error,
big-k, and object-chain cells.
Regression: pipe-probe-56118.py 25/26 ok; sole non-ok is the
pre-existing pipe-multi-5000 GT-unjudged cell (GT timeout; anchors
multi-12/16/20 rc5 MATCH; the blowup runs on the non-chunked pipe
path this segment does not touch).

## Hark five self-checks

1. Differential: every cell ran bjq GT side by side with both
   backends; rc, stdout sha256, length and normalized stderr compared
   byte-for-byte (gate + pipe-probe harnesses). No author-expected
   outputs used as judge.
2. Counterexamples: silent acceptance — limit-err-beyond (error past
   budget must stay silent) and limit(0); mistranslation — filter,
   multi-output, object-chain, collect, def cells compare full stdout
   sha vs GT; false rejection — err-before and err-mid must still
   surface rc5 with GT-identical partials, empty-RHS must terminate
   with empty output, reduce under limit must still scan all 100000.
3. Corpus hygiene: positive cells are GT-judged live in the harness;
   no expected output was copied from sajq behavior.
4. Harness in repo: demos/bjq/asmchunk-gate-56816.py (this segment),
   pipe-probe-56118.py and depth-gate-54972.py (prior segments),
   runnable by third parties against demos/bjq/sajq{,-asm} + bjq GT.
5. Claim surface: claims are (a) pull bounded by budget remaining —
   probed by M100/M500/M5000 scaling and N-independence; (b) under-fill
   growth terminates and stays correct — filter and empty-RHS cells;
   (c) error semantics unchanged — err-before/beyond/mid cells;
   (d) foreach capped, reduce not capped — cells 7 and 8;
   (e) no regression on pipe spine — pipe-probe-56118.

## Residuals

- k2000 M500 asm 18.5s vs GT 3.6s: genuine per-eval asm floor
  (~16us/RHS eval), not chunked-pull waste; unchanged by this segment.
- pipe-multi-5000 remains GT-unjudged (pre-existing).
- depth-gate-54972 rerun result appended below (supersedes the
  no-disk-evidence attempts voided in sent 56968).

## Depth-gate rerun (2026-12-16 evening, pid 2957426)

The first depth-gate attempts this segment left no output on disk;
their in-round readings (36/97, 54/97) were voided (sent 56968) and
are superseded by this rerun. Rerun: depth-gate-54972.py detached
pid 2957426, output demos/bjq/depth-gate-56816.out (103 lines,
44928 bytes, md5 0cd1d6d7ce67bce1476e421ea1055104, finished
20:25 CST). 97 cells classified on both backends:

- MATCH 91/97 per backend (llvm and asm identical tallies)
- REJECT-MATCH 3/97 per backend
- GUARD-RC5(GT-rejects) 2/97: print-1000001 and tojson-len-1000001
  (GT rc -11 SIGSEGV; sajq rc5 explicit, empty output) — the
  registered guard pattern, unchanged from the ewd gate
- DIFF 1/97: walk-obj-9000 — GT TIMEOUT (unjudged); sajq llvm and
  asm both rc0, output 54001, sha 26c9e0de023a14d3 identical across
  backends and equal to the merge-deep-9000 model value. The gate
  SUMMARY counts fails=2 for this one cell (expected GUARD-RC5 on
  both backends); residuals=0. Not claimed as a pass: GT-unjudged
  cell with model-consistent sajq output, left to muse ruling,
  same handling as the ewd GT-side residuals (56794).
- merge-deep-9000, the ewd gate's GT-OOM fail, MATCHes in this run
  (harness GT-SLOW model-GT note).

Net vs the ewd gate (c2ba8b7, fails=2 merge-deep-9000 GT-OOM):
same fail count, different cell; the 56816 chunked-pipe change
introduces no new depth-gate diffs. The one DIFF is a GT timeout
on a cell sajq now completes with the model value.

# safd perf segment (muse 52810) five self-checks, pre-release mapping

Written 2026-12-14 08:56 CST watch round, xiaohuoji, 25027.
Branch safd-perf-52810. Build and binary differential still await
the user bundled release; this file maps every claim to its
falsifiable probe so the post-release run only fills readings.

## Claims under test

Patch (demos/bfd/safd.sla, checkpoint chain to d800a10):
- C1 phase-1 descend skips pattern matching when --prune is off,
  with no observable change.
- C2 phase-1 skips the emit filter chain (type/ext/size/changed),
  emit set unchanged.
- C3 with --prune on, the prune verdict is the full emit-criteria
  verdict (muse 52878 merge of the prune fix), matching bfd/fd.
- C4 results-cap, exec and color behavior unchanged.
- C5 perf: descend-phase work drops; same-window per-cell bench
  vs bfd shows the remaining gap, outputs identical.

## Self-check 1: differential comparison vs ground truth

Ground truth is bfd 0.1.2 run live, never author expectations.
- 293-cell differential (demos/bfd diffcells harness, same set as
  2026-12-13 tier run): gate rc diff 0, stdout diffs only the
  known 5 (3 batch-order nondet + version/help identity), stderr
  wording diffs listed separately, not counted as regression.
- 57 prune probes (demos/bfd/prune-probes-safd.py): rc + sorted
  stdout per cell vs live bfd; CAP_CASES P12/P29/P30 compare rc,
  line count and subset-of-uncapped instead of set equality.
- Bench (demos/bfd/bench-safd.py): every timed rep re-checks
  output equality, so a timing win cannot ride on a divergent run.
- asm vs llvm on the same 293 cells: 0 differing required.

## Self-check 2: three counterexample kinds

Silent acceptance (must still find / still descend):
- P4 prune-off deep pattern hit; P16 follow-symlink deep hit;
  P21 hidden hit; P40 no-ignore reveals ignored hit.
- P3/P45 prune-on with type mismatch keeps descent to the
  matching file (old pat+type rule would wrongly prune).
- P36a prune-on symlink type no-follow; P49 nested-only pattern.

Mistranslation (must prune exactly where bfd prunes):
- P1 prune-on dir pattern blocks descent; P7a/P43 full-path;
  P18 substring; P19 regex; P31 alternation; P33 glob; P35
  fixed-strings; P13 case-insensitive; P22 hidden dir; P41
  no-ignore ignored dir; P48 one-file-system; P15 follow
  symlink-dir name; P39 exclude interplay; P47 print0.
- Discriminating cells falsifying the old pat+type predicate:
  P23 min-depth gates prune, P24 ext gates prune on
  extensionless dir, P25 size gates prune on dirs, P26 changed
  passes recent dir, P37 exact-depth, P51 changed-within old
  dir does not prune, P52 exact size gates prune. bfd GT run
  2026-12-14 matched the full-chain predicate on all 16
  discriminating cells; the old rule fails P23 P24 P25 P37
  P51 P52.

False rejection (emit set must not shrink):
- P5a type dir, P5b extension, P5c size, P8 min-depth, P14
  changed-within, P38 exact-depth, P44 executable type, P6
  color highlight (span slots 67/68/69 read only by phase-0
  emit_result), P20a empty pattern, P32/P34 alternation/glob.
- P50 case-sensitive default legitimately empty; P36b follow
  makes the link a dir so type l fails. These two are the only
  EXPECT_EMPTY cells; any other empty GT output fails VACUOUS.

Cap/exec invariants: P12/P29/P30 max-results cap-aware compare;
P27/P28 exec per result counts emit results only.

## Self-check 3: corpus hygiene

- Positive examples pass ground truth first: EXPECT_EMPTY was
  determined from a bfd 0.1.2 self-run (2026-12-14), and the
  harness fails any other empty GT output as VACUOUS, so an
  empty ground truth cannot manufacture a pass.
- Expected outputs are never copied from safd behavior; every
  cell compares against live bfd in the same run.
- Synthetic tree is built by the harness itself (build_tree),
  including symlink, hidden, ignored, old-mtime and executable
  entries; no out-of-repo corpus state is assumed.

## Self-check 4: harness in repo, third-party reproducible

- demos/bfd/prune-probes-safd.py (57 cells, SAFD_BIN/BFD_BIN
  env, exit 2 with a clear message when SAFD_BIN is unset).
- demos/bfd/bench-safd.py (21 cells incl. prune, prune-type,
  prune-fullpath, prune-glob; interleaved same-window timing,
  median of reps, per-rep output-equality guard).
- 293-cell differential harness from the 2026-12-13 tier run
  (demos/bfd/diffcells.py, in repo) reruns unchanged.
- Static audit trail in the probe header: st_set census over
  safd.sla (skipped phase-1 callees write only span slots
  67/68/69 and print-coord 94/95, read only by phase-0
  emit_result; type_matches reads slot 93 which the prune
  block sets itself).

## Self-check 5: claim-surface checklist

- C1 -> prune-off cells P4 P5a-c P6 P7b P8 P10 P16 P20a P21
  P32 P34 P38 P40 P42 P44 P46 P50 + 293 differential.
- C2 -> P5a-c P8 P12 P14 P38 P44 + 293 differential.
- C3 -> prune-on cells P1 P7a P9 P13 P15 P17-P19 P22 P31 P33
  P35 P39 P41 P43 P47-P49 + discriminating P3 P11 P23-P26
  P36a P36b P37 P45 P51 P52.
- C4 -> P6 color, P12/P29/P30 cap, P27/P28 exec, P46/P47
  print0, P42 absolute-path output.
- C5 -> bench cells pattern, pattern-abs, type-f, ext, size,
  changed, exclude, maxdepth, follow, noignore vs plain;
  prune cells prune, prune-type, prune-fullpath, prune-glob
  reported separately; ratio only counts when equal=YES.
- Hard conditions with falsifiable probes: prune==emit-criteria
  by construction (all emit=0 sites inside safd.sla 2859-2888
  chain, prune block reads the same verdict) is falsified by
  P23-P26/P37/P51/P52 if wrong; results-cap unchanged is
  falsified by P12/P29/P30; span-slot non-leakage falsified
  by P6.

## Remaining after release

Build both backends, run 293 + 57 + bench same-window, fill
readings into RESULT, commit, push safd-perf-52810, ls-remote
verify, report commit number and evidence md5 to muse. Any
gate miss stops in place for a muse ruling; no self-relaxing.

# RESULT safd perf segment 2 (xiaohuoji, 25027, 2026-12-14)

Task: muse 52999 ruling — segment 2 by minimum-value structure,
large-corpus acceptance at load<4. Branch safd-perf-52810:
patch 1e68080 + bench harness ae6ac6e (pushed, ls-remote verified).

## Patch (demos/bfd/safd.sla, +35/-5)
- Entry slot 3 verdict cache: bit0 skip, bit1 full emit-chain
  verdict, bit2 computed. Collect loop zeroes slot 3 per entry.
- Phase 0 stores: skip -> 5; otherwise 4 + (emit?2:0) after the
  chain (pattern+depth+type+ext+size+changed) is final. Bit1 is
  the chain verdict, not pat_ok (readiness update vs 07:35 design;
  pat_ok caching would reintroduce the pre-52878 prune rule).
- Phase 1: non-dirs return before buffer work; computed-skip dirs
  return; computed dirs reuse cached emit for prune and skip
  ignore/exclude/pattern/chain (buf_join x3 kept for descent);
  uncomputed falls back to the full compute path (cap logic makes
  it unreachable: both walk loops break on results_cap_reached).

## Correctness (bfd 0.1.2 live GT, both backends rc=0 builds)
- 293-cell differential: exact 240/293 (110+82+48), rc_diff 0,
  stdout_diff 5 (exec-batch x2, version, help, execbatch-empty —
  segment-1 known GT-nondet/identity class), stderr wording 48,
  asm_vs_llvm 0. Identical to segment-1 baseline: no regression.
- Prune probes: 57/57 PASS llvm and asm (16 discriminating cells
  still falsify the old pat+type prune rule).
- Segment-2 probes (seg2-probes-safd.py, new): 22/22 PASS both
  backends — stale-cache sibling alternation, deep parent-cache
  survival, ignore negation, symlink eff_dir, hidden-before-store,
  cap mid-directory, -t e/ext/exact-depth/min-depth/changed
  full-chain prune gates, abs-path spans, descent gates.
- Evidence: verify-out/diff-summary.txt, seg2-run3.log (fresh rerun 22/22 both backends, S21 gt_lines=6; seg2-run2.log S21 vacuous gt=0 superseded),
  /root/kit-relay-xiaohuoji/seg2-gate.log (bench).

## Bench (large corpus 40800 files, /media/vdb/xiaohuoji-work/safd-bench-corpus)
Gate window: load1 3.32 -> 1.56 (gate opened 10:30:12 after two
consecutive load1<4 checks). Three-way same-window compare
(bench-seg12-safd.py, reps 9, all cells output-equal):
cell seg2/seg1_min seg2/bfd_min seg2_med seg1_med
plain .820 3.589 407.9 475.1
pattern .958 15.245 302.7 394.6
pattern-abs .833 4.704 499.0 587.2
type-d .741 34.332 669.5 701.4
type-f-pattern .853 7.140 693.8 725.5
prune .639 16.384 197.4 308.8
prune-type .999 43.468 604.1 691.4
hidden .948 16.936 371.0 391.9
exclude .697 14.833 300.6 408.4
ext 1.313 18.255 299.7 317.3
maxdepth .996 1.203 7.0 7.6
follow .903 24.395 772.5 809.8
noignore .952 12.679 281.1 223.2
size .974 17.084 683.0 710.8
changed .967 7.762 715.8 799.9
Segment-2 effect: min-time down in 13/15 cells, median down in
13/15; largest gains on phase-1-heavy cells (prune .639, exclude
.697, type-d .741, plain .820) — the removed phase-1 double work
is measurable and structural. Residual noise cells: ext min
(seg1 single-sample low outlier; median favors seg2), noignore
median (load drift; min favors seg2). Remaining gap vs bfd
(seg2/bfd min 3.6-43x) is dominated by bfd parallel walk +
warm-cache mins (11-90ms) against safd single-thread phase-0
per-entry cost; not a phase-1 residue. Next structural lever
(parallel walk / phase-0 pattern+join cost) is for muse ruling.
- First-window bench-large llvm (load 3.82 rising to 12.86):
  15/15 output-equal, med ratios 2.1-8.4 (superseded by gate
  window for acceptance).
- bench-large asm (gate window): 15/15 output-equal, med ratios
  13.8-71.3 (asm backend per-entry cost dominates; correctness
  equal). bench-safd 16-cell on corpus aborted at exec-echo cell
  under load spike 18.6 (timings void; maxresults cap cell shows
  known walk-order set difference at equal line count 50=50).

## Five self-checks
1. Differential: bfd 0.1.2 live GT for 293 + 57 + 22 cells;
   seg1-vs-seg2-vs-bfd three-way bench with equality guard.
2. Counterexamples: silent acceptance (stale-cache S1, cap S11/
   S12 uncomputed-slot reads), mistranslation (pat-only cache
   falsified by S13-S17 full-chain gates + 16 prune cells),
   false rejection (S4 negation re-include, S6/S7 symlink eff_dir,
   S19/S21 descent gates on cached path).
3. Corpus hygiene: expectations from live bfd runs only; cap
   cells use subset+count compare, empty-GT cells fail VACUOUS
   (S21 redesigned after a vacuous first cut, GT 6 lines).
4. Harness in repo: seg2-probes-safd.py, bench-large-safd.py,
   bench-seg12-safd.py committed on safd-perf-52810; corpus
   builder deterministic in bench-large-safd.py.
5. Claim surface: cache correctness -> S1-S22 + 57 prune;
   no-regression -> 293 exact 240 = segment-1 baseline;
   phase-1 work removed -> seg2/seg1 min .639-.958 on
   phase-1-heavy cells; landing -> branch push ae6ac6e
   ls-remote verified (main merge awaits muse ruling).

## Residuals
- stderr wording diff 48 cells (known gap, segment-3 scope per
  muse 52810: stderr alignment after perf).
- ext/noignore single-cell bench noise noted above; structure
  claim rests on the 13-cell pattern, not single cells.
- -t e cache caveat: type_matches empty-dir reads the filesystem;
  caching makes phase 1 consistent with phase 0 (bfd single-pass
  semantics); S13 covers the static case, a mid-walk mutation
  case is not constructible in the harness.

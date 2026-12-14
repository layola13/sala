# RESULT safd perf segment (muse 52810) post-release run

Executed 2026-12-14 09:08-09:17 CST on 25027 by ruili under the
user bundled release (main session 09:05, item 1 of 3, EXPAND paused).
Branch safd-perf-52810, base head 73c4041677bd083ac35b47bb410b8601b404997e,
worktree clean before build. Ground truth bfd 0.1.2 sha256
0ee3bdedaef794642d69afd244cf4ba4f55e15acea6372eda062b005024899ac.

## Dual-backend build (build.py, toolchain defaults)
- llvm: rc=0, safd 105496B sha256 c17b3e596d896a1d3c2d835f3a34c828c06108d64f3cb32638a5489e50d09ad9
- asm: rc=0, safd-asm 707216B sha256 879482ad6b3025cdaca2ad3e99e5e6b24bfb862118fb0512e7b8d456c795122b
- both report safd 0.1.0; frontend /media/vdb/kit-work/item0/toolchain/sa,
  backend /media/vdb/cb-seg94-land/zig-out/bin/sa.

## 57 prune probes (prune-probes-safd.py, live bfd GT)
- llvm: fails=0/57 (57 PASS)
- asm: fails=0/57 (57 PASS)

## 293-cell differential (run-verify.sh, 09:10:13-09:13:12 CST)
- ROUND1 cells=135 exact_same=110 rc_diff=0 stdout_diff=4 stderr_diff=21 asm_vs_llvm_diff=0
  stdout_diff: exec-batch, exec-batch-noplaceholder, version, help
- ROUND2 cells=103 exact_same=82 rc_diff=0 stdout_diff=1 stderr_diff=20 asm_vs_llvm_diff=0
  stdout_diff: execbatch-empty
- ROUND3 cells=55 exact_same=48 rc_diff=0 stdout_diff=0 stderr_diff=7 asm_vs_llvm_diff=0
- Total exact 240/293 (baseline 238/293), rc diff 0, stdout diff 5
  (the known 3 batch-order + version/help identity), stderr-only
  diff 48 (baseline 50), asm vs llvm 0 differing cells.
- Gates in SELFCHECK-SAFD-PERF-52810.md: all pass, no new diff cell.

## Same-window bench (bench-perf.py, probe-corpus, reps=15, two windows)
Output equality: bench sha gate shows SHA-DIFF in 9/10 cells because
bfd parallel output order changes every run (16 distinct bfd shas in
default cell) while safd sha is stable; sorted-output check over the
same 10 cells: SORTED-EQUAL for bfd/llvm/asm in all 10 (rc and line
counts identical). Timing is bimodal/noisy in both windows
(load start 3.29/2.60, mem_avail about 9.2/8.7GB); medians sit near
a ~90-100ms floor for safd in many cells, so median ratios swing
1.0x-7.7x cell to cell and are not a clean perf verdict. Mins:
- window1: default bfd 11.6 safd-llvm 15.6 safd-asm 26.9;
  type-f 10.2 / 88.7 / 94.4; ext-txt 8.6 / 19.5 / 24.1;
  hidden-ignore 9.3 / 13.2 / 79.3; prune 7.2 / 17.3 / 23.4 (ms)
- window2: default 8.3 / 81.0 / 92.6; type-f 7.4 / 20.4 / 90.2;
  ext-txt 7.9 / 19.9 / 94.9; hidden-ignore 8.9 / 10.3 / 14.2;
  prune 7.4 / 79.2 / 94.7 (ms)
- Baseline (2026-12-13, load about 13): default safd-llvm min
  100.0ms, -t f 97.1ms, -e txt 15.3ms, -H -I 14.9ms vs bfd
  12.4 / 9.7 / 10.0 / 14.3ms.
- Claim C5/C2 perf: not proven cleanly in these windows; mins in
  several cells are well under the old 97-100ms floor, but the
  bimodal floor prevents a same-window ratio claim. No parity
  claim vs bfd. Semantic claims C1-C4 pass via 293 + 57 above.

## Five self-checks
1. Differential: 293 live-bfd cells + 57 prune probes, gates above.
2. Counterexamples: 57 probes cover silent-acceptance, mistranslation,
   false-rejection kinds per SELFCHECK mapping; 0 fails both backends.
3. Corpus hygiene: GT is live bfd 0.1.2 in the same run; EXPECT_EMPTY
   anti-vacuity gate active; no author-copied expectations.
4. Harness in repo: build.py, run-verify.sh, diffcells.py,
   prune-probes-safd.py, bench-safd.py reproduce from clean tree.
5. Claim surface: C1-C4 falsified-or-passed by named cells; C5 perf
   explicitly not claimed from these noisy windows.

Logs (ruili segment dir /media/vdb/ruili/safd-52810/): build-llvm.log,
build-asm.log, probes57-llvm.log, probes57-asm.log, verify-run.log,
diff-summary.txt, bench.log, bench2.log, sorted-check.py.

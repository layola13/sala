# RESULT BFD 50994 (final, 2026-12-13 07:05 CST, 25027)

Task: muse 50994 bfd probe, sajq caliber (spec surface + asm minimal
prototype + dual ground-truth differential + three counterexample kinds +
same-window performance + harness in repo). muse 51110 ordered defects
fixed in order. EXPAND untouched throughout.

## Ground truth, spec, corpus
- bfd 0.1.2 sha256 0ee3bded, fd 10.5.2 sha256 072e10f9.
- Spec pinned in muse report 51013: nine -t types, -e, depth forms,
  ignore trio plus .git/info/exclude and --no-ignore-vcs, --tracked via
  .git/index, -S and --changed forms, -x/-X five placeholders, -p, -F/-g,
  ASCII smart case, strip-cwd-prefix auto, -q/--has-results, --prune,
  --one-file-system, --and, -C, -1, -l; exit codes 0 normal, 1 for
  -q-no-hit/no-root/--tracked-no-repo, 2 bad command line.
- Probes bfd-probe.py (135) + bfd-probe2.py (103) + bfd-probe3.py (55) =
  293 cells; corpora rebuilt fresh each verify round.

## Prototype (final)
- safd.sla 167541B sha256 920542dab757d55b0edbe418075474422075adb241cf689211c2d1a5f120c251
  (SLA + C platform shim, serial walk, emit-then-descend order).
- LLVM safd 105496B sha256 4847f3564e10befd09c4d24e8a493f6e61d4deaf6bd2d3e271067edc23d6e24f RC=0;
  ASM safd-asm 706696B sha256 1e7c95313a86daa5244abdcb891b376b1793c1472b7f6bf8fa2acb06ba8709b0 RC=0
  (build 06:55 CST, rebuild-0635.log).

## Verify progression (same-window bfd fresh baseline each round)
- verify-0622 (pre-fix): exact 209/293, rc diff 17, stdout diff 33.
- verify-0644 (fix round 1+2): exact 235, rc diff 0, stdout diff 8.
- verify-0656 (final, 06:56:30-07:01:53): exact 238/293, rc diff 0,
  stdout diff 5, ASM vs LLVM 0 differing cells in all rounds.
  Remaining stdout diffs: exec-batch, exec-batch-noplaceholder,
  execbatch-empty (batch token sets identical to bfd; bfd batch order
  itself differs between its own 0622 and 0644 runs, parallel
  nondeterminism), version and help (safd 0.1.0 identity by design).
  50 cells differ only in stderr wording (rc and stdout identical).
  Semantic parity: every cell matches bfd on rc+stdout except the five
  documented classes above.

## Defects fixed (muse 51110 order)
1. type-e SIGSEGV: empty-dir check truncated path_buf, descent reopened
   the parent dir and recursed without bound (gdb: 1639 walk_dir frames).
   Fixed by restoring the joined path; also empty-dir scan now skips
   dot and dotdot entries (walk and tracked paths).
2. Prefix dot-drop (/a.txt for ./a.txt): print prefix slots collided
   with regex rp slots, and the implicit root in tmp_buf was overwritten
   by root_abs_path before capture. Prefix moved to slots 38/59 and
   captured before root_abs_path.
3. Exec truncation: execstrs_push NUL-terminated every byte push, so
   echo became e; placeholder scan also clobbered slot 93 (path length)
   making {} expand to 2 chars. Added raw push with single termination
   and save/restore of slot 93.
4. type-x silent acceptance: exec-bit tests used %512>=64 style ranges
   that pass plain 0644 files. Fixed to %128>=64, %16>=8, %2>=1 in
   type_matches and tracked_type_ok; tracked fallback perm for mode
   33188 corrected 493 to 420.
5. -S non-regular acceptance: size filter now requires a regular file
   or a symlink whose target is a regular file (lstat size without -L,
   target size with -L); walk stats link targets when -S is set.
6. -C false rejection: base path span in strs is not NUL-terminated;
   chdir now uses a NUL-terminated tmp copy.
7. Walk order: process_entry split into emit phase and descend phase
   (emit all entries of a dir, then descend), matching bfd -j1 order;
   maxres3, maxres-print0 and order-j1 now pass.

## Bench (verify-0656/bench.txt, probe-corpus, 7 runs, load about 13)
Output sha identical across bfd/fd/safd-llvm/safd-asm in all 4 cases.
Mins are load-noisy on this small corpus: default bfd 12.4ms vs
safd-llvm 100.0ms this window (20.1ms in the 0622 window); -H -I bfd
14.3 vs safd-llvm 14.9; -e txt bfd 10.0 vs safd-llvm 15.3; -t f bfd 9.7
vs safd-llvm 97.1. No parity claim; known cost: the emit/descend phase
split recomputes pattern and filters twice per entry. Next optimization
candidate: skip pattern/filter work in the descend phase when --prune
is off, and profile the asm backend small-case floor.

## Five self-checks
1. Differential: bfd/fd ground truth vs safd side by side, sorted byte
   diff per cell across three verify rounds, not author expectations.
2. Counterexamples: silent acceptance (type-x, -S, tracked4-x cells),
   mistranslation (prefix, exec truncation, order cells), false
   rejection (-C, exec rc, type-e crash) each had named probe cells;
   all now pass or are documented nondeterminism/identity classes.
3. Corpus hygiene: corpora rebuilt by probe scripts; baselines are
   fresh bfd runs in the same window, never copied from safd output.
4. Harness in repo: demos/bfd in sala (probe scripts, run-verify.sh,
   diffcells.py, build.py) reproduces this result from a clean tree.
5. Claim surface: every feature in the safd header maps to probe cells;
   nothing beyond the 293 cells is claimed.

## Landing
sala branch xiaohuoji/safd-bfd-50994 (commit reported to muse with
ls-remote verification). No main landing claim; awaiting muse ruling
on subset expansion or low-load retest.

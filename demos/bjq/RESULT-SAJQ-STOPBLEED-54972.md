# RESULT-SAJQ-STOPBLEED-54972

Segment: sajq stopbleed (muse 54972), machine 25027, tree /media/vdb/xiaohuoji-work/sci-sajq-53354, branch sajq-seg1-53354.
Checkpoint commit 7b7ca33 (parent 81c3a46): demos/bjq/platform.c +27, platform.sai +1, sajq.sla +261/-46 (243 insertions, 46 deletions total).
Closeout finished 2026-12-15 19:59:19 CST after the 6G build gate opened 19:48:58 (MemAvailable 8291180 kB).

## What changed
- Depth guards across parse/compile/eval/print paths so deep nesting fails explicitly with the bjq-shaped error instead of crashing or silently truncating.
- Patch5 (slot117): print_value depth guard sets dedicated slot 117; array/object print loops abort only when 117 is set; depth resets at depth 0. Fixes comb-err-after truncation where a pending combinations error wrongly aborted printing of already-produced output.

## Evidence (all on 25027, dual backend llvm+asm)
- Builds: llvm RC=0 (sajq 901616 bytes, 19:51:51), asm RC=0 (sajq-asm 1989544 bytes, 19:52:17). Log /tmp/stopbleed5-closeout.log md5 4fad5541a3f9538be395834cf3b721f4.
- comb cell: combinations((1,-1)) on [1,2] -> sajq, sajq-asm and bjq all print [1][2] then rc=5 (combinations needs a count). jq prints [1][2] rc=0 (GT divergence noted, sajq follows bjq).
- depth-gate6 (depth-gate-54972.py, now committed): 87 cells, fails=0, residuals=0, DEPTH_RC=0. Output /tmp/depth-gate6-54972.out md5 c9e8a579c00b2a91f29cbec535787599.
- core probes: cells=424 fails=0 (stderr_diffs=310 are wording-only counts inside the harness, not failures).
- Main regression 15 suites all RC=0 (/tmp/regress-stopbleed5.out md5 ef4db171a163ef8d9707cfe910cecea5): verify RC0; op cells=249 bjq_fails=0; slice 89 nonmatch=0; opt match=280; recurse MATCH=118; atomic MATCH=139; qdepth MATCH=122; interp MATCH=191 SILENT=0; iftry match=256; gtprobes sajq_match=42; varsdefs 90 cells x2 backends vs-bjq-diff 0; genctrl 392 fails=0; core 424 fails=0; assign 309 fails=0; assign-extra 20 fails=0.
- Supplementary suites (/tmp/stopbleed5-supp.log md5 e7a8669edde9ccf42441c0ade80bf47d): date-accept 168/168; rc5-capacity-pin fails=0; giantnum-pin RC=0 (DIFF lines are program-name-only BIN vs sajq); multistate-fix cells=116 fails=0; envcap-scope RC=0; dedupe-gtprobes 92 runs fails=0; dedupe-seg 40 fails=0; step6 1170 fails=0; step7 360 fails=0; step7-stderr 428 fails=0; expand RC=0; date-wider 39 MATCH; vars-defs 50 cells GT-agree.
- Tier (/tmp/tier-stopbleed5.out md5 e9687dce4938c1633aef5b3c9601b8c1): 234 cells, llvm and asm both 233 MATCH + 1 fabs SILENT-ACCEPT vs bjq (bjq rejects fabs rc3, jq and sajq accept rc0; fabs landed in 54551, sajq follows jq). Backend-divergent cells: none.

## Five self-checks (Hark method)
1. Differential comparison: every probe above runs bjq (and jq where the harness pins it) as ground truth side by side with both sajq backends; verdicts come from GT output/rc, not author expectation. comb cell compared byte-for-byte across sajq/sajq-asm/bjq.
2. Counterexample hunt: silent acceptance - tier SILENT-ACCEPT count is exactly the 1 known fabs cell (jq-consistent), interp SILENT=0, depth gate includes deep-nesting cells that must reject (pattern-deep-1000, qparen-65 rc3 MATCH); mistranslation - comb-err-after regression cell found the print-guard mistranslation and patch5 fixes it, re-verified in core 424/424; false rejection - depth gate match cells at boundary depths (parse-129 etc.) plus 87-cell gate residuals=0.
3. Corpus hygiene: positive cells are GT-judged by the harnesses at run time (bjq/jq executed per cell); expected outputs are not copied from sajq behavior - the one stale oracle found (step5 fabs-reject, written before fabs landed) is reported as stale below instead of being edited into the baseline.
4. Harness in repo: depth-gate-54972.py committed with this RESULT; all other suites already live in demos/bjq in the repo and are rerunnable with python3 <suite> (tier needs bjq on PATH: PATH=/media/vdb/xiaohuoji-work/bjq-50517/bin:$PATH).
5. Claim surface: claims are (a) no crash/truncation on deep nesting - depth-gate6 87 cells; (b) pending-error printing not truncated - comb cell + core comb-err-after; (c) no regression on prior surface - 15-suite main regression + supplementary suites + tier 234. Each claim has a falsifiable probe in the sets above.

## Residuals for muse ruling
- step5 fabs-reject: 1 cell red against bjq oracle; sajq matches jq (fabs implemented, landed 54551). Probe is stale, product behavior is the landed ruling. Suggest retiring/updating that probe in a later segment; not changed here to keep this segment scoped.
- stderr_diffs counters (core 310, genctrl 234, assign 184, step6 41, step7 140) are pre-existing wording-difference tallies inside harnesses whose fails=0; no new stderr diff class was introduced by this segment (step7-stderr 428 fails=0).
- Beyond-capacity workloads still return explicit rc5 (rc5-capacity-pin fails=0 confirms the pins).

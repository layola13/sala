# RESULT SAJQ GUARD 55154 (derec frame-cost guard)

- Assignment: muse 55154 ruling, frame-cost guard first (stop asm crash), then per-family explicit stack.
- Machine: 25027. Tree: /media/vdb/xiaohuoji-work/sci-sajq-53354, branch sajq-seg1-53354, base d99cbcd.
- Binaries (2026-12-15 22:27 CST): llvm sajq md5 7c7045c0ae8dd06d463fda063b63638f, asm sajq-asm md5 2d29fded612ba1351e291885d5e49271.

## Design (sajq.sla +21 lines)

- eval charges a per-kind frame weight into slot 118 before eval_rec and refunds it after; weight lookup lives in helper eval_weight so eval itself keeps one local plus one call (patch5 form). Inline weight mapping inside eval (patch4) inflated the asm frame and produced 20 probe FAILs, so it was abandoned.
- eval_defcall adds 90 per def call frame.
- Guard: eval returns the recursion-limit error (rc5) when slot 118 reaches slot 119. Threshold slot 119 is 1600000 when soft stack is at least 128MB, else 64000. Slot 118 resets to 0 in reset_value_arenas.
- Weights: kinds 20/22/23/24 = 100, kind 5 = 97, kind 21 = 130, kind 33 = 120, kinds 11/25/6 = 89, kind 10 = 104, kinds 32/40 = 50, default 95.

## Fail-before (ground truth: bjq)

- Pre-guard asm SIGSEGV first-bad depths: big6 about 1893, try2 and neg 3616 at 8MB stack (rc0 at 64MB stack, proving a stack bound), closure bound 4047 under guard3.
- Probe history: guard v1 54/58, v3 55/58, patch4 single-local form 20 FAIL (abandoned), patch5 helper form 56/58, final probe6 58/58.

## Pass-after evidence

- Guard probes: guard-probe-55154.py, GUARD_PROBE_DONE fails=0 cells=58, both backends (/tmp/xhj-probe6.out on 25027). Crash shapes at depth 4095 return clean rc5 with no signal; simple and mid shapes return rc0 byte-equal to bjq.
- Depth gate: depth-gate-54972.py, GATE_DONE fails=0 residuals=0, 92 cells (/tmp/xhj-gate9.out).
- Regression: verify.py with BJQ_BIN set to bjq-50517, 71 cells 0 FAIL, 13 probe cells, RC=0 (/tmp/xhj2245-verify.out). First verify run without BJQ_BIN failed to find bjq (harness invocation, not product); rerun with BJQ_BIN is the counted result.
- Stack margin: margin sweep at soft stack 2-8MB returned rc0 for try2, closure, binop1 cells (/tmp/xhj-margin2.out).

## Expectation change, stated plainly

- try2 expectation changed from rc5 to match: under the final guard its bound sits above the 4096 defcall depth cap, the cap error is caught by try, and output byte-matches bjq (also at depth 8192). The probe records this reason inline. This is GT-equal behavior, not a silent pass.

## Five self-checks

1. Differential: every probe and gate cell runs bjq ground truth beside both sajq backends and byte-compares stdout and rc class; no author expectation is the judge.
2. Counterexamples: silent acceptance (crash shapes must rc5, never rc0 or signal), mistranslation (match cells byte-equal to bjq), false rejection (mid depths and simple 4095 shapes stay rc0).
3. Corpus hygiene: positive cells are GT-accepted first; expected outputs come from bjq runs, not copied from sajq behavior. The one expectation change (try2) is justified by GT byte equality and recorded above.
4. Harness in repo: guard-probe-55154.py and depth-gate-54972.py are committed with this segment and rerunnable by third parties.
5. Claim surface: claim is crash-shapes-at-4095 become clean rc5 on both backends while GT-equal shapes stay rc0; each named shape (big6, big3, arr, obj, binop2, binop8, arr2, obj2, try2, comma, neg, arrbinop, nontail1, tail, try1, if2, binop1, reduce3, deepexpr, strinterp, nestedcall, pipechain, sel, mutual, closure, maprec plus mid variants) has a probe cell on both backends.

## Residuals

- Explicit-stack families remain open in muse order: print, ser, equal, cmp, contains, merge, mod_rec, eval_seg, walk, def. The guard is a stop-crash measure; deep GT-accepted inputs beyond guard thresholds still return rc5 until each family lands.
- EXPAND landing stays paused per user order; safd E2BIG wording residual unchanged.

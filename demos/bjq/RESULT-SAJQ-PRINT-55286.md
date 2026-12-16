# RESULT SAJQ PRINT 55286 (derec print-family explicit stack)

- Assignment: muse 55286, print family explicit stack (first family after the 55154 frame-cost guard, in muse order print, ser, equal, cmp, contains, merge, mod_rec, eval_seg, walk, def).
- Machine: 25027. Tree: /media/vdb/xiaohuoji-work/sci-sajq-53354, branch sajq-seg1-53354, base 0871294.
- Binaries (2026-12-15 23:24 CST): llvm sajq md5 a5179d99b89e86f05c0e78420610e935, asm sajq-asm md5 b3007a4edfcb4f17a05da0c1ab043a9e. sajq.sla md5 f8a09d6feb8cca377f7555c6a1cbb08e.

## Design (sajq.sla, +174/-120 with gate)

- print_value split into print_scalar (leaf kinds) and print_enter (container entry); container traversal runs on an explicit stack with frames on scratch, top frame base in slot 120 (u64 max = empty). No native recursion in the print path.
- Print capacity slot 104 raised from 30000/1200 (stack-size branches) to 1000000 on both branches. Depth at or beyond 1000000 sets the print abort flag (slot 117) and returns the recursion-limit error (rc5).
- value_depth_over (print pre-check) rewritten iterative with an explicit stack. This was a real defect found during this segment: after slot 104 rose to 1000000, asm deep print SIGSEGVed at depth about 262144 because the pre-check itself still recursed natively (crash address at stack bottom, disassembly in value_depth_over). After the iterative rewrite, asm prints depth 1000000 normally and 1000001 returns clean rc5.

## Fail-before (ground truth: bjq)

- Pre-segment print cells at depth 30001 and 50000 returned GUARD-RC5 while bjq accepts and prints (gate 55154 recorded them as guard cells).
- asm deep print crashed (SIGSEGV) once capacity exceeded native stack, as above.
- GT fact: bjq itself crashes printing array depth about 700000 (600000 prints normally). Cells beyond GT crash depth cannot be GT byte-compared and are judged by cross-backend agreement plus the capacity guard, stated per cell below.

## Pass-after evidence

- Print probes: print-probe-55286.py, PRINT_PROBE_DONE fails=0, 22 cells (/tmp/print-probe-55286.out). arr-c 30001/50000/200000/600000 byte-equal to bjq; arr-c-1000000 sajq both backends rc0 and byte-agree (GT crashes at this depth); arr-c-1000001-cap both backends rc5; obj-c-10000 and obj2-c-5000 (both sort orders) byte-equal to bjq; obj-c-300000 and obj2-S-c-100000 cross-backend byte-agree; mix 10000 GT-equal, mix 50000 cross-backend; arr-pretty-20000, obj-pretty-2000, leaf-c-40000, wide-40000, wide-deep-50x2000, try-print-50000, comb-err-after, empty-containers, scalar-root all ok.
- Depth gate: depth-gate-54972.py, GATE_DONE fails=0 residuals=0, 94 cells (/tmp/gate9-print.out). Print cells: print-100..print-200000 MATCH both backends, print-1000001 GUARD-RC5 (GT-rejects), print-pretty-1000/2000 MATCH, print-obj-1000/2000/10000 MATCH, nest-print-in-try MATCH. All non-print families unchanged (ser/equal/cmp/contains/walk cells keep their 55154 guard classes).
- Regression: verify 71 cells 0 FAIL, 13 probe cells, VERIFY_RC=0 (/tmp/verify-print.out).
- Builds: dual-backend (llvm and asm) build RC=0 on 25027.

## Expectation changes, stated plainly

- Gate print-30001 and print-50000 changed guard to match: bjq accepts and prints these depths, and sajq now byte-matches bjq there. GT-equal behavior, not a silent pass.
- Gate nest-print-in-try changed guard to match for the same reason (depth 31000 now prints, byte-equal).
- Gate print-obj-50000 (guard) replaced by print-obj-10000 (match): bjq object construction via reduce is extremely slow at these depths (the 200000-object GT build ran about 55 minutes in this gate), so the gate keeps a GT-compared object cell at 10000 and deep object printing is covered by the probe cross-backend cells obj-c-300000 and obj2-S-c-100000 plus GT-equal obj cells at 10000/5000. The removed cell asserted only the old guard rc5, which this segment intentionally retires.

## Five self-checks

1. Differential: probe and gate cells run bjq ground truth beside both sajq backends and byte-compare stdout and rc class wherever GT completes; cells beyond GT crash depth (arr 1000000, obj 300000, obj2 100000, mix 50000) are explicitly marked cross-backend in the probe and are not claimed as GT-equal.
2. Counterexamples: silent acceptance (depth 1000001 must rc5 on both backends, never rc0 or signal; comb-err-after checks error-after-output ordering), mistranslation (match cells byte-equal to bjq, including pretty and sorted-object forms), false rejection (30001/50000/200000 and try-wrapped 31000/50000 now rc0 GT-equal instead of the old rc5).
3. Corpus hygiene: positive cells are GT-accepted first; expected outputs come from bjq runs, not copied from sajq. The three expectation changes above are each justified by GT byte equality or by the stated GT-cost limit, recorded here.
4. Harness in repo: print-probe-55286.py and depth-gate-54972.py are committed with this segment and rerunnable by third parties.
5. Claim surface: claim is print family runs on an explicit stack to depth 1000000 with clean rc5 beyond, on both backends. Each surface has a probe: compact array, pretty array, object both sort orders, mixed containers, leaf-wide and wide-deep shapes, try-wrapped print, error-after-output, empty containers, scalar root, and the 1000001 capacity guard.

## Residuals

- Explicit-stack families remain open in muse order: ser, equal, cmp, contains, merge, mod_rec, eval_seg, walk, def. Their deep GT-accepted inputs still return rc5 under the 55154 guard until each family lands.
- Print capacity is 1000000; deeper values return explicit rc5 (no silent truncation, no crash) on both backends.
- Array depths above about 600000 cannot be GT byte-compared because bjq crashes there; sajq correctness at 1000000 rests on dual-backend byte agreement plus the GT-equal ladder up to 600000.

# RESULT-SAJQ-EWD-56118 — sajq explicit-stack de-recursion (muse 56118)

Machine: 25027. Tree: /media/vdb/xiaohuoji-work/sci-sajq-53354, branch sajq-seg1-53354, demos/bjq.
Segment head before this RESULT: d2fbb9a (obj frame checkpoint, pushed, ls-remote verified).

## What landed in this segment (all dual-backend, build rc=0, cb-seg94-land sa)

- eval_seg a19c0fa; walk bef7d07 (32 probes green); pipe 3a858bd (spine frame machine, pipe-probe 26 cells 24 MATCH).
- def trampoline 3962b57: explicit-stack def/closure frame machine, GT live-frame billing (cap 4096, closure arg 1 frame, try/bind free). Boundary re-pin 21 forms: tail/nontail/dollar/arr/big6/try-tail 4095, param 2047, apply 1365, closure-arg-expr 4094.
- binop frame 77dbfa8: eval_binop as cont tag 11 drive_binop; bind-arith boundary 2748 -> 4095 exact both backends.
- obj frame d2fbb9a: build_obj as cont tags 12/13 (drive_obj + drive_obj_pair); obj-wrap boundary 4019 -> 4095 exact both backends.

## Final readings (2026-12-16 15:36-16:04 CST, 27)

- depth-gate 97 cells (depth-gate-54972.py, live bjq GT differential, both backends): backend-cell classes MATCH 182, REJECT-MATCH 6, GUARD-RC5 4, DIFF 2. GATE_DONE fails=2 residuals=0, both fails are merge-deep-9000 (below). Old GUARD false-reject cells walk-9000, walk-obj-9000, pathchain-9000, update-path-4000, nest-pipe cells now MATCH. Evidence: /tmp/obj-depthgate.out on 27 (copied to /root/kit-relay-xiaohuoji/ewd-56118-obj-depthgate.out).
- def-probe 38 cells: 37 ok, sole fail defpipe20000-tail GT-CRASH-unjudged (gt_rc -11 SIGSEGV). Evidence: /tmp/obj-defprobe.out (copied to /root/kit-relay-xiaohuoji/ewd-56118-obj-defprobe.out).
- boundary2 21 forms fails=[] (/tmp/obj-boundary2.out); obj-probe 40 semantic cells fails=0 plus obj-key/two-pair/nested-wrap boundaries all 4095 MATCH; verify 71 cells 0 FAIL (/tmp/obj-verify2.out).
- merge-deep-9000 isolated GT rerun: GT killed SIGKILL after 563.5s, maxrss 12532 MB (OOM on this 15G machine, avail 12G at launch); sajq llvm and asm both rc0 out 54001 sha 26c9e0de023a14d3, equal to the gate GT_SLOW_MODEL expectation 54001. Evidence: /tmp/merge9000-gt.out, script /tmp/merge9000-gt.py (copied to /root/kit-relay-xiaohuoji/).

## Hark five self-checks

1. Differential comparison: depth-gate runs live bjq GT side by side with both sajq backends, byte-level rc/stdout/stderr-normalized classes; no author expectation used as judge except the documented GT_SLOW_MODEL cells, each now backed by isolated GT evidence (walk-obj-9000 GT rc0 130s; merge-deep-9000 GT OOM above).
2. Counterexample hunt: silent acceptance — def boundaries pinned at 4095 accept / 4096 rc5 on tail, nontail, param 2047, apply 1365 forms; mistranslation — verify 71 cells 0 FAIL, obj-probe 40 cells fails=0, def-probe 37/38 MATCH; false rejection — every former GUARD false-reject cell re-probed in the 97-cell gate and now MATCH, boundary2 21 forms fails=[].
3. Corpus hygiene: positive cells are GT-judged live in the gate run; expected outputs are not copied from sajq behavior (GT_SLOW_MODEL values predate this segment and the two slow cells were independently re-run against GT).
4. Harness in repo: depth-gate-54972.py, def-probe-56118.py, walk-probe-56118.py, pipe-probe-56118.py, obj-probe-56118.py all live in demos/bjq on sajq-seg1-53354 and rerun as-is.
5. Claim surface: each claimed frame family carries a falsifiable probe — eval/walk (walk-probe + gate walk cells), pipe (pipe-probe 26), def (def-probe 38 + boundary2 21), binop (bind-arith boundary 4095), obj (obj-probe 40 + obj boundaries 4095).

## Residuals submitted for muse ruling (not claimed as pass)

- defpipe20000-tail: GT SIGSEGV (gt_rc -11), sajq unjudged on this cell.
- merge-deep-9000: GT OOM-killed at 563.5s / 12.5GB maxrss; sajq output equals model expectation 54001 but no live GT completion exists on 27.
- print-1000001 / tojson-len-1000001: GT SIGSEGV, sajq clean rc5 (GUARD-RC5 class).
- pipe multi-5000: GT-unjudged (anchor multi-12/16/20 rc5 MATCH); limit-chunked asm output identical to GT but 98.0s vs GT 1.17s (perf residual, llvm 9.3s).

## Ask

Rule on the four residuals above and on landing sajq-seg1-53354 head (this RESULT commit on top of d2fbb9a) toward main, or name the next segment. No main push made by xiaohuoji.

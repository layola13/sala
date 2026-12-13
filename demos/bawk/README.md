# saawk — SA-language clone of bawk 0.1.1

Checkpoint state (2026-12-13 17:49 CST, machine 25027):

- Both backends build: `saawk` (LLVM, 373960 bytes) and `saawk-asm`
  (asm, 890672 bytes) from `saawk.sla` (8009 lines) + `platform.c`.
- Differential vs bawk 0.1.1 ground truth (`verify.py`, corpus
  `corpus/gt-all.json`, 883 recorded cases + EXTRA counterexample
  probes, 1014 total, byte-exact rc/stdout/stderr/side files, GT
  re-run live as oracle):
  - diff2 (16:40 binaries): llvm 899/1014, asm 897/1014
  - diff3 (17:49 binaries): llvm 986/1014, asm 986/1014
  - Remaining 28 fails: 26 mistranslation, 1 silent-acceptance
    (X-syn-bad-printf-args), 1 false-rejection (X-in-list).
    Clusters: srand seed<=0 (y-srand-wrap0, y-srand-negfrac,
    u-srand0-seq; recovered 31-word state in
    notes/saawk-seedle0-embed.txt, not yet embedded), printf %s
    CONVFMT/OFMT (x3-s-printf-s-1e20, x3c-printf-s-numfmt,
    y-ofmt-printf-s, X-printf-s-convfmt), printf %c (y-pc-big,
    u-pc1, u-pc2, u-pc4, z-printf0), sub & POSIX
    (x3-re-sub-amp-esc-posix, x3b-sub-amp-posix2, x3c-sub-bs-posix),
    ARGV (x3-f-argc-argv, X-argv-operands), array order
    (X-arr-order, X-arr-order-num, p-array), eval order
    (X-eval-order, X-compound-order), q-negzero, v-field-uninit,
    X-field-assign-str, X-re-collating.

## Build

    python3 build.py llvm   # -> ./saawk
    python3 build.py asm    # -> ./saawk-asm

Toolchain: SLA frontend `sa` (SA_SLA env, default
/media/vdb/kit-work/item0/toolchain/sa on 25027), native backend
`sa` (SA_NATIVE env; on 25027 use
/media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa — the older
/media/vdb/cb-seg94-land backend is gone). `build.py` mirrors the
sala demos build: SLA -> SA text, export marking, backend, C shim.

## Verify

    python3 verify.py --jobs 4 --report diff.json

Requires the bawk 0.1.1 ground-truth binary (default
`../bin/bawk` relative to this directory's parent layout on 25027;
override with `--gt PATH`). The GT binary is Blood's reference
implementation and is not redistributed here; the recorded corpus
and probe scripts under `corpus/` reproduce every case input.

## Notes

- SLA branch-type rule found 2026-12-13: an if/else whose branches
  end with different statement kinds (call vs if-statement) fails
  frontend type checking (if expression branch type mismatch);
  branch tails were aligned in pf_scan_spec and class_add_range.
- SLA codegen scope rule: `let` declared inside if-branches and
  released at the merge fails backend verification
  (UnknownRegister); declarations used across branches are hoisted
  (fmt_with_format dst/n).
- Semantic ground truth: notes/PROBE10-NOTES.txt (962 probes),
  notes/gt-probes-patch3-SUMMARY.md (265 ambiguity probes),
  notes/RESULT-RNG-RECOVERY.md (srand seed<=0 state recovery).

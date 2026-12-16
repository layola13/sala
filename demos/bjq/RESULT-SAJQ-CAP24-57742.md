# RESULT-SAJQ-CAP24-57742 — radix cap 17..24 per muse 57742 re-ruling b

Machine 25027, tree /media/vdb/xiaohuoji-work/sci-sajq-53354, demos/bjq,
branch sajq-seg1-53354 (base checkpoint 0a0a7c4).

## Change

One condition in sajq.sla sort_pair_idx plus its comment:
`pc >= 512 && lmax <= 64 && lmax > 16` -> `pc >= 512 && lmax <= 24 && lmax > 16`.
Radix now engages only for 17..24-byte longest keys; lmax >= 25 takes the
57385 merge path. Binaries: sajq md5 908d2962, sajq-asm md5 4c505255.
Cap64 asm preserved as sajq-asm-v3cap64-57742.

## Correctness gates (all green, differential vs bjq ground truth)

- probes-57643: 68/68 (TOTAL 68 FAILS 0)
- probes-57643-boundary: 31/31
- probes-57541: 78/78
- probes-57385: 162/162
- keys-probe-57215: 37/37
- verify.py: 71 cells, 0 FAIL (both backends)
- bench-57541 eight cells: out_eq True on all 8
  (identity 1.3032s asm, add 0.9930, map-select 9.8898, sort-arr 11.6907,
  keys-obj50k 0.9083, tojson-deep 0.0140, str-ops 0.2955, groupby 37.6961;
  box load ~27 during the window, absolute times inflated)

## Same-window cp confirm (min-of-11 rotated, sha equality required)

prev = sajq-asm-prev-57541 (57385 merge build), v3 = this cap24 build.
Window 1 (load ~27):

| cell | prev | cap24 | cap24/prev | out_eq |
|---|---|---|---|---|
| cp32-num | 2.4187 | 1.9140 | 0.791 | True |
| cp32-shuf | 2.9806 | 3.4851 | 1.169 | True |
| cp60-shuf | 3.7174 | 4.4889 | 1.208 | True |
| cp17-shuf | 1.4034 | 1.6069 | 1.145 | True |
| len24-shuf | 2.3038 | 2.5010 | 1.086 | True |

Reading: under this window's heavy load the cap24 build runs slower than
the prev build on every shuffled cell, including cp32/cp60 which now take
the merge path in both builds — so the gap is a build/window effect, not
the radix path. The cap64 window (57643) measured cp17-shuf 0.827 and
len24 1.023 for radix; window 1 here does not reproduce a radix win at
17..24. No perf-win claim is made for this segment; the cap removes radix
from the cells where it demonstrably lost (cp32 1.177, cp60 1.436 at
cap64) and keeps it only where two earlier windows showed wins or parity.
Window 2 readings appended below when complete.

## Hark five self-checks

1. Differential: every gate above compares byte output and rc against bjq
   ground truth on the same inputs; no author expectation used as judge.
2. Counterexamples: silent acceptance — boundary probes straddle pc
   511/512 and lmax 16/17/24/25/64/65, all output-equal to bjq;
   mistranslation — eight-cell bench sha/out_eq all True plus cp sha
   equality in both windows; false rejection — verify 71 cells 0 FAIL
   includes rc comparison, no cell rejected that bjq accepts.
3. Corpus hygiene: probe expectations come from bjq runs in the same
   scripts, not copied from sajq behavior.
4. Harness in repo: probes-57643.py, probes-57643-boundary.py,
   probes-57541.py, probes-57385.py, keys-probe-57215.py, verify.py,
   bench-57541.py, cp-confirm-57643.py all live in demos/bjq and rerun
   with `python3 <script>` after `python3 build.py asm|llvm`
   (SA_SLA/SA_NATIVE=/media/vdb/cb-seg94-land/zig-out/bin/sa).
5. Claim surface: claimed surface is "radix only pc>=512 and
   17<=lmax<=24, outputs unchanged" — boundary probes at lmax 24/25
   falsify engagement errors, full probe suites falsify output changes.

## Residuals

- Perf: shuffled-cell gap vs prev build (1.09-1.21) unresolved between
  build-layout cost and window load; registered, not claimed away.
- cp32-num radix win (0.699 at cap64) is given up by the cap, as ruled.

## Window 2 (load ~20-22)

| cell | prev | cap24 | cap24/prev | out_eq |
|---|---|---|---|---|
| cp32-num | 2.4094 | 1.6858 | 0.700 | True |
| cp32-shuf | 3.6717 | 2.5054 | 0.682 | True |
| cp60-shuf | 4.0091 | 4.0230 | 1.003 | True |
| cp17-shuf | 1.4067 | 1.5073 | 1.071 | True |
| len24-shuf | 2.1859 | 1.8874 | 0.863 | True |

Two-window read: cap24/prev ranges cp32-num 0.70-0.79, cp32-shuf
0.68-1.17, cp60-shuf 1.00-1.21, cp17-shuf 1.07-1.15, len24-shuf
0.86-1.09. Windows disagree on shuffled cells under load 20-27;
no perf-win claim. Correctness is the landed claim: outputs
byte-equal to bjq on every gate and both confirm windows.

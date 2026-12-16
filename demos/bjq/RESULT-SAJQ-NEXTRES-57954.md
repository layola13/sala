# RESULT-SAJQ-NEXTRES-57954: asm next residual pricing (muse 57954 segment 2)

Machine 25027, branch sajq-seg1-53354 base 5371ca4 (segment 1 cp32-num CPU window).
Harness demos/bjq/price-57954-nextres.py, log demos/bjq/price-57954-nextres.log md5 40699c53719bf12f51705cf6ec77c930.
Binaries: landed sajq-asm (57385 candidates 1+2+3 + radix cap 17..24), sajq llvm, bjq GT.
Grid: n in {50000,100000} x order {numorder, lexsorted, shuffled, commonprefix} x
queries {length, keys_unsorted|length, keys|length, keys}, 4 reps interleaved (rep0 warmup),
min+median reported, sha256[:12] vs bjq per cell. Perf: cycles record 15x keys|length 100k
shuffled + commonprefix on sajq-asm.

## Correctness (differential vs bjq)

All 96 timing cells eq=True: asm/llvm/bjq stdout sha identical per cell. No silent
acceptance, no output diff observed in this grid. Pricing only; no code change.

## Measurement conditions (read before the numbers)

load1 rose 11.1 -> 37.0 across the grid; available memory about 1.0G, swap full.
Min-of-3 interleaved reps damp load but do not remove it. Four-segment decomp is by
min-subtraction (parse=length, build=unsorted-length, sort=keyslen-unsorted,
print=keys-keyslen); several build/print segments come out negative (e.g. llvm 100k
numorder build=-0.0919, asm 100k shuffled print=-2.1065), which prices the decomp
noise floor: sort_share and cross-binary ratios are directional, small segments are
not individually trustworthy. Kernel share in perf (smp_call/spin/page-mgmt about
13% shuffled, 8% commonprefix) is memory-pressure noise, not sajq code.

## Decomp readings (min, seconds; sort_share of keys|length)

100k asm: numorder parse .6884 sort .4076 share 31.5%; lexsorted parse 1.0086 sort 1.4932
share 57.3%; shuffled parse .9102 sort 3.5949 share 81.4%; commonprefix parse 2.3902
sort 5.9664 share 70.4%.
100k ratios asm/llvm: parse 3.32 / 9.48 / 2.23 / 2.43 (numorder/lexsorted/shuffled/
commonprefix); sort 42.31 / 4.77 / 6.25 / 4.05. The numorder sort ratio 42.31 rests on
llvm sort=.0096 with build=-0.0919: that cell is decomp noise, not a 42x sort gap;
bjq numorder sort=.0888 (share 22.6%) is the sane anchor there.
keys|length asm/bjq: 50k 7.46 / 5.85 / 3.74 / 5.24; 100k 3.28 / 5.13 / 3.41 / 2.57.
Parse floor absolute (100k length): asm .69-2.39 vs llvm .11-.98 vs bjq .20-.60;
asm parse is 21% (shuffled) to 39% (lexsorted) of its own keys|length time.

## Perf profile (sajq-asm, keys|length 100k, cycles)

Shuffled: sort_pair_idx cluster about 26.0% (THEN_3725 11.95 + THEN_3731 9.13 +
THEN_3728 1.16 + THEN_3722 1.11 + THEN_3713 .72 + THEN_3697 .67 + WHILE_HEAD .68 +
MERGE .56), ld64 7.63%, st_get 1.31, sd64 1.29, node_new 1.23, scratch_push 2.14.
Commonprefix: str_cmp_span cluster about 43.0% (WHILE_BODY_3515 29.11 + WHILE_HEAD
4.33 + MERGE_3520 3.69 + MERGE_3523 3.59 + ENTRY 1.04 + THEN_3518 .74 + THEN_3521 .51),
sort_pair_idx about 13.4%, ld64 3.24%, decode_run 1.78.
Against 57326 pricing (sort cluster 70.55%: ld64 26.01, str_cmp_span 15.36,
sort_pair_idx 14.04): ld64 collapsed after candidates 1+2+3; the residual moved to
str_cmp_span on long common prefix (prefix-u64 decides only the first 8 bytes;
commonprefix lmax about 38 takes merge under cap24, so compares walk the span)
and to the merge inner loop itself on shuffled short keys.

## Candidate pricing (ceilings, for muse ruling; nothing implemented)

Candidate 4 presorted early-exit: lexsorted 100k asm sort=1.4932 (57.3% of
keys|length 2.6075) while bjq sort=.0150 (2.9%) and llvm sort=.3130. bjq pays
near-zero sort on lexsorted and numorder (.0888), i.e. GT-side sortedness is
exploited or its store order makes sort trivial. Ceiling for asm: removing most
of the 1.49s sort segment takes lexsorted keys|length 2.61 -> about 1.1-1.3,
asm/bjq 5.13 -> about 2.1-2.6. Cleanest ceiling of the four; needs a sortedness
probe per run (adjacent-pair scan fused with dedupe) and a falsifiable probe set
(near-sorted with one inversion, reverse-sorted, equal-run boundaries).

Parse floor (node/allocation path): parse_asm/llvm 2.23-9.48 at 100k; parse is
21-39% of asm keys|length. Perf shows parse cost diffuse (node_new, scratch_push,
st_get, decode_run, parse_object each 0.7-2.2%), no single hot symbol: ceiling is
real but spread over the build path; expect incremental gains, price as second.

Candidate 5 small-run insertion: shuffled sort_pair_idx 26.0% + ld64 7.63% is the
merge inner loop on short keys (lmax<=16, merge path). Insertion finish for short
runs cuts comparisons/moves only in the run tail; ceiling bounded well under the
81.4% sort share. Price as third: measurable, narrower than candidate 4.

Order-sensitive radix gate: commonprefix str_cmp_span 43.0% of cycles is the
compare cost radix would replace, but 57858/57954 priced cap64 radix as a real
cost on shuffled long prefix (CPU 1.184) and a real win on numorder (CPU 0.853,
sign 1/15). This probe commonprefix is shuffled, so an unconditional cap raise
loses here. A gate that samples presortedness and admits radix to lmax 64 only on
near-sorted/numorder-like input keeps the numorder win and avoids the shuffled
loss; win zone is narrow (long-prefix near-sorted objects). Price as fourth.

Recommended order for ruling: 4 presorted early-exit > parse-floor node path >
5 small-run insertion > order-sensitive radix gate.

## Residuals registered

(1) Decomp noise under load 11-37 with about 1G available: negative build/print
segments; ratios directional. Any implementation segment must re-price with
paired CPU windows (57954 segment 1 method) before claiming a win.
(2) llvm 100k numorder sort segment (.0096) is decomp noise; not used as anchor.
(3) Kernel perf share inflated by memory pressure; user-space cluster shares are
the pricing basis.
(4) No code change in this segment; ceilings are priced, not claimed.

## Hark five self-checks

(1) Differential: bjq GT sha per cell, 96/96 eq=True, author's expectation not used.
(2) Counterexample kinds: silent acceptance - sha equality would expose output
divergence, none seen; mistranslation - same sha check covers output bytes;
false rejection - rc/sha cells all produced GT-equal output, no cell dropped.
Pricing probes only; implementation segment needs its own probe list per kind.
(3) Corpus hygiene: inputs generated by harness seed 57954, expected output is
bjq live output per cell, nothing copied from current sajq behavior.
(4) Harness in repo: price-57954-nextres.py + log committed on sajq-seg1-53354.
(5) Claim surface: claims are ceilings per candidate, each tied to a named cell
or perf cluster above; no perf-win claim made for unimplemented candidates.

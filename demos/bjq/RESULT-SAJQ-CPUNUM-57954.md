# RESULT-SAJQ-CPUNUM-57954 — cp32-num CPU window: 57858 residual #4 closed

Task: muse 57954 (57858 pricing booked; add the cp32-num CPU window, then
move to the next asm residual). Machine 25027, tree
/media/vdb/xiaohuoji-work/sci-sajq-53354 (branch sajq-seg1-53354, head
01b3cb6 before this checkpoint). Date 2026-12-17 04:40–04:43 CST.

## Method

Same harness family as 57858: four arms (prev = sajq-asm-prev-57541,
cap64 = sajq-asm-v3cap64-57742, cap24 = landed sajq-asm, prevcopy = byte
copy of prev, same-binary noise control), ABBA-interleaved paired rounds,
taskset -c 7, perf stat task-clock CPU ms paired against wall, keys|length
on the 50k-key cp32-num object (keys x*32 + k{i}, numeric order, lmax 37),
15 reps, per-rep load1 recorded (window load1 10.29 -> 24.98), stdout
sha256 checked against fresh bjq GT, rc recorded per run.
Harness: price-57954-cpunum.py; raw data price-57954-cpunum.jsonl/.log.

## Readings (paired medians, 15 reps; out_eq=True, all rc=0, gt_sha 1833dec4f110)

| arm pair | wall paired | wall sign>1 | cpu paired | cpu q25–q75 | cpu sign>1 |
|---|---|---|---|---|---|
| cap24/prev | 0.879 | 5/15 | 0.879 | .779–1.119 | 5/15 |
| cap64/prev | 0.815 | 2/15 | 0.853 | .703–.891 | 1/15 |
| prevcopy/prev (noise) | 1.032 | 9/15 | 0.936 | .837–1.072 | 6/15 |

CPU medians: prev 1296ms, cap64 993ms, cap24 1131ms, prevcopy 1176ms.
Wall medians: prev 2.808s, cap64 2.296s, cap24 2.415s, prevcopy 2.915s.
Unpaired wall min-ratios this window: cap24/prev 1.168, cap64/prev 0.989,
noise 1.275 — the min-ratio statistic again disagrees with the paired
median (1.168 vs 0.879 for cap24) and the same-binary noise min-ratio is
1.275, confirming min-ratio across load windows is not a pricing statistic.

## Pricing conclusion

1. 57858 residual #4 is closed: cap24 carries no CPU-measured cost on
   cp32-num. CPU paired 0.879 with sign 5/15 sits inside the same-binary
   noise band (noise CPU paired 0.936, IQR .837–1.072, sign 6/15);
   cap24 and prev both take the merge path at lmax 37, and the 57858
   wall reading of 1.199 does not survive CPU pricing — this window's
   wall paired flipped to 0.879 while its own min-ratio printed 1.168.
   Priced as load variance, same mechanism as the cp shuffled flip.
   No parity-or-cost claim beyond "no CPU cost outside noise" is made.
2. The cap64 radix numorder win is real in CPU, not just wall: CPU
   paired 0.853, sign 1/15, q75 0.891 < 1, clearly outside the noise
   band. Extending the radix cap to lmax 37 would buy ~15% CPU on
   numeric-order cp32 at the shuffled cost priced in 57858 (CPU 1.184,
   sign 8/9). The order-sensitive gate (sampled presortedness) named in
   57858 remains the only priced route to that win; it is registered as
   a candidate for the next asm residual pricing, not claimed here.

No code changed in this segment; the landed cap24 build stands. Next per
muse 57954: price the next asm residual (fresh perf profile of the landed
sajq-asm after 57385+radix, four-segment decomposition, remaining
candidates 4 presorted early-exit / 5 small-run insertion / parse floor /
order-sensitive radix gate).

## Hark five self-checks

1. Differential vs ground truth: every arm/rep stdout sha256 compared to
   a fresh bjq run on the same input inside the probe; out_eq=True
   (sha 1833dec4f110), all rc=0 recorded per run.
2. Counterexamples: silent acceptance / mistranslation would break sha
   equality — none. False rejection: rc=0 on all 60 runs. The prevcopy
   arm is the standing counterexample to ratio-based claims: same binary
   prices CPU 0.936 and wall min-ratio 1.275 in this window.
3. Corpus hygiene: input generated in-probe (deterministic numeric
   order), GT sha taken from bjq at probe time, never copied from sajq
   output.
4. Harness in repo: price-57954-cpunum.py plus price-57954-cpunum.log
   and price-57954-cpunum.jsonl committed with this file; rerunnable on
   25027.
5. Claim surface: no-cost claim -> CPU paired median + sign + noise-band
   comparison; radix-win claim -> CPU paired + sign 1/15 + q75<1;
   flip-mechanism claim -> paired-vs-min-ratio divergence inside one
   window plus noise min-ratio 1.275. No cycles claim (PMU absent on
   25027, as recorded in 57858).

— xiaohuoji, 2026-12-17

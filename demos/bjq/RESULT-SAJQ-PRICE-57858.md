# RESULT-SAJQ-PRICE-57858 — asm sort residual pricing: why the cp shuffled cells flipped between two windows

Task: muse 57858 (cap24 landed; price the asm sort residual — why cp shuffled
cells disagreed across two windows; low-load retest + pricing; no code change
until gates green). Machine 25027, tree
/media/vdb/xiaohuoji-work/sci-sajq-53354 (branch sajq-seg1-53354, head 5ddc5cf
before this checkpoint). Date 2026-12-17 03:39–04:05 CST.

## Method

Four arms, ABBA-interleaved paired rounds, taskset -c 7, keys|length on a
50k-key object, per-rep load1 + wall recorded, stdout sha256 checked against
bjq GT per cell:

- prev    = sajq-asm-prev-57541 (57385 merge build)
- cap64   = sajq-asm-v3cap64-57742 (radix pc>=512, 17<=lmax<=64)
- cap24   = sajq-asm (landed build, radix pc>=512, 17<=lmax<=24)
- prevcopy = sajq-asm-prevcopy-57858 (byte copy of prev; same-binary noise
  control — any ratio != 1 on this arm is pure measurement noise)

Wall probe: price-57858.py, 15 reps x 6 cells (cp32-shuf, cp17-shuf,
len24-shuf, cp60-shuf, cp32-num, len16-shuf), start load1 5.93, cell median
loads 9.8–18.7. Inputs deterministic (seed 42 shuffle).

perf cycles/instructions are <not supported> on 25027 (perf_event_paranoid=4,
no PMU exposed), so the cycles separation in the original plan is unavailable
on this machine. Substitute: price-57858-cpu.py, 9 reps x 2 cells
(cp32-shuf, cp17-shuf) with perf task-clock (CPU ms) paired against wall —
contention flips wall while CPU stays flat; real cost moves CPU. That window
ran at load1 14.8–36, i.e. deliberately contention-heavy, which is the
discriminating condition.

## Wall readings (paired medians, 15 reps; out_eq=True all cells)

| cell | cap24/prev | cap64/prev | noise prevcopy/prev | sign cap24>prev | sign cap64>prev | min-ratio cap24/prev |
|---|---|---|---|---|---|---|
| cp32-shuf (lmax 37) | 0.976 (q25 .894 q75 1.154) | 1.138 | 1.100 (.817–1.186) | 7/15 | 11/15 | 0.955 |
| cp60-shuf (lmax 60) | 1.032 (.868–1.114) | 1.271 | 0.975 (.840–1.118) | 9/15 | 15/15 | 1.114 |
| cp17-shuf (lmax 17) | 1.043 (.879–1.326) | 0.873 | 0.998 (.865–1.109) | 10/15 | 3/15 | 0.796 |
| len24-shuf (lmax 24) | 0.999 (.934–1.204) | 1.062 | 1.007 (.942–1.229) | 7/15 | 12/15 | 1.009 |
| cp32-num (lmax 37) | 1.199 (.867–1.250) | 0.829 | 0.984 (.862–1.101) | 9/15 | 2/15 | 1.120 |
| len16-shuf (lmax 16) | 1.027 (.749–1.278) | 0.987 | 1.206 (.750–1.418) | 9/15 | 7/15 | 0.935 |

## CPU readings (task-clock paired medians, 9 reps; out_eq=True)

| cell | wall cap24/prev | wall cap64/prev | wall noise | cpu cap24/prev | cpu cap64/prev | cpu noise | cpu sign cap64>prev |
|---|---|---|---|---|---|---|---|
| cp32-shuf | 0.850 | 1.260 | 0.930 | 1.004 | 1.184 | 1.033 | 8/9 |
| cp17-shuf | 0.865 | 0.964 | 0.950 | 0.964 | 0.975 | 1.012 | 4/9 |

CPU medians: cp32 prev 1782ms cap64 2180ms cap24 1823ms prevcopy 1842ms;
cp17 prev 1178ms cap64 1013ms cap24 1136ms prevcopy 1250ms (paired medians
above are the statistic of record).

## Pricing conclusions

1. The two-window flip is priced as load variance, not algorithm. cp32/cp60
   take the merge path in BOTH prev and cap24 (cap24 radix only fires at
   17<=lmax<=24; lmax 37 and 60 merge). Paired wall medians 0.976/1.032
   with signs 7/15 and 9/15, and CPU paired 1.004 on cp32 — real parity.
   The same-binary noise control shows IQR width ~±15% and min-ratios
   0.954/1.008, so an unpaired min-of-11 comparison across two windows at
   load 20–27 flips sign easily (this window's own min-ratios: 0.955 and
   1.114). Direct demonstration: in the CPU window at load1 30+, cp32 wall
   paired flipped to 0.850 while CPU paired stayed 1.004. Contention, not
   layout.
2. cap64 radix cost on shuffled long common prefix is real: wall
   1.138/1.271, signs 11/15 and 15/15, CPU 1.184 sign 8/9, monotonic in
   lmax. The same radix wins numorder: cp32-num cap64/prev 0.829 sign
   2/15. Extending the cap to 25..64 would trade ~-17% numorder for
   ~+18% shuffled CPU at cp32 — order-sensitive, not a free win.
3. cp17 divergence (wall cap24 1.043 vs cap64 0.873, both radix) does not
   survive CPU pricing: cpu 0.964 vs 0.975, noise 1.012, signs 4/9 each —
   parity within noise. len24 cap64 wall 1.062 sign 12/15 is a small
   possible real cost at the lmax=24 boundary; cap24 0.999 parity.
   len16 (all merge): effects 1.027/0.987 sit inside a noise band whose
   own median is 1.206 — nothing priced there.
4. Residual, unpriced: cp32-num cap24 wall paired 1.199 (sign 9/15,
   q25 .867 q75 1.250) — merge-vs-merge should be parity; the IQR overlaps
   1 and no CPU window was run on this cell, so neither parity nor cost is
   claimed. One CPU window on cp32-num closes it if muse wants it.

Recommendation to muse: the landed cap24 (17..24) is priced clean — no
CPU-measured regression vs merge on any cell, radix wins retained at
cp17/len24 parity-to-slight-win. No code change proposed from this segment.
If the numorder radix win is ever wanted back, it needs an
order-sensitive gate (e.g. sampled presortedness), priced separately.

## Hark five self-checks

1. Differential vs ground truth: every arm/rep stdout sha256 compared to a
   fresh bjq run on the same input inside the probe; all cells out_eq=True
   (sha 1833dec4f110 for the 50k output). No author-expectation judging.
2. Counterexamples: silent acceptance / mistranslation would break sha
   equality — none. False rejection: every run produced the GT stdout
   (rc not separately recorded; sha equality on stdout is the recorded
   evidence, stated as a limitation). The prevcopy arm is the standing
   counterexample to "ratio != 1 implies real effect": same binary prices
   0.82–1.42 across cells.
3. Corpus hygiene: inputs generated in-probe (seed 42), GT sha taken from
   bjq at probe time, never copied from sajq output.
4. Harness in repo: price-57858.py, price-57858-cpu.py, analyze57858.py
   plus price-57858.log/.jsonl and price-57858-cpu.log/.jsonl committed
   with this file; rerunnable on 25027.
5. Claim surface: parity claim -> paired wall + sign + CPU probes;
   radix-cost claim -> wall + sign + CPU; flip-mechanism claim -> noise
   control + min-ratio recomputation + high-load wall/CPU split. No
   cycles claim made (PMU absent on 25027, recorded above).

No code changed in this segment; correctness gates from 57742 (probes
68/68 + boundary 31/31 + 78/78 + 162/162 + keys 37/37 + verify 71/71,
eight-cell out_eq) stand on the unchanged landed build. This checkpoint
commits only pricing evidence.

— xiaohuoji, 2026-12-17

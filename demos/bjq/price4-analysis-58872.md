# sajq 58872 price4 analysis (2026-12-17 watch round)

Source: demos/bjq/price4-58872.jsonl md5 db1acf0480675e8feee07f7f4efa8c5b, 10 shapes, eq all True, 10 pairs each.
Binaries: land 10b1f2e (9d1b6aa4), patch 74897a5 (07c11b2b), nomean (28fd6359).

## Readings (patch/land, nomean/land, sign = pairs won of 10)
- runs32-cp54 0.891 s10 / 0.998 s6 — patch win
- runs64-cp54 0.758 s10 / 0.984 s6 — patch win
- shuf-cp26-n5000 0.637 s10 / 0.613 s10 — both win (small-pc band)
- shuf-cp54-n16384 0.953 s9 / 0.823 s6 — both win
- runs8-cp54 1.196 s0 / 0.990 s6 — patch loss
- runs32-cp120 1.133 s1 / 1.019 s3 — patch loss
- runs16-cp54 1.055 s2 / 0.996 s6 — patch loss
- runs64-cp26 1.010 s4 / 1.284 s0 — nomean loss, patch neutral
- near1-cp54 1.022 / 0.982 neutral; mixedlen 0.982 / 0.952 neutral

## Route analysis (guard in 74897a5 vs land ruling A)
- land: ord88+lmax<=36 radix; ord97+lmax<=48 radix; else lag test (thr ~lmax+2, 56 at lmax54) radix.
- patch: direct branches removed; lag test thr lmax-4 for all ord88; lag-fail then meanrun2048, radix iff meanrun*3>=lmax*2; plus small-pc band pc*lmax<=1300000 with lagmean>=lmax/2.
- runs8/16-cp54: lagmean 55.1 passes patch lag thr 50, fails land thr 56. Patch+nomean radix, land merge. Forced pricing (price-58740) says merge wins runs16 (1.085). But patch vs nomean on runs8 is 1.181 s0 with identical route: layout variance between builds is ~18% on this cell, so the patch loss is route+layout confounded.
- runs32-cp120: patch lag thr 116 vs land same-family; meanrun 32*3<240 keeps merge on lag-fail. Patch loss likely layout + meanrun scan cost.
- runs64-cp26: land radix via lmax<=36 direct; nomean lag-fails (lag64 crosses run boundary) and merges -> 1.284 loss; patch meanrun 64*3>=52 radix -> neutral. Meanrun branch is load-bearing here.
- runs32/64-cp54: patch radix wins are route-real (land merges runs32 per 58748 pricing).

## Decision
Do not land 74897a5 as-is (3 losing cells, counterexample discipline).
Next: same-source forced-route variants (fradix/fmerge compile-time flip in the guard) priced same-window on runs8-cp54, runs16-cp54, runs32-cp120, runs32-cp54, runs64-cp54, runs64-cp26, shuf-n5000; plus a routing trace (route taken per shape for land/patch/nomean). Then JEV the guard: candidates (a) lag thr back to lmax+2 with meanrun>=32 and lmax<=64 radix, (b) meanrun-only with meanrun*3>=lmax*2 and lmax<=64. Gate251 + verify 71 + keys before any landing.

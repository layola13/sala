# sadu — SA-language bdu clone (bdu 51163)

`sadu` reimplements the `bdu` disk-usage tool (bdu 0.1.1) in the
SA language (`sadu.sla`, built for both the LLVM and asm
backends). Ground truth for every behavioral claim below is the
`bdu` binary; recorded GT outputs live in `gt/`.

## Build and verify

    python3 build.py llvm && python3 build.py asm
    python3 verify.py

`verify.py` runs, for both backends: a 162-cell differential
against recorded bdu outputs (pass bar: 161 identical, the one
allowed stdout diff is the p1/help program-identity text), a
3988-cell dirs-selection differential (GT recordings + proto
fidelity + model probes), 47 counterexample probes, batch8 byte
compare, ncdu import probes, and path-escaping probes. Corpora
are rebuilt by the probe scripts; no corpus trees are committed.

## Selection semantics (measured against bdu, 2026-12-13)

Top-N selection is sort-mode dependent:

- size mode: exact top-N by (metric bytes desc, basename asc,
  walk index). Metric is disk bytes by default, apparent bytes
  under -a/-b.
- count mode: exact top-N by (items desc, basename asc, walk
  index).
- name mode, dirs: model M for t >= 2 — pin the basename-min
  candidate, then 3-way first-pivot quickselect over the rest in
  walk (readdir DFS) order with the 27-bit comparator table
  [9,10,11,18,19,20,26] over (size, basename, candidate
  position), plus a top-level small-rest fallback when the rest
  has <= 3 entries. For t == 1 the selection is the exact size
  argmax (no pin). Name-mode files/flat/paths select the exact
  path-asc prefix.
- Ranked (text) dirs use a filtered candidate set: a dir is not
  a candidate when it has a child dir inside the depth scope
  that passes the filters (min-bytes/depth) and no direct
  non-dir child (the direct-file test is not min-bytes scoped).
  JSON dirs and flat entries use all dirs as candidates.

## Known residuals

- Nested trees, name mode, small-t dirs selection can diverge
  from bdu (bdu's nested candidate order/pin differs from the
  flat-corpus model M; e.g. a crafted nested tree at t=3 picks
  d2 where sadu picks d3). Flat corpora match exactly; the
  counter suite's nested corpus has no small-t name-mode dirs
  cell. Recorded in RESULT-BDU-SADU-51163.
- The select suite's GT score on rebuilt trees (3769/3988) is a
  readdir-order artifact: GT recordings were collected under a
  different directory order. The fidelity criterion (sadu vs
  proto on the same live order) is 3988/3988.

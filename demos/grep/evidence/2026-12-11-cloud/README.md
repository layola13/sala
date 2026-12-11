# LLVM sagrep vs Blood bgrep 0.1.7: cloud, 2026-12-11

This is an independent Linux x86-64 run, not the historical 25024 machine.
The source, matches and output are real; match-rich stdout is not discarded at the program's fd.
No ASM result or fresh ripgrep performance result is implied.

**Workload:** 100 MB flat files each contain 1,250,000 lines of 80 bytes (125 or 625,000 hits); the 5,000-file tree contains 4,433,000 bytes. The real corpus is the public SCI commit `5d148e5b914c993c58676619e6a19d50ec0a1ca8`, src tree `68fe1fe7f30b9dde31c6154990a5f666620f3a02` (525 regular files, 9,931,009 bytes; one symlink skipped in the regular-file digest). These are not the 507 files of the historical host. The checked-in [four corpus digests](fixtures.json) matched an independently regenerated copy.

**Build:** `sh build.sh llvm`; SA frontend binary SHA-256 `246d3d34277b44c35f18bb6d9d04c8fd146fbc9f9030eb58c2b194ae6977c8d2`, native driver `52e935054a9c4d74ccec6f2684273c2b9c6bcffcd7ef546a70eb72485f125648`. SA uses full DCE, no incremental build, release-fast; C shim GCC 14.2.0 `-pthread -O2`. Old sala source `fb058a32`, measured dense source [08e67e7d](https://github.com/layola13/sala/commit/08e67e7d5836d86036b4f2f129768a7c16646835). Their executable hashes are recorded per run, not inferred from a version string. The comparison binary was downloaded prebuilt from the Blood project, not rebuilt: [upstream checksums](https://blood-lang.org/releases/bgrep/v0.1.7/SHA256SUMS.txt), [our receipt](blood.json). No binary is distributed here.

**Method:** AMD EPYC 9V74; each tool could use logical CPUs 0–7; separate pipe drainer on 8. Fresh process each arm, warmed filesystem, unmodified default search-thread policy, C locale. One warm-up round then the stated number of measured rounds; the order cycles through all six permutations when three tools are present. Wall timing includes the whole process and the output pipe reaching EOF. Process user/system time does not include the drainer. Load, faults, order, status and UTC are recorded per arm. For each cell and binary a separate untimed preflight verified complete stdout (directory listings sorted with leading `./` normalized), empty stderr and status 0. The CSV's expected length/digest comes from the preflight, not from hashing the timed stdout. During timed arms both searcher and drainer must complete successfully with empty searcher stderr. On these millisecond-scale cells, scheduling and inter-arm variation matter; the primary statistic is the **median of same-round wall ratios**, not the ratio of independent medians. See the [prespecified gates](invariants.md): at least 2% margin, 13/15 wins, and no >2% slowdown vs the original in the seven guard cells, repeated in an independent window.

## Replay

Use a work-disk directory (not a system temporary directory), a clean SCI clone containing the specified pinned commit, two prebuilt sagrep binaries, the verified Blood binary, Python 3.12+, GNU grep and ripgrep. On a machine without these nine logical CPU IDs, set explicit `--cpus` (comma-separated searcher IDs) and `--drain-cpu`; sharing a CPU or changing the searcher count is a new environment. Record it separately for every arm. The cloud exposes exactly CPUs 0–8, not a second independent CPU pool.

```sh
# From demos/grep; WORK is an absolute writable directory with sufficient space.
export SAGREP_WORKDIR="$WORK/build" SAGREP_CORPUS_DIR="$WORK/check" TMPDIR="$WORK/worktmp"
mkdir -p "$SAGREP_WORKDIR" "$SAGREP_CORPUS_DIR" "$TMPDIR"
python3 prepare_bench_corpus.py --sci "$SCI_CHECKOUT" --out "$WORK/inputs"
export SAGREP_SCI_SRC="$WORK/inputs/src"
# SA_SLA, SA_NATIVE and the SDK/standard-library configuration must match across builds.
sh build.sh llvm
cp sagrep "$WORK/new-sagrep"
# For OLD, build fb058a32 in a separate checkout with the same compiler, flags and shim source.
# Its build.sh predates SAGREP_WORKDIR; use this branch's build.sh in that checkout.
python3 verify.py check "$WORK/new-sagrep"
SAGREP_THREADS=1 python3 verify.py check "$WORK/new-sagrep"
python3 check_sparse_edges.py --binary "$WORK/new-sagrep" --work "$SAGREP_CORPUS_DIR"
python3 check_dense_output.py --binary "$WORK/new-sagrep" --work "$SAGREP_CORPUS_DIR"
python3 check_recursive_shapes.py --binary "$WORK/new-sagrep" --work "$SAGREP_CORPUS_DIR"
python3 check_recursive_output.py --binary "$WORK/new-sagrep" --work "$SAGREP_CORPUS_DIR"
python3 check_local_files.py --binary "$WORK/new-sagrep" --reference "$OLD" --work "$SAGREP_CORPUS_DIR"
python3 paired_bench.py --old "$OLD" --candidate "$WORK/new-sagrep" --bgrep "$BLOOD" \
    --fixtures "$WORK/inputs" --out "$WORK/new-window-A" --rounds 15
python3 paired_bench.py --old "$OLD" --candidate "$WORK/new-sagrep" --bgrep "$BLOOD" \
    --fixtures "$WORK/inputs" --out "$WORK/new-window-B" --rounds 15 --offset 3
python3 summarize_bench.py "$WORK/new-window-A/rows.csv" "$WORK/new-window-B/rows.csv"
```

## Per-round data and what was retained

[runs.json](runs.json) identifies the actual binaries and raw CSV SHA-256 for each timing window. CSVs retain every measured arm including losses. These are stages, not independent confirmations of the complete final matrix.

| Raw CSV | Compared product or trial | Result and decision |
|---|---|---|
| [baseline](baseline.csv) | fb058a32 vs Blood, 15 rounds | This host did not reproduce the old low-hit loss. High-density output, ASCII-insensitive and 5,000 files were slower. This first driver used child-side affinity setup and polling to reap the drainer; compare arms *within* the window only. Subsequent timing windows used the [archived v2 driver](paired_original.py). The readable replay driver uses the same timing boundaries and default CPU placement; its full eight-cell output/status smoke matched all 24 historical controls. |
| [low](low-screen.csv) | sparse tiles vs original, 24 | candidate/original 0.950, candidate/Blood 0.670, 24/24 ahead of Blood. Anchor trimming never skips the whole-file NUL decision. Retained. |
| [buffer](buf-screen.csv) | 128 KiB redirected vs sparse, 9 | high candidate/prior 0.716; insensitive 0.783. Terminal behavior unmodified. Retained. |
| [case](case-screen.csv) | bounded fold vs buffer, 12 | insensitive candidate/prior 0.836. Original case and byte offsets are preserved. Retained. |
| [dense](dense-screen.csv) | ordered bounded writer vs folded source, 15 | high 0.701 vs prior and 0.731 vs Blood (15/15); insensitive 0.812 vs prior and 0.716 vs Blood (14/15). Retained. |
| [full matrix](pre-small-matrix.csv) | original fb058a32 / dense 08e67e7d / Blood, 15 per cell | 4/8 met the single-window gates. See [RESULT.md](../../RESULT.md); this was **not** an 8/8 win. |
| [inline paths](shortpath-screen.csv) | inline short paths vs dense, 18 | 5,000-file ratio 1.134 vs prior, 1.228 vs Blood. Rejected; not product code. |
| [path packets](packet-screen.csv) | owned path packets vs dense, 21 | 5,000-file ratio 1.074 vs prior, 1.320 vs Blood, 3/21 wins. Rejected; not product code. |

[Worker-count census](worker-census.csv): separate 11-round diagnostic with regular-file output, **not** an acceptance window. At 1/2/4/6/8 workers, the 5,000-file medians were about 19.64/13.27/9.47/9.57/9.14 ms. Lowering all worker defaults is not supported. This census does not attribute time to individual syscalls.

## Wider directories and independent full reruns

The wide-root checkpoint [f7f12384](https://github.com/layola13/sala/commit/f7f12384b55a0c822c3a298ac9680d8d09337ee7) distributed independent sibling directories but did not queue borrowed file names. On the wide-tree path only, [67a5b7b2](https://github.com/layola13/sala/commit/67a5b7b2e0b9bf3b1157e1c6ffc820d5c9a4e5e7) opened a regular child relative to the live, worker-owned directory during synchronous consumption. Mixed roots, explicit operands and one worker retain their normal resolution behavior; no claim is made for input trees concurrently modified during the benchmark. The dedicated regression is `python3 check_recursive_shapes.py --binary "$WORK/new-sagrep" --work "$SAGREP_CORPUS_DIR"`.

| Raw window | What the data say |
|---|---|
| [wide directories](subtrees-screen.csv), 21 | Small-file time 0.841× vs dense, 0.981× vs Blood (11/21). Retained on the trial branch; no all-cell win. |
| [early dispatch](fanout-screen.csv), 21 | Small files 1.101× vs the wide-directory version: rejected. |
| Wide [A](wide-A.csv) / [B](wide-B.csv), 15 each | Wide candidate vs original/Blood; only low-hit, file list with matches and all-file listing met the gate in both windows. |
| [directory-relative](dirrelative-screen.csv), 25 | Small files 0.935× vs wide, 0.925× vs Blood (17/25). Retained for broader testing, not a release declaration. |
| [private stream reuse](output-reuse-screen.csv), 25 | Source recursive 1.103× vs directory-relative, small 0.998×: rejected. |
| Directory-relative [A](relative-A.csv) / [B](relative-B.csv), 15 each | The final 67a5b7b2 source was compared with fb058a32 and Blood in each round; see [all cells](../../RESULT.md). Only `--files` clears both independent windows. |
| [A/A noise](aa-noise.csv), 25 | Old and candidate were the **exact same SHA-256**, with Blood interleaved. The identical small-file binary differed by more than 10% in 14/25 pairs and source-recursive in 17/25. This does not waive the margin. |
| [normal dynamic census](scan-census.csv) / [two-block matcher](pair64-screen.csv), 25 | The actual high-hit input completed 624,999 short-literal searches in the third AVX2 block. Despite this, sharing the branch across two blocks cost 11.2% in high output and 7.1% in ASCII-insensitive output vs parent. Rejected. The counts came from a separate, unscored in-process instrumentation build, after verifying its full output. |

The final source under study is reproducible without tracing, global tuning or fetching a benchmark executable from this repository. All eight outputs/statuses were checked for each scored arm; no per-host result has been substituted for another.


## Current checkpoint: performance, mechanism and remaining limits

The product and its upstream source, compile flags and old/Blood identities are pinned above. Every product stage discussed here is a trial-branch commit, not a merge into the default branch. The actual current executable is [839c000a](https://github.com/layola13/sala/commit/839c000a4cbd03c3a394fe382ed2620a00b454df), SHA-256 `b86868b14ce869dbece41826f385c4e26dc606588bf0f1b1fe464029f1f3391e`. A fresh build at that commit was byte-identical. All per-arm identities are in [runs.json](runs.json). Summary of the final two primary windows: **8/8 favorable medians twice; 4 strict passes in each, only 2/8 common strict passes.**

| Raw source | Finding / decision |
|---|---|
| [Recursive terms and sinks](recursive-attribution.csv) • [probe](recursive_attribution.py) | Four ordinary terms over the same pinned tree, actual empty / 18,514 / 449,820 / 1,223,526 bytes vs GNU grep, with both full pipe and ordinary-file output. No-match had no matching output to publish. Different terms also change selectivity: this does not by itself attribute all time to stdout. |
| [Lock census](publish-census.csv) | Instrumentation is outside timed acceptance. In 11 real source/pipe runs, about 70 complete batches per process; median sum of worker wait time was 7.570 ms and write time 1.374 ms. No-match had zero publication time. These overlapping thread counters cannot be subtracted directly from process wall. |
| [Cooperative output](coop-output-screen.csv) / [independent repeat](coop-confirm.csv) / [paired activation](coop-census.csv) | [66d04264](https://github.com/layola13/sala/commit/66d0426400ecaa6d48abfb5663dafd5c2073ebfa) let an existing worker drain already complete batches. 8 pending slots, 1 MiB of pending bytes/labels; no extra thread. 19 paired diagnostics: median 29 transfers / 674,694 bytes, cumulative stream-lock wait 9.613→6.157 ms. Uninstrumented source-recursion candidate/prior 0.984 in 25 rounds, then 0.941 in 30. Six normal fast/slow pipe cells verified every file's full records and order, including a line larger than the queue budget. |
| [Cooperative full A](coop-A.csv) / [B](coop-B.csv) | Primary tests for the intermediate checkpoint. `-l` and `--files` met the strict gate in both, not all cells. |
| [Worker-local misses](local-miss-screen.csv) / [confirmation](local-miss-confirm.csv) / [activation](local-miss-activation.json) | 839c000a avoided rendering 3,720 pathnames and reused 930 hit buffers in the wide 5,000-file tree at 8 workers; zero activations at one worker and on the mixed source root. Small-file candidate/prior 0.945 and 0.979 in separate 30-round windows; candidate/Blood 0.921 and 0.919. EOF, late binary results, long path, exactly 64 KiB and partial final lines were checked, not assumed. |
| [Final primary A](local-A.csv) / [B](local-B.csv) | Independently restarted/rotated three arms, 15 rounds per cell. [Full gate table](../../RESULT.md) includes prior product, every loss and all official ratios. B source recursion showed an adverse 1.206× vs original. The small-file improvement vs original was 0.756× / 0.742×. |
| [Count equality experiment](count-words-screen.csv) | A bounded full-coverage comparison for 8–16 byte literals passed 34 ordinary width/worker controls (including near matches). Thirty-six actual count pairs gave 1.007× vs its immediate parent, so it was rejected. Untouched high-hit output is not evidence of a count speedup. |

### Secondary restart-block diagnostic: not the qualification test

The [analysis rule](block-plan.txt) was set before running [A](block-A.csv) and [B](block-B.csv): each tool executed 75 independent complete processes per cell per window. Group consecutive five interleaved launches, sum each tool's wall time within each group, report median of 15 block ratios. No output, outlier, launch cost or losing round was dropped. Use `python3 summarize_blocks.py <rows.csv>...` from the demo directory. Results below show the direction across restarts; they cannot override the single-process gate.

| Cell | A: new/Blood (faster blocks) | B: new/Blood (faster blocks) | New/original A / B |
|---|---:|---:|---:|
| Low hit | 0.847 (13/15) | 0.833 (12/15) | 0.942 / 0.897 |
| High hit | 0.824 (12/15) | 0.848 (12/15) | 0.620 / 0.625 |
| High hit -c | 0.880 (11/15) | 0.861 (15/15) | 1.001 / 0.993 |
| High hit -i | 0.782 (14/15) | 0.819 (12/15) | 0.485 / 0.574 |
| Source -r | 0.853 (14/15) | 0.942 (9/15) | 0.934 / 0.972 |
| 5,000 files | 0.945 (11/15) | 0.947 (12/15) | 0.840 / 0.800 |
| Source -l | 0.767 (15/15) | 0.720 (15/15) | 0.995 / 0.958 |
| Source --files | 0.564 (14/15) | 0.540 (15/15) | 0.998 / 0.977 |

### Replaying scoped instrumentation

Apply the optional diagnostic patches only in separate clean worktrees of the indicated trial commit; never use instrumented executables for throughput. From a clone in each worktree use `git apply --check /absolute/path/to/the.patch`, `git apply /absolute/path/to/the.patch`, then the same `sh build.sh llvm` in `demos/grep`. The patches were checked against their exact source bytes.

- [Matched-block census](scan-census.patch) and [older stream-lock counters](publish-census.patch): code at `67a5b7b2`. Each emits final counters to stderr after the real program returns. Run `sagrep -r -F -- allocator .` from the generated `src` tree; compare complete stdout against the unmodified product. To exercise the sparse/mixed/full cases in the table, [recursive_attribution.py](recursive_attribution.py) accepts the same `--old --candidate --bgrep --fixtures --out` paths as the main driver; it is a **separate sink/selectivity diagnostic**. Never feed a counter-emitting binary to the main driver, which intentionally rejects nonempty stderr.
- [Paired handoff counters](coop-census.patch): code at `66d04264`. The aggregated waits measure time before acquiring the stream lock, not time waiting for all OS scheduling events.
- [Early miss / same-buffer counts](local-miss-census.patch): code at `839c000a`. Use `SAGREP_THREADS=1` and `8` in each of the generated `small` and `src` roots and check the same complete sorted records. The early path is not a guess based on filename/size; it reads the file to EOF and verifies the literal before classifying a miss. No borrowed directory entry crosses a worker boundary.

**Unclosed:** the strict two-window 8/8 claim and the original historical-host regression. On this cloud, A/A differences routinely exceed the 2% non-regression budget. Repeat the exact uninstrumented three arms on dedicated CPU/IO resources and keep both windows, even if unfavorable. A slower case should first be separated into search, directory traversal or ordered publication before another code change. The comparison does not assert speed on changing files or untested platforms, and no ASM work was performed.

### Machine-readable pass/fail exit

From `demos/grep`, `python3 gate_bench.py evidence/2026-12-11-cloud/local-A.csv evidence/2026-12-11-cloud/local-B.csv` returns **1**, reporting 2/8 stable cells. The same checker also accepts two fresh driver output directories. It returns 0 only for a verified 8/8; 2 means malformed/incompatible evidence, not a performance loss. It checks binary/output/input identities, CPU layout, complete distinct rounds, raw checksums where supplied, and unrounded per-cell ratios and wins. It rejects copying one window twice, mixing versions, substituting an A/A binary pair or feeding 75-round block diagnostics to the individual-launch gate. Independence of two real windows and comparable host conditions must still be established by the runner.

The current gate is pinned to the original executable SHA-256, the four [fixture digests](fixtures.json), and the eight [expected output lengths and canonical hashes](output-controls.json). A different compiler producing a different original executable needs a separately reviewed baseline, not a silently accepted score.

**Subsequent diagnostic, same product:** [5,000-file stage timings and controlled thread/process readers](small-file-io/README.md). The opening/closing path, not first-match screening, dominated cumulative worker time. A shorter parallel read phase did not become a repeatable shorter whole invocation, so no process-based rewrite or new product score was adopted.

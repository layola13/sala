# LLVM sagrep vs Blood bgrep 0.1.7: cloud, 2026-12-11

This is an independent Linux x86-64 run, not the historical 25024 machine.
The source, matches and output are real; match-rich stdout is not discarded at the program's fd.
No ASM result or fresh ripgrep performance result is implied.

**Workload:** 100 MB flat files each contain 1,250,000 lines of 80 bytes (125 or 625,000 hits); the 5,000-file tree contains 4,433,000 bytes. The real corpus is the public SCI commit `5d148e5b914c993c58676619e6a19d50ec0a1ca8`, src tree `68fe1fe7f30b9dde31c6154990a5f666620f3a02` (525 regular files, 9,931,009 bytes; one symlink skipped in the regular-file digest). These are not the 507 files of the historical host. The checked-in [four corpus digests](fixtures.json) matched an independently regenerated copy.

**Build:** `sh build.sh llvm`; SA frontend binary SHA-256 `246d3d34277b44c35f18bb6d9d04c8fd146fbc9f9030eb58c2b194ae6977c8d2`, native driver `52e935054a9c4d74ccec6f2684273c2b9c6bcffcd7ef546a70eb72485f125648`. SA uses full DCE, no incremental build, release-fast; C shim GCC 14.2.0 `-pthread -O2`. Old sala source `fb058a32`, measured dense source [08e67e7d](https://github.com/layola13/sala/commit/08e67e7d5836d86036b4f2f129768a7c16646835). Their executable hashes are recorded per run, not inferred from a version string. The comparison binary was downloaded prebuilt from the Blood project, not rebuilt: [upstream checksums](https://blood-lang.org/releases/bgrep/v0.1.7/SHA256SUMS.txt), [our receipt](blood.json). No binary is distributed here.

**Method:** AMD EPYC 9V74; each tool could use logical CPUs 0–7; separate pipe drainer on 8. Fresh process each arm, warmed filesystem, unmodified default search-thread policy, C locale. One warm-up round then the stated number of measured rounds; the order cycles through all six permutations when three tools are present. Wall timing includes the whole process and the output pipe reaching EOF. Process user/system time does not include the drainer. Load, faults, order, status and UTC are recorded per arm. For each cell and binary a separate untimed preflight verified complete stdout (directory listings sorted with leading `./` normalized), empty stderr and status 0. The CSV's expected length/digest comes from the preflight, not from hashing the timed stdout. During timed arms both searcher and drainer must complete successfully with empty searcher stderr. On these millisecond-scale cells, scheduling and inter-arm variation matter; the primary statistic is the **median of same-round wall ratios**, not the ratio of independent medians. See the [prespecified gates](invariants.md): at least 2% margin, 13/15 wins, and no >2% slowdown vs the original in the seven guard cells, repeated in an independent window.

## Replay

Use a work-disk directory (not a system temporary directory), a clean SCI clone containing the specified pinned commit, two prebuilt sagrep binaries, the verified Blood binary, Python 3.12+, GNU grep and ripgrep. On a machine without the nine indicated CPU IDs, choose a new documented affinity plan for all arms and label it as a distinct environment.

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
| [baseline](baseline.csv) | fb058a32 vs Blood, 15 rounds | This host did not reproduce the old low-hit loss. High-density output, ASCII-insensitive and 5,000 files were slower. This first driver used child-side affinity setup and polling to reap the drainer; compare arms *within* the window only. Subsequent windows used the checked-in driver. |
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

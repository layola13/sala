# Five thousand small files: measure the file lifetime, not just the matcher

**Decision: no product change.** The official product stays [839c000a](https://github.com/layola13/sala/commit/839c000a4cbd03c3a394fe382ed2620a00b454df), and the eight-cell acceptance is still [unmet](../../../RESULT.md). This Linux-only diagnostic asks where the two narrow 75-start windows left time: pathname resolution/open/close, actual data/EOF reads, literal screening, or scheduling. It is not a substitute benchmark.

## Real product, real stdout

The same SHA-256 `b86868b14ce869dbece41826f385c4e26dc606588bf0f1b1fe464029f1f3391e` ran twice per round alongside Blood. In these [36 A/A pairs](identical-product.csv) the median ratio was 1.003; 19/36 differed by more than 10%. The 4th and 33rd sorted pair ratios (approximately p10 and p90) were 0.792 and 1.428. No CPU/scheduler setting was changed to obtain a better score.

The [ordinary stage probe](stage_probe.py) ran the exact product, a counter-instrumented copy with clocks disabled, and that same copy with clocks enabled. Each had 17 rotated runs at one and eight search workers. All six configurations produced the same [69,000 canonical output bytes and status as GNU grep](controls.json), including all repeated records. Actual clock-on elapsed is accumulated per worker; the measurements overlap across threads and include preemption. Do **not** add the rows below and call the sum CLI wall time.

| Real operation | 1 worker: calls / cumulative ms (median) | 8 workers: calls / cumulative ms (median) |
|---|---:|---:|
| open_path | 5000 / 7.792 | 350 / 0.906 |
| open_at | 0 / 0.000 | 4650 / 10.833 |
| read_data | 5000 / 4.023 | 5000 / 4.684 |
| read_eof | 5000 / 0.775 | 5000 / 1.476 |
| read_error | 0 / 0.000 | 0 / 0.000 |
| close_fd | 5000 / 2.039 | 5000 / 4.248 |
| readdir | 5403 / 1.122 | 5403 / 1.245 |
| first_match | 5000 / 0.396 | 5000 / 0.437 |
| publish | 0 / 0.000 | 227 / 0.441 |
| consumer_wait | 0 / 0.000 | 11 / 3.710 |
| producer_space | 0 / 0.000 | 30 / 1.820 |

Every run opened exactly 5,000 files, read 4,433,000 data bytes, saw 5,000 actual EOFs, and closed all 5,000. There were no read errors or duplicate opens on this fixed corpus. At eight workers the split was 350 full-path and 4,650 directory-relative opens. The acquisition and close calls consumed 11.739 and 4.248 cumulative worker-ms, compared with 4.684 for data, 1.476 for EOF and 0.437 for first-match screening. A short read is **not** a proof of EOF; omitting the check is not an optimization we made. Producer-space/consumer waits overlap useful work in other threads. At one worker output bypasses the optional private publication hook; zero measured publish calls there does not mean zero actual stdout.

At eight workers the median wall for real / clocks-off / clocks-on was 6.827 / 6.610 / 7.002 ms. Clocks-on phase medians were 0.522 ms to start the pool, 1.565 ms in the root producer before finishing and 3.170 ms in finishing/join; these phases omit other CLI work. The 10,000-call monotonic-clock calibration was 0.234 ms. At one worker wall was 17.791 / 18.429 / 19.834 ms. Instrumentation timings are attribution, **not** acceptance or a speedup estimate. [Process timings](stage-runs.csv) • [all per-run counters](stage-events.csv). The one- and eight-worker samples were collected in separate timing passes: the reporting parser stopped after the first, was corrected, then only the missing eight-worker pass was run. All expected samples are present.

## Controlled thread vs process readers

This separately compiled [small reader](reader.c) is owned benchmark code, **not sagrep and not bgrep**. It scans the exact same 100 directories / 5,000 files, checks the same 4,433,000 input bytes and 1,000 matching files, and uses identical openat/read-until-EOF/close logic in each arm; it counts hits but does not generate grep output. Worker i is fixed to CPU i, coordinator to CPU 8. A shared barrier delimits the work region. Each worker reads one ordinary directory before the barrier; launch-to-exit also includes this warm-up, pool creation, joining, and process/reporter overhead. No persistent daemon or cached answers.

The [frozen rule](reader-plan.txt) required at least 15% median and 27/36 eight-worker region wins vs each of two identical thread controls in two independent windows, small single-worker differences, **and** better launch-to-exit. Below, ratios are process / thread A or B, with wins in parentheses:

| Window | Work region / thread A | Work region / thread B | Entire invocation / thread A | Entire invocation / thread B |
|---|---:|---:|---:|---:|
| [reader-A](reader-A.csv) | 0.836 (27/36) | 0.786 (33/36) | 1.021 (16/36) | 1.030 (16/36) |
| [reader-B](reader-B.csv) | 0.782 (33/36) | 0.787 (34/36) | 0.990 (20/36) | 1.003 (18/36) |
| [reader-replay-A](reader-replay-A.csv) | 0.927 (26/36) | 0.911 (29/36) | 1.199 (8/36) | 1.186 (11/36) |
| [reader-replay-B](reader-replay-B.csv) | 0.877 (31/36) | 0.890 (29/36) | 1.079 (12/36) | 1.117 (11/36) |

Independent processes did shorten the isolated region in the first two windows, but not the complete invocation. The shareable reader then added safe partial-fork cleanup and fixed an indentation warning; its matching source and two further raw verification windows are labeled `reader-replay`. In both of those windows total time was slower against both controls (about 8–20%), and the region gain itself shrank. We did not replace the product worker pool, loosen input/error handling, or infer a specific kernel lock from this result. Address-space, file-table, scheduling and startup differences all change between these diagnostic arms; short-lived per-thread CPU-accounting ticks also make the raw user/system tallies unsuitable as a lock attribution.

## Reproduce on a work disk

Use the [pinned corpus and LLVM build instructions](../README.md). In a separate clean product checkout at 839c000a, `git apply --check /path/to/stage.patch`, then `git apply /path/to/stage.patch` and `sh build.sh llvm` in `demos/grep`. Keep the original measured or freshly byte-identical product as a separate binary. `stage.patch` modifies measurement code only. Do not run the acceptance gate on the counter-emitting executable.

```sh
python3 stage_probe.py --product "$PRODUCT" --instrumented "$COUNTED"   --fixtures "$WORK/inputs" --out "$WORK/stage-run" --rounds 17
cc -O2 -pthread -Wall -Wextra -Werror reader.c -o "$WORK/reader"
python3 reader_windows.py --binary "$WORK/reader" --root "$WORK/inputs/small"   --out "$WORK/reader-A.csv" --offset 0
python3 reader_windows.py --binary "$WORK/reader" --root "$WORK/inputs/small"   --out "$WORK/reader-B.csv" --offset 3
```

The release, counter build, old/new diagnostic-reader identities, verified corpus and raw file hashes are in [receipt.json](receipt.json). This probe is for the ordinary, local fixed corpus on a Linux host exposing CPUs 0–8; it must not be extrapolated to other filesystems or changing input.

# sagrep demo

A literal-search tool written in SA/SLA (`sagrep.sla`), with a C platform layer (`platform.c` / `platform.sai`) for OS I/O, workers and search primitives. Source lives in this directory; no binary is committed.

## Build

    sh build.sh llvm    # LLVM backend -> ./sagrep
    sh build.sh asm     # asm backend -> ./sagrep-asm

Toolchain paths default to the 25027 box layout and can be overridden with `SA_SLA` (SLA frontend) and `SA_NATIVE` (native backend) environment variables.

## Usage

    sagrep [opts] PATTERN [FILE...]
    sagrep -r PATTERN DIR
    sagrep -n -i -c -F -l PATTERN FILE...
    sagrep --files DIR

Reads stdin when no file is given. Output and exit codes follow grep conventions.

## Verification and performance

Run `verify.py check` in both default and single-thread mode; `check_sparse_edges.py` and `check_dense_output.py` cover boundaries, whole-file binary detection and ordered complete stdout. [Replay the eight-cell comparison](evidence/2026-12-11-cloud/README.md) with the fixture generator, pinned Blood executable, binary digests and chronological arm-level data. Build/check/corpus paths can all be put on the work disk.

On the verified directory stage, the 5,000-file workload was 0.880× / 0.799× the original sagrep wall time in two full windows. Against Blood its paired medians were 0.883× / 0.871×, but only 12/15 and 9/15 runs won. Only file listing passed the full gate in both windows; source-tree recursive search also showed an adverse comparison with the original. No 8/8 win is claimed. [All cells, earlier results and limitations](RESULT.md). Run `check_recursive_shapes.py` as well when changing traversal.

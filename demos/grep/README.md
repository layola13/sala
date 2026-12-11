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

The current LLVM product is [839c000a](https://github.com/layola13/sala/commit/839c000a4cbd03c3a394fe382ed2620a00b454df). Across two independent 15-round windows, **all eight paired median times were lower than Blood bgrep 0.1.7 in both**, but only high-hit output and ASCII-insensitive output also met every prespecified stability and no-regression condition in both. This is **not** a verified 8/8 win. No measured ASM result or new ripgrep performance claim is implied.

For traversal and output changes, also run `check_recursive_shapes.py`, `check_recursive_output.py` and `check_local_files.py` (the last takes `--reference` with the old sagrep). See [all cells, losses, raw rounds and exact replay commands](RESULT.md).

To check two ordinary 15-round output directories mechanically, run `python3 gate_bench.py WINDOW_A WINDOW_B`. Exit 0 is stable 8/8; 1 is a real unmet gate, and 2 rejects missing or incompatible evidence.

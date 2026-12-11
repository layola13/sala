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

The first complete independent cloud window of the new LLVM source cleared the predeclared per-cell gate in **4 of 8** cells. The 5,000-file search was 1.225× Blood wall time; low-hit had a favorable median but only 11/15 wins. Historical clean-host reports (including 7/8 against Blood and comparisons to ripgrep 14.1.0) are separate. [Results and limitations](RESULT.md).

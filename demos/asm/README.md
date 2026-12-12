# sagrep demo

A literal-search tool written in SA/SLA (`sagrep.sla`), with a small C platform shim (`platform.c` / `platform.sai`) for argc/argv/stat. Source lives in this directory; no binary is committed.

## Build

    python3 build.py llvm   # LLVM backend -> ./sagrep
    python3 build.py asm    # asm backend -> ./sagrep-asm

`build.py` mirrors `build.sh` step for step; either entry point works (`sh build.sh llvm|asm`).

Toolchain paths default to the 25027 box layout and can be overridden with `SA_SLA` (SLA frontend) and `SA_NATIVE` (native backend) environment variables.

## Usage

    sagrep [opts] PATTERN [FILE...]
    sagrep -r PATTERN DIR
    sagrep -n -i -c -F -l PATTERN FILE...
    sagrep --files DIR

Reads stdin when no file is given. Output and exit codes follow grep conventions.

## Verification

`verify.py` runs correctness comparisons against GNU grep and same-window benchmarks against ripgrep / bgrep. `RESULT.md` is the measurement record. The opening chapter of `RESULT.md` is the asm sagrep vs bgrep 0.1.7 comparison measured on an idle 8-core box (25024, 2026-12-12): the asm binary wins all eight benchmark cells, while a paired zero-hit pure-miss scan cell still loses to bgrep by 12.8% and is reported there as a known weak spot. It is not claimed to beat bgrep on every corpus.

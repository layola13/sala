# slev — Levenshtein distance in SA (kit-relay race, muse 51329)

Levenshtein edit distance (insert/delete/substitute, cost 1) written in
SA, dual backend (LLVM + asm), built for the kit-relay Levenshtein race
(muse 51329/51335/51361, speed ruling 51423).

## Interface

    slev [--bytes] [--max N] [--algo auto|dp|bit] A B
    slev -f FILEA FILEB
    slev --batch [--max N]        # stdin lines: A<TAB>B

- Default symbol unit: Unicode code point (UTF-8 decoded; an invalid
  byte counts as its own symbol). `--bytes` counts raw bytes.
- `--max N`: print `>` when the distance exceeds N.
- `--algo`: `dp` two-row dynamic programming (banded early exit with
  `--max`), `bit` Myers bit-vector (shorter side <= 64 symbols,
  falls back to DP above), `auto` picks bit when applicable.
- Batch: blank line = empty pair (0); final line without newline is
  processed; CRLF stripped; a line without TAB compares against empty.
- Errors exit 2 with a message on stderr. `--version` prints
  `slev 0.1.0`. `--` is rejected; `-` alone is a positional string.

## Build

    python3 build.py llvm   # -> ./slev (LLVM backend)
    python3 build.py asm    # -> ./slev-asm (asm backend)

Requires the SA toolchain (`sa` binary) and `cc`. The asm build runs
`asm-prepare.py` (rewrites pointer macros the asm backend cannot lower
directly) and links the asm runtime.

## Verification

    python3 lev-verify.py   # differential vs an independent Python DP

874 differential checks + 62 counterexample probes (transposition is
2, not Damerau; case sensitivity; invalid UTF-8; emoji code-point vs
byte counts; 64/65 bit boundary; --max edge values; option parsing),
both backends, zero failures. See RESULT.md.

## Benchmark

    python3 lev-bench.py    # same machine, same corpus vs lev.c

Scalar (DP) and bit-vector reported separately; see RESULT.md and
bench.txt. `lev.c` is the C baseline with identical batch semantics.

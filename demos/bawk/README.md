# saawk — SA-language clone of bawk 0.1.1

Final state (2026-12-13, machine 25027): both backends build and
match bawk 0.1.1 ground truth on the full differential corpus.

- Binaries: `saawk` (LLVM backend) and `saawk-asm` (asm backend),
  built from `saawk.sla` + `platform.c` by `build.py`.
- Differential vs bawk 0.1.1 (`verify.py`, corpus
  `corpus/gt-all.json` 883 recorded cases + EXTRA counterexample
  probes, 1014 total; rc/stdout/stderr/side-files byte-exact,
  ground truth re-run live as oracle on every check):
  - diff3 (checkpoint 840e5e4): llvm 986/1014, asm 986/1014
  - diff7 (final): **llvm 1014/1014, asm 1014/1014**
- Counterexample self-check (`selfcheck.py`, 244 probes covering
  the 28 diff3 failure clusters): **244/244** on both backends.

## What the final round fixed

The 28 remaining diff3 failures traced to eight root causes:

1. `build_key` assembled array keys from a heap span captured
   before subscript evaluation; subscript side effects (nested
   keys, printf output, sprintf) polluted the key bytes
   (p-array garbage keys, wrong hash order, lost compound-assign
   stores, `(1,2) in a` mismatch). Keys are now assembled after
   all subscripts are evaluated.
2. `printf %s` of a numeric argument printed the converted text
   twice (the conversion pushed onto the output heap, then the
   %s applier pushed it again).
3. `printf %c` numeric model: trunc toward zero; NaN/Inf -> 0;
   UTF-8 locale: negative -> U+FFFD, below 2^63 the low 32 bits
   decide (valid char -> UTF-8, surrogate -> U+FFFD, else the
   low byte), [2^63, 2^64) -> U+FFFD, >= 2^64 -> byte 255;
   C locale: saturating u64 low byte. Uninitialized %c is
   numeric 0.
4. Field assignment now preserves the assigned value's type:
   strnum stays strnum (`$1=$1` keeps numeric comparison),
   uninitialized stays uninitialized (`$1=u` compares equal to
   both 0 and ""), plain strings stay plain.
5. `srand` implements bawk's full fill rule (seed<=0 -> 0,
   int32 wrap, Park-Miller chain restarting from 123459876 at
   zero) and `rand()` divides by 2^31. See
   `notes/RESULT-RNG-RECOVERY.md`.
6. `sub`/`gsub` replacement models: POSIX `\\`->`\`, `\&`->`&`;
   non-POSIX backslash runs before `&` collapse by one (even
   run: match follows; odd run: literal `&`).
7. Bare `printf` (no arguments) is a legal no-op; `printf()`
   and redirected bare printf stay syntax errors.
8. Regex character classes: collating `[.x.]` / equivalence
   `[=x=]` elements contribute their first codepoint (empty
   content matches empty), may start a range but poison the
   class to never-match as a range end; reversed ranges match
   empty; `-` after a POSIX/empty element is literal.

Also: `-0.0` formats as `0` in every numeric conversion, the
differential harness invokes all binaries with argv[0] `bawk`
so `ARGV[0]` compares the program's behavior rather than the
harness's own paths, and string concatenation appends in place
when the left span ends at the heap top (the `s = s x`
accumulation pattern), keeping heap growth linear.

## Build

    python3 build.py llvm   # -> ./saawk
    python3 build.py asm    # -> ./saawk-asm

Toolchain: SLA frontend `sa` (SA_SLA env, default
/media/vdb/kit-work/item0/toolchain/sa on 25027), native backend
`sa` (SA_NATIVE env; on 25027 use
/media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa).
`build.py` mirrors the sala demos build: SLA -> SA text, export
marking, backend, C shim.

## Verify

    python3 verify.py --jobs 4 --report diff.json
    python3 selfcheck.py

Requires the bawk 0.1.1 ground-truth binary (default
`../bin/bawk` relative to this directory's parent layout on
25027; override with `--gt PATH` / `SAAWK_GT`). The GT binary
is Blood's reference implementation and is not redistributed
here; the recorded corpus and probe scripts under `corpus/`
reproduce every case input. GT is re-run live on every check;
the 14 `gt-vs-recorded-mismatch` entries are time-, environ-
and argv0-dependent recordings, listed in the report header
and excluded from the pass criterion (pass = byte-equality
with the live GT run).

## Performance (informational, 25027, median of 5)

Output byte-equal on all four cells. bawk is a native binary;
saawk's runtime is SLA-level, so absolute speed trails except
where the heap-append concat wins:

- wordcount: bawk 0.021s, llvm 0.167s, asm 1.502s
- gsub-regex: bawk 0.030s, llvm 0.262s, asm 2.994s
- arith-loop: bawk 0.180s, llvm 2.027s, asm 18.526s
- split-join (50000 concats + split): bawk 2.040s,
  llvm 0.248s (8.2x), asm 1.296s (1.6x)

## Notes

- Semantic ground truth: `notes/PROBE10-NOTES.txt` (962
  probes, including the pinned array hash-order model:
  h = h*31 + byte mod 2^32, 50 buckets, x4 growth past
  2*cap, prepend chains, bucket-ascending iteration),
  `notes/gt-probes-patch3-SUMMARY.md`,
  `notes/RESULT-RNG-RECOVERY.md`.
- SLA branch-type rule: an if/else whose branches end with
  different statement kinds fails frontend type checking;
  branch tails were aligned in pf_scan_spec and
  class_add_range.
- SLA codegen scope rule: `let` declared inside if-branches
  and released at the merge can fail backend verification
  (UnknownRegister); such declarations are hoisted
  (fmt_with_format dst/n, re_parse_class epos/lo).

# RESULT slev - Levenshtein race (muse 51329/51335/51361, speed ruling 51423)

Machine: 25027. Source: slev.sla (md5 cc4892946f4897fcfb36c1a0b0776041), platform.c, platform.sai,
build.py, asm-prepare.py. Binaries built from this directory:
slev (LLVM, 21456B), slev-asm (asm, 62784B).

## Interface

- slev [--bytes] [--max N] [--algo auto|dp|bit] A B -> distance
- slev -f FILEA FILEB
- slev --batch [--max N]: stdin lines A TAB B, one result per line
- Default symbol unit: Unicode code point (UTF-8 decoded; invalid
  byte = own symbol). --bytes: raw bytes.
- --max N: distance > N prints ">" (banded DP early exit).
- Algorithms: two-row DP (scalar); Myers bit-vector when the shorter
  side is <= 64 symbols (auto without --max, or --algo bit with DP
  fallback above 64).
- Options may appear in any position; "--" is rejected (rc 2);
  errors rc 2. Batch: blank line = empty pair (0); final line without
  trailing newline is processed; CRLF stripped; line without TAB
  compares against empty.

## Verification (ground truth = independent Python DP reference)

- lev-verify.py run from this directory against binaries built here:
  LEVVERIFY total=874 fails=0 (verify-run.log), both backends.
  Covers argv pairs (ASCII/UTF-8/emoji), --bytes, --algo dp/bit/auto,
  --max 0/1/2/3/5, 120 random small-alphabet pairs x2 algos, 10 long
  (>64) pairs, batch, batch --max 2, file mode incl. 256-byte binary,
  error rc cases.
- Counterexample probes (62 checks, both backends, 0 fails):
  silent-acceptance: --max -1 / 12x / empty / huge value, --nope,
  --algo zz, extra positional, "--"; mistranslation: transposition
  = 2 (not Damerau), case sensitivity, invalid UTF-8 and overlong
  C0 80 via file mode, emoji code-point vs byte counts, 64/65
  bit-path boundary; false-rejection: options after positionals,
  "-" as positional, --version, missing file rc.
- Corpus hygiene: expected outputs come from the independent Python
  DP reference in lev-verify.py, never from slev output.
- Harness: lev-verify.py and lev-bench.py live in this directory and
  run against binaries built here (build.py llvm / build.py asm);
  readings reproduce on 25027.
- Claim surface: every interface claim above has a probe in
  lev-verify.py (batch edge lines, --max banding, bit/DP boundary,
  byte vs code-point units, error rc).

## Benchmark (same machine 25027, same corpus, vs C baseline lev.c)

Corpora (batch A TAB B): short 20000 pairs len 4..32; medium 5000
pairs len 64..256; long 200 pairs len 1000..4000; unicode 5000 pairs
mixed CJK/emoji/latin len 4..40 symbols. Min wall seconds over reps
(5, long 2); outputs checksum-matched across binaries in every cell.
Scalar (dp) and bit-vector (bit) reported separately; full log in
bench.txt.

| corpus | algo | slev-llvm | slev-asm | c-lev | llvm/c | asm/c |
|---|---|---|---|---|---|---|
| short | dp | 0.022s | 0.364s | 0.020s | 1.13x | 18.42x |
| short | bit | 0.014s | 0.093s | 0.019s | 0.73x | 4.90x |
| short | auto | 0.016s | 0.093s | 0.020s | 0.80x | 4.65x |
| medium | dp | 0.320s | 5.989s | 0.265s | 1.21x | 22.58x |
| medium | bit | 0.364s | 6.036s | 0.342s | 1.06x | 17.65x |
| medium | auto | 0.568s | 6.241s | 0.257s | 2.21x | 24.27x |
| long | dp | 3.421s | 60.418s | 2.587s | 1.32x | 23.35x |
| long | bit | 4.354s | 67.002s | 3.318s | 1.31x | 20.19x |
| long | auto | 3.487s | 74.765s | 2.889s | 1.21x | 25.88x |
| unicode | dp | 0.014s | 0.168s | 0.018s | 0.75x | 9.20x |
| unicode | bit | 0.016s | 0.071s | 0.013s | 1.19x | 5.33x |
| unicode | auto | 0.013s | 0.075s | 0.014s | 0.94x | 5.35x |

Reading: LLVM slev is within 0.73x-2.21x of the C baseline
(bit-vector wins on short, DP within 1.32x on long); the asm
backend is 4.65x-25.88x slower than C, dominated by the scalar
DP inner loop on long inputs. All 12 cells outputs_match=True.

## Defects found and fixed

1. slev.sla lacked the platform.sai import (OFFSET_PTR undefined).
2. OFFSET_PTR used in 3-arg statement form; fixed to 2-arg
   expression form (4 sites).
3. LOAD64_AT used as expression (4 sites); fixed to out-param form.
4. if/else-if chain branch type mismatch in slev_run; rewrote
   option dispatch as sequential ifs with handled flags.
5. asm-prepare.py still referenced safd.sa; fixed to slev.sa.
6. asm backend silently accepted --max -1 (ok-flag via memory
   store/load diverged); parse_u64 now returns a top-bit sentinel
   on error and saturates huge values, removing the memory flag.
7. Options after positionals were rejected; parser now accepts
   options in any position.
8. Repo harness paths assumed a slev/ subdirectory; lev-verify.py
   and lev-bench.py now resolve flat repo layout first, and
   lev-bench.py builds lev-c from lev.c when missing.

## Open item

- Blood baseline for the speed race: not yet provided by muse
  (requested in relay 51467; other members directories are not
  read). Same-corpus Blood numbers will be appended when the
  baseline path or corpus arrives.

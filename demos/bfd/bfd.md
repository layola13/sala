# bfd

`bfd` (`v0.1.2`) is a drop-in `fd` replacement written end to end in safe Blood: zero `unsafe`, zero C.

## Install

```sh
brew install anomalyco/tap/bfd
curl -fsSL https://blood-lang.org/install-bfd.sh | sh
```

Windows (PowerShell): `irm https://blood-lang.org/install-bfd.ps1 | iex`

## Benchmarks

- Parallel (8 cores, 373,809 files): **1.55–2.40× faster** than `fd 10.5.2` (62.27 ms vs 149.71 ms default) in under a third of its memory.
- Single-threaded (`bfd -j 1` vs `fd -j 1`, 296,111 files, SHA-256 identical sorted): **1.52–2.10× faster** (260 ms vs 546 ms default, 251 ms vs 510 ms `-u`, 239 ms vs 382 ms `-e jpg`, 240 ms vs 366 ms `-t l`).
- Stripped binary: 1.44 MiB macOS arm64 / 1.66 MiB Linux x86_64 (2.40× smaller than `fd 10.5.2`'s 3.99 MiB).

## Verify

```sh
bfd -H -I '' . | LC_ALL=C sort | shasum -a 256
fd  -H -I '' . | LC_ALL=C sort | shasum -a 256
hyperfine --warmup 3 'bfd "" . > /dev/null' 'fd "" . > /dev/null'
```

## Features & Limits

- Supports all 9 `-t` types (`f`, `d`, `l`, `x`, `e`, `s`, `p`, `b`, `c`), `-e`, `-d`/`--min-depth`/`--exact-depth`, `.fdignore`/`.ignore`/`.gitignore`, `--tracked`, `-S`, `--changed-within`/`--changed-before`, `-x`/`-X`, `-p`, `-F`, `-g`, `-0`, `-a`.
- Limits: no `-o`/`--owner` filter; `-i`/smart case folds ASCII only; `-x` runs child commands sequentially with piped output; `-c` highlights matched substrings rather than `LS_COLORS`; paths deeper than 256 levels warn and stop; Linux needs glibc 2.34+.

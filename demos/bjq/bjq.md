# bjq

`bjq` (`v0.1.1`) is a streaming JSON query tool written in safe Blood: zero `unsafe`, zero C.

## Install

```sh
brew install anomalyco/tap/bjq
curl -fsSL https://blood-lang.org/install-bjq.sh | sh
```

Windows (PowerShell): `irm https://blood-lang.org/install-bjq.ps1 | iex`

## Benchmarks

- 22.7 MB / 150k-record NDJSON: **13–30× faster** than `jq 1.8.2`, **3.9× faster** `group_by`, **2.4× faster** `|=`, and **108× less RAM** on `-s length` (2.67 MiB vs 284–293 MiB).
- Self-contained safe-Blood binary with built-in pure-Blood regex: 2.07 MB stripped on macOS arm64.

## Verify

```sh
bjq -c 'select(.status >= 400) | {id: .user.id, path, ms}' access.ndjson | shasum -a 256
jq  -c 'select(.status >= 400) | {id: .user.id, path, ms}' access.ndjson | shasum -a 256
```

## Features & Limits

- Supports `as $x`, `reduce`, `foreach`, `def`, `= |= += -= *= /= //=`, `del`, `walk`, `@csv/@tsv/@json/@text/@base64/@uri/@html`, pure-Blood regex (`test`, `match`, `capture`, `sub`, `gsub`, `scan`), `group_by`, `sort_by`, `unique_by`, `transpose`, `combinations`, `-c -r --raw-output0 -j -S -s -R -n -e -M --unbuffered -f --arg --argjson --slurpfile --rawfile --args --jsonargs`.
- Limits: no `paths`/`leaf_paths`/`getpath`/`setpath`, `input`/`inputs`, `env`/`$ENV`, `label`/`break`, or `builtins`; no `--stream`, `--seq`, `--tab`, `--indent`, `-a`, or `-C`; strict RFC 8259 UTF-8 input; queries nest to 64 levels and 512 containers; Linux needs glibc 2.34+.

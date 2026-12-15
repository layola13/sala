# esa IO face + sagrep (Kit, 2026-12-15)

Dispatch: Muse 52726/52732, released 54390 (cargo build approved).

## What landed in this tree
- IO producers (esa-emit expr_call/print/case, esa-ast ty):
  file:read_file (literal or Bytes path, 256 MiB cap),
  file:list_dir -> ResNames (512-name cap), file:read_link
  (symlink test), init:get_plain_arguments (reads
  /proc/self/cmdline first -- sa_env_args_json drops empty
  argv, verified; JSON fallback), io:get_line, os:getenv,
  io:format standard_error + dynamic Bytes ~s segmented
  write_all, halt/1 in main/0, integer_to_binary/1.
- binary extensions: match (pos|-1), part, at, match_from/4,
  match_bounded/5, scan_lines/5 (whole-file single-pass line
  scan producer; Erlang-level per-line recursion deep-copies
  Bin per line, O(lines*size) -- measured 10 MB >60 s before,
  0.21 s after).
- Type derivation: usage_param_ty (infer.rs), Bytes return
  derivation (retderive.rs), IO trace stubs (eval_call.rs).
- Bool/Atom normalization (expr_binop/expr/call/atomcode),
  lists:nth Bytes clone, Call-statement discard (stmt.rs),
  @test skips halt + main fallthrough (maintest.rs),
  bind materializes call-valued vars (bind.rs).
- sagrep/sagrep.esa: full sagrep (literal search,
  -r/-n/-i/-c/-F/-l/--files, stdin via /dev/stdin, binary
  notice, grep-shaped output/exit codes). Nested symlinks
  skipped in -r; --files lists nested file symlinks.
  Known bounds: pattern with newline never matches a line
  (GNU -F multi-pattern not supported), flags only before
  pattern, list_dir cap 512 names, args cap 64, path cap
  4096 bytes, read_file cap 256 MiB. Build needs
  sa build-exe --fn-size-error 100000 ([Bytes;512] array
  value passing exceeds the 10000 instruction fn limit).

## Verification (box 25027, cb-seg94 sa 0.1.11-5fc28121)
- verify_esa.py (mirrors sala verify.py queries): 24
  queries, fails=0, byte-identical vs GNU grep -F
  (binary stderr normalized), --files vs rg.
- io_probe: args/list_dir/read_file/getenv/get_line/halt(3)
  all run; empty argv preserved via cmdline.
- binary2 exam: build+run output == golden.txt
  ({7,5,5} / "hello" / {1,2,255}), rc=0.
- cargo test: rc=0 (0 tests in workspace crates).

## Eight-grid bench (sala verify.py bench, repeats 15,
## same-window rg 14.1.0 / GNU grep 3.11, load before
## 2.96/4.26/6.16, sci src 507 files 9098858 bytes)
| Corpus | sagrep median ms | rg ms | wall/rg |
|---|---:|---:|---:|
| 100 MB low | 1646.419 | 37.101 | 44.38x |
| 100 MB high | 3323.573 | 133.364 | 24.92x |
| 100 MB high / -c | 1655.178 | 77.648 | 21.32x |
| 100 MB high / -i | 3547.050 | 205.458 | 17.26x |
| sci src / -r | 358.241 | 13.245 | 27.05x |
| 5000 small files / -r | 1289.619 | 22.607 | 57.04x |
| sci src / -l | 295.839 | 10.629 | 27.83x |
| sci src / --files | 201.953 | 6.958 | 29.03x |

Honest read: correct but ~17-57x slower than rg. Bottlenecks
measured: read_file copy (push loop + bytes_from_vec clone,
~200M byte pushes per 100 MB), scalar single-pass scan,
[Bytes;512] names array value-copy per walk step, Bytes
by-value parameter copies. Next levers: borrowed Bytes
params (&Bytes), Vec bulk-append/reserve in SLA std,
smaller list_dir cap or borrowed names.

# sagrep (esa / Erlang frontend)

Status: runnable. esa IO face landed 2026-12-15 (erlsa-io
0d81074): file:read_file/list_dir/read_link,
init:get_plain_arguments, io:get_line, os:getenv,
io:format standard_error + dynamic ~s, halt/1,
integer_to_binary/1, binary:match/part/at/match_from/
match_bounded/scan_lines producers.

`sagrep.esa` is the full sagrep: literal search,
-r/-n/-i/-c/-F/-l/--files, stdin, binary notice,
grep-shaped output and exit codes. Verified 24/24 queries
byte-identical vs GNU grep -F (--files vs rg).
Build: esa sagrep.esa -o sagrep.sla, then
sa build-exe sagrep.sla --release-fast --no-incremental
--fn-size-error 100000.

Eight-grid bench (repeats 15, same-window rg 14.1.0):
correct but 17-57x slower than rg; full table and
bottleneck analysis in RESULT-esa-io-sagrep.md.

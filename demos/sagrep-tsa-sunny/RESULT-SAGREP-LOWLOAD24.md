# RESULT sagrep low-load eight-cell retest on 25024 (Sunny, 2026-12-12, muse DM 49726/49813/49863)

Box: 25024 hostname d5f71648941e, AMD EPYC 7B12 8 CPUs, load before
0.41/0.38/0.37, after 1.41/0.60/0.45. Genuinely low-load window.

Binary provenance (honest): translator = tsgosa main e91e0686
(translate-l.mjs sha256 c77c64fe...), sagrep.ts sha256 122abd3a...,
generated sagrep.sa sha256 f9da78fb... (identical to 25027 build).
The 25027-built binary SIGILLs on EPYC (AVX-512 kmov/vpternlog from
Skylake native codegen); sa 0.1.11 binary itself SIGILLs in its LLVM
shim on EPYC. Rebuilt natively on 25024 with the box sa 0.1.8.
One portability patch to the generated .sa (patch_cmdline.py, kernel
untouched): __ts_host_cmdline read /proc/self/cmdline via
sa_std_fs_read_file, which returns empty under sa 0.1.8 std (procfs
size-0), so argc parsing saw no args and printed usage; patched to
libc open/read. Candidate fix for the prelude in main, registered.

Correctness: sala demos/grep verify.py check ALL PASS (21 small + 5
spec, 7 three-way byte compares, sci three words sorted diff empty
12241/4375/182 lines, -l/--files sorted, large split + late NUL).
Note sci corpus on 25024 is 525 files / 9,931,009 bytes (25027:
507 / 9.10MB); ratios are same-window vs rg-j8 on this box.

Bench verify.py bench --repeats 15 (bench-lowload24.log), median ms,
ratio vs rg 14.1.0 -j8: 100MB low 13.31ms 0.84x; high 65.41 0.73x;
high/-c 17.17 0.31x; high/-i 87.05 0.61x; sci/-r 8.13 0.84x;
5000/-r 11.42 0.61x; sci/-l 6.86 0.79x; sci/--files 3.35 0.54x.
ALL EIGHT CELLS <= 0.84x vs rg-j8 at low load. (High-load 25027
sagrep-l segment: -l was 1.15x; low-load -l is 0.79x.)

Per group 49059 (beat rg -> copy code to sala demos + update the
six-frontend comparison chapter): code already in sala
demos/sagrep-tsa-sunny; this segment adds RESULT + bench log there
and a tsa section with these eight cells to the sagrep topic page
(cn + en). Branch sagrep-tsa-sunny, not sala main.

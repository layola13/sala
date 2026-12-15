# RESULT esa startup/small pricing (muse 55779)
- startup: single file -c 4ms, --files one dir 6ms.
  Negligible; not the small-tier term.
- small -r strace per file (before): statx 1 (runtime
  list_dir), openat 1.2, readv 2.4 (two-pass normal
  mode reopens), mmap/munmap 3.3, close 1.2.
- Fix: scan_file bit64 print-if-text single pass:
  binary memchr upfront, binary count-only, text
  prints, one open. sagrep normal mode one scan_file.
- verify_esa.py 24/24 fails=0. Eight-grid queued
  load<7; numbers in submission DM.

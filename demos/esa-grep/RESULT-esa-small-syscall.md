# RESULT esa small per-file syscall (muse 55839)
- strace small -r per file: readv 2, mmap/munmap 3,
  openat 1, statx 1 (runtime list), close 1, writev 0.2.
- esa-side: helper obuf 16KiB prefill ran per file
  even with no match. Lazy-init on first printed line.
- Remaining mmap/readv are runtime read_file/list_dir
  allocations; esa side has no further per-file cut
  without runtime change.
- verify_esa.py 24/24 fails=0. Eight-grid queued.

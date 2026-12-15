# RESULT esa patnl guard (muse 55744)
- scan_file raw candidate path lacked patnl check:
  newline pattern could verify across line boundary.
- Guard: scan pattern for 10u8 before raw eligibility;
  patnl routes to scalar window fallback (never matches).
- verify_esa.py 24/24 fails=0; probe: pattern
  "foo\nbar" on foo/bar file count 0 rc 1, foo count 1.

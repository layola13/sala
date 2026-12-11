#!/usr/bin/env python3
"""Check an ordinary wide directory against the previously verified sagrep CLI."""
import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

p = argparse.ArgumentParser(description=__doc__)
for opt in ("binary", "reference", "work"):
    p.add_argument("--" + opt, type=Path, required=True)
a = p.parse_args()
candidate, reference = a.binary.resolve(strict=True), a.reference.resolve(strict=True)
checked = 0
with TemporaryDirectory(prefix="sagrep-owned-small-", dir=a.work) as td:
    root = Path(td)
    for i in range(20):
        d = root / "wide" / f"day {i}"
        d.mkdir(parents=True)
        for size in (65535, 65536, 65537):
            (d / f"text-{size}").write_bytes(b"note\n" + b"x" * (size - 5))
            (d / f"miss-{size}").write_bytes(b"x" * size)
        (d / "later-binary").write_bytes(b"note\n" + b"x" * 24000 + b"\0 end\n")
        (d / "without-final-lf").write_bytes(b"no\nbook note")
        (d / "empty").touch()
    for n in (1, 2, 4, 8):
        opts = dict(cwd=td, env=dict(os.environ, SAGREP_THREADS=str(n), LC_ALL="C"),
                    capture_output=True, check=True, timeout=20)
        for extra in ([], ["-n"], ["-l"], ["-c"]):
            args = ["-r", *extra, "--", "note", "wide"]
            old = subprocess.run([reference, *args], **opts)
            new = subprocess.run([candidate, *args], **opts)
            assert sorted(old.stdout.splitlines(keepends=True)) == sorted(new.stdout.splitlines(keepends=True))
            assert sorted(old.stderr.splitlines(keepends=True)) == sorted(new.stderr.splitlines(keepends=True))
            checked += 1
print(f"{checked} 64 KiB boundary / late-binary / ordinary hit and miss cells pass")

#!/usr/bin/env python3
"""Check complete output and per-file order with both queued and oversized batches."""
from argparse import ArgumentParser
from collections import defaultdict
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

p = ArgumentParser(description=__doc__)
p.add_argument("--binary", required=True, type=Path)
p.add_argument("--work", required=True, type=Path)
a = p.parse_args()
binary = a.binary.resolve(strict=True)

def byfile(data):
    groups = defaultdict(list)
    for line in data.splitlines(keepends=True):
        name, sep, body = line.partition(b":")
        assert sep, line[:64]
        groups[name].append(body)
    return groups

with TemporaryDirectory(prefix="sagrep-publish-", dir=a.work) as tmp:
    root = Path(tmp)
    tree = root / "books"
    tree.mkdir()
    for i in range(40):
        b = tree / f"book {i}"
        b.mkdir()
        for j in range(3):
            lines = [f"chapter {i}/{j}/{n} " + "summer afternoon " * 4 for n in range(80 + (i % 4)*9)]
            (b / f"notes {j}").write_text("\n".join(lines))
    (tree / "book 1/long").write_bytes(b"chapter " + b"q" * 1_100_000 + b"\nlast chapter")
    args = ["-r", "-F", "--", "chapter", "books"]
    reference = subprocess.run(["grep", *args], cwd=tmp, capture_output=True, check=True)
    wanted = byfile(reference.stdout)
    assert reference.stderr == b""
    for threads in (1, 4, 8):
        env = dict(os.environ, LC_ALL="C", SAGREP_THREADS=str(threads))
        direct = subprocess.run([binary, *args], env=env, cwd=tmp, capture_output=True, check=True, timeout=20)
        assert not direct.stderr and byfile(direct.stdout) == wanted
        with (root / "diagnostics").open("wb") as err, subprocess.Popen(
            [binary, *args], env=env, cwd=tmp, stdout=subprocess.PIPE, stderr=err
        ) as proc:
            chunks = []
            while chunk := proc.stdout.read(8192):
                chunks.append(chunk)
                time.sleep(0.0001)
            assert proc.wait(timeout=15) == 0 and byfile(b"".join(chunks)) == wanted
        assert (root / "diagnostics").stat().st_size == 0
print("6 ordinary fast/slow pipe cells passed; full file records, multiplicity and order preserved")

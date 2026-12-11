#!/usr/bin/env python3
"""Ordinary recursive, per-file order, and multi-operand checks across pool sizes."""
from argparse import ArgumentParser
from collections import defaultdict
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

p = ArgumentParser(description=__doc__)
p.add_argument("--binary", type=Path, required=True)
p.add_argument("--work", type=Path, required=True)
a = p.parse_args()
binary = str(a.binary.resolve(strict=True))
args = ["-r", "-F", "--", "glider"]
count = 0

def collect(stdout):
    rows = defaultdict(list)
    for raw in stdout.splitlines(keepends=True):
        name, mark, body = raw.partition(b":")
        assert mark, raw[:50]
        rows[name].append(body)
    return dict(rows)

with TemporaryDirectory(prefix="sagrep-tree-", dir=a.work) as wd:
    base = Path(wd)
    wide = base / "wide"
    for i in range(22):
        d = wide / f"zone {i}"
        d.mkdir(parents=True)
        for j in range(11):
            f = d / (".hidden" if j == 0 else f"repeat {j}.txt")
            f.write_text(f"glider {i}:{j}\nsolo\nlast glider {i}:{j}")
        (d / "inner").mkdir()
        (d / "inner" / "child").write_text("nested glider\n")
        (d / "skip-link").symlink_to("inner")
    # Genuine long path; stays below the filesystem's path limit.
    deeper = wide / "zone 0"
    for i in range(9):
        deeper = deeper / (f"k{i}-" + "q" * 175)
        deeper.mkdir()
    (deeper / "last").write_text("long path glider\n")
    (base / "narrow" / "single").mkdir(parents=True)
    (base / "narrow" / "single" / "glider notes").write_text("only glider\n")
    (base / "mixed").mkdir()
    (base / "mixed" / "file").write_text("glider outside\n")
    (base / "mixed" / "sub").mkdir()
    (base / "mixed" / "sub" / "hidden data").write_text("glider in sub\n")
    (base / "linked").symlink_to("narrow", target_is_directory=True)
    for ops in (["wide"], ["narrow"], ["mixed"], ["linked"], ["wide", "mixed"], ["wide", "not-present"]):
        ref = subprocess.run(["grep", *args, *ops], cwd=wd, capture_output=True, check=False)
        assert ref.returncode == (2 if "not-present" in ops else 0)
        for n in (1, 2, 4, 8):
            env = dict(os.environ, SAGREP_THREADS=str(n), LC_ALL="C")
            q = subprocess.run([binary, *args, *ops], env=env, cwd=wd, capture_output=True, timeout=15)
            assert q.returncode == ref.returncode and collect(q.stdout) == collect(ref.stdout), (ops, n)
            assert bool(q.stderr) == bool(ref.stderr), (ops, n, q.stderr[:80])
            if ref.stderr:
                assert b"not-present" in q.stderr, q.stderr
            count += 1
print(f"{count} recursive root/thread cells pass; exact within-file order, multiplicity, status and expected diagnostic")

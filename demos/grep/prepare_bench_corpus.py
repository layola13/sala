#!/usr/bin/env python3
"""Create the ordinary eight-cell input set on a work disk; requires Python 3.12+."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

SCI = "5d148e5b914c993c58676619e6a19d50ec0a1ca8"
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--sci", type=Path, required=True, help="local sci Git checkout with the pinned commit")
p.add_argument("--out", type=Path, required=True, help="new, not already existing, work-disk directory")
a = p.parse_args()
root = a.out.resolve()
root.mkdir(parents=True, exist_ok=False)
# Only the pinned public src/ snapshot, not an untracked or dirty working tree.
archive = subprocess.check_output(["git", "-C", str(a.sci), "archive", "--format=tar", SCI, "src"])
with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as src:
    src.extractall(path=root, filter="data")

miss = b"0123456789 lorem ipsum dolor sit amet, consectetur adipiscing elit. 1234567890"[:79].ljust(79) + b"\n"
pattern = b"needle-xyz"
hit = pattern + miss[len(pattern):]
for name, interval in (("low.txt", 10_000), ("high.txt", 2)):
    block = (hit + miss * (interval - 1)) * (10000 // interval)
    with (root / name).open("wb") as out:
        for _ in range(125):
            out.write(block)
for d in range(100):
    folder = root / "small" / f"dir-{d:03d}"
    folder.mkdir(parents=True)
    for i in range(50):
        first = b"static const struct allocator *shared_allocator;\n" if i % 5 == 0 else miss
        (folder / f"unit-{i:02d}.c").write_bytes(first + miss * (i % 19 + 2))

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

manifest = {}
for name in ("low.txt", "high.txt", "src", "small"):
    entry = root / name
    files = [entry] if entry.is_file() else sorted(p for p in entry.rglob("*") if not p.is_symlink() and p.is_file())
    combined = hashlib.sha256()
    for f in files:
        combined.update(f"{digest(f)}  {f.relative_to(root).as_posix()}\n".encode())
    manifest[name] = {"files": len(files), "bytes": sum(p.stat().st_size for p in files),
                      "manifest_sha256": combined.hexdigest(),
                      "file_sha256": digest(entry) if entry.is_file() else None}
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
expected = Path(__file__).parent / "evidence/2026-12-11-cloud/fixtures.json"
if manifest != json.loads(expected.read_text()):
    raise SystemExit("input digest mismatch; do not score these fixtures")
print(f"verified {sum(row['files'] for row in manifest.values())} fixture files and all four corpus digests")

#!/usr/bin/env python3
"""Compare complete Linux processes and drain every timed byte. Work directories must be new."""
import argparse
import csv
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import time

if not __debug__:
    raise SystemExit("Correctness guards require Python without -O or PYTHONOPTIMIZE.")

CELLS = ["low", "high", "count", "insensitive", "recursive", "small", "list", "files"]
BLOOD_SHA = "e1aa45f3da3e555dc3f527d966c91f3a3d182172fea065641beec6cd7240e8a7"
FIELDS = ("cell round order arm utc wall_ns user_s sys_s major_faults minor_faults "
          "load1 exit expected_stdout_bytes canonical_sha256").split()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def argv(tag, cell, root, binary):
    blood = tag == "blood"
    options = ["-F", "--no-config", "--no-unicode", "--color=never", "--no-heading"] if blood else []
    if cell in CELLS[4:]:
        folder = root / ("small" if cell == "small" else "src")
        if cell == "files":
            return folder, [binary, "--files", *(["--hidden", "--no-ignore", "-j8"] if blood else []), "--", "."]
        recursive = ["--hidden", "--no-ignore", "--with-filename", "-j", "8"] if blood else ["-r"]
        return folder, [binary, *options, *(["-l"] if cell == "list" else []), *recursive, "--", "allocator", "."]
    flags = {"count": ["-c"], "insensitive": ["-i"]}.get(cell, [])
    pattern = "NEEDLE-XYZ" if cell == "insensitive" else "needle-xyz"
    return root, [binary, *options, *flags, "--", pattern, "low.txt" if cell == "low" else "high.txt"]


def canonical_bytes(cell, output):
    if cell in CELLS[4:]:
        return b"\n".join(sorted(row.removeprefix(b"./") for row in output.split(b"\n")))
    return output


def pin(cpus):
    return lambda: os.sched_setaffinity(0, cpus)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("old", "candidate", "bgrep", "fixtures", "out"):
        p.add_argument("--" + name, type=Path, required=name != "candidate")
    p.add_argument("--rounds", type=int, default=15)
    p.add_argument("--cells", default=",".join(CELLS))
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--cpus", default="0,1,2,3,4,5,6,7", help="comma-separated searcher CPU IDs")
    p.add_argument("--drain-cpu", type=int, default=8, help="report explicitly if this CPU is shared with a searcher")
    a = p.parse_args()
    root = a.fixtures.resolve(strict=True)
    cpus = set(map(int, a.cpus.split(",")))
    desired = a.cells.split(",")
    assert cpus and (cpus | {a.drain_cpu}) <= os.sched_getaffinity(0), "requested CPUs are unavailable"
    assert a.rounds >= 1 and len(set(desired)) == len(desired) and set(desired) <= set(CELLS)
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    td, home, check = out / "scratch", out / "home", out / "check"
    for directory in (td, home, check):
        directory.mkdir()
    os.sched_setaffinity(0, cpus)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("RIPGREP_", "BGREP_", "SAGREP_"))}
    env.update(LC_ALL="C", HOME=str(home), TMPDIR=str(td))
    bins = {"old": a.old.resolve(strict=True), "blood": a.bgrep.resolve(strict=True)}
    if a.candidate:
        bins["candidate"] = a.candidate.resolve(strict=True)
    assert digest(bins["blood"]) == BLOOD_SHA
    assert subprocess.check_output([bins["blood"], "--version"], env=env).split()[:2] == [b"bgrep", b"0.1.7"]
    meta = {"bins": {k: digest(v) for k, v in bins.items()}, "cpu": sorted(cpus), "drain_cpu": a.drain_cpu,
            "drain_shared": a.drain_cpu in cpus, "fixtures": json.loads((root / "manifest.json").read_text()),
            "rounds": a.rounds, "cells": desired, "time": "start to final EOF/done"}
    (out / "inputs.json").write_text(json.dumps(meta, indent=2) + "\n")
    orders = list(itertools.permutations(["old", "blood", "candidate"])) if a.candidate else [("old", "blood"), ("blood", "old")]
    errors = check / "stderr.log"
    with (out / "rows.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for cell in desired:
            expected = None
            for tag, binary in bins.items():
                cwd, command = argv(tag, cell, root, binary)
                q = subprocess.run(command, cwd=cwd, env=env, preexec_fn=pin(cpus), capture_output=True, timeout=90)
                assert q.returncode == 0 and q.stderr == b"", (cell, tag, q.returncode, q.stderr[:120])
                value = hashlib.sha256(canonical_bytes(cell, q.stdout)).hexdigest()
                if expected is None:
                    expected = (len(q.stdout), value)
                else:
                    assert value == expected[1], (cell, tag, value, expected)
            del q
            for i in range(-1, a.rounds):
                order = orders[(i + CELLS.index(cell) + a.offset) % len(orders)]
                for j, tag in enumerate(order, 1):
                    cwd, command = argv(tag, cell, root, bins[tag])
                    drain = subprocess.Popen(["dd", "of=/dev/null", "bs=1M", "status=none"], stdin=subprocess.PIPE,
                                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env,
                                             preexec_fn=pin({a.drain_cpu}))
                    utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    load1, start = os.getloadavg()[0], time.perf_counter_ns()
                    try:
                        with errors.open("wb") as err:
                            child = subprocess.Popen(command, cwd=cwd, env=env, stdout=drain.stdin, stderr=err)
                            drain.stdin.close()
                            _, status, usage = os.wait4(child.pid, 0)
                            child.returncode = os.waitstatus_to_exitcode(status)
                        assert drain.wait() == 0 and child.returncode == 0 and errors.stat().st_size == 0
                        elapsed = time.perf_counter_ns() - start
                    finally:
                        if drain.poll() is None:
                            drain.terminate()
                            drain.wait()
                    if i >= 0:
                        writer.writerow(dict(cell=cell, round=i+1, order=j, arm=tag, utc=utc, wall_ns=elapsed,
                                             user_s=usage.ru_utime, sys_s=usage.ru_stime, major_faults=usage.ru_majflt,
                                             minor_faults=usage.ru_minflt, load1=load1, exit=child.returncode,
                                             expected_stdout_bytes=expected[0], canonical_sha256=expected[1]))
                        f.flush()
            print("completed", cell, a.rounds, "rounds", flush=True)


if __name__ == "__main__":
    main()

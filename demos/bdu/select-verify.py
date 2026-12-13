#!/usr/bin/env python3
"""Selection differential for sadu dirs top-N (bdu 51163, model M).

Rebuilds every GT case tree (distinct/exhaustive/tops/small,
3988 cells), runs the candidate binary with
  --sort name --json --top T
and compares the top_dirs set against two oracles:
  GT    recorded bdu 0.1.1 sets in gt/*.json (collected from the
        ground-truth binary, never from sadu output);
  PROTO sadu_proto.sadu_select on the actually-observed readdir
        order of the rebuilt tree (implementation-fidelity check:
        must be 3988/3988 regardless of filesystem order).
Also runs the model counterexample probes (silent acceptance /
mistranslation / false rejection) and exhaustive small-n
invariants. Exit 1 on any fidelity or probe failure.
"""
import json, os, random, shutil, subprocess, sys, itertools

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from sadu_proto import sadu_select, TAB

BIN = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "sadu")
TREE = "/tmp/sadu-select-tree"

def cells_from(path, kind):
    data = json.load(open(path)); out = []
    for c in data:
        if kind == "small":
            dirs = [(f"d{i}", 8192 + u * 8192) for i, u in enumerate(c["perm"])]
            ts = (2, 3, 4)
        else:
            dirs = [(n, s) for n, s in c["dirs"]]
            ts = (2, 3, 4, 5) if kind == "tops" else (2, 3)
        for t in ts:
            k = f"gt{t}"
            if k in c and t <= len(dirs):
                out.append((dirs, t, c[k]))
    return out

SETS = {
    "cells": cells_from(os.path.join(ROOT, "gt/distinct.json"), "x")
             + cells_from(os.path.join(ROOT, "gt/exhaustive.json"), "x"),
    "tops": cells_from(os.path.join(ROOT, "gt/tops.json"), "tops"),
    "small": cells_from(os.path.join(ROOT, "gt/small.json"), "small"),
}

def build_tree(dirs):
    shutil.rmtree(TREE, ignore_errors=True)
    os.makedirs(TREE)
    for name, disk in dirs:
        d = os.path.join(TREE, name)
        os.makedirs(d)
        with open(os.path.join(d, "f"), "wb") as fh:
            fh.write(b"x" * (disk - 7192))

def actual_dirs():
    out = []
    for e in os.scandir(TREE):
        if not e.is_dir(follow_symlinks=False):
            continue
        tot = os.stat(e.path).st_blocks * 512
        for fe in os.scandir(e.path):
            tot += os.stat(fe.path).st_blocks * 512
        out.append((e.name, tot))
    return out

def cand_dirs(top):
    r = subprocess.run([BIN, "--sort", "name", "--json", "--top", str(top), TREE],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return sorted(os.path.basename(e["path"]) for e in json.loads(r.stdout)["top_dirs"])

# group cells by case (dirs tuple) to build each tree once
cases = {}
for sname, cs in SETS.items():
    for dirs, t, g in cs:
        cases.setdefault((sname, tuple(dirs)), []).append((t, g))

gt_score = {k: [0, len(v)] for k, v in SETS.items()}
fid_score = {k: [0, len(v)] for k, v in SETS.items()}
order_match = 0; order_total = 0; disk_match = 0
fails = []
for (sname, dirs_t), tgs in cases.items():
    dirs = list(dirs_t)
    build_tree(dirs)
    act = actual_dirs()
    order_total += 1
    if [n for n, _ in act] == [n for n, _ in dirs]:
        order_match += 1
    if act == dirs:
        disk_match += 1
    for t, g in tgs:
        got = cand_dirs(t)
        proto = sadu_select(act, t, True)
        if got == g:
            gt_score[sname][0] += 1
        if got == proto:
            fid_score[sname][0] += 1
        elif len(fails) < 10:
            fails.append((sname, dirs, t, g, proto, got))

for name in SETS:
    print(f"GT {name}={gt_score[name][0]}/{gt_score[name][1]} "
          f"FIDELITY {name}={fid_score[name][0]}/{fid_score[name][1]}", flush=True)
print(f"GT combined={sum(v[0] for v in gt_score.values())}/3988 "
      f"FIDELITY combined={sum(v[0] for v in fid_score.values())}/3988")
print(f"ORDER match={order_match}/{order_total} DISK match={disk_match}/{order_total}")
for f in fails:
    print("FIDFAIL", f)

# --- model counterexample probes ---
pfails = []
def probe(name, cond):
    print("PROBE " + name + " " + ("PASS" if cond else "FAIL"), flush=True)
    if not cond:
        pfails.append(name)

random.seed(51163); ok = True
for _ in range(2000):
    n = random.randint(1, 9)
    dirs = [(f"n{random.randint(0,20)}_{i}", random.choice([8192, 16384, 24576])) for i in range(n)]
    t = random.randint(1, n)
    sel = sadu_select(dirs, t, True)
    pin = min(x[0] for x in dirs)
    if (t >= 2 and pin not in sel) or len(sel) != t or len(set(sel)) != t:
        ok = False; break
probe("pin_size_nodup_random2000", ok)
probe("empty", sadu_select([], 2, True) == [])
probe("t0", sadu_select([("a", 8192)], 0, True) == [])
probe("t_gt_n", sadu_select([("b", 8192), ("a", 16384)], 5, True) == ["a", "b"])
probe("single", sadu_select([("a", 8192)], 1, True) == ["a"])
probe("equal_sizes_pin", "a" in sadu_select([("b", 8192), ("a", 8192), ("c", 8192)], 2, True))
err = 0
for cs in SETS.values():
    for dirs, t, g in cs:
        try:
            sadu_select(dirs, t, True)
        except Exception:
            err += 1
probe("gt_cells_no_exception", err == 0)
sm = SETS["small"]
m_ok = sum(1 for dirs, t, g in sm if sadu_select(dirs, t, True) == g)
o_ok = sum(1 for dirs, t, g in sm if sadu_select(dirs, t, False) == g)
probe(f"fallback_small_gain_{o_ok}_to_{m_ok}", m_ok == 84 and o_ok == 76)

# exhaustive small-n invariants (expectations from spec, not proto output)
exp = [False] * 27
for i in [9, 10, 11, 18, 19, 20, 26]:
    exp[i] = True
probe("tab_matches_bits", TAB == exp)
names = ["a", "b", "c", "d", "e"]; bad = 0; ncases = 0
for n in range(0, 6):
    for perm in itertools.permutations(names[:n]):
        for sizes in itertools.product([1, 2], repeat=n):
            dirs = list(zip(perm, sizes))
            for t in range(0, n + 2):
                ncases += 1
                r1 = sadu_select(dirs, t, True)
                r0 = sadu_select(dirs, t, False)
                if len(r1) != min(max(t, 0), n) or len(set(r1)) != len(r1):
                    bad += 1; continue
                if n > 0 and 2 <= t < n and min(perm) not in r1:
                    bad += 1; continue
                if n > 4 and r1 != r0:
                    bad += 1; continue
print(f"exhaustive cases={ncases} bad={bad}")
probe("exhaustive_n_le5_invariants", bad == 0)

fid_ok = sum(v[0] for v in fid_score.values()) == 3988
gt_tot = sum(v[0] for v in gt_score.values())
print(f"SELECT_DONE fidelity_ok={fid_ok} gt_combined={gt_tot} probe_fails={pfails}")
sys.exit(0 if fid_ok and not pfails else 1)

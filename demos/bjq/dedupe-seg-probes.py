#!/usr/bin/env python3
# dedupe segment probes: threshold boundaries, pow2 table boundaries,
# near-capacity quadratic fallback, slot11 rewind reuse, adversarial keys.
# Differential vs live bjq on rc+stdout, both sajq backends.
import subprocess, sys, hashlib
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"; CWD="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
def run(b,f,inp):
    p=subprocess.run([b,f],input=inp.encode(),capture_output=True,cwd=CWD,timeout=300)
    return p.returncode,p.stdout
def obj(pairs): return "{"+",".join(f'"{k}":{v}' for k,v in pairs)+"}"
CELLS=[]
# threshold boundary: unique count around 96 with dups sprinkled
for n in [94,95,96,97,98,99,128,129]:
    pairs=[(f"k{i%max(1,n//2)}",i) for i in range(n)]
    CELLS.append((f"thr-{n}",".",obj(pairs)))
    CELLS.append((f"thr-{n}-len","length",obj(pairs)))
# pow2 table boundaries: unique counts near 128/256/512/1024 with dup tails
for u in [127,128,129,255,256,257,511,512,513,1023,1024,1025]:
    pairs=[(f"u{i}",i) for i in range(u)]+[(f"u{i%7}",9000+i) for i in range(50)]
    CELLS.append((f"pow2-{u}",".",obj(pairs)))
# all-same key large (hash single slot chain)
CELLS.append(("samekey-100k",".a",obj([("a",i) for i in range(100000)])))
# same-prefix long keys differing at last byte
CELLS.append(("prefix-5k","length",obj([("x"*200+str(i),i) for i in range(5000)])))
# long keys 5k bytes
CELLS.append(("longkey-2k","length",obj([("y"*5000+str(i),i) for i in range(2000)])))
# construction path large
CELLS.append(("ctor-5k","length","[range(5000) | {k:., k:(.+1)}][0]"))
CELLS.append(("fromentries-5k","length","[range(5000) | {key:(\"k\"+tostring), value:.}] | from_entries"))
CELLS.append(("fromentries-dup5k",".k7","[range(5000) | {key:(\"k\"+(.%50|tostring)), value:.}] | from_entries"))
# slot11 rewind reuse: many dup-heavy objects; without rewind pairs cap
# would exhaust at 8388608 raw pairs; with rewind only uniq pairs persist.
CELLS.append(("rewind-many","length","[range(300000) | {a:1,a:2,a:3,a:4,a:5,a:6,a:7,a:8}]"))
CELLS.append(("rewind-many-val",".[299999].a","[range(300000) | {a:1,a:2,a:3,a:4,a:5,a:6,a:7,a:8}]"))
CELLS.append(("rewind-ctor","length","[range(200000) | {a:1,a:2,b:3,b:4}]"))
# near-capacity fallback: accumulate pairs close to cap via input array of
# 1-pair objects (4194236 objs ok), then a dup-heavy object via ctor whose
# dedupe tail may not fit -> quadratic fallback must stay correct.
CELLS.append(("fallback-mix","length","[range(4000000) | {k:1}] | length"))
# keys with escapes/NUL at scale
CELLS.append(("esc-scale","length",obj([(f"k\\u00{i%10}",i) for i in range(2000)])))
CELLS.append(("nul-scale","length","{"+",".join(f'"a\\u0000{i%100}":{i}' for i in range(2000))+"}"))
fails=0
for name,f,inp in CELLS:
    grc,gout=run(BJQ,f,inp)
    for b in ["./sajq","./sajq-asm"]:
        rc,out=run(b,f,inp)
        ok = rc==grc and out==gout
        if not ok:
            fails+=1
            print(f"FAIL {name} {b}: rc={rc} grc={grc} out_sha={hashlib.sha256(out).hexdigest()[:12]} gout_sha={hashlib.sha256(gout).hexdigest()[:12]}",flush=True)
        else:
            print(f"MATCH {name} {b}",flush=True)
print(f"TOTAL cells={len(CELLS)} fails={fails}",flush=True)
sys.exit(1 if fails else 0)

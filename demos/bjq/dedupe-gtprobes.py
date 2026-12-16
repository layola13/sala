#!/usr/bin/env python3
# dedupe_pairs GT semantics pin: duplicate-key behaviour vs live bjq.
# Cells cover parse-path dups, construction-path dups, from_entries,
# escape-decoded key identity, order preservation, and scale correctness.
# Compares rc + stdout bytes for sajq (llvm) and sajq-asm against bjq GT.
import json, subprocess, sys, hashlib

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
SAJQ = "./sajq"
SAJQ_ASM = "./sajq-asm"
CWD = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"

def run(binpath, filt, inp):
    p = subprocess.run([binpath, filt], input=inp.encode(), capture_output=True, cwd=CWD, timeout=120)
    return p.returncode, p.stdout, p.stderr

big = "{" + ",".join(f'"k{i%1000}":{i}' for i in range(2000)) + "}"
samekey = "{" + ",".join(f'"a":{i}' for i in range(5000)) + "}"
longkey = "x" * 40

CELLS = [
    # (name, filter, input)
    ("parse-dup-basic", ".", '{"a":1,"b":2,"a":3}'),
    ("parse-dup-order", ".", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("parse-dup-triple", ".", '{"x":1,"x":2,"x":3}'),
    ("parse-dup-escape-id", ".", '{"a":1,"\\u0061":2}'),
    ("parse-dup-empty-key", ".", '{"":1,"":2,"a":3}'),
    ("parse-dup-prefix", ".", '{"ab":1,"abc":2,"ab":3}'),
    ("parse-dup-nul-key", ".", '{"a\\u0000b":1,"a":2,"a\\u0000b":3}'),
    ("parse-dup-longkey", ".", '{"%s":1,"y":2,"%s":3}' % (longkey, longkey)),
    ("parse-dup-unicode", ".", '{"\\u00e9":1,"é":2}'),
    ("parse-dup-nested", ".", '{"o":{"k":1,"k":2},"o":{"z":9}}'),
    ("parse-dup-falsy-vals", ".", '{"a":null,"a":false,"a":0}'),
    ("dup-to-entries", "to_entries", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("dup-keys-unsorted", "keys_unsorted", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("dup-length", "length", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("dup-del", "del(.a)", '{"a":1,"b":2,"a":3}'),
    ("dup-arith", ".a + .b", '{"a":1,"b":2,"a":3}'),
    ("dup-has", 'has("a")', '{"a":1,"a":2}'),
    ("dup-getpath", 'getpath(["a","b"])', '{"a":{"b":1,"b":2}}'),
    ("ctor-dup", "{a:1,b:2,a:3}", "null"),
    ("ctor-dup-computed", '{("k"):1,("k"):2}', "null"),
    ("ctor-dup-inputkey", "{(.k):1,(.k):2,b:3}", '{"k":"a"}'),
    ("fromentries-dup", "from_entries", '[{"key":"a","value":1},{"key":"b","value":2},{"key":"a","value":3}]'),
    ("fromentries-dup-caps", "from_entries", '[{"Key":"a","Value":1},{"key":"a","value":2}]'),
    ("withentries-dup", "with_entries(.)", '{"b":1,"a":2,"b":3}'),
    ("roundtrip-entries", "to_entries | from_entries", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("merge-star", '. * {"a":2}', '{"a":1}'),
    ("merge-plus", '. + {"a":2,"b":3}', '{"a":1,"a":9}'),
    ("assign-after-dup", ".a = 5", '{"a":1,"a":2}'),
    ("map-ctor-dup", "map({k:.,k:(.+10)})", "[1,2]"),
    ("reduce-assign", 'reduce range(3) as $i ({}; .["k"]=$i)', "null"),
    ("parse-dup-newline-key", ".", '{"\\n":1,"\\u000a":2}'),
    ("parse-dup-surrogate", ".", '{"\\ud83d\\ude00":1,"😀":2}'),
    ("parse-dup-quote-key", ".", '{"a\\"b":1,"a\\"b":2}'),
    ("parse-dup-numkeys", ".", '{"1":1,"01":2,"1":3}'),
    ("parse-dup-case", ".", '{"A":1,"a":2,"A":3}'),
    ("parse-dup-spacekey", ".", '{" ":1," ":2}'),
    ("parse-dup-deep", ".", '{"l1":{"l2":{"l3":{"k":1,"k":2}}}}'),
    ("array-of-dups", "map(.a)", '[{"a":1,"a":2},{"a":3,"a":4}]'),
    ("dup-sortby-key", "to_entries | sort_by(.key)", '{"b":1,"a":2,"b":3,"c":4,"a":5}'),
    ("dup-withentries-select", 'with_entries(select(.key != "a"))', '{"a":1,"b":2,"a":3}'),
    ("fromentries-badkey", "from_entries", '[{"key":"a","value":1},{"key":2,"value":3}]'),
    ("ctor-nullkey-err", "{a:1,(.x.y):2}", "null"),
    ("scale-2000-dups", ".", big),
    ("scale-2000-length", "length", big),
    ("scale-samekey-5000", ".", samekey),
    ("scale-samekey-val", ".a", samekey),
]

def main():
    fails = 0
    for name, filt, inp in CELLS:
        grc, gout, gerr = run(BJQ, filt, inp)
        for label, binpath in (("llvm", SAJQ), ("asm", SAJQ_ASM)):
            rc, out, err = run(binpath, filt, inp)
            ok = (rc == grc) and (out == gout)
            if not ok:
                fails += 1
                print(f"DIFF {name} [{label}] gt_rc={grc} rc={rc} gt_out={gout[:120]!r} out={out[:120]!r} gt_sha={hashlib.sha256(gout).hexdigest()[:12]} sha={hashlib.sha256(out).hexdigest()[:12]}")
            else:
                print(f"MATCH {name} [{label}] rc={rc} out_sha={hashlib.sha256(out).hexdigest()[:12]}")
    print(f"TOTAL cells={len(CELLS)} runs={len(CELLS)*2} fails={fails}")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())

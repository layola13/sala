import subprocess
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BINS=["./sajq","./sajq-asm"]
CELLS=[
 ("del-present-null","del(.z.y)", "{\"z\":null}"),
 ("del-deep-missing","del(.a.b.c)", "{}"),
 ("upd-missing-empty-nested",".z.y |= empty", "{}"),
 ("upd-present-null-empty",".z.y |= empty", "{\"z\":null}"),
 ("upd-missing-null",".z |= null", "{}"),
 ("upd-missing-null-nested",".z.y |= null", "{}"),
 ("del-neg-oob-nested","del(.z[-1])", "{}"),
 ("pipe-mixed-comma","(.c | (.x, .[0])) = 9", "{\"c\":{\"x\":1,\"0\":2}}"),
 ("pipe-expr-str","(.c | .[\"x\" + \"\"]) = 9", "{\"c\":{\"x\":1}}"),
 ("pipe-recurse2","(.a | ..) = 0", "{\"a\":{\"a\":{\"b\":1},\"b\":2}}"),
 ("compound-dup-rhs","(.a, .a) += .a", "{\"a\":1}"),
 ("compound-alt-dup","(.a, .a) //= 5", "{\"a\":false}"),
 ("assign-in-binop","(.a = 9) + 1", "{\"a\":1}"),
 ("assign-neg","-(.a = 9)", "{\"a\":1}"),
 ("upd-nested-assign2",".c |= (.x = 9)", "{\"c\":{\"x\":1,\"y\":2}}"),
 ("del-slice-missing","del(.z[0:1])", "{}"),
 ("assign-slice-expr",".b[0:.a] = [9,9]", "{\"a\":2,\"b\":[1,2,3]}"),
 ("pipe-identity-bracket","(.b | .[0] | .x) = 0", "{\"b\":[{\"x\":1}]}"),
 ("try-pipe-path","try ((.b | .[0]) = 0) catch .", "{\"b\":[1,2,3]}"),
 ("multi-rhs-assign",".a = (1,2) | .a", "{\"a\":0}"),
]
fails=0
for name,filt,inp in CELLS:
    g=subprocess.run([BJQ,"-c",filt],input=inp,capture_output=True,text=True)
    for b in BINS:
        r=subprocess.run([b,"-c",filt],input=inp,capture_output=True,text=True)
        if (r.returncode,r.stdout)!=(g.returncode,g.stdout):
            fails+=1
            print(f"FAIL {name} {b} filt={filt!r} gt=({g.returncode},{g.stdout!r}) got=({r.returncode},{r.stdout!r})")
print(f"cells={len(CELLS)} fails={fails}")

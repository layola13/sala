#!/usr/bin/env python3
"""sajq seg3 prep-9: buf5 accessor inlining on top of prep-8 buf4.

Base: sajq-buf4-proto-53354/sajq.sla (checkpoint 87c4974).
The asm backend does not inline, so every st_get/node_get/ast_get call
site pays full call overhead; eval dispatch and parse loops hit these
per node/byte. Textual inline of the let-form sites with simple
arguments (var or literal index, literal field/slot):

  let X: u64 = st_get(st, N);      -> let X: u64 = 0; LOAD64_AT(X, OFFSET_PTR(st, N * 8));
  let X: u64 = node_get(st, I, F); -> let X: u64 = 0; LOAD64_AT(X, OFFSET_PTR(OFFSET_PTR(st, 4096), (I * 4 + F) * 8));
  let X: u64 = ast_get(st, I, F);  -> same with asts base 301989888.

Nested-argument sites (call inside the index) are left untouched.
f_skip_ws/f_varname/f_peek rewritten to hoist ftext_ptr once and read
bytes/slots directly. Semantics identical: same slots, same order.
"""
import pathlib, re

SRC = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354/sajq.sla")
DST = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf5-proto-53354/sajq.sla")
s = SRC.read_text(encoding="utf-8")

def subn(pat, repl, expect_min):
    global s
    s, n = re.subn(pat, repl, s)
    assert n >= expect_min, (pat, n)
    return n

n1 = subn(r"let ([a-z_][a-z_0-9]*): u64 = st_get\(st, ([0-9]+)\);",
          r"let \1: u64 = 0; LOAD64_AT(\1, OFFSET_PTR(st, \2 * 8));", 300)
n2 = subn(r"let ([a-z_][a-z_0-9]*): u64 = node_get\(st, ([a-z_][a-z_0-9]*|[0-9]+), ([0-9]+)\);",
          r"let \1: u64 = 0; LOAD64_AT(\1, OFFSET_PTR(OFFSET_PTR(st, 4096), (\2 * 4 + \3) * 8));", 200)
n3 = subn(r"let ([a-z_][a-z_0-9]*): u64 = ast_get\(st, ([a-z_][a-z_0-9]*|[0-9]+), ([0-9]+)\);",
          r"let \1: u64 = 0; LOAD64_AT(\1, OFFSET_PTR(OFFSET_PTR(st, 301989888), (\2 * 4 + \3) * 8));", 50)
print("inlined st_get", n1, "node_get", n2, "ast_get", n3)

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)

rep("""fn f_skip_ws(st: ptr) -> i32 {
    let len: u64 = 0; LOAD64_AT(len, OFFSET_PTR(st, 22 * 8));
    let pos: u64 = 0; LOAD64_AT(pos, OFFSET_PTR(st, 23 * 8));
    let again: i32 = 1;
    while again != 0 {
        while pos < len && is_ws(f_byte(st, pos)) != 0 { pos = pos + 1; }
        if pos < len && f_byte(st, pos) == 35 {
            while pos < len && f_byte(st, pos) != 10 { pos = pos + 1; }
        };
        if pos >= len || f_byte(st, pos) != 35 { again = 0; };
    }
    st_set(st, 23, pos);
    return 0;
}""",
"""fn f_skip_ws(st: ptr) -> i32 {
    let ft: ptr = ftext_ptr(st);
    let len: u64 = 0; LOAD64_AT(len, OFFSET_PTR(st, 22 * 8));
    let pos: u64 = 0; LOAD64_AT(pos, OFFSET_PTR(st, 23 * 8));
    let again: i32 = 1;
    while again != 0 {
        while pos < len && (AT_BYTE(ft, pos) == 32 || AT_BYTE(ft, pos) == 9 || AT_BYTE(ft, pos) == 10 || AT_BYTE(ft, pos) == 13) { pos = pos + 1; }
        if pos < len && AT_BYTE(ft, pos) == 35 {
            while pos < len && AT_BYTE(ft, pos) != 10 { pos = pos + 1; }
        };
        if pos >= len || AT_BYTE(ft, pos) != 35 { again = 0; };
    }
    STORE64_AT(OFFSET_PTR(st, 23 * 8), pos);
    return 0;
}""")

rep("""fn f_peek(st: ptr) -> u64 {
    let pos: u64 = 0; LOAD64_AT(pos, OFFSET_PTR(st, 23 * 8));
    if pos >= st_get(st, 22) { return 0; };
    return f_byte(st, pos);
}""",
"""fn f_peek(st: ptr) -> u64 {
    let pos: u64 = 0; LOAD64_AT(pos, OFFSET_PTR(st, 23 * 8));
    let len: u64 = 0; LOAD64_AT(len, OFFSET_PTR(st, 22 * 8));
    if pos >= len { return 0; };
    return AT_BYTE(ftext_ptr(st), pos);
}""")

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_text(s, encoding="utf-8")
print("wrote", DST)

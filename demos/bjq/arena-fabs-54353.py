#!/usr/bin/env python3
"""54353 landing transform (muse 54551 ruling): arena scale S=4 + fabs.

Arena: nodes/childs/pairs/strs/scratch/list0-3 partitions and caps x4,
literal-cache multiplier synced to new list cap 8388608 (> node cap
8388480), out-buffer base/threshold moved with strs end, cli_buf keeps
its old offset relative to list3. asts/astpairs/fstrs/env/defs/scope
unchanged. Layout (bytes):
  nodes 4096 cap8388480 | childs 268439552 cap16000000 guard
  pairs 402657280 cap8388608 | strs 603983872 cap536870912
  scratch 1140854784 cap8388608 | asts 1207963648 | astpairs 1216352256
  fstrs 1220546560 | list0-2 1224740864 stride67108864 cap8388608
  env 1426067456 | defs 1434456064 | scope 1438650368
  list3 1442844672 cap8388608 | cli 1454968704 | arena 1509953536

fabs: new ast kind 124, jq semantics (always computed, -0 -> 0),
non-number -> error 65 (sajq absolute-value wording).
"""
import re, sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def rep(old, new, n):
    global s
    c = s.count(old)
    assert c == n, "count %d != %d for: %s" % (c, n, old[:80])
    s = s.replace(old, new)

def num(old, new, n):
    global s
    pat = re.compile(r"(?<![0-9])%s(?![0-9])" % old)
    c = len(pat.findall(s))
    assert c == n, "num count %d != %d for %s" % (c, n, old)
    s = pat.sub(new, s)

# --- selective 2097152: caps + cache multiplier (scope offsets stay) ---
rep("""    if len >= 2097152 {
        STORE64_AT(OFFSET_PTR(st, 34 * 8), 5);""",
"""    if len >= 8388608 {
        STORE64_AT(OFFSET_PTR(st, 34 * 8), 5);""", 1)  # scratch_push
rep("""    if len >= 2097152 {
        st_set(st, 34, 5);""",
"""    if len >= 8388608 {
        st_set(st, 34, 5);""", 1)  # list_push
rep("if start + count > 2097152 { STORE64_AT(OFFSET_PTR(st, 34 * 8), 5); return _t90; };",
    "if start + count > 8388608 { STORE64_AT(OFFSET_PTR(st, 34 * 8), 5); return _t90; };", 1)
rep("""    if start + count > 2097152 {
        st_set(st, 17, mark);""",
"""    if start + count > 8388608 {
        st_set(st, 17, mark);""", 1)
rep("if start + pair_count > 2097152 { return runtime_err(st); };",
    "if start + pair_count > 8388608 { return runtime_err(st); };", 1)
rep("if idx >= 2097152 { return runtime_err(st); };",
    "if idx >= 8388608 { return runtime_err(st); };", 1)
rep("if cached / 2097152 == gen && cached % 2097152 != 0 {",
    "if cached / 8388608 == gen && cached % 8388608 != 0 {", 1)
rep("return list_push(st, outsel, cached % 2097152 - 1);",
    "return list_push(st, outsel, cached % 8388608 - 1);", 1)
rep("ast_set(st, ast, 3, gen * 2097152 + v + 1)",
    "ast_set(st, ast, 3, gen * 8388608 + v + 1)", 1)
# stale comment numbers
rep("""    // collection cap semantics: truncated at scratch capacity 2097152
    // with err slot 34 set to 5.""",
"""    // collection cap semantics: truncated at scratch capacity
    // with err slot 34 set to 5.""", 2)
rep("""    // 54353 defect2 structural elimination (rehearse): digits are span-offset
    // direct emission, no scratch collection happens here, so the old
    // 2097152 scratch-cap truncation of total is removed; prec/point
    // placement use the real total. Outer bound remains strs 134217728.""",
"""    // 54353 defect2 structural elimination: digits are span-offset
    // direct emission, no scratch collection happens here, so the old
    // scratch-cap truncation of total is removed; prec/point
    // placement use the real total. Outer bound remains strs capacity.""", 2)

# --- global caps ---
num("2097024", "8388480", 1)       # node cap
num("134217728", "536870912", 37)  # strs cap (39 occurrences minus 2 in sercap comments above)
num("125824768", "528482304", 3)   # out-buffer bypass threshold (strs cap - 8MiB)
num("4000000", "16000000", 26)     # childs guards

# --- region offsets ---
num("67108864", "268439552", 2)    # childs
num("100663296", "402657280", 14)  # pairs
num("150994944", "603983872", 22)  # strs
num("285212672", "1140854784", 7)  # scratch
num("301989888", "1207963648", 65) # asts
num("310378496", "1216352256", 1)  # astpairs
num("314572800", "1220546560", 2)  # fstrs
num("318767104", "1224740864", 1)  # list0 base
num("16777216", "67108864", 1)     # list stride
num("369098752", "1426067456", 1)  # env
num("377487360", "1434456064", 1)  # defs
num("381681664", "1438650368", 1)  # scope
num("385875968", "1442844672", 1)  # list3
num("398000000", "1454968704", 1)  # cli_buf (list3 + 12124032, as before)
num("276824064", "1132466176", 4)  # out buffer (strs end - 8MiB)
num("402653184", "1509953536", 1)  # arena malloc

# layout documentation at region definitions
rep("""fn nodes_buf(st: ptr) -> ptr { return region(st, 4096); }""",
"""// Arena layout (54353 S=4 scale): nodes 4096 cap 8388480, childs
// 268439552, pairs 402657280 cap 8388608, strs 603983872 cap 536870912,
// scratch 1140854784 cap 8388608, asts 1207963648, astpairs 1216352256,
// fstrs 1220546560, list0-2 1224740864 stride 67108864 cap 8388608,
// env 1426067456, defs 1434456064, scope 1438650368, list3 1442844672,
// cli 1454968704, arena end 1509953536. Literal cache multiplier is the
// list cap 8388608, above the node cap, so cached node ids never wrap.
fn nodes_buf(st: ptr) -> ptr { return region(st, 4096); }""", 1)

# --- fabs (kind 124) ---
rep("""        // abs (step7 counterexample sweep).
        if span_eq_word(st, off, n, 7561825, 3) != 0 { return ast_new(st, 118, 0, 0, 0); };""",
"""        // abs (step7 counterexample sweep).
        if span_eq_word(st, off, n, 7561825, 3) != 0 { return ast_new(st, 118, 0, 0, 0); };
        // fabs (54353, muse 54551): jq semantics, always computed.
        if span_eq_word(st, off, n, 1935827302, 4) != 0 { return ast_new(st, 124, 0, 0, 0); };""", 1)

rep("""    let bits: u64 = num_bits_of(st, val);
    let sign: u64 = 9223372036854775807 + 1;
    if bits > sign { return make_computed(st, bits - sign); };
    return val;
}""",
"""    let bits: u64 = num_bits_of(st, val);
    let sign: u64 = 9223372036854775807 + 1;
    if bits > sign { return make_computed(st, bits - sign); };
    return val;
}

// fabs: like abs but always recomputed (jq fabs(-0) is 0, fabs(1e308)
// prints computed form); non-numbers error like abs.
fn s5_fabs_node(st: ptr, val: u64) -> u64 {
    let t: u64 = 0; LOAD64_AT(t, OFFSET_PTR(OFFSET_PTR(st, 4096), (val * 4 + 0) * 8));
    if t != 3 {
        runtime_err_msg(st, 65, t, 0);
        return st_get(st, 35);
    };
    let bits: u64 = num_bits_of(st, val);
    let sign: u64 = 9223372036854775807 + 1;
    if bits >= sign { return make_computed(st, bits - sign); };
    return make_computed(st, bits);
}""", 1)

rep("""    if kind == 118 { nd = s5_abs_node(st, val); };
    if kind == 123 { nd = date_node(st, val, mode); };""",
"""    if kind == 118 { nd = s5_abs_node(st, val); };
    if kind == 124 { nd = s5_fabs_node(st, val); };
    if kind == 123 { nd = date_node(st, val, mode); };""", 1)

rep("""    if kind == 118 { return eval_step5_zero(st, ast, val, outsel); };
    if kind == 123 { return eval_step5_zero(st, ast, val, outsel); };""",
"""    if kind == 118 { return eval_step5_zero(st, ast, val, outsel); };
    if kind == 124 { return eval_step5_zero(st, ast, val, outsel); };
    if kind == 123 { return eval_step5_zero(st, ast, val, outsel); };""", 1)

p.write_text(s, encoding="utf-8")
print("ARENA_FABS_OK")

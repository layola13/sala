#!/usr/bin/env python3
# sajq derec ser explicit-stack (muse 55372). Mirrors print (55286):
# ser_value becomes an explicit-stack driver over scratch frames (slot 122
# top chain, 8-u64 frames), scalars via ser_scalar, container depth cap
# slot 105 raised to 1000000 on both tiers.
import pathlib
p = pathlib.Path("sajq.sla")
s = p.read_text(encoding="utf-8")

start_marker = "fn ser_value(st: ptr, v: u64) -> i32 {"
end_marker = "fn tostring_node(st: ptr, v: u64) -> u64 {"
i = s.index(start_marker)
j = s.index(end_marker)
old = s[i:j]
assert "ser_value_rec" in old and old.count("fn ser_value") == 2, old[:200]

new = '''fn ser_scalar(st: ptr, v: u64, t: u64) -> i32 {
    let nodes: ptr = nodes_buf(st);
    if t == 0 {
        ser_lit4(st, 110, 117, 108, 108);
        return 1;
    };
    if t == 1 {
        ser_lit5(st, 102, 97, 108, 115, 101);
        return 1;
    };
    if t == 2 {
        ser_lit4(st, 116, 114, 117, 101);
        return 1;
    };
    if t == 3 {
        if ld64(nodes, v * 4 + 3) == 4 {
            let start: u64 = 0; LOAD64_AT(start, OFFSET_PTR(st, 14 * 8));
            if start + 64 > 536870912 { return cap_err(st); };
            let dst: ptr = OFFSET_PTR(strs_buf(st), start);
            let n: i32 = num_fmt(ld64(nodes, v * 4 + 1), dst);
            if n < 0 {
                ser_lit4(st, 110, 117, 108, 108);
                return 1;
            };
            st_set(st, 14, start + (n as u64));
            return 1;
        };
        let aoff: u64 = ld64(nodes, v * 4 + 1);
        let aend: u64 = ld64(nodes, v * 4 + 2);
        let src: u64 = ld64(nodes, v * 4 + 3);
        let base: ptr = in_ptr(st);
        if src == 1 { base = ftext_ptr(st); };
        if src == 2 || src == 3 { base = strs_buf(st); };
        if src == 3 {
            strs_span(st, OFFSET_PTR(base, aoff), aend - aoff);
            return 1;
        };
        return ser_number(st, base, aoff, aend);
    };
    if t == 4 { return ser_escaped(st, ld64(nodes, v * 4 + 1), ld64(nodes, v * 4 + 2)); };
    return runtime_err(st);
}

fn ser_enter(st: ptr, v: u64, depth: u64) -> i32 {
    let t: u64 = node_get(st, v, 0);
    if t < 5 { return ser_scalar(st, v, t); };
    if t != 5 && t != 6 { return runtime_err(st); };
    if depth >= st_get(st, 105) { return runtime_err_msg(st, 64, 0, 0); };
    let start: u64 = node_get(st, v, 1);
    let count: u64 = node_get(st, v, 2);
    if t == 5 { strs_byte(st, 91); };
    if t == 6 { strs_byte(st, 123); };
    if count == 0 {
        if t == 5 { strs_byte(st, 93); };
        if t == 6 { strs_byte(st, 125); };
        return 1;
    };
    let base: u64 = st_get(st, 17);
    if base + 8 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    let prev: u64 = st_get(st, 122);
    sd64(scratch_buf(st), base, v);
    sd64(scratch_buf(st), base + 1, start);
    sd64(scratch_buf(st), base + 2, count);
    sd64(scratch_buf(st), base + 3, 0);
    sd64(scratch_buf(st), base + 4, depth);
    sd64(scratch_buf(st), base + 5, t);
    sd64(scratch_buf(st), base + 6, 0);
    sd64(scratch_buf(st), base + 7, prev);
    st_set(st, 17, base + 8);
    st_set(st, 122, base);
    return 1;
}

fn ser_value(st: ptr, v: u64) -> i32 {
    if st_get(st, 34) != 0 { return 0; };
    let rootbase: u64 = st_get(st, 17);
    st_set(st, 122, 8388608);
    ser_enter(st, v, 0);
    if st_get(st, 34) != 0 { st_set(st, 17, rootbase); st_set(st, 122, 8388608); return 0; };
    while st_get(st, 122) != 8388608 {
        let fb: u64 = st_get(st, 122);
        let start: u64 = scratch_get(st, fb + 1);
        let count: u64 = scratch_get(st, fb + 2);
        let i: u64 = scratch_get(st, fb + 3);
        let fdepth: u64 = scratch_get(st, fb + 4);
        let t: u64 = scratch_get(st, fb + 5);
        if i < count {
            sd64(scratch_buf(st), fb + 3, i + 1);
            if i > 0 { strs_byte(st, 44); };
            let child: u64 = 0;
            if t == 5 {
                child = ld64(childs_buf(st), start + i);
            };
            if t == 6 {
                ser_escaped(st, ld64(pairs_buf(st), (start + i) * 3), ld64(pairs_buf(st), (start + i) * 3 + 1));
                strs_byte(st, 58);
                child = ld64(pairs_buf(st), (start + i) * 3 + 2);
            };
            ser_enter(st, child, fdepth + 1);
            if st_get(st, 34) != 0 {
                st_set(st, 17, rootbase);
                st_set(st, 122, 8388608);
                return 0;
            };
        };
        if i >= count {
            if t == 5 { strs_byte(st, 93); };
            if t == 6 { strs_byte(st, 125); };
            st_set(st, 122, scratch_get(st, fb + 7));
            st_set(st, 17, fb);
        };
    }
    return 1;
}

'''
s = s[:i] + new + s[j:]

assert s.count("st_set(st, 105, 8000);") == 1
s = s.replace("st_set(st, 105, 8000);", "st_set(st, 105, 1000000);")
assert s.count("st_set(st, 105, 800);") == 1
s = s.replace("st_set(st, 105, 800);", "st_set(st, 105, 1000000);")

old_comment = "// 116 pipe limit, 120 print explicit-stack top frame base\n// (u64 max = empty; frames on scratch, muse 55286), 117 print"
new_comment = "// 116 pipe limit, 120 print explicit-stack top frame base\n// (u64 max = empty; frames on scratch, muse 55286), 122 ser\n// explicit-stack top frame base (muse 55372), 117 print"
assert s.count(old_comment) == 1
s = s.replace(old_comment, new_comment)

p.write_text(s, encoding="utf-8")
print("SER_PATCH_OK")

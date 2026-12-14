#!/usr/bin/env python3
"""sajq seg3 prep-8: buf4 transform on top of prep-7 buf3.

Base: /media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq.sla
(checkpoint 9e6cad5). Serialize path only; print path untouched.

Prep-7 left the serialize gap at ~7.6x vs LLVM with the remainder in
ser_value structure walking (node_get calls, per-byte strs_byte for
structural bytes and string content) and ser_escaped emitting one
strs_byte call per output byte. This transform:

(a) ser_escaped scans plain runs (bytes >= 32 except quote, backslash
    and 127) and appends each run with one clamped memcpy
    (ser_span_clamped) instead of one strs_byte call per byte. The
    source span lives in strs below strs_len and the destination is
    the append point at or past the source end, so memcpy never
    overlaps. Cap semantics replicate per-byte strs_byte exactly:
    the fitting prefix is written, bytes past capacity 134217728
    are dropped with err slot 34 set to 5.

(b) Escape sequences (2-byte and the 6-byte unicode form) and the
    ser_value literals null/false/true go through ser_lit2/4/5/6:
    one slot load/store per sequence with the same clamped cap
    semantics (a sequence that exactly fills to capacity writes all
    bytes and sets no error, matching per-byte behavior).

(c) ser_value reads node fields with direct ld64 on a hoisted
    nodes_buf pointer instead of node_get calls, and hoists
    childs_buf/pairs_buf out of the element loops.
"""
import pathlib

SRC = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq.sla")
DST = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354/sajq.sla")
s = SRC.read_text(encoding="utf-8")

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (old[:80], s.count(old))
    s = s.replace(old, new)

# --- (a)+(b) helpers and new ser_escaped ---
rep("""fn ser_escaped(st: ptr, off: u64, n: u64) -> i32 {
    let sp: ptr = OFFSET_PTR(strs_buf(st), off);
    strs_byte(st, 34);
    let i: u64 = 0;
    while i < n {
        let b: u64 = AT_BYTE(sp, i);
        if b == 34 { strs_byte(st, 92); strs_byte(st, 34); };
        if b == 92 { strs_byte(st, 92); strs_byte(st, 92); };
        if b == 8 { strs_byte(st, 92); strs_byte(st, 98); };
        if b == 12 { strs_byte(st, 92); strs_byte(st, 102); };
        if b == 10 { strs_byte(st, 92); strs_byte(st, 110); };
        if b == 13 { strs_byte(st, 92); strs_byte(st, 114); };
        if b == 9 { strs_byte(st, 92); strs_byte(st, 116); };
        if (b < 32 || b == 127) && b != 8 && b != 12 && b != 10 && b != 13 && b != 9 {
            strs_byte(st, 92);
            strs_byte(st, 117);
            strs_byte(st, 48);
            strs_byte(st, 48);
            let hi: u64 = b / 16;
            let lo: u64 = b % 16;
            if hi < 10 { strs_byte(st, 48 + hi); };
            if hi >= 10 { strs_byte(st, 87 + hi); };
            if lo < 10 { strs_byte(st, 48 + lo); };
            if lo >= 10 { strs_byte(st, 87 + lo); };
        };
        if b >= 32 && b != 34 && b != 92 && b != 127 { strs_byte(st, b); };
        i = i + 1;
    }
    strs_byte(st, 34);
    return 1;
}""",
"""// Append n bytes from src to strs with one memcpy. Replicates
// per-byte strs_byte cap semantics: the fitting prefix is written,
// bytes past strs capacity 134217728 are dropped with err slot 34
// set to 5. Callers guarantee src ends at or before the append point.
fn ser_span_clamped(st: ptr, src: ptr, n: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = n;
    if k > room { k = room; st_set(st, 34, 5); };
    if k == 0 { return 0; };
    memcpy(OFFSET_PTR(strs_buf(st), len), src, k);
    st_set(st, 14, len + k);
    return 0;
}

// Append a short literal with one slot load/store and the same
// clamped cap semantics as ser_span_clamped.
fn ser_lit2(st: ptr, b0: u64, b1: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = 2;
    if k > room { k = room; st_set(st, 34, 5); };
    if k > 0 { SET_BYTE(OFFSET_PTR(st, 150994944), len, b0); };
    if k > 1 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 1, b1); };
    st_set(st, 14, len + k);
    return 0;
}

fn ser_lit4(st: ptr, b0: u64, b1: u64, b2: u64, b3: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = 4;
    if k > room { k = room; st_set(st, 34, 5); };
    if k > 0 { SET_BYTE(OFFSET_PTR(st, 150994944), len, b0); };
    if k > 1 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 1, b1); };
    if k > 2 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 2, b2); };
    if k > 3 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 3, b3); };
    st_set(st, 14, len + k);
    return 0;
}

fn ser_lit5(st: ptr, b0: u64, b1: u64, b2: u64, b3: u64, b4: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = 5;
    if k > room { k = room; st_set(st, 34, 5); };
    if k > 0 { SET_BYTE(OFFSET_PTR(st, 150994944), len, b0); };
    if k > 1 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 1, b1); };
    if k > 2 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 2, b2); };
    if k > 3 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 3, b3); };
    if k > 4 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 4, b4); };
    st_set(st, 14, len + k);
    return 0;
}

fn ser_lit6(st: ptr, b0: u64, b1: u64, b2: u64, b3: u64, b4: u64, b5: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = 6;
    if k > room { k = room; st_set(st, 34, 5); };
    if k > 0 { SET_BYTE(OFFSET_PTR(st, 150994944), len, b0); };
    if k > 1 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 1, b1); };
    if k > 2 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 2, b2); };
    if k > 3 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 3, b3); };
    if k > 4 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 4, b4); };
    if k > 5 { SET_BYTE(OFFSET_PTR(st, 150994944), len + 5, b5); };
    st_set(st, 14, len + k);
    return 0;
}

fn ser_escaped(st: ptr, off: u64, n: u64) -> i32 {
    let sp: ptr = OFFSET_PTR(strs_buf(st), off);
    strs_byte(st, 34);
    let i: u64 = 0;
    while i < n {
        let b: u64 = AT_BYTE(sp, i);
        if b >= 32 && b != 34 && b != 92 && b != 127 {
            let j: u64 = i + 1;
            while j < n {
                let c: u64 = AT_BYTE(sp, j);
                if c < 32 || c == 34 || c == 92 || c == 127 { break; };
                j = j + 1;
            }
            ser_span_clamped(st, OFFSET_PTR(sp, i), j - i);
            i = j;
            continue;
        };
        if b == 34 { ser_lit2(st, 92, 34); };
        if b == 92 { ser_lit2(st, 92, 92); };
        if b == 8 { ser_lit2(st, 92, 98); };
        if b == 12 { ser_lit2(st, 92, 102); };
        if b == 10 { ser_lit2(st, 92, 110); };
        if b == 13 { ser_lit2(st, 92, 114); };
        if b == 9 { ser_lit2(st, 92, 116); };
        if (b < 32 || b == 127) && b != 8 && b != 12 && b != 10 && b != 13 && b != 9 {
            let hi: u64 = b / 16;
            let lo: u64 = b % 16;
            let hc: u64 = 48 + hi;
            if hi >= 10 { hc = 87 + hi; };
            let lc: u64 = 48 + lo;
            if lo >= 10 { lc = 87 + lo; };
            ser_lit6(st, 92, 117, 48, 48, hc, lc);
        };
        i = i + 1;
    }
    strs_byte(st, 34);
    return 1;
}""")

# --- (b)+(c) ser_value literals and direct field reads ---
rep("""fn ser_value(st: ptr, v: u64) -> i32 {
    let t: u64 = node_get(st, v, 0);
    if t == 0 {
        strs_byte(st, 110);
        strs_byte(st, 117);
        strs_byte(st, 108);
        strs_byte(st, 108);
        return 1;
    };
    if t == 1 {
        strs_byte(st, 102);
        strs_byte(st, 97);
        strs_byte(st, 108);
        strs_byte(st, 115);
        strs_byte(st, 101);
        return 1;
    };
    if t == 2 {
        strs_byte(st, 116);
        strs_byte(st, 114);
        strs_byte(st, 117);
        strs_byte(st, 101);
        return 1;
    };
    if t == 3 {
        if node_get(st, v, 3) == 4 {""",
"""fn ser_value(st: ptr, v: u64) -> i32 {
    let nodes: ptr = nodes_buf(st);
    let t: u64 = ld64(nodes, v * 4);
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
        if ld64(nodes, v * 4 + 3) == 4 {""")

rep("""            let n: i32 = num_fmt(node_get(st, v, 1), dst);
            if n < 0 {
                strs_byte(st, 110);
                strs_byte(st, 117);
                strs_byte(st, 108);
                strs_byte(st, 108);
                return 1;
            };""",
"""            let n: i32 = num_fmt(ld64(nodes, v * 4 + 1), dst);
            if n < 0 {
                ser_lit4(st, 110, 117, 108, 108);
                return 1;
            };""")

rep("""        let aoff: u64 = node_get(st, v, 1);
        let aend: u64 = node_get(st, v, 2);
        let src: u64 = node_get(st, v, 3);
        let base: ptr = in_ptr(st);
        if src == 1 { base = ftext_ptr(st); };
        if src == 2 || src == 3 { base = strs_buf(st); };
        if src == 3 {
            strs_span(st, OFFSET_PTR(base, aoff), aend - aoff);
            return 1;
        };
        return ser_number(st, base, aoff, aend);""",
"""        let aoff: u64 = ld64(nodes, v * 4 + 1);
        let aend: u64 = ld64(nodes, v * 4 + 2);
        let src: u64 = ld64(nodes, v * 4 + 3);
        let base: ptr = in_ptr(st);
        if src == 1 { base = ftext_ptr(st); };
        if src == 2 || src == 3 { base = strs_buf(st); };
        if src == 3 {
            strs_span(st, OFFSET_PTR(base, aoff), aend - aoff);
            return 1;
        };
        return ser_number(st, base, aoff, aend);""")

rep("""    if t == 4 { return ser_escaped(st, node_get(st, v, 1), node_get(st, v, 2)); };
    if t == 5 {
        let start: u64 = node_get(st, v, 1);
        let count: u64 = node_get(st, v, 2);
        strs_byte(st, 91);
        let i: u64 = 0;
        while i < count {
            if i > 0 { strs_byte(st, 44); };
            ser_value(st, ld64(childs_buf(st), start + i));
            if st_get(st, 34) != 0 { return 0; };
            i = i + 1;
        }
        strs_byte(st, 93);
        return 1;
    };
    if t == 6 {
        let start: u64 = node_get(st, v, 1);
        let count: u64 = node_get(st, v, 2);
        strs_byte(st, 123);
        let i: u64 = 0;
        while i < count {
            if i > 0 { strs_byte(st, 44); };
            ser_escaped(st, ld64(pairs_buf(st), (start + i) * 3), ld64(pairs_buf(st), (start + i) * 3 + 1));
            strs_byte(st, 58);
            ser_value(st, ld64(pairs_buf(st), (start + i) * 3 + 2));
            if st_get(st, 34) != 0 { return 0; };
            i = i + 1;
        }
        strs_byte(st, 125);
        return 1;
    };""",
"""    if t == 4 { return ser_escaped(st, ld64(nodes, v * 4 + 1), ld64(nodes, v * 4 + 2)); };
    if t == 5 {
        let start: u64 = ld64(nodes, v * 4 + 1);
        let count: u64 = ld64(nodes, v * 4 + 2);
        let childs: ptr = childs_buf(st);
        strs_byte(st, 91);
        let i: u64 = 0;
        while i < count {
            if i > 0 { strs_byte(st, 44); };
            ser_value(st, ld64(childs, start + i));
            if st_get(st, 34) != 0 { return 0; };
            i = i + 1;
        }
        strs_byte(st, 93);
        return 1;
    };
    if t == 6 {
        let start: u64 = ld64(nodes, v * 4 + 1);
        let count: u64 = ld64(nodes, v * 4 + 2);
        let pairs: ptr = pairs_buf(st);
        strs_byte(st, 123);
        let i: u64 = 0;
        while i < count {
            if i > 0 { strs_byte(st, 44); };
            ser_escaped(st, ld64(pairs, (start + i) * 3), ld64(pairs, (start + i) * 3 + 1));
            strs_byte(st, 58);
            ser_value(st, ld64(pairs, (start + i) * 3 + 2));
            if st_get(st, 34) != 0 { return 0; };
            i = i + 1;
        }
        strs_byte(st, 125);
        return 1;
    };""")

DST.write_text(s, encoding="utf-8")
print("buf4 sajq.sla written", len(s))
